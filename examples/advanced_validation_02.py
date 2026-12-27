class Address:
    def __init__(self, city, country):
        self.city = city
        self.country = country


class Employee:
    def __init__(self, name, address, salary):
        self.name = name
        self.address = address
        self.salary = salary
        self.skills = []

    def update_salary(self, amount):
        self.salary += amount

    def add_skill(self, skill):
        self.skills.append(skill)


class Department:
    def __init__(self, name, manager):
        self.name = name
        self.manager = manager
        self.employees = []

    def add_employee(self, employee):
        self.employees.append(employee)


def update_employee(employee, new_city, increment):
    employee.address.city = new_city
    employee.salary += increment
    employee.add_skill("Python")


def main():
    address1 = Address("Mumbai", "India")

    employee1 = Employee("Alex", address1, 50000)

    # Two references pointing to the same object.
    employee_alias = employee1

    department = Department("Engineering", employee1)

    department.add_employee(employee1)

    # Mutation through an alias.
    employee_alias.salary += 5000

    # Mutation through a nested object.
    employee_alias.address.city = "Pune"

    # Mutation through a function call.
    update_employee(employee1, "Bangalore", 10000)

    # Mutation through an object method.
    employee1.update_salary(5000)

    print(employee1.name)
    print(employee1.salary)
    print(employee1.address.city)
    print(employee_alias.salary)
    print(department.manager.salary)
    print(department.employees[0].skills)


if __name__ == "__main__":
    main()