class BankAccount:
    def __init__(self, balance):
        self.balance = balance

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")

        if amount > self.balance:
            raise ValueError("Insufficient balance")

        self.balance -= amount
        return self.balance


def process_transaction(account, amount):
    transaction_status = "PENDING"
    result = None

    try:
        result = account.withdraw(amount)
        transaction_status = "SUCCESS"

    except ValueError as error:
        transaction_status = "FAILED"
        print("Transaction error:", error)

    except Exception as error:
        transaction_status = "UNKNOWN"
        print("Unexpected error:", error)

    else:
        print("Transaction completed:", result)

    finally:
        print("Transaction status:", transaction_status)

    return transaction_status, result


def calculate_average(numbers):
    total = 0

    try:
        for number in numbers:
            total += number

        average = total / len(numbers)

    except ZeroDivisionError:
        average = 0

    finally:
        print("Average calculation completed")

    return average


def main():
    account = BankAccount(10000)

    first = process_transaction(account, 2000)
    second = process_transaction(account, 12000)
    third = process_transaction(account, 0)

    average1 = calculate_average([10, 20, 30])
    average2 = calculate_average([])

    print("Final balance:", account.balance)
    print("Results:", first, second, third)
    print("Averages:", average1, average2)


if __name__ == "__main__":
    main()