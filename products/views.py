from django.contrib import messages
from django.db.models import F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from common.audit import record_event
from common.context import page_context
from common.pagination import paginate, pagination_query
from common.permissions import full_access_required

from .forms import CategoryForm, ProductForm
from .models import Category, Product


def filter_products(queryset, search_query):
    """Filter products matching a search term across name, category, and pack size."""
    if not search_query:
        return queryset
    return queryset.filter(
        Q(name__icontains=search_query)
        | Q(category__name__icontains=search_query)
        | Q(pack_size__icontains=search_query)
    )


@full_access_required
def products(request):
    """Display product catalogue."""
    all_products = Product.objects.filter(is_active=True).select_related("category")
    search_query = request.GET.get("q", "").strip()
    filtered_products = filter_products(all_products, search_query)
    product_page = paginate(request, filtered_products)
    context = page_context('products')
    context.update({
        "products": product_page,
        "page_obj": product_page,
        "categories": Category.objects.all(),
        "product_count": all_products.count(),
        "category_count": Category.objects.count(),
        "low_stock_count": all_products.filter(
            is_stocked=True,
            stock_quantity__lte=F("reorder_level"),
        ).count(),
        "stock_value": all_products.aggregate(
            value=Sum(F("selling_price") * F("stock_quantity"))
        )["value"] or 0,
        "search_query": search_query,
        "pagination_query": pagination_query(request),
    })
    return render(request, 'products/products.html', context)


@full_access_required
def categories(request):
    """Manage product categories."""
    form = CategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        category = form.save()
        record_event(
            request,
            title="Category added",
            detail=category.name,
            category="inventory",
            icon="bi-tags",
            tone="blue",
        )
        messages.success(request, f"{category.name} category was created.")
        return redirect("products:categories")

    context = page_context("products")
    context.update({
        "form": form,
        "categories": Category.objects.prefetch_related("products"),
        "category_count": Category.objects.count(),
        "hide_header_action": True,
    })
    return render(request, "products/categories.html", context)


@full_access_required
def product_create(request):
    """Create a new product."""
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        record_event(
            request,
            title="Product added",
            detail=product.name,
            category="inventory",
            icon="bi-box-seam",
            tone="blue",
        )
        messages.success(request, f"{product.name} was added to the catalogue.")
        return redirect("products:products")
    return render(request, "common/form_page.html", {
        **page_context("products"),
        "form": form,
        "form_title": "Add product",
        "hide_header_action": True,
        "cancel_url": reverse("products:products"),
    })


@full_access_required
def product_edit(request, pk):
    """Edit a product."""
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        record_event(
            request,
            title="Product updated",
            detail=product.name,
            category="inventory",
            icon="bi-box-seam",
            tone="blue",
        )
        messages.success(request, f"{product.name} was updated.")
        return redirect("products:products")
    return render(request, "common/form_page.html", {
        **page_context("products"),
        "form": form,
        "form_title": f"Edit {product.name}",
        "product": product,
        "hide_header_action": True,
        "cancel_url": reverse("products:products"),
    })
