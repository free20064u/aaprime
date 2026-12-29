from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from audit_log.models import AuditEvent
from credit.models import CreditAccount, Customer
from expenses.models import Expense
from products.models import Category, Product
from sales.models import Sale, SaleItem
from team.models import TeamMember


WORKSPACE_ROUTES = (
    "dashboard:dashboard",
    "sales:pos",
    "products:products",
    "inventory:inventory",
    "credit:credit",
    "expenses:expenses",
    "reports:reports",
    "team:users",
    "audit_log:audit",
    "shop_settings:settings",
)


class WorkspacePageTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="workspace-user",
            email="workspace@example.com",
            password="test-password",
        )
        TeamMember.objects.create(
            email=self.user.email,
            name="Workspace User",
            role=TeamMember.Role.ADMIN,
            user=self.user,
        )

    def test_workspace_pages_require_login(self):
        for route_name in WORKSPACE_ROUTES:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertRedirects(
                    response,
                    f"{reverse('accounts:login')}?next={reverse(route_name)}",
                    fetch_redirect_response=False,
                )

    def test_authenticated_workspace_pages_render(self):
        self.client.force_login(self.user)
        for route_name in WORKSPACE_ROUTES:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)

    def test_dashboard_payment_split_total_uses_todays_non_void_sales(self):
        self.client.force_login(self.user)
        Sale.objects.create(
            payment_method=Sale.PaymentMethod.CASH,
            subtotal="25.50",
            total="25.50",
            created_at=timezone.now(),
        )
        Sale.objects.create(
            payment_method=Sale.PaymentMethod.MOBILE_MONEY,
            subtotal="10.00",
            total="10.00",
            created_at=timezone.now(),
        )
        Sale.objects.create(
            payment_method=Sale.PaymentMethod.CASH,
            status=Sale.Status.VOID,
            subtotal="100.00",
            total="100.00",
            created_at=timezone.now(),
        )

        response = self.client.get(reverse("dashboard:dashboard"))

        self.assertEqual(response.context["payment_total"], Decimal("35.50"))
        self.assertAlmostEqual(sum(response.context["sales_chart_values"]), 35.5)
        self.assertIn("#f47b20 0.00% 71.83%", response.context["payment_gradient"])
        self.assertContains(response, 'style="background: conic-gradient(#f47b20 0.00% 71.83%')
        self.assertContains(response, "GHC 35.50")
        self.assertNotContains(response, "GHC 2,847")

    def test_report_chart_uses_actual_revenue_and_profit_values(self):
        self.client.force_login(self.user)
        category = Category.objects.create(name="Drinks")
        product = Product.objects.create(
            name="Local Juice",
            category=category,
            selling_price="62.50",
            cost_price="5.00",
        )
        sale = Sale.objects.create(
            payment_method=Sale.PaymentMethod.CASH,
            subtotal="125.00",
            total="125.00",
            created_at=timezone.now(),
        )
        SaleItem.objects.create(
            sale=sale,
            product=product,
            product_name=product.name,
            quantity=2,
            unit_price="62.50",
            unit_cost="5.00",
        )
        void_sale = Sale.objects.create(
            payment_method=Sale.PaymentMethod.CASH,
            status=Sale.Status.VOID,
            subtotal="50.00",
            total="50.00",
            created_at=timezone.now(),
        )
        SaleItem.objects.create(
            sale=void_sale,
            product=product,
            product_name=product.name,
            quantity=10,
            unit_price="5.00",
            unit_cost="2.00",
        )

        response = self.client.get(reverse("reports:reports"))

        self.assertEqual(response.context["report_chart_values"][-1], 125.0)
        self.assertEqual(response.context["profit_chart_values"][-1], 115.0)
        self.assertEqual(response.context["products"][0].units_sold, 2)
        self.assertContains(response, 'style="background: conic-gradient(')

    def test_dashboard_top_sellers_use_real_units_and_exclude_void_sales(self):
        self.client.force_login(self.user)
        category = Category.objects.create(name="Drinks")
        top_product = Product.objects.create(
            name="Local Juice",
            category=category,
            selling_price="5.00",
        )
        second_product = Product.objects.create(
            name="Local Malt",
            category=category,
            selling_price="8.00",
        )
        sale = Sale.objects.create(
            payment_method=Sale.PaymentMethod.CASH,
            subtotal="36.00",
            total="36.00",
            created_at=timezone.now(),
        )
        for product, quantity in ((top_product, 4), (second_product, 2)):
            SaleItem.objects.create(
                sale=sale,
                product=product,
                product_name=product.name,
                quantity=quantity,
                unit_price=product.selling_price,
            )
        void_sale = Sale.objects.create(
            payment_method=Sale.PaymentMethod.CASH,
            status=Sale.Status.VOID,
            subtotal="50.00",
            total="50.00",
            created_at=timezone.now(),
        )
        SaleItem.objects.create(
            sale=void_sale,
            product=top_product,
            product_name=top_product.name,
            quantity=10,
            unit_price="5.00",
        )

        response = self.client.get(reverse("dashboard:dashboard"))

        top_products = list(response.context["products"])
        self.assertEqual([product.units_sold for product in top_products], [4, 2])
        self.assertEqual([product.sales_bar_width for product in top_products], [100, 50])
        self.assertContains(response, "4 sold")
        self.assertNotContains(response, "14 sold")

    def test_inventory_navigation_badge_counts_active_low_stock_products(self):
        category = Category.objects.create(name="Drinks")
        for name, stock, reorder_level, is_active in (
            ("Below reorder level", 2, 5, True),
            ("At reorder level", 5, 5, True),
            ("Above reorder level", 6, 5, True),
            ("Inactive low stock", 0, 5, False),
        ):
            Product.objects.create(
                name=name,
                category=category,
                selling_price=1,
                stock_quantity=stock,
                reorder_level=reorder_level,
                is_active=is_active,
                is_stocked=True,
            )

        self.client.force_login(self.user)
        response = self.client.get(reverse("inventory:inventory"))

        self.assertContains(response, '<span class="nav-count" aria-label="2 products at or below reorder level">2</span>')

    def test_inventory_navigation_badge_is_hidden_when_no_products_need_restocking(self):
        category = Category.objects.create(name="Drinks")
        Product.objects.create(
            name="In stock",
            category=category,
            selling_price=1,
            stock_quantity=6,
            reorder_level=5,
            is_stocked=True,
        )

        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:dashboard"))

        self.assertNotContains(response, 'class="nav-count"')

    def test_public_homepage_does_not_require_login(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("accounts:login"))
        self.assertContains(response, reverse("accounts:register"))


class DemoDataSeedTests(TestCase):
    def test_seed_command_populates_frontend_records_idempotently(self):
        call_command("seed_demo_data")
        call_command("seed_demo_data")

        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Product.objects.count(), 12)
        self.assertEqual(Sale.objects.count(), 4)
        self.assertEqual(Customer.objects.count(), 8)
        self.assertEqual(CreditAccount.objects.count(), 4)
        self.assertEqual(Expense.objects.count(), 5)
        self.assertEqual(TeamMember.objects.count(), 6)
        self.assertEqual(AuditEvent.objects.count(), 5)
        self.assertEqual(Product.objects.exclude(image="").count(), Product.objects.count())
