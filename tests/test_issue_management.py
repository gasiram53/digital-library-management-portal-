from contextlib import contextmanager
from datetime import date, timedelta

import pytest

import models.issue_model as issue_model


class FakeCursor:
	def __init__(self, *, student=None, duplicate=None, book=None):
		self.student = student
		self.duplicate = duplicate
		self.book = book
		self.result = None
		self.statements = []
		self.lastrowid = 73

	def execute(self, query, params=()):
		self.statements.append((query, params))
		if query.startswith("SELECT id, is_active FROM users"):
			self.result = self.student
		elif query.startswith("SELECT id FROM issues"):
			self.result = self.duplicate
		elif query.startswith("SELECT available_copies FROM books"):
			self.result = self.book
		else:
			self.result = None

	def fetchone(self):
		return self.result


def install_transaction(monkeypatch, cursor):
	@contextmanager
	def fake_transaction(dictionary=False):
		yield cursor

	monkeypatch.setattr(issue_model, "transaction", fake_transaction)


def test_issue_book_locks_and_decrements_an_available_book(monkeypatch):
	cursor = FakeCursor(student={"id": 8, "is_active": 1}, book={"available_copies": 2})
	install_transaction(monkeypatch, cursor)

	issue_id = issue_model.issue_book(
		student_id=8,
		book_id=12,
		due_date=date.today() + timedelta(days=issue_model.LOAN_PERIOD_DAYS),
		issued_by=3,
	)

	assert issue_id == 73
	assert "FOR UPDATE" in cursor.statements[0][0]
	assert cursor.statements[1][1] == (8, 12)
	insert = next(statement for statement in cursor.statements if statement[0].startswith("INSERT INTO issues"))
	assert insert[1][:3] == (8, 12, 3)
	assert any(
		query.startswith("UPDATE books SET available_copies = available_copies - 1")
		for query, _ in cursor.statements
	)


def test_issue_book_rejects_an_existing_active_loan_before_stock_change(monkeypatch):
	cursor = FakeCursor(
		student={"id": 8, "is_active": 1},
		duplicate={"id": 25},
		book={"available_copies": 2},
	)
	install_transaction(monkeypatch, cursor)

	with pytest.raises(ValueError, match="already has an active loan"):
		issue_model.issue_book(
			student_id=8,
			book_id=12,
			due_date=date.today() + timedelta(days=issue_model.LOAN_PERIOD_DAYS),
		)

	assert not any(query.startswith("SELECT available_copies FROM books") for query, _ in cursor.statements)
	assert not any(query.startswith("INSERT INTO issues") for query, _ in cursor.statements)


def test_issue_book_rejects_inactive_students_and_past_due_dates(monkeypatch):
	cursor = FakeCursor(student={"id": 8, "is_active": 0})
	install_transaction(monkeypatch, cursor)

	with pytest.raises(ValueError, match="inactive"):
		issue_model.issue_book(
			student_id=8,
			book_id=12,
			due_date=date.today() + timedelta(days=issue_model.LOAN_PERIOD_DAYS),
		)

	with pytest.raises(ValueError, match="future"):
		issue_model.issue_book(
			student_id=8,
			book_id=12,
			due_date=date.today(),
		)

	assert len(cursor.statements) == 1


def test_issue_history_filters_are_bound_and_page_is_clamped(monkeypatch):
	calls = []

	def fake_fetch_one(query, params=()):
		calls.append(("count", query, params))
		return {"total": 27}

	def fake_fetch_all(query, params=()):
		calls.append(("issues", query, params))
		return []

	monkeypatch.setattr(issue_model, "fetch_one", fake_fetch_one)
	monkeypatch.setattr(issue_model, "fetch_all", fake_fetch_all)

	issues, total, page, page_count, page_size = issue_model.list_issue_history(
		search="' OR 1=1 --",
		department="MCA",
		status="Overdue",
		date_from=date(2026, 1, 1),
		date_to=date(2026, 1, 31),
		sort="status",
		direction="ASC",
		page=9,
		page_size=25,
	)

	assert issues == []
	assert (total, page, page_count, page_size) == (27, 2, 2, 25)
	assert len(calls) == 2
	assert "' OR 1=1 --" not in calls[0][1]
	assert calls[0][2] == ("%' OR 1=1 --%",) * 6 + (
		"MCA",
		date(2026, 1, 1),
		date(2026, 1, 31),
	)
	assert "ORDER BY CASE WHEN i.status='Issued' AND i.due_date<CURDATE()" in calls[1][1]
	assert calls[1][2][-2:] == (25, 25)
