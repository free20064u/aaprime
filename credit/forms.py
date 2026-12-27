from django import forms

from .models import CreditAccount, Customer


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ("name", "phone", "location")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
        }


class CreditPaymentForm(forms.Form):
    amount = forms.DecimalField(
        min_value=0.01,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0.01", "step": "0.01"}),
    )
    payment_method = forms.ChoiceField(
        choices=(
            ("cash", "Cash"),
            ("mobile_money", "Mobile Money"),
            ("bank", "Bank"),
        ),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, account: CreditAccount, **kwargs):
        self.account = account
        super().__init__(*args, **kwargs)

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount > self.account.balance:
            raise forms.ValidationError("Payment cannot exceed the outstanding balance.")
        return amount
