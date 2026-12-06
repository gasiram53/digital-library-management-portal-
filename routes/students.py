from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from database import fetch_all, fetch_one
from models.book_model import list_books
from models.issue_model import list_issues
from models.user_model import (
	create_user,
	email_exists,
	get_user_by_id,
	list_students,
	roll_number_exists,
	update_user,
	username_exists,
)
from routes import admin_required, login_required

students_bp = Blueprint("students", __name__, url_prefix="/students")
student_bp = Blueprint("student", __name__, url_prefix="/student")


@students_bp.get("/")
@admin_required
def manage_students():
	search = request.args.get("q", "")
	return render_template("students/manage_students.html", students=list_students(search), search=search)


@students_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add_student():
	if request.method == "POST":
		name = request.form.get("name", "").strip()
		username = request.form.get("username", "").strip().lower()
		email = request.form.get("email", "").strip().lower()
		department = request.form.get("department", "").strip()
		roll_number = request.form.get("roll_number", "").strip()
		course = request.form.get("course", "").strip()
		study_year = request.form.get("study_year", "").strip()
		address = request.form.get("address", "").strip()
		password = request.form.get("password", "")
		confirm_password = request.form.get("confirm_password", "")
		if not name or not username or not email or not department or not roll_number or not address:
			flash("Name, username, email, department, roll number, and address are required.", "error")
		elif len(department) > 120 or len(roll_number) > 50 or len(course) > 120 or len(study_year) > 40 or len(address) > 500:
			flash("A student detail is too long.", "error")
		elif password != confirm_password:
			flash("The passwords do not match.", "error")
		elif len(password) < 12 or not any(char.islower() for char in password) or not any(char.isupper() for char in password) or not any(char.isdigit() for char in password):
			flash("Use at least 12 characters with uppercase, lowercase, and a number.", "error")
		elif username_exists(username):
			flash("That username is already registered.", "error")
		elif email_exists(email):
			flash("That email address is already registered.", "error")
		elif roll_number_exists(roll_number):
			flash("That roll number is already registered.", "error")
		else:
			student_id = create_user(name, username, email, generate_password_hash(password), "student",
									 department, roll_number, address, course, study_year)
			flash("Student account created.", "success")
			return redirect(url_for("students.student_details", student_id=student_id))
	return render_template("students/add_student.html")


@students_bp.get("/<int:student_id>")
@admin_required
def student_details(student_id):
	student = get_user_by_id(student_id)
	if not student or student["role"] != "student":
		flash("Student not found.", "error")
		return redirect(url_for("students.manage_students"))
	issues = list_issues(student_id=student_id)
	fines = fetch_all(
		"SELECT f.*, b.title AS book_title FROM fines f "
		"JOIN issues i ON i.id=f.issue_id JOIN books b ON b.id=i.book_id "
		"WHERE f.student_id=%s ORDER BY f.created_at DESC",
		(student_id,),
	)
	return render_template("students/student_details.html", student=student, issues=issues, fines=fines)


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_student(student_id):
	student = get_user_by_id(student_id)
	if not student or student["role"] != "student":
		flash("Student not found.", "error")
		return redirect(url_for("students.manage_students"))
	if request.method == "POST":
		name = request.form.get("name", "").strip()
		username = request.form.get("username", "").strip()
		email = request.form.get("email", "").strip().lower()
		department = request.form.get("department", "").strip()
		roll_number = request.form.get("roll_number", "").strip()
		course = request.form.get("course", "").strip()
		study_year = request.form.get("study_year", "").strip()
		address = request.form.get("address", "").strip()
		if not name or not username or not email or not department or not roll_number or not address:
			flash("Name, username, email, department, roll number, and address are required.", "error")
		elif len(department) > 120 or len(roll_number) > 50 or len(course) > 120 or len(study_year) > 40 or len(address) > 500:
			flash("A student detail is too long.", "error")
		else:
			try:
				update_user(student_id, name, username, email, request.form.get("phone", ""), address,
							department, roll_number, course, study_year)
				flash("Student profile updated.", "success")
				return redirect(url_for("students.student_details", student_id=student_id))
			except ValueError as error:
				flash(str(error), "error")
		student.update({
			"name": name,
			"username": username,
			"email": email,
			"department": department,
			"roll_number": roll_number,
			"course": course,
			"study_year": study_year,
			"phone": request.form.get("phone", ""),
			"address": address,
		})
	return render_template("students/edit_student.html", student=student)


@students_bp.post("/<int:student_id>/delete")
@admin_required
def remove_student(student_id):
	try:
		student = fetch_one("SELECT id FROM users WHERE id=%s AND role='student'", (student_id,))
		if student:
			from models.user_model import delete_student
			delete_student(student_id)
			flash("Student account deleted.", "success")
		else:
			flash("Student not found.", "error")
	except Exception:
		flash("This account cannot be deleted while it has library records.", "error")
	return redirect(url_for("students.manage_students"))


@student_bp.get("/dashboard")
@login_required
def dashboard():
	user_id = session["user_id"]
	issues = list_issues(student_id=user_id)
	stats = fetch_one(
		"SELECT (SELECT COUNT(*) FROM issues WHERE student_id=%s AND status IN ('Issued','Overdue')) AS active_loans, "
		"(SELECT COALESCE(SUM(amount-paid_amount),0) FROM fines WHERE student_id=%s AND status <> 'Paid') AS balance, "
		"(SELECT COUNT(*) FROM reservations WHERE student_id=%s AND status='Pending') AS pending_reservations",
		(user_id, user_id, user_id),
	)
	return render_template("student/dashboard.html", stats=stats, issues=issues[:5])


@student_bp.get("/catalog")
@login_required
def book_catalog():
	search = request.args.get("q", "")
	category = request.args.get("category", "")
	books = list_books(search, category)
	categories = fetch_all("SELECT DISTINCT category FROM books WHERE category IS NOT NULL AND category<>'' ORDER BY category")
	return render_template("student/book_catalog.html", books=books, categories=categories,
						   search=search, selected_category=category)


@student_bp.get("/my-books")
@login_required
def my_books():
	issues = list_issues(student_id=session["user_id"])
	fines = fetch_all(
		"SELECT f.*, b.title AS book_title FROM fines f "
		"JOIN issues i ON i.id=f.issue_id JOIN books b ON b.id=i.book_id "
		"WHERE f.student_id=%s ORDER BY f.created_at DESC",
		(session["user_id"],),
	)
	reservations = fetch_all(
		"SELECT r.*, b.title AS book_title FROM reservations r JOIN books b ON b.id=r.book_id "
		"WHERE r.student_id=%s ORDER BY r.reservation_date DESC",
		(session["user_id"],),
	)
	return render_template("student/my_books.html", issues=issues, fines=fines, reservations=reservations)


@student_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
	if request.method == "POST":
		name = request.form.get("name", "").strip()
		email = request.form.get("email", "").strip().lower()
		department = request.form.get("department", "").strip()
		roll_number = request.form.get("roll_number", "").strip()
		course = request.form.get("course", "").strip()
		study_year = request.form.get("study_year", "").strip()
		address = request.form.get("address", "").strip()
		if not name or not email or not department or not roll_number or not address:
			flash("Name, email, department, roll number, and address are required.", "error")
		elif len(department) > 120 or len(roll_number) > 50 or len(course) > 120 or len(study_year) > 40 or len(address) > 500:
			flash("A student detail is too long.", "error")
		else:
			try:
				update_user(session["user_id"], name, request.form.get("username", ""), email,
							request.form.get("phone", ""), address, department, roll_number, course, study_year)
				session["name"] = name
				session["email"] = email
				flash("Profile updated.", "success")
				return redirect(url_for("student.profile"))
			except ValueError as error:
				flash(str(error), "error")
	user = get_user_by_id(session["user_id"])
	return render_template("student/profile.html", user=user)