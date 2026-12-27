from datetime import datetime, date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from sales.models import Sale


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ReportPeriodTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="reports-user",
            email="reports@example.com",
            password="test-password",
        )
        self.client.force_login(user)
        self.today = timezone.localdate()
        self.week_start = self.today - timedelta(days=self.today.weekday())
        self.month_start = self.today.replace(day=1)
        self.year_start = date(self.today.year, 1, 1)

        self.sales = []
        for day, amount in (
            (self.today, Decimal("10.00")),
            (self.week_start, Decimal("20.00")),
            (self.month_start, Decimal("40.00")),
            (self.month_start - timedelta(days=1), Decimal("80.00")),
            (date(self.today.year - 1, 12, 31), Decimal("160.00")),
        ):
            sale = Sale.objects.create(
                payment_method=Sale.PaymentMethod.CASH,
                subtotal=amount,
                total=amount,
                created_at=timezone.make_aware(datetime.combine(day, datetime.min.time())),
            )
            self.sales.append((day, amount, sale))

        Sale.objects.create(
            payment_method=Sale.PaymentMethod.CASH,
            status=Sale.Status.VOID,
            subtotal="999.00",
            total="999.00",
            created_at=timezone.now(),
        )

    def test_daily_weekly_monthly_and_yearly_totals_and_charts(self):
        periods = (
            ("daily", self.today, 24),
            ("weekly", self.week_start, self.today.weekday() + 1),
            ("monthly", self.month_start, self.today.day),
            ("yearly", self.year_start, self.today.month),
        )
        for period, start_date, expected_points in periods:
            with self.subTest(period=period):
                response = self.client.get(reverse("reports:reports"), {"period": period})
                expected_revenue = sum(
                    (amount for sale_date, amount, _ in self.sales if start_date <= sale_date <= self.today),
                    Decimal("0.00"),
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["selected_period"], period)
                self.assertEqual(response.context["total_revenue"], expected_revenue)
                self.assertEqual(len(response.context["report_chart_values"]), expected_points)
                self.assertEqual(
                    sum(response.context["report_chart_values"]),
                    float(expected_revenue),
                )
                self.assertContains(response, f'value="{period}" selected')

    def test_unknown_period_defaults_to_monthly(self):
        response = self.client.get(reverse("reports:reports"), {"period": "lifetime"})

        self.assertEqual(response.context["selected_period"], "monthly")
        self.assertEqual(
            response.context["total_revenue"],
            sum(
                (amount for sale_date, amount, _ in self.sales if self.month_start <= sale_date <= self.today),
                Decimal("0.00"),
            ),
        )

    def test_period_selector_is_in_the_page_heading(self):
        response = self.client.get(reverse("reports:reports"))
        content = response.content.decode()
        heading_tools_start = content.index('class="heading-tools"')
        heading_tools_end = content.index("</div>", heading_tools_start)
        period_filter = content.index('class="report-period-filter"')

        self.assertLess(heading_tools_start, period_filter)
        self.assertLess(period_filter, heading_tools_end)
