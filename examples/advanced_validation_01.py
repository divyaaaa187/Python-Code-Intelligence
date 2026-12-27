class Account:
    bank_name = "D-Code Bank"

    def __init__(self, owner, balance):
        self.owner = owner
        self.balance = balance
        self.transactions = []

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")

        self.balance += amount
        self.transactions.append(amount)
        return self.balance

    def withdraw(self, amount):
        if amount > self.balance:
            return False

        self.balance -= amount
        self.transactions.append(-amount)
        return True

    def get_balance(self):
        return self.balance


class SavingsAccount(Account):
    def __init__(self, owner, balance, interest_rate):
        super().__init__(owner, balance)
        self.interest_rate = interest_rate

    def apply_interest(self):
        interest = self.balance * self.interest_rate
        self.balance += interest
        return interest

    def withdraw(self, amount):
        if amount > self.balance:
            raise ValueError("Insufficient balance")

        return super().withdraw(amount)


class Customer:
    def __init__(self, name):
        self.name = name
        self.accounts = []

    def add_account(self, account):
        self.accounts.append(account)

    def total_balance(self):
        total = 0

        for account in self.accounts:
            total += account.get_balance()

        return total


def calculate_tax(balance, tax_rate):
    return balance * tax_rate


def process_account(account, amount, tax_rate):
    account.deposit(amount)

    interest = 0

    if isinstance(account, SavingsAccount):
        interest = account.apply_interest()

    balance = account.get_balance()
    tax = calculate_tax(balance, tax_rate)

    return {
        "balance": balance,
        "interest": interest,
        "tax": tax,
        "final": balance - tax
    }


def main():
    customer = Customer("Alex")

    savings = SavingsAccount("Alex", 10000, 0.05)

    customer.add_account(savings)

    result = process_account(savings, 2000, 0.02)

    savings.withdraw(500)

    final_balance = customer.total_balance()

    print(result)
    print(final_balance)


if __name__ == "__main__":
    main()