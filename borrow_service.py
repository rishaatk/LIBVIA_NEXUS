from datetime import datetime, timezone

from models import db, User, BookCopy, BorrowRecord


def borrow_book(copy_id, user_id, due_date):
    """
    Borrow an available book copy.
    """

    copy = db.session.get(BookCopy, copy_id)
    user = db.session.get(User, user_id)

    if not copy:
        raise ValueError("Book copy does not exist.")

    if not user:
        raise ValueError("User does not exist.")

    if copy.status != "available":
        raise ValueError(
            f"Book copy is not available. Current status: {copy.status}"
        )

    borrow_record = BorrowRecord(
        copy_id=copy.copy_id,
        user_id=user.user_id,
        due_date=due_date,
        status="borrowed"
    )

    copy.status = "borrowed"

    db.session.add(borrow_record)
    db.session.commit()

    return borrow_record


def return_book(borrow_id):
    """
    Return a borrowed book copy.
    """

    borrow_record = db.session.get(
        BorrowRecord,
        borrow_id
    )

    if not borrow_record:
        raise ValueError("Borrow record does not exist.")

    if borrow_record.status != "borrowed":
        raise ValueError("This book has already been returned.")

    now = datetime.now(timezone.utc)

    borrow_record.returned_at = now
    borrow_record.status = "returned"

    borrow_record.copy.status = "available"

    db.session.commit()

    return borrow_record