from django.urls import path
from .web_views import book_list

urlpatterns = [
    path('', book_list, name='book_list'),
]
