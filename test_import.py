from app import app
from models import db
from services.book_provider import search_books
from services.book_normalizer import (
    normalize_google_book,
    normalize_open_library_book
)
from services.book_importer import import_book


with app.app_context():

    print("\nLIBVIA NEXUS REAL BOOK IMPORT TEST")
    print("=" * 50)

    result = search_books(
        "artificial intelligence",
        3
    )

    provider = result["provider"]

    print(f"Provider: {provider}")

    imported_count = 0

    for raw_book in result["results"]:

        if provider == "google_books":
            normalized = normalize_google_book(raw_book)

        else:
            normalized = normalize_open_library_book(raw_book)

        book, created = import_book(
            normalized,
            provider
        )

        if created:
            imported_count += 1
            print(f"IMPORTED: {book.title}")

        else:
            print(f"ALREADY EXISTS: {book.title}")

    print("\n" + "=" * 50)
    print(f"New books imported: {imported_count}")