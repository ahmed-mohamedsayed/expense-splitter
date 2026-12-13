# Expense splitter

A shared-expense ledger for a group of people: who paid, who owes what, and the
shortest list of payments that settles everything. Django plus HTMX, so every
action - adding a member, adding an expense, deleting one - swaps a server
rendered fragment and nothing else.

```
Dinner      100.00  paid by Sara   split 3 ways -> 33.34 / 33.33 / 33.33
Balances    Sara +66.67   Nadia -33.34   Omar -33.33
Settle up   Nadia pays Sara 33.34
            Omar  pays Sara 33.33
```

## The two hard parts

**Money that adds up.** Amounts are `Decimal`, never float. Splitting 100.00 three
ways is not 33.333...: it is 33.34 + 33.33 + 33.33, with the odd cent going to the
first people in the list. `split_equal` divides in integer cents and hands the
remainder out one cent at a time, so the parts always sum back to the total -
`test_split_equal_never_loses_a_cent` checks that across a range of amounts and
group sizes. Exact splits are allowed too, and are rejected unless they add up to
the total exactly.

**The shortest list of payments.** If four people owe each other in a chain, you
do not need six payments, and nobody wants to send three transfers. `settle_up`
takes the net balance per person and greedily matches the largest debtor with the
largest creditor until everyone is at zero. That settles n people in at most n-1
payments, which is the best a greedy pass can promise, and it is easy to explain
in a review: biggest debt first, pay as much as possible, move on.

## Data model

```
Group     name, currency
Member    group, name                     (unique per group)
Expense   group, description, amount, payer, spent_on
Share     expense, member, amount          (one per participant)
```

Balances are not stored. They are computed from the expenses and shares every
time the page renders: `paid - owed` per member. That keeps the ledger honest -
there is no cached number that can drift from the rows.

## Screens

| Page | What it does |
| --- | --- |
| `/` | Group list with totals, and a create form |
| `/groups/<id>/` | Members, balances, settle-up plan, expenses, add-expense form |
| `POST /groups/<id>/members/` | Add a member, returns the panel |
| `POST /groups/<id>/expenses/` | Add an expense (equal or exact split), returns the panel; a bad split comes back as 422 with the error inline |
| `POST /expenses/<id>/delete/` | Remove an expense, returns the panel |

## Running it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

The seed command builds "Alexandria weekend" with four people, three expenses
(one of them an exact split) and a settle-up plan waiting on the page.

## Tests

```bash
pytest
```

24 tests:

- money: the remainder distribution, a clean division, no cent lost across five
  totals and seven people, rounding, and splitting with nobody in the group;
- settle-up: one debtor and one creditor, nothing to do when everyone is even,
  four people settled in at most three payments with all balances at zero after
  replaying the transfers, and the largest debtor going first;
- the model: equal and exact splits stored correctly, an exact split that does not
  add up rejected, payer outside the split rejected, a zero amount rejected,
  balances summing to zero, and the group-level settle-up;
- the views: creating a group, the panel rendering, adding a member and an
  expense over HTMX (fragment, not a full page), an exact split that does not add
  up returning 422, and deleting an expense.

## Layout

```
config/                 settings, urls
ledger/money.py         Decimal helpers, split_equal, settle_up
ledger/models.py        Group, Member, Expense, Share, balances
ledger/views.py         group list/detail, HTMX endpoints
ledger/templates/       base, list, detail, panel
ledger/tests/           money, model, view tests
```

## What I would do next

- Multi-currency groups with a rate per expense.
- "Who owes whom" history so a settled month can be archived and a new one started.
- A read-only share link per group, for people who do not want an account.

## بالعربي

برنامج لتقسيم المصاريف بين مجموعة أشخاص، بـ Django وHTMX. بتحط مين دفع إيه، والبرنامج بيحسب رصيد كل واحد، وبعدين بيطلع أقل عدد تحويلات ممكنة عشان الكل يخلص على صفر.

حاجتين فيهم الشغل الحقيقي: الأول الفلوس، كلها `Decimal` مش float، وتقسيم 100 جنيه على ثلاثة بيطلع 33.34 و33.33 و33.33، والقرش الزيادة بيروح لأول واحد في القائمة، والمجموع دايمًا بيرجع للرقم الأصلي. التاني خطة التسوية: بترتب المدينين والدائنين من الأكبر للأصغر وتقفل أكبر مدين مع أكبر دائن، فالعدد بيبقى على الأكثر عدد الأشخاص ناقص واحد.

التشغيل:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

الاختبارات بـ `pytest` (24 اختبار).
