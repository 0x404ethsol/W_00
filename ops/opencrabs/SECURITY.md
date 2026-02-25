# OpenCrabs Local Security Guardrails

## Non-negotiable controls

- No public port publishing in compose.
- No Docker socket mount.
- Run with `read_only`, dropped caps, and `no-new-privileges`.
- Keep all messaging channels disabled until allowlists are configured.
- Keep approval mode strict/manual; do not enable yolo mode for production workflows.

## Secrets handling

- Secrets live only in `/Users/0x404/Documents/Woo/ops/opencrabs/keys.toml`.
- Enforce `chmod 600` on keys and config files.
- Never store real keys in tracked files.
- Rotate keys immediately if leaked.

## Rotation checklist

1. Revoke compromised key/token at provider.
2. Generate replacement key/token.
3. Update `keys.toml` locally.
4. Restart OpenCrabs container.
5. Validate with smoke test and inspect logs for auth errors.

## Incident response

1. Stop container: `docker stop opencrabs-hardened`.
2. Revoke affected keys/tokens.
3. Inspect local logs and shell history.
4. Rotate all related secrets before restart.
