from django.db import transaction
from django.utils import timezone
from rest_framework.serializers import ModelSerializer
from rest_framework.exceptions import ValidationError

from books.models import Book
from books.serializers import BookSerializer
from borrowings.models import Borrowing


class BorrowingSerializer(ModelSerializer):
    book = BookSerializer(read_only=True)

    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
            "book",
            "user",
        )


class BorrowingCreateSerializer(ModelSerializer):
    class Meta:
        model = Borrowing
        fields = (
            "id",
            "expected_return_date",
            "book",
        )

    def validate(self, attrs):
        if timezone.localdate() > attrs["expected_return_date"]:
            raise ValidationError("incorrect expected_return_date")
        return super().validate(attrs)

    def create(self, validated_data):
        book_id = validated_data["book"].pk
        with transaction.atomic():
            book = Book.objects.select_for_update().get(pk=book_id)
            if book.inventory == 0:
                raise ValidationError({"book": "This book is not available"})
            book.inventory -= 1
            book.save(update_fields=["inventory"])
            validated_data["book"] = book
            return Borrowing.objects.create(**validated_data)
