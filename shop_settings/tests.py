from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse

from audit_log.models import AuditEvent
from .models import ShopSettings


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ShopSettingsViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="settings-user",
            email="settings@example.com",
            password="test-password",
        )
        self.client.force_login(user)

    def test_settings_form_persists_shop_profile(self):
        response = self.client.post(reverse("shop_settings:settings"), {
            "action": "profile",
            "business_name": "Corner Shop",
            "phone_number": "+233240000000",
            "location": "Asankare",
            "currency": "GHC",
        })

        self.assertRedirects(response, f"{reverse('shop_settings:settings')}#shop")
        settings = ShopSettings.objects.get(pk=1)
        self.assertEqual(settings.business_name, "Corner Shop")
        self.assertEqual(AuditEvent.objects.filter(category=AuditEvent.Category.SETTINGS).count(), 1)

    def test_preferences_and_receipt_settings_persist(self):
        response = self.client.post(reverse("shop_settings:settings"), {
            "action": "preferences",
            "default_payment_method": ShopSettings.PaymentMethod.MOBILE_MONEY,
            "credit_due_days": 14,
            "offline_mode": "on",
        })

        self.assertRedirects(response, f"{reverse('shop_settings:settings')}#preferences")
        settings = ShopSettings.objects.get(pk=1)
        self.assertEqual(settings.default_payment_method, ShopSettings.PaymentMethod.MOBILE_MONEY)
        self.assertEqual(settings.credit_due_days, 14)
        self.assertTrue(settings.offline_mode)

        response = self.client.post(reverse("shop_settings:settings"), {
            "action": "receipt",
            "receipt_footer": "Come again soon.",
            "receipt_show_phone": "on",
            "auto_print_receipt": "on",
        })

        self.assertRedirects(response, f"{reverse('shop_settings:settings')}#receipt")
        settings.refresh_from_db()
        self.assertEqual(settings.receipt_footer, "Come again soon.")
        self.assertTrue(settings.receipt_show_phone)
        self.assertFalse(settings.receipt_show_location)
        self.assertTrue(settings.auto_print_receipt)

    def test_password_change_keeps_user_signed_in(self):
        response = self.client.post(reverse("shop_settings:settings"), {
            "action": "password",
            "old_password": "test-password",
            "new_password1": "A-secure-new-password-426!",
            "new_password2": "A-secure-new-password-426!",
        })

        self.assertRedirects(response, f"{reverse('shop_settings:settings')}#security")
        user = get_user_model().objects.get(email="settings@example.com")
        self.assertTrue(user.check_password("A-secure-new-password-426!"))
        self.assertEqual(self.client.get(reverse("shop_settings:settings")).status_code, 200)
        self.assertTrue(AuditEvent.objects.filter(title="Password changed").exists())
