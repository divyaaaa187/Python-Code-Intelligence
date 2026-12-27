def generate_numbers(limit):
    number = 1

    while number <= limit:
        yield number
        number += 1


def generate_squares(numbers):
    for number in numbers:
        yield number ** 2


def analyze_data(values):
    # List comprehension
    doubled = [value * 2 for value in values]

    # Conditional list comprehension
    even_numbers = [value for value in values if value % 2 == 0]

    # Dictionary comprehension
    square_map = {
        value: value ** 2
        for value in values
    }

    # Set comprehension
    unique_remainders = {
        value % 3
        for value in values
    }

    # Nested comprehension
    matrix = [
        [value * multiplier for multiplier in range(1, 4)]
        for value in values
    ]

    # Generator expression
    total = sum(value for value in values if value > 3)

    return doubled, even_numbers, square_map, unique_remainders, matrix, total


def main():
    numbers = generate_numbers(6)

    squares = generate_squares(numbers)

    generated_squares = list(squares)

    values = [1, 2, 3, 4, 5, 6]

    results = analyze_data(values)

    print("Generated squares:", generated_squares)
    print("Doubled:", results[0])
    print("Even numbers:", results[1])
    print("Square map:", results[2])
    print("Unique remainders:", results[3])
    print("Matrix:", results[4])
    print("Filtered sum:", results[5])


if __name__ == "__main__":
    main()