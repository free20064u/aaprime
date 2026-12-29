from django.db.models import F
from django.utils import timezone

from common.permissions import (
    ROLE_ADMIN,
    ROLE_OWNER,
    ROLE_SALESPERSON,
    get_user_role,
)
from products.models import Product


NAV_ITEMS = [
    {"key": "dashboard", "label": "Dashboard", "icon": "bi-grid-1x2-fill", "url_name": "dashboard:dashboard", "roles": (ROLE_OWNER, ROLE_ADMIN)},
    {"key": "pos", "label": "Sales / POS", "icon": "bi-bag", "url_name": "sales:pos", "roles": (ROLE_OWNER, ROLE_ADMIN, ROLE_SALESPERSON)},
    {"key": "products", "label": "Products", "icon": "bi-box-seam", "url_name": "products:products", "roles": (ROLE_OWNER, ROLE_ADMIN)},
    {"key": "inventory", "label": "Stock Inventory", "icon": "bi-clipboard-data", "url_name": "inventory:inventory", "roles": (ROLE_OWNER, ROLE_ADMIN)},
    {"key": "credit", "label": "Credit Sales", "icon": "bi-credit-card", "url_name": "credit:credit", "roles": (ROLE_OWNER, ROLE_ADMIN)},
    {"key": "expenses", "label": "Expenses", "icon": "bi-receipt", "url_name": "expenses:expenses", "roles": (ROLE_OWNER, ROLE_ADMIN)},
    {"key": "reports", "label": "Reports", "icon": "bi-bar-chart-line", "url_name": "reports:reports", "roles": (ROLE_OWNER, ROLE_ADMIN, ROLE_SALESPERSON)},
    {"key": "receipts", "label": "Receipts", "icon": "bi-receipt", "url_name": "sales:receipts_list", "roles": (ROLE_OWNER, ROLE_ADMIN, ROLE_SALESPERSON)},
    {"key": "users", "label": "Users & Roles", "icon": "bi-people", "url_name": "team:users", "roles": (ROLE_OWNER, ROLE_ADMIN)},
    {"key": "audit", "label": "Audit Log", "icon": "bi-journal-text", "url_name": "audit_log:audit", "roles": (ROLE_OWNER, ROLE_ADMIN)},
    {"key": "settings", "label": "Settings", "icon": "bi-gear", "url_name": "shop_settings:settings", "roles": (ROLE_OWNER, ROLE_ADMIN)},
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


def visible_nav_items(role):
    if role is None:
        return []
    return [item for item in NAV_ITEMS if role in item["roles"]]


def nav_context(request):
    role = get_user_role(request.user) if request.user.is_authenticated else None
    return {
        "nav_items": visible_nav_items(role),
        "can_manage_shop": role in (ROLE_OWNER, ROLE_ADMIN),
        "user_role": role,
    }


def page_context(page):
    """Generate context data for page rendering."""
    title, subtitle = PAGE_INFO[page]
    return {
        "page": page,
        "page_title": title,
        "page_subtitle": subtitle,
        "low_stock_count": Product.objects.filter(
            is_active=True,
            is_stocked=True,
            stock_quantity__lte=F("reorder_level"),
        ).count(),
        "today": timezone.localdate(),
    }
