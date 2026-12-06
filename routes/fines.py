from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.fine_model import list_fines, record_payment
from routes import admin_required

fines_bp = Blueprint("fines", __name__, url_prefix="/fines")


@fines_bp.get("/")
@admin_required
def fine_management():
	status = request.args.get("status", "")
	return render_template("fines/fine_management.html", fines=list_fines(status), selected_status=status)


@fines_bp.post("/<int:fine_id>/payment")
@admin_required
def pay_fine(fine_id):
	try:
		payment = request.form.get("amount", "")
		new_paid, status = record_payment(fine_id, payment)
		flash(f"Payment recorded. Total paid: ${new_paid:.2f} ({status.lower()}).", "success")
	except (ValueError, TypeError) as error:
		flash(str(error), "error")
	return redirect(url_for("fines.fine_management"))