from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BookViewSet

# The router auto-generates standard REST URL patterns for the ViewSet
router = DefaultRouter()
router.register(r'books', BookViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
