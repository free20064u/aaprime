--from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse


User = get_user_model()


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class AccountFlowTests(TestCase):
    def test_workspace_redirects_to_email_login_when_signed_out(self):
        response = self.client.get(reverse('dashboard:dashboard'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.headers['Location'],
            f"{reverse('accounts:login')}?next={reverse('dashboard:dashboard')}",
        )

    def test_registration_login_by_email_and_logout(self):
        password = 'N0t-a-common-password-426!'
        response = self.client.post('/accounts/register/', {
            'first_name': 'Ama',
            'last_name': 'Mensah',
            'email': 'ama@example.com',
            'password1': password,
            'password2': password,
        })

        self.assertRedirects(response, '/accounts/login/')
        user = User.objects.get(email='ama@example.com')
        self.assertEqual(user.username, 'ama@example.com')
        self.assertEqual(User.USERNAME_FIELD, 'email')
        self.assertTrue(user.check_password(password))

        response = self.client.post('/accounts/login/', {
            'username': 'AMA@EXAMPLE.COM',
            'password': password,
        })

        self.assertRedirects(response, reverse('dashboard:dashboard'))
        dashboard_response = self.client.get(reverse('dashboard:dashboard'))
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertContains(
            dashboard_response,
            f'action="{reverse("accounts:logout")}"',
        )

        response = self.client.post('/accounts/logout/')
        self.assertRedirects(response, '/accounts/login/')
        self.assertEqual(self.client.get(reverse('dashboard:dashboard')).status_code, 302)

    def test_registration_rejects_case_insensitive_duplicate_email(self):
        User.objects.create_user(
            username='existing@example.com',
            email='Existing@example.com',
            password='N0t-a-common-password-426!',
        )
        response = self.client.post('/accounts/register/', {
            'first_name': 'Another',
            'last_name': 'User',
            'email': 'existing@EXAMPLE.com',
            'password1': 'N0t-a-common-password-426!',
            'password2': 'N0t-a-common-password-426!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'An account with this email address already exists.')
        self.assertEqual(User.objects.count(), 1)
