import os
import json
import logging
import copy

from groq import Groq

logger = logging.getLogger(__name__)

MODEL_NAME = "openai/gpt-oss-20b"

# Number of explanation fields sent in one request.
BATCH_SIZE = 5

# Maximum completion tokens for each batch.
MAX_COMPLETION_TOKENS = 2048


# These fields must never be rewritten.
PROTECTED_KEYS = {
    "metadata",
    "name",
    "id",
    "identifier",
    "variable",
    "function_name",
    "class_name",
    "parameter_name",
    "line",
    "lineno",
    "type",
    "kind",
    "operator",
    "default",
    "value",
    "source",
    "code",
    "expression",
}


def collect_text_fields(data, path=(), fields=None):
    """
    Collect natural-language strings without changing
    the original explanation structure.
    """

    if fields is None:
        fields = []

    if isinstance(data, dict):

        for key, value in data.items():

            if key in PROTECTED_KEYS:
                continue

            collect_text_fields(
                value,
                path + (key,),
                fields
            )

    elif isinstance(data, list):

        for index, value in enumerate(data):

            collect_text_fields(
                value,
                path + (index,),
                fields
            )

    elif isinstance(data, str):

        if data.strip():
            fields.append({
                "path": path,
                "text": data
            })

    return fields


def set_nested_value(data, path, value):
    """
    Replace a nested value using its original path.
    """

    current = data

    for key in path[:-1]:
        current = current[key]

    current[path[-1]] = value


def improve_batch(client, batch):
    """
    Improve one small batch of explanation texts.

    Returns improved texts if successful.
    Returns None if validation or generation fails.
    """

    original_texts = [
        field["text"] for field in batch
    ]

    system_prompt = """
You are the natural-language improvement component of D*CODE,
a Python static analysis system.

You receive an ordered JSON array of existing explanations.

Your task is to improve grammar, clarity and readability.

STRICT RULES:

1. Do not perform new Python code analysis.
2. Do not invent technical information.
3. Do not remove any explanation.
4. Preserve the original order of all text entries.
5. Preserve function names and variable names exactly.
6. Preserve all numerical values exactly.
7. Preserve complexity expressions and technical facts.
8. Preserve uncertainty and limitations.
9. Do not turn estimates into confirmed results.
10. Do not combine multiple explanations.
11. Do not split explanations.
12. Do not add headings or extra information.
13. Do not change the meaning of any explanation.

Return exactly one JSON object in this format:

{
    "texts": [
        "improved explanation 1",
        "improved explanation 2"
    ]
}

The number of returned strings MUST exactly match
the number of input strings.

Return valid JSON only.
"""

    user_prompt = (
        "Improve the following explanation texts:\n\n"
        + json.dumps(
            {"texts": original_texts},
            ensure_ascii=False,
            indent=2
        )
    )

    try:

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            reasoning_format="hidden",
            temperature=0.2,
            max_completion_tokens=MAX_COMPLETION_TOKENS,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            logger.warning("Groq returned an empty response.")
            return None

        improved_data = json.loads(content)

        if not isinstance(improved_data, dict):
            logger.warning("Invalid JSON structure from Groq.")
            return None

        improved_texts = improved_data.get("texts")

        if not isinstance(improved_texts, list):
            logger.warning("Groq did not return a texts list.")
            return None

        if len(improved_texts) != len(original_texts):
            logger.warning(
                "Groq changed the number of explanation entries."
            )
            return None

        if not all(
            isinstance(text, str) and text.strip()
            for text in improved_texts
        ):
            logger.warning("Groq returned invalid explanation text.")
            return None

        return improved_texts

    except Exception as error:

        logger.warning(
            "Groq batch failed. Original text will be retained: %s",
            error
        )

        return None


def improve_explanation(explanation):
    """
    Improves natural-language descriptions using Groq.

    D*CODE analyzers remain the source of technical facts.

    Explanation fields are processed in small batches.

    If a batch fails, its original text is retained.
    """

    if not isinstance(explanation, dict):
        return explanation

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        logger.warning(
            "Groq API key not found. Using static explanation."
        )
        return explanation

    # Find eligible natural-language fields.
    fields = collect_text_fields(explanation)

    if not fields:
        logger.info("No text fields available for improvement.")
        return explanation

    # Create a separate copy so the original remains untouched.
    improved_explanation = copy.deepcopy(explanation)

    try:

        client = Groq(
            api_key=api_key,
            max_retries=0,
            timeout=15.0
        )

        total_fields = len(fields)
        successful_batches = 0
        failed_batches = 0

        # Process fields in small batches.
        for start in range(0, total_fields, BATCH_SIZE):

            batch = fields[start:start + BATCH_SIZE]

            batch_number = (start // BATCH_SIZE) + 1

            logger.info(
                "Processing Groq batch %d containing %d fields.",
                batch_number,
                len(batch)
            )

            improved_texts = improve_batch(
                client,
                batch
            )

            # Keep original text if this batch fails.
            if improved_texts is None:

                failed_batches += 1

                logger.warning(
                    "Batch %d failed. Keeping original explanations.",
                    batch_number
                )

                continue

            # Replace only the successfully improved fields.
            for field, improved_text in zip(
                batch,
                improved_texts
            ):

                set_nested_value(
                    improved_explanation,
                    field["path"],
                    improved_text
                )

            successful_batches += 1

        logger.info(
            "Groq processing completed. "
            "Successful batches: %d, Failed batches: %d, "
            "Total fields: %d",
            successful_batches,
            failed_batches,
            total_fields
        )

        # Metadata must remain exactly as originally generated.
        if "metadata" in explanation:
            improved_explanation["metadata"] = copy.deepcopy(
                explanation["metadata"]
            )

        return improved_explanation

    except Exception as error:

        logger.warning(
            "Groq explanation failed. Using static fallback: %s",
            error
        )

        return explanation