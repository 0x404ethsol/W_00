# Runtime Secrets

Do not store real secrets in tracked files.

## Google Tier 1 browsing key

At runtime on VPS, create this file and set strict permissions:

- Path: `/data/.openclaw/secrets/google_tier1_api_key`
- Permissions: `chmod 600 /data/.openclaw/secrets/google_tier1_api_key`

The control loop reads only the file presence/status and never logs the key value.

## Brave Search API key

At runtime on VPS, create this file and set strict permissions:

- Path: `/data/.openclaw/secrets/brave_api_key`
- Permissions: `chmod 600 /data/.openclaw/secrets/brave_api_key`

The control loop reads only the file presence/status and never logs the key value.
