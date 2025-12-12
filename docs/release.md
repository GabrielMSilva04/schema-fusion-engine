# Release Guide

This guide explains how to create releases for SchemaFusion Engine using the automated release workflow.

## Release Process Overview

SchemaFusion uses automated releases via GitHub Actions. The release workflow:
- Validates semantic versioning
- Extracts release notes from CHANGELOG.md
- Updates version numbers automatically
- Builds and publishes packages
- Creates GitHub releases
- Optionally publishes to PyPI

## Prerequisites

1. **GitHub Secrets** (for publishing):
   - `DOCKER_USERNAME` and `DOCKER_PASSWORD` (for Docker Hub)
   - `PYPI_API_TOKEN` (optional, for PyPI publishing)

2. **CHANGELOG.md** must be up-to-date with changes for the release

3. **Write access** to the repository

## Release Methods

### Method 1: Tag-Based Release (Recommended)

This is the standard method for creating releases:

1. **Update CHANGELOG.md**:
   ```bash
   # Move items from [Unreleased] to a new version section
   # Example: [1.0.0] - 2025-12-07
   ```

2. **Create and push a version tag**:
   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```

3. **GitHub Actions will automatically**:
   - Extract version from tag (v1.0.0 → 1.0.0)
   - Update version in pyproject.toml, src/main.py, src/api/system.py
   - Extract release notes from CHANGELOG.md
   - Build Python packages
   - Build and push Docker images
   - Create GitHub release
   - Optionally publish to PyPI

### Method 2: Manual Release via GitHub UI

1. Go to **Actions** → **Release** workflow
2. Click **Run workflow**
3. Enter version (e.g., `1.0.0`)
4. Click **Run workflow**

The workflow will:
- Update version files
- Extract release notes
- Build and publish
- Create release

## Version Numbering

SchemaFusion follows [Semantic Versioning](https://semver.org/):

- **MAJOR** (1.0.0): Breaking changes
- **MINOR** (0.1.0): New features, backward compatible
- **PATCH** (0.0.1): Bug fixes, backward compatible

### Pre-releases

For alpha/beta releases, use format: `1.0.0-alpha.1`, `1.0.0-beta.1`

Pre-releases are marked as "pre-release" in GitHub and won't publish to PyPI.

## CHANGELOG.md Format

The release workflow extracts notes from CHANGELOG.md. Follow this format:

```markdown
## [1.0.0] - 2025-12-07

### Added
- New feature 1
- New feature 2

### Changed
- Changed behavior 1

### Fixed
- Bug fix 1

### Security
- Security fix 1
```

The workflow will:
1. Look for the version section in CHANGELOG.md
2. Extract content between `## [VERSION]` and next `## [`
3. Use it as release notes

If version not found, it uses the `[Unreleased]` section.

## Release Checklist

Before creating a release:

- [ ] All features merged to `main` branch
- [ ] CHANGELOG.md updated with release notes
- [ ] Version number decided (following semver)
- [ ] Tests passing on `main` branch
- [ ] Documentation updated
- [ ] Docker images tested
- [ ] Release notes reviewed

## Post-Release Steps

After the release workflow completes:

1. **Verify GitHub Release**:
   - Check release page for correct version
   - Verify release notes are correct
   - Download and test artifacts

2. **Verify Docker Image**:
   ```bash
   docker pull <username>/schemafusion-engine:v1.0.0
   docker run --rm <username>/schemafusion-engine:v1.0.0
   ```

3. **Update Documentation**:
   - Update README.md if needed
   - Update deployment guides if needed

4. **Announce Release**:
   - Update project status
   - Notify stakeholders
   - Update any external documentation

## Troubleshooting

### Release Workflow Fails

**Issue**: Workflow fails during version update
- **Solution**: Check that version format is correct (X.Y.Z)
- **Solution**: Ensure CHANGELOG.md has the version section

**Issue**: Docker push fails
- **Solution**: Verify DOCKER_USERNAME and DOCKER_PASSWORD secrets are set
- **Solution**: Check Docker Hub permissions

**Issue**: PyPI publish fails
- **Solution**: Verify PYPI_API_TOKEN secret is set (if publishing)
- **Solution**: Check PyPI package name availability

### Version Not Updated

If version files aren't updated:
1. Check workflow logs for errors
2. Manually update if needed:
   - `pyproject.toml`: `version = "1.0.0"`
   - `src/main.py`: `version="1.0.0"`
   - `src/api/system.py`: `"version": "1.0.0"`

### Release Notes Missing

If release notes are empty:
1. Check CHANGELOG.md has the version section
2. Ensure format matches expected pattern
3. Check workflow logs for extraction errors

## Manual Release (Fallback)

If automated workflow fails, you can create a release manually:

1. **Update version files**:
   ```bash
   # Update pyproject.toml, src/main.py, src/api/system.py
   ```

2. **Build package**:
   ```bash
   python -m build
   ```

3. **Create GitHub release**:
   - Go to Releases → Draft a new release
   - Tag: `v1.0.0`
   - Title: `Release v1.0.0`
   - Description: Copy from CHANGELOG.md
   - Upload artifacts: `dist/*.whl`, `dist/*.tar.gz`

4. **Build and push Docker image**:
   ```bash
   docker build -t schemafusion-engine:v1.0.0 .
   docker tag schemafusion-engine:v1.0.0 <username>/schemafusion-engine:v1.0.0
   docker push <username>/schemafusion-engine:v1.0.0
   ```

## Release Schedule

Recommended release cadence:
- **Major releases**: As needed (breaking changes)
- **Minor releases**: Monthly (new features)
- **Patch releases**: As needed (bug fixes, security patches)

## Examples

### Creating a Patch Release

```bash
# 1. Update CHANGELOG.md
# 2. Create tag
git tag v0.9.1
git push origin v0.9.1
```

### Creating a Minor Release

```bash
# 1. Update CHANGELOG.md with new features
# 2. Create tag
git tag v1.0.0
git push origin v1.0.0
```

### Creating a Pre-release

```bash
# 1. Update CHANGELOG.md
# 2. Create pre-release tag
git tag v1.0.0-beta.1
git push origin v1.0.0-beta.1
```

## Best Practices

1. **Always update CHANGELOG.md** before releasing
2. **Test the release** in a staging environment first
3. **Use semantic versioning** consistently
4. **Keep release notes** clear and concise
5. **Tag from main branch** only
6. **Verify artifacts** after release
7. **Document breaking changes** clearly

## Related Documentation

- [CHANGELOG.md](../CHANGELOG.md) - Release history
- [Semantic Versioning](https://semver.org/) - Version numbering specification
- [GitHub Actions Workflow](../.github/workflows/release.yml) - Release automation






