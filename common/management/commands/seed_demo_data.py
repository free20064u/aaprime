from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.utils import timezone
from django.utils.text import slugify

from audit_log.data import AUDIT_EVENTS
from audit_log.models import AuditEvent
from credit.models import CreditAccount, Customer
from credit.data import CREDITS
from expenses.data import EXPENSES
from expenses.models import Expense
from inventory.models import StockMovement
from products.data import CATEGORIES, PRODUCTS
from products.models import Category, Product
from sales.data import SALES
from sales.models import Sale, SaleItem
from shop_settings.models import ShopSettings
from team.data import TEAM
from team.models import TeamMember


class Command(BaseCommand):
    help = "Seed the database with the sample records displayed in the workspace."

    def handle(self, *_args, **_options):
        if _args:
            raise CommandError("This command does not accept positional arguments.")
        if _options.get("verbosity", 1) > 1:
            self.stdout.write("Adding missing sample shop records.")

        categories = self._seed_categories()
        products = self._seed_products(categories)
        customers = self._seed_customers()
        self._seed_credit_accounts(customers)
        self._seed_sales(customers, products)
        self._seed_expenses()
        self._seed_team()
        self._seed_audit_events()
        self._seed_stock_movement(products)
        ShopSettings.objects.get_or_create(
            pk=1,
            defaults={
                "business_name": "A & A Prime Enterprise",
                "phone_number": "+233 24 000 0000",
                "location": "Asankare, Accra-Kumasi road",
                "currency": "GHC",
                "receipt_footer": "Thank you for shopping with us!",
                "offline_mode": True,
            },
        )
        self.stdout.write(self.style.SUCCESS("Sample shop records are ready."))

    def _seed_categories(self):
        categories = {}
        for index, name in enumerate(CATEGORIES[1:]):
            category, _ = Category.objects.get_or_create(
                slug=slugify(name),
                defaults={"name": name, "sort_order": index},
            )
            categories[name] = category
        return categories

    def _seed_products(self, categories):
        products = {}
        image_by_category = {
            "Water": "products/water.jpg",
            "Soft Drinks": "products/cola.jpg",
            "Energy": "products/energy.jpg",
            "Juice": "products/juice.jpg",
            "Malt": "products/malt.jpg",
        }
        static_image_by_name = {
            "Voltic Water 500ml": "drink_images/nero_water_500ml.png",
            "Verna Water 500ml": "drink_images/peeva_water_500ml.png",
            "Bel Aqua Water 500ml": "drink_images/peeva_water_750ml.png",
            "Rush Energy 250ml": "drink_images/rush_energy.png",
            "Beta Malt 330ml": "drink_images/beta_malt.png",
            "Coca-Cola 330ml": "drink_images/bigoo_cola.png",
            "Malt Guinness 330ml": "drink_images/bel_chocolate_malt.png",
        }
        for item in PRODUCTS:
            price = Decimal(item["price"])
            name = item["name"]
            pack_size = name.rsplit(" ", 1)[-1] + " × 12"
            product, _ = Product.objects.get_or_create(
                name=name,
                defaults={
                    "category": categories[item["category"]],
                    "pack_size": pack_size,
                    "selling_price": price,
                    "cost_price": (price * Decimal("0.70")).quantize(Decimal("0.01")),
                    "stock_quantity": item["stock"],
                    "reorder_level": 8,
                    "is_stocked": True,
                    "color": item["color"],
                    "icon": item["icon"],
                },
            )
            image_name = image_by_category[item["category"]]
            if not product.image and (Path(settings.MEDIA_ROOT) / image_name).is_file():
                product.image.name = image_name
                product.save(update_fields=("image", "updated_at"))
            if not product.static_image:
                static_image = static_image_by_name.get(name, "")
                if static_image:
                    product.static_image = static_image
                    product.save(update_fields=("static_image", "updated_at"))
            products[name] = product
        return products

    def _seed_customers(self):
        customers = {}
        for item in CREDITS:
            customer, _ = Customer.objects.get_or_create(
                name=item["name"],
                defaults={"phone": item["phone"], "location": "Asankare"},
            )
            customers[item["name"]] = customer
        for name in (
            "Rafaa Mensah",
            "Ama Serwaa",
            "Kwabena Mensah",
            "Kofi Agyeman",
            "Ama Mensah",
            "Kojo Boateng",
            "Esi Asare",
            "Yaw Asante",
        ):
            customer, _ = Customer.objects.get_or_create(name=name)
            customers[name] = customer
        return customers

    def _seed_credit_accounts(self, customers):
        for item in CREDITS:
            last_sale = datetime.strptime(item["date"], "%d %b %Y").date()
            due_date = datetime.strptime(item["due"], "%d %b %Y").date()
            CreditAccount.objects.get_or_create(
                customer=customers[item["name"]],
                last_credit_sale=last_sale,
                due_date=due_date,
                defaults={
                    "balance": Decimal(item["balance"].replace("GHC ", "").replace(",", "")),
                },
            )

    def _seed_sales(self, customers, products):
        method_map = {
            "Cash": Sale.PaymentMethod.CASH,
            "Mobile Money": Sale.PaymentMethod.MOBILE_MONEY,
            "Credit": Sale.PaymentMethod.CREDIT,
        }
        product_lookup = {
            "Voltic Water": products["Voltic Water 500ml"],
            "Rush Energy": products["Rush Energy 250ml"],
            "Bottled water": products["Voltic Water 500ml"],
        }
        for item in SALES:
            reference = item["ref"].lstrip("#")
            created_at = timezone.make_aware(
                datetime.strptime(f"19 Dec 2026 {item['time']}", "%d %b %Y %I:%M %p")
            )
            amount = Decimal(item["amount"].replace("GHC ", "").replace(",", ""))
            payment_method = method_map[item["method"]]
            sale, created = Sale.objects.get_or_create(
                reference=reference,
                defaults={
                    "customer": customers[item["name"]],
                    "payment_method": payment_method,
                    "status": Sale.Status.CREDIT if payment_method == Sale.PaymentMethod.CREDIT else Sale.Status.COMPLETED,
                    "subtotal": amount,
                    "total": amount,
                    "created_at": created_at,
                },
            )
            if not created or sale.items.exists():
                continue
            name, quantity_text = item["items"].rsplit(" × ", 1)
            quantity = int(quantity_text)
            unit_price = (amount / quantity).quantize(Decimal("0.01"))
            product = product_lookup.get(name)
            unit_cost = (unit_price * Decimal("0.70")).quantize(Decimal("0.01"))
            SaleItem.objects.create(
                sale=sale,
                product=product,
                product_name=name,
                quantity=quantity,
                unit_price=unit_price,
                unit_cost=unit_cost,
            )

    def _seed_expenses(self):
        category_map = {
            "Transport": Expense.Category.TRANSPORT,
            "Loading": Expense.Category.LOADING,
            "Utilities": Expense.Category.UTILITIES,
            "Shop supplies": Expense.Category.SHOP_SUPPLIES,
        }
        for item in EXPENSES:
            timestamp = datetime.strptime(
                f"{item['date']} 2026",
                "%d %b, %I:%M %p %Y",
            )
            created_at = timezone.make_aware(timestamp)
            Expense.objects.get_or_create(
                description=item["description"],
                created_at=created_at,
                defaults={
                    "category": category_map[item["category"]],
                    "amount": Decimal(item["amount"].replace("GHC ", "").replace(",", "")),
                    "payment_method": Expense.PaymentMethod.CASH,
                },
            )

    def _seed_team(self):
        team_rows = list(TEAM) + [
            {
                "name": "Esi Asare",
                "email": "esi.asare@example.com",
                "phone": "024 555 12 34",
                "role": "Admin",
                "status": "Active",
                "last_active": "Yesterday",
                "tone": "purple",
            },
            {
                "name": "Yaw Asante",
                "email": "yaw.asante@example.com",
                "phone": "020 555 67 89",
                "role": "Salesperson",
                "status": "Active",
                "last_active": "Yesterday",
                "tone": "orange",
            },
        ]
        today = timezone.localdate()
        for item in team_rows:
            last_active = item["last_active"]
            if last_active == "Yesterday":
                date = today - timedelta(days=1)
                hour, minute = 9, 0
            else:
                _, time_text = last_active.split(", ", 1)
                date = today
                parsed = datetime.strptime(time_text, "%I:%M %p")
                hour, minute = parsed.hour, parsed.minute
            last_active_at = timezone.make_aware(
                datetime.combine(date, datetime.min.time()).replace(hour=hour, minute=minute)
            )
            TeamMember.objects.get_or_create(
                email=item["email"],
                defaults={
                    "name": item["name"],
                    "phone": item["phone"],
                    "role": item["role"],
                    "is_active": item["status"] == "Active",
                    "avatar_tone": item["tone"],
                    "last_active_at": last_active_at,
                },
            )

    def _seed_audit_events(self):
        category_map = {
            "Login": AuditEvent.Category.LOGIN,
            "Sale": AuditEvent.Category.SALE,
            "Inventory": AuditEvent.Category.INVENTORY,
            "Payment": AuditEvent.Category.PAYMENT,
            "Expense": AuditEvent.Category.EXPENSE,
        }
        today = timezone.localdate()
        for item in AUDIT_EVENTS:
            day = today - timedelta(days=1) if item["time"].startswith("Yesterday") else today
            time_text = item["time"].split(", ", 1)[-1]
            parsed = datetime.strptime(time_text, "%I:%M %p")
            created_at = timezone.make_aware(
                datetime.combine(day, datetime.min.time()).replace(
                    hour=parsed.hour,
                    minute=parsed.minute,
                )
            )
            AuditEvent.objects.get_or_create(
                title=item["title"],
                detail=item["detail"],
                created_at=created_at,
                defaults={
                    "icon": item["icon"],
                    "category": category_map[item["tag"]],
                    "tone": item["tone"],
                },
            )

    def _seed_stock_movement(self, products):
        product = products["Voltic Water 500ml"]
        StockMovement.objects.get_or_create(
            product=product,
            quantity_change=24,
            reason="Restock delivery",
            defaults={"recorded_by": None},
        )
