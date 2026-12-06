from datetime import date, timedelta
from decimal import Decimal

from database import fetch_all, fetch_one, transaction


ISSUE_SORT_COLUMNS = {
	"issue_id": "i.id",
	"student": "u.name",
	"book": "b.title",
	"issue_date": "i.issue_date",
	"due_date": "i.due_date",
	"status": "CASE WHEN i.status='Issued' AND i.due_date<CURDATE() THEN 'Overdue' ELSE i.status END",
}
LOAN_PERIOD_DAYS = 14


def list_issues(student_id=None, active_only=False):
	query = (
		"SELECT i.id, i.student_id, i.book_id, i.issue_date, i.due_date, "
		"CASE WHEN i.status='Issued' AND i.due_date<CURDATE() THEN 'Overdue' ELSE i.status END AS status, "
		"u.name AS student_name, b.title AS book_title, b.isbn "
		"FROM issues i JOIN users u ON u.id = i.student_id "
		"JOIN books b ON b.id = i.book_id WHERE 1=1"
	)
	params = []
	if student_id is not None:
		query += " AND i.student_id = %s"
		params.append(student_id)
	if active_only:
		query += " AND i.status IN ('Issued', 'Overdue')"
	query += " ORDER BY i.due_date, i.id DESC"
	return fetch_all(query, tuple(params))


def get_issue_stats():
	return fetch_one(
		"SELECT "
		"(SELECT COUNT(*) FROM issues) AS total_issued, "
		"(SELECT COUNT(*) FROM issues WHERE status='Issued' AND due_date>=CURDATE()) AS currently_issued, "
		"(SELECT COALESCE(SUM(available_copies),0) FROM books) AS available_books, "
		"(SELECT COUNT(*) FROM issues WHERE status='Overdue' "
		"OR (status='Issued' AND due_date<CURDATE())) AS overdue_books"
	)


def list_issue_history(search="", department="", status="", date_from=None, date_to=None,
					   sort="issue_date", direction="DESC", page=1, page_size=10):
	"""Return a filtered, sorted and paginated issue history using bound filter values."""
	filters = []
	params = []
	if search:
		term = f"%{search.strip()}%"
		filters.append(
			"(u.name LIKE %s OR CAST(u.id AS CHAR) LIKE %s OR u.roll_number LIKE %s "
			"OR b.title LIKE %s OR b.author LIKE %s OR b.isbn LIKE %s)"
		)
		params.extend([term] * 6)
	if department:
		filters.append("u.department = %s")
		params.append(department)
	if status == "Issued":
		filters.append("i.status='Issued' AND i.due_date>=CURDATE()")
	elif status == "Overdue":
		filters.append("(i.status='Overdue' OR (i.status='Issued' AND i.due_date<CURDATE()))")
	elif status == "Returned":
		filters.append("i.status='Returned'")
	if date_from is not None:
		filters.append("i.issue_date >= %s")
		params.append(date_from)
	if date_to is not None:
		filters.append("i.issue_date <= %s")
		params.append(date_to)

	where_clause = " WHERE " + " AND ".join(filters) if filters else ""
	total = fetch_one(
		"SELECT COUNT(*) AS total FROM issues i "
		"JOIN users u ON u.id=i.student_id JOIN books b ON b.id=i.book_id" + where_clause,
		tuple(params),
	)["total"]

	page_size = page_size if page_size in (10, 25, 50) else 10
	page_count = max(1, (total + page_size - 1) // page_size)
	page = min(max(1, page), page_count)
	offset = (page - 1) * page_size
	order_by = ISSUE_SORT_COLUMNS.get(sort, ISSUE_SORT_COLUMNS["issue_date"])
	sort_direction = "ASC" if direction == "ASC" else "DESC"
	query = (
		"SELECT i.id, i.student_id, u.roll_number, u.name AS student_name, "
		"u.department, u.email AS student_email, u.phone AS student_phone, "
		"i.book_id, b.title AS book_title, b.author, b.isbn, b.category, "
		"b.available_copies, i.issued_by, issuer.name AS librarian_name, "
		"i.issue_date, i.due_date, r.return_date, "
		"CASE WHEN i.status='Issued' AND i.due_date<CURDATE() THEN 'Overdue' "
		"ELSE i.status END AS status "
		"FROM issues i JOIN users u ON u.id=i.student_id "
		"JOIN books b ON b.id=i.book_id "
		"LEFT JOIN users issuer ON issuer.id=i.issued_by "
		"LEFT JOIN returns r ON r.issue_id=i.id"
		+ where_clause
		+ f" ORDER BY {order_by} {sort_direction}, i.id DESC LIMIT %s OFFSET %s"
	)
	issues = fetch_all(query, tuple(params + [page_size, offset]))
	return issues, total, page, page_count, page_size


def get_issue(issue_id):
	return fetch_one(
		"SELECT i.id, i.student_id, u.name AS student_name, u.roll_number, "
		"u.department, u.email AS student_email, u.phone AS student_phone, "
		"i.book_id, b.title AS book_title, b.author, b.isbn, b.category, "
		"i.issued_by, issuer.name AS librarian_name, i.issue_date, i.due_date, r.return_date, "
		"CASE WHEN i.status='Issued' AND i.due_date<CURDATE() THEN 'Overdue' "
		"ELSE i.status END AS status "
		"FROM issues i JOIN users u ON u.id=i.student_id "
		"JOIN books b ON b.id=i.book_id "
		"LEFT JOIN users issuer ON issuer.id=i.issued_by "
		"LEFT JOIN returns r ON r.issue_id=i.id "
		"WHERE i.id=%s",
		(issue_id,),
	)


def issue_book(student_id, book_id, due_date, issued_by=None):
	if due_date <= date.today():
		raise ValueError("Due date must be in the future.")
	with transaction(dictionary=True) as cursor:
		cursor.execute(
			"SELECT id, is_active FROM users WHERE id = %s AND role = 'student' FOR UPDATE",
			(student_id,),
		)
		student = cursor.fetchone()
		if not student:
			raise ValueError("Choose a valid student account.")
		if not student["is_active"]:
			raise ValueError("This student account is inactive and cannot borrow books.")

		cursor.execute(
			"SELECT id FROM issues WHERE student_id=%s AND book_id=%s "
			"AND status IN ('Issued','Overdue') LIMIT 1 FOR UPDATE",
			(student_id, book_id),
		)
		if cursor.fetchone():
			raise ValueError("This student already has an active loan for this book.")

		cursor.execute("SELECT available_copies FROM books WHERE id = %s FOR UPDATE", (book_id,))
		book = cursor.fetchone()
		if not book:
			raise ValueError("Book not found.")
		if book["available_copies"] < 1:
			raise ValueError("No copies of this book are currently available.")
		cursor.execute(
			"INSERT INTO issues (student_id, book_id, issued_by, issue_date, due_date, status) "
			"VALUES (%s, %s, %s, %s, %s, 'Issued')",
			(student_id, book_id, issued_by, date.today(), due_date),
		)
		issue_id = cursor.lastrowid
		cursor.execute(
			"UPDATE books SET available_copies = available_copies - 1 WHERE id = %s",
			(book_id,),
		)
	return issue_id


def return_book(issue_id, daily_fine=Decimal("1.00")):
	returned_on = date.today()
	with transaction(dictionary=True) as cursor:
		cursor.execute(
			"SELECT i.id, i.student_id, i.book_id, i.due_date, i.status "
			"FROM issues i WHERE i.id = %s FOR UPDATE",
			(issue_id,),
		)
		issue = cursor.fetchone()
		if not issue:
			raise ValueError("Issue record not found.")
		if issue["status"] == "Returned":
			raise ValueError("This book has already been returned.")
		due_date = issue["due_date"]
		overdue_days = max((returned_on - due_date).days, 0)
		fine_amount = (daily_fine * overdue_days).quantize(Decimal("0.01"))
		cursor.execute(
			"INSERT INTO returns (issue_id, return_date, fine_amount) VALUES (%s, %s, %s)",
			(issue_id, returned_on, fine_amount),
		)
		cursor.execute("UPDATE issues SET status = 'Returned' WHERE id = %s", (issue_id,))
		cursor.execute(
			"UPDATE books SET available_copies = LEAST(total_copies, available_copies + 1) "
			"WHERE id = %s",
			(issue["book_id"],),
		)
		if fine_amount > 0:
			cursor.execute(
				"INSERT INTO fines (student_id, issue_id, amount, paid_amount, status) "
				"VALUES (%s, %s, %s, 0, 'Unpaid')",
				(issue["student_id"], issue_id, fine_amount),
			)
	return {"fine_amount": fine_amount, "overdue_days": overdue_days}