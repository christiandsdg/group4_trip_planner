const API_URL = "";

const tripSelect = document.getElementById("trip-select");
const summaryBox = document.getElementById("summary");
const form = document.getElementById("booking-form");
const typeSelect = document.getElementById("booking-type");
const descriptionInput = document.getElementById("booking-description");
const costInput = document.getElementById("booking-cost");
const saveButton = document.getElementById("save-button");
const cancelButton = document.getElementById("cancel-button");
const formMessage = document.getElementById("form-message");
const bookingsList = document.getElementById("bookings-list");
const listMessage = document.getElementById("list-message");

// The id of the booking being edited, or null when the form adds a new one.
let editingId = null;

// True while a save or a delete is running: the buttons wait until it is done.
let busy = false;

// Each call to loadBookings() takes a new number. An answer that arrives after a
// newer load has started belongs to an old trip, so it is ignored.
let currentLoad = 0;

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

// "300" becomes "€300.00".
function euros(amount) {
  return `€${Number(amount).toFixed(2)}`;
}

async function loadTrips() {
  try {
    const response = await fetch(`${API_URL}/api/trips/`);
    if (!response.ok) {
      throw new Error(await errorText(response));
    }
    const trips = await response.json();

    tripSelect.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = trips.length
      ? "Select a trip"
      : "No trips yet: create one on the Trips page";
    tripSelect.append(placeholder);

    for (const trip of trips) {
      const option = document.createElement("option");
      option.value = trip.id;
      option.textContent = `${trip.name} (${trip.destination})`;
      tripSelect.append(option);
    }
  } catch (error) {
    listMessage.textContent = "Could not load trips. Check that the API is running.";
    console.error(error);
  }
}

// The bookings and the summary of the trip chosen at the top.
async function loadBookings() {
  const load = ++currentLoad;
  bookingsList.replaceChildren();
  summaryBox.replaceChildren();

  const tripId = tripSelect.value;
  if (tripId === "") {
    listMessage.textContent = "Select a trip to see its bookings.";
    return;
  }

  listMessage.textContent = "Loading bookings...";
  try {
    const response = await fetch(`${API_URL}/api/bookings/?trip_id=${tripId}`);
    if (load !== currentLoad) {
      return;
    }
    if (!response.ok) {
      throw new Error(await errorText(response));
    }
    const bookings = await response.json();
    if (load !== currentLoad) {
      return;
    }

    listMessage.textContent = bookings.length
      ? ""
      : "No bookings for this trip yet. Add the first one!";
    for (const booking of bookings) {
      bookingsList.append(bookingCard(booking));
    }
  } catch (error) {
    if (load === currentLoad) {
      listMessage.textContent =
        "Could not load bookings. Check that the API is running.";
    }
    console.error(error);
    return;
  }

  await loadSummary(tripId, load);
}

// The calculated result: the total booked cost of the trip, and per type.
async function loadSummary(tripId, load) {
  try {
    const response = await fetch(
      `${API_URL}/api/bookings/summary?trip_id=${tripId}`,
    );
    if (load !== currentLoad) {
      return;
    }
    if (!response.ok) {
      throw new Error(await errorText(response));
    }
    const summary = await response.json();
    if (load !== currentLoad) {
      return;
    }

    const total = document.createElement("p");
    total.textContent =
      `Total: ${euros(summary.total_cost)} in ${summary.count} booking(s)`;
    summaryBox.append(total);

    for (const [type, amount] of Object.entries(summary.by_type)) {
      const line = document.createElement("p");
      line.textContent = `${type}: ${euros(amount)}`;
      summaryBox.append(line);
    }
  } catch (error) {
    if (load === currentLoad) {
      summaryBox.textContent = "Could not load the summary.";
    }
    console.error(error);
  }
}

// One card per booking: what it is, what it costs and two buttons.
function bookingCard(booking) {
  const card = document.createElement("article");
  card.className = "trip-card";

  const title = document.createElement("h3");
  title.textContent = booking.description;

  const details = document.createElement("p");
  details.textContent = `${booking.type} · ${euros(booking.cost)}`;

  const editButton = document.createElement("button");
  editButton.type = "button";
  editButton.textContent = "Edit";
  editButton.addEventListener("click", () => startEditing(booking));

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.textContent = "Delete";
  deleteButton.addEventListener("click", () => deleteBooking(booking));

  card.append(title, details, editButton, " ", deleteButton);
  return card;
}

function startEditing(booking) {
  if (busy) {
    return;
  }
  editingId = booking.id;
  typeSelect.value = booking.type;
  descriptionInput.value = booking.description;
  costInput.value = booking.cost;
  saveButton.textContent = "Save changes";
  cancelButton.hidden = false;
  formMessage.textContent = `Editing "${booking.description}".`;
}

function stopEditing() {
  editingId = null;
  form.reset();
  saveButton.textContent = "Add booking";
  cancelButton.hidden = true;
}

async function deleteBooking(booking) {
  if (busy) {
    return;
  }
  if (!confirm(`Delete the booking "${booking.description}"?`)) {
    return;
  }
  busy = true;
  try {
    const response = await fetch(`${API_URL}/api/bookings/${booking.id}`, {
      method: "DELETE",
    });
    if (response.ok) {
      formMessage.textContent = "Booking deleted.";
      if (editingId === booking.id) {
        stopEditing();
      }
      await loadBookings();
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
  if (tripSelect.value === "") {
    formMessage.textContent = "Select a trip first.";
    return;
  }
  busy = true;
  saveButton.disabled = true;

  // The API wants money as a decimal string, like "600.00".
  const data = {
    trip_id: Number(tripSelect.value),
    type: typeSelect.value,
    description: descriptionInput.value.trim(),
    cost: Number(costInput.value).toFixed(2),
  };

  // Add (POST) or update (PUT), depending on the mode of the form.
  const url = editingId === null
    ? `${API_URL}/api/bookings/`
    : `${API_URL}/api/bookings/${editingId}`;
  const method = editingId === null ? "POST" : "PUT";

  try {
    const response = await fetch(url, {
      method: method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (response.ok) {
      formMessage.textContent =
        editingId === null ? "Booking added." : "Booking saved.";
      stopEditing();
      await loadBookings();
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

// Changing the trip shows its bookings; an edit in progress is cancelled.
tripSelect.addEventListener("change", () => {
  stopEditing();
  formMessage.textContent = "";
  loadBookings();
});

async function start() {
  await loadTrips();
  await loadBookings();
}

start();
