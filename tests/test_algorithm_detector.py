from src.algorithm_detector import detect_algorithm


def test_basic_processing():
    code = """
def square(x):
    return x * x
"""

    result = detect_algorithm(code)

    assert result["algorithm"] == "Basic Processing"


def test_sorting_algorithm():
    code = """
def sort_numbers(numbers):
    return sorted(numbers)
"""

    result = detect_algorithm(code)

    assert result["algorithm"] == "Sorting Algorithm"


def test_linear_search():
    code = """
def linear_search(arr, target):
    for item in arr:
        if item == target:
            return True

    return False
"""

    result = detect_algorithm(code)

    assert result["algorithm"] == "Linear Search / Traversal"


def test_nested_loop():
    code = """
def print_pairs(arr):
    for i in arr:
        for j in arr:
            print(i, j)
"""

    result = detect_algorithm(code)

    assert result["algorithm"] == "Nested Loop Processing"


def test_recursive_algorithm():
    code = """
def factorial(n):
    if n <= 1:
        return 1

    return n * factorial(n - 1)
"""

    result = detect_algorithm(code)

    assert result["algorithm"] == "Recursive Algorithm"


def test_binary_search():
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

    result = detect_algorithm(code)

    assert result["algorithm"] == "Binary Search Pattern"