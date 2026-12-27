import ast

from analyzer.data_flow import DataFlowAnalyzer
from analyzer.parser import PythonParser


def analyze(code):
    tree = PythonParser(code).parse()
    assert tree is not None

    return DataFlowAnalyzer().analyze(tree)


def test_instance_attribute_assignment():
    result = analyze("""
class Student:
    def __init__(self, name):
        self.name = name
""")

    writes = result["attribute_writes"]

    assert any(
        item["expression"] == "self.name"
        for item in writes
    )

    assignment = next(
        item for item in result["assignments"]
        if item["expression"] == "self.name = name"
    )

    assert "name" in assignment["dependencies"]
    assert assignment["attribute_targets"][0]["expression"] == "self.name"


def test_instance_attribute_read():
    result = analyze("""
class Student:
    def get_name(self):
        return self.name
""")

    reads = result["attribute_reads"]

    assert any(
        item["expression"] == "self.name"
        for item in reads
    )

    returned = next(
        item for item in result["function_returns"]
        if item["return_value"] == "self.name"
    )

    assert "self.name" in returned["dependencies"]


def test_attribute_assignment_between_attributes():
    result = analyze("""
class Student:
    def copy_name(self):
        self.backup = self.name
""")

    assignment = next(
        item for item in result["assignments"]
        if item["attribute_targets"]
    )

    assert assignment["attribute_targets"][0]["expression"] == "self.backup"

    assert "self.name" in assignment["dependencies"]


def test_augmented_attribute_assignment():
    result = analyze("""
class Account:
    def deposit(self, amount):
        self.balance += amount
""")

    writes = result["attribute_writes"]
    reads = result["attribute_reads"]

    assert any(
        item["expression"] == "self.balance"
        for item in writes
    )

    assert any(
        item["expression"] == "self.balance"
        for item in reads
    )

    assignment = next(
        item for item in result["assignments"]
        if item.get("augmented")
    )

    assert "amount" in assignment["dependencies"]
    assert "self.balance" in assignment["dependencies"]


def test_regular_variable_assignment_remains_unchanged():
    result = analyze("""
def calculate(a, b):
    total = a + b
    return total
""")

    assignment = next(
        item for item in result["assignments"]
        if "total" in item["targets"]
    )

    assert set(assignment["dependencies"]) == {"a", "b"}

    assert result["attribute_reads"] == []
    assert result["attribute_writes"] == []


def test_nested_attribute_access():
    result = analyze("""
class Student:
    def get_city(self):
        return self.address.city
""")

    returned = next(
        item for item in result["function_returns"]
        if item["return_value"] == "self.address.city"
    )

    assert "self.address.city" in returned["dependencies"]


def test_external_object_attribute_assignment():
    result = analyze("""
def update(student, value):
    student.name = value
""")

    assert any(
        item["expression"] == "student.name"
        for item in result["attribute_writes"]
    )

    assignment = next(
        item for item in result["assignments"]
        if item["attribute_targets"]
    )

    assert "value" in assignment["dependencies"]


def test_attribute_read_in_condition():
    result = analyze("""
def check(account):
    if account.balance > 100:
        return True
    return False
""")

    assert any(
        item["expression"] == "account.balance"
        for item in result["attribute_reads"]
    )


def test_multiple_attribute_writes():
    result = analyze("""
class Employee:
    def __init__(self, name, salary):
        self.name = name
        self.salary = salary
""")

    expressions = {
        item["expression"]
        for item in result["attribute_writes"]
    }

    assert "self.name" in expressions
    assert "self.salary" in expressions


def test_attribute_augmented_assignment_dependencies():
    result = analyze("""
def update(account, amount):
    account.balance += amount
""")

    assignment = next(
        item for item in result["assignments"]
        if item.get("augmented")
    )

    assert set(assignment["dependencies"]) == {
        "account.balance",
        "amount"
    }