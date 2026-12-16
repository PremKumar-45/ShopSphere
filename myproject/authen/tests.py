from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse


class AuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('sam', 'sam@example.com', 'pass12345', first_name='Sam')

    def test_register_requires_unique_email(self):
        data = {'first_name': 'A', 'last_name': 'B', 'email': 'sam@example.com', 'username': 'newbie',
                'password1': 'Str0ng-pass-99', 'password2': 'Str0ng-pass-99'}
        r = self.client.post(reverse('register'), data)
        self.assertContains(r, 'already exists')
        data['email'] = 'new@example.com'
        self.assertRedirects(self.client.post(reverse('register'), data), reverse('login_'))
        self.assertTrue(User.objects.filter(username='newbie').exists())

    def test_login_redirects_to_next_and_blocks_external(self):
        r = self.client.post(reverse('login_'), {'username': 'sam', 'password': 'pass12345', 'next': '/wishlist/'})
        self.assertRedirects(r, '/wishlist/', fetch_redirect_response=False)
        self.client.logout()
        r = self.client.post(reverse('login_'), {'username': 'sam', 'password': 'pass12345', 'next': 'https://evil.example'})
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)

    def test_profile_and_update(self):
        self.client.login(username='sam', password='pass12345')
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)
        r = self.client.post(reverse('update'), {'username': 'sam', 'first_name': 'Samuel', 'last_name': 'X', 'email': 'sam@example.com'})
        self.assertRedirects(r, reverse('profile'))
        self.user.refresh_from_db(); self.assertEqual(self.user.first_name, 'Samuel')

    def test_forgot_password_flow(self):
        self.assertEqual(self.client.get(reverse('password_reset')).status_code, 200)
        r = self.client.post(reverse('password_reset'), {'email': 'sam@example.com'})
        self.assertRedirects(r, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/authen/forgot-password/confirm/', mail.outbox[0].body)
        self.assertEqual(self.client.get(reverse('password_reset_done')).status_code, 200)

    def test_logout(self):
        self.client.login(username='sam', password='pass12345')
        self.client.get(reverse('logout_'))
        self.assertEqual(self.client.get(reverse('profile')).status_code, 302)
