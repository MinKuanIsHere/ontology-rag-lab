#!/usr/bin/env bash
# Docker Compose wrapper for the pilot. Set SECRETS_DIR to the checkout that holds the local secrets
# file (never read here; Compose injects it). All data mounts point at this checkout.
#   SECRETS_DIR=/path/to/checkout studies/when_to_use_graph/dc.sh run --rm -T --no-deps lab python3 ...
set -euo pipefail
: "${SECRETS_DIR:?set SECRETS_DIR to the checkout that holds the local secrets file}"
PILOT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export PILOT_ROOT
case "${1:-}" in
  config) echo "refused: 'config' prints secrets" >&2; exit 2 ;;
esac
exec docker compose --project-directory "$SECRETS_DIR" -p pilot \
  -f "$PILOT_ROOT/docker-compose.yml" -f "$PILOT_ROOT/studies/when_to_use_graph/compose.pilot.yml" "$@"
