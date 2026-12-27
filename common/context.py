from django.db.models import F
from django.utils import timezone

from products.models import Product

NAV_ITEMS = [
    {"key": "dashboard", "label": "Dashboard", "icon": "bi-grid-1x2-fill", "url_name": "dashboard:dashboard"},
    {"key": "pos", "label": "Sales / POS", "icon": "bi-bag", "url_name": "sales:pos"},
    {"key": "products", "label": "Products", "icon": "bi-box-seam", "url_name": "products:products"},
    {"key": "inventory", "label": "Stock Inventory", "icon": "bi-clipboard-data", "url_name": "inventory:inventory"},
    {"key": "credit", "label": "Credit Sales", "icon": "bi-credit-card", "url_name": "credit:credit"},
    {"key": "expenses", "label": "Expenses", "icon": "bi-receipt", "url_name": "expenses:expenses"},
    {"key": "reports", "label": "Reports", "icon": "bi-bar-chart-line", "url_name": "reports:reports"},
    {"key":"receipts", "label": "Receipts", "icon": "bi-receipt", "url_name":"sales:receipts_list"},
    {"key": "users", "label": "Users & Roles", "icon": "bi-people", "url_name": "team:users"},
    {"key": "audit", "label": "Audit Log", "icon": "bi-journal-text", "url_name": "audit_log:audit"},
    {"key": "settings", "label": "Settings", "icon": "bi-gear", "url_name": "shop_settings:settings"},
]

PAGE_INFO = {
    "dashboard": ("Dashboard", "Overview of your shop’s performance today."),
    "pos": ("Sales POS", "Create a sale and keep your counter moving."),
    "products": ("Products", "Manage your drinks catalogue and selling prices."),
    "inventory": ("Stock Inventory", "Manage drink stock, pricing and restocks."),
    "credit": ("Credit Sales", "Track customer balances and payment due dates."),
    "expenses": ("Expenses", "Track business spending and shop costs."),
    "reports": ("Reports", "Sales, profit and performance overview."),
    "users": ("Users and Roles", "Manage team access, permissions and PINs."),
    "audit": ("Audit Log", "A clear record of changes made in your shop."),
    "settings": ("Settings", "Manage shop information and preferences."),
    "receipts": ("Receipts", "Manage shop receipts"),
}


def page_context(page):
    """Generate context data for page rendering."""
    title, subtitle = PAGE_INFO[page]
    return {
        "page": page,
        "page_title": title,
        "page_subtitle": subtitle,
        "nav_items": NAV_ITEMS,
        "low_stock_count": Product.objects.filter(
            is_active=True,
            is_stocked=True,
            stock_quantity__lte=F("reorder_level"),
        ).count(),
        "today": timezone.localdate(),
    }
