import hashlib

from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower


class CustomUserManager(UserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")

        email = email.strip().lower()

        username = extra_fields.pop("username", None) or email
        if len(username) > 150:
            suffix = hashlib.sha256(email.encode("utf-8")).hexdigest()[:12]
            username = f"{email[:137]}-{suffix}"

        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        try:
            user.save(using=self._db)
        except ValidationError as error:
            raise ValueError(str(error)) from error
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superusers must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superusers must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    """Custom user model using email as the username field."""

    email = models.EmailField(blank=False, max_length=254, unique=True)
    groups = models.ManyToManyField(
        "auth.Group",
        blank=True,
        db_table="auth_user_groups",
        help_text="The groups this user belongs to.",
        related_name="user_set",
        related_query_name="user",
        verbose_name="groups",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        blank=True,
        db_table="auth_user_user_permissions",
        help_text="Specific permissions for this user.",
        related_name="user_set",
        related_query_name="user",
        verbose_name="user permissions",
    )
    objects = CustomUserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []  # noqa: RUF012

    class Meta:
        db_table = "auth_user"
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                Lower("email"),
                name="acct_user_email_ci_uniq",
            ),
        ]

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.username and self.username == self.email and len(self.username) > 150:
            suffix = hashlib.sha256(self.email.encode("utf-8")).hexdigest()[:12]
            self.username = f"{self.email[:137]}-{suffix}"
        super().save(*args, **kwargs)
