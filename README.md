# Trip Planner

## Concept

Trip Planner is a small web application for planning a group trip and managing its money. A group of friends uses it to record who is going, where and when, what has been booked, and what each person has paid along the way. The app compares the spending with the trip's budget, converts amounts between currencies, and works out who owes whom at the end of the trip.

Every module links its data to a traveler, so travelers are the app's user management: they define who uses the application and which data belongs to whom.

**Tech stack:** one FastAPI application with a router per module, one shared database, an HTML, CSS and JavaScript frontend that calls the API, Docker Compose, GitHub Actions for continuous integration, and a deployment on Azure.

## Architecture

```mermaid
flowchart LR
    browser["Browser<br/>HTML, CSS and JavaScript pages"]

    subgraph azure["Azure (rg-smd-g4, West Europe)"]
        subgraph env["Container Apps environment smd-g4-env"]
            web["trip-planner-web<br/>nginx: pages + reverse proxy"]
            api["trip-planner<br/>FastAPI, one router per module"]
        end
        db[("smd-g4-trip-db<br/>Azure PostgreSQL")]
    end

    subgraph github["GitHub"]
        actions["GitHub Actions<br/>tests, builds both images, deploys"]
        ghcr["ghcr.io<br/>API and web images"]
    end

    openai["OpenAI API<br/>optional AI summary"]

    browser -- "HTTPS: pages and /api/..." --> web
    web -- "/api/... forwarded" --> api
    api -- "SQLAlchemy (SSL)" --> db
    api -. "summary text" .-> openai
    actions -- "pushes images" --> ghcr
    actions -- "az containerapp update" --> azure
    ghcr -- "images pulled" --> env
```

The browser only talks to the website, `trip-planner-web`. That is nginx, which serves the pages from `frontend/` and forwards every request under `/api/` to the API, `trip-planner`. So the pages and the API share one address and need no CORS. The API has one router per module under `/api/<module>`, reads and writes one PostgreSQL database, and calls OpenAI only for the optional AI summary. Locally, `docker compose up` runs the same three pieces: `web` (http://localhost:8080), `api` (http://localhost:8000) and `db`. On every merge into `main`, GitHub Actions runs the tests, builds both images, pushes them to ghcr.io and updates both Container Apps. The details are under [Deployment](#deployment).

## Team

| Member    | GitHub            | Module                | Shared job                 |
|-----------|-------------------|-----------------------|----------------------------|
| Vince     | jvfuentes06       | Travelers             | Database                   |
| Jesus     | jesuslx2          | Trips                 | Frontend shell & dashboard |
| Maria     | mariacarregal     | Bookings              | Documentation & board      |
| Christian | christiandsdg     | Expenses & settle-up  | Cloud deployment           |
| Nargiz    | nargizkudaibergenova   | Currency              | Continuous integration     |
| Ben       | benschwirz        | Budget                | Containers & configuration |

## Modules

Each module has its own package, API router (under /api/<module>) and part of the web frontend, with one main entity stored in the database and one calculated result.

| # | Module | Owner | Route | Main entity                                                                                   | Calculated result |
|---|--------|-------|-------|-----------------------------------------------------------------------------------------------|-------------------|
| 1 | Travelers | Vince | `/api/travelers` | Traveler (name, email)                                                                        | Total paid by each traveler |
| 2 | Trips | Jesus | `/api/trips` | Trip (name, destination, start and end date), plus which travelers are on it                  | Trip length and days until departure |
| 3 | Bookings | Maria | `/api/bookings` | Booking (trip, type, description, cost)                                                       | Total booked cost per trip |
| 4 | Expenses & settle-up | Christian | `/api/expenses` | Expense (trip, paid_by_traveler_id, description, amount, expense_date), split equally between the trip's travelers | Net balance per traveler and who owes whom |
| 5 | Currency | Nargiz | `/api/currency` | Exchange rate (from currency, to currency, rate)                                              | An amount converted to another currency |
| 6 | Budget | Ben | `/api/budgets` | Budget (trip, limit_amount)                                                                   | Budget left = limit − bookings − expenses |

### Cross-module feature

A **trip dashboard** that combines the modules on one page: the trip's travelers, its bookings total, the budget left and who owes whom. It is built on the other modules' endpoints. An optional AI summary (`GET /api/expenses/summary?trip_id=`) describes the trip's spending and settle-up in plain language; our code calculates every number, the AI only writes the text.

## Shared jobs

| Shared job | Responsible for | Member |
|------------|-----------------|--------|
| Database | The shared database setup, the models' common base and the sample data | Vince |
| Frontend shell & dashboard | The common layout, navigation and the dashboard that combines the modules | Jesus |
| Documentation & board | The README, the architecture diagram, and the issues and project board | Maria |
| Cloud deployment | The Azure resources, the deployment and its cost | Christian |
| Continuous integration | The GitHub Actions workflow: Ruff and the tests on every pull request | Nargiz |
| Containers & configuration | The Dockerfile, Docker Compose, settings from environment variables, `.env.example` | Ben |

## Conventions

**Stack:** the tech stack in the Concept section above, built with these tools: Python 3.14 with uv, FastAPI with Pydantic for the request and response models, SQLAlchemy for the database (PostgreSQL, run locally with Docker Compose and on Azure later), plain HTML, CSS and JavaScript for the frontend (no build step), the OpenAI API for the optional AI summary, Ruff for linting and formatting, pytest for tests.

**Package names:** all code lives in `src/group4_trip_planner/`. Each module has its own package with the same files:

```text
src/group4_trip_planner/
├── db.py            # shared: engine, Base, Money type, sessions
├── main.py          # shared: the FastAPI app, includes every module's router
└── <module>/
    ├── __init__.py
    ├── models.py    # the module's table(s)
    └── router.py    # the module's endpoints
```

The module packages are `travelers`, `trips`, `bookings`, `expenses`, `currency` and `budgets`.

**API routes:** each module has its own FastAPI router under `/api/<module>/`, with the route in the Modules table above (for example `/api/budgets/`). `POST /api/<module>/` creates an item, `GET /api/<module>/` lists them. Request and response bodies are JSON.

**Money:** `Decimal` in Python, sent and returned in the API as a decimal string ("12.50"), stored as whole cents (an integer) in the database with the shared `Money` column type from `db.py`. Never a `float`.

**Currency:** all amounts are stored in EUR. An amount entered in another currency is converted to EUR with the Currency module before it is saved. Exchange rates are not money: they are `Decimal` in Python and `Numeric(12, 6)` in the database (six decimal places), not the `Money` type.

**Dates:** `datetime.date` in Python, sent and returned as `YYYY-MM-DD` in the API.

**IDs:** every table has an integer primary key `id`. A link to another table is named `<entity>_id` (for example `trip_id`, `traveler_id`) and is a foreign key.

## Git rules

1. **Nobody pushes to `main`.** It is protected: a change reaches `main` only through a pull request with one approval and, once CI is set up, passing checks.
2. **One branch per task**, created from an up-to-date `main` and named `feature/...`, `fix/...` or `docs/...` (for example `feature/budgets-api`).
3. **Small pull requests**, reviewed and approved by one teammate, merged with a merge commit within a day or two. The description says what changes and links the issue (`Closes #<issue>`).
4. **Bring `main` into your branch often** (`git pull origin main`) and resolve conflicts on your branch, before merging.
5. **Shared files have an owner**, and changes to them go through that person: `db.py` and `main.py` (Vince, Database), configuration and `.env.example` (Ben, Containers & configuration), the CI workflow (Nargiz, Continuous integration).

## Running the API

```bash
cp .env.example .env
docker compose up -d db
uv sync
uv run --env-file .env fastapi dev src/group4_trip_planner/main.py
```
**Docker must be running.** `docker compose up -d db` starts the PostgreSQL database in the background; `docker compose down` stops it.

Open the address the terminal prints (normally http://127.0.0.1:8000). The interactive documentation, where every endpoint can be tried, is at http://127.0.0.1:8000/docs.

**Everything in Docker** (database, API and website together):

```bash
cp .env.example .env
docker compose up --build
```

The website runs at http://localhost:8080 (nginx, which forwards `/api/` to the API) and the API's documentation at http://localhost:8000/docs. Stop it with Ctrl+C and `docker compose down`.

## Running the frontend

The API also serves the frontend, so no second server is needed. Start the API (see above) and open http://localhost:8000. More details in [frontend/README.md](frontend/README.md).

## AI summary (optional)

The AI summary needs an OpenAI key. In your `.env`, fill in:

```
OPENAI_API_KEY=your-key
OPENAI_MODEL=gpt-5-nanogit
```

Without them, everything else works and `GET /api/expenses/summary` answers 503 ("AI summary is not configured"). Never commit `.env`.

## Configuration

The app reads its settings from environment variables. Locally they come from `.env` (copy `.env.example`); in Azure they are set on the Container App, with the passwords and keys stored as **secrets**. Never commit real values.

| Variable | Used by | Required | Example (local) | What it is |
|---|---|---|---|---|
| `DATABASE_URL` | API (`db.py`) | yes | `postgresql+psycopg://trip:trip@localhost:5432/trip_planner` | Where the API's database is. In Azure: the Azure PostgreSQL server, ending in `?sslmode=require`. |
| `POSTGRES_USER` | `compose.yaml` (db) | for Docker Compose | `trip` | User of the local PostgreSQL container. |
| `POSTGRES_PASSWORD` | `compose.yaml` (db) | for Docker Compose | `trip` | Password of the local PostgreSQL container. |
| `POSTGRES_DB` | `compose.yaml` (db) | for Docker Compose | `trip_planner` | Name of the local database. |
| `OPENAI_API_KEY` | API (`ai.py`) | no | *(empty)* | Key for the AI summary. Without it, `GET /api/expenses/summary` answers 503. |
| `OPENAI_MODEL` | API (`ai.py`) | no | `gpt-5-nano` | Model used for the AI summary. |
| `API_ADDRESS` | web (nginx) | yes, set in `compose.yaml` | `http://api:8000` | Where nginx forwards `/api/` requests. In Azure: the API Container App's https address. |

With `docker compose up`, Compose builds `DATABASE_URL` itself from the three `POSTGRES_*` values, so the API container always talks to the `db` container.


## Deployment

The product runs on Azure, in the resource group `rg-smd-g4` (West Europe):

- **Frontend:** https://trip-planner-web.mangomeadow-c95721f5.westeurope.azurecontainerapps.io
- **API:** https://trip-planner.mangomeadow-c95721f5.westeurope.azurecontainerapps.io/ (interactive documentation at `/docs`)

### Azure resources

| Resource | Type | What it is for |
|---|---|---|
| `trip-planner-web` | Container App | The website: the nginx image of the Compose `web` service. Serves the pages and forwards `/api/` to the API. Ingress on port 80. |
| `trip-planner` | Container App | The API: the FastAPI image of the Compose `api` service. Ingress on port 8000. |
| `smd-g4-env` | Container Apps environment (Consumption plan) | The shared environment both Container Apps run in. |
| `smd-g4-trip-db` | Azure Database for PostgreSQL flexible server | The database. Burstable B1ms (1 vCore, 2 GiB), 32 GiB storage. |
| `smd-g4-github` | User-assigned managed identity | Lets GitHub Actions log in to Azure without a password (federated credential, OpenID Connect). Contributor on `rg-smd-g4`. |

The images are stored in GitHub's container registry: `ghcr.io/christiandsdg/group4_trip_planner` (API) and `ghcr.io/christiandsdg/group4_trip_planner-web` (website). Both packages are public, so Azure can pull them without a login.

### How a deployment happens

On every merge into `main`, the workflow `.github/workflows/deploy.yml`:

1. runs the tests;
2. builds both images (`Dockerfile` for the API, `web/Dockerfile` for the website) and pushes them to ghcr.io, tagged with the commit SHA and `latest`;
3. logs in to Azure as `smd-g4-github`;
4. runs `az containerapp update` for `trip-planner`, then for `trip-planner-web`, with the new images.

It can also be started by hand from the Actions tab (Run workflow). On every pull request, `docker.yml` builds both images and `ci.yml` runs Ruff and the tests.

### Configuration in Azure

The settings are stored in the Container Apps, never in the repository:

| Container App | Setting | Value |
|---|---|---|
| `trip-planner` | `DATABASE_URL` (secret) | The Azure PostgreSQL server, ending in `?sslmode=require`. |
| `trip-planner` | `OPENAI_API_KEY` (secret), `OPENAI_MODEL` | For the AI summary. |
| `trip-planner-web` | `API_ADDRESS` | `https://trip-planner.mangomeadow-c95721f5.westeurope.azurecontainerapps.io`, without a slash at the end (with one, nginx would drop `/api` from the path). |

Both apps keep at least 1 replica running, and their health probes use the ingress port (8000 for the API, 80 for the website).

### Cost

Estimated monthly cost at pay-as-you-go list prices (December 2026, in USD):

| Resource | Basis | ≈ per month |
|---|---|---|
| Container Apps (both) | 2 replicas × 0.25 vCPU and 0.5 GiB, always on, almost always idle. The first 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests per month are free. | $10 |
| PostgreSQL, B1ms compute | Burstable, always on | $15 |
| PostgreSQL, storage | 32 GiB | $4 |
| Managed identity, environment, ghcr.io | No charge | $0 |
| **Total** | | **≈ $30** |

To spend less when nobody is using the product, the Container Apps can be scaled to 0 replicas (the first request then takes a few seconds to start them) and the database can be stopped from the portal (storage is still charged while it is stopped).