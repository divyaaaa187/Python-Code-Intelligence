from src.complexity_analyzer import analyze_complexity


def test_constant_complexity():
    code = """
def square(x):
    return x * x
"""

    result = analyze_complexity(code)

    assert result["time_complexity"].startswith("O(1)")


def test_linear_complexity():
    code = """
def find_sum(numbers):
    total = 0

    for number in numbers:
        total += number

    return total
"""

    result = analyze_complexity(code)

    assert result["time_complexity"].startswith("O(n)")


def test_nested_loop_complexity():
    code = """
def print_pairs(arr):
    for i in arr:
        for j in arr:
            print(i, j)
"""

    result = analyze_complexity(code)

    assert result["time_complexity"].startswith("O(n^2)")


def test_binary_search_complexity():
    code = """
def binary_search(arr, target):
    low = 0
    high = len(arr) - 1

    while low <= high:
        mid = (low + high) // 2

        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1

    return -1
"""

    result = analyze_complexity(code)

    assert result["time_complexity"].startswith("O(log n)")


def test_recursive_complexity():
    code = """
def factorial(n):
    if n <= 1:
        return 1

    return n * factorial(n - 1)
"""

    result = analyze_complexity(code)

    assert result["recursive"] is True