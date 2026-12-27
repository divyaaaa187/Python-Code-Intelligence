def create_counter(start):
    count = start

    def increment(step):
        nonlocal count
        count += step
        return count

    def decrement(step):
        nonlocal count
        count -= step
        return count

    def get_count():
        return count

    return increment, decrement, get_count


def create_multiplier(factor):
    def multiply(number):
        return number * factor

    return multiply


def main():
    increment, decrement, get_count = create_counter(10)

    print(increment(5))
    print(increment(3))
    print(decrement(4))
    print(get_count())

    double = create_multiplier(2)
    triple = create_multiplier(3)

    print(double(10))
    print(triple(10))


if __name__ == "__main__":
    main()