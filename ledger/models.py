from decimal import Decimal

from django.db import models
from django.utils import timezone

from .money import money, settle_up, split_equal


class Group(models.Model):
    name = models.CharField(max_length=120)
    currency = models.CharField(max_length=3, default="EGP")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name

    def balances(self):
        """Net per member: what they paid minus what they owe."""
        result = {member.name: Decimal("0.00") for member in self.members.all()}
        expenses = self.expenses.select_related("payer").prefetch_related("shares__member")
        for expense in expenses:
            result[expense.payer.name] = result.get(expense.payer.name, Decimal("0.00")) + expense.amount
            for share in expense.shares.all():
                result[share.member.name] = result.get(share.member.name, Decimal("0.00")) - share.amount
        return {name: money(value) for name, value in result.items()}

    def settle_up(self):
        return settle_up(self.balances())

    def total_spent(self):
        return sum((expense.amount for expense in self.expenses.all()), Decimal("0.00"))


class Member(models.Model):
    group = models.ForeignKey(Group, related_name="members", on_delete=models.CASCADE)
    name = models.CharField(max_length=80)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["group", "name"], name="unique_member_per_group")
        ]

    def __str__(self):
        return self.name


class Expense(models.Model):
    group = models.ForeignKey(Group, related_name="expenses", on_delete=models.CASCADE)
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payer = models.ForeignKey(Member, related_name="paid_expenses", on_delete=models.PROTECT)
    spent_on = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-spent_on", "-id"]

    def __str__(self):
        return f"{self.description} ({self.amount})"

    @classmethod
    def record(cls, group, description, amount, payer, participants, exact=None, spent_on=None):
        """Create an expense and its shares.

        `participants` is a list of Member. With `exact` (a dict name -> Decimal)
        the amounts are taken as given and must add up to the total; otherwise the
        amount is split equally with the remainder going to the first members.
        """
        amount = money(amount)
        if amount <= 0:
            raise ValueError("amount must be positive")
        if not participants:
            raise ValueError("pick at least one person to split with")
        if payer not in participants:
            raise ValueError("the payer has to be one of the people sharing the cost")

        if exact is not None:
            parts = [money(exact[member.name]) for member in participants]
            if any(part < 0 for part in parts):
                raise ValueError("a share cannot be negative")
            if sum(parts) != amount:
                raise ValueError("the exact shares must add up to the total")
        else:
            parts = split_equal(amount, len(participants))

        expense = cls.objects.create(
            group=group,
            description=description,
            amount=amount,
            payer=payer,
            spent_on=spent_on or timezone.localdate(),
        )
        for member, part in zip(participants, parts):
            Share.objects.create(expense=expense, member=member, amount=part)
        return expense


class Share(models.Model):
    expense = models.ForeignKey(Expense, related_name="shares", on_delete=models.CASCADE)
    member = models.ForeignKey(Member, related_name="shares", on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["expense", "member"], name="one_share_per_member")
        ]

    def __str__(self):
        return f"{self.member.name} {self.amount}"
