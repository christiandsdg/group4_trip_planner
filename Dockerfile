FROM python:3.14-slim

# uv, the same tool we use on our laptops
RUN pip install uv

WORKDIR /app

# First only the dependency files, so Docker can reuse this step
# when only our code changes
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project

# Then our code
COPY src ./src
COPY frontend ./frontend
RUN uv sync --locked --no-dev

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "fastapi", "run", "src/group4_trip_planner/main.py", "--host", "0.0.0.0", "--port", "8000"]