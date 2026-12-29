from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse

from audit_log.models import AuditEvent
from products.models import Category, Product
from .models import StockMovement


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class StockAdjustmentTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="stock-user",
            email="stock@example.com",
            password="test-password",
        )
        self.client.force_login(user)
        category = Category.objects.create(name="Water", slug="water")
        self.product = Product.objects.create(
            name="Sample Water",
            category=category,
            selling_price="3.00",
            cost_price="2.00",
            stock_quantity=5,
            is_stocked=True,
        )

    def test_unstocked_product_is_omitted_from_inventory_and_low_stock_counts(self):
        unstocked_product = Product.objects.create(
            name="Catalogue Only Water",
            category=self.product.category,
            selling_price="2.00",
        )

        response = self.client.get(reverse("inventory:inventory"))

        visible_ids = {product.pk for product in response.context["products"]}
        self.assertIn(self.product.pk, visible_ids)
        self.assertNotIn(unstocked_product.pk, visible_ids)
        self.assertEqual(response.context["low_stock_count"], 1)

    def test_unstocked_product_is_selectable_and_adding_stock_tracks_it(self):
        unstocked_product = Product.objects.create(
            name="Catalogue Only Water",
            category=self.product.category,
            selling_price="2.00",
        )

        form_response = self.client.get(reverse("inventory:adjust_stock"))
        product_choices = list(form_response.context["form"].fields["product"].queryset)
        self.assertIn(unstocked_product, product_choices)

        response = self.client.post(reverse("inventory:adjust_stock"), {
            "product": unstocked_product.pk,
            "direction": "add",
            "quantity": 3,
            "reason": "Supplier delivery",
        })

        self.assertRedirects(response, reverse("inventory:inventory"))
        unstocked_product.refresh_from_db()
        self.assertEqual(unstocked_product.stock_quantity, 3)
        self.assertTrue(unstocked_product.is_stocked)
        self.assertEqual(StockMovement.objects.get(product=unstocked_product).quantity_change, 3)

    def test_adjustment_updates_stock_and_rejects_negative_inventory(self):
        url = reverse("inventory:adjust_stock")
        response = self.client.post(url, {
            "product": self.product.pk,
            "direction": "add",
            "quantity": 3,
            "reason": "Supplier delivery",
        })

        self.assertRedirects(response, reverse("inventory:inventory"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)
        self.assertEqual(StockMovement.objects.get().quantity_change, 3)
        self.assertEqual(AuditEvent.objects.filter(category=AuditEvent.Category.INVENTORY).count(), 1)

        response = self.client.post(url, {
            "product": self.product.pk,
            "direction": "remove",
            "quantity": 9,
            "reason": "Damaged stock",
        })

        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)

    def test_inventory_search_finds_stocked_items_on_later_pages(self):
        for index in range(1, 12):
            Product.objects.create(
                name=f"Alpha Drink {index:02d}",
                category=self.product.category,
                selling_price="3.00",
                stock_quantity=5,
                is_stocked=True,
            )
        target = Product.objects.create(
            name="Zebra Tonic",
            category=self.product.category,
            selling_price="4.00",
            stock_quantity=5,
            is_stocked=True,
        )

        response = self.client.get(reverse("inventory:inventory"), {"q": "zebra"})

        self.assertEqual(list(response.context["products"]), [target])
        self.assertEqual(response.context["product_count"], 13)

    def test_inventory_edit_link_targets_adjust_stock_for_product(self):
        response = self.client.get(reverse("inventory:inventory"))

        self.assertContains(
            response,
            f'href="{reverse("inventory:adjust_stock")}?product={self.product.pk}"',
        )

    def test_adjust_stock_updates_price_when_decreasing_stock(self):
        response = self.client.post(reverse("inventory:adjust_stock"), {
            "product": self.product.pk,
            "direction": "remove",
            "quantity": 2,
            "reason": "Damaged packs",
            "cost_price": "2.50",
            "selling_price": "4.00",
        })

        self.assertRedirects(response, reverse("inventory:inventory"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertEqual(str(self.product.cost_price), "2.50")
        self.assertEqual(str(self.product.selling_price), "4.00")
        self.assertEqual(StockMovement.objects.get(product=self.product).quantity_change, -2)

    def test_adjust_stock_allows_price_update_without_changing_quantity(self):
        response = self.client.post(reverse("inventory:adjust_stock"), {
            "product": self.product.pk,
            "direction": "add",
            "quantity": 0,
            "reason": "",
            "cost_price": "2.20",
            "selling_price": "3.50",
        })

        self.assertRedirects(response, reverse("inventory:inventory"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)
        self.assertEqual(str(self.product.cost_price), "2.20")
        self.assertEqual(str(self.product.selling_price), "3.50")
        self.assertEqual(StockMovement.objects.count(), 0)
        self.assertEqual(AuditEvent.objects.filter(title="Product price updated").count(), 1)

    def test_adjust_stock_requires_reason_when_quantity_changes(self):
        response = self.client.post(reverse("inventory:adjust_stock"), {
            "product": self.product.pk,
            "direction": "add",
            "quantity": 2,
            "reason": "",
            "cost_price": "2.00",
            "selling_price": "3.00",
        })

        self.assertEqual(response.status_code, 200)
        self.assertIn("reason", response.context["form"].errors)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)
