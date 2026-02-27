#!/usr/bin/env bash
set -euo pipefail

HOST_ALIAS="${HOST_ALIAS:-woo-hostinger}"
TS_HOSTNAME="${TS_HOSTNAME:-woo-hostinger-vps}"
TS_EXTRA_FLAGS="${TS_EXTRA_FLAGS:-}"
SSH_BIN="${SSH_BIN:-ssh}"
REMOTE_COMMON="
set -euo pipefail
if ! command -v tailscale >/dev/null 2>&1; then
  curl -fsSL https://tailscale.com/install.sh | sh
fi
if command -v systemctl >/dev/null 2>&1; then
  systemctl enable --now tailscaled
fi
"

if [ -n "${TAILSCALE_AUTHKEY:-}" ]; then
  # Send authkey over stdin, never place it on command line.
  printf '%s' "${TAILSCALE_AUTHKEY}" | ${SSH_BIN} "${HOST_ALIAS}" "${REMOTE_COMMON}
read -r TS_AUTHKEY
tailscale up --authkey=\"\$TS_AUTHKEY\" --hostname='${TS_HOSTNAME}' --ssh --accept-routes=false ${TS_EXTRA_FLAGS}
unset TS_AUTHKEY
tailscale status --json | python3 -c 'import json,sys; o=json.load(sys.stdin); s=o.get(\"Self\",{}); print(json.dumps({\"hostname\":s.get(\"HostName\"),\"dnsname\":s.get(\"DNSName\"),\"tailscale_ips\":s.get(\"TailscaleIPs\",[]),\"online\":s.get(\"Online\")}, indent=2))'
"
else
  ${SSH_BIN} "${HOST_ALIAS}" "${REMOTE_COMMON}
tailscale up --hostname='${TS_HOSTNAME}' --ssh --accept-routes=false ${TS_EXTRA_FLAGS}
tailscale status --json | python3 -c 'import json,sys; o=json.load(sys.stdin); s=o.get(\"Self\",{}); print(json.dumps({\"hostname\":s.get(\"HostName\"),\"dnsname\":s.get(\"DNSName\"),\"tailscale_ips\":s.get(\"TailscaleIPs\",[]),\"online\":s.get(\"Online\")}, indent=2))'
"
fi
