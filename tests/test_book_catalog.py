import models.book_model as book_model


def test_search_catalog_uses_bound_filters_and_clamps_pages(monkeypatch):
	calls = []

	def fake_fetch_one(query, params=()):
		calls.append(("count", query, params))
		return {"total": 27}

	def fake_fetch_all(query, params=()):
		calls.append(("books", query, params))
		return []

	monkeypatch.setattr(book_model, "fetch_one", fake_fetch_one)
	monkeypatch.setattr(book_model, "fetch_all", fake_fetch_all)

	books, total, page = book_model.search_catalog(
		search="memo",
		category="' OR 1=1 --",
		publisher="Campus Press",
		availability="available",
		sort="newest",
		page=99,
		page_size=12,
	)

	assert books == []
	assert (total, page) == (27, 3)
	assert len(calls) == 2
	assert "' OR 1=1 --" not in calls[0][1]
	assert calls[0][2] == ("%memo%",) * 5 + ("' OR 1=1 --", "Campus Press")
	assert "available_copies > 0" in calls[0][1]
	assert "ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s" in calls[1][1]
	assert calls[1][2][-2:] == (12, 24)


def test_search_catalog_caps_page_size_and_uses_safe_sort_fallback(monkeypatch):
	queries = []
	monkeypatch.setattr(book_model, "fetch_one", lambda query, params=(): {"total": 0})

	def fake_fetch_all(query, params=()):
		queries.append((query, params))
		return []

	monkeypatch.setattr(book_model, "fetch_all", fake_fetch_all)
	book_model.search_catalog(sort="title; DROP TABLE books", page=0, page_size=500)

	assert "ORDER BY title ASC, id ASC LIMIT %s OFFSET %s" in queries[0][0]
	assert queries[0][1] == (50, 0)
