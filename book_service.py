import requests

GOOGLE_BOOKS_URL = "https://www.googleapis.com/books/v1/volumes"

HEADERS = {
    "User-Agent": "LIBVIA-NEXUS/1.0"
}


class BookAPIError(Exception):
    """Raised when the external book API cannot be used."""
    pass


def search_google_books(query, max_results=10):
    """Search Google Books for public book metadata."""

    params = {
        "q": query,
        "maxResults": max_results,
        "printType": "books"
    }

    try:
        response = requests.get(
            GOOGLE_BOOKS_URL,
            params=params,
            timeout=10,
            headers=HEADERS
        )

        if response.status_code == 429:
            raise BookAPIError(
                "Google Books API rate limit reached."
            )

        response.raise_for_status()

        data = response.json()

        return data.get("items", [])

    except requests.exceptions.Timeout as error:
        raise BookAPIError(
            "The book service took too long to respond."
        ) from error

    except requests.exceptions.RequestException as error:
        raise BookAPIError(
            "Unable to connect to the book service."
        ) from error


def get_google_book(external_id):
    """Get a single Google Books volume by ID."""

    if not external_id:
        return None

    external_id = external_id.strip()

    url = f"{GOOGLE_BOOKS_URL}/{external_id}"

    try:
        response = requests.get(
            url,
            timeout=10,
            headers=HEADERS
        )

        if response.status_code == 404:
            return None

        if response.status_code == 429:
            raise BookAPIError(
                "Google Books API rate limit reached."
            )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.Timeout as error:
        raise BookAPIError(
            "The book service took too long to respond."
        ) from error

    except requests.exceptions.RequestException as error:
        raise BookAPIError(
            "Unable to connect to the book service."
        ) from error