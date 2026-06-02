from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Book
from .serializers import BookSerializer


class BookViewSet(viewsets.ModelViewSet):
    """
    A ViewSet providing full CRUD operations for Books.

    list:   GET  /api/books/          - List all books
    create: POST /api/books/          - Create a new book
    retrieve: GET /api/books/{id}/    - Get a single book
    update: PUT  /api/books/{id}/     - Update a book
    partial_update: PATCH /api/books/{id}/ - Partial update
    destroy: DELETE /api/books/{id}/  - Delete a book
    """
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'author', 'genre']
    ordering_fields = ['title', 'author', 'published_year', 'created_at']

    @action(detail=False, methods=['get'])
    def available(self, request):
        """GET /api/books/available/ - Returns only available books."""
        available_books = self.queryset.filter(available=True)
        serializer = self.get_serializer(available_books, many=True)
        return Response({
            'count': available_books.count(),
            'results': serializer.data
        })

    @action(detail=True, methods=['post'])
    def toggle_availability(self, request, pk=None):
        """POST /api/books/{id}/toggle_availability/ - Toggle available flag."""
        book = self.get_object()
        book.available = not book.available
        book.save()
        return Response({
            'id': book.id,
            'title': book.title,
            'available': book.available
        })
