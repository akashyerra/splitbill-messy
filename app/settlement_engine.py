from app.currency_utils import parse_rupees


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        cents = parse_rupees(expense["amount"])
        amount = cents // 100
        participants = expense["participants"] or list(members)
        if amount <= 0:
            continue
        base_share, remainder = divmod(amount, len(participants))
        balances[expense["payer"]] += amount
        for index, person in enumerate(participants):
            share = base_share + (1 if index < remainder else 0)
            balances[person] -= share
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = [(name, -balance) for name in members if (balance := balances[name]) < 0]
    creditors = [(name, balance) for name in members if (balance := balances[name]) > 0]
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        debtor, owed = debtors[i]
        creditor, due = creditors[j]
        paid = min(owed, due)
        transfers.append({"from": debtor, "to": creditor, "amount": f"{paid:.2f}"})
        owed -= paid
        due -= paid
        debtors[i] = (debtor, owed)
        creditors[j] = (creditor, due)
        if owed == 0:
            i += 1
        if due == 0:
            j += 1
    return transfers
