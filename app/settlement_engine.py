from app.currency_utils import parse_rupees


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        cents = parse_rupees(expense["amount"])
        participants = expense["participants"] or list(members)
        whole_rupees, paisa = divmod(cents, 100)
        base_rupees, rupee_remainder = divmod(whole_rupees, len(participants))
        base_paisa, paisa_remainder = divmod(paisa, len(participants))

        balances[expense["payer"]] += cents
        for index, person in enumerate(participants):
            share = base_rupees * 100 + base_paisa
            share += 100 if index < rupee_remainder else 0
            share += 1 if index < paisa_remainder else 0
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
        transfers.append(
            {
                "from": debtor,
                "to": creditor,
                "amount": f"{paid // 100}.{paid % 100:02d}",
            }
        )
        owed -= paid
        due -= paid
        debtors[i] = (debtor, owed)
        creditors[j] = (creditor, due)
        if owed == 0:
            i += 1
        if due == 0:
            j += 1
    return transfers
