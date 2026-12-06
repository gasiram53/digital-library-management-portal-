from decimal import Decimal, InvalidOperation

from database import execute, fetch_all, transaction


def list_fines(status=""):
	if status:
		return fetch_all(
			"SELECT f.*, u.name AS student_name, u.email, i.book_id, b.title AS book_title "
			"FROM fines f JOIN users u ON u.id = f.student_id "
			"JOIN issues i ON i.id = f.issue_id JOIN books b ON b.id = i.book_id "
			"WHERE f.status = %s ORDER BY f.created_at DESC",
			(status,),
		)
	return fetch_all(
		"SELECT f.*, u.name AS student_name, u.email, i.book_id, b.title AS book_title "
		"FROM fines f JOIN users u ON u.id = f.student_id "
		"JOIN issues i ON i.id = f.issue_id JOIN books b ON b.id = i.book_id "
		"ORDER BY f.created_at DESC"
	)


def record_payment(fine_id, payment):
	try:
		payment = Decimal(str(payment)).quantize(Decimal("0.01"))
	except (InvalidOperation, TypeError, ValueError):
		raise ValueError("Enter a valid payment amount.")
	if not payment.is_finite() or payment <= 0:
		raise ValueError("Payment must be greater than zero.")
	with transaction(dictionary=True) as cursor:
		cursor.execute("SELECT amount, paid_amount FROM fines WHERE id = %s FOR UPDATE", (fine_id,))
		fine = cursor.fetchone()
		if not fine:
			raise ValueError("Fine record not found.")
		amount = Decimal(str(fine["amount"]))
		paid_amount = Decimal(str(fine["paid_amount"]))
		remaining = amount - paid_amount
		if payment > remaining:
			raise ValueError("Payment cannot be more than the remaining balance.")
		new_paid = paid_amount + payment
		status = "Paid" if new_paid >= amount else "Partially Paid"
		cursor.execute(
			"UPDATE fines SET paid_amount = %s, status = %s WHERE id = %s",
			(new_paid, status, fine_id),
		)
	return new_paid, status