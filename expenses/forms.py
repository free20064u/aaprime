from django import forms

from .models import Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ("description", "category", "amount", "payment_method")
        widgets = {
            "description": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Transport to supplier",
            }),
            "category": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0.01",
                "step": "0.01",
                "placeholder": "0.00",
            }),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
        }
