"use strict";

const yearNode = document.querySelector("[data-current-year]");
if (yearNode) {
	yearNode.textContent = String(new Date().getFullYear());
}

const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const revealNodes = document.querySelectorAll("[data-reveal]");

if (revealNodes.length && "IntersectionObserver" in window && !prefersReducedMotion) {
	document.documentElement.classList.add("motion-ready");
	const revealObserver = new IntersectionObserver((entries, observer) => {
		entries.forEach((entry) => {
			if (entry.isIntersecting) {
				entry.target.classList.add("is-visible");
				observer.unobserve(entry.target);
			}
		});
	}, { threshold: 0.12 });
	revealNodes.forEach((node) => revealObserver.observe(node));
}

const countNodes = document.querySelectorAll("[data-count]");
if (!prefersReducedMotion && "IntersectionObserver" in window) {
	const numberFormat = new Intl.NumberFormat();
	const countObserver = new IntersectionObserver((entries, observer) => {
		entries.forEach((entry) => {
			if (!entry.isIntersecting) return;
			const node = entry.target;
			const target = Number(node.dataset.count);
			if (!Number.isFinite(target) || target <= 0) {
				node.textContent = numberFormat.format(Number.isFinite(target) ? target : 0);
				observer.unobserve(node);
				return;
			}
			const startedAt = performance.now();
			const duration = 850;
			const animate = (now) => {
				const progress = Math.min((now - startedAt) / duration, 1);
				const eased = 1 - (1 - progress) ** 3;
				node.textContent = numberFormat.format(Math.round(target * eased));
				if (progress < 1) {
					requestAnimationFrame(animate);
				} else {
					observer.unobserve(node);
				}
			};
			requestAnimationFrame(animate);
		});
	}, { threshold: 0.5 });
	countNodes.forEach((node) => countObserver.observe(node));
}

document.querySelectorAll(".home-search").forEach((form) => {
	form.addEventListener("submit", () => {
		const button = form.querySelector('button[type="submit"]');
		if (!button) return;
		button.classList.add("is-loading");
		button.setAttribute("aria-busy", "true");
	});
});
