// app.js - booking page for Aadukalam Sports Arena
// Uses slotLabel, formatRupees, todayISO, buildQuoteUrl and quoteSummary from quote.js

const byId = (id) => document.getElementById(id);

let selectedHour = null;  // the start hour the user clicked
let slotsRequest = 0;     // number of the newest slots request, so late replies are ignored
let quoteRequest = 0;     // the same for quote requests

// ---------- Talking to the server ----------
// AI-assisted (Claude)
async function api(url, method, body) {
  const options = { method: method || "GET" };
  if (body) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(url, options);
  } catch (networkError) {
    throw new Error("Cannot reach the server. Check your connection and try again.");
  }
  let data = null;
  try {
    data = await response.json();
  } catch (notJson) {
    // handled below: the reply was not JSON
  }
  if (!response.ok || data === null) {
    throw new Error(errorText(data, response.status));
  }
  return data;
}

// AI-assisted (Claude)
function errorText(data, status) {
  if (!data || !data.error) {
    return "Something went wrong on the server (status " + status + "). Please try again.";
  }
  const details = Object.values(data.details || {});
  return details.length ? data.error + ": " + details.join(". ") : data.error;
}

function showMessage(text, isError) {
  byId("message").textContent = text;
  byId("message").classList.toggle("error", Boolean(isError));
}

function showError(error) {
  showMessage(error.message, true);
}

// ---------- Courts and slots ----------
// AI-assisted (Claude)
async function loadCourts() {
  const data = await api("/api/courts");
  for (const court of data.courts) {
    const option = document.createElement("option");
    option.value = court.id;
    option.textContent = court.name + " - " + formatRupees(court.price_per_hour) + " per hour";
    byId("court-select").append(option);
  }
}

// AI-assisted (Claude)
async function loadSlots() {
  const request = ++slotsRequest;
  const box = byId("slots");
  selectedHour = null;
  updateQuote();

  const loading = document.createElement("p");
  loading.textContent = "Loading…";
  box.replaceChildren(loading);

  try {
    const courtId = byId("court-select").value;
    const query = new URLSearchParams({ date: byId("date-input").value });
    const data = await api("/api/courts/" + courtId + "/slots?" + query);
    if (request !== slotsRequest) return;  // the user has already picked another court or date
    box.replaceChildren(...data.slots.map(slotButton));
  } catch (error) {
    if (request !== slotsRequest) return;
    box.replaceChildren();
    showError(error);
  }
}

// AI-assisted (Claude)
function slotButton(slot) {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.hour = slot.hour;
  button.textContent = slotLabel(slot.hour);
  button.className = slot.available ? "available" : "booked";
  button.disabled = !slot.available;
  button.addEventListener("click", () => selectSlot(button, slot.hour));
  return button;
}

// AI-assisted (Claude)
function selectSlot(button, hour) {
  const previous = byId("slots").querySelector(".selected");
  if (previous) previous.classList.remove("selected");
  button.classList.add("selected");
  selectedHour = hour;
  showMessage("");
  updateQuote();
}

// AI-assisted (Claude)
async function updateQuote() {
  const request = ++quoteRequest;
  byId("quote").textContent = "";
  if (selectedHour === null) return;
  const url = buildQuoteUrl(byId("court-select").value, byId("date-input").value,
    selectedHour, byId("hours-select").value);
  try {
    const quote = await api(url);
    if (request === quoteRequest) byId("quote").textContent = quoteSummary(quote);
  } catch (error) {
    if (request === quoteRequest) showError(error);
  }
}

function hoursChanged() {
  showMessage("");
  updateQuote();
}

function courtOrDateChanged() {
  showMessage("");
  loadSlots();
}

// ---------- Booking ----------
// AI-assisted (Claude)
async function bookSlot() {
  if (selectedHour === null) {
    showMessage("Pick a free start time first.", true);
    return;
  }
  const button = byId("book-btn");
  button.disabled = true;  // stops a double click from sending two bookings
  try {
    const booking = await api("/api/bookings", "POST", {
      court_id: Number(byId("court-select").value),
      date: byId("date-input").value,
      start_hour: selectedHour,
      hours: Number(byId("hours-select").value)
    });
    showMessage("Booked! Booking #" + booking.id + " – " + formatRupees(booking.amount));
    await Promise.all([loadSlots(), loadMyBookings()]);
  } catch (error) {
    showError(error);
  } finally {
    button.disabled = false;
  }
}

// AI-assisted (Claude)
async function loadMyBookings() {
  const data = await api("/api/bookings/mine");
  byId("my-bookings").replaceChildren(...data.bookings.map(bookingItem));
  byId("bookings-note").textContent = data.count ? "" : "You have no bookings yet.";
}

// AI-assisted (Claude)
function bookingItem(booking) {
  const item = document.createElement("li");
  item.dataset.id = booking.id;
  const time = slotLabel(booking.start_hour) + " to " + slotLabel(booking.start_hour + booking.hours);
  const parts = [
    ["court", "#" + booking.id + " " + booking.court_name],
    ["date", booking.play_date],
    ["time", time],
    ["amount", formatRupees(booking.amount)],
    ["status " + booking.status, booking.status]
  ];
  for (const [className, text] of parts) {
    const span = document.createElement("span");
    span.className = className;
    span.textContent = text;  // textContent shows any HTML as plain text
    item.append(span);
  }
  if (booking.status === "booked") {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "cancel-btn";
    button.textContent = "Cancel";
    button.addEventListener("click", () => cancelBooking(booking.id, button));
    item.append(button);
  }
  return item;
}

// AI-assisted (Claude)
async function cancelBooking(id, button) {
  button.disabled = true;
  try {
    await api("/api/bookings/" + id + "/cancel", "POST");
    showMessage("Booking #" + id + " cancelled.");
    await Promise.all([loadSlots(), loadMyBookings()]);
  } catch (error) {
    button.disabled = false;
    showError(error);
  }
}

// ---------- Login, register and logout ----------
// AI-assisted (Claude)
function showUser(user) {
  byId("auth-forms").hidden = Boolean(user);
  byId("logout-btn").hidden = !user;
  byId("user-info").textContent = user ? "Logged in as " + user.name : "";
  if (!user) {
    byId("my-bookings").replaceChildren();
    byId("bookings-note").textContent = "Log in to see your bookings.";
  }
}

// AI-assisted (Claude)
async function submitAuth(event, url, body) {
  event.preventDefault();
  const form = event.target;
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    const data = await api(url, "POST", body);
    form.reset();
    showMessage("");
    showUser(data.user);
    await loadMyBookings();
  } catch (error) {
    showError(error);
  } finally {
    button.disabled = false;
  }
}

async function logout() {
  try {
    await api("/api/auth/logout", "POST");
    showUser(null);
    showMessage("Logged out.");
  } catch (error) {
    showError(error);
  }
}

// AI-assisted (Claude)
async function checkLogin() {
  const response = await fetch("/api/auth/me");
  if (response.status === 401) return;  // nobody is logged in yet - not an error
  const data = await response.json();
  showUser(data.user);
  await loadMyBookings();
}

// ---------- Start ----------
// AI-assisted (Claude)
byId("login-form").addEventListener("submit", (event) => submitAuth(event, "/api/auth/login", {
  email: byId("login-email").value,
  password: byId("login-password").value
}));
byId("register-form").addEventListener("submit", (event) => submitAuth(event, "/api/auth/register", {
  name: byId("reg-name").value,
  email: byId("reg-email").value,
  password: byId("reg-password").value
}));
byId("logout-btn").addEventListener("click", logout);
byId("court-select").addEventListener("change", courtOrDateChanged);
byId("date-input").addEventListener("change", courtOrDateChanged);
byId("hours-select").addEventListener("change", hoursChanged);
byId("book-btn").addEventListener("click", bookSlot);

async function start() {
  byId("date-input").value = todayISO();
  showUser(null);
  checkLogin().catch(() => showMessage("Could not check your login. Please reload the page.", true));
  try {
    await loadCourts();
    await loadSlots();
  } catch (error) {
    showError(error);
  }
}

start();
