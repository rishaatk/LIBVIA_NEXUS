from services.book_provider import search_books


print("\nLIBVIA NEXUS BOOK PROVIDER TEST")
print("=" * 45)

result = search_books("artificial intelligence", 5)

print(f"Provider used: {result['provider']}")
print(f"Results received: {len(result['results'])}")

for book in result["results"][:5]:

    if result["provider"] == "google_books":
        info = book.get("volumeInfo", {})

        print(f"\nTitle: {info.get('title', 'Unknown')}")
        print(
            f"Authors: "
            f"{', '.join(info.get('authors', ['Unknown']))}"
        )

    else:
        print(
            f"\nTitle: "
            f"{book.get('title', 'Unknown')}"
        )

        print(
            f"Authors: "
            f"{', '.join(book.get('author_name', ['Unknown']))}"
        )