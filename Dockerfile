# ─────────────────────────────────────────
# Stage 1: Base image
# ─────────────────────────────────────────
# python:3.11-slim = Python with minimal OS (small image size)
# Why slim? Production images should be small for:
# - Faster deployment
# - Less attack surface
# - Less storage

FROM python:3.11-slim

# ─────────────────────────────────────────
# Set working directory
# ─────────────────────────────────────────
# All commands run inside /app
WORKDIR /app

# ─────────────────────────────────────────
# Install system dependencies
# ─────────────────────────────────────────
# Some Python packages need system libraries
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ─────────────────────────────────────────
# Install Python dependencies
# ─────────────────────────────────────────
# Copy requirements FIRST (before code)
# WHY? Docker caches layers.
# If requirements didn't change, this layer is cached.
# Only code changes trigger rebuild from next step.
# This makes builds MUCH faster.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ─────────────────────────────────────────
# Copy application code
# ─────────────────────────────────────────
COPY . .

# ─────────────────────────────────────────
# Expose port
# ─────────────────────────────────────────
EXPOSE 8000

# ─────────────────────────────────────────
# Start command
# ─────────────────────────────────────────
# uvicorn = ASGI server (runs FastAPI)
# app.main:app = path to FastAPI app object
# --host 0.0.0.0 = accept connections from outside container
# --port 8000 = listen on port 8000
# --workers 4 = 4 worker processes (for production)

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]