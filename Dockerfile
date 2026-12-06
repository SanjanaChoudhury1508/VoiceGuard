FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
WORKDIR /app

# Python runtime configuration
ENV PYTHONPATH=/app/src
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install pinned runtime dependencies only
COPY requirements-runtime.lock .

RUN pip install --no-cache-dir -r requirements-runtime.lock

# Copy application source
COPY src/ ./src/

# Create directory for SQLite persistence
RUN mkdir -p /app/data

# FastAPI application port
EXPOSE 8000

# Start the application
CMD ["uvicorn", "voiceguard.main:app", "--host", "0.0.0.0", "--port", "8000"]