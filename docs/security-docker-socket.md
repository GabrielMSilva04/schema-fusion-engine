# Docker Socket Security Considerations

## ⚠️ Security Warning

Mounting the Docker socket (`/var/run/docker.sock`) into containers is **not recommended** for production environments due to significant security risks:

1. **Root-level access**: Access to the Docker socket grants root-equivalent privileges on the host
2. **Container escape**: A compromised container could control all other containers and the host system
3. **CIS Docker Benchmark**: Explicitly advises against this practice

## Current Implementation

The SchemaFusion API currently mounts the Docker socket to enable programmatic Trino restarts. This is a **convenience feature** for development and should be **disabled in production**.

## Safer Alternatives

### Option 1: Manual Restart (Recommended for Production)
- Remove Docker socket mount
- Users restart Trino manually via `docker compose restart trino`
- UI shows instructions instead of a restart button

### Option 2: External Management Service
- Create a separate, isolated container/service for container management
- Use proper authentication and authorization
- Limit scope to only Trino container restart

### Option 3: Docker API over TLS
- Configure Docker daemon with TLS authentication
- Use Docker API client library instead of CLI
- Requires Docker daemon configuration changes

### Option 4: Orchestration Tools
- Use Kubernetes, Docker Swarm, or Nomad
- Leverage their native restart mechanisms
- Better security isolation

## If You Must Keep Docker Socket Access

If you choose to keep Docker socket access (development only), consider:

1. **Read-only mount**: Use `:ro` flag (but this prevents restarts)
2. **Network isolation**: Ensure API container is on isolated network
3. **Access control**: Implement strict API authentication
4. **Audit logging**: Log all Docker operations
5. **Least privilege**: Use non-root user with minimal permissions
6. **Regular security audits**: Monitor for unauthorized access

## Recommendation

**For production**: Remove Docker socket access and use manual restarts or external management service.

**For development**: Current implementation is acceptable but should be clearly documented and disabled in production environments.
