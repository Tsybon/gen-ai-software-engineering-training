// Support Desk UI — talks only to the REST API, no hardcoded ticket data.
const API = "";  // same origin as the FastAPI server
const ENUMS = {
  category: ["account_access", "technical_issue", "billing_question", "feature_request", "bug_report", "other"],
  priority: ["urgent", "high", "medium", "low"],
  status: ["new", "in_progress", "waiting_customer", "resolved", "closed"],
  source: ["web_form", "email", "api", "chat", "phone"],
  device_type: ["desktop", "mobile", "tablet"],
};
const $ = (sel) => document.querySelector(sel);
const label = (v) => (v ?? "").replaceAll("_", " ");
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString() : "—");
let current = null;     // ticket open in details
let editingId = null;   // ticket being edited, null = create

function esc(value) {
  const d = document.createElement("div");
  d.textContent = value ?? "";
  return d.innerHTML;
}

async function api(path, options = {}) {
  let res;
  try {
    res = await fetch(API + path, options);
  } catch {
    throw new Error("Cannot reach the server. Is it running?");
  }
  if (res.status === 204) return null;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(body.error || `Request failed (${res.status})`);
    err.body = body;
    throw err;
  }
  return body;
}

function toast(message, isError = false) {
  const el = $("#toast");
  el.textContent = message;
  el.classList.toggle("error", isError);
  el.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (el.hidden = true), isError ? 6000 : 3000);
}

function fillSelect(select, values, keepFirst = true) {
  if (!keepFirst) select.innerHTML = "";
  for (const v of values) select.add(new Option(label(v), v));
}

function pill(value, kind) {
  return `<span class="pill ${kind === "priority" ? "p-" + value : ""}">${esc(label(value))}</span>`;
}

// ---------- list ----------
async function loadTickets() {
  const params = new URLSearchParams();
  document.querySelectorAll("[data-filter]").forEach((s) => s.value && params.set(s.dataset.filter, s.value));
  try {
    const tickets = await api(`/tickets?${params}`);
    renderRows(tickets);
  } catch (e) {
    toast(e.message, true);
  }
}

function renderRows(tickets) {
  $("#rows").innerHTML = tickets.map((t) => `
    <tr tabindex="0" data-id="${t.id}">
      <td><div class="subj">${esc(t.subject)}</div><div class="muted">${esc(t.tags.join(", "))}</div></td>
      <td data-label="Customer">${esc(t.customer_name)}<div class="muted">${esc(t.customer_email)}</div></td>
      <td data-label="Category">${pill(t.category)}</td>
      <td data-label="Priority">${pill(t.priority, "priority")}</td>
      <td data-label="Status">${esc(label(t.status))}</td>
      <td data-label="Created" class="muted">${fmtDate(t.created_at)}</td>
    </tr>`).join("");
  $("#empty").hidden = tickets.length > 0;
  $("#count").textContent = `${tickets.length} ticket${tickets.length === 1 ? "" : "s"}`;
}

// ---------- details ----------
async function openDetails(id) {
  try {
    current = await api(`/tickets/${id}`);
  } catch (e) {
    return toast(e.message, true);
  }
  renderDetails();
  if (!$("#dlg-details").open) $("#dlg-details").showModal();
}

function renderDetails() {
  const t = current;
  $("#d-subject").textContent = t.subject;
  $("#d-badges").innerHTML = pill(t.category) + pill(t.priority, "priority") + pill(t.status);
  $("#d-description").textContent = t.description;
  const rows = [
    ["Customer", `${t.customer_name} <${t.customer_email}> (${t.customer_id})`],
    ["Assigned to", t.assigned_to || "—"],
    ["Tags", t.tags.join(", ") || "—"],
    ["Source", label(t.metadata.source)],
    ["Browser", t.metadata.browser || "—"],
    ["Device", label(t.metadata.device_type) || "—"],
    ["Created", fmtDate(t.created_at)],
    ["Updated", fmtDate(t.updated_at)],
    ["Resolved", fmtDate(t.resolved_at)],
    ["ID", t.id],
  ];
  $("#d-fields").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join("");
  renderClassification(t.classification);
}

function renderClassification(c) {
  const box = $("#d-classification");
  if (!c) {
    box.innerHTML = '<span class="muted">Not classified yet. Press “Auto-classify”.</span>';
    return;
  }
  const pct = Math.round(c.confidence * 100);
  box.innerHTML = `
    <div>${pill(c.category)} ${pill(c.priority, "priority")} ${c.manual_override ? '<span class="pill">manually overridden</span>' : ""}</div>
    <div style="margin-top:8px">Confidence: <strong>${pct}%</strong></div>
    <div class="conf" role="meter" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}" aria-label="Confidence"><span style="width:${pct}%"></span></div>
    <div><strong>Reasoning:</strong> ${esc(c.reasoning)}</div>
    <div><strong>Keywords:</strong> ${esc(c.keywords.join(", ") || "none")}</div>
    <div class="muted">Classified ${fmtDate(c.classified_at)}</div>`;
}

async function classifyCurrent() {
  const btn = $("#btn-classify");
  btn.disabled = true;
  try {
    const result = await api(`/tickets/${current.id}/auto-classify`, { method: "POST" });
    toast(`Classified as ${label(result.category)} / ${result.priority} (${Math.round(result.confidence * 100)}%)`);
    await openDetails(current.id);
    loadTickets();
  } catch (e) {
    toast(e.message, true);
  } finally {
    btn.disabled = false;
  }
}

async function deleteCurrent() {
  const btn = $("#btn-delete");
  if (btn.dataset.confirm !== "1") {  // two-step confirm instead of window.confirm
    btn.dataset.confirm = "1";
    btn.textContent = "Click again to delete";
    return;
  }
  try {
    await api(`/tickets/${current.id}`, { method: "DELETE" });
    $("#dlg-details").close();
    toast("Ticket deleted");
    loadTickets();
  } catch (e) {
    toast(e.message, true);
  }
}

// ---------- form ----------
const form = $("#ticket-form");

function openForm(ticket = null) {
  editingId = ticket?.id ?? null;
  form.reset();
  form.querySelectorAll(".err").forEach((e) => (e.textContent = ""));
  form.querySelectorAll(".invalid").forEach((e) => e.classList.remove("invalid"));
  $("#form-title").textContent = ticket ? "Edit ticket" : "New ticket";
  $("#auto-wrap").hidden = Boolean(ticket);
  if (ticket) {
    for (const name of ["customer_id", "customer_name", "customer_email", "subject", "description",
      "category", "priority", "status"]) form.elements[name].value = ticket[name];
    form.elements.assigned_to.value = ticket.assigned_to ?? "";
    form.elements.tags.value = ticket.tags.join(", ");
    form.elements.source.value = ticket.metadata.source;
    form.elements.device_type.value = ticket.metadata.device_type ?? "";
    form.elements.browser.value = ticket.metadata.browser ?? "";
  } else {
    form.elements.priority.value = "medium";
    form.elements.category.value = "other";
    form.elements.source.value = "web_form";
  }
  $("#dlg-form").showModal();
}

const MESSAGES = {
  valueMissing: "Required",
  typeMismatch: "Enter a valid email address",
  tooShort: (el) => `At least ${el.minLength} characters (now ${el.value.trim().length})`,
  tooLong: (el) => `At most ${el.maxLength} characters`,
};

function validateField(el) {
  const errEl = el.parentElement.querySelector(".err");
  if (!errEl) return true;
  if (el.value !== el.value.trim()) el.value = el.value.trim();
  let msg = "";
  for (const [key, text] of Object.entries(MESSAGES)) {
    if (el.validity[key]) { msg = typeof text === "function" ? text(el) : text; break; }
  }
  // minlength is not enforced by browsers for untouched programmatic values, check manually
  if (!msg && el.minLength > 0 && el.value.length > 0 && el.value.length < el.minLength) msg = MESSAGES.tooShort(el);
  errEl.textContent = msg;
  el.classList.toggle("invalid", Boolean(msg));
  return !msg;
}

function formPayload() {
  const f = form.elements;
  const metadata = { source: f.source.value };
  if (f.browser.value.trim()) metadata.browser = f.browser.value.trim();
  if (f.device_type.value) metadata.device_type = f.device_type.value;
  return {
    customer_id: f.customer_id.value, customer_name: f.customer_name.value,
    customer_email: f.customer_email.value, subject: f.subject.value, description: f.description.value,
    category: f.category.value, priority: f.priority.value, status: f.status.value,
    assigned_to: f.assigned_to.value.trim() || null,
    tags: f.tags.value.split(",").map((s) => s.trim()).filter(Boolean),
    metadata,
  };
}

function showServerErrors(err) {
  for (const d of err.body?.details ?? []) {
    const el = form.elements[d.field.split(".").pop()];
    const errEl = el?.parentElement.querySelector(".err");
    if (errEl) { errEl.textContent = d.message; el.classList.add("invalid"); }
  }
}

async function submitForm(event) {
  event.preventDefault();
  const fields = [...form.querySelectorAll("input, textarea")];
  const ok = fields.map(validateField).every(Boolean);
  if (!ok) return toast("Please fix the highlighted fields", true);

  const submit = form.querySelector('[type="submit"]');
  submit.disabled = true;
  try {
    const body = JSON.stringify(formPayload());
    const headers = { "Content-Type": "application/json" };
    let saved;
    if (editingId) {
      saved = await api(`/tickets/${editingId}`, { method: "PUT", headers, body });
    } else {
      const auto = form.elements.auto_classify.checked ? "?auto_classify=true" : "";
      saved = await api(`/tickets${auto}`, { method: "POST", headers, body });
    }
    $("#dlg-form").close();
    toast(editingId ? "Ticket updated" : "Ticket created");
    loadTickets();
    openDetails(saved.id);
  } catch (e) {
    showServerErrors(e);
    toast(e.message, true);
  } finally {
    submit.disabled = false;
  }
}

// ---------- import ----------
async function submitImport(event) {
  event.preventDefault();
  const f = event.target;
  const file = f.elements.file.files[0];
  if (!file) return toast("Choose a file first", true);
  const data = new FormData();
  data.append("file", file);
  const auto = f.elements.auto_classify.checked ? "?auto_classify=true" : "";
  const box = $("#import-result");
  const submit = f.querySelector('[type="submit"]');
  submit.disabled = true;
  try {
    const summary = await api(`/tickets/import${auto}`, { method: "POST", body: data });
    renderImport(summary);
    toast(`Imported ${summary.successful} of ${summary.total}`);
  } catch (e) {
    if (e.body?.total !== undefined) renderImport(e.body);
    else { box.hidden = false; box.innerHTML = `<strong>Error:</strong> ${esc(e.message)}`; }
    toast(e.message === "Request failed (400)" ? "Nothing imported" : e.message, true);
  } finally {
    submit.disabled = false;
    loadTickets();
  }
}

function renderImport(s) {
  const box = $("#import-result");
  box.hidden = false;
  const errors = s.errors.map((e) =>
    `<li>Record ${e.record}: ${esc(e.errors.map((d) => `${d.field || "record"} — ${d.message}`).join("; "))}</li>`).join("");
  box.innerHTML = `
    <div><strong>${esc(s.format.toUpperCase())}</strong>: total ${s.total},
      <span style="color:var(--ok)">successful ${s.successful}</span>,
      <span style="color:var(--danger)">failed ${s.failed}</span></div>
    ${errors ? `<ul>${errors}</ul>` : ""}`;
}

// ---------- wiring ----------
function init() {
  for (const key of ["category", "priority", "status"]) {
    fillSelect($(`#f-${key}`), ENUMS[key]);
    fillSelect(form.elements[key], ENUMS[key], false);
  }
  fillSelect(form.elements.source, ENUMS.source, false);
  fillSelect(form.elements.device_type, ENUMS.device_type);

  document.querySelectorAll("[data-filter]").forEach((s) => s.addEventListener("change", loadTickets));
  $("#btn-reset").addEventListener("click", () => {
    document.querySelectorAll("[data-filter]").forEach((s) => (s.value = ""));
    loadTickets();
  });
  $("#btn-new").addEventListener("click", () => openForm());
  $("#btn-import").addEventListener("click", () => {
    $("#import-form").reset();
    $("#import-result").hidden = true;
    $("#dlg-import").showModal();
  });
  $("#rows").addEventListener("click", (e) => {
    const row = e.target.closest("tr[data-id]");
    if (row) openDetails(row.dataset.id);
  });
  $("#rows").addEventListener("keydown", (e) => {
    const row = e.target.closest("tr[data-id]");
    if (row && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); openDetails(row.dataset.id); }
  });
  $("#btn-classify").addEventListener("click", classifyCurrent);
  $("#btn-delete").addEventListener("click", deleteCurrent);
  $("#btn-edit").addEventListener("click", () => { $("#dlg-details").close(); openForm(current); });
  $("#dlg-details").addEventListener("close", () => {
    const btn = $("#btn-delete");
    btn.dataset.confirm = "";
    btn.textContent = "Delete";
  });
  document.querySelectorAll("[data-close]").forEach((b) =>
    b.addEventListener("click", () => b.closest("dialog").close()));
  form.addEventListener("submit", submitForm);
  form.querySelectorAll("input, textarea").forEach((el) => el.addEventListener("blur", () => validateField(el)));
  $("#import-form").addEventListener("submit", submitImport);
  loadTickets();
}

init();
