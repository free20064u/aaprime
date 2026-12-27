import json

from django import forms
from django.core.exceptions import ValidationError

from credit.models import Customer
from .models import Sale


class CheckoutForm(forms.Form):
    items = forms.CharField(widget=forms.HiddenInput)
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.none(),
        required=False,
        empty_label="Walk-in customer",
        widget=forms.Select(attrs={"class": "form-select", "aria-label": "Select customer"}),
    )
    payment_method = forms.ChoiceField(
        choices=Sale.PaymentMethod.choices,
        widget=forms.HiddenInput,
    )
    discount = forms.DecimalField(
        min_value=0,
        max_digits=10,
        decimal_places=2,
        required=False,
        initial=0,
        widget=forms.HiddenInput,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["customer"].queryset = Customer.objects.order_by("name")

    def clean_items(self):
        raw_items = self.cleaned_data["items"]
        try:
            items = json.loads(raw_items)
        except json.JSONDecodeError as error:
            raise ValidationError("The sale items could not be read.") from error
        if not isinstance(items, list) or not items:
            raise ValidationError("Add at least one product before completing this sale.")

        normalized = []
        seen_product_ids = set()
        for item in items:
            if not isinstance(item, dict):
                raise ValidationError("The sale contains an invalid item.")
            product_id = item.get("product_id")
            quantity = item.get("quantity")
            if (
                isinstance(product_id, bool)
                or not isinstance(product_id, int)
                or isinstance(quantity, bool)
                or not isinstance(quantity, int)
                or quantity < 1
            ):
                raise ValidationError("Each item must have a valid product and quantity.")
            if product_id in seen_product_ids:
                raise ValidationError("Each product can only appear once in the submitted sale.")
            seen_product_ids.add(product_id)
            normalized.append({"product_id": product_id, "quantity": quantity})
        return normalized

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get("payment_method") == Sale.PaymentMethod.CREDIT
            and not cleaned_data.get("customer")
        ):
            self.add_error("customer", "Select a customer for a credit sale.")
        return cleaned_data
