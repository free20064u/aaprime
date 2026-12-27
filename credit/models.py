from django.conf import settings
from django.db import models
from django.utils import timezone


class Customer(models.Model):
    """Model representing a customer with credit accounts."""
    name = models.CharField(max_length=160)
    phone = models.CharField(max_length=32, blank=True)
    location = models.CharField(max_length=120, blank=True, default="Asankare")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name

    @property
    def balance(self):
        return self.total_credit_balance

    @property
    def total_credit_balance(self):
        return getattr(self, "open_balance", 0)

    @property
    def last_credit_sale_date(self):
        return getattr(self, "latest_credit_sale", None)

    @property
    def earliest_credit_due_date(self):
        return getattr(self, "earliest_due_date", None)

    @property
    def status(self):
        due_date = self.earliest_credit_due_date
        if not due_date:
            return "On track"
        today = timezone.localdate()
        if due_date < today:
            return "Overdue"
        if (due_date - today).days <= 7:
            return "Due soon"
        return "On track"

    @property
    def initials(self):
        return "".join(part[0] for part in self.name.split()[:2]).upper()

    @property
    def date(self):
        return self.last_credit_sale_date.strftime("%d %b %Y") if self.last_credit_sale_date else "—"

    @property
    def due(self):
        return self.earliest_credit_due_date.strftime("%d %b %Y") if self.earliest_credit_due_date else "—"

    @property
    def tone(self):
        return {"Overdue": "orange", "Due soon": "purple", "On track": "green"}[self.status]


class CreditAccount(models.Model):
    """Model representing a credit account for a customer."""
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="credit_accounts")
    sale = models.ForeignKey(
        "sales.Sale",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credit_accounts",
    )
    balance = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField()
    last_credit_sale = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("due_date", "customer__name")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(balance__gte=0),
                name="credit_account_balance_nonnegative",
            ),
        ]

    @property
    def status(self):
        if self.balance == 0:
            return "Paid"
        today = timezone.localdate()
        if self.due_date < today:
            return "Overdue"
        if (self.due_date - today).days <= 7:
            return "Due soon"
        return "On track"

    @property
    def initials(self):
        return "".join(part[0] for part in self.customer.name.split()[:2]).upper()

    @property
    def name(self):
        return self.customer.name

    @property
    def phone(self):
        return self.customer.phone

    @property
    def location(self):
        return self.customer.location

    @property
    def date(self):
        return self.last_credit_sale.strftime("%d %b %Y")

    @property
    def due(self):
        return self.due_date.strftime("%d %b %Y")

    @property
    def tone(self):
        return {"Overdue": "orange", "Due soon": "purple", "On track": "green", "Paid": "blue"}[self.status]

    def __str__(self):
        return f"{self.customer} — {self.balance}"

    @property
    def paid_amount(self):
        return sum((payment.amount for payment in self.payments.all()), 0)

    @property
    def original_amount(self):
        return self.sale.total if self.sale else self.balance + self.paid_amount


class CreditPayment(models.Model):
    """Model representing a credit payment made by a customer."""
    account = models.ForeignKey(CreditAccount, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=(
        ("cash", "Cash"),
        ("mobile_money", "Mobile Money"),
        ("bank", "Bank"),
    ))
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credit_payments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="credit_payment_amount_positive",
            ),
        ]

    def __str__(self):
        return f"{self.account.customer} payment {self.amount}"
