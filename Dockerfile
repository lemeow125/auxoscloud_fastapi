
# Stage 1: Builder
FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim AS builder

# UV Caching
ENV UV_LINK_MODE=copy
ENV UV_CACHE_DIR=/tmp/.uv

WORKDIR /app

# Copy dependency management files
# (Only pyproject.toml and uv.lock file is needed to replicate the environment))
COPY pyproject.toml uv.lock /app/

# Use uv to install all project dependenies in a virtual environment
RUN --mount=type=cache,target=/tmp/.uv \
    uv sync --frozen --no-dev --compile-bytecode


# Stage 2: Runtime
FROM python:3.13.7-slim AS runtime

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app

# Copy only the virtual environment from the builder stage
COPY --from=builder /app/.venv /app/.venv

# Add the virtual environment’s binary directory to PATH
ENV PATH="/app/.venv/bin:$PATH"

# Copy project files
COPY . /app/

# Expose default port
EXPOSE 8000

CMD ["fastapi", "run", "--host", "0.0.0.0"]
