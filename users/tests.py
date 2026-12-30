from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()


class UserTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="user@example.com",
            password="Strong-pass-123!",
        )

    def test_user_registration(self):
        response = self.client.post(
            "/api/users/",
            {
                "email": "new@example.com",
                "password": "Strong-pass-123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            "/api/users/",
            {
                "email": "new@example.com",
                "password": "123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_user_cannot_make_themselves_admin(self):
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            "/api/users/me/",
            {"is_staff": True},
            format="json",
        )

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.user.is_staff)

    def test_user_can_view_profile(self):
        self.client.force_authenticate(self.user)

        response = self.client.get("/api/users/me/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], self.user.email)

    def test_user_can_update_profile(self):
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            "/api/users/me/",
            {"first_name": "Alex"},
            format="json",
        )

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.user.first_name, "Alex")

    def test_user_can_get_jwt_token(self):
        response = self.client.post(
            "/api/users/token/",
            {
                "email": "user@example.com",
                "password": "Strong-pass-123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_authentication_with_authorize_header(self):
        response = self.client.post(
            "/api/users/token/",
            {
                "email": "user@example.com",
                "password": "Strong-pass-123!",
            },
            format="json",
        )

        access_token = response.data["access"]

        self.client.credentials(HTTP_AUTHORIZE=f"Bearer {access_token}")

        response = self.client.get("/api/users/me/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], self.user.email)
