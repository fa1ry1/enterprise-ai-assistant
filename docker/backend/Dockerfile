# syntax=docker/dockerfile:1
# Backend Dockerfile — Enterprise AI Assistant
# Multi-stage build: a "builder" stage compiles Python dependencies into an
# isolated virtual environment, and a slim runtime stage runs the app as a
# non-root user with a liveness healthcheck.

# ===========================================================================
# Stage 1: builder
# ===========================================================================
FROM python:3.12-slim AS builder

WORKDIR /app

# Build-time system dependencies required to compile native extensions
# (e.g. bcrypt, PyMuPDF, faiss-cpu).
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

# Isolate dependencies in a virtual environment so we can copy it cleanly
# into the runtime image without bringing along build tooling.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies. This layer is cached as long as requirements.txt
# is unchanged.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ===========================================================================
# Stage 2: runtime
# ===========================================================================
FROM python:3.12-slim

WORKDIR /app

# Runtime system dependencies: curl is required by the HEALTHCHECK below.
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Create a dedicated non-root user and group for the application.
RUN groupadd --system --gid 1001 appgroup \
    && useradd  --system --uid 1001 --gid appgroup --shell /bin/false --create-home appuser

# Bring in the pre-built virtual environment from the builder stage.
COPY --from=builder --chown=appuser:appgroup /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application source.
COPY --chown=appuser:appgroup . .

# Create the data directory (SQLite DB, uploads, vector stores) and make sure
# the non-root user owns it.
RUN mkdir -p /app/data \
    && chown -R appuser:appgroup /app

# Drop privileges — never run as root.
USER appuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000

# Liveness probe: hits the FastAPI /api/v1/health endpoint (returns 200 as long
# as the process is up; does not depend on the database).
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/v1/health || exit 1

# Run the application with uvicorn.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
