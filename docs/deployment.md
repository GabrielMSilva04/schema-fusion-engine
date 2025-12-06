# Deployment Guide

This guide covers deploying SchemaFusion Engine in various environments.

## Prerequisites

- Docker and Docker Compose
- Python 3.10+ (3.14 recommended)
- Network access to data sources (PostgreSQL, MongoDB, etc.)

## Local Development

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd schema-fusion-engine
   ```

2. **Start infrastructure:**
   ```bash
   docker compose -f docker/docker-compose.yml up -d
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the API server:**
   ```bash
   uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Production Deployment

### Docker Compose Deployment

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with production values
   ```

2. **Start all services:**
   ```bash
   docker compose -f docker/docker-compose.yml up -d
   ```

3. **Verify services:**
   ```bash
   docker compose ps
   curl http://localhost:8000/health
   ```

### Standalone API Server

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   export TRINO_HOST=your-trino-host
   export TRINO_PORT=8080
   export TRINO_USER=schemafusion
   export LOG_LEVEL=INFO
   export LOG_FORMAT=json
   ```

3. **Run with production server:**
   ```bash
   uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
   ```

### Systemd Service

Create `/etc/systemd/system/schemafusion.service`:

```ini
[Unit]
Description=SchemaFusion API Server
After=network.target

[Service]
Type=simple
User=schemafusion
WorkingDirectory=/opt/schema-fusion-engine
Environment="PATH=/opt/schema-fusion-engine/venv/bin"
ExecStart=/opt/schema-fusion-engine/venv/bin/uvicorn src.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable schemafusion
sudo systemctl start schemafusion
```

## Reverse Proxy (Nginx)

Example Nginx configuration:

```nginx
server {
    listen 80;
    server_name schemafusion.example.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Request-ID $request_id;
    }
}
```

## Health Checks

The API provides a health check endpoint:

```bash
curl http://localhost:8000/health
```

For comprehensive health checks including Trino connectivity:
```bash
python -m src.cli check
```

## Monitoring

### Logging

- **Text format**: Default, human-readable logs
- **JSON format**: Set `LOG_FORMAT=json` for log aggregation systems

### Request Tracking

All requests include an `X-Request-ID` header for tracing:
```bash
curl -H "X-Request-ID: my-request-123" http://localhost:8000/fusion/catalogs
```

## Scaling

### Horizontal Scaling

Run multiple API instances behind a load balancer:
```bash
# Instance 1
uvicorn src.main:app --port 8000

# Instance 2
uvicorn src.main:app --port 8001

# Instance 3
uvicorn src.main:app --port 8002
```

### Trino Scaling

Trino can be scaled independently. Configure multiple Trino workers in your Trino cluster configuration.

## Security Considerations

1. **Network Security**: Restrict access to Trino and data sources
2. **Authentication**: Add authentication middleware (not included)
3. **TLS/SSL**: Use reverse proxy with SSL termination
4. **Environment Variables**: Never commit `.env` files
5. **Query Validation**: Consider adding query validation/whitelisting

## Backup and Recovery

### Fusion Views

Fusion views are stored in Trino's memory catalog. To persist:
1. Export view definitions: `SHOW CREATE VIEW memory.default.view_name`
2. Store in version control or backup system
3. Restore: Execute CREATE VIEW statements

### Configuration

Backup configuration files:
- `docker/trino/catalog/*.properties`
- `.env` (if used)
- `docker/docker-compose.yml`

