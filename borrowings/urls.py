from django.urls import include, path
from rest_framework.routers import DefaultRouter

from borrowings.views import BorrowingsViewSet

router = DefaultRouter()
router.register("borrowings", BorrowingsViewSet)

app_name = "borrowings"

urlpatterns = [
    path("", include(router.urls)),
]
