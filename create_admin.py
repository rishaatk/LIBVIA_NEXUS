from getpass import getpass

from werkzeug.security import generate_password_hash

from app import app
from models import db, User


with app.app_context():

    print("\nLIBVIA NEXUS ADMIN ACCOUNT")
    print("=" * 40)

    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()

    password = getpass("Admin password: ")
    confirm_password = getpass("Confirm password: ")

    if password != confirm_password:
        print("Passwords do not match.")
        raise SystemExit

    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        raise SystemExit

    existing_user = User.query.filter_by(
        email=email
    ).first()

    if existing_user:
        print("A user with this email already exists.")
        raise SystemExit

    admin = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role="admin"
    )

    db.session.add(admin)
    db.session.commit()

    print("\nAdmin account created successfully.")