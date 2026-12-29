from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from common.permissions import ROLE_SALESPERSON, full_access_required, get_user_role, member_required
from common.context import page_context
from common.audit import record_event
from credit.models import CreditAccount, Customer
from inventory.models import StockMovement
from products.models import Category, Product
from shop_settings.models import ShopSettings
from .forms import CheckoutForm
from .models import Sale, SaleItem


@member_required
def receipts_list(request):
    user_role = get_user_role(request.user)
    if user_role == ROLE_SALESPERSON:
        sales = Sale.objects.filter(cashier=request.user).order_by('-created_at')
    else:
        sales = Sale.objects.all().order_by('-created_at')
    sale_data = []
    for sale in sales:
        items = []
        for item in sale.items.all():
            items.append({'name': item.product_name, 'quantity': item.quantity, 'price': item.unit_price})
        sale_data.append({
            'sale': sale,
            'items': items,
            'total': sale.total,
            'reference': sale.reference,
            'created_at': sale.created_at,
            'customer': sale.customer,
            'payment_method': sale.payment_method,
        })
    context = page_context("receipts")
    context.update({
        'sales': sale_data,
    })
    return render(request, 'sales/receipts_list.html', context)


@member_required
def receipt_detail(request, reference):
    """Display details of a specific receipt."""
    user_role = get_user_role(request.user)
    if user_role == ROLE_SALESPERSON:
        sale = get_object_or_404(Sale, reference=reference, cashier=request.user)
    else:
        sale = get_object_or_404(Sale, reference=reference)
    context = page_context("receipts")
    context.update({
        'sale': sale,
    })
    return render(request, 'sales/receipt_detail.html', context)


@member_required
def pos(request):
    """Point of sale interface for recording sales."""
    shop_settings, _ = ShopSettings.objects.get_or_create(pk=1)
    form = CheckoutForm(request.POST or None, initial={
        "items": "[]",
        "payment_method": shop_settings.default_payment_method,
        "discount": "0.00",
    })
    if request.method == "POST" and form.is_valid():
        try:
            sale = _complete_sale(request, form)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Sale {sale.reference} was recorded.")
            return redirect("sales:pos")

    last_sale = Sale.objects.order_by("-pk").first()
    context = page_context("pos")
    context.update({
        "form": form,
        "products": Product.objects.filter(is_active=True, is_stocked=True).select_related("category"),
        "categories": [
            {"value": "All", "label": "All"},
            *[
                {"value": category.name, "label": category.name}
                for category in Category.objects.all()
            ],
        ],
        "customers": Customer.objects.order_by("name"),
        "product_count": Product.objects.filter(is_active=True, is_stocked=True).count(),
        "next_sale_number": (last_sale.pk + 1) if last_sale else 1,
        "shop_settings": shop_settings,
    })
    return render(request, "sales/pos.html", context)


@transaction.atomic
def _complete_sale(request, form):
    cleaned = form.cleaned_data
    requested_items = cleaned["items"]
    product_ids = [item["product_id"] for item in requested_items]
    products = {
        product.pk: product
        for product in Product.objects.select_for_update().filter(
            pk__in=product_ids,
            is_active=True,
            is_stocked=True,
        )
    }
    if len(products) != len(set(product_ids)):
        raise ValidationError("One or more selected products are no longer available.")

    subtotal = Decimal("0.00")
    line_items = []
    for item in requested_items:
        product = products[item["product_id"]]
        quantity = item["quantity"]
        if product.stock_quantity < quantity:
            raise ValidationError(f"Only {product.stock_quantity} units of {product.name} are in stock.")
        subtotal += product.selling_price * quantity
        line_items.append((product, quantity))

    discount = cleaned.get("discount") or Decimal("0.00")
    if discount > subtotal:
        raise ValidationError("Discount cannot be greater than the sale subtotal.")

    payment_method = cleaned["payment_method"]
    customer = cleaned.get("customer")
    sale = Sale.objects.create(
        customer=customer,
        cashier=request.user,
        payment_method=payment_method,
        status=Sale.Status.CREDIT if payment_method == Sale.PaymentMethod.CREDIT else Sale.Status.COMPLETED,
        subtotal=subtotal,
        discount=discount,
        total=subtotal - discount,
        created_at=timezone.now(),
    )

    for product, quantity in line_items:
        SaleItem.objects.create(
            sale=sale,
            product=product,
            product_name=product.name,
            quantity=quantity,
            unit_price=product.selling_price,
            unit_cost=product.cost_price,
        )
        product.stock_quantity -= quantity
        product.save(update_fields=("stock_quantity", "updated_at"))
        StockMovement.objects.create(
            product=product,
            quantity_change=-quantity,
            reason=f"Sale {sale.reference}",
            recorded_by=request.user,
            sale=sale,
        )

    if payment_method == Sale.PaymentMethod.CREDIT:
        shop_settings, _ = ShopSettings.objects.get_or_create(pk=1)
        due_date = timezone.localdate() + timedelta(days=shop_settings.credit_due_days)
        CreditAccount.objects.create(
            customer=customer,
            sale=sale,
            balance=sale.total,
            last_credit_sale=timezone.localdate(),
            due_date=due_date,
        )

    record_event(
        request,
        title="Sale completed",
        detail=f"Sale #{sale.reference} · GHC {sale.total:.2f}",
        category="sale",
        icon="bi-cart-check",
        tone="orange",
    )
    return sale
