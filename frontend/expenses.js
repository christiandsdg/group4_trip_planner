const API_URL = "";

const tripSelect = document.getElementById("trip-select");
const tripMessage = document.getElementById("trip-message");
const form = document.getElementById("expense-form");
const paidBySelect = document.getElementById("paid-by");
const saveButton = document.getElementById("save-button");
const cancelEditButton = document.getElementById("cancel-edit");
const formMessage = document.getElementById("form-message");
const expensesList = document.getElementById("expenses-list");
const expensesMessage = document.getElementById("expenses-message");
const totalSpent = document.getElementById("total-spent");
const balancesList = document.getElementById("balances-list");
const paymentsList = document.getElementById("payments-list");
const aiButton = document.getElementById("ai-button");
const aiSummary = document.getElementById("ai-summary");

// Traveler names on the selected trip, by id: { 1: "Ana", 2: "Ben" }
let travelerNames = {};
// The expense being edited (its id and its trip), or null when adding a new one
let editingId = null;
let editingTripId = null;
// Counts trip loads. Every answer from the API is only shown if it belongs to
// the latest load, so a slow answer for an old trip never ends up on screen.
let currentLoad = 0;

// Calls the API. Returns the JSON answer, or throws an Error with the
// API's own message (FastAPI puts it in "detail").
async function api(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);
  if (response.status === 204) {
    return null;
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    let message = `The server answered ${response.status}.`;
    if (body && typeof body.detail === "string") {
      message = body.detail;
    } else if (body && Array.isArray(body.detail)) {
      // 422 validation errors: a list of problems, one per field
      message = body.detail.map((problem) => problem.msg).join(" ");
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return body;
}

function nameOf(travelerId) {
  return travelerNames[travelerId] ?? `Traveler #${travelerId}`;
}

// Turns the form and the AI button off while a trip is loading, and back on after
function setControlsEnabled(enabled) {
  for (const field of form.elements) {
    field.disabled = !enabled;
  }
  aiButton.disabled = !enabled;
}

function listItem(text) {
  const item = document.createElement("li");
  item.textContent = text;
  return item;
}

// ---------- Trips ----------

async function loadTrips() {
  tripMessage.textContent = "Loading trips...";
  try {
    const trips = await api("/api/trips/");
    tripSelect.replaceChildren();
    for (const trip of trips) {
      const option = document.createElement("option");
      option.value = trip.id;
      option.textContent = `${trip.name} (${trip.destination})`;
      tripSelect.append(option);
    }
    if (trips.length === 0) {
      tripMessage.textContent = "No trips yet. Create one on the Trips page first.";
      return;
    }
    tripMessage.textContent = "";
    await loadTrip();
  } catch (error) {
    tripMessage.textContent = `Could not load trips: ${error.message}`;
  }
}

// Everything on the page for the selected trip. The old trip's data is cleared
// right away, and nothing can be edited or saved until the new trip has loaded.
async function loadTrip() {
  const load = ++currentLoad;
  resetForm();
  setControlsEnabled(false);
  aiSummary.textContent = "";
  expensesList.replaceChildren();
  balancesList.replaceChildren();
  paymentsList.replaceChildren();
  totalSpent.textContent = "";

  await loadTravelers(load);
  if (load !== currentLoad) return; // a newer trip was selected meanwhile
  await Promise.all([loadExpenses(load), loadBalances(load)]);
  if (load === currentLoad) {
    setControlsEnabled(true);
  }
}

async function loadTravelers(load) {
  const tripId = tripSelect.value;
  try {
    const travelers = await api(`/api/trips/${tripId}/travelers`);
    if (load !== currentLoad) return; // a newer trip was selected meanwhile
    travelerNames = {};
    paidBySelect.replaceChildren();
    for (const traveler of travelers) {
      travelerNames[traveler.id] = traveler.name;
      const option = document.createElement("option");
      option.value = traveler.id;
      option.textContent = traveler.name;
      paidBySelect.append(option);
    }
    formMessage.textContent = travelers.length
      ? ""
      : "This trip has no travelers yet. Add them on the Trips page first.";
  } catch (error) {
    if (load !== currentLoad) return;
    formMessage.textContent = `Could not load travelers: ${error.message}`;
  }
}

// ---------- Expenses: list, edit, delete ----------

async function loadExpenses(load) {
  if (load !== currentLoad) return;
  const tripId = Number(tripSelect.value);
  expensesMessage.textContent = "Loading expenses...";
  try {
    const allExpenses = await api("/api/expenses/");
    if (load !== currentLoad) return;
    expensesList.replaceChildren();
    const expenses = allExpenses.filter((expense) => expense.trip_id === tripId);
    expensesMessage.textContent = expenses.length ? "" : "No expenses for this trip yet.";
    for (const expense of expenses) {
      expensesList.append(expenseCard(expense));
    }
  } catch (error) {
    if (load !== currentLoad) return;
    expensesMessage.textContent = `Could not load expenses: ${error.message}`;
  }
}

function expenseCard(expense) {
  const card = document.createElement("article");
  card.className = "trip-card";

  const title = document.createElement("h3");
  title.textContent = `${expense.description}: ${expense.amount} EUR`;

  const details = document.createElement("p");
  details.textContent = `Paid by ${nameOf(expense.paid_by_traveler_id)} on ${expense.expense_date}`;

  const editButton = document.createElement("button");
  editButton.type = "button";
  editButton.textContent = "Edit";
  editButton.addEventListener("click", () => startEditing(expense));

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.textContent = "Delete";
  deleteButton.addEventListener("click", () => deleteExpense(expense));

  card.append(title, details, editButton, deleteButton);
  return card;
}

function startEditing(expense) {
  editingId = expense.id;
  editingTripId = expense.trip_id;
  paidBySelect.value = expense.paid_by_traveler_id;
  form.elements.description.value = expense.description;
  form.elements.amount.value = expense.amount;
  form.elements.expense_date.value = expense.expense_date;
  saveButton.textContent = "Save changes";
  cancelEditButton.hidden = false;
  formMessage.textContent = `Editing "${expense.description}".`;
}

function resetForm() {
  editingId = null;
  editingTripId = null;
  form.reset();
  saveButton.textContent = "Add expense";
  cancelEditButton.hidden = true;
}

async function deleteExpense(expense) {
  if (!window.confirm(`Delete "${expense.description}"?`)) {
    return;
  }
  try {
    await api(`/api/expenses/${expense.id}`, { method: "DELETE" });
    if (editingId === expense.id) {
      resetForm();
    }
    await Promise.all([loadExpenses(currentLoad), loadBalances(currentLoad)]);
  } catch (error) {
    expensesMessage.textContent = `Could not delete: ${error.message}`;
  }
}

// ---------- Expenses: add or save changes ----------

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const fields = new FormData(form);
  const editing = editingId !== null;
  const expense = {
    // An edited expense keeps its own trip; a new one goes to the selected trip
    trip_id: editing ? editingTripId : Number(tripSelect.value),
    paid_by_traveler_id: Number(fields.get("paid_by_traveler_id")),
    description: fields.get("description").trim(),
    amount: fields.get("amount"),
    expense_date: fields.get("expense_date"),
  };

  const path = editing ? `/api/expenses/${editingId}` : "/api/expenses/";
  saveButton.disabled = true;
  try {
    await api(path, {
      method: editing ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(expense),
    });
    resetForm();
    formMessage.textContent = editing ? "Expense updated." : "Expense added.";
    await Promise.all([loadExpenses(currentLoad), loadBalances(currentLoad)]);
  } catch (error) {
    formMessage.textContent = `Could not save: ${error.message}`;
  } finally {
    saveButton.disabled = false;
  }
});

cancelEditButton.addEventListener("click", () => {
  resetForm();
  formMessage.textContent = "";
});

// ---------- Settle-up (the module's calculated result) ----------

async function loadBalances(load) {
  const tripId = tripSelect.value;
  try {
    const result = await api(`/api/expenses/balances?trip_id=${tripId}`);
    if (load !== currentLoad) return;
    balancesList.replaceChildren();
    paymentsList.replaceChildren();
    totalSpent.textContent = `Total spent: ${result.total_spent} EUR`;

    for (const balance of result.balances) {
      const net = Number(balance.net);
      let status = "is even";
      if (net > 0) status = `is owed ${balance.net} EUR`;
      if (net < 0) status = `owes ${balance.net.replace("-", "")} EUR`;
      balancesList.append(
        listItem(`${balance.name}: paid ${balance.paid} EUR, share ${balance.share} EUR, ${status}`),
      );
    }

    if (result.payments.length === 0) {
      paymentsList.append(listItem("Nothing to settle."));
    }
    for (const payment of result.payments) {
      paymentsList.append(
        listItem(`${nameOf(payment.from_traveler_id)} pays ${nameOf(payment.to_traveler_id)} ${payment.amount} EUR`),
      );
    }
  } catch (error) {
    if (load !== currentLoad) return;
    totalSpent.textContent = `Could not load the settle-up: ${error.message}`;
  }
}

// ---------- AI summary ----------

aiButton.addEventListener("click", async () => {
  const load = currentLoad;
  aiButton.disabled = true;
  aiSummary.textContent = "Writing the summary...";
  try {
    const result = await api(`/api/expenses/summary?trip_id=${tripSelect.value}`);
    if (load !== currentLoad) return; // the trip changed while the AI was writing
    aiSummary.textContent = result.summary;
  } catch (error) {
    if (load !== currentLoad) return;
    aiSummary.textContent =
      error.status === 503 ? "AI summary is not configured." : error.message;
  } finally {
    if (load === currentLoad) {
      aiButton.disabled = false;
    }
  }
});

tripSelect.addEventListener("change", loadTrip);
loadTrips();