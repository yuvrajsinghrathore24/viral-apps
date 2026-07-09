FROM python:3.12-slim

# Copy uv binary from official image
COPY --from=ghcr.io/astral-sh/uv:0.7.12 /uv /uvx /bin/

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

# Set working directory
WORKDIR /app

# Install system dependencies (libgomp1 is required by LightGBM for OpenMP support)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy lock files and project configuration
COPY pyproject.toml uv.lock ./

# Install dependencies using uv sync (frozen lockfile for stability)
RUN uv sync --frozen --no-dev --no-install-project

# Copy application source code
COPY . .

# Install the project itself (making app module importable)
RUN uv sync --frozen --no-dev

# Pre-download and cache Hugging Face sentiment analysis model to prevent runtime network bottlenecks
RUN python -c "from transformers import pipeline; pipeline('sentiment-analysis', model='cardiffnlp/twitter-roberta-base-sentiment')"

# Expose FastAPI port
EXPOSE 8000

# Default command (can be overridden by docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
