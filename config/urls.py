from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/users/", include("users.urls", namespace="users")),
    path("api/", include("books.urls", namespace="books")),
    path("api/", include("borrowings.urls", namespace="borrowings")),
]
