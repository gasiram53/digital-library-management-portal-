from datetime import datetime
from email.message import EmailMessage
import re
import smtplib

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from models.user_model import (
	create_user,
	email_exists,
	get_user_by_identifier,
	get_user_by_id,
	record_login_failure,
	reset_login_failures,
	roll_number_exists,
	update_password,
	username_exists,
)
from routes import login_required

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _password_reset_serializer():
	return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="digital-library-password-reset")


def _send_password_reset_email(user, reset_url):
	host = current_app.config.get("MAIL_SERVER")
	username = current_app.config.get("MAIL_USERNAME")
	password = current_app.config.get("MAIL_PASSWORD")
	if not host or not username or not password:
		current_app.logger.warning("Password reset email requested, but SMTP settings are not configured.")
		return

	message = EmailMessage()
	message["Subject"] = "Reset your Digital Library password"
	message["From"] = current_app.config.get("MAIL_FROM") or username
	message["To"] = user["email"]
	message.set_content(
		"A password reset was requested for your Digital Library account.\n\n"
		f"Reset your password: {reset_url}\n\n"
		"This link expires in one hour. If you did not request it, ignore this email."
	)

	port = int(current_app.config.get("MAIL_PORT", 587))
	if current_app.config.get("MAIL_USE_SSL"):
		server = smtplib.SMTP_SSL(host, port, timeout=10)
	else:
		server = smtplib.SMTP(host, port, timeout=10)
	with server:
		server.ehlo()
		if not current_app.config.get("MAIL_USE_SSL") and current_app.config.get("MAIL_USE_TLS", True):
			server.starttls()
			server.ehlo()
		server.login(username, password)
		server.send_message(message)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
	return _login()


@auth_bp.route("/admin-login", methods=["GET", "POST"])
def admin_login():
	return _login(required_role="admin")


def _login(required_role=None):
	if request.method == "POST":
		identifier = request.form.get("identifier", "").strip().lower()
		password = request.form.get("password", "")
		user = get_user_by_identifier(identifier)
		locked = user and user["locked_until"] and user["locked_until"] > datetime.now()
		if user and locked:
			flash("Too many failed sign-in attempts. Try again in 15 minutes.", "error")
		elif user and not user["is_active"]:
			flash("This account is currently disabled. Contact library staff.", "error")
		elif user and check_password_hash(user["password"], password):
			if required_role and user["role"] != required_role:
				flash("Username/email or password is incorrect.", "error")
			else:
				reset_login_failures(user["id"])
				session.clear()
				session.update(id=user["id"], user_id=user["id"], name=user["name"],
							   username=user["username"], email=user["email"], role=user["role"])
				flash(f"Welcome back, {user['name']}.", "success")
				return redirect(url_for("dashboard"))
		elif user:
			record_login_failure(user["id"])
			flash("Username/email or password is incorrect.", "error")
		else:
			flash("Username/email or password is incorrect.", "error")
	return render_template("auth/login.html", admin_only=required_role == "admin")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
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
		confirm = request.form.get("confirm_password", "")
		if not name or not email or not department or not roll_number or not address:
			flash("Name, email, department, roll number, and address are required.", "error")
		elif len(department) > 120 or len(roll_number) > 50 or len(course) > 120 or len(study_year) > 40 or len(address) > 500:
			flash("A student detail is too long.", "error")
		elif len(password) < 10:
			flash("Use a password of at least 10 characters.", "error")
		elif not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,29}", username):
			flash("Username must be 3-30 characters and use letters, numbers, dots, underscores, or hyphens.", "error")
		elif password != confirm:
			flash("The passwords do not match.", "error")
		elif email_exists(email) or username_exists(username):
			flash("That email or username is already registered.", "error")
		elif roll_number_exists(roll_number):
			flash("That roll number is already registered.", "error")
		else:
			create_user(name, username, email, generate_password_hash(password), department=department,
						roll_number=roll_number, address=address, course=course, study_year=study_year)
			flash("Your account is ready. Sign in to continue.", "success")
			return redirect(url_for("auth.login"))
	return render_template("auth/register.html")


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
	if request.method == "POST":
		user = get_user_by_identifier(session["email"])
		current_password = request.form.get("current_password", "")
		new_password = request.form.get("new_password", "")
		confirm = request.form.get("confirm_password", "")
		if not user or not check_password_hash(user["password"], current_password):
			flash("Current password is incorrect.", "error")
		elif len(new_password) < 10:
			flash("New passwords must be at least 10 characters long.", "error")
		elif new_password != confirm:
			flash("The new passwords do not match.", "error")
		else:
			update_password(session["user_id"], generate_password_hash(new_password))
			session.clear()
			flash("Password changed. Sign in again with your new password.", "success")
			return redirect(url_for("auth.login"))
	return render_template("auth/change_password.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
	if request.method == "POST":
		identifier = request.form.get("identifier", "").strip().lower()
		user = get_user_by_identifier(identifier)
		if user and user["is_active"]:
			token = _password_reset_serializer().dumps({
				"user_id": user["id"],
				"password": user["password"],
			})
			reset_url = url_for("auth.reset_password", token=token, _external=True)
			try:
				_send_password_reset_email(user, reset_url)
			except (smtplib.SMTPException, OSError, TimeoutError):
				current_app.logger.exception("Unable to send password reset email.")
		flash("If an account matches that username or email, password reset instructions have been sent.", "success")
		return redirect(url_for("auth.login"))
	return render_template("auth/forgot_password.html")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
	try:
		payload = _password_reset_serializer().loads(token, max_age=60 * 60)
	except SignatureExpired:
		flash("This password reset link has expired. Request a new one.", "error")
		return redirect(url_for("auth.forgot_password"))
	except BadSignature:
		flash("This password reset link is invalid.", "error")
		return redirect(url_for("auth.forgot_password"))

	user_id = payload.get("user_id")
	password_hash = payload.get("password")
	user = get_user_by_id(user_id)
	full_user = get_user_by_identifier(user["email"]) if user else None
	if not user or not user["is_active"] or not full_user or full_user["password"] != password_hash:
		flash("This password reset link is no longer valid.", "error")
		return redirect(url_for("auth.forgot_password"))

	if request.method == "POST":
		new_password = request.form.get("new_password", "")
		confirm = request.form.get("confirm_password", "")
		if len(new_password) < 10:
			flash("New passwords must be at least 10 characters long.", "error")
		elif new_password != confirm:
			flash("The new passwords do not match.", "error")
		else:
			update_password(user_id, generate_password_hash(new_password))
			reset_login_failures(user_id)
			session.clear()
			flash("Password reset. Sign in with your new password.", "success")
			return redirect(url_for("auth.login"))
	return render_template("auth/reset_password.html")


@auth_bp.get("/logout")
def logout():
	session.clear()
	flash("You have signed out.", "success")
	return redirect(url_for("index"))