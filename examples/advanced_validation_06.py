def analyze_transactions(transactions, threshold):
    totals = {}
    flagged_transactions = []

    for account, entries in transactions.items():

        account_total = 0
        high_value_count = 0

        for entry in entries:

            amount = entry["amount"]

            if entry["status"] == "reversed":
                continue

            if amount < 0:
                account_total += amount
                continue

            if amount >= threshold:
                fee = amount * 0.02
                high_value_count += 1

            elif amount >= threshold / 2:
                fee = amount * 0.01

            else:
                fee = 0

            net_amount = amount - fee
            account_total += net_amount

            if entry.get("priority") and amount >= threshold * 1.5:
                flagged_transactions.append((account, amount))

        if account_total < 0:
            risk = "DEBIT"

        elif high_value_count >= 2:
            risk = "REVIEW"

        else:
            risk = "NORMAL"

        totals[account] = {
            "net": round(account_total, 2),
            "high": high_value_count,
            "risk": risk
        }

    return totals, flagged_transactions


def main():

    transactions = {
        "A": [
            {"amount": 1200, "status": "completed", "priority": True},
            {"amount": 700, "status": "completed", "priority": False},
            {"amount": 100, "status": "reversed", "priority": False},
            {"amount": -100, "status": "completed", "priority": False}
        ],

        "B": [
            {"amount": 2000, "status": "completed", "priority": True},
            {"amount": 1800, "status": "completed", "priority": False},
            {"amount": 400, "status": "completed", "priority": False}
        ],

        "C": [
            {"amount": -500, "status": "completed", "priority": False},
            {"amount": 600, "status": "completed", "priority": False},
            {"amount": 300, "status": "completed", "priority": False}
        ],

        "D": [
            {"amount": 5000, "status": "completed", "priority": True},
            {"amount": 3000, "status": "completed", "priority": True},
            {"amount": 1000, "status": "completed", "priority": False}
        ]
    }

    results, flagged = analyze_transactions(transactions, 1000)

    print("ACCOUNT RESULTS:")

    for account, result in results.items():
        print(account, result)

    print("\nFLAGGED TRANSACTIONS:")
    print(flagged)


if __name__ == "__main__":
    main()