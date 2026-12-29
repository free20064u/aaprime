from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate, TruncHour, TruncMonth
from django.shortcuts import render
from django.utils import timezone

from common.charts import conic_gradient
from common.context import page_context
from common.permissions import ROLE_SALESPERSON, get_user_role, member_required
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


@member_required
def reports(request):
    """Generate sales and financial reports."""
    today = timezone.localdate()
    selected_period = request.GET.get("period", "monthly")
    if selected_period not in ("daily", "weekly", "monthly", "yearly"):
        selected_period = "monthly"
    selected_year = today.year

    # Allow selecting a specific day/month/year
    selected_date = today
    if selected_period == "daily":
        date_param = request.GET.get("date")
        if date_param:
            try:
                selected_date = datetime.strptime(date_param, "%Y-%m-%d").date()
            except ValueError:
                selected_date = today
        else:
            selected_date = today
        period_start = selected_date
        period_end = selected_date
        period_label = selected_date.strftime("%d %b %Y")
        period_description = "Selected day"
        chart_description = "Sales and profit by hour"
    elif selected_period == "weekly":
        period_start = today - timedelta(days=today.weekday())
        period_end = today
        period_label = f"Week to date · {period_start:%d %b} – {today:%d %b %Y}"
        period_description = "This week to date"
        chart_description = "Sales and profit this week · by day"
    elif selected_period == "yearly":
        year_param = request.GET.get("year")
        try:
            selected_year = int(year_param) if year_param else today.year
        except ValueError:
            selected_year = today.year
        period_start = date(selected_year, 1, 1)
        if selected_year == today.year:
            period_end = today
        else:
            period_end = date(selected_year, 12, 31)
        period_label = f"Year {selected_year}"
        period_description = f"Year {selected_year}"
        chart_description = "Sales and profit this year · by month"
    else:
        month_param = request.GET.get("month")
        try:
            if month_param:
                selected_month = datetime.strptime(month_param, "%Y-%m").date()
            else:
                selected_month = today.replace(day=1)
        except ValueError:
            selected_month = today.replace(day=1)
        period_start = selected_month.replace(day=1)
        if period_start.year == today.year and period_start.month == today.month:
            period_end = today
        else:
            # last day of the selected month
            if period_start.month == 12:
                period_end = date(period_start.year, 12, 31)
            else:
                period_end = date(period_start.year, period_start.month + 1, 1) - timedelta(days=1)
        period_label = selected_month.strftime("%B %Y")
        period_description = selected_month.strftime("%B %Y")
        chart_description = "Sales and profit this month · by day"

    user_role = get_user_role(request.user)
    cashier_filter = {}
    if user_role == ROLE_SALESPERSON:
        cashier_filter["cashier"] = request.user

    period_expenses = Expense.objects.filter(
        created_at__date__gte=period_start,
        created_at__date__lte=period_end,
    )
    period_sales = Sale.objects.filter(
        created_at__date__gte=period_start,
        created_at__date__lte=period_end,
        **cashier_filter,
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
                sale_items__sale__created_at__date__lte=period_end,
                sale_items__sale__status__in=(Sale.Status.COMPLETED, Sale.Status.CREDIT),
                **({f"sale_items__sale__cashier": request.user} if user_role == ROLE_SALESPERSON else {}),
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
            period_dates = [date(selected_year, month, 1) for month in range(1, 13)]
            trunc_function = TruncMonth
            period_format = "%b"
        else:
            day_count = (period_end - period_start).days + 1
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
        "user_role": user_role,
        "period_sales_count": period_sales.count(),
        "your_sales_total": revenue if user_role == ROLE_SALESPERSON else Decimal("0.00"),
        "selected_date": period_start.strftime("%Y-%m-%d") if selected_period == "daily" else "",
        "selected_month": period_start.strftime("%Y-%m") if selected_period == "monthly" else "",
        "selected_year": selected_year if selected_period == "yearly" else today.year,
        "year_range": list(range(today.year - 5, today.year + 1)),
    })
    return render(request, 'reports/reports.html', context)
