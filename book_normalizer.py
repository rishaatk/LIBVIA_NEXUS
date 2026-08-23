def normalize_google_book(item):
    """
    Convert a Google Books API result into
    the standard LIBVIA NEXUS book format.
    """

    if not item:
        return None

    volume_info = item.get("volumeInfo", {})

    # -----------------------------------------------------
    # ISBN
    # -----------------------------------------------------

    isbn = None

    for identifier in volume_info.get(
        "industryIdentifiers",
        []
    ):
        identifier_type = identifier.get("type")

        if identifier_type in (
            "ISBN_13",
            "ISBN_10"
        ):
            isbn = identifier.get("identifier")

            if identifier_type == "ISBN_13":
                break

    # -----------------------------------------------------
    # COVER
    # -----------------------------------------------------

    image_links = volume_info.get(
        "imageLinks",
        {}
    )

    cover_url = (
        image_links.get("thumbnail")
        or image_links.get("smallThumbnail")
    )

    if cover_url:
        cover_url = cover_url.replace(
            "http://",
            "https://"
        )

    # -----------------------------------------------------
    # PUBLICATION YEAR
    # -----------------------------------------------------

    published_date = volume_info.get(
        "publishedDate"
    )

    publication_year = None

    if published_date:
        try:
            publication_year = int(
                str(published_date)[:4]
            )
        except (ValueError, TypeError):
            pass

    # -----------------------------------------------------
    # RESULT
    # -----------------------------------------------------

    return {
        "external_id": item.get("id"),
        "source": "google_books",

        "title": volume_info.get(
            "title",
            "Unknown Title"
        ),

        "authors": volume_info.get(
            "authors",
            []
        ),

        "isbn": isbn,

        "publisher": volume_info.get(
            "publisher"
        ),

        "publication_year": publication_year,

        "language": volume_info.get(
            "language"
        ),

        "description": volume_info.get(
            "description"
        ),

        "categories": volume_info.get(
            "categories",
            []
        ),

        "cover_url": cover_url
    }


def normalize_open_library_book(item):
    """
    Convert an Open Library search result or work record
    into the standard LIBVIA NEXUS book format.
    """

    if not item:
        return None

    # -----------------------------------------------------
    # OPEN LIBRARY ID
    # -----------------------------------------------------

    external_id = item.get("key")

    if not external_id:

        work_key = item.get(
            "work_key"
        )

        if work_key:
            external_id = work_key

    if external_id and not external_id.startswith(
        "/works/"
    ):
        if external_id.startswith("works/"):
            external_id = f"/{external_id}"

    # -----------------------------------------------------
    # AUTHORS
    # -----------------------------------------------------

    authors = item.get(
        "author_name",
        []
    )

    # A work record can use "authors" instead.
    if not authors:

        author_objects = item.get(
            "authors",
            []
        )

        authors = []

        for author in author_objects:

            if isinstance(author, dict):

                name = author.get(
                    "name"
                )

                if name:
                    authors.append(name)

            elif isinstance(author, str):

                authors.append(author)

    # -----------------------------------------------------
    # ISBN
    # -----------------------------------------------------

    isbn_list = item.get(
        "isbn",
        []
    )

    isbn = None

    if isbn_list:
        isbn = isbn_list[0]

    # -----------------------------------------------------
    # PUBLISHER
    # -----------------------------------------------------

    publishers = item.get(
        "publisher",
        []
    )

    publisher = None

    if isinstance(publishers, list):
        if publishers:
            publisher = publishers[0]

    elif isinstance(publishers, str):
        publisher = publishers

    # -----------------------------------------------------
    # LANGUAGE
    # -----------------------------------------------------

    languages = item.get(
        "language",
        []
    )

    language = None

    if isinstance(languages, list):
        if languages:
            language = languages[0]

    elif isinstance(languages, str):
        language = languages

    # -----------------------------------------------------
    # COVER
    # -----------------------------------------------------

    cover_id = item.get(
        "cover_i"
    )

    cover_url = None

    if cover_id:
        cover_url = (
            "https://covers.openlibrary.org/"
            f"b/id/{cover_id}-L.jpg"
        )

    # Some Open Library records may already contain
    # a cover URL.
    if not cover_url:

        covers = item.get(
            "covers",
            []
        )

        if covers:

            cover_id = covers[0]

            cover_url = (
                "https://covers.openlibrary.org/"
                f"b/id/{cover_id}-L.jpg"
            )

    # -----------------------------------------------------
    # PUBLICATION YEAR
    # -----------------------------------------------------

    publication_year = item.get(
        "first_publish_year"
    )

    if not publication_year:

        publish_date = item.get(
            "publish_date"
        )

        if isinstance(
            publish_date,
            list
        ) and publish_date:

            try:
                publication_year = int(
                    str(publish_date[0])[:4]
                )
            except (
                ValueError,
                TypeError
            ):
                publication_year = None

    # -----------------------------------------------------
    # CATEGORIES
    # -----------------------------------------------------

    categories = item.get(
        "subject",
        []
    )

    if not isinstance(
        categories,
        list
    ):
        categories = []

    # Keep the catalogue manageable.
    categories = categories[:10]

    # -----------------------------------------------------
    # DESCRIPTION
    # -----------------------------------------------------

    description = item.get(
        "description"
    )

    if isinstance(
        description,
        dict
    ):
        description = description.get(
            "value"
        )

    # -----------------------------------------------------
    # RESULT
    # -----------------------------------------------------

    return {
        "external_id": external_id,
        "source": "open_library",

        "title": item.get(
            "title",
            "Unknown Title"
        ),

        "authors": authors,

        "isbn": isbn,

        "publisher": publisher,

        "publication_year": publication_year,

        "language": language,

        "description": description,

        "categories": categories,

        "cover_url": cover_url
    }