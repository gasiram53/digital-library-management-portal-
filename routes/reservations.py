from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database import execute, fetch_all, fetch_one
from routes import admin_required, login_required

reservations_bp = Blueprint("reservations", __name__, url_prefix="/reservations")


@reservations_bp.get("/")
@admin_required
def manage_reservations():
	reservations = fetch_all(
		"SELECT r.*, u.name AS student_name, b.title AS book_title, b.available_copies "
		"FROM reservations r JOIN users u ON u.id=r.student_id JOIN books b ON b.id=r.book_id "
		"ORDER BY FIELD(r.status,'Pending','Approved','Cancelled'), r.reservation_date"
	)
	return render_template("reservations/reservations.html", reservations=reservations)


@reservations_bp.post("/new/<int:book_id>")
@login_required
def create_reservation(book_id):
	if session.get("role") != "student":
		flash("Only student accounts can reserve books.", "error")
		return redirect(url_for("books.manage_books"))
	book = fetch_one("SELECT id, available_copies FROM books WHERE id=%s", (book_id,))
	if not book:
		flash("Book not found.", "error")
	elif book["available_copies"] > 0:
		flash("Copies are available; you can borrow this book from the catalog.", "warning")
	elif fetch_one(
		"SELECT id FROM reservations WHERE student_id=%s AND book_id=%s AND status='Pending'",
		(session["user_id"], book_id),
	):
		flash("You already have a pending reservation for this book.", "warning")
	else:
		execute("INSERT INTO reservations (student_id, book_id) VALUES (%s, %s)",
				(session["user_id"], book_id))
		flash("Reservation request submitted.", "success")
	return redirect(url_for("student.book_catalog"))


@reservations_bp.post("/<int:reservation_id>/status")
@admin_required
def update_reservation(reservation_id):
	status = request.form.get("status", "")
	if status not in {"Approved", "Cancelled"}:
		flash("Choose a valid reservation status.", "error")
	else:
		execute("UPDATE reservations SET status=%s WHERE id=%s AND status='Pending'",
				(status, reservation_id))
		flash(f"Reservation {status.lower()}.", "success")
	return redirect(url_for("reservations.manage_reservations"))