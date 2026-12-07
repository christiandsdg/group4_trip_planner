# Trip Planner frontend

HTML, CSS and plain JavaScript frontend connected to the FastAPI backend.
No Node.js installation or frontend build step is required.

## Requirements

- Python and uv installed.
- Docker Desktop running.
- Project dependencies installed with `uv sync`.

Run all commands below from the repository root, not the frontend folder.

## 1. Configure the environment

If you don't already have a `.env` file, copy the example:

```bash
cp -n .env.example .env
```

Check its database settings against the project setup instructions.
Do not commit `.env`.

## 2. Start the database and API

In one terminal:

```bash
docker compose up -d db
uv run --env-file .env fastapi dev src/group4_trip_planner/main.py
```

Keep this terminal running.

API documentation: http://127.0.0.1:8000/docs

## 3. Start the frontend

In a second terminal:

```bash
uv run python -m http.server 5500 --directory frontend
```

Keep this terminal running.

Open http://localhost:5500 in your browser.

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

## Local connection settings

`app.js` uses `http://127.0.0.1:8000` as the API address.

The API's CORS configuration allows:
- `http://localhost:5500`
- `http://127.0.0.1:5500`

Serve the frontend through the command above rather than opening
`index.html` directly.

These addresses are for local development. Deployment requires
coordinating the API address and allowed origins with the team.

## Troubleshooting

If data does not load:
- Confirm Docker Desktop and the database are running.
- Confirm the API terminal shows "Application startup complete".
- Check that http://127.0.0.1:8000/docs opens.
- Confirm the frontend is running on port 5500.
- Check the browser console for request errors.

## Stopping the application

Press Ctrl+C in each server terminal to stop the frontend and API.

To stop the database without removing its data:

```bash
docker compose stop db
```