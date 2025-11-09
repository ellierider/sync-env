#!/usr/bin/env python3
import os
import re
import argparse
from google.cloud import secretmanager
from google.api_core import exceptions

class EnvSyncer:
    def __init__(self, project_id):
        self.client = secretmanager.SecretManagerServiceClient()
        self.project_id = project_id

    def parse_env_file(self, filepath, detect_files=False):
        """Parse .env file and return dict of key-value pairs

        Args:
            filepath: Path to the .env file
            detect_files: If True, detect @file markers and return file keys

        Returns:
            If detect_files is False: dict of env vars
            If detect_files is True: tuple of (env_vars dict, set of file keys)
        """
        env_vars = {}
        file_keys = set()

        if not os.path.exists(filepath):
            return (env_vars, file_keys) if detect_files else env_vars

        with open(filepath, 'r') as f:
            lines = f.readlines()
            is_file_marker = False

            for line in lines:
                stripped = line.strip()

                # Check for @file marker
                if stripped == '# @file':
                    is_file_marker = True
                    continue

                # Skip other comments and empty lines
                if not stripped or stripped.startswith('#'):
                    continue

                # Handle KEY=VALUE format
                match = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$', stripped)
                if match:
                    key, value = match.groups()
                    # Remove quotes if present
                    value = value.strip('"\'')
                    env_vars[key] = value

                    # If this variable was marked with @file
                    if is_file_marker and detect_files:
                        # Validate that the variable ends with _PATH
                        if not key.endswith('_PATH'):
                            raise ValueError(f"Variable '{key}' is marked with @file but does not end with '_PATH'")
                        file_keys.add(key)
                        is_file_marker = False

        return (env_vars, file_keys) if detect_files else env_vars

    def get_secret_value(self, app_name, environment, key_name):
        """Fetch a secret value from Google Secret Manager"""
        secret_name = f"{app_name}-{environment}-{key_name}"
        resource_name = f"projects/{self.project_id}/secrets/{secret_name}/versions/latest"

        try:
            response = self.client.access_secret_version(request={"name": resource_name})
            return response.payload.data.decode('UTF-8')
        except exceptions.NotFound:
            return None
        except Exception as e:
            print(f"  ⚠ Error fetching {secret_name}: {e}")
            return None

    def download_file_secret(self, app_name, environment, variable_name, file_path):
        """Download a file from Secret Manager to the specified path

        Args:
            app_name: Application name
            environment: Environment name
            variable_name: Variable name (must end with _PATH)
            file_path: Destination file path

        Returns:
            True if downloaded successfully, False otherwise
        """
        # Derive secret name from variable name
        # Example: SSL_CERT_PATH -> ssl-cert
        if not variable_name.endswith('_PATH'):
            raise ValueError(f"Variable '{variable_name}' must end with '_PATH'")

        base_name = variable_name[:-5]  # Remove '_PATH' suffix
        secret_suffix = base_name.lower().replace('_', '-')
        secret_name = f"{app_name}-{environment}-{secret_suffix}"
        resource_name = f"projects/{self.project_id}/secrets/{secret_name}/versions/latest"

        try:
            # Fetch the file content from Secret Manager
            response = self.client.access_secret_version(request={"name": resource_name})
            file_content = response.payload.data

            # Check if file already exists
            if os.path.exists(file_path):
                # Prompt for confirmation
                response = input(f"  ⚠ File '{file_path}' already exists. Overwrite? (y/N): ")
                if response.lower() not in ['y', 'yes']:
                    print(f"  - Skipped {variable_name} (file exists)")
                    return False

            # Create directory if it doesn't exist
            dir_path = os.path.dirname(file_path)
            if dir_path and not os.path.exists(dir_path):
                os.makedirs(dir_path, exist_ok=True)
                print(f"  📁 Created directory: {dir_path}")

            # Write the file
            with open(file_path, 'wb') as f:
                f.write(file_content)

            print(f"  ✓ Downloaded {variable_name} to {file_path}")
            return True

        except exceptions.NotFound:
            print(f"  ⚠ File secret not found: {secret_name}")
            return False
        except Exception as e:
            print(f"  ⚠ Error downloading {secret_name}: {e}")
            return False

    def ensure_gitignore(self):
        """Ensure .gitignore exists and contains .env file patterns"""
        gitignore_path = ".gitignore"
        env_patterns = [
            ".env",
            ".env.dev",
            ".env.stg",
            ".env.pre",
            ".env.prd"
        ]

        # Read existing .gitignore if it exists
        existing_patterns = set()
        if os.path.exists(gitignore_path):
            with open(gitignore_path, 'r') as f:
                existing_patterns = set(line.strip() for line in f if line.strip() and not line.startswith('#'))

        # Check which patterns are missing
        missing_patterns = [p for p in env_patterns if p not in existing_patterns]

        if missing_patterns:
            # Append missing patterns to .gitignore
            mode = 'a' if os.path.exists(gitignore_path) else 'w'
            with open(gitignore_path, mode) as f:
                if mode == 'a':
                    # Ensure there's a newline before adding new content
                    f.write('\n')
                f.write('# Environment files (managed by sync-env)\n')
                for pattern in missing_patterns:
                    f.write(f'{pattern}\n')

            if os.path.exists(gitignore_path) and mode == 'a':
                print(f"  📝 Updated .gitignore with {len(missing_patterns)} env file patterns")
            else:
                print(f"  📝 Created .gitignore with {len(missing_patterns)} env file patterns")

    def sync_env(self, app_name, environment, env_path=".env", example_path=".env.example"):
        """Sync environment variables from Secret Manager"""
        print(f"🔄 Syncing {app_name}/{environment} environment variables...")

        # Step 0: Ensure .gitignore exists and has env patterns
        self.ensure_gitignore()

        # Step 1: Parse existing files
        example_vars, file_keys = self.parse_env_file(example_path, detect_files=True)
        current_vars = self.parse_env_file(env_path)

        if not example_vars:
            print(f"❌ No .env.example file found at {example_path}")
            return False

        print(f"📋 Found {len(example_vars)} keys in .env.example")
        if file_keys:
            print(f"📁 Found {len(file_keys)} file path variables")

        # Step 2: Add any missing keys from .env.example to current vars
        added_keys = []
        for key in example_vars:
            if key not in current_vars:
                current_vars[key] = example_vars[key]  # Use example value as default
                added_keys.append(key)

        if added_keys:
            print(f"➕ Added {len(added_keys)} new keys from .env.example: {', '.join(added_keys)}")

        # Step 3: Update values from Secret Manager
        updated_count = 0
        missing_secrets = []

        for key in current_vars:
            secret_value = self.get_secret_value(app_name, environment, key)

            if secret_value is not None:
                if current_vars[key] != secret_value:
                    current_vars[key] = secret_value
                    updated_count += 1
                    print(f"  ✓ Updated {key}")
                else:
                    print(f"  - {key} (unchanged)")
            else:
                missing_secrets.append(key)
                print(f"  ⚠ {key} not found in Secret Manager (keeping existing value)")

        # Step 4: Write updated .env file
        self.write_env_file(env_path, current_vars)

        # Step 5: Download file secrets
        downloaded_files = 0
        skipped_files = 0
        missing_files = 0

        if file_keys:
            print(f"\n📥 Downloading file secrets...")
            for key in file_keys:
                file_path = current_vars.get(key, '')
                if not file_path:
                    print(f"  ⚠ {key} has no path specified")
                    continue

                result = self.download_file_secret(app_name, environment, key, file_path)
                if result:
                    downloaded_files += 1
                elif os.path.exists(file_path):
                    skipped_files += 1
                else:
                    missing_files += 1

        # Summary
        print(f"\n📊 Summary:")
        print(f"  - Total keys: {len(current_vars)}")
        print(f"  - Updated from Secret Manager: {updated_count}")
        print(f"  - Missing in Secret Manager: {len(missing_secrets)}")

        if file_keys:
            print(f"  - Files downloaded: {downloaded_files}")
            if skipped_files > 0:
                print(f"  - Files skipped (already exist): {skipped_files}")
            if missing_files > 0:
                print(f"  - Files not found in Secret Manager: {missing_files}")

        if missing_secrets:
            print(f"\n⚠ Keys not in Secret Manager (using local/default values):")
            for key in missing_secrets:
                secret_name = f"{app_name}-{environment}-{key}"
                print(f"  - {key} (would be: {secret_name})")

        return True

    def write_env_file(self, filepath, env_vars):
        """Write environment variables to .env file"""
        with open(filepath, 'w') as f:
            for key, value in sorted(env_vars.items()):
                # Quote values that contain spaces or special characters
                if ' ' in value or '"' in value or "'" in value or '=' in value:
                    value = f'"{value}"'
                f.write(f"{key}={value}\n")
        print(f"💾 Saved to {filepath}")

    def check_example(self, env_path=".env", example_path=".env.example"):
        """Check for keys in .env that are missing from .env.example"""
        print(f"🔍 Checking for keys in {env_path} that are missing from {example_path}...")

        # Parse both files
        env_vars = self.parse_env_file(env_path)
        example_vars = self.parse_env_file(example_path)

        if not env_vars:
            print(f"❌ No .env file found at {env_path}")
            return False

        if not example_vars:
            print(f"❌ No .env.example file found at {example_path}")
            return False

        # Find keys in .env that are missing from .env.example
        missing_keys = sorted([key for key in env_vars if key not in example_vars])

        if not missing_keys:
            print(f"✅ All keys in {env_path} are present in {example_path}")
            return True

        # Display missing keys
        print(f"\n⚠️  Found {len(missing_keys)} key(s) in {env_path} that are missing from {example_path}:\n")
        for key in missing_keys:
            value = env_vars[key]
            # Show a preview of the value (truncated if too long)
            preview = value if len(value) <= 50 else value[:50] + "..."
            print(f"  - {key}={preview}")

        print(f"\n💡 Consider adding these keys to {example_path} to keep it up to date.")

        return True

    def push_env(self, app_name, environment, env_path=".env"):
        """Push local .env values to Secret Manager (for initial setup)"""
        env_vars = self.parse_env_file(env_path)

        if not env_vars:
            print(f"❌ No .env file found at {env_path}")
            return False

        # Require confirmation for non-local environments
        if environment != 'local':
            print(f"⚠️  WARNING: You are about to push {len(env_vars)} variables to {environment.upper()} environment!")
            print(f"   App: {app_name}")
            print(f"   Environment: {environment}")
            print(f"   Project: {self.project_id}")
            response = input(f"\n   Are you sure you want to continue? (yes/NO): ")
            if response.lower() != 'yes':
                print(f"❌ Push cancelled")
                return False

        print(f"📤 Pushing {len(env_vars)} variables to Secret Manager...")

        for key, value in env_vars.items():
            secret_id = f"{app_name}-{environment}-{key}"
            parent = f"projects/{self.project_id}"

            try:
                # Try to create the secret
                secret = {"replication": {"automatic": {}}}
                self.client.create_secret(
                    request={
                        "parent": parent,
                        "secret_id": secret_id,
                        "secret": secret
                    }
                )
                print(f"  ✓ Created secret: {secret_id}")
            except exceptions.AlreadyExists:
                print(f"  - Secret exists: {secret_id}")

            # Add the secret version (update the value)
            secret_name = f"{parent}/secrets/{secret_id}"
            try:
                self.client.add_secret_version(
                    request={
                        "parent": secret_name,
                        "payload": {"data": value.encode("UTF-8")}
                    }
                )
                print(f"    ✓ Updated value")
            except Exception as e:
                print(f"    ❌ Error updating value: {e}")

        return True

def main():
    parser = argparse.ArgumentParser(description='Sync .env files with Google Secret Manager')
    parser.add_argument('app', nargs='?', help='Application name')
    parser.add_argument('environment', nargs='?', help='Environment (local/dev/stg/pre/prd)')
    parser.add_argument('--project-id', help='Google Cloud project ID')
    parser.add_argument('--env-path', default=None, help='Path to .env file (default: auto-detect based on environment)')
    parser.add_argument('--example-path', default='.env.example', help='Path to .env.example file')
    parser.add_argument('--push', action='store_true', help='Push local .env to Secret Manager')
    parser.add_argument('--check-example', action='store_true', help='List keys in .env that are missing from .env.example')

    args = parser.parse_args()

    # Handle --check-example flag (doesn't require app, environment, or project-id)
    if args.check_example:
        # Use default .env path if not specified
        env_path = args.env_path if args.env_path else '.env'
        # Create a minimal syncer instance (project_id not needed for check_example)
        syncer = EnvSyncer(project_id='dummy')
        syncer.check_example(env_path, args.example_path)
        return

    # For other operations, require app, environment, and project-id
    if not args.app or not args.environment:
        parser.error("app and environment are required unless using --check-example")
    if not args.project_id:
        parser.error("--project-id is required unless using --check-example")

    # Determine env file path based on environment if not explicitly provided
    if args.env_path is None:
        if args.environment == 'local':
            env_path = '.env'
        else:
            env_path = f'.env.{args.environment}'
    else:
        env_path = args.env_path

    # Set up authentication (uses default credentials)
    syncer = EnvSyncer(args.project_id)

    if args.push:
        syncer.push_env(args.app, args.environment, env_path)
    else:
        syncer.sync_env(args.app, args.environment, env_path, args.example_path)

if __name__ == "__main__":
    main()