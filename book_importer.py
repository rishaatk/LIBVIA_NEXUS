from models import db, Book, Author, Category


def get_or_create_author(name):
    name = name.strip()

    if not name:
        return None

    author = Author.query.filter_by(name=name).first()

    if author:
        return author

    author = Author(name=name)

    db.session.add(author)

    return author


def get_or_create_category(name):
    name = name.strip()

    if not name:
        return None

    category = Category.query.filter_by(name=name).first()

    if category:
        return category

    category = Category(name=name)

    db.session.add(category)

    return category


def import_book(normalized_book, source):
    external_id = normalized_book.get("external_id")

    if not external_id:
        raise ValueError("Book is missing an external ID.")

    existing_book = Book.query.filter_by(
        source=source,
        external_id=external_id
    ).first()

    if existing_book:
        return existing_book, False

    book = Book(
        external_id=external_id,
        source=source,
        title=normalized_book.get("title") or "Unknown",
        description=normalized_book.get("description"),
        isbn=normalized_book.get("isbn"),
        publisher=normalized_book.get("publisher"),
        publication_year=normalized_book.get(
            "publication_year"
        ),
        language=normalized_book.get("language"),
        cover_image=normalized_book.get("cover_url")
    )

    for author_name in normalized_book.get("authors", []):
        author = get_or_create_author(author_name)

        if author:
            book.authors.append(author)

    for category_name in normalized_book.get("categories", []):
        category = get_or_create_category(category_name)

        if category:
            book.categories.append(category)

    db.session.add(book)

    db.session.commit()

    return book, True