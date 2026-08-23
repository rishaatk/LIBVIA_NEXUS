import csv
import os
from datetime import datetime, timezone

from app import app
from models import db, Book, Author, Category


CSV_PATH = os.path.join(
    "dataset",
    "books",
    "google_books_dataset.csv"
)


def clean(value):
    """Convert empty CSV values to None and remove spaces."""

    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    return value


def get_first_value(value):
    """
    Some dataset fields may contain multiple values.
    Return the first useful value.
    """

    value = clean(value)

    if not value:
        return None

    for separator in [";", "|", ","]:
        if separator in value:
            parts = [
                part.strip()
                for part in value.split(separator)
                if part.strip()
            ]

            if parts:
                return parts[0]

    return value


def get_authors(value):
    """Convert author field into a list of author names."""

    value = clean(value)

    if not value:
        return []

    for separator in [";", "|", "&"]:
        if separator in value:
            return [
                part.strip()
                for part in value.split(separator)
                if part.strip()
            ]

    return [value]


def get_categories(value):
    """Convert category/genre field into a list."""

    value = clean(value)

    if not value:
        return []

    for separator in [";", "|", "&"]:
        if separator in value:
            return [
                part.strip()
                for part in value.split(separator)
                if part.strip()
            ]

    return [value]


def get_year(value):
    """Extract a valid publication year."""

    value = clean(value)

    if not value:
        return None

    try:
        year = int(float(value))

        if 1000 <= year <= datetime.now().year:
            return year

    except (ValueError, TypeError):
        pass

    return None


def find_column(fieldnames, possible_names):
    """
    Find a CSV column using several possible names.
    """

    if not fieldnames:
        return None

    normalized = {
        str(name).strip().lower(): name
        for name in fieldnames
    }

    for name in possible_names:

        key = name.strip().lower()

        if key in normalized:
            return normalized[key]

    return None


def import_books():

    if not os.path.exists(CSV_PATH):

        print("ERROR: Dataset file not found.")
        print(CSV_PATH)

        return

    print()
    print("=" * 60)
    print("LIBVIA NEXUS DATASET IMPORT")
    print("=" * 60)
    print()

    with open(
        CSV_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        fieldnames = reader.fieldnames or []

        print("Detected columns:")
        print(fieldnames)
        print()

        # -------------------------------------------------
        # FIND DATASET COLUMNS
        # -------------------------------------------------

        title_column = find_column(
            fieldnames,
            [
                "title",
                "book_title",
                "name"
            ]
        )

        author_column = find_column(
            fieldnames,
            [
                "authors",
                "author",
                "author_name"
            ]
        )

        isbn_column = find_column(
            fieldnames,
            [
                "isbn",
                "isbn13",
                "isbn_13",
                "isbn10",
                "isbn_10"
            ]
        )

        publisher_column = find_column(
            fieldnames,
            [
                "publisher",
                "publishers"
            ]
        )

        year_column = find_column(
            fieldnames,
            [
                "publication_year",
                "published_year",
                "year",
                "published_date"
            ]
        )

        language_column = find_column(
            fieldnames,
            [
                "language",
                "languages"
            ]
        )

        description_column = find_column(
            fieldnames,
            [
                "description",
                "summary",
                "book_description"
            ]
        )

        category_column = find_column(
            fieldnames,
            [
                "categories",
                "category",
                "genre",
                "genres"
            ]
        )

        cover_column = find_column(
            fieldnames,
            [
                "cover_url",
                "cover",
                "thumbnail",
                "image",
                "image_url"
            ]
        )

        id_column = find_column(
            fieldnames,
            [
                "id",
                "book_id",
                "google_books_id",
                "volume_id"
            ]
        )

        # -------------------------------------------------
        # DISPLAY DETECTED FIELDS
        # -------------------------------------------------

        print("Detected mapping:")
        print("Title       :", title_column)
        print("Author      :", author_column)
        print("ISBN        :", isbn_column)
        print("Publisher   :", publisher_column)
        print("Year        :", year_column)
        print("Language    :", language_column)
        print("Description :", description_column)
        print("Category    :", category_column)
        print("Cover       :", cover_column)
        print("ID          :", id_column)
        print()

        if not title_column:

            print(
                "ERROR: Could not find the title column."
            )

            return

        # -------------------------------------------------
        # START DATABASE IMPORT
        # -------------------------------------------------

        imported = 0
        skipped = 0
        errors = 0

        with app.app_context():

            for row_number, row in enumerate(
                reader,
                start=2
            ):

                try:

                    title = clean(
                        row.get(title_column)
                    )

                    if not title:

                        skipped += 1
                        continue

                    # -------------------------------------
                    # BASIC BOOK INFORMATION
                    # -------------------------------------

                    authors = get_authors(
                        row.get(author_column)
                        if author_column
                        else None
                    )

                    isbn = get_first_value(
                        row.get(isbn_column)
                        if isbn_column
                        else None
                    )

                    publisher = get_first_value(
                        row.get(publisher_column)
                        if publisher_column
                        else None
                    )

                    language = get_first_value(
                        row.get(language_column)
                        if language_column
                        else None
                    )

                    description = clean(
                        row.get(description_column)
                        if description_column
                        else None
                    )

                    categories = get_categories(
                        row.get(category_column)
                        if category_column
                        else None
                    )

                    cover_url = clean(
                        row.get(cover_column)
                        if cover_column
                        else None
                    )

                    publication_year = get_year(
                        row.get(year_column)
                        if year_column
                        else None
                    )

                    # -------------------------------------
                    # CREATE EXTERNAL ID
                    # -------------------------------------

                    external_id = clean(
                        row.get(id_column)
                        if id_column
                        else None
                    )

                    if not external_id:

                        if isbn:
                            external_id = f"dataset-isbn-{isbn}"

                        else:
                            external_id = (
                                f"dataset-row-{row_number}"
                            )

                    source = "kaggle"

                    # -------------------------------------
                    # CHECK DUPLICATE
                    # -------------------------------------

                    existing_book = Book.query.filter_by(
                        source=source,
                        external_id=external_id
                    ).first()

                    if existing_book:

                        skipped += 1
                        continue

                    # -------------------------------------
                    # CREATE BOOK
                    # -------------------------------------

                    book = Book(
                        external_id=external_id,
                        source=source,
                        title=title[:250],
                        description=description,
                        isbn=isbn[:20]
                        if isbn
                        else None,
                        publisher=publisher[:150]
                        if publisher
                        else None,
                        publication_year=publication_year,
                        language=language[:50]
                        if language
                        else None,
                        cover_image=cover_url,
                        created_at=datetime.now(
                            timezone.utc
                        )
                    )

                    # -------------------------------------
                    # AUTHORS
                    # -------------------------------------

                    for author_name in authors:

                        author_name = clean(
                            author_name
                        )

                        if not author_name:
                            continue

                        author = Author.query.filter_by(
                            name=author_name
                        ).first()

                        if not author:

                            author = Author(
                                name=author_name[:150]
                            )

                            db.session.add(author)
                            db.session.flush()

                        if author not in book.authors:

                            book.authors.append(
                                author
                            )

                    # -------------------------------------
                    # CATEGORIES
                    # -------------------------------------

                    for category_name in categories:

                        category_name = clean(
                            category_name
                        )

                        if not category_name:
                            continue

                        category = Category.query.filter_by(
                            name=category_name
                        ).first()

                        if not category:

                            category = Category(
                                name=category_name[:100]
                            )

                            db.session.add(category)
                            db.session.flush()

                        if category not in book.categories:

                            book.categories.append(
                                category
                            )

                    db.session.add(book)

                    imported += 1

                    # Commit every 100 books
                    if imported % 100 == 0:

                        db.session.commit()

                        print(
                            f"Imported {imported} books..."
                        )

                except Exception as error:

                    errors += 1

                    print(
                        f"Row {row_number} skipped:"
                        f" {error}"
                    )

                    db.session.rollback()

            # Final commit
            db.session.commit()

        print()
        print("=" * 60)
        print("IMPORT COMPLETE")
        print("=" * 60)
        print()
        print("Imported :", imported)
        print("Skipped  :", skipped)
        print("Errors   :", errors)
        print()


if __name__ == "__main__":
    import_books()
    