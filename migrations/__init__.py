"""Database schema upgrades for existing library installations."""

from database import get_db_connection


TABLES = (
	"""CREATE TABLE IF NOT EXISTS categories (
		id INT AUTO_INCREMENT PRIMARY KEY,
		name VARCHAR(100) NOT NULL UNIQUE,
		description TEXT,
		is_active TINYINT(1) NOT NULL DEFAULT 1,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS authors (
		id INT AUTO_INCREMENT PRIMARY KEY,
		name VARCHAR(150) NOT NULL UNIQUE,
		biography TEXT,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS library_settings (
		setting_key VARCHAR(80) PRIMARY KEY,
		setting_value VARCHAR(500) NOT NULL,
		updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS staff_permissions (
		user_id INT PRIMARY KEY,
		can_manage_books TINYINT(1) NOT NULL DEFAULT 1,
		can_manage_students TINYINT(1) NOT NULL DEFAULT 0,
		can_manage_loans TINYINT(1) NOT NULL DEFAULT 1,
		can_manage_fines TINYINT(1) NOT NULL DEFAULT 0,
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS fine_payments (
		id INT AUTO_INCREMENT PRIMARY KEY,
		fine_id INT NOT NULL,
		amount DECIMAL(10,2) NOT NULL,
		reference VARCHAR(120),
		recorded_by INT NULL,
		paid_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		FOREIGN KEY (fine_id) REFERENCES fines(id),
		FOREIGN KEY (recorded_by) REFERENCES users(id) ON DELETE SET NULL,
		INDEX idx_fine_payments_fine_date (fine_id, paid_at)
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS favorite_books (
		user_id INT NOT NULL,
		book_id INT NOT NULL,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		PRIMARY KEY (user_id, book_id),
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
		FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS book_reviews (
		id INT AUTO_INCREMENT PRIMARY KEY,
		user_id INT NOT NULL,
		book_id INT NOT NULL,
		rating TINYINT NOT NULL,
		review_text TEXT,
		is_approved TINYINT(1) NOT NULL DEFAULT 0,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		UNIQUE KEY uq_review_user_book (user_id, book_id),
		CONSTRAINT chk_review_rating CHECK (rating BETWEEN 1 AND 5),
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
		FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS notifications (
		id BIGINT AUTO_INCREMENT PRIMARY KEY,
		user_id INT NOT NULL,
		title VARCHAR(180) NOT NULL,
		message TEXT NOT NULL,
		kind VARCHAR(40) NOT NULL DEFAULT 'info',
		read_at DATETIME NULL,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		INDEX idx_notifications_user_created (user_id, created_at),
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS support_requests (
		id INT AUTO_INCREMENT PRIMARY KEY,
		user_id INT NOT NULL,
		subject VARCHAR(180) NOT NULL,
		message TEXT NOT NULL,
		request_type ENUM('Support','Feedback') NOT NULL DEFAULT 'Support',
		status ENUM('Open','In Progress','Closed') NOT NULL DEFAULT 'Open',
		response TEXT NULL,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
		INDEX idx_support_status_created (status, created_at),
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS audit_logs (
		id BIGINT AUTO_INCREMENT PRIMARY KEY,
		user_id INT NULL,
		action VARCHAR(100) NOT NULL,
		entity_type VARCHAR(80) NOT NULL,
		entity_id VARCHAR(80) NULL,
		details JSON NULL,
		ip_address VARCHAR(45) NULL,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		INDEX idx_audit_created (created_at),
		INDEX idx_audit_entity (entity_type, entity_id),
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS inventory_events (
		id BIGINT AUTO_INCREMENT PRIMARY KEY,
		book_id INT NOT NULL,
		user_id INT NULL,
		event_type ENUM('Lost','Damaged','Found','Repaired','Stock Added') NOT NULL,
		quantity INT NOT NULL DEFAULT 1,
		fine_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
		notes TEXT,
		resolved TINYINT(1) NOT NULL DEFAULT 0,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		INDEX idx_inventory_book_created (book_id, created_at),
		FOREIGN KEY (book_id) REFERENCES books(id),
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS reading_events (
		id BIGINT AUTO_INCREMENT PRIMARY KEY,
		user_id INT NOT NULL,
		book_id INT NOT NULL,
		event_type ENUM('Issued','Returned','Downloaded','Viewed') NOT NULL,
		created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
		INDEX idx_reading_user_created (user_id, created_at),
		FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
		FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
	) ENGINE=InnoDB""",
	"""CREATE TABLE IF NOT EXISTS schema_migrations (
		version VARCHAR(120) PRIMARY KEY,
		applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
	) ENGINE=InnoDB""",
)


def _column_exists(cursor, table, column):
	cursor.execute(
		"SELECT 1 FROM information_schema.COLUMNS "
		"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s",
		(table, column),
	)
	return cursor.fetchone() is not None


def _index_exists(cursor, table, index):
	cursor.execute(
		"SELECT 1 FROM information_schema.STATISTICS "
		"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND INDEX_NAME = %s",
		(table, index),
	)
	return bool(cursor.fetchall())


def upgrade_database():
	connection = get_db_connection()
	cursor = connection.cursor()
	try:
		for statement in TABLES:
			cursor.execute(statement)
		connection.commit()

		columns = {
			"users": {
				"username": "VARCHAR(80) NULL",
				"department": "VARCHAR(120) NULL",
				"roll_number": "VARCHAR(50) NULL",
				"course": "VARCHAR(120) NULL",
				"study_year": "VARCHAR(40) NULL",
				"is_active": "TINYINT(1) NOT NULL DEFAULT 1",
				"failed_login_attempts": "INT NOT NULL DEFAULT 0",
				"locked_until": "DATETIME NULL",
				"profile_photo": "VARCHAR(255) NULL",
				"last_login_at": "DATETIME NULL",
			},
			"books": {
				"barcode": "VARCHAR(80) NULL",
				"category_id": "INT NULL",
				"author_id": "INT NULL",
				"ebook_path": "VARCHAR(255) NULL",
				"cover_path": "VARCHAR(255) NULL",
				"language": "VARCHAR(80) NULL",
				"lost_copies": "INT NOT NULL DEFAULT 0",
				"damaged_copies": "INT NOT NULL DEFAULT 0",
			},
			"issues": {
				"issued_by": "INT NULL",
				"updated_at": "TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
				"remarks": "TEXT NULL",
			},
			"reservations": {"queue_position": "INT NOT NULL DEFAULT 0"},
		}
		for table, table_columns in columns.items():
			for column, definition in table_columns.items():
				if not _column_exists(cursor, table, column):
					cursor.execute(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}")
		connection.commit()

		cursor.execute("ALTER TABLE users MODIFY role ENUM('admin','staff','student') NOT NULL DEFAULT 'student'")
		cursor.execute("SELECT id, email FROM users WHERE username IS NULL OR username = ''")
		for user_id, email in cursor.fetchall():
			username = f"{email.split('@', 1)[0][:60]}-{user_id}"
			cursor.execute("UPDATE users SET username=%s WHERE id=%s", (username.lower(), user_id))
		cursor.execute("INSERT IGNORE INTO categories (name) SELECT DISTINCT TRIM(category) FROM books WHERE category IS NOT NULL AND TRIM(category)<>''")
		cursor.execute("INSERT IGNORE INTO authors (name) SELECT DISTINCT TRIM(author) FROM books WHERE author IS NOT NULL AND TRIM(author)<>''")
		cursor.execute("UPDATE books b JOIN categories c ON c.name=TRIM(b.category) SET b.category_id=c.id WHERE b.category_id IS NULL")
		cursor.execute("UPDATE books b JOIN authors a ON a.name=TRIM(b.author) SET b.author_id=a.id WHERE b.author_id IS NULL")
		connection.commit()

		indexes = (
			("users", "uq_users_username", "UNIQUE KEY `uq_users_username` (`username`)",),
			("users", "uq_users_roll_number", "UNIQUE KEY `uq_users_roll_number` (`roll_number`)",),
			("books", "uq_books_barcode", "UNIQUE KEY `uq_books_barcode` (`barcode`)",),
			("books", "idx_books_category", "KEY `idx_books_category` (`category_id`)",),
			("books", "idx_books_author", "KEY `idx_books_author` (`author_id`)",),
			("issues", "idx_issues_student_status_due", "KEY `idx_issues_student_status_due` (`student_id`,`status`,`due_date`)",),
			("issues", "idx_issues_book_status", "KEY `idx_issues_book_status` (`book_id`,`status`)",),
			("reservations", "idx_reservations_waitlist", "KEY `idx_reservations_waitlist` (`book_id`,`status`,`reservation_date`)",),
			("fines", "idx_fines_student_status", "KEY `idx_fines_student_status` (`student_id`,`status`)",),
		)
		for table, name, definition in indexes:
			if not _index_exists(cursor, table, name):
				cursor.execute(f"ALTER TABLE `{table}` ADD {definition}")

		constraints = (
			("books", "fk_books_category", "FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`) ON DELETE SET NULL"),
			("books", "fk_books_author", "FOREIGN KEY (`author_id`) REFERENCES `authors` (`id`) ON DELETE SET NULL"),
			("issues", "fk_issues_issued_by", "FOREIGN KEY (`issued_by`) REFERENCES `users` (`id`) ON DELETE SET NULL"),
		)
		for table, name, definition in constraints:
			cursor.execute(
				"SELECT 1 FROM information_schema.TABLE_CONSTRAINTS "
				"WHERE CONSTRAINT_SCHEMA=DATABASE() AND TABLE_NAME=%s AND CONSTRAINT_NAME=%s",
				(table, name),
			)
			if not cursor.fetchone():
				cursor.execute(f"ALTER TABLE `{table}` ADD CONSTRAINT `{name}` {definition}")

		settings = (
			("loan_days", "14"),
			("max_active_loans", "5"),
			("fine_per_day", "1.00"),
			("max_reservations", "5"),
			("reservation_hold_days", "3"),
			("library_name", "Digital Library"),
		)
		cursor.executemany("INSERT IGNORE INTO library_settings (setting_key, setting_value) VALUES (%s, %s)", settings)
		cursor.execute("INSERT IGNORE INTO schema_migrations (version) VALUES ('001_advanced_library')")
		cursor.execute("INSERT IGNORE INTO schema_migrations (version) VALUES ('002_issue_management_fields')")
		connection.commit()
	finally:
		cursor.close()
		connection.close()