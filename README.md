# Environment Secrets Manager

A centralized system to manage `.env` files across multiple environments using Google Secret Manager.

## Overview

This tool helps teams manage environment variables for multiple applications across different environments (local, dev, stg, pre, prd) by syncing `.env` files with Google Secret Manager.

### Key Features

- Sync `.env` files from Google Secret Manager
- Push local `.env` files to Secret Manager
- Automatic schema detection from `.env.example`
- Support for multiple apps and environments
- Individual secrets per key for granular access control

### Secret Naming Convention

Secrets are stored with the pattern: `{app-name}-{environment}-{KEY_NAME}`

Example: `myapp-prd-DB_PASSWORD`

Environments: `local`, `dev`, `stg`, `pre`, `prd`

## Quick Start

### Prerequisites

- Python 3.13+
- Google Cloud SDK with authenticated access
- Access to a Google Cloud project with Secret Manager enabled

### Installation

**Install globally as a tool** (recommended for using across multiple projects):

```bash
# Install from GitHub (recommended)
uv tool install git+https://github.com/ellierider/sync-env

# Or install from local clone
git clone https://github.com/ellierider/sync-env
cd sync-env
uv tool install .

# Authenticate with Google Cloud
gcloud auth application-default login
```

After installation, the `sync-env` command will be available globally in all your projects!

### Usage

Now you can use `sync-env` from **any project directory**:

```bash
# Navigate to any project
cd ~/projects/myapp

# Sync .env file from Secret Manager (local environment -> .env)
sync-env myapp local --project-id=your-project-id

# Sync to dev environment (creates .env.dev)
sync-env myapp dev --project-id=your-project-id

# Sync to staging (creates .env.stg)
sync-env myapp stg --project-id=your-project-id

# Sync production (creates .env.prd)
sync-env myapp prd --project-id=your-project-id

# Push local .env to Secret Manager (initial setup)
# Note: Non-local environments require confirmation
sync-env myapp stg --project-id=your-project-id --push

# Check for keys in .env that are missing from .env.example
sync-env --check-example
```

**Environment-Specific Files**:
- `local` → `.env`
- `dev` → `.env.dev`
- `stg` → `.env.stg`
- `pre` → `.env.pre`
- `prd` → `.env.prd`

**Safety Feature**: Pushing to non-local environments requires typing `yes` to confirm.

### Per-Project Setup

Each project only needs a `.env.example` file:

```bash
cd ~/projects/myapp
cat > .env.example << 'EOF'
DATABASE_URL=
API_KEY=
# @file
SSL_CERT_PATH=storage/cert.pem
EOF

# Now sync from Secret Manager
sync-env myapp local --project-id=your-project-id
```

## How It Works

1. **Ensures `.gitignore` safety**: Automatically creates or updates `.gitignore` to ignore:
   - `.env`, `.env.dev`, `.env.stg`, `.env.pre`, `.env.prd`
   - Preserves existing `.gitignore` content
2. **Reads schema**: `.env.example` defines which keys should exist
3. **Merges with existing**: Adds any missing keys from `.env.example` to target file
4. **Fetches secrets**: Gets values from Google Secret Manager for each key
5. **Updates local file**: Writes final values to `.env` (or environment-specific file)
6. **Reports status**: Shows which keys were updated, added, or missing

### Validating .env.example

Keep your `.env.example` file up to date with the `--check-example` flag:

```bash
sync-env --check-example
```

This compares your `.env` file against `.env.example` and lists any keys that exist in `.env` but are missing from `.env.example`. This helps ensure your example file stays current as your project evolves.

**Example output:**
```
🔍 Checking for keys in .env that are missing from .env.example...

⚠️  Found 2 key(s) in .env that are missing from .env.example:

  - NEW_API_KEY=abc123...
  - FEATURE_FLAG=true

💡 Consider adding these keys to .env.example to keep it up to date.
```

You can also check environment-specific files:
```bash
sync-env --check-example --env-path .env.dev
```

### Value Priority (Highest to Lowest)

When syncing, values are determined in this order:

1. **Secret Manager** (if found) - Always takes precedence
2. **Existing .env file** (if key exists and Secret Manager doesn't have it)
3. **Default from .env.example** (if key doesn't exist anywhere)

### Examples

**Scenario 1: New key with default value**
```env
# .env.example
DEBUG_MODE=false
```
- Not in `.env` yet → Uses `false` from `.env.example`
- Not in Secret Manager → Keeps `false`, shows warning

**Scenario 2: Existing key, missing in Secret Manager**
```env
# .env
DEBUG_MODE=true
```
- Already in `.env` with value `true`
- Not in Secret Manager → Keeps existing `true`, shows warning

**Scenario 3: Secret Manager has the value**
```env
# .env
DEBUG_MODE=true
```
- Secret Manager has `DEBUG_MODE=false`
- Updates to `false` from Secret Manager (Secret Manager wins)

## IAM Permissions Required

- Developers: `roles/secretmanager.viewer` on local/dev/stg secrets
- CI/CD: `roles/secretmanager.viewer` on pre/prd secrets
- Admins: `roles/secretmanager.admin` for creating/updating secrets

## Managing Secrets

If for some reason you need to manually create, update, or view a secret, here is a reference:

### Create a new secret
```bash
echo -n "secret_value" | gcloud secrets create myapp-prd-API_KEY --data-file=-
```

### Update existing secret
```bash
echo -n "new_value" | gcloud secrets versions add myapp-prd-API_KEY --data-file=-
```

### View secret value
```bash
gcloud secrets versions access latest --secret="myapp-prd-API_KEY"
```

## Managing Certificates or secret files

Unlike .env files, we don't provide a way to push a certificate or other file to Secrets Manager. This is to avoid
accidentally overwriting it.

However, certificates/files are automatically downloaded during sync! Use the `# @file` marker in conjunction with a key ending in `_PATH` in `.env.example`:

```env
# @file
SSL_CERT_PATH=storage/cert.pem
# @file
SSL_KEY_PATH=storage/key.pem
```

**Requirements:**
- Variables marked with `# @file` must end with `_PATH`
- Secret name is auto-derived: `SSL_CERT_PATH` → `myapp-prd-ssl-cert`

### Upload certificates (one-time per environment)
```bash
gcloud secrets create myapp-prd-ssl-cert --data-file=storage/cert.pem
gcloud secrets create myapp-prd-ssl-key --data-file=storage/key.pem
```

### Automatic download
When you run `uv run sync-env.py`, files are automatically downloaded:
- Creates directories if needed
- Prompts before overwriting existing files
- Reports download status in summary

## Project Structure

- `sync-env.py` - Main Python script for syncing environment variables
- `pyproject.toml` - Project dependencies managed by uv
- `.env.example` - Template file defining required environment variables
- `AI.md` - Comprehensive project documentation and design decisions

## Documentation

For detailed documentation, architecture decisions, and implementation details, see [AI.md](./AI.md).

## Use Cases

- Applications with multiple environments
- Team of developers needing consistent environment configs
- Secure distribution of certificates and credentials
- Cannot store `.env` files in version control

## Deploying to Multiple Projects

Since `sync-env` is installed globally, adding it to new projects is simple:

1. **One-time setup**: Install `sync-env` on developer machines and CI/CD servers
2. **Per-project**: Add `.env.example` file to each project
3. **That's it**: Run `sync-env` from any project directory

Example for rolling out to 100 projects:
```bash
# Developer installs once
uv tool install git+https://github.com/ellierider/sync-env

# In each project, just add .env.example
cd ~/projects/app1 && echo "DB_URL=" > .env.example
cd ~/projects/app2 && echo "API_KEY=" > .env.example
# ... repeat for all projects

# Then sync from anywhere
cd ~/projects/app1 && sync-env app1 local --project-id=xxx
cd ~/projects/app2 && sync-env app2 prd --project-id=xxx
```

## License

This project is licensed under the GNU Affero General Public License v3.0 (AGPL-3.0).

See the [LICENSE](./LICENSE) file for full details.
