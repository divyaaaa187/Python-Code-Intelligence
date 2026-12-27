def log_execution(func):
    def wrapper(value):
        print("Executing:", func.__name__)
        result = func(value)
        print("Result:", result)
        return result

    return wrapper


def multiply_by(factor):
    def decorator(func):
        def wrapper(value):
            result = func(value)
            return result * factor

        return wrapper

    return decorator


@log_execution
def square(number):
    return number * number


@multiply_by(10)
def add_five(number):
    return number + 5


def apply_operation(operation, value):
    return operation(value)


def main():
    result1 = square(4)
    result2 = add_five(5)

    result3 = apply_operation(square, 3)

    print(result1)
    print(result2)
    print(result3)


if __name__ == "__main__":
    main()