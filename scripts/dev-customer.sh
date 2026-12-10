#!/usr/bin/env bash
# Builds and runs the customer app as a native dev build (no Expo Go). Run on the Mac:
#   bash scripts/dev-customer.sh                 # Simulator
#   bash scripts/dev-customer.sh --device        # a connected iPhone (needs an Apple Developer team in Xcode)
set -euo pipefail
cd "$(dirname "$0")/../apps/customer"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
npx expo prebuild --platform ios
exec npx expo run:ios --port 8082 "$@"
