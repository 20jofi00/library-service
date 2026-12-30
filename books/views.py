from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAdminUser
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.response import Response


from books.models import Book
from books.serializers import BookSerializer


class BookViewSet(viewsets.ModelViewSet):
    serializer_class = BookSerializer
    queryset = Book.objects.all()

    def get_permissions(self):
        if self.action in ("retrieve", "list"):
            return [AllowAny()]
        return [IsAdminUser()]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete a book with borrowings."},
                status=status.HTTP_409_CONFLICT,
            )
