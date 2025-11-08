# Contributing to sync-env

Thank you for your interest in contributing to sync-env! This document provides guidelines and instructions for contributing to the project.

## Table of Contents

- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Development Workflow](#development-workflow)
- [Code Style](#code-style)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Reporting Issues](#reporting-issues)

## Development Setup

### Prerequisites

- Python 3.13 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Google Cloud SDK (for testing)
- Git

### Initial Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ellierider/sync-env
   cd sync-env
   ```

2. **Install uv** (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Install development dependencies:**
   ```bash
   uv sync --all-extras
   ```

4. **Install the tool in editable mode:**
   ```bash
   uv tool install --editable .
   ```

5. **Authenticate with Google Cloud** (for testing):
   ```bash
   gcloud auth application-default login
   ```

## Project Structure

```
sync-env/
├── src/
│   └── sync_env/
│       ├── __init__.py          # Package metadata
│       └── cli.py               # Main CLI implementation
├── pyproject.toml               # Package configuration
├── README.md                    # User-facing documentation
├── AI.md                        # Detailed technical documentation
├── CONTRIBUTING.md              # This file
├── NEXT-STEPS.md                # Future roadmap
```

## Development Workflow

### Making Changes

1. **Create a feature branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** in the appropriate files

3. **Test your changes locally:**
   ```bash
   # Reinstall after changes
   uv tool install --editable . --force

   # Test the command
   sync-env --help
   ```

4. **Run code quality checks:**
   ```bash
   uv run ruff check src/
   uv run ruff format src/
   ```

### Testing Locally

Create a test directory to verify your changes:

```bash
# Create test environment
mkdir -p test-env-files
cd test-env-files

# Create example file
cat > .env.example << 'EOF'
DATABASE_URL=
API_KEY=
DEBUG_MODE=false
EOF

# Test sync command (will warn about missing secrets)
sync-env testapp local --project-id=your-test-project
```

## Code Style

### Python Style Guidelines

- Follow PEP 8 guidelines
- Use [ruff](https://github.com/astral-sh/ruff) for linting and formatting
- Maximum line length: 100 characters
- Use type hints where appropriate

### Code Formatting

Run ruff to format your code:

```bash
# Check for issues
uv run ruff check src/

# Auto-fix issues
uv run ruff check --fix src/

# Format code
uv run ruff format src/
```

### Commit Message Guidelines

Use clear, descriptive commit messages:

```
Add feature to validate secret names

- Implement regex validation for secret naming
- Add error messages for invalid names
- Update documentation with naming rules

Co-Authored-By: Your Name <your.email@example.com>
```

**Format:**
- First line: Brief summary (50 characters or less)
- Blank line
- Detailed description with bullet points
- Reference issues/PRs if applicable

## Testing

### Manual Testing Checklist

Before submitting a PR, test these scenarios:

- [ ] Sync with missing `.env.example` file
- [ ] Sync with missing secrets in Secret Manager
- [ ] Sync to each environment (local, dev, stg, pre, prd)
- [ ] Push to local environment (no confirmation required)
- [ ] Push to non-local environment (should require 'yes' confirmation)
- [ ] Download file secrets with `# @file` marker
- [ ] Verify `.gitignore` is created/updated correctly
- [ ] Test with 10+ environment variables

### Test with Different Environments

```bash
# Test local environment (uses .env)
sync-env testapp local --project-id=your-project

# Test dev environment (uses .env.dev)
sync-env testapp dev --project-id=your-project

# Test staging environment (uses .env.stg)
sync-env testapp stg --project-id=your-project
```

### Testing File Downloads

Create a test with file markers:

```bash
# In .env.example
cat > .env.example << 'EOF'
DATABASE_URL=
# @file
SSL_CERT_PATH=storage/cert.pem
EOF

# Upload test certificate to Secret Manager
echo "test certificate content" | gcloud secrets create testapp-local-ssl-cert --data-file=-

# Test download
sync-env testapp local --project-id=your-project
```

## Submitting Changes

### Pull Request Process

1. **Update documentation** if you've changed functionality
2. **Add your changes** to the appropriate section in AI.md if relevant
3. **Ensure all tests pass** (manual checklist above)
4. **Update version number** in `pyproject.toml` and `src/sync_env/__init__.py` following [Semantic Versioning](https://semver.org/)
5. **Create a pull request** with a clear description of changes

### Pull Request Template

```markdown
## Description
Brief description of what this PR does

## Type of Change
- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Testing
- [ ] Tested locally with multiple environments
- [ ] Ran ruff checks
- [ ] Verified backward compatibility
- [ ] Updated documentation

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review of code completed
- [ ] Comments added for complex logic
- [ ] Documentation updated
- [ ] No new warnings generated
```

### Version Numbering

Follow [Semantic Versioning](https://semver.org/):

- **MAJOR** version (1.0.0): Incompatible API changes
- **MINOR** version (0.1.0): Add functionality (backward-compatible)
- **PATCH** version (0.0.1): Bug fixes (backward-compatible)

Update version in:
- `pyproject.toml`
- `src/sync_env/__init__.py`

## Reporting Issues

### Bug Reports

When reporting bugs, include:

- **Description**: Clear description of the bug
- **Steps to reproduce**: Exact steps to reproduce the behavior
- **Expected behavior**: What you expected to happen
- **Actual behavior**: What actually happened
- **Environment**: OS, Python version, uv version
- **Error messages**: Full error output (redact sensitive info)

### Feature Requests

When requesting features, include:

- **Use case**: Why is this feature needed?
- **Proposed solution**: How should it work?
- **Alternatives considered**: Other approaches you've thought about
- **Additional context**: Any other relevant information

## Code of Conduct

### Our Standards

- Be respectful and inclusive
- Welcome newcomers and help them learn
- Focus on what is best for the community
- Show empathy towards other community members

### Unacceptable Behavior

- Harassment or discriminatory language
- Trolling or insulting comments
- Personal or political attacks
- Publishing others' private information

## Getting Help

- **Documentation**: Check [README.md](README.md) and [AI.md](AI.md)
- **Issues**: Search existing issues before creating new ones
- **Discussions**: Use GitHub Discussions for questions
- **Contact**: Reach out to maintainers for urgent issues

## License

By contributing to sync-env, you agree that your contributions will be licensed under the same license as the project.

---

Thank you for contributing to sync-env! 🎉
