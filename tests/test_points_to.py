import ast

from analyzer.points_to import PointsToAnalyzer


def analyze(source):
    tree = ast.parse(source)
    return PointsToAnalyzer(tree).analyze()


def variable_points_to(results, scope, variable):
    for item in results["variable_points_to"]:
        if item["scope"] == scope and item["variable"] == variable:
            return set(item["points_to"])

    return set()


def field_points_to(results, object_id, field):
    for item in results["field_points_to"]:
        if item["object"] == object_id and item["field"] == field:
            return set(item["points_to"])

    return set()


def collection_elements(results, object_id):
    for item in results["collection_elements"]:
        if item["collection"] == object_id:
            return set(item["elements"])

    return set()


def test_allocation_site_detection():
    results = analyze("""
class Employee:
    pass

employee = Employee()
""")

    assert len(results["objects"]) == 1
    assert results["objects"][0]["class_name"] == "Employee"


def test_variable_aliasing():
    results = analyze("""
class Employee:
    pass

employee1 = Employee()
employee_alias = employee1
""")

    first = variable_points_to(results, "module", "employee1")
    alias = variable_points_to(results, "module", "employee_alias")

    assert first
    assert first == alias


def test_constructor_resolution():
    results = analyze("""
class Employee:
    def __init__(self, name):
        self.name = name

employee = Employee("Alex")
""")

    assert any(
        item["callee_scope"] == "Employee.__init__"
        and item["resolved"]
        for item in results["call_resolutions"]
    )


def test_constructor_field_reference():
    results = analyze("""
class Address:
    pass

class Employee:
    def __init__(self, address):
        self.address = address

address = Address()
employee = Employee(address)
""")

    employee_objects = variable_points_to(
        results, "module", "employee"
    )

    address_objects = variable_points_to(
        results, "module", "address"
    )

    assert employee_objects
    assert address_objects

    for employee in employee_objects:
        assert field_points_to(
            results, employee, "address"
        ) == address_objects


def test_instance_method_resolution():
    results = analyze("""
class Employee:
    def update(self):
        pass

employee = Employee()
employee.update()
""")

    assert any(
        item["callee_scope"] == "Employee.update"
        and item["resolved"]
        for item in results["call_resolutions"]
    )


def test_nested_field_resolution():
    results = analyze("""
class Address:
    pass

class Employee:
    def __init__(self, address):
        self.address = address

class Department:
    def __init__(self, employee):
        self.manager = employee

address = Address()
employee = Employee(address)
department = Department(employee)
""")

    employee_objects = variable_points_to(
        results, "module", "employee"
    )

    department_objects = variable_points_to(
        results, "module", "department"
    )

    for department in department_objects:
        assert field_points_to(
            results, department, "manager"
        ) == employee_objects


def test_collection_append():
    results = analyze("""
class Employee:
    pass

employees = []
employee = Employee()
employees.append(employee)
""")

    employee_objects = variable_points_to(
        results, "module", "employee"
    )

    list_objects = variable_points_to(
        results, "module", "employees"
    )

    assert list_objects

    for list_object in list_objects:
        assert collection_elements(
            results, list_object
        ) == employee_objects


def test_collection_subscript():
    results = analyze("""
class Employee:
    pass

employees = []
employee = Employee()
employees.append(employee)
selected = employees[0]
""")

    employee_objects = variable_points_to(
        results, "module", "employee"
    )

    selected_objects = variable_points_to(
        results, "module", "selected"
    )

    assert selected_objects == employee_objects


def test_function_parameter_propagation():
    results = analyze("""
class Employee:
    pass

def process(employee):
    return employee

employee1 = Employee()
employee2 = process(employee1)
""")

    first = variable_points_to(
        results, "module", "employee1"
    )

    second = variable_points_to(
        results, "module", "employee2"
    )

    assert first
    assert first == second


def test_inheritance_method_resolution():
    results = analyze("""
class Employee:
    def update(self):
        pass

class Manager(Employee):
    pass

manager = Manager()
manager.update()
""")

    assert any(
        item["callee_scope"] == "Employee.update"
        and item["resolved"]
        for item in results["call_resolutions"]
    )