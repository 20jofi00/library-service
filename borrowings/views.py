from rest_framework import mixins, viewsets
from rest_framework.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view

from borrowings.models import Borrowing
from books.models import Book
from borrowings.serializers import (
    BorrowingCreateSerializer,
    BorrowingSerializer,
)


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name="is_active", type=bool, description="Filter by active status."
            ),
            OpenApiParameter(
                name="user_id", type=int, description="Filter by user ID (admin only)."
            ),
        ]
    ),
    return_book=extend_schema(
        description="Return a borrowed book. Only its owner or an admin can return it.",
        request=None,
        responses={200: BorrowingSerializer},
    ),
)
class BorrowingsViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BorrowingSerializer
    queryset = Borrowing.objects.select_related("user", "book")

    @action(detail=True, methods=["post"], url_path="return")
    def return_book(self, request, pk=None):
        with transaction.atomic():
            borrowing = get_object_or_404(
                self.get_queryset().select_for_update(),
                pk=pk,
            )

            if borrowing.actual_return_date:
                raise ValidationError("Book already returned.")

            borrowing.actual_return_date = timezone.localdate()
            borrowing.save(update_fields=["actual_return_date"])

            Book.objects.filter(pk=borrowing.book_id).update(
                inventory=F("inventory") + 1
            )
            borrowing.book.refresh_from_db()

        serializer = BorrowingSerializer(borrowing)
        return Response(serializer.data)

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        user = self.request.user

        if not user.is_staff:
            queryset = queryset.filter(user=user)
        else:
            user_id = params.get("user_id")

            if user_id is not None:
                if not user_id.isdigit() or int(user_id) < 1:
                    raise ValidationError({"user_id": "Enter a positive integer"})
                queryset = queryset.filter(user_id=int(user_id))

        is_active = params.get("is_active")
        if is_active is not None:
            value = is_active.lower()

            if value not in ("true", "false"):
                raise ValidationError({"is_active": "Use true or false."})

            queryset = queryset.filter(actual_return_date__isnull=(value == "true"))

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return BorrowingCreateSerializer
        return BorrowingSerializer
