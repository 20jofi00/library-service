from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from books.models import Book
from borrowings.models import Borrowing

User = get_user_model()


class BorrowingTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            email="user@example.com",
            password="Strong-pass-123!",
        )

        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="Strong-pass-123!",
        )

        self.admin = User.objects.create_superuser(
            email="admin@example.com",
            password="Strong-pass-123!",
        )

        self.book = Book.objects.create(
            title="1984",
            author="George Orwell",
            cover="HARD",
            inventory=1,
            daily_fee="2.50",
        )

        self.client.force_authenticate(self.user)

    def create_borrowing(self):
        return self.client.post(
            "/api/borrowings/",
            {
                "book": self.book.id,
                "expected_return_date": (
                    timezone.localdate() + timedelta(days=7)
                ).isoformat(),
            },
            format="json",
        )

    def test_create_borrowing_decreases_inventory(self):
        response = self.create_borrowing()

        self.book.refresh_from_db()
        borrowing = Borrowing.objects.get()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.book.inventory, 0)
        self.assertEqual(borrowing.user, self.user)

    def test_cannot_borrow_unavailable_book(self):
        self.book.inventory = 0
        self.book.save()

        response = self.create_borrowing()

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Borrowing.objects.exists())

    def test_cannot_borrow_with_past_return_date(self):
        response = self.client.post(
            "/api/borrowings/",
            {
                "book": self.book.id,
                "expected_return_date": (
                    timezone.localdate() - timedelta(days=1)
                ).isoformat(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_user_sees_only_own_borrowings(self):
        self.create_borrowing()

        other_borrowing = Borrowing.objects.create(
            book=self.book,
            user=self.other_user,
            expected_return_date=timezone.localdate(),
        )

        response = self.client.get("/api/borrowings/")
        detail_response = self.client.get(
            f"/api/borrowings/{other_borrowing.id}/"
        )

        self.assertEqual(len(response.data), 1)
        self.assertEqual(detail_response.status_code, 404)

    def test_admin_can_filter_borrowings_by_user(self):
        self.create_borrowing()

        Borrowing.objects.create(
            book=self.book,
            user=self.other_user,
            expected_return_date=timezone.localdate(),
        )

        self.client.force_authenticate(self.admin)

        response = self.client.get(f"/api/borrowings/?user_id={self.user.id}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["user"], self.user.id)

    def test_return_book_only_once(self):
        response = self.create_borrowing()
        borrowing_id = response.data["id"]

        url = f"/api/borrowings/{borrowing_id}/return/"

        first_return = self.client.post(url)
        second_return = self.client.post(url)

        self.book.refresh_from_db()
        borrowing = Borrowing.objects.get(id=borrowing_id)

        self.assertEqual(first_return.status_code, 200)
        self.assertEqual(second_return.status_code, 400)
        self.assertIsNotNone(borrowing.actual_return_date)
        self.assertEqual(self.book.inventory, 1)
        self.assertEqual(
            first_return.data["book"]["inventory"],
            1,
        )

    def test_filter_active_borrowings(self):
        self.create_borrowing()

        Borrowing.objects.create(
            book=self.book,
            user=self.user,
            expected_return_date=timezone.localdate(),
            actual_return_date=timezone.localdate(),
        )

        active = self.client.get("/api/borrowings/?is_active=true")
        returned = self.client.get("/api/borrowings/?is_active=false")

        self.assertEqual(len(active.data), 1)
        self.assertEqual(len(returned.data), 1)

    def test_user_cannot_return_someone_elses_book(self):
        borrowing = Borrowing.objects.create(
            book=self.book,
            user=self.other_user,
            expected_return_date=timezone.localdate(),
        )

        response = self.client.post(f"/api/borrowings/{borrowing.id}/return/")

        borrowing.refresh_from_db()
        self.book.refresh_from_db()

        self.assertEqual(response.status_code, 404)
        self.assertIsNone(borrowing.actual_return_date)
        self.assertEqual(self.book.inventory, 1)
