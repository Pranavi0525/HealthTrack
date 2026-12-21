(function () {
  const $ = id => document.getElementById(id);
  const els = {
    patient: $("patient-id"), load: $("load-btn"), form: $("symptom-form"),
    desc: $("description"), sev: $("severity"), sevOut: $("severity-out"), when: $("when"),
    submit: $("submit-btn"), status: $("status"), tbody: document.querySelector("#history-table tbody"),
    empty: $("empty"), cancel: $("cancel-btn"), sort: $("sort-btn"), chart: $("chart"), filter: $("symptom-filter"),
  };
  const state = { entries: [], newestFirst: false, page: 0 };
  const PAGE_SIZE = 10;

  // ---------- API ----------
  // One place that turns every failure (network down, 4xx, 5xx) into an Error with a human message.
  async function api(path, options) {
    let res;
    try {
      res = await fetch(path, options);
    } catch (_) {
      throw new Error("Can't reach the server. Check your connection and try again — your entry is still in the form.");
    }
    if (res.ok) return res.status === 204 ? null : res.json();
    if (res.status === 429) throw new Error("Too many requests. Wait a minute and try again.");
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
    const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
    state.page = Math.min(state.page, pages - 1);
    $("page").textContent = `Page ${state.page + 1} of ${pages}`;
    $("prev").disabled = state.page === 0;
    $("next").disabled = state.page >= pages - 1;
    els.tbody.replaceChildren(...rows.slice(state.page * PAGE_SIZE, (state.page + 1) * PAGE_SIZE).map(e => {
      const tr = document.createElement("tr");
      const when = document.createElement("td"); when.textContent = new Date(e.timestamp).toLocaleString();
      const what = document.createElement("td"); what.textContent = e.description;
      const sevTd = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = "sev"; badge.textContent = e.severity; badge.style.background = sevColor(e.severity);
      sevTd.append(badge);
      const actions = document.createElement("td");
      actions.append(actionButton("Edit", () => startEdit(e)), actionButton("Delete", () => removeEntry(e)));
      tr.append(when, what, sevTd, actions);
      return tr;
    }));
    els.empty.style.display = rows.length ? "none" : "block";
    els.empty.textContent = ($("from").value || $("to").value)
      ? "No entries in these dates." : "No symptoms logged for this patient yet.";
    els.sort.textContent = state.newestFirst ? "Oldest first" : "Newest first";
  }

  const entryUrl = e => `/api/patients/${encodeURIComponent(e.patient_id)}/symptoms/${e.id}`;
  function actionButton(label, onClick) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "link"; b.textContent = label;
    b.addEventListener("click", onClick);
    return b;
  }
  function startEdit(entry) {
    state.editing = entry;
    els.desc.value = entry.description;
    els.sev.value = els.sevOut.textContent = entry.severity;
    els.when.value = ""; els.when.disabled = true; // an edit keeps the original time
    els.submit.textContent = "Save changes"; els.cancel.hidden = false;
    els.desc.focus();
  }
  function stopEdit() {
    state.editing = null;
    els.desc.value = ""; els.when.disabled = false;
    els.submit.textContent = "Save entry"; els.cancel.hidden = true;
  }
  async function removeEntry(entry) {
    if (!confirm(`Delete "${entry.description}"? This cannot be undone.`)) return;
    try {
      await api(entryUrl(entry), { method: "DELETE" });
      if (state.editing && state.editing.id === entry.id) stopEdit();
      if (await loadHistory()) setStatus("ok", "Deleted.");
    } catch (err) { setStatus("error", err.message); }
  }

  // Same matching rule as the server's symptom_key.
  const symptomKey = s => s.toLowerCase().replace(/[\s\-_.]+/g, "") || s;

  // Suggestions only. Unknown text is still saved, because no list covers every symptom.
  const COMMON = ["Headache", "Migraine", "Fever", "Cough", "Cold", "Sore throat", "Fatigue",
    "Nausea", "Vomiting", "Diarrhoea", "Constipation", "Dizziness", "Pain", "Ache", "Cramps",
    "Rash", "Itching", "Swelling", "Breathlessness", "Chest tightness", "Palpitations",
    "Insomnia", "Anxiety", "Numbness", "Tingling", "Weakness", "Chills", "Sweating",
    "Runny nose", "Sneezing", "Congestion", "Bloating", "Heartburn", "Bleeding", "Blurred vision"];
  const isCommon = text => COMMON.some(c => symptomKey(text).includes(symptomKey(c)));
  $("common-symptoms").replaceChildren(...COMMON.map(c => new Option(c)));

  function renderChart() {
    const names = new Map();
    state.entries.forEach(e => {
      const key = symptomKey(e.description);
      if (!names.has(key)) names.set(key, e.description.toLowerCase());
    });
    const current = els.filter.value;
    els.filter.replaceChildren(new Option("All symptoms", ""),
      ...[...names].map(([key, label]) => new Option(label, key)));
    els.filter.value = names.has(current) ? current : "";
    const shown = els.filter.value
      ? state.entries.filter(e => symptomKey(e.description) === els.filter.value) : state.entries;
    $("chart-empty").hidden = shown.length > 0;
    els.chart.hidden = !shown.length;
    window.drawSeverityChart(els.chart, shown);
  }

  function renderAll() { renderTable(); renderChart(); }

  // ---------- actions ----------
  async function loadHistory() {
    const id = patientId();
    if (!validId(id)) { setStatus("error", "Patient ID must be 1–64 letters, numbers, '-' or '_'."); return false; }
    localStorage.setItem("ht-patient", id);
    if (state.editing && state.editing.patient_id !== id) stopEdit();
    setStatus();
    els.load.disabled = true;
    try {
      const range = new URLSearchParams();
      if ($("from").value) range.set("start", new Date(`${$("from").value}T00:00:00`).toISOString());
      if ($("to").value) range.set("end", new Date(`${$("to").value}T23:59:59.999`).toISOString());
      state.entries = await api(`/api/patients/${encodeURIComponent(id)}/symptoms?${range}`);
      renderAll();
      await loadSummary(id, range);
      return true;
    } catch (err) {
      setStatus("error", err.message);
      return false;
    } finally {
      els.load.disabled = false;
    }
  }

  async function loadSummary(id, range) {
    const base = `/api/patients/${encodeURIComponent(id)}`;
    const rows = await api(`${base}/summary?${range}`);
    document.querySelector("#summary-table tbody").replaceChildren(...rows.map(r => {
      const tr = document.createElement("tr");
      tr.append(...[r.symptom, r.count, r.average, r.highest, r.latest, r.trend].map(v => {
        const td = document.createElement("td"); td.textContent = v; return td;
      }));
      return tr;
    }));
    const link = $("export-link");
    link.href = `${base}/export.csv?${range}`; link.hidden = !rows.length;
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
    const editing = state.editing;
    const body = { description, severity: Number(els.sev.value) };
    if (!editing) body.patient_id = id;
    if (els.when.value) body.timestamp = new Date(els.when.value).toISOString();

    els.submit.disabled = true; els.submit.textContent = "Saving…";
    try {
      await api(editing ? entryUrl(editing) : "/api/symptoms", { method: editing ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      stopEdit(); els.when.value = "";
      await loadHistory();
      setStatus("ok", isCommon(description) ? "Saved."
        : `Saved. "${description}" isn't a symptom we recognise. Check the spelling, or use Edit to change it.`);
    } catch (err) {
      showFieldErrors(err.fieldErrors || []);
      setStatus("error", err.message); // form values are kept so the user can simply retry
    } finally {
      els.submit.disabled = false; els.submit.textContent = state.editing ? "Save changes" : "Save entry";
    }
  }

  // ---------- wiring ----------
  const reload = () => { state.page = 0; loadHistory(); };
  $("from").addEventListener("change", reload);
  $("to").addEventListener("change", reload);
  $("prev").addEventListener("click", () => { state.page -= 1; renderTable(); });
  $("next").addEventListener("click", () => { state.page += 1; renderTable(); });
  els.cancel.addEventListener("click", stopEdit);
  els.sev.addEventListener("input", () => { els.sevOut.textContent = els.sev.value; });
  els.form.addEventListener("submit", submitEntry);
  els.load.addEventListener("click", loadHistory);
  els.patient.addEventListener("keydown", e => { if (e.key === "Enter") loadHistory(); });
  els.sort.addEventListener("click", () => { state.newestFirst = !state.newestFirst; renderTable(); });
  els.filter.addEventListener("change", renderChart);

  const saved = localStorage.getItem("ht-patient");
  if (saved) { els.patient.value = saved; loadHistory(); } else { renderChart(); }
})();
