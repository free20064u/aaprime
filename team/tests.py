from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse

from audit_log.models import AuditEvent
from .models import TeamMember


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class TeamMemberViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="team-user",
            email="team@example.com",
            password="test-password",
        )
        self.client.force_login(user)

    def test_team_form_creates_member_and_audit_event(self):
        response = self.client.post(reverse("team:member_create"), {
            "name": "New Staff",
            "email": "new.staff@example.com",
            "phone": "0240000000",
            "role": TeamMember.Role.SALESPERSON,
            "is_active": "on",
            "password1": "Strong-test-password-426!",
            "password2": "Strong-test-password-426!",
        })

        self.assertRedirects(response, reverse("team:users"))
        member = TeamMember.objects.get(email="new.staff@example.com")
        self.assertTrue(member.is_active)
        self.assertEqual(member.user, get_user_model().objects.get(email=member.email))
        self.assertTrue(member.user.check_password("Strong-test-password-426!"))
        self.assertEqual(AuditEvent.objects.filter(title="Team member added").count(), 1)

        self.client.logout()
        response = self.client.post(reverse("accounts:login"), {
            "username": member.email.upper(),
            "password": "Strong-test-password-426!",
        })
        self.assertRedirects(response, reverse("dashboard:dashboard"))
