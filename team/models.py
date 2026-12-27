from django.conf import settings
from django.db import models
from django.utils import timezone


class TeamMember(models.Model):
    """Model representing a team member/staff member."""

    class Role(models.TextChoices):
        OWNER = "Owner", "Owner"
        ADMIN = "Admin", "Admin"
        SALESPERSON = "Salesperson", "Salesperson"

    name = models.CharField(max_length=160)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=32, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.SALESPERSON)
    is_active = models.BooleanField(default=True)
    avatar_tone = models.CharField(max_length=16, default="blue")
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="team_member",
    )
    last_active_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    @property
    def initials(self):
        return "".join(part[0] for part in self.name.split()[:2]).upper()

    @property
    def status(self):
        return "Active" if self.is_active else "Inactive"

    @property
    def last_active(self):
        if not self.last_active_at:
            return "Never"
        local_time = timezone.localtime(self.last_active_at)
        today = timezone.localdate()
        if local_time.date() == today:
            return f"Today, {local_time.strftime('%I:%M %p')}"
        if (today - local_time.date()).days == 1:
            return "Yesterday"
        return local_time.strftime("%d %b %Y")

    def __str__(self):
        return self.name
