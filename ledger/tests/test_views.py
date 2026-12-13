from decimal import Decimal

import pytest
from django.urls import reverse

from ledger.models import Expense, Group, Member

pytestmark = pytest.mark.django_db


@pytest.fixture
def group():
    group = Group.objects.create(name="Weekend", currency="EGP")
    for name in ["Sara", "Omar"]:
        Member.objects.create(group=group, name=name)
    return group


def test_create_a_group(client):
    response = client.post(reverse("group-list"), {"name": "Flatmates", "currency": "EGP"})
    assert response.status_code == 302
    assert Group.objects.filter(name="Flatmates").exists()


def test_group_page_shows_balances_and_settle_up(client, group):
    response = client.get(reverse("group-detail", args=[group.pk]))
    assert response.status_code == 200
    assert b"Settle up" in response.content
    assert b"Nothing to settle" in response.content


def test_add_member_through_htmx_returns_the_panel(client, group):
    response = client.post(
        reverse("member-add", args=[group.pk]), {"name": "Nadia"}, HTTP_HX_REQUEST="true"
    )
    assert response.status_code == 200
    assert b"Nadia" in response.content
    assert b"<html" not in response.content
    assert group.members.count() == 3


def test_add_expense_through_htmx(client, group):
    sara, omar = group.members.all()
    response = client.post(
        reverse("expense-add", args=[group.pk]),
        {
            "description": "Dinner",
            "amount": "100.00",
            "payer": sara.pk,
            "participants": [sara.pk, omar.pk],
            "split_mode": "equal",
            "exact": "",
            "spent_on": "",
        },
        HTTP_HX_REQUEST="true",
    )
    assert response.status_code == 200
    assert b"Dinner" in response.content
    assert b"50.00" in response.content
    expense = Expense.objects.get()
    assert expense.amount == Decimal("100.00")


def test_exact_split_that_does_not_add_up_is_rejected(client, group):
    sara, omar = group.members.all()
    response = client.post(
        reverse("expense-add", args=[group.pk]),
        {
            "description": "Tickets",
            "amount": "100.00",
            "payer": sara.pk,
            "participants": [sara.pk, omar.pk],
            "split_mode": "exact",
            "exact": "Sara 50.00\nOmar 20.00",
            "spent_on": "",
        },
        HTTP_HX_REQUEST="true",
    )
    assert response.status_code == 422
    assert b"add up to the total" in response.content
    assert Expense.objects.count() == 0


def test_exact_split_that_adds_up_is_accepted(client, group):
    sara, omar = group.members.all()
    response = client.post(
        reverse("expense-add", args=[group.pk]),
        {
            "description": "Tickets",
            "amount": "100.00",
            "payer": sara.pk,
            "participants": [sara.pk, omar.pk],
            "split_mode": "exact",
            "exact": "Sara 60.00\nOmar 40.00",
            "spent_on": "",
        },
        HTTP_HX_REQUEST="true",
    )
    assert response.status_code == 200
    assert Expense.objects.count() == 1


def test_payer_outside_the_split_is_rejected(client, group):
    sara, omar = group.members.all()
    response = client.post(
        reverse("expense-add", args=[group.pk]),
        {
            "description": "Dinner",
            "amount": "40.00",
            "payer": sara.pk,
            "participants": [omar.pk],
            "split_mode": "equal",
            "exact": "",
            "spent_on": "",
        },
        HTTP_HX_REQUEST="true",
    )
    assert response.status_code == 422
    assert Expense.objects.count() == 0


def test_delete_an_expense(client, group):
    sara, omar = group.members.all()
    expense = Expense.record(group, "Dinner", Decimal("60.00"), sara, [sara, omar])

    response = client.post(
        reverse("expense-delete", args=[expense.pk]), HTTP_HX_REQUEST="true"
    )
    assert response.status_code == 200
    assert Expense.objects.count() == 0
