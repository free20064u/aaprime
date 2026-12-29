from datetime import date
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.shortcuts import redirect, render
from django.utils import timezone

from common.audit import record_event
from common.charts import conic_gradient
from common.context import page_context
from common.pagination import paginate
from common.permissions import full_access_required
from .forms import ExpenseForm
from .models import Expense


@full_access_required
def expenses(request):
    """Record and track business expenses."""
    form = ExpenseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.created_by = request.user
        expense.created_at = timezone.now()
        expense.save()
        record_event(
            request,
            title="Expense recorded",
            detail=f"{expense.description} · GHC {expense.amount:.2f}",
            category="expense",
            icon="bi-receipt",
            tone=expense.category_tone,
        )
        messages.success(request, "Expense recorded.")
        return redirect("expenses:expenses")

    now = timezone.localtime()
    today = timezone.localdate()
    month_start = date(now.year, now.month, 1)
    today_total = Expense.objects.filter(created_at__date=today).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    monthly_expenses = Expense.objects.filter(created_at__date__gte=month_start)
    month_total = monthly_expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    category_totals = monthly_expenses.values("category").annotate(total=Sum("amount")).order_by("-total")
    category_colors = {
        Expense.Category.TRANSPORT: "#f47b20",
        Expense.Category.LOADING: "#4b8ad7",
        Expense.Category.UTILITIES: "#26a982",
        Expense.Category.SHOP_SUPPLIES: "#8b6bd2",
        Expense.Category.OTHER: "#f5c557",
    }
    category_breakdown = [
        {
            "label": Expense.Category(item["category"]).label,
            "amount": item["total"],
            "color": category_colors[item["category"]],
            "tone": {
                Expense.Category.TRANSPORT: "orange",
                Expense.Category.LOADING: "blue",
                Expense.Category.UTILITIES: "green",
                Expense.Category.SHOP_SUPPLIES: "purple",
                Expense.Category.OTHER: "blue",
            }[item["category"]],
        }
        for item in category_totals
    ]
    trend_start = today - timedelta(days=11)
    daily_totals = {
        row["day"].isoformat(): row["total"]
        for row in Expense.objects.filter(
            created_at__date__gte=trend_start,
            created_at__date__lte=today,
        ).annotate(
            day=TruncDate("created_at")
        ).values("day").annotate(total=Sum("amount"))
    }
    trend_amounts = [
        (
            trend_start + timedelta(days=index),
            daily_totals.get(
                (trend_start + timedelta(days=index)).isoformat(),
                Decimal("0.00"),
            ),
        )
        for index in range(12)
    ]
    max_trend_amount = max((amount for _, amount in trend_amounts), default=Decimal("0.00"))
    expense_trend = [
        {
            "day_label": day.strftime("%d %b"),
            "amount": amount,
            "height": round(amount / max_trend_amount * 100) if max_trend_amount else 0,
        }
        for day, amount in trend_amounts
    ]
    context = page_context('expenses')
    expense_page = paginate(request, Expense.objects.select_related("created_by"))
    context["expenses"] = expense_page
    context.update({
        "page_obj": expense_page,
        "form": form,
        "today_total": today_total,
        "month_total": month_total,
        "month_count": monthly_expenses.count(),
        "category_breakdown": category_breakdown,
        "expense_gradient": conic_gradient(
            (item["amount"], item["color"])
            for item in category_breakdown
        ),
        "expense_trend": expense_trend,
        "expense_count": Expense.objects.count(),
    })
    return render(request, 'expenses/expenses.html', context)
