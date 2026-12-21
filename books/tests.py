from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from django.utils import timezone

from borrowings.models import Borrowing
from books.models import Book

User = get_user_model()


class BookPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            email="user@example.com",
            password="Strong-pass-123!",
        )

        self.admin = User.objects.create_superuser(
            email="admin@example.com",
            password="Strong-pass-123!",
        )

        self.book_data = {
            "title": "1984",
            "author": "George Orwell",
            "cover": "HARD",
            "inventory": 2,
            "daily_fee": "2.50",
        }

        Book.objects.create(**self.book_data)

    def test_guest_can_read_books(self):
        response = self.client.get("/api/books/")
        self.assertEqual(response.status_code, 200)

    def test_guest_cannot_create_book(self):
        response = self.client.post(
            "/api/books/",
            self.book_data,
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def test_user_cannot_update_book(self):
        self.client.force_authenticate(self.user)
        book = Book.objects.first()

        response = self.client.patch(
            f"/api/books/{book.id}/",
            {"title": "New title"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_user_cannot_delete_book(self):
        self.client.force_authenticate(self.user)
        book = Book.objects.first()

        response = self.client.delete(f"/api/books/{book.id}/")

        self.assertEqual(response.status_code, 403)

    def test_admin_can_create_book(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            "/api/books/",
            self.book_data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_admin_cannot_delete_book_with_borrowing(self):
        book = Book.objects.first()

        Borrowing.objects.create(
            book=book,
            user=self.user,
            expected_return_date=timezone.localdate(),
        )

        self.client.force_authenticate(self.admin)

        response = self.client.delete(f"/api/books/{book.id}/")

        self.assertEqual(response.status_code, 409)
        self.assertTrue(Book.objects.filter(id=book.id).exists())
