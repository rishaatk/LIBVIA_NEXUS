from datetime import datetime, timedelta, timezone

from app import app
from models import db, User, BookCopy
from services.borrow_service import borrow_book, return_book


with app.app_context():

    print("\nLIBVIA NEXUS BORROW SYSTEM TEST")
    print("=" * 50)

    user = User.query.first()

    if not user:
        user = User(
            name="Test Member",
            email="testmember@libvianexus.local",
            password_hash="TEST_HASH",
            role="member"
        )

        db.session.add(user)
        db.session.commit()

        print("Test member created.")

    copy = BookCopy.query.filter_by(
        status="available"
    ).first()

    if not copy:
        print("No available book copy found.")
        print("Create a book copy before running this test.")
        raise SystemExit

    print(f"\nBook copy: {copy.serial_number}")
    print(f"Initial status: {copy.status}")

    due_date = (
        datetime.now(timezone.utc)
        + timedelta(days=14)
    )

    borrow_record = borrow_book(
        copy_id=copy.copy_id,
        user_id=user.user_id,
        due_date=due_date
    )

    print("\nBOOK BORROWED")
    print("-" * 50)

    print(f"Borrow ID: {borrow_record.borrow_id}")
    print(f"Member: {user.name}")
    print(f"Serial: {copy.serial_number}")
    print(f"Status: {copy.status}")
    print(f"Due date: {borrow_record.due_date}")

    returned_record = return_book(
        borrow_record.borrow_id
    )

    print("\nBOOK RETURNED")
    print("-" * 50)

    print(f"Borrow ID: {returned_record.borrow_id}")
    print(f"Returned at: {returned_record.returned_at}")
    print(f"Copy status: {copy.status}")