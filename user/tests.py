from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class UserAuthTests(APITestCase):
    def setUp(self):
        self.register_url = "/register/"
        self.token_url = "/token/"
        self.telegram_url = "/telegram/"

    def test_register_user(self):
        payload = {"email": "new@example.com", "password": "StrongPass123"}
        response = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="new@example.com").exists())
        user = User.objects.get(email="new@example.com")
        self.assertTrue(user.check_password("StrongPass123"))
        self.assertNotIn("password", response.data)

    def test_register_duplicate_email_is_rejected(self):
        User.objects.create_user(email="dup@example.com", password="StrongPass123")
        payload = {"email": "dup@example.com", "password": "StrongPass123"}

        response = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_obtain_jwt_token(self):
        User.objects.create_user(email="token@example.com", password="StrongPass123")
        payload = {"email": "token@example.com", "password": "StrongPass123"}

        response = self.client.post(self.token_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_telegram_connect_requires_authentication(self):
        response = self.client.patch(
            self.telegram_url, {"tg_chat_id": 123456}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_connect_telegram(self):
        user = User.objects.create_user(
            email="tg@example.com", password="StrongPass123"
        )
        self.client.force_authenticate(user)

        response = self.client.patch(
            self.telegram_url, {"tg_chat_id": 123456789}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertEqual(user.tg_chat_id, 123456789)

    def test_authenticated_user_can_clear_telegram(self):
        user = User.objects.create_user(
            email="tg2@example.com", password="StrongPass123", tg_chat_id=111
        )
        self.client.force_authenticate(user)

        response = self.client.patch(
            self.telegram_url, {"tg_chat_id": None}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertIsNone(user.tg_chat_id)
