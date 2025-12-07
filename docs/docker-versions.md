# Docker Image Version Recommendations

This document tracks the recommended Docker image versions for production deployments.

## Current Versions (docker-compose.prod.yml)

| Service | Current Version | Status | Recommendation |
|---------|----------------|--------|----------------|
| PostgreSQL | `postgres:17-alpine` | ✅ Latest major | Use specific patch version for production |
| MongoDB | `mongo:8` | ✅ Latest major | Use specific patch version for production |
| Redis | `redis:8-alpine` | ✅ Latest major | Use specific patch version for production |
| Trino | `trinodb/trino:478` | ✅ Specific version | Check for newer stable releases |

## Version Strategy

### For Production
- **Use specific patch versions** (e.g., `postgres:17.2-alpine`) for stability
- **Pin major versions** (e.g., `postgres:17-alpine`) for automatic security patches
- **Avoid `latest` tag** - always specify a version

### Current Approach
The current configuration uses major version tags with `-alpine` variants, which is acceptable because:
- ✅ Alpine images are smaller and more secure
- ✅ Major version tags get security patches automatically
- ✅ Provides a balance between stability and updates

## Recommended Updates

### Option 1: Specific Patch Versions (Most Stable)
```yaml
postgres: postgres:17.2-alpine
mongo: mongo:8.0.0
redis: redis:8.0.0-alpine
trino: trinodb/trino:478  # Keep current
```

### Option 2: Latest Major with Alpine (Current - Recommended)
```yaml
postgres: postgres:17-alpine  # ✅ Current
mongo: mongo:8-alpine  # ⚠️ Consider adding -alpine
redis: redis:8-alpine  # ✅ Current
trino: trinodb/trino:478  # ✅ Current
```

### Option 3: Latest Stable Tags
```yaml
postgres: postgres:17-alpine  # ✅ Current
mongo: mongo:8.0-alpine  # More specific
redis: redis:8.0-alpine  # More specific
trino: trinodb/trino:latest  # ⚠️ Not recommended for production
```

## Version Update Process

1. **Check for updates monthly** using:
   ```bash
   docker pull postgres:17-alpine
   docker pull mongo:8
   docker pull redis:8-alpine
   docker pull trinodb/trino:latest
   ```

2. **Test updates in staging** before production

3. **Update docker-compose.prod.yml** with tested versions

4. **Document changes** in CHANGELOG.md

## Security Considerations

- **PostgreSQL 17**: Latest major version (released 2024)
- **MongoDB 8**: Latest major version (released 2024)
- **Redis 8**: Latest major version (released 2024)
- **Trino 478**: Check [Trino releases](https://github.com/trinodb/trino/releases) for updates

## Monitoring

Use Dependabot or Renovate to automate version checks:
- Configure in `.github/dependabot.yml`
- Set update schedule (weekly/monthly)
- Review PRs before merging

## Notes

- All current versions are from 2024 and are the latest major versions
- Alpine variants are recommended for smaller image sizes
- Trino version 478 is a specific release - check for newer stable versions
- Consider MongoDB `-alpine` variant for consistency

