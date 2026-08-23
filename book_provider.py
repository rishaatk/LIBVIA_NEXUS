from services.book_service import (
    search_google_books,
    BookAPIError
)

from services.openlibrary_service import (
    search_open_library,
    OpenLibraryAPIError
)


def search_books(query, limit=10):
    """
    Search available book providers.

    Google Books is attempted first.
    If it fails or returns no results, Open Library
    is automatically used as a fallback.
    """

    query = (query or "").strip()

    if not query:
        return {
            "provider": None,
            "results": [],
            "error": "Search query cannot be empty."
        }

    # -----------------------------------------------------
    # 1. GOOGLE BOOKS
    # -----------------------------------------------------

    try:
        google_results = search_google_books(
            query,
            max_results=limit
        )

        if google_results:
            return {
                "provider": "google_books",
                "results": google_results,
                "error": None
            }

    except BookAPIError as error:
        print(f"Google Books error: {error}")

    except Exception as error:
        print(
            f"Unexpected Google Books error: {error}"
        )

    # -----------------------------------------------------
    # 2. OPEN LIBRARY FALLBACK
    # -----------------------------------------------------

    try:
        open_library_results = search_open_library(
            query,
            limit=limit
        )

        if open_library_results:
            return {
                "provider": "open_library",
                "results": open_library_results,
                "error": None
            }

    except OpenLibraryAPIError as error:
        print(f"Open Library error: {error}")

    except Exception as error:
        print(
            f"Unexpected Open Library error: {error}"
        )

    # -----------------------------------------------------
    # NO RESULTS
    # -----------------------------------------------------

    return {
        "provider": None,
        "results": [],
        "error": (
            "All external book providers are "
            "currently unavailable."
        )
    }