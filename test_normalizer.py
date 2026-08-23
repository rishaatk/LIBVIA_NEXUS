from services.book_provider import search_books
from services.book_normalizer import (
    normalize_google_book,
    normalize_open_library_book
)


print("\nLIBVIA NEXUS NORMALIZATION TEST")
print("=" * 50)

result = search_books("artificial intelligence", 3)

print(f"Provider: {result['provider']}")

for book in result["results"]:

    if result["provider"] == "google_books":
        normalized = normalize_google_book(book)
    else:
        normalized = normalize_open_library_book(book)

    print("\nNORMALIZED BOOK")
    print("-" * 50)

    for key, value in normalized.items():
        print(f"{key}: {value}")