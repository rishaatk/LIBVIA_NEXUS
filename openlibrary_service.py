import requests


OPEN_LIBRARY_SEARCH_URL = "https://openlibrary.org/search.json"
OPEN_LIBRARY_BASE_URL = "https://openlibrary.org"

HEADERS = {
    "User-Agent": "LIBVIA-NEXUS/1.0"
}


class OpenLibraryAPIError(Exception):
    """Raised when Open Library cannot be reached or used."""
    pass


def search_open_library(query, limit=10):
    """Search Open Library for book metadata."""

    params = {
        "q": query,
        "limit": limit
    }

    try:
        response = requests.get(
            OPEN_LIBRARY_SEARCH_URL,
            params=params,
            timeout=15,
            headers=HEADERS
        )

        response.raise_for_status()

        data = response.json()

        return data.get("docs", [])

    except requests.exceptions.Timeout as error:
        raise OpenLibraryAPIError(
            "Open Library took too long to respond."
        ) from error

    except requests.exceptions.RequestException as error:
        raise OpenLibraryAPIError(
            "Unable to connect to Open Library."
        ) from error


def get_open_library_book(external_id):
    """
    Retrieve one Open Library work by ID.

    Accepts:
        /works/OL123W
        works/OL123W
        OL123W
    """

    if not external_id:
        return None

    external_id = external_id.strip()

    # Normalize the ID.
    if external_id.startswith("/works/"):
        work_id = external_id

    elif external_id.startswith("works/"):
        work_id = f"/{external_id}"

    elif external_id.startswith("OL") and external_id.endswith("W"):
        work_id = f"/works/{external_id}"

    else:
        work_id = external_id

    if not work_id.startswith("/"):
        work_id = f"/{work_id}"

    # Make sure we're retrieving a work record.
    if not work_id.startswith("/works/"):
        work_id = f"/works/{work_id.split('/')[-1]}"

    url = f"{OPEN_LIBRARY_BASE_URL}{work_id}.json"

    try:
        response = requests.get(
            url,
            timeout=15,
            headers=HEADERS
        )

        if response.status_code == 404:
            return None

        response.raise_for_status()

        return response.json()

    except requests.exceptions.Timeout as error:
        raise OpenLibraryAPIError(
            "Open Library took too long to respond."
        ) from error

    except requests.exceptions.RequestException as error:
        raise OpenLibraryAPIError(
            "Unable to retrieve the book from Open Library."
        ) from error