import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from audit_log.models import AuditEvent
from credit.models import CreditAccount, Customer
from inventory.models import StockMovement
from products.models import Category, Product
from shop_settings.models import ShopSettings
from team.models import TeamMember
from .models import Sale


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SaleCheckoutTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="sales-user",
            email="sales@example.com",
            password="test-password",
        )
        TeamMember.objects.create(
            email=user.email,
            name="Sales User",
            role=TeamMember.Role.ADMIN,
            user=user,
        )
        self.client.force_login(user)
        category = Category.objects.create(name="Water", slug="water")
        self.product = Product.objects.create(
            name="Sample Water",
            category=category,
            selling_price="3.00",
            cost_price="2.00",
            stock_quantity=4,
            is_stocked=True,
        )

    def checkout_data(self, method="cash", customer=""):
        return {
            "items": json.dumps([{"product_id": self.product.pk, "quantity": 2}]),
            "customer": customer,
            "payment_method": method,
            "discount": "0.00",
        }

    def test_cash_sale_persists_items_and_reduces_stock(self):
        response = self.client.post(reverse("sales:pos"), self.checkout_data())

        self.assertRedirects(response, reverse("sales:pos"))
        sale = Sale.objects.get()
        self.product.refresh_from_db()
        self.assertEqual(sale.total, 6)
        self.assertEqual(sale.items.get().product_name, self.product.name)
        self.assertEqual(self.product.stock_quantity, 2)
        self.assertEqual(StockMovement.objects.get(sale=sale).quantity_change, -2)
        self.assertEqual(AuditEvent.objects.filter(category=AuditEvent.Category.SALE).count(), 1)

    def test_pos_displays_cash_received_and_change_controls(self):
        response = self.client.get(reverse("sales:pos"))

        self.assertContains(response, "Amount received (GHC)")
        self.assertContains(response, "Change due")

    def test_credit_sale_requires_customer_and_creates_account(self):
        response = self.client.post(
            reverse("sales:pos"),
            self.checkout_data(method=Sale.PaymentMethod.CREDIT),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Select a customer for a credit sale.")
        self.assertFalse(Sale.objects.exists())

        customer = Customer.objects.create(name="Credit Customer")
        response = self.client.post(
            reverse("sales:pos"),
            self.checkout_data(method=Sale.PaymentMethod.CREDIT, customer=customer.pk),
        )

        self.assertRedirects(response, reverse("sales:pos"))
        account = CreditAccount.objects.get(customer=customer)
        self.assertEqual(account.balance, 6)

    def test_credit_sale_without_customer_is_rejected_by_database_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Sale.objects.create(
                    payment_method=Sale.PaymentMethod.CREDIT,
                    status=Sale.Status.CREDIT,
                    subtotal="6.00",
                    total="6.00",
                    created_at=timezone.now(),
                )

    def test_credit_sale_uses_configured_due_period(self):
        ShopSettings.objects.create(pk=1, credit_due_days=14)
        customer = Customer.objects.create(name="Terms Customer")

        response = self.client.post(
            reverse("sales:pos"),
            self.checkout_data(method=Sale.PaymentMethod.CREDIT, customer=customer.pk),
        )

        self.assertRedirects(response, reverse("sales:pos"))
        self.assertEqual(
            CreditAccount.objects.get(customer=customer).due_date,
            timezone.localdate() + timedelta(days=14),
        )

    def test_receipts_pages_include_shared_side_menu_context(self):
        self.client.post(reverse("sales:pos"), self.checkout_data())
        sale = Sale.objects.get()

        for url in (
            reverse("sales:receipts_list"),
            reverse("sales:receipt_detail", args=(sale.reference,)),
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["page"], "receipts")
            self.assertTrue(response.context["nav_items"])
            self.assertContains(response, reverse("dashboard:dashboard"))
            self.assertContains(response, reverse("products:products"))
            self.assertContains(response, f'class="nav-link active"')
