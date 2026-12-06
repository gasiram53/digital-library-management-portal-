"use strict";

const chartCanvas = document.querySelector("#monthlyIssuesChart");
const chartData = document.querySelector("#monthlyIssuesData");

if (chartCanvas && chartData && window.Chart) {
	const months = JSON.parse(chartData.textContent);
	const context = chartCanvas.getContext("2d");
	const fill = context.createLinearGradient(0, 0, 0, 260);
	fill.addColorStop(0, "rgba(23, 79, 130, .22)");
	fill.addColorStop(1, "rgba(23, 79, 130, 0)");

	new Chart(context, {
		type: "line",
		data: {
			labels: months.map((month) => month.label),
			datasets: [{
				data: months.map((month) => month.total),
				borderColor: "#174F82",
				backgroundColor: fill,
				borderWidth: 2.5,
				pointRadius: 3,
				pointHoverRadius: 5,
				pointBackgroundColor: "#ffffff",
				pointBorderColor: "#174F82",
				pointBorderWidth: 2,
				fill: true,
				tension: .35,
			}],
		},
		options: {
			maintainAspectRatio: false,
			plugins: { legend: { display: false } },
			interaction: { intersect: false, mode: "index" },
			scales: {
				x: { grid: { display: false }, border: { display: false }, ticks: { color: "#718096", font: { family: "Plus Jakarta Sans", size: 10 } } },
				y: { beginAtZero: true, border: { display: false }, grid: { color: "rgba(113, 128, 150, .13)" }, ticks: { precision: 0, color: "#718096", font: { family: "Plus Jakarta Sans", size: 10 } } },
			},
		},
	});
}