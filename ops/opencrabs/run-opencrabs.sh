#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="/Users/0x404/Documents/Woo"
OPS_DIR="$ROOT_DIR/ops/opencrabs"
COMPOSE_FILE="$OPS_DIR/docker-compose.hardened.yml"
KEYS_FILE="$OPS_DIR/keys.toml"
CONFIG_FILE="$OPS_DIR/config.toml"

if [ ! -f "$KEYS_FILE" ]; then
  echo "Missing $KEYS_FILE"
  echo "Copy keys template first: cp $OPS_DIR/keys.toml.template $KEYS_FILE"
  exit 1
fi

chmod 600 "$KEYS_FILE"

if [ ! -f "$CONFIG_FILE" ]; then
  cp "$OPS_DIR/config.toml.template" "$CONFIG_FILE"
fi

chmod 600 "$CONFIG_FILE"

# Prevent accidental secret exposure via shell history.
export HISTFILE=/dev/null

# Start in hardened mode, no public ports.
docker compose -f "$COMPOSE_FILE" up --build -d

echo "OpenCrabs hardened container started."
