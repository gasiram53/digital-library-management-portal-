from flask import Blueprint, render_template

from database import fetch_all, fetch_one
from routes import admin_required

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.get("/")
@admin_required
def reports():
	summary = fetch_one(
		"SELECT (SELECT COUNT(*) FROM books) AS book_titles, "
		"(SELECT COALESCE(SUM(total_copies),0) FROM books) AS total_copies, "
		"(SELECT COUNT(*) FROM issues WHERE status IN ('Issued','Overdue')) AS active_loans, "
		"(SELECT COUNT(*) FROM issues WHERE status='Overdue' OR (status='Issued' AND due_date<CURDATE())) AS overdue_loans, "
		"(SELECT COALESCE(SUM(amount-paid_amount),0) FROM fines WHERE status <> 'Paid') AS unpaid_fines"
	)
	popular_books = fetch_all(
		"SELECT b.title, b.author, COUNT(i.id) AS loans FROM books b "
		"LEFT JOIN issues i ON i.book_id=b.id GROUP BY b.id ORDER BY loans DESC, b.title LIMIT 8"
	)
	recent_returns = fetch_all(
		"SELECT r.return_date, r.fine_amount, b.title AS book_title, u.name AS student_name "
		"FROM returns r JOIN issues i ON i.id=r.issue_id JOIN books b ON b.id=i.book_id "
		"JOIN users u ON u.id=i.student_id ORDER BY r.return_date DESC LIMIT 10"
	)
	return render_template("reports/reports.html", summary=summary, popular_books=popular_books,
						   recent_returns=recent_returns)