from datetime import datetime, timedelta, timezone

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.security import check_password_hash

from models import (
    db,
    User,
    Book,
    Author,
    Category,
    BookCopy,
    Location,
    BorrowRecord
)

from services.book_provider import search_books

from services.book_normalizer import (
    normalize_google_book,
    normalize_open_library_book
)


# =========================================================
# APPLICATION
# =========================================================

app = Flask(__name__)

app.config["SECRET_KEY"] = "change-this-secret-key"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///library.db"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# =========================================================
# LOGIN MANAGER
# =========================================================

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):

    return db.session.get(
        User,
        int(user_id)
    )


# =========================================================
# BOOK CACHE
# =========================================================

book_cache = {}

# =========================================================
# ADMIN - AVAILABLE COPIES
# =========================================================

@app.route("/admin/available-copies")
@login_required
def admin_available_copies():

    if current_user.role != "admin":
        return "Access denied", 403

    copies = (
        BookCopy.query
        .filter_by(status="available")
        .order_by(BookCopy.acquisition_date.desc())
        .all()
    )

    return render_template(
        "admin/available_copies.html",
        copies=copies

    )
# =========================================================
# ADMIN - BORROWED COPIES
# =========================================================

@app.route("/admin/borrowed-copies")
@login_required
def admin_borrowed_copies():

    if current_user.role != "admin":
        return "Access denied", 403

    copies = (
        BookCopy.query
        .filter_by(status="borrowed")
        .order_by(BookCopy.acquisition_date.desc())
        .all()
    )

    return render_template(
        "admin/borrowed_copies.html",
        copies=copies
    )
# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# =========================================================
# SEARCH
# =========================================================

@app.route("/search")
def search():

    query = request.args.get(
        "q",
        ""
    ).strip()

    if not query:

        return render_template(
            "search.html",
            query="",
            books=[],
            provider="",
            error="Please enter a search term."
        )

    # -----------------------------------------------------
    # SEARCH LOCAL DATABASE
    # -----------------------------------------------------

    search_pattern = f"%{query}%"

    local_books = (
        Book.query
        .outerjoin(Book.authors)
        .outerjoin(Book.categories)
        .filter(
            db.or_(
                Book.title.ilike(search_pattern),
                Book.isbn.ilike(search_pattern),
                Book.publisher.ilike(search_pattern),
                Author.name.ilike(search_pattern),
                Category.name.ilike(search_pattern)
            )
        )
        .distinct()
        .limit(20)
        .all()
    )

    books = []

    for book in local_books:

        books.append({
            "external_id": book.external_id,
            "source": book.source,
            "title": book.title,

            "authors": [
                author.name
                for author in book.authors
            ],

            "isbn": book.isbn,
            "publisher": book.publisher,
            "publication_year": book.publication_year,
            "language": book.language,
            "description": book.description,

            "categories": [
                category.name
                for category in book.categories
            ],

            "cover_url": book.cover_image
        })

    if books:

        return render_template(
            "search.html",
            query=query,
            books=books,
            provider="local",
            error=None
        )

    # -----------------------------------------------------
    # SEARCH EXTERNAL PROVIDERS
    # -----------------------------------------------------

    try:

        result = search_books(
            query,
            12
        )

        provider = result.get(
            "provider"
        )

        books = []

        for raw_book in result.get(
            "results",
            []
        ):

            if provider == "google_books":

                book = normalize_google_book(
                    raw_book
                )

            elif provider == "open_library":

                book = normalize_open_library_book(
                    raw_book
                )

            else:

                continue

            external_id = book.get(
                "external_id"
            )

            if not external_id:
                continue

            cache_key = (
                f"{provider}:{external_id}"
            )

            book_cache[cache_key] = book

            books.append(book)

        return render_template(
            "search.html",
            query=query,
            books=books,
            provider=provider or "",
            error=None
        )

    except Exception as error:

        print(
            f"Book search error: {error}"
        )

        return render_template(
            "search.html",
            query=query,
            books=[],
            provider="",
            error=(
                "No matching book was found, "
                "or external book services are "
                "currently unavailable."
            )
        )


# =========================================================
# BOOK DETAILS
# =========================================================

@app.route("/book")
def book_details():

    provider = request.args.get(
        "provider",
        ""
    ).strip()

    external_id = request.args.get(
        "id",
        ""
    ).strip()

    if not provider or not external_id:

        return render_template(
            "book_details.html",
            book=None,
            copies=[],
            local_book=None,
            error="Book information is incomplete."
        )

    # -----------------------------------------------------
    # LOCAL BOOK
    # -----------------------------------------------------

    local_book = Book.query.filter_by(
        source=provider,
        external_id=external_id
    ).first()

    if local_book:

        book = {

            "external_id":
                local_book.external_id,

            "source":
                local_book.source,

            "title":
                local_book.title,

            "authors": [
                author.name
                for author in local_book.authors
            ],

            "isbn":
                local_book.isbn,

            "publisher":
                local_book.publisher,

            "publication_year":
                local_book.publication_year,

            "language":
                local_book.language,

            "description":
                local_book.description,

            "categories": [
                category.name
                for category in local_book.categories
            ],

            "cover_url":
                local_book.cover_image
        }

        return render_template(
            "book_details.html",
            book=book,
            local_book=local_book,
            copies=local_book.copies,
            error=None
        )

    # -----------------------------------------------------
    # EXTERNAL BOOK
    # -----------------------------------------------------

    cache_key = (
        f"{provider}:{external_id}"
    )

    book_data = book_cache.get(
        cache_key
    )

    if not book_data:

        try:

            if provider == "google_books":

                from services.book_service import (
                    get_google_book
                )

                raw_book = get_google_book(
                    external_id
                )

                if not raw_book:
                    raise ValueError(
                        "Book was not found."
                    )

                book_data = normalize_google_book(
                    raw_book
                )

            elif provider == "open_library":

                from services.openlibrary_service import (
                    get_open_library_book
                )

                raw_book = get_open_library_book(
                    external_id
                )

                if not raw_book:
                    raise ValueError(
                        "Book was not found."
                    )

                book_data = normalize_open_library_book(
                    raw_book
                )

            else:

                raise ValueError(
                    "Unknown book provider."
                )

            book_cache[cache_key] = book_data

        except Exception as error:

            print(
                f"Book details error: {error}"
            )

            return render_template(
                "book_details.html",
                book=None,
                copies=[],
                local_book=None,
                error="Unable to retrieve this book right now."
            )

    return render_template(
        "book_details.html",
        book=book_data,
        local_book=None,
        copies=[],
        error=None
    )


# =========================================================
# ADMIN - CATALOGUE BOOK
# =========================================================

@app.route(
    "/admin/catalogue-book",
    methods=["POST"]
)
@login_required
def catalogue_book():

    if current_user.role != "admin":
        return "Access denied", 403

    provider = request.form.get(
        "provider",
        ""
    ).strip()

    external_id = request.form.get(
        "external_id",
        ""
    ).strip()

    if not provider or not external_id:

        flash(
            "Book information is incomplete.",
            "error"
        )

        return redirect(
            url_for("home")
        )

    cache_key = (
        f"{provider}:{external_id}"
    )

    book_data = book_cache.get(
        cache_key
    )

    if not book_data:

        flash(
            "Book information has expired. "
            "Please search for the book again.",
            "error"
        )

        return redirect(
            url_for("home")
        )

    existing_book = Book.query.filter_by(
        source=provider,
        external_id=external_id
    ).first()

    if existing_book:

        flash(
            "This book is already catalogued.",
            "error"
        )

        return redirect(
            url_for(
                "book_details",
                provider=provider,
                id=external_id
            )
        )

    try:

        new_book = Book(

            external_id=external_id,

            source=provider,

            title=book_data.get(
                "title",
                "Unknown Title"
            ),

            description=book_data.get(
                "description"
            ),

            isbn=book_data.get(
                "isbn"
            ),

            publisher=book_data.get(
                "publisher"
            ),

            publication_year=book_data.get(
                "publication_year"
            ),

            language=book_data.get(
                "language"
            ),

            cover_image=book_data.get(
                "cover_url"
            )
        )

        # -------------------------------------------------
        # AUTHORS
        # -------------------------------------------------

        for author_name in book_data.get(
            "authors",
            []
        ):

            author_name = author_name.strip()

            if not author_name:
                continue

            author = Author.query.filter_by(
                name=author_name
            ).first()

            if not author:

                author = Author(
                    name=author_name
                )

                db.session.add(author)

            new_book.authors.append(
                author
            )

        # -------------------------------------------------
        # CATEGORIES
        # -------------------------------------------------

        for category_name in book_data.get(
            "categories",
            []
        ):

            category_name = category_name.strip()

            if not category_name:
                continue

            category = Category.query.filter_by(
                name=category_name
            ).first()

            if not category:

                category = Category(
                    name=category_name
                )

                db.session.add(category)

            new_book.categories.append(
                category
            )

        db.session.add(
            new_book
        )

        db.session.commit()

        flash(
            "Book successfully added to LIBVIA NEXUS.",
            "success"
        )

    except Exception as error:

        db.session.rollback()

        print(
            f"Catalogue error: {error}"
        )

        flash(
            "Unable to catalogue this book.",
            "error"
        )

    return redirect(
        url_for(
            "book_details",
            provider=provider,
            id=external_id
        )
    )


# =========================================================
# ADMIN - ADD PHYSICAL COPY
# =========================================================

@app.route(
    "/admin/book/<int:book_id>/add-copy",
    methods=["GET", "POST"]
)
@login_required
def add_book_copy(book_id):

    if current_user.role != "admin":
        return "Access denied", 403

    book = db.session.get(
        Book,
        book_id
    )

    if not book:
        return "Book not found", 404

    if request.method == "POST":

        serial_number = request.form.get(
            "serial_number",
            ""
        ).strip()

        section = request.form.get(
            "section",
            ""
        ).strip()

        rack = request.form.get(
            "rack",
            ""
        ).strip()

        shelf = request.form.get(
            "shelf",
            ""
        ).strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        if not serial_number or not section:

            flash(
                "Serial number and section are required.",
                "error"
            )

            return render_template(
                "admin/add_copy.html",
                book=book
            )

        existing_copy = BookCopy.query.filter_by(
            serial_number=serial_number
        ).first()

        if existing_copy:

            flash(
                "This serial number already exists.",
                "error"
            )

            return render_template(
                "admin/add_copy.html",
                book=book
            )

        try:

            location = Location.query.filter_by(
                section=section,
                rack=rack,
                shelf=shelf
            ).first()

            if not location:

                location = Location(
                    section=section,
                    rack=rack,
                    shelf=shelf,
                    description=description
                )

                db.session.add(
                    location
                )

                db.session.flush()

            copy = BookCopy(

                book_id=book.book_id,

                location_id=location.location_id,

                serial_number=serial_number,

                status="available"
            )

            db.session.add(
                copy
            )

            db.session.commit()

            flash(
                "Physical copy successfully registered.",
                "success"
            )

            return redirect(
                url_for(
                    "book_details",
                    provider=book.source,
                    id=book.external_id
                )
            )

        except Exception as error:

            db.session.rollback()

            print(
                f"Add copy error: {error}"
            )

            flash(
                "Unable to register the physical copy.",
                "error"
            )

    return render_template(
        "admin/add_copy.html",
        book=book
    )


# =========================================================
# BORROW BOOK
# =========================================================

@app.route(
    "/borrow/<int:copy_id>",
    methods=["POST"]
)
@login_required
def borrow_book(copy_id):

    copy = db.session.get(
        BookCopy,
        copy_id
    )

    if not copy:

        flash(
            "Physical copy not found.",
            "error"
        )

        return redirect(
            url_for("home")
        )

    if copy.status != "available":

        flash(
            "This copy is not currently available.",
            "error"
        )

        return redirect(
            url_for(
                "book_details",
                provider=copy.book.source,
                id=copy.book.external_id
            )
        )

    existing_borrow = BorrowRecord.query.filter(
        BorrowRecord.copy_id == copy_id,
        BorrowRecord.status == "borrowed"
    ).first()

    if existing_borrow:

        flash(
            "This copy is already borrowed.",
            "error"
        )

        return redirect(
            url_for(
                "book_details",
                provider=copy.book.source,
                id=copy.book.external_id
            )
        )

    try:

        borrowed_at = datetime.now(
            timezone.utc
        )

        due_date = (
            borrowed_at
            + timedelta(days=14)
        )

        record = BorrowRecord(

            copy_id=copy.copy_id,

            user_id=current_user.user_id,

            borrowed_at=borrowed_at,

            due_date=due_date,

            status="borrowed"
        )

        copy.status = "borrowed"

        db.session.add(
            record
        )

        db.session.commit()

        flash(
            "Book borrowed successfully. Due in 14 days.",
            "success"
        )

    except Exception as error:

        db.session.rollback()

        print(
            f"Borrow error: {error}"
        )

        flash(
            "Unable to borrow this book.",
            "error"
        )

    return redirect(
        url_for(
            "book_details",
            provider=copy.book.source,
            id=copy.book.external_id
        )
    )


# =========================================================
# RETURN BOOK
# =========================================================

@app.route(
    "/return/<int:borrow_id>",
    methods=["POST"]
)
@login_required
def return_book(borrow_id):

    record = db.session.get(
        BorrowRecord,
        borrow_id
    )

    if not record:

        flash(
            "Borrow record not found.",
            "error"
        )

        return redirect(
            url_for("my_borrowings")
        )

    if record.status != "borrowed":

        flash(
            "This book has already been returned.",
            "error"
        )

        return redirect(
            url_for("my_borrowings")
        )

    if (
        record.user_id != current_user.user_id
        and current_user.role != "admin"
    ):

        return "Access denied", 403

    try:

        record.status = "returned"

        record.returned_at = datetime.now(
            timezone.utc
        )

        record.copy.status = "available"

        db.session.commit()

        flash(
            "Book returned successfully.",
            "success"
        )

    except Exception as error:

        db.session.rollback()

        print(
            f"Return error: {error}"
        )

        flash(
            "Unable to return this book.",
            "error"
        )

    return redirect(
        url_for("my_borrowings")
    )


# =========================================================
# MY BORROWINGS
# =========================================================

@app.route("/my-borrowings")
@login_required
def my_borrowings():

    records = (
        BorrowRecord.query
        .filter_by(user_id=current_user.user_id)
        .order_by(BorrowRecord.borrowed_at.desc())
        .all()
    )

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    for record in records:

        if record.borrowed_at and record.borrowed_at.tzinfo:
            record.borrowed_at = record.borrowed_at.replace(
                tzinfo=None
            )

        if record.due_date and record.due_date.tzinfo:
            record.due_date = record.due_date.replace(
                tzinfo=None
            )

        if record.returned_at and record.returned_at.tzinfo:
            record.returned_at = record.returned_at.replace(
                tzinfo=None
            )

    return render_template(
        "my_borrowings.html",
        records=records,
        now=now
    )
    # =========================================================
# LOGIN
# =========================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if current_user.is_authenticated:

        return redirect(
            url_for("home")
        )

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password_hash,
            password
        ):

            login_user(user)

            next_page = request.args.get(
                "next"
            )

            if (
                next_page
                and next_page.startswith("/")
            ):

                return redirect(
                    next_page
                )

            return redirect(
                url_for("home")
            )

        flash(
            "Invalid email or password.",
            "error"
        )

    return render_template(
        "login.html"
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(
        url_for("home")
    )


@app.route("/admin")
@login_required
def admin_dashboard():

    if current_user.role != "admin":
        return "Access denied", 403

    total_books = Book.query.count()

    total_copies = BookCopy.query.count()

    total_members = User.query.filter_by(
        role="member"
    ).count()

    total_locations = Location.query.count()

    available_copies = BookCopy.query.filter_by(
        status="available"
    ).count()

    borrowed_copies = BookCopy.query.filter_by(
        status="borrowed"
    ).count()

    overdue_copies = (
        BorrowRecord.query
        .filter(
            BorrowRecord.status == "borrowed",
            BorrowRecord.due_date < datetime.now(timezone.utc)
        )
        .count()
    )

    return render_template(
        "admin/dashboard.html",

        total_books=total_books,

        total_copies=total_copies,

        total_members=total_members,

        total_locations=total_locations,

        available_copies=available_copies,

        borrowed_copies=borrowed_copies,

        overdue_copies=overdue_copies
    )

# =========================================================
# ADMIN - COPIES
# =========================================================

@app.route("/admin/copies")
@login_required
def admin_copies():

    if current_user.role != "admin":
        return "Access denied", 403

    status = request.args.get(
        "status",
        ""
    ).strip().lower()

    query = BookCopy.query

    if status in ["available", "borrowed"]:
        query = query.filter_by(
            status=status
        )

    copies = query.order_by(
        BookCopy.acquisition_date.desc()
    ).all()

    return render_template(
        "admin/copies.html",
        copies=copies,
        selected_status=status
    )

# =========================================================
# ADMIN - LOCATIONS
# =========================================================

@app.route("/admin/locations")
@login_required
def admin_locations():

    if current_user.role != "admin":
        return "Access denied", 403

    locations = (
        Location.query
        .order_by(
            Location.section,
            Location.rack,
            Location.shelf
        )
        .all()
    )

    return render_template(
        "admin/locations.html",
        locations=locations
    )

# =========================================================
# ADMIN - MEMBERS
# =========================================================

@app.route("/admin/members")
@login_required
def admin_members():

    if current_user.role != "admin":
        return "Access denied", 403

    members = (
        User.query
        .filter_by(role="member")
        .order_by(User.created_at.desc())
        .all()
    )

    return render_template(
        "admin/members.html",
        members=members
    )

# =========================================================
# ADMIN - BORROWING RECORDS
# =========================================================

@app.route("/admin/borrowings")
@login_required
def admin_borrowings():

    if current_user.role != "admin":
        return "Access denied", 403

    records = (
        BorrowRecord.query
        .order_by(
            BorrowRecord.borrowed_at.desc()
        )
        .all()
    )

    now = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    return render_template(
        "admin/borrowings.html",
        records=records,
        now=now
    )
# =========================================================
# ADMIN - MEMBER DETAILS
# =========================================================

@app.route("/admin/members/<int:user_id>")
@login_required
def admin_member_details(user_id):

    if current_user.role != "admin":
        return "Access denied", 403

    member = db.session.get(User, user_id)

    if not member:
        return "Member not found", 404

    records = (
        BorrowRecord.query
        .filter_by(user_id=member.user_id)
        .order_by(
            BorrowRecord.borrowed_at.desc()
        )
        .all()
    )

    now = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    return render_template(
        "admin/member_details.html",
        member=member,
        records=records,
        now=now
    )
# =========================================================
# ADMIN - BOOK MANAGEMENT
# =========================================================

# =========================================================
# ADMIN - BOOK MANAGEMENT
# =========================================================

@app.route("/admin/books")
@login_required
def admin_books():

    if current_user.role != "admin":
        return "Access denied", 403

    query = request.args.get(
        "q",
        ""
    ).strip()

    if query:

        pattern = f"%{query}%"

        books = (
            Book.query
            .outerjoin(Book.authors)
            .filter(
                db.or_(
                    Book.title.ilike(pattern),
                    Book.isbn.ilike(pattern),
                    Author.name.ilike(pattern)
                )
            )
            .distinct()
            .order_by(
                Book.created_at.desc()
            )
            .all()
        )

    else:

        books = (
            Book.query
            .order_by(
                Book.created_at.desc()
            )
            .all()
        )

    return render_template(
        "admin/books.html",
        books=books
    )


@app.route("/admin/books/<int:book_id>")
@app.route("/admin/book/<int:book_id>")
@login_required
def admin_book_details(book_id):

    if current_user.role != "admin":
        return "Access denied", 403

    book = db.session.get(Book, book_id)

    if not book:
        return "Book not found", 404

    return render_template(
        "admin/book_details.html",
        book=book,
        copies=book.copies
    )

# =========================================================
# ADMIN LOCATION MANAGEMENT
# =========================================================

@app.route("/admin/locations/add", methods=["GET", "POST"])
@login_required
def admin_add_location():

    if current_user.role != "admin":
        return "Access denied", 403

    if request.method == "POST":

        section = request.form.get(
            "section", ""
        ).strip()

        rack = request.form.get(
            "rack", ""
        ).strip()

        shelf = request.form.get(
            "shelf", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        if not section:
            flash(
                "Section is required.",
                "error"
            )

            return render_template(
                "admin/location_form.html"
            )

        existing = Location.query.filter_by(
            section=section,
            rack=rack,
            shelf=shelf
        ).first()

        if existing:
            flash(
                "This location already exists.",
                "error"
            )

            return render_template(
                "admin/location_form.html"
            )

        try:

            location = Location(
                section=section,
                rack=rack,
                shelf=shelf,
                description=description
            )

            db.session.add(location)
            db.session.commit()

            flash(
                "Location added successfully.",
                "success"
            )

            return redirect(
                url_for("admin_locations")
            )

        except Exception as error:

            db.session.rollback()

            print(
                f"Add location error: {error}"
            )

            flash(
                "Unable to add location.",
                "error"
            )

    return render_template(
        "admin/location_form.html"
    )


@app.route(
    "/admin/locations/<int:location_id>/delete",
    methods=["POST"]
)
@login_required
def admin_delete_location(location_id):

    if current_user.role != "admin":
        return "Access denied", 403

    location = db.session.get(
        Location,
        location_id
    )

    if not location:
        flash(
            "Location not found.",
            "error"
        )

        return redirect(
            url_for("admin_locations")
        )

    if location.book_copies:
        flash(
            "Cannot delete a location containing physical copies.",
            "error"
        )

        return redirect(
            url_for("admin_locations")
        )

    try:

        db.session.delete(location)
        db.session.commit()

        flash(
            "Location deleted.",
            "success"
        )

    except Exception as error:

        db.session.rollback()

        print(
            f"Delete location error: {error}"
        )

        flash(
            "Unable to delete location.",
            "error"
        )

    return redirect(
        url_for("admin_locations")
    )


# =========================================================
# ADMIN BORROWING MANAGEMENT
# =========================================================


@app.route(
    "/admin/borrowings/<int:borrow_id>/return",
    methods=["POST"]
)
@login_required
def admin_return_borrowing(borrow_id):

    if current_user.role != "admin":
        return "Access denied", 403

    record = db.session.get(
        BorrowRecord,
        borrow_id
    )

    if not record:
        flash(
            "Borrowing record not found.",
            "error"
        )

        return redirect(
            url_for("admin_borrowings")
        )

    if record.status != "borrowed":
        flash(
            "This book has already been returned.",
            "error"
        )

        return redirect(
            url_for("admin_borrowings")
        )

    try:

        record.status = "returned"

        record.returned_at = datetime.now(
            timezone.utc
        )

        record.copy.status = "available"

        db.session.commit()

        flash(
            "Book marked as returned.",
            "success"
        )

    except Exception as error:

        db.session.rollback()

        print(
            f"Admin return error: {error}"
        )

        flash(
            "Unable to process return.",
            "error"
        )

    return redirect(
        url_for("admin_borrowings")
    )


# =========================================================
# MEMBER REGISTRATION
# =========================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if current_user.is_authenticated:
        return redirect(
            url_for("home")
        )

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if not name or not email or not password:
            flash(
                "All fields are required.",
                "error"
            )

            return render_template(
                "register.html"
            )

        if len(password) < 6:
            flash(
                "Password must contain at least 6 characters.",
                "error"
            )

            return render_template(
                "register.html"
            )

        if password != confirm_password:
            flash(
                "Passwords do not match.",
                "error"
            )

            return render_template(
                "register.html"
            )

        existing = User.query.filter_by(
            email=email
        ).first()

        if existing:
            flash(
                "An account with this email already exists.",
                "error"
            )

            return render_template(
                "register.html"
            )

        try:

            from werkzeug.security import generate_password_hash

            user = User(
                name=name,
                email=email,
                password_hash=generate_password_hash(
                    password
                ),
                role="member"
            )

            db.session.add(user)
            db.session.commit()

            flash(
                "Account created successfully. Please login.",
                "success"
            )

            return redirect(
                url_for("login")
            )

        except Exception as error:

            db.session.rollback()

            print(
                f"Registration error: {error}"
            )

            flash(
                "Unable to create account.",
                "error"
            )

    return render_template(
        "register.html"
    )


# =========================================================
# MEMBER PROFILE
# =========================================================

@app.route("/profile")
@login_required
def profile():

    records = BorrowRecord.query.filter_by(
        user_id=current_user.user_id
    ).order_by(
        BorrowRecord.borrowed_at.desc()
    ).all()

    active_records = [
        record
        for record in records
        if record.status == "borrowed"
    ]

    returned_records = [
        record
        for record in records
        if record.status == "returned"
    ]

    return render_template(
        "profile.html",
        records=records,
        active_records=active_records,
        returned_records=returned_records
    )


# =========================================================
# BOOK AVAILABILITY
# =========================================================

@app.route("/api/book/<int:book_id>/availability")
def book_availability(book_id):

    book = db.session.get(
        Book,
        book_id
    )

    if not book:
        return {
            "success": False,
            "message": "Book not found."
        }, 404

    total = BookCopy.query.filter_by(
        book_id=book_id
    ).count()

    available = BookCopy.query.filter_by(
        book_id=book_id,
        status="available"
    ).count()

    borrowed = BookCopy.query.filter_by(
        book_id=book_id,
        status="borrowed"
    ).count()

    return {
        "success": True,
        "book_id": book_id,
        "title": book.title,
        "total_copies": total,
        "available_copies": available,
        "borrowed_copies": borrowed,
        "available": available > 0
    }


# =========================================================
# SEARCH / FILTER
# =========================================================

@app.route("/catalog")
def catalog():

    query = request.args.get(
        "q",
        ""
    ).strip()

    category = request.args.get(
        "category",
        ""
    ).strip()

    author = request.args.get(
        "author",
        ""
    ).strip()

    availability = request.args.get(
        "availability",
        ""
    ).strip()

    books_query = Book.query

    if query:

        pattern = f"%{query}%"

        books_query = (
            books_query
            .outerjoin(Book.authors)
            .filter(
                db.or_(
                    Book.title.ilike(pattern),
                    Book.isbn.ilike(pattern),
                    Author.name.ilike(pattern)
                )
            )
        )

    if category:

        books_query = (
            books_query
            .join(Book.categories)
            .filter(
                Category.name.ilike(
                    f"%{category}%"
                )
            )
        )

    if author:

        if not query:
            books_query = books_query.outerjoin(
                Book.authors
            )

        books_query = books_query.filter(
            Author.name.ilike(
                f"%{author}%"
            )
        )

    books = (
        books_query
        .distinct()
        .order_by(Book.title.asc())
        .all()
    )

    if availability == "available":

        books = [
            book
            for book in books
            if any(
                copy.status == "available"
                for copy in book.copies
            )
        ]

    elif availability == "borrowed":

        books = [
            book
            for book in books
            if any(
                copy.status == "borrowed"
                for copy in book.copies
            )
        ]

    categories = Category.query.order_by(
        Category.name.asc()
    ).all()

    return render_template(
        "catalog.html",
        books=books,
        categories=categories,
        query=query,
        selected_category=category,
        selected_author=author,
        selected_availability=availability
    )


# =========================================================
# DASHBOARD STATISTICS
# =========================================================

@app.route("/admin/api/statistics")
@login_required
def admin_statistics():

    if current_user.role != "admin":
        return {
            "success": False,
            "message": "Access denied"
        }, 403

    total_books = Book.query.count()

    total_copies = BookCopy.query.count()

    available_copies = BookCopy.query.filter_by(
        status="available"
    ).count()

    borrowed_copies = BookCopy.query.filter_by(
        status="borrowed"
    ).count()

    total_members = User.query.filter_by(
        role="member"
    ).count()

    total_locations = Location.query.count()

    total_borrow_records = BorrowRecord.query.count()

    returned_books = BorrowRecord.query.filter_by(
        status="returned"
    ).count()

    active_borrowings = BorrowRecord.query.filter_by(
        status="borrowed"
    ).count()

    return {
        "success": True,
        "books": total_books,
        "copies": total_copies,
        "available_copies": available_copies,
        "borrowed_copies": borrowed_copies,
        "members": total_members,
        "locations": total_locations,
        "borrow_records": total_borrow_records,
        "returned_books": returned_books,
        "active_borrowings": active_borrowings
    }


# =========================================================
# DATABASE CLEANUP / HEALTH CHECK
# =========================================================

@app.route("/admin/database-health")
@login_required
def database_health():

    if current_user.role != "admin":
        return "Access denied", 403

    duplicate_serials = db.session.execute(
        db.select(
            BookCopy.serial_number,
            db.func.count(BookCopy.copy_id)
        )
        .group_by(BookCopy.serial_number)
        .having(
            db.func.count(BookCopy.copy_id) > 1
        )
    ).all()

    invalid_borrowings = []

    records = BorrowRecord.query.all()

    for record in records:
        if not record.copy:
            invalid_borrowings.append(record.borrow_id)

    return render_template(
        "admin/database_health.html",
        duplicate_serials=duplicate_serials,
        invalid_borrowings=invalid_borrowings,
        book_count=Book.query.count(),
        author_count=Author.query.count(),
        category_count=Category.query.count(),
        copy_count=BookCopy.query.count(),
        location_count=Location.query.count(),
        member_count=User.query.count(),
        borrow_count=BorrowRecord.query.count()
    )

# =========================================================
# RECOMMENDATIONS API
# =========================================================

@app.route("/api/recommendations/<int:book_id>")
def recommendations(book_id):

    book = db.session.get(
        Book,
        book_id
    )

    if not book:
        return {
            "success": False,
            "recommendations": []
        }, 404

    category_ids = [
        category.category_id
        for category in book.categories
    ]

    author_ids = [
        author.author_id
        for author in book.authors
    ]

    candidates = Book.query.filter(
        Book.book_id != book.book_id
    ).all()

    scored = []

    for candidate in candidates:

        score = 0

        candidate_category_ids = [
            category.category_id
            for category in candidate.categories
        ]

        candidate_author_ids = [
            author.author_id
            for author in candidate.authors
        ]

        score += len(
            set(category_ids)
            & set(candidate_category_ids)
        ) * 3

        score += len(
            set(author_ids)
            & set(candidate_author_ids)
        ) * 5

        if score > 0:
            scored.append(
                (score, candidate)
            )

    scored.sort(
        key=lambda item: item[0],
        reverse=True
    )

    recommendations_data = []

    for score, candidate in scored[:10]:

        recommendations_data.append({

            "id": candidate.book_id,

            "title": candidate.title,

            "authors": [
                author.name
                for author in candidate.authors
            ],

            "cover_url": candidate.cover_image,

            "score": score
        })

    return {
        "success": True,
        "book": book.title,
        "recommendations": recommendations_data
    }


# =========================================================
# NLP-STYLE BOOK SEARCH
# =========================================================

@app.route("/api/smart-search")
def smart_search():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()

    if not query:
        return {
            "success": True,
            "results": []
        }

    words = [
        word
        for word in query.split()
        if len(word) > 2
    ]

    if not words:
        return {
            "success": True,
            "results": []
        }

    books = Book.query.all()

    scored = []

    for book in books:

        text_parts = [
            book.title or "",
            book.description or "",
            book.publisher or "",
            book.language or ""
        ]

        text_parts += [
            author.name
            for author in book.authors
        ]

        text_parts += [
            category.name
            for category in book.categories
        ]

        text = " ".join(
            text_parts
        ).lower()

        score = 0

        for word in words:

            if word in text:
                score += 1

            if word in (book.title or "").lower():
                score += 3

            for author in book.authors:
                if word in author.name.lower():
                    score += 2

            for category in book.categories:
                if word in category.name.lower():
                    score += 2

        if score > 0:
            scored.append(
                (score, book)
            )

    scored.sort(
        key=lambda item: item[0],
        reverse=True
    )

    results = []

    for score, book in scored[:20]:

        results.append({

            "book_id": book.book_id,

            "title": book.title,

            "authors": [
                author.name
                for author in book.authors
            ],

            "categories": [
                category.name
                for category in book.categories
            ],

            "cover_url": book.cover_image,

            "score": score
        })

    return {
        "success": True,
        "query": query,
        "results": results
    }


# =========================================================
# ADMIN DASHBOARD ENHANCED
# =========================================================

@app.route("/admin/overview")
@login_required
def admin_overview():

    if current_user.role != "admin":
        return "Access denied", 403

    total_books = Book.query.count()

    total_copies = BookCopy.query.count()

    total_members = User.query.filter_by(
        role="member"
    ).count()

    total_locations = Location.query.count()

    available_copies = BookCopy.query.filter_by(
        status="available"
    ).count()

    borrowed_copies = BookCopy.query.filter_by(
        status="borrowed"
    ).count()

    active_borrowings = BorrowRecord.query.filter_by(
        status="borrowed"
    ).count()

    returned_books = BorrowRecord.query.filter_by(
        status="returned"
    ).count()

    recent_borrowings = BorrowRecord.query.order_by(
        BorrowRecord.borrowed_at.desc()
    ).limit(10).all()

    return render_template(
        "admin/overview.html",
        total_books=total_books,
        total_copies=total_copies,
        total_members=total_members,
        total_locations=total_locations,
        available_copies=available_copies,
        borrowed_copies=borrowed_copies,
        active_borrowings=active_borrowings,
        returned_books=returned_books,
        recent_borrowings=recent_borrowings
    )

# =========================================================
# START APPLICATION
# =========================================================

if __name__ == "__main__":

    with app.app_context():

        db.create_all()

    app.run(
        debug=True
    )
