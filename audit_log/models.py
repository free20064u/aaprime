from django.conf import settings
from django.db import models
from django.utils import timezone


class AuditEvent(models.Model):
    """Model representing an audit event log entry."""
    class Category(models.TextChoices):
        LOGIN = "login", "Login"
        SALE = "sale", "Sale"
        INVENTORY = "inventory", "Inventory"
        PAYMENT = "payment", "Payment"
        EXPENSE = "expense", "Expense"
        USER = "user", "User"
        SETTINGS = "settings", "Settings"
        OTHER = "other", "Other"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    icon = models.CharField(max_length=64, default="bi-journal-text")
    title = models.CharField(max_length=160)
    detail = models.CharField(max_length=255)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    tone = models.CharField(max_length=16, default="blue")
    created_at = models.DateTimeField()

    class Meta:
        ordering = ("-created_at", "-pk")

    @property
    def tag(self):
        return self.get_category_display()

    @property
    def time(self):
        local_time = timezone.localtime(self.created_at)
        today = timezone.localdate()
        if local_time.date() == today:
            return f"Today, {local_time.strftime('%I:%M %p')}"
        if (today - local_time.date()).days == 1:
            return f"Yesterday, {local_time.strftime('%I:%M %p')}"
        return local_time.strftime("%d %b, %I:%M %p")

    def __str__(self):
        return self.title
