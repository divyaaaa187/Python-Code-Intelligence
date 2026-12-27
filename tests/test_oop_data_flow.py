from analyzer.parser import PythonParser
from analyzer.data_flow import DataFlowAnalyzer


def analyze(code):
    tree = PythonParser(code).parse()
    assert tree is not None
    return DataFlowAnalyzer().analyze(tree)


def test_instance_attribute_initialized_and_read():
    result = analyze("""
class Student:
    def __init__(self, name):
        self.name = name

    def get_name(self):
        return self.name
""")

    assert any(
        item["expression"] == "self.name"
        and item["scope"] == "module.Student.__init__"
        for item in result["attribute_writes"]
    )

    assert any(
        item["expression"] == "self.name"
        and item["scope"] == "module.Student.get_name"
        for item in result["attribute_reads"]
    )


def test_multiple_instances_have_distinct_attribute_expressions():
    result = analyze("""
class Student:
    def __init__(self, name):
        self.name = name

first = Student("A")
second = Student("B")
first.name = "Updated A"
second.name = "Updated B"
""")

    expressions = {
        item["expression"] for item in result["attribute_writes"]
    }

    assert "first.name" in expressions
    assert "second.name" in expressions


def test_class_and_instance_attribute_writes():
    result = analyze("""
class Counter:
    total = 0

    def __init__(self, value):
        self.value = value
        Counter.total += 1
""")

    writes = result["attribute_writes"]

    assert any(item["expression"] == "self.value" for item in writes)
    assert any(item["expression"] == "Counter.total" for item in writes)


def test_attribute_reassignments_are_all_recorded():
    result = analyze("""
class Account:
    def __init__(self):
        self.balance = 100

    def update(self):
        self.balance = 200
        self.balance = 300
        return self.balance
""")

    writes = [
        item for item in result["attribute_writes"]
        if item["expression"] == "self.balance"
    ]

    assert len(writes) == 3


def test_self_method_call_resolution():
    result = analyze("""
class Calculator:
    def calculate(self, value):
        return self.multiply(value)

    def multiply(self, value):
        return value * 2
""")

    call = next(
        item for item in result["function_calls"]
        if item["function"] == "self.multiply"
    )

    assert call["resolved"] is True
    assert call["callee_scope"] == "module.Calculator.multiply"


def test_object_parameter_binding():
    result = analyze("""
class User:
    def __init__(self, name):
        self.name = name

def rename(user, new_name):
    user.name = new_name

person = User("A")
rename(person, "B")
""")

    call = next(
        item for item in result["function_calls"]
        if item["function"] == "rename"
    )

    assert call["parameter_bindings"]["user"] == "person"

    assert any(
        item["expression"] == "user.name"
        for item in result["attribute_writes"]
    )


def test_augmented_attribute_mutation():
    result = analyze("""
class Inventory:
    def __init__(self, quantity):
        self.quantity = quantity

def add_stock(item, amount):
    item.quantity += amount
""")

    assert any(
        item["expression"] == "item.quantity"
        and item["operation"] == "augmented_assignment"
        for item in result["attribute_writes"]
    )

    assignment = next(
        item for item in result["assignments"]
        if item["line"] == 7
    )

    assert "amount" in assignment["dependencies"]
    assert "item.quantity" in assignment["dependencies"]


def test_overridden_method_resolution():
    result = analyze("""
class Animal:
    def speak(self):
        return "sound"

class Dog(Animal):
    def speak(self):
        return "bark"

    def describe(self):
        return self.speak()
""")

    call = next(
        item for item in result["function_calls"]
        if item["function"] == "self.speak"
    )

    assert call["resolved"] is True
    assert call["callee_scope"] == "module.Dog.speak"


def test_nested_attribute_access():
    result = analyze("""
class Person:
    pass

person = Person()
person.address.city = "Mumbai"
result = person.address.city
""")

    assert any(
        item["expression"] == "person.address.city"
        for item in result["attribute_writes"]
    )

    assert any(
        item["expression"] == "person.address.city"
        for item in result["attribute_reads"]
    )


def test_object_alias_assignment_dependency():
    result = analyze("""
class Box:
    def __init__(self, value):
        self.value = value

first = Box(10)
second = first
second.value = 50
result = first.value
""")

    alias_assignment = next(
        item for item in result["assignments"]
        if item["targets"] == ["second"]
    )

    assert "first" in alias_assignment["dependencies"]

    assert any(
        item["expression"] == "second.value"
        for item in result["attribute_writes"]
    )

    assert any(
        item["expression"] == "first.value"
        for item in result["attribute_reads"]
    )
