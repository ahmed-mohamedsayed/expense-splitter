from decimal import Decimal, InvalidOperation

from django import forms

from .models import Expense, Group, Member


class GroupForm(forms.ModelForm):
    class Meta:
        model = Group
        fields = ["name", "currency"]
        widgets = {"name": forms.TextInput(attrs={"placeholder": "Trip to Alexandria"})}


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ["name"]
        widgets = {"name": forms.TextInput(attrs={"placeholder": "Name"})}


class ExpenseForm(forms.Form):
    description = forms.CharField(max_length=200)
    amount = forms.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    payer = forms.ModelChoiceField(queryset=Member.objects.none())
    participants = forms.ModelMultipleChoiceField(
        queryset=Member.objects.none(), widget=forms.CheckboxSelectMultiple
    )
    split_mode = forms.ChoiceField(
        choices=[("equal", "Split equally"), ("exact", "Exact amounts")],
        initial="equal",
    )
    exact = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Sara 30.00\nOmar 20.50"}),
        help_text="Only for exact splits: one 'Name amount' per line.",
    )
    spent_on = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, group, *args, **kwargs):
        super().__init__(*args, **kwargs)
        members = group.members.all()
        self.fields["payer"].queryset = members
        self.fields["participants"].queryset = members

    def clean(self):
        cleaned = super().clean()
        participants = list(cleaned.get("participants") or [])
        payer = cleaned.get("payer")
        if payer and participants and payer not in participants:
            self.add_error("payer", "The payer has to be one of the people sharing the cost.")
        if cleaned.get("split_mode") == "exact":
            exact = self._parse_exact(cleaned.get("exact", ""))
            if isinstance(exact, str):
                self.add_error("exact", exact)
            else:
                cleaned["exact_shares"] = exact
        return cleaned

    def _parse_exact(self, raw):
        shares = {}
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.rsplit(None, 1)
            if len(parts) != 2:
                return f"Could not read the line {line!r}; expected 'Name amount'."
            name, amount = parts
            try:
                shares[name.strip()] = Decimal(amount)
            except InvalidOperation:
                return f"{amount!r} is not a number."
        if not shares:
            return "Add one line per person for an exact split."
        return shares

    def build_expense(self, group):
        cleaned = self.cleaned_data
        exact = cleaned.get("exact_shares") if cleaned.get("split_mode") == "exact" else None
        return Expense.record(
            group=group,
            description=cleaned["description"],
            amount=cleaned["amount"],
            payer=cleaned["payer"],
            participants=list(cleaned["participants"]),
            exact=exact,
            spent_on=cleaned.get("spent_on"),
        )
