from django.core.management.base import BaseCommand
from books.models import Book


SAMPLE_BOOKS = [
    {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "isbn": "9780132350884",
        "genre": "Programming",
        "published_year": 2008,
        "description": "A handbook of agile software craftsmanship.",
        "available": True,
    },
    {
        "title": "The Pragmatic Programmer",
        "author": "David Thomas",
        "isbn": "9780135957059",
        "genre": "Programming",
        "published_year": 2019,
        "description": "Your journey to mastery.",
        "available": True,
    },
    {
        "title": "Kotlin in Action",
        "author": "Dmitry Jemerov",
        "isbn": "9781617293290",
        "genre": "Programming",
        "published_year": 2017,
        "description": "A deep dive into the Kotlin language.",
        "available": True,
    },
    {
        "title": "Designing Data-Intensive Applications",
        "author": "Martin Kleppmann",
        "isbn": "9781449373320",
        "genre": "Systems",
        "published_year": 2017,
        "description": "The big ideas behind reliable, scalable, and maintainable systems.",
        "available": False,
    },
    {
        "title": "Docker Deep Dive",
        "author": "Nigel Poulton",
        "isbn": "9781521822807",
        "genre": "DevOps",
        "published_year": 2023,
        "description": "A quick and easy way to get up to speed with Docker.",
        "available": True,
    },
]


class Command(BaseCommand):
    help = 'Seed the database with sample books'

    def handle(self, *args, **options):
        for book_data in SAMPLE_BOOKS:
            book, created = Book.objects.get_or_create(
                isbn=book_data['isbn'],
                defaults=book_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created: {book.title}'))
            else:
                self.stdout.write(f'Already exists: {book.title}')
        self.stdout.write(self.style.SUCCESS('Seeding complete!'))
