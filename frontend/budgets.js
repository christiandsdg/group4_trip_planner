const API_URL = "";

const form = document.getElementById("budget-form");
const tripSelect = document.getElementById("budget-trip");
const limitInput = document.getElementById("budget-limit");
const saveButton = document.getElementById("save-button");
const cancelButton = document.getElementById("cancel-button");
const formMessage = document.getElementById("form-message");
const budgetsList = document.getElementById("budgets-list");
const listMessage = document.getElementById("list-message");

// The id of the budget being edited, or null when the form creates a new one.
let editingId = null;

// Trip names by id, so a budget can show "Lisbon" instead of "trip 1".
let tripNames = {};

// True while a save or a delete is running: the buttons wait until it is done.
let busy = false;

// Turn the API's error answer into a sentence for the user.
async function errorText(response) {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body.detail)) {
      return body.detail.map((problem) => problem.msg).join(", ");
    }
  } catch {
    // The answer was not JSON: fall through to the generic message.
  }
  return `Server returned ${response.status}`;
}

// "-50.5" becomes "-€50.50", "300" becomes "€300.00".
function euros(amount) {
  const number = Number(amount);
  const sign = number < 0 ? "-" : "";
  return `${sign}€${Math.abs(number).toFixed(2)}`;
}

async function loadTrips() {
  const response = await fetch(`${API_URL}/api/trips/`);
  if (!response.ok) {
    throw new Error(await errorText(response));
  }
  const trips = await response.json();

  tripNames = {};
  tripSelect.replaceChildren();
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = trips.length
    ? "Select a trip"
    : "No trips yet: create one on the Trips page";
  tripSelect.append(placeholder);

  for (const trip of trips) {
    tripNames[trip.id] = trip.name;
    const option = document.createElement("option");
    option.value = trip.id;
    option.textContent = `${trip.name} (${trip.destination})`;
    tripSelect.append(option);
  }
}

async function loadBudgets() {
  listMessage.textContent = "Loading budgets...";
  budgetsList.replaceChildren();

  try {
    await loadTrips();

    const response = await fetch(`${API_URL}/api/budgets/`);
    if (!response.ok) {
      throw new Error(await errorText(response));
    }
    const budgets = await response.json();

    listMessage.textContent = budgets.length
      ? ""
      : "No budgets yet. Create the first one!";

    for (const budget of budgets) {
      budgetsList.append(await budgetCard(budget));
    }
  } catch (error) {
    listMessage.textContent =
      "Could not load budgets. Check that the API is running.";
    console.error(error);
  }
}

// One card per budget: the trip, the calculated summary and two buttons.
async function budgetCard(budget) {
  const card = document.createElement("article");
  card.className = "trip-card";

  const title = document.createElement("h3");
  title.textContent = tripNames[budget.trip_id] ?? `Trip ${budget.trip_id}`;
  card.append(title);

  // The calculated result: how much of the budget is left.
  const response = await fetch(`${API_URL}/api/budgets/${budget.id}/summary`);
  if (response.ok) {
    const summary = await response.json();
    const lines = [
      ["Budget limit", summary.limit_amount],
      ["Bookings", summary.bookings_total],
      ["Expenses", summary.expenses_total],
      ["Left", summary.left],
    ];
    for (const [label, amount] of lines) {
      const line = document.createElement("p");
      line.textContent = `${label}: ${euros(amount)}`;
      card.append(line);
    }
    const status = document.createElement("p");
    status.textContent = summary.over_budget ? "Over budget!" : "Within budget";
    card.append(status);
  } else {
    const line = document.createElement("p");
    line.textContent = "Could not load the summary.";
    card.append(line);
  }

  const editButton = document.createElement("button");
  editButton.type = "button";
  editButton.textContent = "Edit";
  editButton.addEventListener("click", () => startEditing(budget));

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.textContent = "Delete";
  deleteButton.addEventListener("click", () => deleteBudget(budget));

  card.append(editButton, " ", deleteButton);
  return card;
}

function startEditing(budget) {
  if (busy) {
    return;
  }
  editingId = budget.id;
  tripSelect.value = budget.trip_id;
  limitInput.value = budget.limit_amount;
  saveButton.textContent = "Save changes";
  cancelButton.hidden = false;
  formMessage.textContent = `Editing the budget for ${tripNames[budget.trip_id]}.`;
}

function stopEditing() {
  editingId = null;
  form.reset();
  saveButton.textContent = "Create budget";
  cancelButton.hidden = true;
}

async function deleteBudget(budget) {
  if (busy) {
    return;
  }
  if (!confirm(`Delete the budget for ${tripNames[budget.trip_id]}?`)) {
    return;
  }
  busy = true;
  try {
    const response = await fetch(`${API_URL}/api/budgets/${budget.id}`, {
      method: "DELETE",
    });
    if (response.ok) {
      formMessage.textContent = "Budget deleted.";
      if (editingId === budget.id) {
        stopEditing();
      }
      await loadBudgets();
    } else {
      formMessage.textContent = `Could not delete: ${await errorText(response)}`;
    }
  } catch (error) {
    formMessage.textContent = "Could not reach the API.";
    console.error(error);
  } finally {
    busy = false;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy) {
    return;
  }
  busy = true;
  saveButton.disabled = true;

  // The API wants money as a decimal string, like "1000.00".
  const data = {
    trip_id: Number(tripSelect.value),
    limit_amount: Number(limitInput.value).toFixed(2),
  };

  // Create (POST) or update (PUT), depending on the mode of the form.
  const url = editingId === null
    ? `${API_URL}/api/budgets/`
    : `${API_URL}/api/budgets/${editingId}`;
  const method = editingId === null ? "POST" : "PUT";

  try {
    const response = await fetch(url, {
      method: method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (response.ok) {
      formMessage.textContent =
        editingId === null ? "Budget created." : "Budget saved.";
      stopEditing();
      await loadBudgets();
    } else {
      formMessage.textContent = `Could not save: ${await errorText(response)}`;
    }
  } catch (error) {
    formMessage.textContent = "Could not reach the API.";
    console.error(error);
  } finally {
    busy = false;
    saveButton.disabled = false;
  }
});

cancelButton.addEventListener("click", () => {
  if (busy) {
    return;
  }
  stopEditing();
  formMessage.textContent = "";
});

loadBudgets();
