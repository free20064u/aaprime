from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from audit_log.models import AuditEvent
from .models import CreditAccount, CreditPayment, Customer


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class CreditViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="credit-user",
            email="credit@example.com",
            password="test-password",
        )
        self.client.force_login(user)
        self.customer = Customer.objects.create(name="Credit Customer", phone="0240000000")
        self.account = CreditAccount.objects.create(
            customer=self.customer,
            balance="30.00",
            last_credit_sale=timezone.localdate() - timedelta(days=2),
            due_date=timezone.localdate() + timedelta(days=5),
        )

    def test_payment_reduces_balance_and_rejects_overpayment(self):
        url = reverse("credit:record_payment", args=(self.account.pk,))
        response = self.client.post(url, {
            "amount": "10.00",
            "payment_method": "cash",
        })

        self.assertRedirects(response, reverse("credit:credit"))
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, 20)
        self.assertEqual(CreditPayment.objects.get().amount, 10)
        self.assertEqual(AuditEvent.objects.filter(category=AuditEvent.Category.PAYMENT).count(), 1)

        response = self.client.post(url, {
            "amount": "25.00",
            "payment_method": "cash",
        })

        self.assertEqual(response.status_code, 200)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, 20)

    def test_customer_form_adds_customer(self):
        response = self.client.post(reverse("credit:customer_create"), {
            "name": "Another Customer",
            "phone": "0200000000",
            "location": "Asankare",
        })

        self.assertRedirects(response, reverse("credit:credit"))
        self.assertTrue(Customer.objects.filter(name="Another Customer").exists())

    def test_credit_list_groups_multiple_open_accounts_for_a_customer(self):
        CreditAccount.objects.create(
            customer=self.customer,
            balance="20.00",
            last_credit_sale=timezone.localdate(),
            due_date=timezone.localdate() + timedelta(days=10),
        )

        response = self.client.get(reverse("credit:credit"))

        self.assertEqual(len(response.context["credits"]), 1)
        customer_credit = response.context["credits"][0]
        self.assertEqual(customer_credit.pk, self.customer.pk)
        self.assertEqual(customer_credit.balance, 50)
        self.assertContains(response, "50.00")
        self.assertContains(response, reverse("credit:customer_credit_detail", args=(self.customer.pk,)))

    def test_customer_credit_detail_lists_each_credit_sale(self):
        second_account = CreditAccount.objects.create(
            customer=self.customer,
            balance="20.00",
            last_credit_sale=timezone.localdate(),
            due_date=timezone.localdate() + timedelta(days=10),
        )

        response = self.client.get(reverse("credit:customer_credit_detail", args=(self.customer.pk,)))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["accounts"]), [self.account, second_account])
        self.assertContains(response, reverse("credit:record_payment", args=(self.account.pk,)))
        self.assertContains(response, reverse("credit:record_payment", args=(second_account.pk,)))
