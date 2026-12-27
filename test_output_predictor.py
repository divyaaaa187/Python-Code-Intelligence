from explainer.output_predictor import predict_output

code = """
def calculate(numbers):
    total = 0

    for number in numbers:
        total += number

    total = total * 2
    return total

numbers = [10, 20, 30]
answer = calculate(numbers)

print(answer)
"""

result = predict_output(code)

print("\n========== OUTPUT PREDICTION ==========")
print("Status:", result["status"])
print("Output:", result["output"])
print("Environment:", result["environment"])
print("Message:", result["message"])
print("Steps:", result["steps_used"])
