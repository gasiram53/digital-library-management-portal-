"use strict";

const issuePage = document.querySelector(".issue-page");
if (issuePage) {
	const clock = document.querySelector("#issueLiveClock");
	const updateClock = () => {
		if (!clock) return;
		clock.textContent = new Intl.DateTimeFormat(undefined, {
			hour: "numeric",
			minute: "2-digit",
		}).format(new Date());
	};
	updateClock();
	window.setInterval(updateClock, 60_000);

	const studentSearch = document.querySelector("#studentSearch");
	const studentSelect = document.querySelector("#studentId");
	const studentEmpty = document.querySelector("#studentSearchEmpty");
	const studentDetails = document.querySelector("#studentDetails");
	const bookSearch = document.querySelector("#bookSearch");
	const bookSelect = document.querySelector("#bookId");
	const bookEmpty = document.querySelector("#bookSearchEmpty");
	const bookDetails = document.querySelector("#bookDetails");

	const filterOptions = (input, select, emptyMessage) => {
		if (!input || !select) return;
		const query = input.value.trim().toLocaleLowerCase();
		const options = Array.from(select.options).slice(1);
		let visibleCount = 0;
		options.forEach((option) => {
			const matches = (option.dataset.search || "").includes(query);
			option.hidden = !matches;
			if (matches) visibleCount += 1;
			if (option.selected && !matches) select.value = "";
		});
		if (emptyMessage) emptyMessage.hidden = visibleCount > 0;
	};

	const setText = (selector, value, fallback = "—") => {
		const element = document.querySelector(selector);
		if (element) element.textContent = value || fallback;
	};

	const updateStudentDetails = () => {
		const option = studentSelect?.selectedOptions[0];
		if (!option || !option.value) {
			if (studentDetails) studentDetails.hidden = true;
			return;
		}
		setText("[data-student-name]", option.dataset.studentName);
		setText("[data-student-roll]", option.dataset.rollNumber);
		setText("[data-student-department]", option.dataset.department);
		setText("[data-student-email]", option.dataset.email);
		setText("[data-student-phone]", option.dataset.phone);
		if (studentDetails) studentDetails.hidden = false;
	};

	const updateBookDetails = () => {
		const option = bookSelect?.selectedOptions[0];
		if (!option || !option.value) {
			if (bookDetails) bookDetails.hidden = true;
			return;
		}
		const availableCopies = Number(option.dataset.bookCopies) || 0;
		setText("[data-book-title]", option.dataset.bookTitle);
		setText("[data-book-author]", option.dataset.bookAuthor);
		setText("[data-book-id]", option.value);
		setText("[data-book-isbn]", option.dataset.bookIsbn);
		setText("[data-book-category]", option.dataset.bookCategory);
		setText("[data-book-copies]", String(availableCopies));
		setText("[data-book-status]", availableCopies > 0 ? "Available" : "Unavailable");
		if (bookDetails) bookDetails.hidden = false;
		const availability = bookDetails?.querySelector(".issue-availability");
		if (availability) {
			const icon = document.createElement("i");
			icon.className = `fa-solid ${availableCopies > 0 ? "fa-circle-check" : "fa-circle-xmark"}`;
			icon.setAttribute("aria-hidden", "true");
			availability.replaceChildren(icon, document.createTextNode(availableCopies > 0 ? " Available" : " Unavailable"));
			availability.classList.toggle("is-unavailable", availableCopies < 1);
		}
	};

	studentSearch?.addEventListener("input", () => filterOptions(studentSearch, studentSelect, studentEmpty));
	bookSearch?.addEventListener("input", () => filterOptions(bookSearch, bookSelect, bookEmpty));
	studentSelect?.addEventListener("change", updateStudentDetails);
	bookSelect?.addEventListener("change", updateBookDetails);

	const issueDate = document.querySelector("#issueDate");
	const dueDate = document.querySelector("#dueDate");
	const issueForm = document.querySelector("#issueForm");
	const calculateDueDate = () => {
		if (!issueDate?.value || !dueDate) return;
		const [year, month, day] = issueDate.value.split("-").map(Number);
		const due = new Date(year, month - 1, day);
		due.setDate(due.getDate() + (Number(issueForm?.dataset.loanDuration) || 14));
		const localYear = due.getFullYear();
		const localMonth = String(due.getMonth() + 1).padStart(2, "0");
		const localDay = String(due.getDate()).padStart(2, "0");
		dueDate.value = `${localYear}-${localMonth}-${localDay}`;
	};
	calculateDueDate();
	issueDate?.addEventListener("change", calculateDueDate);

	issueForm?.addEventListener("reset", () => {
		window.requestAnimationFrame(() => {
			if (studentSearch) studentSearch.value = "";
			if (bookSearch) bookSearch.value = "";
			filterOptions(studentSearch, studentSelect, studentEmpty);
			filterOptions(bookSearch, bookSelect, bookEmpty);
			updateStudentDetails();
			updateBookDetails();
			calculateDueDate();
		});
	});

	issueForm?.addEventListener("submit", (event) => {
		if (event.defaultPrevented) return;
		const submitButton = document.querySelector("#confirmIssueButton");
		if (submitButton) {
			submitButton.disabled = true;
			submitButton.innerHTML = '<i class="fa-solid fa-spinner fa-spin" aria-hidden="true"></i> Processing issue';
		}
	});

	const flashStack = document.querySelector(".flash-stack");
	flashStack?.classList.add("issue-toast-stack");

	const dialog = document.querySelector("#issueDetailsDialog");
	const setDialogValue = (id, value) => {
		const element = document.getElementById(id);
		if (element) element.textContent = value || "—";
	};
	const showIssueDetails = (row) => {
		if (!dialog || !row) return;
		const { dataset } = row;
		const status = dataset.status || "Issued";
		setDialogValue("issueDialogId", `#${dataset.issueId}`);
		setDialogValue("issueDialogStudent", dataset.studentName);
		setDialogValue("issueDialogRegistration", dataset.studentRegistration);
		setDialogValue("issueDialogDepartment", dataset.studentDepartment);
		setDialogValue("issueDialogEmail", dataset.studentEmail);
		setDialogValue("issueDialogPhone", dataset.studentPhone);
		setDialogValue("issueDialogBookId", `#${dataset.bookId}`);
		setDialogValue("issueDialogBookTitle", dataset.bookTitle);
		setDialogValue("issueDialogBookAuthor", dataset.bookAuthor);
		setDialogValue("issueDialogIsbn", dataset.bookIsbn);
		setDialogValue("issueDialogCategory", dataset.bookCategory);
		setDialogValue("issueDialogIssueDate", dataset.issueDate);
		setDialogValue("issueDialogDueDate", dataset.dueDate);
		setDialogValue("issueDialogReturnDate", dataset.returnDate || "Not returned");
		setDialogValue("issueDialogLibrarian", dataset.librarian);
		const statusBadge = document.querySelector("#issueDialogStatus");
		if (statusBadge) {
			statusBadge.className = `issue-status issue-status-${status.toLocaleLowerCase()}`;
			statusBadge.textContent = status;
		}
		if (!dialog.open) dialog.showModal();
	};

	document.querySelectorAll("[data-view-issue]").forEach((button) => {
		button.addEventListener("click", () => showIssueDetails(button.closest("tr")));
	});
	dialog?.querySelectorAll("[data-close-issue-dialog]").forEach((button) => {
		button.addEventListener("click", () => dialog.close());
	});
	document.querySelector("#printIssueReceipt")?.addEventListener("click", () => window.print());
	if (dialog?.dataset.openReceipt === "true") dialog.showModal();
}
