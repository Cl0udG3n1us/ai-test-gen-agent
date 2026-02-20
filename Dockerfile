FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for test execution sandbox
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Copy all source files (needed for build metadata)
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir .

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
