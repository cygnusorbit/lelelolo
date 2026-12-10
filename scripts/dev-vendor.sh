#!/usr/bin/env bash
# Starts the vendor app's own Metro server on port 8081 (the customer app uses 8082). Run on the Mac, not in the VM:
#   bash scripts/dev-vendor.sh
set -euo pipefail
cd "$(dirname "$0")/../apps/vendor"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
exec npx expo start --dev-client --port 8081 --clear
