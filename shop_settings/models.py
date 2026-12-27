from django.db import models


class ShopSettings(models.Model):
    """Model for shop settings configuration."""

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        MOBILE_MONEY = "mobile_money", "Mobile Money"

    business_name = models.CharField(
        max_length=160,
        default="A & A Prime Enterprise",
    )
    phone_number = models.CharField(
        max_length=32,
        blank=True,
        default="",
    )
    location = models.CharField(
        max_length=160,
        blank=True,
        default="",
    )
    currency = models.CharField(max_length=8, default="GHC")
    receipt_footer = models.TextField(default="Thank you for shopping with us!")
    offline_mode = models.BooleanField(default=True)
    default_payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
    )
    credit_due_days = models.PositiveSmallIntegerField(default=7)
    receipt_show_phone = models.BooleanField(default=True)
    receipt_show_location = models.BooleanField(default=True)
    auto_print_receipt = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.business_name
