FROM python:3.12.16-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.11 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PYTHONPATH=/app/src \
    DBT_PROFILES_DIR=/app/dbt \
    DBT_PROJECT_DIR=/app/dbt

WORKDIR /app

# Runtime OpenMP library: the implicit manylinux wheel links libgomp but does not bundle it.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Dependencies only (the project is mounted at runtime). Wheels only, from the lock.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --all-groups --no-install-project
