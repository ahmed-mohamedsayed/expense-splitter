from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ExpenseForm, GroupForm, MemberForm
from .models import Expense, Group, Member


def _is_htmx(request):
    return request.headers.get("HX-Request") == "true"


def _panel_context(group, expense_form=None):
    return {
        "group": group,
        "members": group.members.all(),
        "expenses": group.expenses.select_related("payer").prefetch_related("shares__member"),
        "balances": group.balances(),
        "transfers": group.settle_up(),
        "total": group.total_spent(),
        "expense_form": expense_form or ExpenseForm(group),
        "member_form": MemberForm(),
    }


def group_list(request):
    if request.method == "POST":
        form = GroupForm(request.POST)
        if form.is_valid():
            group = form.save()
            return redirect("group-detail", pk=group.pk)
    else:
        form = GroupForm()
    return render(request, "ledger/group_list.html", {"groups": Group.objects.all(), "form": form})


def group_detail(request, pk):
    group = get_object_or_404(Group, pk=pk)
    return render(request, "ledger/group_detail.html", _panel_context(group))


def _panel_response(request, group, status=200, expense_form=None):
    if not _is_htmx(request):
        return redirect("group-detail", pk=group.pk)
    return render(
        request, "ledger/_panel.html", _panel_context(group, expense_form), status=status
    )


@require_POST
def member_add(request, pk):
    group = get_object_or_404(Group, pk=pk)
    form = MemberForm(request.POST)
    if form.is_valid():
        member = form.save(commit=False)
        member.group = group
        member.save()
    return _panel_response(request, group)


@require_POST
def expense_add(request, pk):
    group = get_object_or_404(Group, pk=pk)
    form = ExpenseForm(group, request.POST)
    if form.is_valid():
        try:
            form.build_expense(group)
        except ValueError as error:
            form.add_error(None, str(error))
            return _panel_response(request, group, status=422, expense_form=form)
        return _panel_response(request, group)
    return _panel_response(request, group, status=422, expense_form=form)


@require_POST
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    group = expense.group
    expense.delete()
    return _panel_response(request, group)
