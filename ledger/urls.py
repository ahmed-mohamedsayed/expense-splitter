from django.urls import path

from . import views

urlpatterns = [
    path("", views.group_list, name="group-list"),
    path("groups/<int:pk>/", views.group_detail, name="group-detail"),
    path("groups/<int:pk>/members/", views.member_add, name="member-add"),
    path("groups/<int:pk>/expenses/", views.expense_add, name="expense-add"),
    path("expenses/<int:pk>/delete/", views.expense_delete, name="expense-delete"),
]
