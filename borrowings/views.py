from rest_framework import viewsets

from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer


class BorrowingsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = BorrowingSerializer
    queryset = Borrowing.objects.select_related("user", "book")

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.is_staff:
            return queryset

        return queryset.filter(user=self.request.user)
