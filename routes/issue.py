from datetime import date, timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database import fetch_all
from models.issue_model import (
	LOAN_PERIOD_DAYS,
	get_issue,
	get_issue_stats,
	issue_book,
	list_issue_history,
)
from routes import admin_required

issue_bp = Blueprint("issue", __name__, url_prefix="/issues")


@issue_bp.route("/", methods=["GET", "POST"])
@admin_required
def manage_issues():
	if request.method == "POST":
		try:
			student_id = int(request.form.get("student_id", "0"))
			book_id = int(request.form.get("book_id", "0"))
			due_date = date.fromisoformat(request.form.get("due_date", ""))
			issue_id = issue_book(student_id, book_id, due_date, session["user_id"])
			flash("Book issued successfully.", "success")
			return redirect(url_for("issue.manage_issues", receipt=issue_id))
		except (ValueError, TypeError) as error:
			flash(str(error) or "Choose a student, book, and valid due date.", "error")

	search = request.args.get("q", "").strip()[:100]
	department = request.args.get("department", "").strip()[:120]
	status = request.args.get("status", "")
	if status not in ("Issued", "Returned", "Overdue"):
		status = ""
	sort = request.args.get("sort", "issue_date")
	if sort not in ("issue_id", "student", "book", "issue_date", "due_date", "status"):
		sort = "issue_date"
	direction = "ASC" if request.args.get("direction", "DESC").upper() == "ASC" else "DESC"
	try:
		page = max(1, int(request.args.get("page", "1")))
	except ValueError:
		page = 1
	try:
		page_size = int(request.args.get("page_size", "10"))
	except ValueError:
		page_size = 10
	if page_size not in (10, 25, 50):
		page_size = 10

	date_filters = {}
	for field in ("date_from", "date_to"):
		value = request.args.get(field, "")
		try:
			date_filters[field] = date.fromisoformat(value) if value else None
		except ValueError:
			date_filters[field] = None
			flash("A date filter was invalid and has been cleared.", "warning")
	if date_filters["date_from"] and date_filters["date_to"] and date_filters["date_from"] > date_filters["date_to"]:
		date_filters = {"date_from": None, "date_to": None}
		flash("Start date must be on or before end date.", "warning")

	students = fetch_all(
		"SELECT id, name, username, email, department, roll_number, phone "
		"FROM users WHERE role='student' AND is_active=1 ORDER BY name"
	)
	books = fetch_all(
		"SELECT id, title, author, isbn, category, total_copies, available_copies "
		"FROM books ORDER BY title"
	)
	departments = fetch_all(
		"SELECT DISTINCT department FROM users WHERE role='student' "
		"AND department IS NOT NULL AND TRIM(department)<>'' ORDER BY department"
	)
	issues, issue_total, page, page_count, page_size = list_issue_history(
		search=search,
		department=department,
		status=status,
		date_from=date_filters["date_from"],
		date_to=date_filters["date_to"],
		sort=sort,
		direction=direction,
		page=page,
		page_size=page_size,
	)
	page_args = {
		"q": search,
		"department": department,
		"status": status,
		"date_from": date_filters["date_from"].isoformat() if date_filters["date_from"] else "",
		"date_to": date_filters["date_to"].isoformat() if date_filters["date_to"] else "",
		"sort": sort,
		"direction": direction,
		"page_size": page_size,
	}
	page_args = {key: value for key, value in page_args.items() if value not in ("", None)}
	sort_urls = {}
	for field in ("issue_id", "student", "book", "issue_date", "due_date", "status"):
		sort_params = page_args.copy()
		sort_params.update(
			sort=field,
			direction="ASC" if sort == field and direction == "DESC" else "DESC",
			page=1,
		)
		sort_urls[field] = url_for("issue.manage_issues", **sort_params)
	pagination_urls = {}
	if page > 1:
		pagination_urls["previous"] = url_for("issue.manage_issues", **{**page_args, "page": page - 1})
	if page < page_count:
		pagination_urls["next"] = url_for("issue.manage_issues", **{**page_args, "page": page + 1})
	first_result = (page - 1) * page_size + 1 if issue_total else 0
	last_result = min(page * page_size, issue_total)

	receipt = None
	receipt_value = request.args.get("receipt", "")
	if receipt_value:
		try:
			receipt_id = int(receipt_value)
		except ValueError:
			flash("The issue receipt could not be found.", "warning")
		else:
			receipt = get_issue(receipt_id)
			if not receipt:
				flash("The issue receipt could not be found.", "warning")

	return render_template(
		"issue/issue_book.html",
		students=students,
		books=books,
		departments=departments,
		issues=issues,
		stats=get_issue_stats(),
		issue_total=issue_total,
		page=page,
		page_count=page_count,
		page_size=page_size,
		pagination_urls=pagination_urls,
		page_args=page_args,
		sort_urls=sort_urls,
		sort=sort,
		direction=direction,
		first_result=first_result,
		last_result=last_result,
		search=search,
		selected_department=department,
		selected_status=status,
		date_from=date_filters["date_from"],
		date_to=date_filters["date_to"],
		today=date.today(),
		default_due=date.today() + timedelta(days=LOAN_PERIOD_DAYS),
		loan_period_days=LOAN_PERIOD_DAYS,
		librarian_name=session.get("name", "Administrator"),
		receipt=receipt,
	)