from database import execute, fetch_all, fetch_one


def get_user_by_identifier(identifier):
	identifier = identifier.strip().lower()
	return fetch_one(
		"SELECT id, name, username, email, password, role, phone, address, is_active, "
		"failed_login_attempts, locked_until, profile_photo FROM users "
		"WHERE email = %s OR username = %s LIMIT 1",
		(identifier, identifier),
	)


def get_user_by_email(email):
	return get_user_by_identifier(email)


def get_user_by_id(user_id):
	return fetch_one(
		"SELECT id, name, username, email, role, phone, address, department, roll_number, course, study_year, "
		"profile_photo, is_active, created_at "
		"FROM users WHERE id = %s",
		(user_id,),
	)


def username_exists(username, exclude_user_id=None):
	if exclude_user_id is None:
		return fetch_one("SELECT id FROM users WHERE username=%s", (username.lower().strip(),)) is not None
	return fetch_one(
		"SELECT id FROM users WHERE username=%s AND id<>%s",
		(username.lower().strip(), exclude_user_id),
	) is not None


def email_exists(email, exclude_user_id=None):
	if exclude_user_id is None:
		return fetch_one("SELECT id FROM users WHERE email=%s", (email.lower().strip(),)) is not None
	return fetch_one(
		"SELECT id FROM users WHERE email=%s AND id<>%s",
		(email.lower().strip(), exclude_user_id),
	) is not None


def roll_number_exists(roll_number, exclude_user_id=None):
	if exclude_user_id is None:
		return fetch_one(
			"SELECT id FROM users WHERE roll_number=%s AND role='student'",
			(roll_number.strip(),),
		) is not None
	return fetch_one(
		"SELECT id FROM users WHERE roll_number=%s AND role='student' AND id<>%s",
		(roll_number.strip(), exclude_user_id),
	) is not None


def create_user(name, username, email, password_hash, role="student", department=None,
				roll_number=None, address=None, course=None, study_year=None):
	return execute(
		"INSERT INTO users (name, username, email, password, role, department, roll_number, address, course, study_year) "
		"VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
		(name.strip(), username.lower().strip(), email.lower().strip(), password_hash, role,
		 department.strip() if department else None, roll_number.strip() if roll_number else None,
		 address.strip() if address else None, course.strip() if course else None,
		 study_year.strip() if study_year else None),
	)


def record_login_failure(user_id):
	execute(
		"UPDATE users SET locked_until=CASE WHEN failed_login_attempts >= 4 "
		"THEN DATE_ADD(NOW(), INTERVAL 15 MINUTE) ELSE locked_until END, "
		"failed_login_attempts=failed_login_attempts+1 WHERE id=%s",
		(user_id,),
	)


def reset_login_failures(user_id):
	execute(
		"UPDATE users SET failed_login_attempts=0, locked_until=NULL, last_login_at=NOW() WHERE id=%s",
		(user_id,),
	)


def update_password(user_id, password_hash):
	execute("UPDATE users SET password=%s WHERE id=%s", (password_hash, user_id))


def list_students(search=""):
	term = f"%{search.strip()}%"
	return fetch_all(
		"SELECT u.id, u.name, u.username, u.email, u.phone, u.address, u.department, "
		"u.roll_number, u.course, u.study_year, u.is_active, u.created_at, "
		"(SELECT COUNT(*) FROM issues i WHERE i.student_id=u.id AND i.status IN ('Issued','Overdue')) AS active_loans, "
		"(SELECT COALESCE(SUM(f.amount-f.paid_amount),0) FROM fines f "
		"WHERE f.student_id=u.id AND f.status<>'Paid') AS fine_balance "
		"FROM users u WHERE u.role='student' AND (u.name LIKE %s OR u.username LIKE %s OR u.email LIKE %s "
		"OR u.department LIKE %s OR u.roll_number LIKE %s) ORDER BY u.name",
		(term, term, term, term, term),
	)


def update_user(user_id, name, username, email, phone, address, department=None, roll_number=None,
				course=None, study_year=None):
	username = username.lower().strip()
	email = email.lower().strip()
	if username_exists(username, user_id):
		raise ValueError("That username is already in use.")
	if email_exists(email, user_id):
		raise ValueError("That email address is already in use.")
	if roll_number and roll_number_exists(roll_number, user_id):
		raise ValueError("That roll number is already assigned to another student.")
	if department is None and roll_number is None and course is None and study_year is None:
		execute(
			"UPDATE users SET name=%s, username=%s, email=%s, phone=%s, address=%s WHERE id=%s",
			(name.strip(), username, email, phone.strip(), address.strip(), user_id),
		)
	else:
		execute(
			"UPDATE users SET name=%s, username=%s, email=%s, phone=%s, address=%s, "
			"department=%s, roll_number=%s, course=%s, study_year=%s WHERE id=%s",
			(name.strip(), username, email, phone.strip(), address.strip(),
			 department.strip() if department else None, roll_number.strip() if roll_number else None,
			 course.strip() if course else None, study_year.strip() if study_year else None, user_id),
		)


def delete_student(user_id):
	execute("DELETE FROM users WHERE id = %s AND role = 'student'", (user_id,))