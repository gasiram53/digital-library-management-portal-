import re
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import fetch_all, fetch_one
from models.user_model import (
	get_user_by_id,
	get_user_by_identifier,
	update_password,
	update_user,
	username_exists,
)
from routes import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/dashboard")
@admin_required
def dashboard():
	stats = fetch_one(
		"SELECT (SELECT COUNT(*) FROM books) AS books, "
		"(SELECT COALESCE(SUM(available_copies),0) FROM books) AS available_books, "
		"(SELECT COUNT(*) FROM users WHERE role='student') AS students, "
		"(SELECT COUNT(*) FROM issues WHERE status IN ('Issued','Overdue') OR (status='Issued' AND due_date<CURDATE())) AS issued_books, "
		"(SELECT COUNT(*) FROM issues WHERE status='Overdue' OR (status='Issued' AND due_date<CURDATE())) AS overdue_books, "
		"(SELECT COALESCE(SUM(paid_amount),0) FROM fines) AS fine_collection, "
		"(SELECT COALESCE(SUM(amount-paid_amount),0) FROM fines WHERE status <> 'Paid') AS open_fines"
	)
	latest = fetch_all(
		"SELECT i.id, u.name AS student_name, b.title AS book_title, i.issue_date, i.due_date, i.status "
		"FROM issues i JOIN users u ON u.id=i.student_id JOIN books b ON b.id=i.book_id "
		"ORDER BY i.id DESC LIMIT 8"
	)
	recent_returns = fetch_all(
		"SELECT r.return_date, r.fine_amount, b.title AS book_title, u.name AS student_name "
		"FROM returns r JOIN issues i ON i.id=r.issue_id JOIN books b ON b.id=i.book_id "
		"JOIN users u ON u.id=i.student_id ORDER BY r.return_date DESC LIMIT 6"
	)
	popular_books = fetch_all(
		"SELECT b.title, b.author, COUNT(i.id) AS loans FROM books b "
		"LEFT JOIN issues i ON i.book_id=b.id GROUP BY b.id ORDER BY loans DESC, b.title LIMIT 5"
	)
	month_start = date.today().replace(day=1)
	first_month_index = month_start.year * 12 + month_start.month - 1 - 5
	first_month = date(first_month_index // 12, first_month_index % 12 + 1, 1)
	monthly_rows = fetch_all(
		"SELECT DATE_FORMAT(issue_date, '%Y-%m') AS month_key, COUNT(*) AS total "
		"FROM issues WHERE issue_date >= %s GROUP BY month_key ORDER BY month_key",
		(first_month,),
	)
	monthly_counts = {row["month_key"]: row["total"] for row in monthly_rows}
	months = []
	for offset in range(6):
		month_index = first_month_index + offset
		month = date(month_index // 12, month_index % 12 + 1, 1)
		month_key = month.strftime("%Y-%m")
		months.append({"label": month.strftime("%b"), "total": monthly_counts.get(month_key, 0)})
	return render_template(
		"admin/dashboard.html",
		stats=stats,
		latest=latest,
		recent_returns=recent_returns,
		popular_books=popular_books,
		months=months,
	)


@admin_bp.route("/profile", methods=["GET", "POST"])
@admin_required
def profile():
	if request.method == "POST":
		name = request.form.get("name", "").strip()
		username = request.form.get("username", "").strip()
		email = request.form.get("email", "").strip().lower()
		phone = request.form.get("phone", "")
		address = request.form.get("address", "")
		if not name or not email:
			flash("Name and email are required.", "error")
		else:
			try:
				update_user(session["user_id"], name, username, email, phone, address)
				session["name"] = name
				session["email"] = email
				flash("Profile updated.", "success")
				return redirect(url_for("admin.profile"))
			except ValueError as error:
				flash(str(error), "error")
	user = get_user_by_id(session["user_id"])
	return render_template("admin/profile.html", user=user)


@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
	user = get_user_by_id(session["user_id"])
	if user is None:
		flash("Your account could not be found.", "error")
		return redirect(url_for("auth.logout"))
	if request.method == "POST":
		action = request.form.get("action")
		if action == "change_username":
			new_username = request.form.get("username", "").strip().lower()
			if not new_username:
				flash("Username is required.", "error")
			elif not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,29}", new_username):
				flash("Username must be 3-30 characters using letters, numbers, dots, underscores, or hyphens.", "error")
			elif username_exists(new_username, session["user_id"]):
				flash("That username is already in use.", "error")
			else:
				update_user(
					session["user_id"],
					user["name"],
					new_username,
					user["email"],
					user.get("phone", "") or "",
					user.get("address", "") or "",
				)
				session["username"] = new_username
				flash("Username updated successfully.", "success")
		elif action == "change_password":
			current_password = request.form.get("current_password", "")
			new_password = request.form.get("new_password", "")
			confirm_password = request.form.get("confirm_password", "")
			account = get_user_by_identifier(session.get("email") or user["email"])
			if not account or not check_password_hash(account["password"], current_password):
				flash("Current password is incorrect.", "error")
			elif len(new_password) < 10:
				flash("New passwords must be at least 10 characters long.", "error")
			elif new_password != confirm_password:
				flash("The new passwords do not match.", "error")
			else:
				update_password(session["user_id"], generate_password_hash(new_password))
				session.clear()
				flash("Password changed. Sign in again with your new password.", "success")
				return redirect(url_for("auth.login"))
	return render_template("admin/settings.html", user=user)