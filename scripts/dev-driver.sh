#!/usr/bin/env bash
# Starts the Driver app's own Metro server on port 8084 (vendor 8081, customer 8082, store 8083). Run on the Mac, not in the VM:
#   bash scripts/dev-driver.sh
set -euo pipefail
cd "$(dirname "$0")/../apps/driver"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
exec npx expo start --dev-client --port 8084 --clear
