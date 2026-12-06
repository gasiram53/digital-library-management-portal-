from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database import fetch_all
from models.book_model import create_book, delete_book, get_book, list_books, search_catalog, update_book
from routes import admin_required

books_bp = Blueprint("books", __name__, url_prefix="/books")


def read_book_form(existing=None):
	data = {
		"title": request.form.get("title", "").strip(),
		"author": request.form.get("author", "").strip(),
		"isbn": request.form.get("isbn", "").strip(),
		"category": request.form.get("category", "").strip(),
		"publisher": request.form.get("publisher", "").strip(),
		"publication_year": request.form.get("publication_year", "").strip(),
		"total_copies": request.form.get("total_copies", "1").strip(),
		"shelf_number": request.form.get("shelf_number", "").strip(),
		"description": request.form.get("description", "").strip(),
	}
	try:
		data["total_copies"] = int(data["total_copies"])
		if data["publication_year"]:
			data["publication_year"] = int(data["publication_year"])
	except ValueError:
		raise ValueError("Copies and publication year must be whole numbers.")
	if not data["title"] or not data["author"] or data["total_copies"] < 1:
		raise ValueError("Title, author, and at least one copy are required.")
	if existing:
		checked_out = existing["total_copies"] - existing["available_copies"]
		data["available_copies"] = data["total_copies"] - checked_out
		if data["available_copies"] < 0:
			raise ValueError("Total copies cannot be lower than the number currently borrowed.")
	return data


@books_bp.get("/")
@admin_required
def manage_books():
	search = request.args.get("q", "").strip()
	category = request.args.get("category", "").strip()
	author = request.args.get("author", "").strip()
	availability = request.args.get("availability", "").strip()
	books = list_books(search, category, author, availability)
	categories = fetch_all("SELECT DISTINCT category FROM books WHERE category IS NOT NULL AND category<>'' ORDER BY category")
	authors = fetch_all("SELECT DISTINCT author FROM books WHERE author IS NOT NULL AND author<>'' ORDER BY author")
	return render_template(
		"books/manage_books.html",
		books=books,
		search=search,
		categories=categories,
		authors=authors,
		selected_category=category,
		selected_author=author,
		selected_availability=availability,
	)


@books_bp.get("/search")
def search_books():
	search = request.args.get("q", "").strip()
	category = request.args.get("category", "").strip()
	publisher = request.args.get("publisher", "").strip()
	availability = request.args.get("availability", "").strip()
	sort = request.args.get("sort", "relevance").strip()
	try:
		page = max(1, int(request.args.get("page", "1")))
	except ValueError:
		page = 1
	page_size = 12
	books, total_results, page = search_catalog(
		search=search,
		category=category,
		publisher=publisher,
		availability=availability,
		sort=sort,
		page=page,
		page_size=page_size,
	)
	total_pages = max(1, (total_results + page_size - 1) // page_size)
	categories = fetch_all(
		"SELECT DISTINCT category FROM books "
		"WHERE category IS NOT NULL AND category<>'' ORDER BY category"
	)
	publishers = fetch_all(
		"SELECT DISTINCT publisher FROM books "
		"WHERE publisher IS NOT NULL AND publisher<>'' ORDER BY publisher"
	)
	return render_template(
		"books/search_results.html",
		books=books,
		search=search,
		categories=categories,
		publishers=publishers,
		selected_publisher=publisher,
		selected_category=category,
		selected_availability=availability,
		selected_sort=sort,
		page=page,
		page_size=page_size,
		total_results=total_results,
		total_pages=total_pages,
	)


@books_bp.get("/<int:book_id>")
def book_details(book_id):
	book = get_book(book_id)
	if not book:
		flash("Book not found.", "error")
		if session.get("role") == "admin":
			return redirect(url_for("books.manage_books"))
		return redirect(url_for("student.book_catalog"))
	return render_template("books/book_details.html", book=book)


@books_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add_book():
	if request.method == "POST":
		try:
			create_book(read_book_form())
			flash("Book added to the catalog.", "success")
			return redirect(url_for("books.manage_books"))
		except ValueError as error:
			flash(str(error), "error")
		except Exception as error:
			flash(f"The book could not be saved: {error}", "error")
	return render_template("books/add_book.html")


@books_bp.route("/<int:book_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_book(book_id):
	book = get_book(book_id)
	if not book:
		flash("Book not found.", "error")
		return redirect(url_for("books.manage_books"))
	if request.method == "POST":
		try:
			update_book(book_id, read_book_form(book))
			flash("Book details updated.", "success")
			return redirect(url_for("books.manage_books"))
		except ValueError as error:
			flash(str(error), "error")
		except Exception as error:
			flash(f"The book could not be updated: {error}", "error")
	return render_template("books/edit_book.html", book=book)


@books_bp.post("/<int:book_id>/delete")
@admin_required
def remove_book(book_id):
	try:
		delete_book(book_id)
		flash("Book removed from the catalog.", "success")
	except Exception:
		flash("This book cannot be deleted while it has lending or reservation history.", "error")
	return redirect(url_for("books.manage_books"))