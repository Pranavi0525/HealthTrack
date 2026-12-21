(function () {
  const $ = id => document.getElementById(id);
  const els = {
    patient: $("patient-id"), load: $("load-btn"), form: $("symptom-form"),
    desc: $("description"), sev: $("severity"), sevOut: $("severity-out"), when: $("when"),
    submit: $("submit-btn"), status: $("status"), tbody: document.querySelector("#history-table tbody"),
    empty: $("empty"), sort: $("sort-btn"), chart: $("chart"), filter: $("symptom-filter"),
  };
  const state = { entries: [], newestFirst: false };

  // ---------- API ----------
  // One place that turns every failure (network down, 4xx, 5xx) into an Error with a human message.
  async function api(path, options) {
    let res;
    try {
      res = await fetch(path, options);
    } catch (_) {
      throw new Error("Can't reach the server. Check your connection and try again — your entry is still in the form.");
    }
    if (res.ok) return res.json();
    let detail = null;
    try { detail = (await res.json()).detail; } catch (_) { /* non-JSON error body */ }
    const err = new Error(res.status >= 500 ? "The server had a problem. Please try again in a moment." : "Please fix the highlighted fields.");
    err.fieldErrors = Array.isArray(detail) ? detail : [];
    throw err;
  }

  // ---------- helpers ----------
  const patientId = () => els.patient.value.trim();
  const validId = v => /^[A-Za-z0-9_-]{1,64}$/.test(v);

  function setStatus(kind, text) {
    els.status.className = kind || "";
    els.status.textContent = text || "";
  }
  function clearFieldErrors() {
    ["description", "severity", "timestamp"].forEach(f => { $(f + "-error").textContent = ""; });
    els.desc.classList.remove("invalid");
  }
  function showFieldErrors(list) {
    list.forEach(e => {
      const field = e.loc && e.loc[e.loc.length - 1];
      const box = $(field + "-error");
      if (box) box.textContent = (e.msg || "Invalid value").replace(/^Value error, /, "");
      if (field === "description") els.desc.classList.add("invalid");
    });
  }
  const sevColor = s => (s <= 3 ? "#15803d" : s <= 6 ? "#b45309" : "#b91c1c");

  // ---------- rendering (textContent only -> user text can never inject HTML) ----------
  function renderTable() {
    const rows = [...state.entries];
    if (state.newestFirst) rows.reverse();
    els.tbody.replaceChildren(...rows.map(e => {
      const tr = document.createElement("tr");
      const when = document.createElement("td"); when.textContent = new Date(e.timestamp).toLocaleString();
      const what = document.createElement("td"); what.textContent = e.description;
      const sevTd = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = "sev"; badge.textContent = e.severity; badge.style.background = sevColor(e.severity);
      sevTd.append(badge);
      tr.append(when, what, sevTd);
      return tr;
    }));
    els.empty.style.display = rows.length ? "none" : "block";
    els.empty.textContent = "No symptoms logged for this patient yet.";
    els.sort.textContent = state.newestFirst ? "Oldest first" : "Newest first";
  }

  function renderChart() {
    const names = [...new Set(state.entries.map(e => e.description.toLowerCase()))].sort();
    const current = els.filter.value;
    els.filter.replaceChildren(new Option("All symptoms", ""), ...names.map(n => new Option(n, n)));
    els.filter.value = names.includes(current) ? current : "";
    const shown = els.filter.value ? state.entries.filter(e => e.description.toLowerCase() === els.filter.value) : state.entries;
    els.chart.innerHTML = window.renderSeverityChart(shown); // SVG built from numbers + escaped text
  }

  function renderAll() { renderTable(); renderChart(); }

  // ---------- actions ----------
  async function loadHistory() {
    const id = patientId();
    if (!validId(id)) { setStatus("error", "Patient ID must be 1–64 letters, numbers, '-' or '_'."); return false; }
    localStorage.setItem("ht-patient", id);
    setStatus();
    els.load.disabled = true;
    try {
      state.entries = await api(`/api/patients/${encodeURIComponent(id)}/symptoms`);
      renderAll();
      return true;
    } catch (err) {
      setStatus("error", err.message);
      return false;
    } finally {
      els.load.disabled = false;
    }
  }

  async function submitEntry(ev) {
    ev.preventDefault();
    clearFieldErrors(); setStatus();
    const id = patientId();
    if (!validId(id)) { setStatus("error", "Enter a valid patient ID first."); return; }
    const description = els.desc.value.trim();
    if (!description) { // instant feedback; the server re-checks everything anyway
      $("description-error").textContent = "Please describe the symptom.";
      els.desc.classList.add("invalid"); els.desc.focus(); return;
    }
    const body = { patient_id: id, description, severity: Number(els.sev.value) };
    if (els.when.value) body.timestamp = new Date(els.when.value).toISOString();

    els.submit.disabled = true; els.submit.textContent = "Saving…";
    try {
      await api("/api/symptoms", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      els.desc.value = ""; els.when.value = "";
      await loadHistory();
      setStatus("ok", "Saved.");
    } catch (err) {
      showFieldErrors(err.fieldErrors || []);
      setStatus("error", err.message); // form values are kept so the user can simply retry
    } finally {
      els.submit.disabled = false; els.submit.textContent = "Save entry";
    }
  }

  // ---------- wiring ----------
  els.sev.addEventListener("input", () => { els.sevOut.textContent = els.sev.value; });
  els.form.addEventListener("submit", submitEntry);
  els.load.addEventListener("click", loadHistory);
  els.patient.addEventListener("keydown", e => { if (e.key === "Enter") loadHistory(); });
  els.sort.addEventListener("click", () => { state.newestFirst = !state.newestFirst; renderTable(); });
  els.filter.addEventListener("change", renderChart);

  const saved = localStorage.getItem("ht-patient");
  if (saved) { els.patient.value = saved; loadHistory(); } else { renderChart(); }
})();
