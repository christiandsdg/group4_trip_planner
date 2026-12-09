# The image of the API: Python 3.14 and uv, the locked dependencies, our code and the frontend.
FROM ghcr.io/astral-sh/uv:0.12.9-python3.14-trixie-slim

WORKDIR /app

# Copy the packages instead of linking them, compile the code once,
# and print the logs as soon as they are written.
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PYTHONUNBUFFERED=1

# The dependencies first: this layer is rebuilt only when pyproject.toml or uv.lock change.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# Then our code and the frontend, which change more often.
COPY README.md ./
COPY src/ src/
COPY frontend/ frontend/
RUN uv sync --locked --no-dev

# Run the programs of the virtual environment (fastapi) without "uv run".
ENV PATH="/app/.venv/bin:$PATH"

# Run as a user without privileges, not as root.
RUN useradd --system --no-create-home tripplanner
USER tripplanner

EXPOSE 8000
CMD ["fastapi", "run", "src/group4_trip_planner/main.py", "--port", "8000"]