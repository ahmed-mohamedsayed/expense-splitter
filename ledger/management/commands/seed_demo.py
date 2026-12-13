from decimal import Decimal

from django.core.management.base import BaseCommand

from ledger.models import Expense, Group, Member


class Command(BaseCommand):
    help = "Seed a demo group with expenses"

    def handle(self, *args, **options):
        Group.objects.all().delete()
        group = Group.objects.create(name="Alexandria weekend", currency="EGP")
        names = ["Sara", "Omar", "Nadia", "Youssef"]
        members = {name: Member.objects.create(group=group, name=name) for name in names}

        Expense.record(
            group,
            "Apartment for two nights",
            Decimal("2400.00"),
            members["Sara"],
            list(members.values()),
        )
        Expense.record(
            group,
            "Seafood dinner",
            Decimal("760.50"),
            members["Omar"],
            [members["Sara"], members["Omar"], members["Nadia"]],
        )
        Expense.record(
            group,
            "Train tickets",
            Decimal("480.00"),
            members["Nadia"],
            list(members.values()),
            exact={
                "Sara": Decimal("150.00"),
                "Omar": Decimal("150.00"),
                "Nadia": Decimal("90.00"),
                "Youssef": Decimal("90.00"),
            },
        )
        self.stdout.write(
            f"seeded {group.name}: {group.members.count()} members, {group.expenses.count()} expenses"
        )
