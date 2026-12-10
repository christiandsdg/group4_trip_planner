const API_URL = "";

const form = document.getElementById("traveler-form");
const nameInput = document.getElementById("traveler-name");
const emailInput = document.getElementById("traveler-email");
const formHeading = document.getElementById("form-heading");
const saveButton = document.getElementById("save-button");
const cancelButton = document.getElementById("cancel-button");
const formMessage = document.getElementById("form-message");
const travelersList = document.getElementById("travelers-list");
const listMessage = document.getElementById("list-message");

// The id of the traveler being edited, or null when the form adds a new one.
let editingId = null;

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

async function loadTravelers() {
  listMessage.textContent = "Loading travelers...";
  travelersList.replaceChildren();

  try {
    const response = await fetch(`${API_URL}/api/travelers/`);
    if (!response.ok) {
      throw new Error(await errorText(response));
    }
    const travelers = await response.json();

    listMessage.textContent = travelers.length
      ? ""
      : "No travelers yet. Add the first one!";

    for (const traveler of travelers) {
      travelersList.append(travelerCard(traveler));
    }
  } catch (error) {
    listMessage.textContent =
      "Could not load travelers. Check that the API is running.";
    console.error(error);
  }
}

// One card per traveler: name, email and three buttons.
function travelerCard(traveler) {
  const card = document.createElement("article");
  card.className = "trip-card";

  const title = document.createElement("h3");
  title.textContent = traveler.name;

  const email = document.createElement("p");
  email.textContent = traveler.email;

  // The calculated result appears here when "Summary" is clicked.
  const summaryText = document.createElement("p");
  summaryText.setAttribute("role", "status");

  const summaryButton = document.createElement("button");
  summaryButton.type = "button";
  summaryButton.textContent = "Summary";
  summaryButton.addEventListener("click", () =>
    showSummary(traveler, summaryText),
  );

  const editButton = document.createElement("button");
  editButton.type = "button";
  editButton.textContent = "Edit";
  editButton.addEventListener("click", () => startEditing(traveler));

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.textContent = "Delete";
  deleteButton.addEventListener("click", () => deleteTraveler(traveler));

  card.append(
    title,
    email,
    summaryText,
    summaryButton,
    " ",
    editButton,
    " ",
    deleteButton,
  );
  return card;
}

// Ask the API for the calculated result and show it inside the card.
async function showSummary(traveler, summaryText) {
  summaryText.textContent = "Loading summary...";
  try {
    const response = await fetch(
      `${API_URL}/api/travelers/${traveler.id}/summary`,
    );
    if (!response.ok) {
      summaryText.textContent = `Could not load the summary: ${await errorText(response)}`;
      return;
    }
    const summary = await response.json();
    summaryText.textContent =
      `Trips: ${summary.trips_count} · Total paid: ${euros(summary.total_paid)}`;
  } catch (error) {
    summaryText.textContent = "Could not reach the API.";
    console.error(error);
  }
}

function startEditing(traveler) {
  if (busy) {
    return;
  }
  editingId = traveler.id;
  nameInput.value = traveler.name;
  emailInput.value = traveler.email;
  formHeading.textContent = "Edit a traveler";
  saveButton.textContent = "Save changes";
  cancelButton.hidden = false;
  formMessage.textContent = `Editing ${traveler.name}.`;
}

function stopEditing() {
  editingId = null;
  form.reset();
  formHeading.textContent = "Add a traveler";
  saveButton.textContent = "Add traveler";
  cancelButton.hidden = true;
}

async function deleteTraveler(traveler) {
  if (busy) {
    return;
  }
  if (!confirm(`Delete ${traveler.name}?`)) {
    return;
  }
  busy = true;
  try {
    const response = await fetch(`${API_URL}/api/travelers/${traveler.id}`, {
      method: "DELETE",
    });
    if (response.ok) {
      formMessage.textContent = "Traveler deleted.";
      if (editingId === traveler.id) {
        stopEditing();
      }
      await loadTravelers();
    } else {
      // For example the 409 "Remove this traveler's expenses and trips first".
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

  const data = {
    name: nameInput.value,
    email: emailInput.value,
  };

  // Create (POST) or update (PUT), depending on the mode of the form.
  const url = editingId === null
    ? `${API_URL}/api/travelers/`
    : `${API_URL}/api/travelers/${editingId}`;
  const method = editingId === null ? "POST" : "PUT";

  try {
    const response = await fetch(url, {
      method: method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (response.ok) {
      formMessage.textContent =
        editingId === null ? "Traveler added." : "Traveler saved.";
      stopEditing();
      await loadTravelers();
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

loadTravelers();
