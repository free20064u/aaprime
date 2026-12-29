from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from products.models import Product
from sales.models import Sale
from team.models import TeamMember

User = get_user_model()


def create_user_with_role(email, role):
    user = User.objects.create_user(email=email, password="test-password")
    TeamMember.objects.create(
        email=email,
        name=email.split("@")[0].replace(".", " ").title(),
        role=role,
        user=user,
    )
    return user


class RoleAccessTests(TestCase):
    def setUp(self):
        self.admin = create_user_with_role("admin@example.com", TeamMember.Role.ADMIN)
        self.owner = create_user_with_role("owner@example.com", TeamMember.Role.OWNER)
        self.salesperson = create_user_with_role(
            "sales@example.com", TeamMember.Role.SALESPERSON
        )

    def test_salesperson_can_use_pos(self):
        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("sales:pos"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Complete sale")

    def test_salesperson_sees_only_pos_in_navigation(self):
        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("sales:pos"))
        self.assertContains(response, ">Sales / POS<")
        self.assertNotContains(response, ">Reports<")
        self.assertNotContains(response, ">Users & Roles<")
        self.assertNotContains(response, ">Settings<")

    def test_salesperson_cannot_access_owner_or_admin_pages(self):
        self.client.force_login(self.salesperson)
        routes = (
            "dashboard:dashboard",
            "products:products",
            "products:categories",
            "products:create",
            "inventory:inventory",
            "credit:credit",
            "expenses:expenses",
            "reports:reports",
            "sales:receipts_list",
            "team:users",
            "audit_log:audit",
            "shop_settings:settings",
        )
        for route_name in routes:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 403)

    def test_salesperson_cannot_submit_admin_actions(self):
        self.client.force_login(self.salesperson)
        response = self.client.post(
            reverse("products:create"),
            {"name": "Blocked Product", "selling_price": "1.00", "cost_price": "0.50"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Product.objects.filter(name="Blocked Product").exists())

    def test_admin_and_owner_can_access_full_workspace(self):
        routes = (
            "dashboard:dashboard",
            "products:products",
            "inventory:inventory",
            "credit:credit",
            "expenses:expenses",
            "reports:reports",
            "sales:receipts_list",
            "team:users",
            "audit_log:audit",
            "shop_settings:settings",
        )
        for user in (self.admin, self.owner):
            for route_name in routes:
                with self.subTest(user=user.email, route=route_name):
                    self.client.force_login(user)
                    response = self.client.get(reverse(route_name))
                    self.assertEqual(response.status_code, 200)

    def test_salesperson_is_redirected_to_pos_after_login(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "sales@example.com", "password": "test-password"},
        )
        self.assertRedirects(response, reverse("sales:pos"))

    def test_inactive_team_member_is_blocked(self):
        member = TeamMember.objects.get(user=self.salesperson)
        member.is_active = False
        member.save()
        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("sales:pos"))
        self.assertEqual(response.status_code, 403)

    def test_salesperson_cannot_access_django_admin(self):
        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 403)

    def test_salesperson_can_access_receipts(self):
        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("sales:receipts_list"))
        self.assertEqual(response.status_code, 200)

    def test_salesperson_sees_only_own_receipts(self):
        from sales.models import SaleItem
        from products.models import Category, Product

        other_user = create_user_with_role(
            "other@example.com", TeamMember.Role.SALESPERSON
        )
        category = Category.objects.create(name="Drinks", slug="drinks")
        product = Product.objects.create(
            name="Test Drink",
            category=category,
            selling_price="20.00",
            cost_price="10.00",
            stock_quantity=10,
            is_stocked=True,
            is_active=True,
        )

        own_sale = Sale.objects.create(
            cashier=self.salesperson,
            payment_method=Sale.PaymentMethod.CASH,
            subtotal="50.00",
            total="50.00",
            status=Sale.Status.COMPLETED,
            created_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
        )
        other_sale = Sale.objects.create(
            cashier=other_user,
            payment_method=Sale.PaymentMethod.CASH,
            subtotal="500.00",
            total="500.00",
            status=Sale.Status.COMPLETED,
            created_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
        )
        SaleItem.objects.create(
            sale=other_sale,
            product=product,
            product_name=product.name,
            quantity=10,
            unit_price="20.00",
            unit_cost="10.00",
        )

        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("sales:receipts_list"))
        self.assertEqual(response.status_code, 200)
        references = [s["reference"] for s in response.context["sales"]]
        self.assertIn(own_sale.reference, references)
        self.assertNotIn(other_sale.reference, references)

        response = self.client.get(reverse("sales:receipt_detail", args=(other_sale.reference,)))
        self.assertEqual(response.status_code, 404)

    def test_salesperson_can_access_reports(self):
        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("reports:reports"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your Sales")
        self.assertNotContains(response, "Total Revenue")
        self.assertNotContains(response, "Total Profit")
        self.assertNotContains(response, "Total Expenses")

    def test_salesperson_reports_only_show_own_sales(self):
        from sales.models import SaleItem
        from products.models import Category, Product

        other_user = create_user_with_role(
            "other@example.com", TeamMember.Role.SALESPERSON
        )
        category = Category.objects.create(name="Drinks", slug="drinks")
        product = Product.objects.create(
            name="Test Drink",
            category=category,
            selling_price="20.00",
            cost_price="10.00",
            stock_quantity=10,
            is_stocked=True,
            is_active=True,
        )

        Sale.objects.create(
            cashier=self.salesperson,
            payment_method=Sale.PaymentMethod.CASH,
            subtotal="50.00",
            total="50.00",
            status=Sale.Status.COMPLETED,
            created_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
        )
        other_sale = Sale.objects.create(
            cashier=other_user,
            payment_method=Sale.PaymentMethod.CASH,
            subtotal="500.00",
            total="500.00",
            status=Sale.Status.COMPLETED,
            created_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
        )
        SaleItem.objects.create(
            sale=other_sale,
            product=product,
            product_name=product.name,
            quantity=10,
            unit_price="20.00",
            unit_cost="10.00",
        )

        self.client.force_login(self.salesperson)
        response = self.client.get(reverse("reports:reports"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_revenue"], 50.00)