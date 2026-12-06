"use strict";

const libraryNavShell = document.querySelector("#libraryNavShell");
const libraryNavToggle = document.querySelector("#libraryNavToggle");
const libraryNavMenu = document.querySelector("#libraryNavMenu");

const setLibraryNavOpen = (isOpen) => {
	if (!libraryNavShell || !libraryNavToggle) return;
	libraryNavShell.classList.toggle("is-open", isOpen);
	libraryNavToggle.setAttribute("aria-expanded", String(isOpen));
	const label = libraryNavToggle.querySelector("span");
	if (label) label.textContent = isOpen ? "Close menu" : "Menu";
	if (!isOpen) {
		libraryNavMenu?.querySelectorAll("details[open]").forEach((menu) => {
			menu.open = false;
		});
	}
};

libraryNavToggle?.addEventListener("click", () => {
	setLibraryNavOpen(libraryNavToggle.getAttribute("aria-expanded") !== "true");
});

libraryNavMenu?.querySelectorAll("a").forEach((link) => {
	link.addEventListener("click", () => setLibraryNavOpen(false));
});

document.addEventListener("click", (event) => {
	if (libraryNavShell && !libraryNavShell.contains(event.target)) setLibraryNavOpen(false);
});

document.addEventListener("keydown", (event) => {
	if (event.key === "Escape" && libraryNavToggle?.getAttribute("aria-expanded") === "true") {
		setLibraryNavOpen(false);
		libraryNavToggle.focus();
	}
	if (event.key === "Escape" && document.body.classList.contains("sidebar-open")) {
		document.body.classList.remove("sidebar-open");
		document.querySelector("#sidebarToggle")?.setAttribute("aria-expanded", "false");
		document.querySelector("#sidebarToggle")?.focus();
	}
});
