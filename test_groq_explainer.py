from explainer.explain import explain_code
from explainer.groq_explainer import improve_explanation


sample_code = """
def calculate(numbers):
    total = 0

    for number in numbers:
        if number > 0:
            total += number

    return total


result = calculate([10, -5, 20])
print(result)
"""


# Generate the original static explanation.
original = explain_code(sample_code)

# Improve the static explanation using Groq.
improved = improve_explanation(original)

print("\n========== ORIGINAL EXPLANATION ==========")

print("\nORIGINAL SUMMARY:")
print(original["summary"])


# Improve the explanation using Groq.
print("\nORIGINAL SUMMARY:")
print(original["summary"])

print("\nGROQ SUMMARY:")
print(improved["summary"])

print("\nORIGINAL AND IMPROVED ARE IDENTICAL:")
print(original["summary"] == improved["summary"])

print("\n========== GROQ-IMPROVED EXPLANATION ==========")

print(improved["summary"])


# Basic validation.
assert isinstance(improved, dict)
assert "summary" in improved

print("\nGROQ EXPLANATION TEST COMPLETED")