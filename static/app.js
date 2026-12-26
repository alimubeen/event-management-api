// Frontend for the Corporate Event Management API
const PAGE_SIZE = 5;
let token = null;      // kept in memory only, so a page refresh logs out
let editingId = null;  // ID of the event being edited
let skip = 0;

const $ = (id) => document.getElementById(id);

// Show a success or error message at the top
function showMessage(text, isError = false) {
  $("message").textContent = text;
  $("message").className = isError ? "error" : "";
}

// Call the API and turn error responses into readable messages
async function api(path, options = {}) {
  const headers = { ...options.headers };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.json) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.json);
  }
  const response = await fetch(path, { ...options, headers });
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((e) => e.msg).join(", ")
      : data.detail;
    throw new Error(`${response.status}: ${detail}`);
  }
  return data;
}

// Run an action and show any error to the user
async function run(action) {
  try {
    await action();
  } catch (error) {
    showMessage(error.message, true);
  }
}

// Create an element using textContent, so user text is never run as HTML
function el(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function button(text, onClick, className = "") {
  const node = el("button", text, className);
  node.type = "button";
  node.addEventListener("click", () => run(onClick));
  return node;
}

async function loadEvents() {
  const params = new URLSearchParams({ skip, limit: PAGE_SIZE });
  for (const [key, value] of new FormData($("search-form"))) {
    if (value) params.set(key, value);
  }
  const events = await api(`/events?${params}`);
  $("events").replaceChildren(...events.map(eventCard));
  if (!events.length) $("events").append(el("p", "No events found."));
  $("prev").disabled = skip === 0;
  $("next").disabled = events.length < PAGE_SIZE;
}

function eventCard(event) {
  const card = el("article", "", "event");
  const attendees = el("div");
  const actions = el("div", "", "actions");
  actions.append(
    button("Register", () => register(event.id, attendees)),
    button("Attendees", () => loadAttendees(event.id, attendees)),
    button("Edit", () => startEdit(event)),
    button("Delete", () => deleteEvent(event.id), "danger"),
  );
  card.append(
    el("h3", event.title),
    el("p", `${event.event_date} | ${event.location} | Capacity: ${event.max_capacity}`),
    el("p", event.description || ""),
    actions,
    attendees,
  );
  return card;
}

async function register(eventId, box) {
  const name = prompt("Employee name:");
  if (!name) return;
  const email = prompt("Employee email:");
  if (!email) return;
  await api(`/events/${eventId}/registrations`, {
    method: "POST",
    json: { employee_name: name, employee_email: email },
  });
  showMessage("Registration successful.");
  await loadAttendees(eventId, box);
}

async function loadAttendees(eventId, box) {
  const list = await api(`/events/${eventId}/registrations`);
  const rows = list.map((item) => {
    const row = el("div", "", "attendee");
    row.append(
      el("span", `${item.employee_name} (${item.employee_email})`),
      button("Cancel", async () => {
        await api(`/registrations/${item.id}`, { method: "DELETE" });
        showMessage("Registration cancelled.");
        await loadAttendees(eventId, box);
      }, "danger"),
    );
    return row;
  });
  box.replaceChildren(...rows);
  if (!rows.length) box.append(el("p", "No registrations yet."));
}

function startEdit(event) {
  editingId = event.id;
  const form = $("event-form");
  for (const name of ["title", "description", "event_date", "location", "max_capacity"]) {
    form.elements[name].value = event[name] ?? "";
  }
  $("form-title").textContent = "Edit event";
  $("cancel-edit").hidden = false;
  form.scrollIntoView();
}

function resetEventForm() {
  editingId = null;
  $("event-form").reset();
  $("form-title").textContent = "Create event";
  $("cancel-edit").hidden = true;
}

async function deleteEvent(eventId) {
  if (!confirm("Delete this event?")) return;
  await api(`/events/${eventId}`, { method: "DELETE" });
  showMessage("Event deleted.");
  await loadEvents();
}

function setLoggedIn(username) {
  if (!username) token = null;
  $("user-status").textContent = username ? `Logged in as ${username}` : "Not logged in";
  $("logout").hidden = !username;
  $("login-card").hidden = Boolean(username);
}

async function login() {
  const form = new FormData($("login-form"));
  const data = await api("/login", { method: "POST", body: new URLSearchParams(form) });
  token = data.access_token;
  setLoggedIn(form.get("username"));
  $("login-form").reset();
  showMessage("Login successful.");
}

$("login-form").addEventListener("submit", (e) => {
  e.preventDefault();
  run(login);
});

$("signup").addEventListener("click", () => run(async () => {
  if (!$("login-form").reportValidity()) return;
  const data = Object.fromEntries(new FormData($("login-form")));
  await api("/register", { method: "POST", json: data });
  await login();
}));

$("logout").addEventListener("click", () => setLoggedIn(null));

$("event-form").addEventListener("submit", (e) => {
  e.preventDefault();
  run(async () => {
    const data = Object.fromEntries(new FormData(e.target));
    data.max_capacity = Number(data.max_capacity);
    await api(editingId ? `/events/${editingId}` : "/events", {
      method: editingId ? "PUT" : "POST",
      json: data,
    });
    showMessage(editingId ? "Event updated." : "Event created.");
    resetEventForm();
    await loadEvents();
  });
});

$("cancel-edit").addEventListener("click", resetEventForm);

$("search-form").addEventListener("submit", (e) => {
  e.preventDefault();
  skip = 0;
  run(loadEvents);
});

$("search-form").addEventListener("reset", () => {
  skip = 0;
  setTimeout(() => run(loadEvents)); // wait until the inputs are cleared
});

$("prev").addEventListener("click", () => {
  skip = Math.max(0, skip - PAGE_SIZE);
  run(loadEvents);
});

$("next").addEventListener("click", () => {
  skip += PAGE_SIZE;
  run(loadEvents);
});

run(loadEvents);