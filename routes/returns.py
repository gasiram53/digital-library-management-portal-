from flask import Blueprint, flash, redirect, render_template, url_for

from models.issue_model import list_issues, return_book
from routes import admin_required

returns_bp = Blueprint("returns", __name__, url_prefix="/returns")


@returns_bp.get("/")
@admin_required
def return_book_page():
	issues = list_issues(active_only=True)
	return render_template("returns/return_book.html", issues=issues)


@returns_bp.post("/<int:issue_id>")
@admin_required
def process_return(issue_id):
	try:
		result = return_book(issue_id)
		if result["fine_amount"]:
			flash(f"Book returned. Fine assessed: ${result['fine_amount']:.2f}.", "warning")
		else:
			flash("Book returned with no fine due.", "success")
	except ValueError as error:
		flash(str(error), "error")
	return redirect(url_for("returns.return_book_page"))