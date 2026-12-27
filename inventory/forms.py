from django import forms
from django.core.exceptions import ValidationError

from products.models import Product


class StockAdjustmentForm(forms.Form):
    """Form for adjusting stock levels of a product."""
    DIRECTION_CHOICES = (
        ("add", "Add stock"),
        ("remove", "Remove stock"),
    )

    product = forms.ModelChoiceField(
        queryset=Product.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    direction = forms.ChoiceField(
        choices=DIRECTION_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    quantity = forms.IntegerField(
        min_value=0,
        initial=0,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
        help_text="Enter 0 to update prices without changing stock quantity.",
    )
    reason = forms.CharField(
        max_length=160,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Reason for adjustment"}),
    )
    cost_price = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
        help_text="Leave blank to keep the current cost price.",
    )
    selling_price = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
        help_text="Leave blank to keep the current selling price.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(
            is_active=True,
            is_stocked=True,
        ).order_by("name")

        # Set initial prices from the selected product if provided
        initial_product_id = self.data.get("product") or kwargs.get("initial", {}).get("product")
        if initial_product_id:
            try:
                product = Product.objects.get(pk=initial_product_id)
                self.fields["cost_price"].initial = product.cost_price
                self.fields["selling_price"].initial = product.selling_price
            except (Product.DoesNotExist, ValueError, TypeError):
                pass

    def clean(self):
        """Validate price bounds and require a reason when changing stock quantity."""
        cleaned_data = super().clean()
        quantity = cleaned_data.get("quantity") or 0
        reason = (cleaned_data.get("reason") or "").strip()
        selling_price = cleaned_data.get("selling_price")
        cost_price = cleaned_data.get("cost_price")
        product = cleaned_data.get("product")

        if quantity > 0 and not reason:
            self.add_error("reason", "Enter a reason for the stock quantity adjustment.")
        cleaned_data["reason"] = reason

        effective_selling = selling_price if selling_price is not None else (product.selling_price if product else None)
        effective_cost = cost_price if cost_price is not None else (product.cost_price if product else None)
        if effective_cost is not None and effective_selling is not None and effective_cost > effective_selling:
            raise ValidationError(
                "Cost price cannot be greater than selling price. "
                "Please adjust the prices so that cost price is less than or equal to selling price."
            )

        if quantity == 0 and cost_price is None and selling_price is None:
            raise ValidationError("Enter a stock quantity to adjust or provide a new price.")

        return cleaned_data
