"""
FastAPI Recommendation Service
-------------------------------
This service calls the Django REST API to fetch books,
then applies recommendation logic on top of them.

Key FastAPI concepts demonstrated:
- Path parameters, query parameters, request bodies
- Pydantic models for validation
- Async route handlers
- Dependency injection
- HTTPException for error handling
- Auto-generated OpenAPI docs at /docs
"""

import os
import httpx
from typing import Optional
from fastapi import FastAPI, HTTPException, Query, Depends
from pydantic import BaseModel, Field

# ── App setup ────────────────────────────────────────────────
app = FastAPI(
    title="Book Recommendation Service",
    description="Fetches books from the Django service and returns smart recommendations.",
    version="1.0.0",
)

DJANGO_API_URL = os.environ.get("DJANGO_API_URL", "http://django:8000/api")


# ── Pydantic models ───────────────────────────────────────────
# Pydantic is FastAPI's validation layer — similar to data classes in Kotlin
# but with automatic JSON parsing, type coercion, and error messages.

class BookOut(BaseModel):
    """Represents a book returned from the Django service."""
    id: int
    title: str
    author: str
    isbn: str
    genre: str
    published_year: int
    description: str
    available: bool


class RecommendationRequest(BaseModel):
    """Request body for the /recommend endpoint."""
    genre: Optional[str] = Field(None, description="Filter by genre")
    min_year: Optional[int] = Field(None, description="Minimum publication year", ge=1900, le=2100)
    available_only: bool = Field(True, description="Only return available books")


class RecommendationResponse(BaseModel):
    genre_filter: Optional[str]
    total_found: int
    recommendations: list[BookOut]


# ── Dependency injection ──────────────────────────────────────
# Dependencies are reusable callables injected into route handlers.
# Here we create a shared HTTP client per request.

async def get_http_client():
    """Dependency: yields an async HTTP client for calling the Django API."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        yield client


# ── Routes ───────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {"service": "FastAPI Recommendation Engine", "status": "running"}


@app.get("/books", response_model=list[BookOut], tags=["Books"])
async def list_books(
    search: Optional[str] = Query(None, description="Search by title or author"),
    client: httpx.AsyncClient = Depends(get_http_client),
):
    """
    Proxy endpoint — fetches all books from Django and optionally filters them.
    
    - Uses **async** HTTP to call the Django REST API
    - Demonstrates Query parameters and Depends() injection
    """
    params = {}
    if search:
        params["search"] = search

    try:
        response = await client.get(f"{DJANGO_API_URL}/books/", params=params)
        response.raise_for_status()
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Django service unreachable: {e}")

    data = response.json()
    # Django's DRF paginates by default; unwrap if needed
    books = data.get("results", data) if isinstance(data, dict) else data
    return books


@app.get("/books/{book_id}", response_model=BookOut, tags=["Books"])
async def get_book(
    book_id: int,
    client: httpx.AsyncClient = Depends(get_http_client),
):
    """
    Fetch a single book by ID from the Django service.
    
    - **book_id** is a path parameter (type-checked by FastAPI automatically)
    - Returns 404 if not found
    """
    try:
        response = await client.get(f"{DJANGO_API_URL}/books/{book_id}/")
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Django service unreachable: {e}")

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail=f"Book {book_id} not found")

    response.raise_for_status()
    return response.json()


@app.post("/recommend", response_model=RecommendationResponse, tags=["Recommendations"])
async def recommend_books(
    request: RecommendationRequest,
    limit: int = Query(5, ge=1, le=20, description="Max number of results"),
    client: httpx.AsyncClient = Depends(get_http_client),
):
    """
    Core recommendation endpoint.
    
    Accepts a JSON body (validated by Pydantic) with filter criteria,
    fetches all books from Django, applies filters + a relevance sort,
    and returns the top results.
    
    - Demonstrates POST with a **request body**
    - Shows how to combine body params + query params
    - Demonstrates async service-to-service calls
    """
    # Fetch all books from Django
    try:
        response = await client.get(f"{DJANGO_API_URL}/books/")
        response.raise_for_status()
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Django service unreachable: {e}")

    data = response.json()
    all_books: list[dict] = data.get("results", data) if isinstance(data, dict) else data

    # Apply filters
    filtered = all_books

    if request.available_only:
        filtered = [b for b in filtered if b.get("available")]

    if request.genre:
        genre_lower = request.genre.lower()
        filtered = [b for b in filtered if genre_lower in b.get("genre", "").lower()]

    if request.min_year:
        filtered = [b for b in filtered if b.get("published_year", 0) >= request.min_year]

    # Simple relevance sort: prefer newer books
    filtered.sort(key=lambda b: b.get("published_year", 0), reverse=True)

    return RecommendationResponse(
        genre_filter=request.genre,
        total_found=len(filtered),
        recommendations=filtered[:limit],
    )


@app.get("/genres", tags=["Books"])
async def list_genres(
    client: httpx.AsyncClient = Depends(get_http_client),
):
    """
    Returns a deduplicated list of all genres in the catalogue.
    Good example of transforming data fetched from another service.
    """
    try:
        response = await client.get(f"{DJANGO_API_URL}/books/")
        response.raise_for_status()
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Django service unreachable: {e}")

    data = response.json()
    books = data.get("results", data) if isinstance(data, dict) else data
    genres = sorted(set(b.get("genre", "Unknown") for b in books))
    return {"genres": genres, "count": len(genres)}
