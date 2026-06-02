# Django & FastAPI Tutorial
## From Kotlin Dev to Python Server Development

---

## What You're Building

A two-service bookstore system:

| Service | Framework | Port | Role |
|---------|-----------|------|------|
| `django` | Django + DRF | 8000 | Database, ORM, Admin UI, REST API, HTML views |
| `fastapi` | FastAPI | 8001 | Async microservice, recommendations, calls Django |

Both services run in Docker containers and communicate over an internal network.

---

## Quick Start

```bash
# 1. Start both services
docker compose up --build

# 2. Open these URLs:
#   http://localhost:8000          → Django HTML book list
#   http://localhost:8000/api/books/  → Django REST API (JSON)
#   http://localhost:8000/admin/   → Django Admin (create superuser first)
#   http://localhost:8001/docs     → FastAPI Swagger UI (interactive!)
```

To create a Django admin user:
```bash
docker exec -it bookstore_django python manage.py createsuperuser
```

---

## Part 1 — Django

### The Django Philosophy

Django is a "batteries included" framework. As a Kotlin dev, think of it like Spring Boot — it comes with an ORM, admin panel, authentication, templating, and more out of the box. The design principle is **convention over configuration**.

### Kotlin vs Django: Mental Model

| Kotlin / Spring | Django |
|----------------|--------|
| `@Entity` class | `models.Model` subclass |
| `JpaRepository` | `ModelManager` (e.g. `Book.objects.all()`) |
| `@RestController` | `ViewSet` (in DRF) |
| `@GetMapping` | URL router entry |
| `data class` (for DTOs) | `Serializer` |
| `application.yml` | `settings.py` |

### Project Structure

```
django_app/
├── bookstore/          ← Project config (like your main module)
│   ├── settings.py     ← All configuration (DB, apps, middleware)
│   └── urls.py         ← Root URL dispatcher
├── books/              ← Your "app" (like a feature module)
│   ├── models.py       ← ORM model = database table
│   ├── serializers.py  ← Convert model ↔ JSON
│   ├── views.py        ← Business logic (REST API)
│   ├── web_views.py    ← HTML views (template rendering)
│   ├── urls.py         ← API URL routes
│   └── web_urls.py     ← HTML URL routes
└── templates/          ← HTML templates (Jinja2-like syntax)
```

### 1.1 The Model (models.py)

```python
from django.db import models

class Book(models.Model):
    title        = models.CharField(max_length=255)
    author       = models.CharField(max_length=255)
    isbn         = models.CharField(max_length=13, unique=True)
    genre        = models.CharField(max_length=100)
    published_year = models.IntegerField()
    available    = models.BooleanField(default=True)
    created_at   = models.DateTimeField(auto_now_add=True)
```

**Kotlin equivalent:**
```kotlin
@Entity
data class Book(
    @Id @GeneratedValue val id: Long = 0,
    val title: String,
    val author: String,
    @Column(unique = true) val isbn: String,
    val genre: String,
    val publishedYear: Int,
    val available: Boolean = true,
    val createdAt: Instant = Instant.now()
)
```

After defining a model, you generate and apply a migration:
```bash
python manage.py makemigrations   # Creates a migration file
python manage.py migrate          # Applies it to the DB
```

### 1.2 The Serializer (serializers.py)

A serializer is Django REST Framework's way of converting model instances to/from JSON. Similar to a DTO + Jackson in Spring.

```python
from rest_framework import serializers
from .models import Book

class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = '__all__'           # Expose all fields
        read_only_fields = ['id', 'created_at']
```

### 1.3 The ViewSet (views.py)

A `ModelViewSet` automatically provides all CRUD endpoints. You get list, create, retrieve, update, and destroy for free.

```python
from rest_framework import viewsets
from .models import Book
from .serializers import BookSerializer

class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
```

This single class generates:

| Method | URL | Action |
|--------|-----|--------|
| GET | `/api/books/` | List all books |
| POST | `/api/books/` | Create a book |
| GET | `/api/books/42/` | Get book #42 |
| PUT | `/api/books/42/` | Replace book #42 |
| PATCH | `/api/books/42/` | Partial update |
| DELETE | `/api/books/42/` | Delete book #42 |

Custom actions use the `@action` decorator:

```python
@action(detail=False, methods=['get'])
def available(self, request):
    """GET /api/books/available/ — custom endpoint!"""
    books = self.queryset.filter(available=True)
    serializer = self.get_serializer(books, many=True)
    return Response(serializer.data)
```

### 1.4 URL Routing

The `DefaultRouter` wires up all the standard URLs automatically:

```python
from rest_framework.routers import DefaultRouter
from .views import BookViewSet

router = DefaultRouter()
router.register(r'books', BookViewSet)

urlpatterns = [path('', include(router.urls))]
```

### 1.5 Querying the ORM

```python
# Kotlin: bookRepository.findAll()
Book.objects.all()

# Kotlin: bookRepository.findById(id)
Book.objects.get(id=42)

# Kotlin: bookRepository.findByAvailableTrue()
Book.objects.filter(available=True)

# Kotlin: bookRepository.findByGenreContainingIgnoreCase("prog")
Book.objects.filter(genre__icontains="prog")

# Chaining filters
Book.objects.filter(available=True, genre="Programming").order_by('-published_year')
```

### 1.6 Template Rendering (web_views.py)

Django can also render HTML using its template engine. This is the traditional "MVC" web pattern:

```python
def book_list(request):
    books = Book.objects.all()
    return render(request, 'books/book_list.html', {'books': books})
```

In the template (`book_list.html`), you use Django's template syntax:
```html
{% for book in books %}
  <p>{{ book.title }} by {{ book.author }}</p>
{% endfor %}
```

---

## Part 2 — FastAPI

### The FastAPI Philosophy

FastAPI is a modern, async-first microframework. Think of it as Ktor for Python — lightweight, fast, with first-class async support and automatic OpenAPI docs.

### Kotlin vs FastAPI: Mental Model

| Kotlin / Ktor | FastAPI |
|---------------|---------|
| `data class` | `BaseModel` (Pydantic) |
| `@Serializable` | Pydantic handles this automatically |
| `call.parameters["id"]` | Path parameter in function signature |
| `call.receive<T>()` | Request body typed to a `BaseModel` |
| Dependency injection | `Depends()` function |
| Route DSL | Decorators (`@app.get`, `@app.post`) |

### Project Structure

```
fastapi_app/
└── main.py     ← Everything in one file (no boilerplate needed!)
```

### 2.1 Pydantic Models

Pydantic models are FastAPI's type-safe data layer. Define them like Kotlin data classes:

```python
from pydantic import BaseModel, Field
from typing import Optional

class RecommendationRequest(BaseModel):
    genre: Optional[str] = Field(None, description="Filter by genre")
    min_year: Optional[int] = Field(None, ge=1900, le=2100)  # ge=min, le=max
    available_only: bool = True
```

FastAPI automatically:
- Parses incoming JSON into this model
- Validates all field types and constraints
- Returns a clear 422 error if validation fails
- Generates OpenAPI schema from it

### 2.2 Route Handlers

```python
app = FastAPI()

# GET with a path parameter — FastAPI infers the type from the annotation
@app.get("/books/{book_id}")
async def get_book(book_id: int):   # book_id is auto-validated as int
    ...

# GET with query parameters
@app.get("/books")
async def list_books(search: Optional[str] = Query(None)):
    ...

# POST with a request body
@app.post("/recommend")
async def recommend(request: RecommendationRequest):
    # request is already validated and typed
    ...
```

### 2.3 Dependency Injection with Depends()

FastAPI's `Depends()` is similar to Spring's `@Autowired` or constructor injection:

```python
async def get_http_client():
    """A dependency that creates and cleans up an HTTP client."""
    async with httpx.AsyncClient() as client:
        yield client    # Like a 'use' block in Kotlin

@app.get("/books")
async def list_books(
    client: httpx.AsyncClient = Depends(get_http_client),   # injected!
):
    response = await client.get("http://django:8000/api/books/")
    ...
```

### 2.4 Async by Default

FastAPI routes are `async` — they don't block while waiting for I/O:

```python
@app.post("/recommend", response_model=RecommendationResponse)
async def recommend_books(request: RecommendationRequest):
    # This HTTP call is non-blocking — other requests can be handled meanwhile
    response = await client.get(f"{DJANGO_API_URL}/books/")
    data = response.json()
    ...
```

This is like Kotlin coroutines — `await` suspends the coroutine while I/O runs.

### 2.5 Error Handling

```python
from fastapi import HTTPException

@app.get("/books/{book_id}")
async def get_book(book_id: int):
    if not found:
        raise HTTPException(status_code=404, detail="Book not found")
```

FastAPI turns this into a proper JSON error response:
```json
{"detail": "Book not found"}
```

### 2.6 Auto-generated Docs

One of FastAPI's killer features: visit **http://localhost:8001/docs** to get a fully interactive Swagger UI — completely auto-generated from your code and type hints. You can test all your endpoints right from the browser.

---

## Part 3 — Docker

### Why Docker?

Docker packages your app and all its dependencies into a container — it runs identically on any machine. Think of it like a JVM but for the entire OS environment.

### The Dockerfile

Each service has a `Dockerfile` that defines how to build its image:

```dockerfile
FROM python:3.12-slim        # Base image (like choosing a JDK version)

WORKDIR /app                 # Working directory inside the container

COPY requirements.txt .      # Copy dependency file
RUN pip install -r requirements.txt  # Install dependencies (like gradle build)

COPY . .                     # Copy source code

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

### docker-compose.yml

Compose lets you define and start multiple containers at once:

```yaml
services:
  django:
    build: ./django_app   # Build from this directory's Dockerfile
    ports:
      - "8000:8000"       # host:container port mapping

  fastapi:
    build: ./fastapi_app
    ports:
      - "8001:8001"
    environment:
      - DJANGO_API_URL=http://django:8000/api  # Containers talk via service name!
    depends_on:
      django:
        condition: service_healthy  # Wait for Django to be ready
```

**Key concept:** containers on the same Compose network can reach each other by **service name** (`http://django:8000`). No localhost, no IPs.

### Common Docker Commands

```bash
# Build and start all services
docker compose up --build

# Start in background (detached)
docker compose up -d --build

# View logs
docker compose logs -f

# View logs for one service
docker compose logs -f django

# Stop everything
docker compose down

# Run a command inside a container
docker exec -it bookstore_django python manage.py shell

# Rebuild a single service
docker compose build django
docker compose up -d django
```

---

## Part 4 — Testing the API

### Using curl

```bash
# List all books
curl http://localhost:8000/api/books/

# Get a specific book
curl http://localhost:8000/api/books/1/

# Create a book
curl -X POST http://localhost:8000/api/books/ \
  -H "Content-Type: application/json" \
  -d '{"title":"Effective Kotlin","author":"Marcin Moskala","isbn":"9781099045608","genre":"Programming","published_year":2022,"description":"Best practices for Kotlin developers"}'

# Search books
curl "http://localhost:8000/api/books/?search=kotlin"

# Get available books only (custom action)
curl http://localhost:8000/api/books/available/

# FastAPI: get recommendations (POST with body)
curl -X POST http://localhost:8001/recommend \
  -H "Content-Type: application/json" \
  -d '{"genre": "Programming", "available_only": true}'

# FastAPI: list genres
curl http://localhost:8001/genres
```

### Using the Swagger UI

Visit **http://localhost:8001/docs** — every endpoint is listed with its schema. You can execute requests directly from the browser. This is FastAPI's auto-generated documentation.

---

## Key Differences: Django vs FastAPI

| Aspect | Django | FastAPI |
|--------|--------|---------|
| **Philosophy** | Full-stack, batteries-included | Micro, async-first |
| **ORM** | Built-in Django ORM | None (use SQLAlchemy or Tortoise) |
| **Admin UI** | Built-in at /admin/ | None by default |
| **Validation** | Serializers (DRF) | Pydantic |
| **Async** | Partial (Django 4.1+) | Native |
| **Best for** | Traditional web apps, content sites | APIs, microservices, ML serving |
| **Docs** | Manual or drf-spectacular | Auto-generated Swagger |
| **Speed** | Moderate | Very fast (Starlette-based) |

---

## What's Next?

- **Add a real database**: Replace SQLite with PostgreSQL by adding a `db` service to `docker-compose.yml` and updating `settings.py`
- **Add authentication**: Django has `djangorestframework-simplejwt`; FastAPI has `fastapi-users`
- **Add tests**: Django has `TestCase`; FastAPI uses `httpx.AsyncClient` with `pytest`
- **Deploy**: Both work well with Railway, Render, or any Kubernetes cluster
