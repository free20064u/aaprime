from datetime import date, datetime, timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate, TruncHour, TruncMonth
from django.shortcuts import render
from django.utils import timezone

from common.charts import conic_gradient
from common.context import page_context
from expenses.models import Expense
from products.models import Product
from sales.models import Sale, SaleItem


def _period_key(value):
    if isinstance(value, datetime):
        value = value.date()
    return value.isoformat()


def _axis_labels(labels):
    if len(labels) <= 7:
        indices = list(range(len(labels)))
    else:
        indices = sorted({round(index * (len(labels) - 1) / 6) for index in range(7)})
    last_index = len(labels) - 1
    return [
        {
            "label": labels[index],
            "position": round(index / last_index * 100) if last_index else 0,
        }
        for index in indices
    ]


@login_required
def reports(request):
    """Generate sales and financial reports."""
    today = timezone.localdate()
    selected_period = request.GET.get("period", "monthly")
    if selected_period not in ("daily", "weekly", "monthly", "yearly"):
        selected_period = "monthly"
    if selected_period == "daily":
        period_start = today
        period_label = today.strftime("%d %b %Y")
        period_description = "Today"
        chart_description = "Today's sales and profit by hour"
    elif selected_period == "weekly":
        period_start = today - timedelta(days=today.weekday())
        period_label = f"Week to date · {period_start:%d %b} – {today:%d %b %Y}"
        period_description = "This week to date"
        chart_description = "Sales and profit this week · by day"
    elif selected_period == "yearly":
        period_start = date(today.year, 1, 1)
        period_label = f"Year to date · {today.year}"
        period_description = "This year to date"
        chart_description = "Sales and profit this year · by month"
    else:
        period_start = today.replace(day=1)
        period_label = today.strftime("%B %Y")
        period_description = "This month to date"
        chart_description = "Sales and profit this month · by day"

    period_expenses = Expense.objects.filter(
        created_at__date__gte=period_start,
        created_at__date__lte=today,
    )
    period_sales = Sale.objects.filter(
        created_at__date__gte=period_start,
        created_at__date__lte=today,
    ).exclude(status=Sale.Status.VOID)
    revenue = period_sales.aggregate(total=Sum("total"))["total"] or Decimal("0.00")
    item_costs = SaleItem.objects.filter(sale__in=period_sales).aggregate(
        total=Sum(
            ExpressionWrapper(
                F("unit_cost") * F("quantity"),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        )
    )["total"] or Decimal("0.00")
    expenses_total = period_expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    profit = revenue - item_costs - expenses_total
    margin = (profit / revenue * 100) if revenue else Decimal("0.00")

    payment_rows = period_sales.values("payment_method").annotate(total=Sum("total"))
    payment_totals = {row["payment_method"]: row["total"] for row in payment_rows}
    payment_total = sum(payment_totals.values(), Decimal("0.00"))
    payment_methods = (
        (Sale.PaymentMethod.CASH, "Cash", "orange-dot"),
        (Sale.PaymentMethod.MOBILE_MONEY, "Mobile Money", "blue-dot"),
        (Sale.PaymentMethod.CREDIT, "Credit", "purple-dot"),
    )
    payment_colors = {
        Sale.PaymentMethod.CASH: "#f47b20",
        Sale.PaymentMethod.MOBILE_MONEY: "#4b8ad7",
        Sale.PaymentMethod.CREDIT: "#8b6bd2",
    }
    payment_split = [
        {
            "label": label,
            "tone": tone,
            "percent": round(payment_totals.get(method, Decimal("0.00")) / payment_total * 100)
            if payment_total else 0,
        }
        for method, label, tone in payment_methods
    ]

    category_values = SaleItem.objects.filter(sale__in=period_sales, product__isnull=False).values(
        "product__category__name"
    ).annotate(
        total=Sum(
            ExpressionWrapper(
                F("unit_price") * F("quantity"),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        )
    ).order_by("-total")
    category_sales = list(category_values[:5])
    max_category_total = max((item["total"] for item in category_sales), default=Decimal("0.00"))
    for item in category_sales:
        item["name"] = item["product__category__name"]
        item["bar_width"] = round(item["total"] / max_category_total * 100) if max_category_total else 0

    top_products = Product.objects.filter(is_active=True).annotate(
        units_sold=Sum(
            "sale_items__quantity",
            filter=Q(
                sale_items__sale__created_at__date__gte=period_start,
                sale_items__sale__created_at__date__lte=today,
                sale_items__sale__status__in=(Sale.Status.COMPLETED, Sale.Status.CREDIT),
            ),
        )
    ).filter(units_sold__gt=0).order_by("-units_sold", "name")[:4]
    if selected_period == "daily":
        hourly_sales = {
            row["hour"].hour: row["total"]
            for row in period_sales.annotate(hour=TruncHour("created_at"))
            .values("hour").annotate(total=Sum("total"))
        }
        hourly_item_costs = {
            row["hour"].hour: row["total"]
            for row in SaleItem.objects.filter(sale__in=period_sales).annotate(
                hour=TruncHour("sale__created_at")
            ).values("hour").annotate(
                total=Sum(ExpressionWrapper(
                    F("unit_cost") * F("quantity"),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                ))
            )
        }
        hourly_expenses = {
            row["hour"].hour: row["total"]
            for row in period_expenses.annotate(hour=TruncHour("created_at"))
            .values("hour").annotate(total=Sum("amount"))
        }
        report_chart_values = [float(hourly_sales.get(hour, 0)) for hour in range(24)]
        profit_chart_values = [
            float(hourly_sales.get(hour, 0))
            - float(hourly_item_costs.get(hour, 0))
            - float(hourly_expenses.get(hour, 0))
            for hour in range(24)
        ]
        chart_axis_labels = _axis_labels([
            "12 AM" if hour == 0 else "12 PM" if hour == 12 else
            f"{hour % 12} {'AM' if hour < 12 else 'PM'}"
            for hour in range(24)
        ])
    else:
        if selected_period == "yearly":
            period_dates = [date(today.year, month, 1) for month in range(1, today.month + 1)]
            trunc_function = TruncMonth
            period_format = "%b"
        else:
            day_count = (today - period_start).days + 1
            period_dates = [period_start + timedelta(days=index) for index in range(day_count)]
            trunc_function = TruncDate
            period_format = "%d %b" if selected_period == "weekly" else "%d"

        revenue_by_period = {
            _period_key(row["period"]): row["total"]
            for row in period_sales.annotate(period=trunc_function("created_at"))
            .values("period").annotate(total=Sum("total"))
        }
        item_costs_by_period = {
            _period_key(row["period"]): row["total"]
            for row in SaleItem.objects.filter(sale__in=period_sales).annotate(
                period=trunc_function("sale__created_at")
            ).values("period").annotate(
                total=Sum(ExpressionWrapper(
                    F("unit_cost") * F("quantity"),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                ))
            )
        }
        expenses_by_period = {
            _period_key(row["period"]): row["total"]
            for row in period_expenses.annotate(period=trunc_function("created_at"))
            .values("period").annotate(total=Sum("amount"))
        }
        keys = [_period_key(day) for day in period_dates]
        report_chart_values = [float(revenue_by_period.get(key, 0)) for key in keys]
        profit_chart_values = [
            float(revenue_by_period.get(key, 0))
            - float(item_costs_by_period.get(key, 0))
            - float(expenses_by_period.get(key, 0))
            for key in keys
        ]
        chart_axis_labels = _axis_labels([
            period.strftime(period_format)
            for period in period_dates
        ])

    context = page_context('reports')
    context.update({
        "products": top_products,
        "total_revenue": revenue,
        "total_profit": profit,
        "profit_margin": margin,
        "total_expenses": expenses_total,
        "expense_transactions": period_expenses.count(),
        "payment_split": payment_split,
        "payment_gradient": conic_gradient(
            (payment_totals.get(method, Decimal("0.00")), payment_colors[method])
            for method, _, _ in payment_methods
        ),
        "category_sales": category_sales,
        "report_chart_values": report_chart_values,
        "profit_chart_values": profit_chart_values,
        "period_label": period_label,
        "period_description": period_description,
        "chart_description": chart_description,
        "selected_period": selected_period,
        "chart_axis_labels": chart_axis_labels,
    })
    return render(request, 'reports/reports.html', context)
