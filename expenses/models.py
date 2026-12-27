from django.conf import settings
from django.db import models
from django.utils import timezone


class Expense(models.Model):
    """Model representing a business expense."""

    class Category(models.TextChoices):
        TRANSPORT = "transport", "Transport"
        LOADING = "loading", "Loading"
        UTILITIES = "utilities", "ECG & utilities"
        SHOP_SUPPLIES = "shop_supplies", "Shop supplies"
        OTHER = "other", "Other"

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        MOBILE_MONEY = "mobile_money", "Mobile Money"
        BANK = "bank", "Bank"

    description = models.CharField(max_length=200)
    category = models.CharField(max_length=24, choices=Category.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    created_at = models.DateTimeField()

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="expenses_amount_positive",
            ),
        ]

    def __str__(self):
        return self.description

    @property
    def date(self):
        return timezone.localtime(self.created_at).strftime("%d %b, %I:%M %p")

    @property
    def category_tone(self):
        return {
            self.Category.TRANSPORT: "orange",
            self.Category.LOADING: "purple",
            self.Category.UTILITIES: "green",
            self.Category.SHOP_SUPPLIES: "blue",
            self.Category.OTHER: "blue",
        }[self.category]

    @property
    def category_label(self):
        return self.get_category_display().replace("ECG & ", "")

    @property
    def payment_method_label(self):
        return self.get_payment_method_display()
