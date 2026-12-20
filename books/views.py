from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAdminUser


from books.models import Book
from books.serializers import BookSerializer


class BookViewSet(viewsets.ModelViewSet):
    serializer_class = BookSerializer
    queryset = Book.objects.all()

    def get_permissions(self):
        if self.action in ("retrieve", "list"):
            return [AllowAny()]
        return [IsAdminUser()]
