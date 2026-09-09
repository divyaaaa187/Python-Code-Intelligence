from transformers import AutoTokenizer, AutoModelForSeq2SeqLM


MODEL_NAME = "Salesforce/codet5-small"

print("Loading CodeT5...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)

print("Model loaded!")

code = """
def calculate_sum(numbers):
    total = 0
    for number in numbers:
        total += number
    return total
"""

prompt = f"""
Document the following Python function.
Explain its purpose, input, output, algorithm, and complexity.

Code:
{code}
"""

inputs = tokenizer(
    prompt,
    return_tensors="pt",
    truncation=True,
    max_length=512
)

outputs = model.generate(
    **inputs,
    max_length=200,
    num_beams=4
)

documentation = tokenizer.decode(
    outputs[0],
    skip_special_tokens=True
)

print("\n===== GENERATED DOCUMENTATION =====\n")
print(documentation)