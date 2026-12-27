from django import forms
from django.core.exceptions import ValidationError

from .models import Category, Product


class CategoryForm(forms.ModelForm):
    """Form for creating or updating a product category."""
    class Meta:
        model = Category
        fields = ("name", "sort_order")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Mineral Water"}),
            "sort_order": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
        }


class ProductImageField(forms.ImageField):
    """Image field for product images with size validation."""
    def clean(self, data, initial=None):
        image = super().clean(data, initial)
        if image and image.size > 5 * 1024 * 1024:
            raise ValidationError("Product images must be 5 MB or smaller.")
        return image


class ProductForm(forms.ModelForm):
    """Form for creating or updating a product."""
    image = ProductImageField(
        required=False,
        label="Product image",
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
    )

    class Meta:
        model = Product
        fields = (
            "name",
            "category",
            "pack_size",
            "selling_price",
            "cost_price",
            "reorder_level",
            "is_stocked",
            "image",
            "color",
            "icon",
        )
        labels = {
            "is_stocked": "Track in inventory",
        }
        help_texts = {
            "is_stocked": "Include this product in stock counts and low-stock alerts.",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "pack_size": forms.TextInput(attrs={"class": "form-control"}),
            "selling_price": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "cost_price": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "reorder_level": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "is_stocked": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "color": forms.TextInput(attrs={"class": "form-control"}),
            "icon": forms.TextInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.order_by("name")

    def clean_is_stocked(self):
        is_stocked = self.cleaned_data["is_stocked"]
        if not is_stocked and self.instance.pk and self.instance.stock_quantity:
            raise ValidationError("Remove this product's stock before turning off inventory tracking.")
        return is_stocked
