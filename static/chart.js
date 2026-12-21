// Severity trend using Chart.js (vendored in static/vendor). x is a timestamp in milliseconds.
(function () {
  let chart;
  const day = t => new Date(t).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  window.drawSeverityChart = function (canvas, entries) {
    const rows = [...entries].sort((a, b) => Date.parse(a.timestamp) - Date.parse(b.timestamp));
    if (chart) chart.destroy();
    chart = new Chart(canvas, {
      type: "line",
      data: { datasets: [{ label: "Severity", clip: false, borderColor: "#0f766e", backgroundColor: "#0f766e",
        data: rows.map(e => ({ x: Date.parse(e.timestamp), y: e.severity, name: e.description })) }] },
      options: {
        animation: false,
        scales: { x: { type: "linear", min: rows.length > 1 ? Date.parse(rows[0].timestamp) : undefined,
                       max: rows.length > 1 ? Date.parse(rows[rows.length - 1].timestamp) : undefined, ticks: { callback: function (t) { return this.max - this.min < 864e5 ? new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : day(t); }, maxTicksLimit: 7 } },
                  y: { min: 1, max: 10, ticks: { stepSize: 1 } } },
        plugins: { legend: { display: false }, tooltip: { callbacks: {
          title: items => new Date(items[0].parsed.x).toLocaleString(),
          label: item => `${item.raw.name}: ${item.parsed.y}/10` } } },
      },
    });
  };
})();
