from datetime import datetime, timezone

from models import db, Book, BookCopy, Location


def create_location(section, rack=None, shelf=None, description=None):
    """
    Create a physical library location.
    """

    location = Location(
        section=section,
        rack=rack,
        shelf=shelf,
        description=description
    )

    db.session.add(location)
    db.session.commit()

    return location


def create_book_copy(
    book_id,
    serial_number,
    location_id=None,
    status="available"
):
    """
    Register one physical copy of a book.
    """

    book = db.session.get(Book, book_id)

    if not book:
        raise ValueError("Book does not exist.")

    existing_copy = BookCopy.query.filter_by(
        serial_number=serial_number
    ).first()

    if existing_copy:
        raise ValueError(
            f"Serial number '{serial_number}' already exists."
        )

    copy = BookCopy(
        book_id=book_id,
        location_id=location_id,
        serial_number=serial_number,
        status=status,
        acquisition_date=datetime.now(timezone.utc)
    )

    db.session.add(copy)
    db.session.commit()

    return copy