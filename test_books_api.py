from services.book_service import search_google_books, BookAPIError


try:
    results = search_google_books("artificial intelligence", 5)

    print("\nLIBVIA NEXUS BOOK API TEST")
    print("=" * 40)
    print(f"Books found: {len(results)}")

    for book in results:
        volume_info = book.get("volumeInfo", {})

        title = volume_info.get("title", "Unknown")
        authors = volume_info.get("authors", ["Unknown"])

        print(f"\nTitle: {title}")
        print(f"Author: {', '.join(authors)}")
        print(f"Google Volume ID: {book.get('id')}")

except BookAPIError as error:
    print("\nLIBVIA NEXUS BOOK API ERROR")
    print("=" * 40)
    print(error)