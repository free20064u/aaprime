from django import forms
from django.contrib.auth.forms import PasswordChangeForm

from .models import ShopSettings


class ShopSettingsForm(forms.ModelForm):
    """Form for configuring shop settings."""
    class Meta:
        model = ShopSettings
        fields = ("business_name", "phone_number", "location", "currency")
        widgets = {
            "business_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
            "currency": forms.Select(
                choices=(("GHC", "Ghana Cedi (GHC)"),),
                attrs={"class": "form-select"},
            ),
        }


class PreferencesForm(forms.ModelForm):
    """Form for configuring shop preferences."""
    class Meta:
        model = ShopSettings
        fields = ("default_payment_method", "credit_due_days", "offline_mode")
        widgets = {
            "default_payment_method": forms.Select(attrs={"class": "form-select"}),
            "credit_due_days": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 365}),
            "offline_mode": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_credit_due_days(self):
        days = self.cleaned_data["credit_due_days"]
        if not 1 <= days <= 365:
            raise forms.ValidationError("Enter a credit due period between 1 and 365 days.")
        return days


class ReceiptSettingsForm(forms.ModelForm):
    """Form for configuring receipt settings."""
    class Meta:
        model = ShopSettings
        fields = (
            "receipt_footer",
            "receipt_show_phone",
            "receipt_show_location",
            "auto_print_receipt",
        )
        widgets = {
            "receipt_footer": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "receipt_show_phone": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "receipt_show_location": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "auto_print_receipt": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class AccountPasswordChangeForm(PasswordChangeForm):
    """Form for changing user account password."""
    old_password = forms.CharField(
        label="Current password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "current-password"}),
    )
    new_password1 = forms.CharField(
        label="New password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )
    new_password2 = forms.CharField(
        label="Confirm new password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )
