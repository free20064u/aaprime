from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import redirect, render
from django.urls import reverse

from common.audit import record_event
from common.context import page_context
from common.permissions import full_access_required
from common.pagination import paginate, pagination_query
from products.models import Category, Product
from products.views import filter_products
from .forms import StockAdjustmentForm
from .models import StockMovement


@full_access_required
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


@full_access_required
def adjust_stock(request):
    """Adjust stock levels and pricing for a product."""
    initial_product_id = request.GET.get("product")
    form = StockAdjustmentForm(
        request.POST or None,
        initial={"product": initial_product_id},
    )
    selected_product = None
    if initial_product_id:
        try:
            selected_product = Product.objects.filter(pk=initial_product_id).first()
        except (ValueError, TypeError):
            selected_product = None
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
                if quantity_change != 0:
                    if direction == "remove" and not product.is_stocked:
                        raise ValidationError("This product is not tracked in inventory.")
                    if product.stock_quantity + quantity_change < 0:
                        raise ValidationError("Stock cannot be adjusted below zero.")
                    product.stock_quantity += quantity_change
                    product.is_stocked = True

                update_fields = ["updated_at"]
                if quantity_change != 0:
                    update_fields.extend(("stock_quantity", "is_stocked"))

                price_changed = False
                if new_cost_price is not None and new_cost_price != product.cost_price:
                    product.cost_price = new_cost_price
                    update_fields.append("cost_price")
                    price_changed = True
                if new_selling_price is not None and new_selling_price != product.selling_price:
                    product.selling_price = new_selling_price
                    update_fields.append("selling_price")
                    price_changed = True

                product.save(update_fields=update_fields)

                if quantity_change != 0:
                    StockMovement.objects.create(
                        product=product,
                        quantity_change=quantity_change,
                        reason=form.cleaned_data["reason"],
                        recorded_by=request.user,
                    )
                    detail = f"{product.name} · {quantity_change:+d} units"
                    if price_changed:
                        detail += " · Prices updated"
                    record_event(
                        request,
                        title="Stock adjusted",
                        detail=detail,
                        category="inventory",
                        icon="bi-box-arrow-in-down",
                        tone="blue",
                    )
                elif price_changed:
                    record_event(
                        request,
                        title="Product price updated",
                        detail=f"{product.name} · Retail GHC {product.selling_price:.2f} · Cost GHC {product.cost_price:.2f}",
                        category="inventory",
                        icon="bi-tag",
                        tone="blue",
                    )
        except ValidationError as error:
            form.add_error("quantity", error)
        else:
            messages.success(request, f"Inventory updated for {product.name}.")
            return redirect("inventory:inventory")
    return render(request, "common/form_page.html", {
        **page_context("inventory"),
        "form": form,
        "form_title": f"Edit {selected_product.name}" if selected_product else "Adjust stock",
        "hide_header_action": True,
        "cancel_url": reverse("inventory:inventory"),
    })
