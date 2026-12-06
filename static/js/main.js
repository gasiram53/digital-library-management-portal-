"use strict";

const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
if (csrfToken) {
	document.querySelectorAll('form[method="post" i]').forEach((form) => {
		if (!form.querySelector('input[name="csrf_token"]')) {
			const input = document.createElement("input");
			input.type = "hidden";
			input.name = "csrf_token";
			input.value = csrfToken;
			form.append(input);
		}
	});
}

document.querySelectorAll("form[data-confirm]").forEach((form) => {
	form.addEventListener("submit", (event) => {
		if (!window.confirm(form.dataset.confirm)) {
			event.preventDefault();
		}
	});
});

const sidebarToggle = document.querySelector("#sidebarToggle");
const sidebarBackdrop = document.querySelector("#sidebarBackdrop");
const setSidebarOpen = (isOpen) => {
	document.body.classList.toggle("sidebar-open", isOpen);
	sidebarToggle?.setAttribute("aria-expanded", String(isOpen));
};
sidebarToggle?.addEventListener("click", () => {
	if (window.matchMedia("(min-width: 1200px)").matches) {
		const isCollapsed = document.body.classList.toggle("sidebar-collapsed");
		sidebarToggle.setAttribute("aria-expanded", String(!isCollapsed));
	} else {
		setSidebarOpen(!document.body.classList.contains("sidebar-open"));
	}
});
sidebarBackdrop?.addEventListener("click", () => setSidebarOpen(false));

const themeToggle = document.querySelector("#themeToggle");
const setTheme = (theme) => {
	document.documentElement.dataset.theme = theme;
	if (themeToggle) {
		const dark = theme === "dark";
		themeToggle.setAttribute("aria-label", `Switch to ${dark ? "light" : "dark"} mode`);
		themeToggle.innerHTML = `<i class="fa-regular fa-${dark ? "sun" : "moon"}" aria-hidden="true"></i>`;
	}
};

setTheme(localStorage.getItem("library-theme") || "light");
themeToggle?.addEventListener("click", () => {
	const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
	localStorage.setItem("library-theme", theme);
	setTheme(theme);
});

const textSizeControls = document.querySelectorAll(".text-size-control");
const setTextScale = (scale) => {
	scale = Number.isFinite(scale) ? Math.min(1.2, Math.max(0.9, scale)) : 1;
	document.documentElement.style.setProperty("--accessibility-scale", String(scale));
	localStorage.setItem("library-text-scale", String(scale));
};
setTextScale(Number(localStorage.getItem("library-text-scale")) || 1);
textSizeControls.forEach((button) => {
	button.addEventListener("click", () => {
		const current = Number(getComputedStyle(document.documentElement).getPropertyValue("--accessibility-scale")) || 1;
		setTextScale(Math.min(1.2, Math.max(0.9, current + (button.id === "textSizeUp" ? 0.1 : -0.1))));
	});
});

document.querySelectorAll(".flash").forEach((message) => {
	window.setTimeout(() => {
		message.classList.add("flash-dismissed");
		window.setTimeout(() => message.remove(), 220);
	}, 5000);
});

const bookGrid = document.querySelector("#bookGrid");
const bookTable = document.querySelector("#bookTable");
const bookViewButtons = document.querySelectorAll("[data-book-view]");
const setBookView = (view) => {
	if (!bookGrid || !bookTable) return;
	const showGrid = view !== "table";
	bookGrid.hidden = !showGrid;
	bookTable.hidden = showGrid;
	bookViewButtons.forEach((button) => {
		const selected = button.dataset.bookView === (showGrid ? "grid" : "table");
		button.classList.toggle("is-selected", selected);
		button.setAttribute("aria-pressed", String(selected));
	});
	localStorage.setItem("library-book-view", showGrid ? "grid" : "table");
};

if (bookGrid && bookTable) {
	setBookView(localStorage.getItem("library-book-view") || "grid");
	bookViewButtons.forEach((button) => button.addEventListener("click", () => setBookView(button.dataset.bookView)));
}

const studentSearch = document.querySelector("#studentSearch");
const studentSelect = document.querySelector("#studentId");
const studentSearchEmpty = document.querySelector("#studentSearchEmpty");
studentSearch?.addEventListener("input", () => {
	const query = studentSearch.value.trim().toLocaleLowerCase();
	let visibleStudents = 0;
	Array.from(studentSelect.options).slice(1).forEach((option) => {
		const matches = option.dataset.search.includes(query);
		option.hidden = !matches;
		if (matches) visibleStudents += 1;
		if (option.selected && !matches) studentSelect.value = "";
	});
	studentSearchEmpty.hidden = visibleStudents > 0;
});

const bookSearch = document.querySelector("[data-book-search]");
const bookRecords = document.querySelectorAll(".book-record");
const bookSearchEmpty = document.querySelector("#bookSearchEmpty");
bookSearch?.addEventListener("input", () => {
	const query = bookSearch.value.trim().toLocaleLowerCase();
	let visible = 0;
	bookRecords.forEach((record) => {
		const matches = record.dataset.search.includes(query);
		record.hidden = !matches;
		if (matches && (!record.closest("#bookTable") || !bookTable.hidden)) visible += 1;
	});
	if (bookSearchEmpty) bookSearchEmpty.hidden = visible > 0;
});

document.querySelectorAll(".admin-cover img, .reader-book-cover img, .detail-cover-wrap img, .home-book-cover img, .featured-cover img").forEach((image) => {
	image.addEventListener("error", () => {
		image.hidden = true;
		if (image.nextElementSibling) image.nextElementSibling.hidden = false;
	}, { once: true });
});