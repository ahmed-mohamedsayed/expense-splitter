"""Money arithmetic and the settle-up algorithm.

Money is Decimal with two places, never float. Splitting 100.00 three ways is
33.34 + 33.33 + 33.33: the remainder goes to the first members, one cent each,
so the parts always add back up to the total.
"""
from decimal import Decimal, ROUND_HALF_UP

TWO_PLACES = Decimal("0.01")


def money(value):
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def split_equal(total, count):
    """Split `total` into `count` parts that add up to exactly `total`."""
    if count <= 0:
        raise ValueError("cannot split between zero people")
    cents = int((money(total) * 100).to_integral_value(rounding=ROUND_HALF_UP))
    base, remainder = divmod(cents, count)
    return [Decimal(base + (1 if index < remainder else 0)) / 100 for index in range(count)]


def settle_up(balances):
    """Turn net balances into the smallest sensible list of payments.

    Positive means "is owed", negative means "owes". Greedy largest-debtor to
    largest-creditor settles n people in at most n-1 payments.
    """
    debtors = sorted(
        [(name, money(-amount)) for name, amount in balances.items() if amount < 0],
        key=lambda pair: (-pair[1], pair[0]),
    )
    creditors = sorted(
        [(name, money(amount)) for name, amount in balances.items() if amount > 0],
        key=lambda pair: (-pair[1], pair[0]),
    )

    transfers = []
    debtor_index = creditor_index = 0
    while debtor_index < len(debtors) and creditor_index < len(creditors):
        debtor, owes = debtors[debtor_index]
        creditor, is_owed = creditors[creditor_index]
        paid = min(owes, is_owed)
        if paid > 0:
            transfers.append({"from": debtor, "to": creditor, "amount": money(paid)})
        debtors[debtor_index] = (debtor, money(owes - paid))
        creditors[creditor_index] = (creditor, money(is_owed - paid))
        if debtors[debtor_index][1] == 0:
            debtor_index += 1
        if creditors[creditor_index][1] == 0:
            creditor_index += 1
    return transfers
