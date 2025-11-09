# Environment Configuration Management System

## Project Context

We're building a centralized system to manage .env files across multiple environments for a team of developers working on numerous applications.

### Current Situation
- Multiple developers working locally on Macs, Linux
- Deployed apps need to read from .env files
- Each environment (local, dev, stg, pre, prd) may require different values
- ~100 keys per .env file
- Also need to distribute certificates and other files
- Cannot encrypt and store .env files in repos

### Available Resources
- Google Cloud Platform access
- Existing .env.example files in projects

## Chosen Solution: Google Secret Manager

Using Google Secret Manager with individual secrets per key, following this naming convention:
```
{app-name}-{environment}-{KEY_NAME}
```

Example: `myapp-prd-DB_PASSWORD`

Environments: `local`, `dev`, `stg`, `pre`, `prd`

Note: Secret names cannot contain slashes, only hyphens and underscores.

## Implementation

### Package Structure

```
sync-env/
├── src/
│   └── er_secrets_manager/
│       ├── __init__.py
│       └── cli.py           # Main sync logic
├── pyproject.toml           # Package configuration with entry point
├── .env.example             # Schema for this demo project
└── README.md
```

### Core Components

See `src/er_secrets_manager/cli.py` for full implementation.

**Key classes and methods:**
- `EnvSyncer` - Main class handling sync operations
  - `parse_env_file()` - Parses .env files into key-value pairs
  - `get_secret_value()` - Fetches secrets from Google Secret Manager
  - `sync_env()` - Main sync logic (download secrets to local .env)
  - `push_env()` - Uploads local .env values to Secret Manager
  - `check_example()` - Validates that .env keys are documented in .env.example
  - `write_env_file()` - Writes sorted key-value pairs to .env file
- `main()` - CLI entry point with argparse

## How It Works

1. **Safety Check**: Ensures `.gitignore` exists and contains patterns for all .env files
   - Automatically creates `.gitignore` if it doesn't exist
   - Adds missing patterns: `.env`, `.env.dev`, `.env.stg`, `.env.pre`, `.env.prd`
   - Preserves existing `.gitignore` content
2. **Schema Source**: `.env.example` file defines what keys should exist
3. **Environment Detection**: Determines target file based on environment:
   - `local` → `.env`
   - `dev` → `.env.dev`
   - `stg` → `.env.stg`
   - `pre` → `.env.pre`
   - `prd` → `.env.prd`
4. **Sync Process**:
   - Reads `.env.example` to get list of expected keys
   - Adds any missing keys from `.env.example` to target env file (uses default values)
   - Loops through all keys and fetches values from Secret Manager
   - Updates target env file with fetched values
   - Reports any keys missing in Secret Manager (keeps existing local values)

### Value Priority

Values are determined in this order (highest to lowest priority):

1. **Secret Manager** - If secret exists, this value is always used
2. **Existing .env file** - If key exists in file and not in Secret Manager, keeps existing value
3. **Default from .env.example** - If key is new (not in .env) and not in Secret Manager, uses default

**Example Scenarios:**

**Scenario 1: New key with default**
- `.env.example` has `DEBUG_MODE=false`
- `.env` doesn't have it → Script adds `DEBUG_MODE=false`
- Secret Manager doesn't have it → Keeps `false`, shows warning

**Scenario 2: Existing key, missing secret**
- `.env` has `DEBUG_MODE=true`
- Secret Manager doesn't have `testapp-local-DEBUG_MODE` → Keeps existing `true`, shows warning

**Scenario 3: Secret Manager wins**
- `.env` has `DEBUG_MODE=true`
- Secret Manager has `DEBUG_MODE=false` → Updates to `false` (Secret Manager always wins)

## Usage

### Developer Workflow

After installing `sync-env` globally, use it from any project:

```bash
# Initial setup for new developer
cd myapp

# Sync local environment (creates .env)
sync-env myapp local --project-id=your-project-id

# Sync dev environment (creates .env.dev)
sync-env myapp dev --project-id=your-project-id

# Sync staging environment (creates .env.stg)
sync-env myapp stg --project-id=your-project-id

# Sync production environment (creates .env.prd)
sync-env myapp prd --project-id=your-project-id

# Push existing .env to Secret Manager (initial setup)
# Note: Non-local environments require confirmation
sync-env myapp stg --project-id=your-project-id --push

# Check for keys in .env that are missing from .env.example
sync-env --check-example
```

**Environment-Specific Files**: The tool automatically creates the correct file for each environment:
- `local` → `.env`
- `dev` → `.env.dev`
- `stg` → `.env.stg`
- `pre` → `.env.pre`
- `prd` → `.env.prd`

**Safety Feature**: Pushing to non-local environments (dev, stg, pre, prd) requires explicit confirmation. You must type `yes` to proceed. This prevents accidental overwrites of production secrets.

**Per-Project Requirements**: Each project only needs a `.env.example` file. The `sync-env` tool is installed globally once.

### CI/CD Integration
```bash
# In deployment script - install and use sync-env
uv tool install git+https://github.com/ellierider/sync-env
sync-env myapp prd \
    --project-id=your-project-id \
    --env-path=/var/www/myapp/.env \
    --example-path=/var/www/myapp/.env.example
```

### Validating .env.example

Keep your `.env.example` file up to date with the `--check-example` flag. This is useful for ensuring documentation stays current as projects evolve:

```bash
# Check default .env against .env.example
sync-env --check-example

# Check environment-specific files
sync-env --check-example --env-path .env.dev
sync-env --check-example --env-path .env.prd
```

**What it does:**
- Compares keys in `.env` (or specified file) against `.env.example`
- Lists any keys that exist in the env file but are missing from the example file
- Shows truncated values for context (first 50 characters)
- Doesn't require app name, environment, or project-id (works offline)

**Example output:**
```
🔍 Checking for keys in .env that are missing from .env.example...

⚠️  Found 2 key(s) in .env that are missing from .env.example:

  - NEW_API_KEY=abc123...
  - FEATURE_FLAG=true

💡 Consider adding these keys to .env.example to keep it up to date.
```

**Use cases:**
- Pre-commit validation to ensure `.env.example` stays current
- Onboarding checklist: verify new developers have all required keys
- Documentation maintenance: find undocumented environment variables

### Creating Individual Secrets
```bash
# Create a new secret
echo -n "secret_value" | gcloud secrets create myapp-prd-API_KEY --data-file=-

# Update existing secret
echo -n "new_value" | gcloud secrets versions add myapp-prd-API_KEY --data-file=-
```

## Setup Requirements

1. **Google Cloud SDK** installed on all developer machines
2. **Python 3.13+** and `uv` tool installer:
```bash
   # Install uv (if not already installed)
   curl -LsSf https://astral.sh/uv/install.sh | sh

   # Install sync-env globally
   uv tool install git+https://github.com/ellierider/sync-env
```
3. **Authentication** via one of:
   - `gcloud auth application-default login` (for developers)
   - Service account key (for servers/CI)
   - Workload Identity (for GKE)

4. **IAM Permissions**:
   - Developers: `roles/secretmanager.viewer` on local/dev/stg secrets
   - CI/CD: `roles/secretmanager.viewer` on pre/prd secrets
   - Admins: `roles/secretmanager.admin` for creating/updating secrets

## Certificate Distribution

For certificates and other files, use a two-part approach with **automatic file downloads**:

1. **Store certificate paths in .env variables** (managed by sync-env.py)
2. **Store actual certificate files as separate secrets** (managed via gcloud, downloaded automatically)

### Certificate Path Variables with @file Marker

Mark certificate paths in `.env.example` with the `# @file` comment:

```env
# Certificate paths (relative to project root)
# @file
SSL_CERT_PATH=storage/fake-cert.txt
# @file
SSL_KEY_PATH=storage/fake-key.txt
# @file
SSL_CA_PATH=storage/fake-ca.txt
```

**Important Rules:**
- Variables marked with `# @file` **must** end with `_PATH`
- The script will automatically download files from Secret Manager when syncing
- Secret names are derived by: removing `_PATH`, converting to lowercase, replacing `_` with `-`
  - Example: `SSL_CERT_PATH` → `{app}-{env}-ssl-cert`

### Automatic File Downloads

When you run `sync-env.py`, the script automatically:
1. Detects variables marked with `# @file`
2. Derives the Secret Manager secret name from the variable name
3. Downloads the file to the path specified in the variable value
4. Creates directories automatically if they don't exist
5. Prompts before overwriting existing files

Example:
```bash
sync-env secretsdemo local --project-id=your-gcp-project
```

Output:
```
📁 Found 3 file path variables
📥 Downloading file secrets...
  📁 Created directory: storage
  ✓ Downloaded SSL_KEY_PATH to storage/fake-key.txt
  ✓ Downloaded SSL_CERT_PATH to storage/fake-cert.txt
  ✓ Downloaded SSL_CA_PATH to storage/fake-ca.txt
```

### Uploading Certificate Files

Upload certificate files manually using gcloud (one-time setup per environment):

```bash
# Upload certificate files
gcloud secrets create secretsdemo-prd-ssl-cert \
    --project=your-project-id \
    --data-file=storage/fake-cert.txt

gcloud secrets create secretsdemo-prd-ssl-key \
    --project=your-project-id \
    --data-file=storage/fake-key.txt

gcloud secrets create secretsdemo-prd-ssl-ca \
    --project=your-project-id \
    --data-file=storage/fake-ca.txt
```

### Complete Workflow

1. Add certificate path variables to `.env.example` with `# @file` markers
2. Upload certificate files to Secret Manager using gcloud (one-time per environment)
3. Run `sync-env app env --project-id=xxx` to:
   - Sync environment variable paths
   - **Automatically download** certificate files
4. Application reads certificate paths from `.env` and loads files from those paths

## Installation

### For Developers

Install `sync-env` globally once:

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install sync-env as a global tool
uv tool install git+https://github.com/ellierider/sync-env

# Or from local clone
git clone https://github.com/ellierider/sync-env
cd sync-env
uv tool install .
```

### For CI/CD

```bash
# In deployment script
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install git+https://github.com/ellierider/sync-env
sync-env myapp prd --project-id=xxx
```

### Google Cloud CLI

```bash
# Mac:
brew install google-cloud-sdk

# Linux:
curl https://sdk.cloud.google.com | bash

# Authenticate
gcloud auth application-default login
```
