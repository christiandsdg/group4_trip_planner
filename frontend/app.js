const API_URL = "";

const tripsList = document.getElementById("trips-list");
const tripsMessage = document.getElementById("trips-message");
const refreshButton = document.getElementById("refresh-trips");

async function loadTrips() {
  refreshButton.disabled = true;
  tripsMessage.textContent = "Loading trips...";
  tripsList.replaceChildren();

  try {
    const response = await fetch(`${API_URL}/api/trips/`);

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const trips = await response.json();

    tripsMessage.textContent = trips.length
      ? ""
      : "No trips yet. Create your first trip!";

     for (const trip of trips) {
      const card = document.createElement("article");
      card.className = "trip-card";

      const title = document.createElement("h3");
      title.textContent = trip.name;

      const destination = document.createElement("p");
      destination.textContent = trip.destination;

      const dates = document.createElement("p");
      dates.textContent = `${trip.start_date} → ${trip.end_date}`;

      const detailsButton = document.createElement("button");
      detailsButton.type = "button";
      detailsButton.textContent = "View details";
      detailsButton.addEventListener("click", () => showTripDetails(trip));

      const deleteButton = document.createElement("button");
      deleteButton.type = "button";
      deleteButton.textContent = "Delete";
      deleteButton.addEventListener("click", () =>
        deleteTrip(trip, deleteButton)
      );

      card.append(title, destination, dates, detailsButton, deleteButton);
      tripsList.append(card);
    }
  } catch (error) {
    tripsMessage.textContent =
      "Could not load trips. Check that the API is running.";
    console.error(error);
  } finally {
    refreshButton.disabled = false;
  }
}

refreshButton.addEventListener("click", loadTrips);
loadTrips();

const createForm = document.getElementById("create-trip-form");
const formMessage = document.getElementById("form-message");
const createButton = createForm.querySelector('button[type="submit"]');

createButton.disabled = false;
formMessage.textContent = "";

createForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const fields = new FormData(createForm);
  const trip = {
    name: fields.get("name").trim(),
    destination: fields.get("destination").trim(),
    start_date: fields.get("start_date"),
    end_date: fields.get("end_date"),
  };

  if (!trip.name || !trip.destination) {
    formMessage.textContent = "Enter a trip name and destination.";
    return;
  }

  if (trip.end_date < trip.start_date) {
    formMessage.textContent = "End date must be on or after start date.";
    return;
  }

  createButton.disabled = true;
  formMessage.textContent = "Creating trip...";

  try {
    const response = await fetch(`${API_URL}/api/trips/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(trip),
    });

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    createForm.reset();
    formMessage.textContent = "Trip created!";
    await loadTrips();
  } catch (error) {
    formMessage.textContent =
      "Could not confirm creation. Refresh trips before trying again.";
    console.error(error);
  } finally {
    createButton.disabled = false;
  }
});

let detailsRequest = 0;
let selectedTrip = null;
let savingTrip = false;

async function showTripDetails(trip) {
      if (savingTrip) return;

  selectedTrip = trip;
  loadTravelerOptions();
  document.getElementById("edit-name").value = trip.name;
  document.getElementById("edit-destination").value = trip.destination;
  document.getElementById("edit-start").value = trip.start_date;
  document.getElementById("edit-end").value = trip.end_date;
  document.getElementById("edit-message").textContent = "";
  document.querySelector(
    '#edit-trip-form button[type="submit"]'
  ).disabled = false;
  const requestId = ++detailsRequest;
  const details = document.getElementById("trip-details");
  const heading = document.getElementById("trip-details-title");
  const summaryText = document.getElementById("trip-summary");
  const travelersList = document.getElementById("trip-travelers");

  details.hidden = false;
  heading.textContent = trip.name;
  summaryText.textContent = "Loading details...";
  travelersList.replaceChildren();

  try {
    const [summaryResponse, travelersResponse] = await Promise.all([
      fetch(`${API_URL}/api/trips/${trip.id}/summary`),
      fetch(`${API_URL}/api/trips/${trip.id}/travelers`),
    ]);

    if (!summaryResponse.ok || !travelersResponse.ok) {
      throw new Error("Could not load trip details.");
    }

    const summary = await summaryResponse.json();
    const travelers = await travelersResponse.json();

    // Ignore an older response if another trip was selected.
    if (requestId !== detailsRequest) return;

    summaryText.textContent =
      `${summary.length_days} days · ` +
      `${summary.days_until_departure} days until departure`;

    if (travelers.length === 0) {
      const item = document.createElement("li");
      item.textContent = "No travelers added yet.";
      travelersList.append(item);
    }

    for (const traveler of travelers) {
      const item = document.createElement("li");
      item.textContent = `${traveler.name} (${traveler.email})`;
      travelersList.append(item);
    }
  } catch (error) {
    if (requestId !== detailsRequest) return;
    summaryText.textContent = "Could not load details. Try again.";
    console.error(error);
  }
}
const editForm = document.getElementById("edit-trip-form");
const editMessage = document.getElementById("edit-message");
const saveButton = editForm.querySelector('button[type="submit"]');

editForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (!selectedTrip || savingTrip) return;

  const tripId = selectedTrip.id;
  const changes = {
    name: document.getElementById("edit-name").value.trim(),
    destination: document.getElementById("edit-destination").value.trim(),
    start_date: document.getElementById("edit-start").value,
    end_date: document.getElementById("edit-end").value,
  };

  if (!changes.name || !changes.destination) {
    editMessage.textContent = "Enter a trip name and destination.";
    return;
  }

  if (changes.end_date < changes.start_date) {
    editMessage.textContent = "End date must be on or after start date.";
    return;
  }

  savingTrip = true;
  saveButton.disabled = true;
  editMessage.textContent = "Saving changes...";

  // Prevent an earlier details request from updating this view.
  detailsRequest++;

  try {
    const response = await fetch(`${API_URL}/api/trips/${tripId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(changes),
    });

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const updatedTrip = await response.json();

    await loadTrips();
    savingTrip = false;
    await showTripDetails(updatedTrip);
    editMessage.textContent = "Changes saved!";
  } catch (error) {
    editMessage.textContent =
      "Could not confirm the update. Refresh trips and check before retrying.";
    console.error(error);
  } finally {
    savingTrip = false;
    saveButton.disabled = false;
  }
});
let travelerOptionsRequest = 0;

async function loadTravelerOptions() {
  const requestId = ++travelerOptionsRequest;
  const select = document.getElementById("traveler-select");
  const button = document.querySelector(
    '#add-traveler-form button[type="submit"]'
  );
  const message = document.getElementById("traveler-message");

  select.disabled = true;
  button.disabled = true;
  select.replaceChildren(new Option("Select a traveler", ""));
  message.textContent = "Loading travelers...";

  try {
    const response = await fetch(`${API_URL}/api/travelers/`);

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const travelers = await response.json();

    if (requestId !== travelerOptionsRequest) return;

    for (const traveler of travelers) {
      select.add(
        new Option(
          `${traveler.name} (${traveler.email})`,
          String(traveler.id)
        )
      );
    }

    select.disabled = travelers.length === 0;
    message.textContent = travelers.length
      ? ""
      : "No travelers exist yet.";
  } catch (error) {
    if (requestId !== travelerOptionsRequest) return;
    message.textContent = "Could not load travelers. Open the trip again to retry.";
    console.error(error);
  }
}
const travelerForm = document.getElementById("add-traveler-form");
const travelerSelect = document.getElementById("traveler-select");
const addTravelerButton = travelerForm.querySelector('button[type="submit"]');
const travelerMessage = document.getElementById("traveler-message");

let addingTraveler = false;

travelerSelect.addEventListener("change", () => {
  addTravelerButton.disabled = addingTraveler || !travelerSelect.value;
});

travelerForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (!selectedTrip || !travelerSelect.value || addingTraveler) return;

  const tripId = selectedTrip.id;
  const viewId = detailsRequest;
  const travelerId = Number(travelerSelect.value);
  const isCurrentView = () =>
    selectedTrip?.id === tripId && detailsRequest === viewId;

  addingTraveler = true;
  addTravelerButton.disabled = true;
  travelerMessage.textContent = "Adding traveler...";

  try {
    const response = await fetch(
      `${API_URL}/api/trips/${tripId}/travelers`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ traveler_id: travelerId }),
      }
    );

    if (response.status === 409) {
      if (isCurrentView()) {
        travelerMessage.textContent = "This traveler is already on the trip.";
      }
      return;
    }

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    // Reload the traveler list without resetting the edit form.
    const membersResponse = await fetch(
      `${API_URL}/api/trips/${tripId}/travelers`
    );

    if (!membersResponse.ok) {
      throw new Error("Could not refresh travelers.");
    }

    const members = await membersResponse.json();

    if (!isCurrentView()) return;

    const list = document.getElementById("trip-travelers");
    list.replaceChildren();

    for (const member of members) {
      const item = document.createElement("li");
      item.textContent = `${member.name} (${member.email})`;
      list.append(item);
    }

    travelerMessage.textContent = "Traveler added!";
  } catch (error) {
    if (isCurrentView()) {
      travelerMessage.textContent =
        "Could not confirm the result. Reopen trip details before retrying.";
    }
    console.error(error);
  } finally {
    addingTraveler = false;
    addTravelerButton.disabled =
      travelerSelect.disabled || !travelerSelect.value;
  }
});
const tripsPage = document.getElementById("trips-page");
const dashboardPage = document.getElementById("dashboard-page");
const tripsTab = document.getElementById("show-trips");
const dashboardTab = document.getElementById("show-dashboard");

function switchPage(page) {
  const isDashboard = page === "dashboard";

  tripsPage.hidden = isDashboard;
  dashboardPage.hidden = !isDashboard;

  tripsTab.setAttribute("aria-pressed", String(!isDashboard));
  dashboardTab.setAttribute("aria-pressed", String(isDashboard));
}

tripsTab.addEventListener("click", () => switchPage("trips"));
dashboardTab.addEventListener("click", () => {
  switchPage("dashboard");
  loadDashboardTrips();
});
let dashboardTripsRequest = 0;

async function loadDashboardTrips() {
  const requestId = ++dashboardTripsRequest;
  const select = document.getElementById("dashboard-trip");
  const message = document.getElementById("dashboard-message");
  const content = document.getElementById("dashboard-content");

  select.disabled = true;
  select.replaceChildren(new Option("Select a trip", ""));
  content.replaceChildren();
  message.textContent = "Loading trips...";

  try {
    const response = await fetch(`${API_URL}/api/trips/`);

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const trips = await response.json();

    if (requestId !== dashboardTripsRequest) return;

        for (const trip of trips) {
      const card = document.createElement("article");
      card.className = "trip-card";

      const title = document.createElement("h3");
      title.textContent = trip.name;

      const destination = document.createElement("p");
      destination.textContent = trip.destination;

      const dates = document.createElement("p");
      dates.textContent = `${trip.start_date} → ${trip.end_date}`;

      const detailsButton = document.createElement("button");
      detailsButton.type = "button";
      detailsButton.textContent = "View details";
      detailsButton.addEventListener("click", () => showTripDetails(trip));

      const deleteButton = document.createElement("button");
      deleteButton.type = "button";
      deleteButton.textContent = "Delete";
      deleteButton.addEventListener("click", () =>
        deleteTrip(trip, deleteButton)
      );

      card.append(title, destination, dates, detailsButton, deleteButton);
      tripsList.append(card);
    }

    select.disabled = trips.length === 0;
    message.textContent = trips.length
      ? "Select a trip to view its overview."
      : "No trips yet. Create one on the Trips page.";
  } catch (error) {
    if (requestId !== dashboardTripsRequest) return;
    message.textContent =
      "Could not load trips. Click Dashboard to try again.";
    console.error(error);
  }
}
let dashboardOverviewRequest = 0;

document.getElementById("dashboard-trip").addEventListener("change", async (event) => {
  const tripId = event.target.value;
  const requestId = ++dashboardOverviewRequest;
  const tripsVersion = dashboardTripsRequest;
  const message = document.getElementById("dashboard-message");
  const content = document.getElementById("dashboard-content");

  const isCurrent = () =>
    requestId === dashboardOverviewRequest &&
    tripsVersion === dashboardTripsRequest;

  content.replaceChildren();

  if (!tripId) {
    message.textContent = "Select a trip to view its overview.";
    return;
  }

  message.textContent = "Loading overview...";

  try {
    const responses = await Promise.all([
      fetch(`${API_URL}/api/trips/${tripId}`),
      fetch(`${API_URL}/api/trips/${tripId}/summary`),
      fetch(`${API_URL}/api/trips/${tripId}/travelers`),
    ]);

    if (responses.some((response) => !response.ok)) {
      throw new Error("Could not load overview.");
    }

    const [trip, summary, travelers] = await Promise.all(
      responses.map((response) => response.json())
    );

    if (!isCurrent()) return;

    const title = document.createElement("h3");
    title.textContent = trip.name;

    const destination = document.createElement("p");
    destination.textContent =
      `${trip.destination} · ${trip.start_date} → ${trip.end_date}`;

    const duration = document.createElement("p");
    duration.textContent =
      `${summary.length_days} days · ` +
      `${summary.days_until_departure} days until departure`;

    const heading = document.createElement("h4");
    heading.textContent = `Travelers (${travelers.length})`;

    const list = document.createElement("ul");

    for (const traveler of travelers) {
      const item = document.createElement("li");
      item.textContent = `${traveler.name} (${traveler.email})`;
      list.append(item);
    }

    if (travelers.length === 0) {
      const item = document.createElement("li");
      item.textContent = "No travelers added yet.";
      list.append(item);
    }

    content.append(title, destination, duration, heading, list);
    const bookingsSection = document.createElement("div");
content.append(bookingsSection);
loadDashboardBookings(trip.id, bookingsSection);
const budgetSection = document.createElement("div");
content.append(budgetSection);
loadDashboardBudget(trip.id, budgetSection);
const expensesSection = document.createElement("div");
content.append(expensesSection);
loadDashboardExpenses(trip.id, expensesSection);
    message.textContent = "";
  } catch (error) {
    if (!isCurrent()) return;
    message.textContent =
      "Could not load the overview. Select another trip and try again.";
    console.error(error);
  }
});
async function loadDashboardBookings(tripId, container) {
  container.textContent = "Loading bookings...";

  try {
    const response = await fetch(`${API_URL}/api/bookings/`);

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const allBookings = await response.json();
    const bookings = allBookings.filter(
      (booking) => booking.trip_id === tripId
    );

    const heading = document.createElement("h4");
    heading.textContent = `Bookings (${bookings.length})`;

    const list = document.createElement("ul");
    let totalCents = 0;

    for (const booking of bookings) {
      // Convert decimal amounts to whole cents before adding.
      const cents = Math.round(Number(booking.cost) * 100);
      totalCents += cents;

      const item = document.createElement("li");
      item.textContent =
        `${booking.type}: ${booking.description} — ` +
        `€${(cents / 100).toFixed(2)}`;
      list.append(item);
    }

    const total = document.createElement("p");
    total.textContent =
      `Total booking cost: €${(totalCents / 100).toFixed(2)}`;

    container.replaceChildren(heading, total);

    if (bookings.length === 0) {
      const empty = document.createElement("p");
      empty.textContent = "No bookings for this trip yet.";
      container.append(empty);
    } else {
      container.append(list);
    }
  } catch (error) {
    container.textContent = "Could not load bookings. Select the trip again to retry.";
    console.error(error);
  }
}
async function loadDashboardBudget(tripId, container) {
  container.textContent = "Loading budget...";

  try {
    const response = await fetch(`${API_URL}/api/budgets/`);

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const allBudgets = await response.json();
    const budgets = allBudgets.filter(
      (budget) => budget.trip_id === tripId
    );

    const heading = document.createElement("h4");
    heading.textContent = "Budget";
    container.replaceChildren(heading);

    if (budgets.length === 0) {
      const empty = document.createElement("p");
      empty.textContent = "No budget set for this trip yet.";
      container.append(empty);
      return;
    }

    // The API allows multiple budgets, so display each separately.
    for (const budget of budgets) {
      const summaryResponse = await fetch(
        `${API_URL}/api/budgets/${budget.id}/summary`
      );

      if (!summaryResponse.ok) {
        throw new Error("Could not load budget summary.");
      }

      const summary = await summaryResponse.json();
      const card = document.createElement("article");
      card.className = "trip-card";

      const title = document.createElement("h4");
      title.textContent = `Budget #${budget.id}`;
      card.append(title);

      const amounts = [
        ["Budget limit", summary.limit_amount],
        ["Bookings", summary.bookings_total],
        ["Expenses", summary.expenses_total],
        ["Remaining", summary.left],
      ];

      for (const [label, amount] of amounts) {
        const line = document.createElement("p");
        line.textContent = `${label}: €${Number(amount).toFixed(2)}`;
        card.append(line);
      }

      const status = document.createElement("p");
      status.textContent = summary.over_budget
        ? "Over budget"
        : "Within budget";

      card.append(status);
      container.append(card);
    }
  } catch (error) {
    container.textContent =
      "Could not load the budget. Select the trip again to retry.";
    console.error(error);
  }
}
async function loadDashboardExpenses(tripId, container) {
  container.textContent = "Loading expense balances...";

  try {
    const response = await fetch(
      `${API_URL}/api/expenses/balances?trip_id=${tripId}`
    );

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const summary = await response.json();
    const money = (amount) => `€${Number(amount).toFixed(2)}`;

    const heading = document.createElement("h4");
    heading.textContent = "Expenses and settle-up";

    const total = document.createElement("p");
    total.textContent =
      `Total expenses: ${money(summary.total_spent)} (excludes bookings)`;

    const balancesList = document.createElement("ul");
    const names = new Map();

    for (const balance of summary.balances) {
      names.set(balance.traveler_id, balance.name);

      const item = document.createElement("li");
      item.textContent =
        `${balance.name}: paid ${money(balance.paid)} · ` +
        `Equal share ${money(balance.share)}`;
      balancesList.append(item);
    }

    const paymentsHeading = document.createElement("h4");
    paymentsHeading.textContent = "Suggested payments";

    const paymentsList = document.createElement("ul");

    for (const payment of summary.payments) {
      const from = names.get(payment.from_traveler_id)
        ?? `Traveler #${payment.from_traveler_id}`;
      const to = names.get(payment.to_traveler_id)
        ?? `Traveler #${payment.to_traveler_id}`;

      const item = document.createElement("li");
      item.textContent = `${from} pays ${to} ${money(payment.amount)}`;
      paymentsList.append(item);
    }

    if (summary.payments.length === 0) {
      const item = document.createElement("li");
      item.textContent = "No payments needed.";
      paymentsList.append(item);
    }

    container.replaceChildren(
      heading,
      total,
      balancesList,
      paymentsHeading,
      paymentsList
    );
  } catch (error) {
    container.textContent =
      "Could not load expense balances. Select the trip again to retry.";
    console.error(error);
  }
}
async function deleteTrip(trip, button) {
  if (savingTrip || addingTraveler) {
    tripsMessage.textContent = "Wait for the current change to finish.";
    return;
  }

  if (!window.confirm(`Delete "${trip.name}"? This cannot be undone.`)) {
    return;
  }

  savingTrip = true;
  button.disabled = true;
  travelerForm.inert = true;
  tripsMessage.textContent = "Deleting trip...";

  try {
    const response = await fetch(`${API_URL}/api/trips/${trip.id}`, {
      method: "DELETE",
    });

    if (!response.ok && response.status !== 404) {
      const body = await response.json().catch(() => null);
      const fallback = response.status === 409
        ? "This trip still has bookings, budgets or expenses. Remove those first."
        : `Could not delete the trip (${response.status}).`;

      tripsMessage.textContent =
        typeof body?.detail === "string" ? body.detail : fallback;
      return;
    }

    // Clear details and ignore pending responses for the deleted trip.
    if (selectedTrip?.id === trip.id) {
      detailsRequest++;
      travelerOptionsRequest++;
      selectedTrip = null;
      document.getElementById("trip-details").hidden = true;
      editForm.reset();
    }

    await Promise.all([loadTrips(), loadDashboardTrips()]);

    tripsMessage.textContent = response.status === 404
      ? "This trip was already removed. The list has been refreshed."
      : "Trip deleted.";
  } catch (error) {
    tripsMessage.textContent =
      "Could not confirm deletion. Refresh trips before trying again.";
    console.error(error);
  } finally {
    savingTrip = false;
    button.disabled = false;
    travelerForm.inert = false;
  }
}