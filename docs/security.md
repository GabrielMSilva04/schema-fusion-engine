# Security Guide

This document outlines security considerations and best practices for SchemaFusion Engine.

## SQL Injection Prevention

### How Trino Prevents SQL Injection

SchemaFusion Engine relies on Trino's built-in SQL injection prevention mechanisms:

1. **Parameterized Queries**: Trino uses prepared statements internally
2. **Query Parsing**: Trino parses and validates all SQL before execution
3. **Catalog/Schema Isolation**: Queries are scoped to specific catalogs and schemas

### Current Validation

- ✅ SQL validation for CREATE/DROP VIEW operations
- ✅ Enhanced query validation with complexity limits (v0.9.0)
- ✅ Query timeout enforcement (v0.9.0)
- ✅ SELECT-only enforcement (configurable)
- ✅ Query complexity limits (JOINs, subqueries, UNIONs, tables, length)

### Recommendations

1. **Add Query Validation** (Recommended for production):
   ```python
   # Example: Whitelist allowed operations
   ALLOWED_OPERATIONS = ["SELECT"]
   # Block DDL/DML operations
   ```

2. **Add Query Timeouts**:
   - Configure Trino query timeout
   - Add application-level timeout

3. **Query Complexity Limits**:
   - Limit JOIN depth
   - Limit result set size (already implemented via `max_rows`)
   - Limit query length

## Authentication & Authorization

### Current Status

✅ **API Key authentication implemented (v0.8.0)**

- Header-based authentication via `X-API-Key`
- Configurable via `API_KEY_ENABLED` and `API_KEY` environment variables
- Applied to all protected endpoints (except `/health` and `/stats`)

### Recommended Approaches

#### Option 1: API Key Authentication (Simple)

```python
from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key")

async def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != settings.api_key:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return api_key
```

**Pros**: Simple, stateless, easy to implement
**Cons**: Key rotation requires coordination

#### Option 2: OAuth2/JWT (Recommended for multi-user)

```python
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def verify_token(token: str = Depends(oauth2_scheme)):
    # Verify JWT token
    # Extract user/role information
    pass
```

**Pros**: Industry standard, supports roles/permissions, token expiration
**Cons**: More complex, requires token management

### Implementation Priority

- **Development**: Optional (can use network-level restrictions)
- **Staging**: Recommended
- **Production**: **Required**

## Docker Socket Security

### ⚠️ Security Warning

Mounting the Docker socket (`/var/run/docker.sock`) into containers is **not recommended** for production environments due to significant security risks:

1. **Root-level access**: Access to the Docker socket grants root-equivalent privileges on the host
2. **Container escape**: A compromised container could control all other containers and the host system
3. **CIS Docker Benchmark**: Explicitly advises against this practice

### Current Implementation

The SchemaFusion API currently mounts the Docker socket to enable programmatic Trino restarts. This is a **convenience feature** for development and should be **disabled in production**.

### Safer Alternatives

*   **Manual Restart (Recommended for Production)**: Remove the Docker socket mount and restart Trino manually (`docker compose restart trino`).
*   **External Management Service**: Create a separate, isolated service for container management.
*   **Orchestration Tools**: Use Kubernetes, Docker Swarm, or Nomad to manage container lifecycle.

## Network Security

### Recommendations

1. **Use TLS/SSL**:
   - Deploy behind reverse proxy (Nginx/Traefik) with SSL termination
   - Never expose Trino directly to internet
   - Use VPN or private networks for data source access

2. **Firewall Rules**:
   - Restrict API access to known IPs/networks
   - Block direct access to Trino (port 8080)
   - Block direct access to data sources

3. **Network Segmentation**:
   ```
   Internet → Load Balancer → API Servers → Trino → Data Sources
   ```

## Rate Limiting

✅ **Implemented in v0.7.0**

- Default: 60 requests per minute per IP
- Configurable via `RATE_LIMIT_PER_MINUTE` environment variable
- Returns 429 Too Many Requests when exceeded

### Configuration

```bash
# .env
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=60
```

## Input Validation

### Current Validation

- ✅ SQL validation for CREATE/DROP VIEW operations
- ✅ Request body validation via Pydantic models
- ✅ Type checking and constraints
- ⚠️ Query endpoint accepts raw SQL (validated by Trino)

### Recommendations

1. **Add Query Whitelisting**:
   - Only allow SELECT queries for query endpoint
   - Block DDL/DML operations

2. **Add Query Complexity Checks**:
   - Maximum query length
   - Maximum number of JOINs
   - Maximum execution time

3. **Add Input Sanitization**:
   - Validate catalog/schema names
   - Validate table names
   - Prevent path traversal in identifiers

## Secrets Management

### Environment Variables

⚠️ **Never commit `.env` files to version control**

1. **Use Secrets Management**:
   - Kubernetes Secrets
   - AWS Secrets Manager
   - HashiCorp Vault
   - Azure Key Vault

2. **Rotate Credentials**:
   - Regularly update Trino passwords
   - Rotate API keys
   - Update data source credentials

3. **Least Privilege**:
   - Use dedicated service accounts
   - Grant minimum required permissions
   - Separate read/write access

## Logging & Monitoring

✅ **Implemented in v0.7.0**

- Structured logging with request IDs
- Prometheus metrics endpoint
- Request/response logging

### Security Logging

Log the following for security auditing:
- Authentication attempts (when implemented)
- Rate limit violations
- Query execution errors
- Access to sensitive endpoints

## Data Privacy

### Considerations

1. **Data Access**: SchemaFusion can access all data in connected sources
2. **Query Logging**: Queries may be logged (review log retention)
3. **Result Caching**: Query results are cached (review cache TTL)
4. **Compliance**: Ensure compliance with GDPR, HIPAA, etc.

### Recommendations

1. **Audit Logging**: Log all data access
2. **Data Masking**: Consider adding data masking for sensitive fields
3. **Access Controls**: Implement role-based access to catalogs/schemas
4. **Encryption**: Use TLS for data in transit, encryption at rest

## Best Practices Summary

1. ✅ **Use TLS/SSL** for all connections
2. ⚠️ **Add Authentication** before production deployment
3. ✅ **Enable Rate Limiting** (default enabled)
4. ✅ **Use Connection Pooling** (default enabled)
5. ✅ **Monitor Metrics** via `/metrics` endpoint
6. ⚠️ **Add Query Validation** for production
7. ✅ **Use Secrets Management** for credentials
8. ✅ **Enable Structured Logging** for audit trails
9. ⚠️ **Implement Access Controls** based on user roles
10. ✅ **Regular Security Updates** of dependencies

## Security Checklist for Production

- [ ] Authentication implemented and tested
- [ ] TLS/SSL configured
- [ ] Rate limiting enabled and tuned
- [ ] Query validation/whitelisting configured
- [ ] Secrets stored in secure vault
- [ ] Network access restricted
- [ ] Monitoring and alerting configured
- [ ] Audit logging enabled
- [ ] Security updates scheduled
- [ ] Penetration testing completed
