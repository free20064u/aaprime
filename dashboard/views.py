from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import F, Q, Sum
from django.db.models.functions import TruncHour
from django.shortcuts import render
from django.utils import timezone

from common.charts import conic_gradient
from common.context import page_context
from common.pagination import paginate
from credit.models import CreditAccount
from expenses.models import Expense
from products.models import Product
from sales.models import Sale


@login_required
def dashboard(request):
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)
    sales_today = Sale.objects.filter(created_at__date=today).exclude(status=Sale.Status.VOID)
    sales_yesterday = Sale.objects.filter(
        created_at__date=yesterday
    ).exclude(status=Sale.Status.VOID)
    sales_total = sales_today.aggregate(total=Sum("total"))["total"] or 0
    today_expenses = Expense.objects.filter(created_at__date=today)
    expense_total = today_expenses.aggregate(total=Sum("amount"))["total"] or 0
    credit_total = CreditAccount.objects.filter(balance__gt=0).aggregate(
        total=Sum("balance")
    )["total"] or 0

    payments = sales_today.values("payment_method").annotate(total=Sum("total"))
    payment_totals = {item["payment_method"]: item["total"] for item in payments}
    payment_total = sum(payment_totals.values(), 0)
    payment_split = []
    payment_labels = {
        Sale.PaymentMethod.CASH: ("Cash", "orange-dot"),
        Sale.PaymentMethod.MOBILE_MONEY: ("Mobile Money", "blue-dot"),
        Sale.PaymentMethod.CREDIT: ("Credit", "purple-dot"),
    }
    payment_colors = {
        Sale.PaymentMethod.CASH: "#f47b20",
        Sale.PaymentMethod.MOBILE_MONEY: "#4b8ad7",
        Sale.PaymentMethod.CREDIT: "#8b6bd2",
    }
    for method, (label, tone) in payment_labels.items():
        amount = payment_totals.get(method, 0)
        payment_split.append({
            "label": label,
            "tone": tone,
            "percent": round((amount / payment_total) * 100) if payment_total else 0,
        })

    hourly_totals = {
        item["hour"].hour: item["total"]
        for item in sales_today.annotate(hour=TruncHour("created_at")).values("hour").annotate(
            total=Sum("total")
        )
    }
    previous_hourly_totals = {
        item["hour"].hour: item["total"]
        for item in sales_yesterday.annotate(hour=TruncHour("created_at")).values("hour").annotate(
            total=Sum("total")
        )
    }
    chart_hours = range(8, 19)
    sales_chart_values = [float(hourly_totals.get(hour, 0)) for hour in chart_hours]
    previous_sales_chart_values = [
        float(previous_hourly_totals.get(hour, 0)) for hour in chart_hours
    ]
    sales_page = paginate(request, sales_today.prefetch_related("items", "customer"))

    week_start = today - timedelta(days=6)
    top_products = list(Product.objects.filter(is_active=True).annotate(
        units_sold=Sum(
            "sale_items__quantity",
            filter=Q(
                sale_items__sale__created_at__date__gte=week_start,
                sale_items__sale__created_at__date__lte=today,
                sale_items__sale__status__in=(Sale.Status.COMPLETED, Sale.Status.CREDIT),
            ),
        )
    ).filter(units_sold__gt=0).order_by("-units_sold", "name")[:4])
    max_units_sold = max((product.units_sold for product in top_products), default=0)
    for product in top_products:
        product.sales_bar_width = round(product.units_sold / max_units_sold * 100)
    context = page_context('dashboard')
    context.update({
        "products": top_products,
        "low_stock_products": Product.objects.filter(
            is_active=True,
            is_stocked=True,
            stock_quantity__lte=F("reorder_level"),
        ).select_related("category"),
        "sales": sales_page,
        "page_obj": sales_page,
        "sales_today_total": sales_total,
        "payment_total": payment_total,
        "transactions_today": sales_today.count(),
        "credit_total": credit_total,
        "credit_customer_count": CreditAccount.objects.filter(balance__gt=0)
        .values("customer_id").distinct().count(),
        "expenses_today_total": expense_total,
        "expenses_today_count": today_expenses.count(),
        "payment_split": payment_split,
        "payment_gradient": conic_gradient(
            (payment_totals.get(method, 0), color)
            for method, color in payment_colors.items()
        ),
        "sales_chart_values": sales_chart_values,
        "previous_sales_chart_values": previous_sales_chart_values,
    })
    return render(request, 'dashboard/dashboard.html', context)
