from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin


db = SQLAlchemy()


book_authors = db.Table(
    "book_authors",
    db.Column("book_id", db.Integer,
              db.ForeignKey("books.book_id"),
              primary_key=True),
    db.Column("author_id", db.Integer,
              db.ForeignKey("authors.author_id"),
              primary_key=True)
)


book_categories = db.Table(
    "book_categories",
    db.Column("book_id", db.Integer,
              db.ForeignKey("books.book_id"),
              primary_key=True),
    db.Column("category_id", db.Integer,
              db.ForeignKey("categories.category_id"),
              primary_key=True)
)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = db.Column(db.String(255), nullable=False)

    role = db.Column(
        db.String(20),
        nullable=False,
        default="member"
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def get_id(self):
        return str(self.user_id)


class Book(db.Model):
    __tablename__ = "books"

    book_id = db.Column(db.Integer, primary_key=True)

    external_id = db.Column(db.String(200), nullable=False)

    source = db.Column(db.String(50), nullable=False)

    title = db.Column(
        db.String(250),
        nullable=False,
        index=True
    )

    description = db.Column(db.Text)

    isbn = db.Column(db.String(20), index=True)

    publisher = db.Column(db.String(150))

    publication_year = db.Column(db.Integer)

    language = db.Column(
        db.String(50),
        default="English"
    )

    cover_image = db.Column(db.String(500))

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    authors = db.relationship(
        "Author",
        secondary=book_authors,
        back_populates="books"
    )

    categories = db.relationship(
        "Category",
        secondary=book_categories,
        back_populates="books"
    )

    copies = db.relationship(
        "BookCopy",
        back_populates="book",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        db.UniqueConstraint(
            "source",
            "external_id",
            name="uq_book_source_external_id"
        ),
    )


class Author(db.Model):
    __tablename__ = "authors"

    author_id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(150),
        nullable=False,
        index=True
    )

    books = db.relationship(
        "Book",
        secondary=book_authors,
        back_populates="authors"
    )


class Category(db.Model):
    __tablename__ = "categories"

    category_id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    books = db.relationship(
        "Book",
        secondary=book_categories,
        back_populates="categories"
    )


class Location(db.Model):
    __tablename__ = "locations"

    location_id = db.Column(
        db.Integer,
        primary_key=True
    )

    section = db.Column(
        db.String(100),
        nullable=False
    )

    rack = db.Column(db.String(50))

    shelf = db.Column(db.String(50))

    description = db.Column(db.String(255))

    book_copies = db.relationship(
        "BookCopy",
        back_populates="location"
    )


class BookCopy(db.Model):
    __tablename__ = "book_copies"

    copy_id = db.Column(
        db.Integer,
        primary_key=True
    )

    book_id = db.Column(
        db.Integer,
        db.ForeignKey("books.book_id"),
        nullable=False
    )

    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.location_id")
    )

    serial_number = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        index=True
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="available"
    )

    acquisition_date = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    book = db.relationship(
        "Book",
        back_populates="copies"
    )

    location = db.relationship(
        "Location",
        back_populates="book_copies"
    )

    borrow_records = db.relationship(
        "BorrowRecord",
        back_populates="copy"
    )


class BorrowRecord(db.Model):
    __tablename__ = "borrow_records"

    borrow_id = db.Column(
        db.Integer,
        primary_key=True
    )

    copy_id = db.Column(
        db.Integer,
        db.ForeignKey("book_copies.copy_id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    borrowed_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    due_date = db.Column(
        db.DateTime,
        nullable=False
    )

    returned_at = db.Column(db.DateTime)

    status = db.Column(
        db.String(30),
        nullable=False,
        default="borrowed"
    )

    copy = db.relationship(
        "BookCopy",
        back_populates="borrow_records"
    )

    user = db.relationship(
        "User",
        backref="borrow_records"
    )