from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError
from django.db.models import Q

User = get_user_model()


class EmailAuthenticationForm(AuthenticationForm):
    """Form for authenticating users with email instead of username."""

    error_messages = {  # noqa: RUF012
        "invalid_login": "Please enter a correct email address and password.",
        "inactive": "This account is inactive.",
    }
    username = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={
                "autofocus": True,
                "autocomplete": "email",
                "class": "form-control auth-input",
                "placeholder": "you@example.com",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "class": "form-control auth-input",
                "placeholder": "Enter your password",
            }
        ),
    )


class RegistrationForm(UserCreationForm):
    """Form for user registration with first name, last name, and email."""

    first_name = forms.CharField(
        label="First name",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "given-name",
                "class": "form-control auth-input",
                "placeholder": "First name",
            }
        ),
    )
    last_name = forms.CharField(
        label="Last name",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "family-name",
                "class": "form-control auth-input",
                "placeholder": "Last name",
            }
        ),
    )
    email = forms.EmailField(
        label="Email address",
        max_length=150,
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "class": "form-control auth-input",
                "placeholder": "you@example.com",
            }
        ),
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "class": "form-control auth-input",
                "placeholder": "Create a password",
            }
        ),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "class": "form-control auth-input",
                "placeholder": "Enter your password again",
            }
        ),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User._default_manager.filter(
            Q(email__iexact=email) | Q(username__iexact=email)
        ).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.username = user.email
        if commit:
            user.save()
        return user


class CustomUserCreationForm(UserCreationForm):
    """Form for creating a new custom user with email as the username."""

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name", "is_staff", "is_superuser")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].strip().lower()
        user.username = user.email
        if commit:
            user.save()
        return user


class CustomUserChangeForm(forms.ModelForm):
    """Form for changing custom user settings."""

    class Meta:
        model = User
        fields = (
            "email",
            "first_name",
            "last_name",
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
            "user_permissions",
        )
