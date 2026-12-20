from rest_framework import mixins, viewsets
from rest_framework.exceptions import ValidationError

from borrowings.models import Borrowing
from borrowings.serializers import (
    BorrowingCreateSerializer,
    BorrowingSerializer,
)


class BorrowingsViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BorrowingSerializer
    queryset = Borrowing.objects.select_related("user", "book")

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
                    raise ValidationError(
                        {"user_id": "Enter a positive integer"}
                    )
                queryset = queryset.filter(user_id=int(user_id))

        is_active = params.get("is_active")
        if is_active is not None:
            value = is_active.lower()

            if value not in ("true", "false"):
                raise ValidationError({"is_active": "Use true or false."})

            queryset = queryset.filter(
                actual_return_date__isnull=(value == "true")
            )

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return BorrowingCreateSerializer
        return BorrowingSerializer
