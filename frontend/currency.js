const API_URL = "/api/currency";

const convertForm = document.getElementById("convert-form");
const rateForm = document.getElementById("rate-form");
const convertMessage = document.getElementById("convert-message");
const rateMessage = document.getElementById("rate-message");
const ratesMessage = document.getElementById("rates-message");
const ratesList = document.getElementById("rates-list");
const rateButton = document.getElementById("rate-button");

let editingRateId = null;

// Send requests to the backend
async function request(path, options = {}) {
    const response = await fetch(`${API_URL}${path}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
        },
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(
            typeof error.detail === "string"
                ? error.detail
                : "Please check your input."
        );
    }

    if (response.status === 204) {
        return null;
    }

    return response.json();
}

// Convert an amount using a saved exchange rate
convertForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const data = {
        amount: document.getElementById("convert-amount").value,
        from_currency: document.getElementById("convert-from").value.toUpperCase(),
        to_currency: document.getElementById("convert-to").value.toUpperCase(),
    };

    try {
        const result = await request("/convert", {
            method: "POST",
            body: JSON.stringify(data),
        });

        convertMessage.textContent =
            `${result.amount} ${result.from_currency} = ` +
            `${result.converted_amount} ${result.to_currency}`;
    } catch (error) {
        convertMessage.textContent = error.message;
    }
});

// Create or update an exchange rate
rateForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const data = {
        from_currency: document.getElementById("rate-from").value.toUpperCase(),
        to_currency: document.getElementById("rate-to").value.toUpperCase(),
        rate: document.getElementById("exchange-rate").value,
    };

    try {
        const isEditing = editingRateId !== null;

        await request(isEditing ? `/${editingRateId}` : "/", {
            method: isEditing ? "PUT" : "POST",
            body: JSON.stringify(data),
        });

        rateMessage.textContent = isEditing
            ? "Exchange rate updated."
            : "Exchange rate saved.";

        rateForm.reset();
        editingRateId = null;
        rateButton.textContent = "Save rate";

        await loadRates();
    } catch (error) {
        rateMessage.textContent = error.message;
    }
});

// Display all saved exchange rates
async function loadRates() {
    try {
        const rates = await request("/");
        ratesList.replaceChildren();

        ratesMessage.textContent = rates.length
            ? ""
            : "No exchange rates saved yet.";

        for (const rate of rates) {
            const item = document.createElement("div");

            const description = document.createElement("p");
            description.textContent =
                `1 ${rate.from_currency} = ${rate.rate} ${rate.to_currency}`;

            const editButton = document.createElement("button");
            editButton.textContent = "Edit";
            editButton.addEventListener("click", () => editRate(rate));

            const deleteButton = document.createElement("button");
            deleteButton.textContent = "Delete";
            deleteButton.addEventListener("click", () => deleteRate(rate.id));

            item.append(description, editButton, " ", deleteButton);
            ratesList.appendChild(item);
        }
    } catch (error) {
        ratesMessage.textContent = error.message;
    }
}

// Fill the form with an existing exchange rate
function editRate(rate) {
    editingRateId = rate.id;

    document.getElementById("rate-from").value = rate.from_currency;
    document.getElementById("rate-to").value = rate.to_currency;
    document.getElementById("exchange-rate").value = rate.rate;

    rateButton.textContent = "Update rate";
    rateMessage.textContent = "Editing exchange rate.";
}

// Delete a saved exchange rate
async function deleteRate(id) {
    if (!confirm("Delete this exchange rate?")) {
        return;
    }

    try {
        await request(`/${id}`, {
            method: "DELETE",
        });

        if (editingRateId === id) {
            editingRateId = null;
            rateForm.reset();
            rateButton.textContent = "Save rate";
        }

        rateMessage.textContent = "Exchange rate deleted.";
        await loadRates();
    } catch (error) {
        rateMessage.textContent = error.message;
    }
}

loadRates();