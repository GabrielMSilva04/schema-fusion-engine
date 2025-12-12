# Deployment Guide

This guide covers deploying SchemaFusion Engine in various environments.

## Prerequisites

- Docker and Docker Compose
- Python 3.10+ (3.14 recommended)
- Network access to data sources (PostgreSQL, MongoDB, etc.)

## Local Development

See [README.md](../README.md#quick-start) for quick start instructions.

**Summary:**
1. Start infrastructure: `docker compose up -d`
2. Install dependencies: `pip install -r requirements.txt`
3. Start API: `uvicorn src.main:app --reload`
4. Verify: `python scripts/check_fusion.py`

## Production Deployment

### Docker Compose Deployment

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with production values
   ```

2. **Start all services:**
   ```bash
   docker compose up -d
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

**Horizontal Scaling:** Run multiple API instances behind a load balancer (use Redis for distributed caching)

**Trino Scaling:** Configure multiple Trino workers in your Trino cluster configuration (see Docker Compose profiles for multi-worker setup)

## Security Considerations

1. **Network Security**: Restrict access to Trino and data sources
2. **Authentication**: API Key authentication implemented (v0.8.0), enable via `API_KEY_ENABLED=true`
3. **TLS/SSL**: Use reverse proxy with SSL termination
4. **Environment Variables**: Never commit `.env` files
5. **Query Validation**: Enhanced validation with complexity limits (v0.9.0)

See [Security Guide](security.md) for comprehensive security best practices.

## Backup and Recovery

**Fusion Views:** Stored in Trino's memory catalog. Export with `SHOW CREATE VIEW memory.default.view_name` and store in version control.

**Configuration:** Backup `docker/trino/catalog/*.properties`, `.env`, and `docker-compose.yml`
