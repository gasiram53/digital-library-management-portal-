from database import execute, fetch_all, fetch_one


BOOK_FIELDS = (
	"title", "author", "isbn", "category", "publisher",
	"publication_year", "total_copies", "shelf_number", "description",
)


def list_books(search="", category="", author="", availability=""):
	term = f"%{search.strip()}%"
	return fetch_all(
		"SELECT * FROM books WHERE "
		"(title LIKE %s OR author LIKE %s OR isbn LIKE %s OR category LIKE %s) "
		"AND (%s='' OR category=%s) AND (%s='' OR author=%s) "
		"AND (%s='' OR (%s='available' AND available_copies>0) "
		"OR (%s='unavailable' AND available_copies=0)) "
		"ORDER BY title",
		(term, term, term, term, category, category, author, author,
		 availability, availability, availability),
	)


def search_catalog(search="", category="", publisher="", availability="", sort="relevance", page=1, page_size=12):
	"""Search public catalog fields with bounded pagination and parameterized filters."""
	filters = []
	params = []
	if search:
		term = f"%{search.strip()}%"
		filters.append(
			"(title LIKE %s OR author LIKE %s OR isbn LIKE %s "
			"OR publisher LIKE %s OR category LIKE %s)"
		)
		params.extend([term] * 5)
	if category:
		filters.append("category = %s")
		params.append(category)
	if publisher:
		filters.append("publisher = %s")
		params.append(publisher)
	if availability == "available":
		filters.append("available_copies > 0")
	elif availability == "unavailable":
		filters.append("available_copies = 0")
	where_clause = " WHERE " + " AND ".join(filters) if filters else ""

	total = fetch_one("SELECT COUNT(*) AS total FROM books" + where_clause, tuple(params))["total"]
	order_by = {
		"title": "title ASC, id ASC",
		"newest": "created_at DESC, id DESC",
		"relevance": "title ASC, id ASC",
	}.get(sort, "title ASC, id ASC")
	page_size = min(max(1, page_size), 50)
	page_count = max(1, (total + page_size - 1) // page_size)
	page = min(max(1, page), page_count)
	offset = (page - 1) * page_size
	books = fetch_all(
		"SELECT id, title, author, isbn, category, publisher, publication_year, "
		"total_copies, available_copies, shelf_number, cover_path "
		"FROM books" + where_clause + " ORDER BY " + order_by + " LIMIT %s OFFSET %s",
		tuple(params + [page_size, offset]),
	)
	return books, total, page


def get_book(book_id):
	return fetch_one("SELECT * FROM books WHERE id = %s", (book_id,))


def create_book(data):
	execute(
		"INSERT INTO books (title, author, isbn, category, publisher, publication_year, "
		"total_copies, available_copies, shelf_number, description) "
		"VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
		(
			data["title"].strip(), data["author"].strip(), data["isbn"].strip() or None,
			data["category"].strip(), data["publisher"].strip(),
			data["publication_year"] or None, data["total_copies"], data["total_copies"],
			data["shelf_number"].strip(), data["description"].strip(),
		),
	)


def update_book(book_id, data):
	execute(
		"UPDATE books SET title=%s, author=%s, isbn=%s, category=%s, publisher=%s, "
		"publication_year=%s, total_copies=%s, available_copies=%s, shelf_number=%s, "
		"description=%s WHERE id=%s",
		(
			data["title"].strip(), data["author"].strip(), data["isbn"].strip() or None,
			data["category"].strip(), data["publisher"].strip(),
			data["publication_year"] or None, data["total_copies"],
			data["available_copies"], data["shelf_number"].strip(),
			data["description"].strip(), book_id,
		),
	)


def delete_book(book_id):
	execute("DELETE FROM books WHERE id = %s", (book_id,))