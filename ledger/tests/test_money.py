from decimal import Decimal

import pytest

from ledger.money import money, settle_up, split_equal


def test_split_equal_puts_the_remainder_on_the_first_members():
    parts = split_equal(Decimal("100.00"), 3)
    assert parts == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]
    assert sum(parts) == Decimal("100.00")


def test_split_equal_handles_a_clean_division():
    assert split_equal(Decimal("90.00"), 3) == [Decimal("30.00")] * 3


def test_split_equal_never_loses_a_cent():
    for total in ("0.01", "0.10", "99.99", "1234.56", "7.00"):
        parts = split_equal(Decimal(total), 7)
        assert sum(parts) == Decimal(total)


def test_split_equal_needs_someone_to_split_with():
    with pytest.raises(ValueError):
        split_equal(Decimal("10.00"), 0)


def test_money_rounds_to_two_places():
    assert money("10.005") == Decimal("10.01")
    assert money(Decimal("3")) == Decimal("3.00")


def test_settle_up_matches_one_debtor_with_one_creditor():
    transfers = settle_up({"Sara": Decimal("50.00"), "Omar": Decimal("-50.00")})
    assert transfers == [{"from": "Omar", "to": "Sara", "amount": Decimal("50.00")}]


def test_settle_up_needs_no_payment_when_everyone_is_even():
    assert settle_up({"Sara": Decimal("0.00"), "Omar": Decimal("0.00")}) == []


def test_settle_up_settles_everybody_in_at_most_n_minus_one_payments():
    balances = {
        "Sara": Decimal("120.00"),
        "Omar": Decimal("-70.00"),
        "Nadia": Decimal("-30.00"),
        "Youssef": Decimal("-20.00"),
    }
    transfers = settle_up(balances)

    assert len(transfers) <= len(balances) - 1
    net = dict(balances)
    for transfer in transfers:
        net[transfer["from"]] += transfer["amount"]
        net[transfer["to"]] -= transfer["amount"]
    assert all(value == 0 for value in net.values())


def test_settle_up_uses_the_largest_debtor_first():
    balances = {
        "Big": Decimal("-100.00"),
        "Small": Decimal("-1.00"),
        "Creditor": Decimal("101.00"),
    }
    transfers = settle_up(balances)
    assert transfers[0]["from"] == "Big"
    assert transfers[0]["amount"] == Decimal("100.00")
