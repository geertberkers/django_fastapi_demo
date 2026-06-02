from django.shortcuts import render
from .models import Book


def book_list(request):
    """Render an HTML page listing all books."""
    books = Book.objects.all()
    return render(request, 'books/book_list.html', {'books': books})
