
import click
from flask import Flask, redirect, render_template, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.security import generate_password_hash

from config import Config
from database import DatabaseUnavailable, execute, fetch_all, fetch_one
from migrations import upgrade_database
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.books import books_bp
from routes.fines import fines_bp
from routes.issue import issue_bp
from routes.reports import reports_bp
from routes.reservations import reservations_bp
from routes.returns import returns_bp
from routes.students import student_bp, students_bp

csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    try:
        upgrade_database()
    except DatabaseUnavailable:
        pass
    csrf.init_app(app)

    for blueprint in (
        auth_bp,
        admin_bp,
        books_bp,
        students_bp,
        student_bp,
        issue_bp,
        returns_bp,
        reservations_bp,
        fines_bp,
        reports_bp,
    ):
        app.register_blueprint(blueprint)

    @app.get("/")
    def index():
        stats = fetch_one(
            "SELECT "
            "(SELECT COUNT(*) FROM books) AS total_books, "
            "(SELECT COALESCE(SUM(available_copies), 0) FROM books) AS available_books, "
            "(SELECT COUNT(*) FROM issues WHERE status IN ('Issued', 'Overdue')) AS issued_books, "
            "(SELECT COUNT(*) FROM users WHERE role='student') AS total_members, "
            "(SELECT COUNT(DISTINCT category) FROM books "
            "WHERE category IS NOT NULL AND TRIM(category)<>'') AS total_categories"
        )
        recent_books = fetch_all(
            "SELECT id, title, author, isbn, category, total_copies, available_copies "
            "FROM books ORDER BY created_at DESC, id DESC LIMIT 6"
        )
        featured_books = fetch_all(
            "SELECT b.id, b.title, b.author, b.isbn, b.category, b.total_copies, "
            "b.available_copies, b.created_at, COUNT(i.id) AS borrow_count "
            "FROM books b LEFT JOIN issues i ON i.book_id=b.id "
            "GROUP BY b.id, b.title, b.author, b.isbn, b.category, "
            "b.total_copies, b.available_copies, b.created_at "
            "ORDER BY borrow_count DESC, b.created_at DESC, b.id DESC LIMIT 4"
        )
        categories = fetch_all(
            "SELECT category, COUNT(*) AS book_count FROM books "
            "WHERE category IS NOT NULL AND TRIM(category)<>'' "
            "GROUP BY category ORDER BY book_count DESC, category LIMIT 6"
        )
        testimonials = fetch_all(
            "SELECT r.rating, r.review_text, u.name AS reviewer_name, b.title AS book_title "
            "FROM book_reviews r JOIN users u ON u.id=r.user_id "
            "JOIN books b ON b.id=r.book_id "
            "WHERE r.is_approved=1 AND r.review_text IS NOT NULL "
            "AND TRIM(r.review_text)<>'' "
            "ORDER BY r.created_at DESC, r.id DESC LIMIT 3"
        )
        return render_template(
            "index.html",
            stats=stats,
            recent_books=recent_books,
            featured_books=featured_books,
            categories=categories,
            testimonials=testimonials,
        )

    @app.get("/dashboard")
    def dashboard():
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        if session.get("role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("student.dashboard"))

    @app.errorhandler(DatabaseUnavailable)
    def database_unavailable(error):
        return render_template("errors/database_unavailable.html"), 503

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template("errors/csrf_error.html"), 400

    @app.context_processor
    def inject_user():
        return {"current_user": session}

    @app.cli.command("create-admin")
    @click.option("--name", prompt=True)
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(name, username, email, password):
        """Create an administrator account."""
        if fetch_one("SELECT id FROM users WHERE email=%s OR username=%s", (email.lower().strip(), username.lower().strip())):
            raise click.ClickException("That email or username is already registered.")
        password_hash = generate_password_hash(password)
        execute(
            "INSERT INTO users (name, username, email, password, role) VALUES (%s, %s, %s, %s, 'admin')",
            (name.strip(), username.lower().strip(), email.lower().strip(), password_hash),
        )
        click.echo("Administrator account created.")

    @app.cli.command("create-staff")
    @click.option("--name", prompt=True)
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_staff(name, username, email, password):
        """Create a staff account with default book and lending permissions."""
        password_hash = generate_password_hash(password)
        user_id = execute(
            "INSERT INTO users (name, username, email, password, role) VALUES (%s, %s, %s, %s, 'staff')",
            (name.strip(), username.lower().strip(), email.lower().strip(), password_hash),
        )
        execute("INSERT INTO staff_permissions (user_id) VALUES (%s)", (user_id,))
        click.echo("Staff account created.")

    @app.cli.command("upgrade-db")
    def upgrade_db():
        """Apply additive, repeatable database upgrades."""
        upgrade_database()
        click.echo("Database schema is up to date.")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", False))
