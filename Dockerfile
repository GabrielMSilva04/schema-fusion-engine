# Multi-stage build for SchemaFusion Engine
FROM python:3.14-slim AS builder

# Set working directory
WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files and source code
COPY pyproject.toml ./
COPY src/ ./src/

# Install dependencies
RUN pip install --no-cache-dir --upgrade pip build wheel && \
    pip install --no-cache-dir --user -e .

# Production stage
FROM python:3.14-slim

# Set working directory
WORKDIR /app

# Install runtime dependencies including Docker CLI for Trino restart functionality
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    gnupg \
    lsb-release \
    && curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/debian $(lsb_release -cs) stable" > /etc/apt/sources.list.d/docker.list \
    && apt-get update && apt-get install -y --no-install-recommends \
    docker-ce-cli \
    docker-compose-plugin \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user with docker group access
# Docker group GID typically matches host (usually 984 or 999)
# We'll create the docker group and add user to it
RUN groupadd -g 984 docker || groupadd -g 999 docker || groupadd docker && \
    useradd -m -u 1000 -G docker schemafusion

# Copy installed packages from builder to user's home
COPY --from=builder /root/.local /home/schemafusion/.local

# Copy application code
COPY src/ ./src/
COPY scripts/ ./scripts/
COPY pyproject.toml ./
COPY README.md* ./

# Set ownership before installing
RUN chown -R schemafusion:schemafusion /app /home/schemafusion/.local

# Install application as the user
USER schemafusion
RUN pip install --no-cache-dir --user -e .

# Make sure scripts in .local are usable
ENV PATH=/home/schemafusion/.local/bin:$PATH

# Expose API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Run the application
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
