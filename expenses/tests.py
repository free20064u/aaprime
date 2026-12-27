from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from audit_log.models import AuditEvent
from .models import Expense


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ExpenseViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="expense-user",
            email="expense@example.com",
            password="test-password",
        )
        self.client.force_login(user)

    def test_expense_form_saves_expense_and_audit_event(self):
        response = self.client.post(reverse("expenses:expenses"), {
            "description": "Supplier transport",
            "category": Expense.Category.TRANSPORT,
            "amount": "45.50",
            "payment_method": Expense.PaymentMethod.CASH,
        })

        self.assertRedirects(response, reverse("expenses:expenses"))
        expense = Expense.objects.get()
        self.assertEqual(expense.amount, 45.50)
        self.assertEqual(expense.created_by.username, "expense-user")
        self.assertEqual(AuditEvent.objects.filter(category=AuditEvent.Category.EXPENSE).count(), 1)

    def test_expense_charts_use_category_totals_and_recent_daily_totals(self):
        now = timezone.now()
        Expense.objects.create(
            description="Transport today",
            category=Expense.Category.TRANSPORT,
            amount="30.00",
            payment_method=Expense.PaymentMethod.CASH,
            created_at=now,
        )
        Expense.objects.create(
            description="Utilities today",
            category=Expense.Category.UTILITIES,
            amount="10.00",
            payment_method=Expense.PaymentMethod.CASH,
            created_at=now,
        )

        response = self.client.get(reverse("expenses:expenses"))

        self.assertEqual(len(response.context["expense_trend"]), 12)
        self.assertEqual(max(point["height"] for point in response.context["expense_trend"]), 100)
        self.assertIn("#f47b20 0.00% 75.00%", response.context["expense_gradient"])
        self.assertIn("#26a982 75.00% 100.00%", response.context["expense_gradient"])
        self.assertContains(response, 'style="background: conic-gradient(#f47b20 0.00% 75.00%')
        self.assertContains(response, "Last 12 days")
