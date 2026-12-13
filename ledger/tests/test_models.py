from decimal import Decimal

import pytest

from ledger.models import Expense, Group, Member

pytestmark = pytest.mark.django_db


@pytest.fixture
def group():
    group = Group.objects.create(name="Weekend", currency="EGP")
    for name in ["Sara", "Omar", "Nadia"]:
        Member.objects.create(group=group, name=name)
    return group


def members(group):
    """Members are ordered by name, so address them by name, not by position."""
    return {member.name: member for member in group.members.all()}


def test_equal_split_creates_shares_that_add_up(group):
    people = members(group)
    expense = Expense.record(group, "Dinner", Decimal("100.00"), people["Sara"], list(people.values()))

    shares = list(expense.shares.all())
    assert len(shares) == 3
    assert sum(share.amount for share in shares) == Decimal("100.00")


def test_exact_split_must_add_up(group):
    people = members(group)
    with pytest.raises(ValueError):
        Expense.record(
            group,
            "Tickets",
            Decimal("100.00"),
            people["Sara"],
            list(people.values()),
            exact={"Sara": Decimal("50.00"), "Omar": Decimal("40.00"), "Nadia": Decimal("5.00")},
        )


def test_exact_split_is_stored_as_given(group):
    people = members(group)
    expense = Expense.record(
        group,
        "Tickets",
        Decimal("100.00"),
        people["Sara"],
        list(people.values()),
        exact={"Sara": Decimal("50.00"), "Omar": Decimal("40.00"), "Nadia": Decimal("10.00")},
    )
    assert {share.member.name: share.amount for share in expense.shares.all()} == {
        "Sara": Decimal("50.00"),
        "Omar": Decimal("40.00"),
        "Nadia": Decimal("10.00"),
    }


def test_payer_must_be_one_of_the_participants(group):
    people = members(group)
    with pytest.raises(ValueError):
        Expense.record(
            group, "Dinner", Decimal("30.00"), people["Sara"], [people["Omar"], people["Nadia"]]
        )


def test_amount_must_be_positive(group):
    people = members(group)
    with pytest.raises(ValueError):
        Expense.record(group, "Refund", Decimal("0.00"), people["Sara"], list(people.values()))


def test_balances_add_up_to_zero(group):
    people = members(group)
    Expense.record(group, "Dinner", Decimal("90.00"), people["Sara"], list(people.values()))
    Expense.record(group, "Taxi", Decimal("30.00"), people["Omar"], [people["Sara"], people["Omar"]])

    balances = group.balances()
    # Sara paid 90 and owes 30 (dinner) + 15 (taxi); Omar paid 30 and owes 30 + 15.
    assert balances["Sara"] == Decimal("45.00")
    assert balances["Omar"] == Decimal("-15.00")
    assert balances["Nadia"] == Decimal("-30.00")
    assert sum(balances.values()) == Decimal("0.00")


def test_group_settle_up_clears_every_balance(group):
    people = members(group)
    Expense.record(group, "Dinner", Decimal("100.00"), people["Sara"], list(people.values()))

    transfers = group.settle_up()
    assert {t["to"] for t in transfers} == {"Sara"}
    assert sum(t["amount"] for t in transfers) == Decimal("66.67")
