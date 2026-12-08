# Trip Planner frontend

HTML, CSS and plain JavaScript frontend connected to the FastAPI backend.
No Node.js installation or frontend build step is required.

## Requirements

- Docker Desktop installed and running.

Run commands from the repository root, not the frontend folder.

## 1. Configure the environment

If you don't already have a `.env` file:

```bash
cp -n .env.example .env
```

Check its database settings against the project setup instructions.
Do not commit `.env`.

## 2. Start the application

```bash
docker compose up --build
```

Keep this terminal running.

Open http://localhost:8000 in your browser.
API documentation: http://localhost:8000/docs

Docker starts the database and FastAPI, which also serves the frontend.

## Features

### Trips

- Create, list and edit trips.
- Validate required fields and date order.
- View trip duration and departure countdown.
- View travelers and add existing travelers to a trip.
- Show a warning for duplicate traveler membership.

### Dashboard

- Select a trip and view its summary and travelers.
- View bookings and total booking cost.
- View budget limits, bookings, expenses and remaining budget.
- View expense balances and suggested settlement payments.

Settlement payments split expenses only; bookings are excluded.
Budget remaining subtracts both bookings and expenses.

Traveler creation and booking, budget and expense entry are not
included in this frontend yet. Use the API documentation or the
team's corresponding module interfaces.

## Files

- `index.html`: page structure and forms.
- `styles.css`: styling and responsive layout.
- `app.js`: navigation, API requests and display logic.

## Connection settings

FastAPI serves the frontend and API from the same address.
`app.js` uses `const API_URL = "";` so requests use relative `/api/` URLs.

No separate frontend server or CORS configuration is needed.
Open the application through http://localhost:8000, not index.html directly.

## Troubleshooting

If data does not load:
- Confirm Docker Desktop and the database are running.
- Confirm the API terminal shows "Application startup complete".
- Check that http://127.0.0.1:8000/docs opens.
- Confirm you opened http://localhost:8000.
- Check the browser console for request errors.

## Stopping the application

Press Ctrl+C in the terminal running Docker Compose.

To stop any remaining containers without deleting database data:

```bash
docker compose stop
```