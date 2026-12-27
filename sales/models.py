from django.conf import settings
from django.db import models
from django.utils import timezone


class Sale(models.Model):
    """Model representing a sales transaction."""
    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        MOBILE_MONEY = "mobile_money", "Mobile Money"
        CREDIT = "credit", "Credit"

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        CREDIT = "credit", "Credit"
        VOID = "void", "Voided"

    reference = models.CharField(max_length=24, unique=True, blank=True)
    customer = models.ForeignKey(
        "credit.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sales",
    )
    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sales",
    )
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLETED)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField()

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [
            models.CheckConstraint(
                condition=(
                    ~models.Q(payment_method="credit")
                    | models.Q(customer__isnull=False)
                ),
                name="sales_credit_sale_requires_customer",
            ),
        ]

    def save(self, *args, **kwargs):
        if self._state.adding and not self.reference:
            latest_pk = type(self).objects.order_by("-pk").values_list("pk", flat=True).first() or 0
            self.reference = f"SL-{latest_pk + 1:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.reference

    @property
    def name(self):
        return self.customer.name if self.customer else "Walk-in customer"

    @property
    def initials(self):
        return "".join(part[0] for part in self.name.split()[:2]).upper()

    @property
    def ref(self):
        return f"#{self.reference}"

    @property
    def items_text(self):
        return " · ".join(
            f"{item.product_name} × {item.quantity}"
            for item in self.items.all()
        )

    @property
    def time(self):
        return timezone.localtime(self.created_at).strftime("%I:%M %p")

    @property
    def method(self):
        return self.get_payment_method_display()

    @property
    def amount(self):
        return f"GHC {self.total:.2f}"

    @property
    def tone(self):
        return {
            self.PaymentMethod.CASH: "orange",
            self.PaymentMethod.MOBILE_MONEY: "purple",
            self.PaymentMethod.CREDIT: "blue",
        }[self.payment_method]

    @property
    def display_status(self):
        return self.get_status_display()

    @property
    def get_payment_method_display(self):
        return self.payment_method


class SaleItem(models.Model):
    """Model representing an item within a sales transaction."""
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sale_items",
    )
    product_name = models.CharField(max_length=160)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ("pk",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="sales_item_quantity_positive",
            ),
        ]

    @property
    def line_total(self):
        return self.unit_price * self.quantity
