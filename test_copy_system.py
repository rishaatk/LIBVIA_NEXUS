from app import app
from models import db, Book
from services.copy_service import (
    create_location,
    create_book_copy
)
from services.serial_service import generate_serial_number


with app.app_context():

    print("\nLIBVIA NEXUS COPY SYSTEM TEST")
    print("=" * 50)

    book = Book.query.first()

    if not book:
        print("No books found.")
        print("Import books before running this test.")
        raise SystemExit

    print(f"Book: {book.title}")

    location = create_location(
        section="Computer Science",
        rack="A",
        shelf="03",
        description="Computer Science reference section"
    )

    serial_number = generate_serial_number()

    copy = create_book_copy(
        book_id=book.book_id,
        serial_number=serial_number,
        location_id=location.location_id
    )

    print("\nCOPY CREATED")
    print("-" * 50)

    print(f"Copy ID: {copy.copy_id}")
    print(f"Serial Number: {copy.serial_number}")
    print(f"Status: {copy.status}")

    print("\nLOCATION")
    print("-" * 50)

    print(f"Section: {location.section}")
    print(f"Rack: {location.rack}")
    print(f"Shelf: {location.shelf}")