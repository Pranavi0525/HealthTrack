// Dependency-free SVG line chart. Pure function: data in, SVG string out.
// Built by hand (no Chart.js) so the app works offline and the logic is easy to explain.
(function (root) {
  const W = 700, H = 280, PAD = { l: 40, r: 16, t: 16, b: 42 };

  function esc(s) {
    return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // entries: [{timestamp: ISO string, severity: 1..10, description}] in any order
  function renderSeverityChart(entries) {
    if (!entries.length) return '<p class="chart-empty">No entries to chart yet.</p>';

    const pts = entries
      .map(e => ({ t: Date.parse(e.timestamp), s: e.severity, d: e.description }))
      .sort((a, b) => a.t - b.t);

    const tMin = pts[0].t, tMax = pts[pts.length - 1].t;
    const span = tMax - tMin || 1;                       // one point / same instant -> avoid /0
    const x = t => PAD.l + (pts.length === 1 ? (W - PAD.l - PAD.r) / 2 : ((t - tMin) / span) * (W - PAD.l - PAD.r));
    const y = s => PAD.t + (1 - (s - 1) / 9) * (H - PAD.t - PAD.b);  // severity 1 bottom, 10 top

    const grid = [1, 3, 5, 7, 10].map(v =>
      `<line x1="${PAD.l}" x2="${W - PAD.r}" y1="${y(v)}" y2="${y(v)}" stroke="#e5e7eb"/>` +
      `<text x="${PAD.l - 8}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="#6b7280">${v}</text>`).join("");

    const fmt = t => new Date(t).toLocaleDateString(undefined, { month: "short", day: "numeric" });
    const xLabels = (pts.length === 1 ? [pts[0]] : [pts[0], pts[pts.length - 1]]).map((p, i, a) =>
      `<text x="${x(p.t)}" y="${H - 18}" font-size="11" fill="#6b7280" text-anchor="${a.length === 1 ? "middle" : i ? "end" : "start"}">${fmt(p.t)}</text>`).join("");

    const line = pts.length > 1
      ? `<polyline fill="none" stroke="#0f766e" stroke-width="2" points="${pts.map(p => `${x(p.t)},${y(p.s)}`).join(" ")}"/>` : "";

    const dots = pts.map(p =>
      `<circle cx="${x(p.t)}" cy="${y(p.s)}" r="5" fill="#0f766e" stroke="#fff" stroke-width="2">` +
      `<title>${esc(p.d)} — severity ${p.s} (${new Date(p.t).toLocaleString()})</title></circle>`).join("");

    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Line chart of symptom severity over time">` +
      `${grid}${xLabels}${line}${dots}` +
      `<text x="12" y="${H / 2}" font-size="11" fill="#6b7280" transform="rotate(-90 12 ${H / 2})" text-anchor="middle">Severity</text></svg>`;
  }

  root.renderSeverityChart = renderSeverityChart;
})(window);
