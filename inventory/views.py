from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.db.models import F, Sum
from django.urls import reverse

from common.context import page_context
from common.audit import record_event
from common.pagination import paginate, pagination_query
from products.models import Category, Product
from products.views import filter_products
from .forms import StockAdjustmentForm
from .models import StockMovement


@login_required
def inventory(request):
    """Display inventory stock levels."""
    all_products = Product.objects.filter(is_active=True, is_stocked=True).select_related("category")
    search_query = request.GET.get("q", "").strip()
    filtered_products = filter_products(all_products, search_query)
    product_page = paginate(request, filtered_products)
    context = page_context('inventory')
    context.update({
        "products": product_page,
        "page_obj": product_page,
        "categories": Category.objects.all(),
        "product_count": all_products.count(),
        "category_count": Category.objects.count(),
        "low_stock_count": all_products.filter(stock_quantity__lte=F("reorder_level")).count(),
        "stock_value": all_products.aggregate(
            value=Sum(F("selling_price") * F("stock_quantity"))
        )["value"] or 0,
        "search_query": search_query,
        "pagination_query": pagination_query(request),
    })
    return render(request, 'inventory/inventory.html', context)


@login_required
def adjust_stock(request):
    """Adjust stock levels for a product."""
    form = StockAdjustmentForm(
        request.POST or None,
        initial={"product": request.GET.get("product")},
    )
    if request.method == "POST" and form.is_valid():
        product = form.cleaned_data["product"]
        quantity = form.cleaned_data["quantity"]
        direction = form.cleaned_data["direction"]
        quantity_change = quantity if direction == "add" else -quantity
        new_cost_price = form.cleaned_data.get("cost_price")
        new_selling_price = form.cleaned_data.get("selling_price")
        try:
            with transaction.atomic():
                product = Product.objects.select_for_update().get(pk=product.pk)
                if direction == "remove" and not product.is_stocked:
                    raise ValidationError("This product is not tracked in inventory.")
                if product.stock_quantity + quantity_change < 0:
                    raise ValidationError("Stock cannot be adjusted below zero.")
                product.stock_quantity += quantity_change
                product.is_stocked = True
                # Update prices only when adding stock and new prices are provided
                if direction == "add" and (new_cost_price is not None or new_selling_price is not None):
                    if new_cost_price is not None:
                        product.cost_price = new_cost_price
                    if new_selling_price is not None:
                        product.selling_price = new_selling_price
                    product.save(update_fields=("stock_quantity", "is_stocked", "cost_price", "selling_price", "updated_at"))
                else:
                    product.save(update_fields=("stock_quantity", "is_stocked", "updated_at"))
                StockMovement.objects.create(
                    product=product,
                    quantity_change=quantity_change,
                    reason=form.cleaned_data["reason"],
                    recorded_by=request.user,
                )
                record_event(
                    request,
                    title="Stock adjusted",
                    detail=f"{product.name} · {quantity_change:+d} units",
                    category="inventory",
                    icon="bi-box-arrow-in-down",
                    tone="blue",
                )
        except ValidationError as error:
            form.add_error("quantity", error)
        else:
            messages.success(request, f"Stock updated for {product.name}.")
            return redirect("inventory:inventory")
    return render(request, "common/form_page.html", {
        **page_context("inventory"),
        "form": form,
        "form_title": "Adjust stock",
        "hide_header_action": True,
        "cancel_url": reverse("inventory:inventory"),
    })
