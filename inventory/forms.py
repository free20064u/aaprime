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
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
    )
    reason = forms.CharField(
        max_length=160,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Reason for adjustment"}),
    )
    cost_price = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
        help_text="Update cost price for new stock being added (leave blank to keep current price, auto-calculated as 90% of selling price)",
    )
    selling_price = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
        help_text="Update selling price for new stock being added (cost price auto-calculated as 90% of this)",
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
            except Product.DoesNotExist:
                pass


    def clean(self):
        """Validate that cost price cannot exceed selling price, no auto-dependencies."""
        cleaned_data = super().clean()
        selling_price = cleaned_data.get("selling_price")
        cost_price = cleaned_data.get("cost_price")

        # Check if both cost_price and selling_price are provided
        if cost_price is not None and selling_price is not None:
            # Both provided - validate cost_price <= selling_price
            if cost_price > selling_price:
                raise ValidationError(
                    "Cost price cannot be greater than selling price. "
                    "Please adjust the prices so that cost price is less than or equal to selling price."
                )
            # No auto-dependencies - both used as-is
            # Keep the provided values as-is
        elif cost_price is not None and selling_price is None:
            # Only cost price provided - use as-is, no dependency on selling price
            pass
        elif selling_price is not None and cost_price is None:
            # Only selling price provided - use as-is, no dependency on cost price
            # No auto-calculation of cost price
            pass
        # If both are None, keep current product prices (initial values)

        return cleaned_data
