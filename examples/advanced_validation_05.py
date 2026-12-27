def factorial(number):
    if number <= 1:
        return 1

    return number * factorial(number - 1)


def fibonacci(number):
    if number <= 1:
        return number

    first = fibonacci(number - 1)
    second = fibonacci(number - 2)

    return first + second


def is_even(number):
    if number == 0:
        return True

    return is_odd(number - 1)


def is_odd(number):
    if number == 0:
        return False

    return is_even(number - 1)


def calculate_sum(numbers, index=0):
    if index >= len(numbers):
        return 0

    current = numbers[index]
    remaining = calculate_sum(numbers, index + 1)

    return current + remaining


def main():
    factorial_result = factorial(5)
    fibonacci_result = fibonacci(6)

    even_result = is_even(8)
    odd_result = is_odd(7)

    sum_result = calculate_sum([10, 20, 30, 40])

    print("Factorial:", factorial_result)
    print("Fibonacci:", fibonacci_result)
    print("Is 8 even?", even_result)
    print("Is 7 odd?", odd_result)
    print("Sum:", sum_result)


if __name__ == "__main__":
    main()