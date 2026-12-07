const API_URL = "http://127.0.0.1:8000";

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

card.append(title, destination, dates, detailsButton);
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

async function showTripDetails(trip) {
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