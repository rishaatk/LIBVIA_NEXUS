from models import BookCopy


def generate_serial_number():
    """
    Generate the next LIBVIA NEXUS copy serial number.
    """

    last_copy = (
        BookCopy.query
        .order_by(BookCopy.copy_id.desc())
        .first()
    )

    if not last_copy:
        next_number = 1
    else:
        next_number = last_copy.copy_id + 1

    return f"LIB-{next_number:06d}"