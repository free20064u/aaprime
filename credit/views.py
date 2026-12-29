from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.db.models import Max, Min, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from common.audit import record_event
from common.context import page_context
from common.pagination import paginate
from common.permissions import full_access_required
from .forms import CreditPaymentForm, CustomerForm
from .models import CreditAccount, CreditPayment, Customer


@full_access_required
def credit(request):
    accounts = CreditAccount.objects.filter(balance__gt=0).select_related("customer")
    customers = Customer.objects.filter(credit_accounts__balance__gt=0).annotate(
        open_balance=Sum("credit_accounts__balance"),
        latest_credit_sale=Max("credit_accounts__last_credit_sale"),
        earliest_due_date=Min("credit_accounts__due_date"),
    ).order_by("name")
    credit_page = paginate(request, customers)
    today = timezone.localdate()
    total_outstanding = accounts.aggregate(total=Sum("balance"))["total"] or Decimal("0.00")
    overdue_accounts = accounts.filter(due_date__lt=today)
    overdue_total = overdue_accounts.aggregate(total=Sum("balance"))["total"] or Decimal("0.00")
    customer_count = accounts.values("customer_id").distinct().count()
    context = page_context('credit')
    context.update({
        "credits": credit_page,
        "page_obj": credit_page,
        "total_outstanding": total_outstanding,
        "overdue_total": overdue_total,
        "overdue_count": overdue_accounts.count(),
        "customer_count": customer_count,
        "credit_count": customer_count,
    })
    return render(request, 'credit/credit.html', context)


@full_access_required
def customer_credit_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    accounts = customer.credit_accounts.select_related("sale").prefetch_related("payments")
    open_total = accounts.filter(balance__gt=0).aggregate(total=Sum("balance"))["total"] or Decimal("0.00")
    context = page_context("credit")
    context.update({
        "customer": customer,
        "accounts": accounts,
        "open_total": open_total,
        "hide_header_action": True,
    })
    return render(request, "credit/customer_credit_detail.html", context)


@full_access_required
def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        customer = form.save()
        record_event(
            request,
            title="Customer added",
            detail=customer.name,
            category="user",
            icon="bi-person-plus",
            tone="purple",
        )
        messages.success(request, f"{customer.name} was added to customers.")
        return redirect("credit:credit")
    return render(request, "common/form_page.html", {
        **page_context("credit"),
        "form": form,
        "form_title": "Add customer",
        "hide_header_action": True,
        "cancel_url": reverse("credit:credit"),
    })


@full_access_required
def record_payment(request, pk):
    account = get_object_or_404(
        CreditAccount.objects.select_related("customer"),
        pk=pk,
        balance__gt=0,
    )
    form = CreditPaymentForm(request.POST or None, account=account)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            account = CreditAccount.objects.select_for_update().get(pk=pk)
            form = CreditPaymentForm(request.POST, account=account)
            if form.is_valid():
                payment = CreditPayment.objects.create(
                    account=account,
                    amount=form.cleaned_data["amount"],
                    payment_method=form.cleaned_data["payment_method"],
                    recorded_by=request.user,
                )
                account.balance -= payment.amount
                account.save(update_fields=("balance",))
                record_event(
                    request,
                    title="Credit payment received",
                    detail=f"{account.customer.name} · GHC {payment.amount:.2f}",
                    category="payment",
                    icon="bi-credit-card",
                    tone="purple",
                )
                messages.success(request, "Payment recorded.")
                return redirect("credit:credit")
    return render(request, "credit/payment_form.html", {
        **page_context("credit"),
        "account": account,
        "form": form,
        "form_title": "Record payment",
        "hide_header_action": True,
    })
