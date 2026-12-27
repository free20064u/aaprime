from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q

from .models import TeamMember


class TeamMemberForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Temporary password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "autocomplete": "new-password",
            "placeholder": "Set a password for this account",
        }),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "autocomplete": "new-password",
            "placeholder": "Enter the password again",
        }),
    )

    class Meta:
        model = TeamMember
        fields = ("name", "email", "phone", "role", "is_active")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.user_id:
            self.fields["password1"].required = False
            self.fields["password2"].required = False
            self.fields.pop("password1")
            self.fields.pop("password2")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        user_model = get_user_model()
        users = user_model._default_manager.filter(Q(email__iexact=email) | Q(username__iexact=email))
        if self.instance.user_id:
            users = users.exclude(pk=self.instance.user_id)
        if users.exists():
            raise ValidationError("This email already belongs to an account.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        if not self.instance.user_id:
            if not password1:
                self.add_error("password1", "Set an initial password for this user.")
            if password1 != password2:
                self.add_error("password2", "The passwords do not match.")
        elif password1 or password2:
            if password1 != password2:
                self.add_error("password2", "The passwords do not match.")
        if password1:
            user_model = get_user_model()
            user = user_model(email=cleaned_data.get("email", ""))
            try:
                validate_password(password1, user)
            except ValidationError as error:
                self.add_error("password1", error)
        return cleaned_data
