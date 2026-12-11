#!/usr/bin/env bash
# Builds and runs the vendor app as a native dev build (no Expo Go). Run on the Mac, not in the VM:
#   bash scripts/dev-vendor-build.sh                 # Simulator
#   bash scripts/dev-vendor-build.sh --device        # a connected iPhone (needs an Apple Developer team in Xcode)
# After the first build, scripts/dev-vendor.sh is enough to start its Metro server again.
set -euo pipefail
cd "$(dirname "$0")/../apps/vendor"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
npx expo prebuild --platform ios
exec npx expo run:ios --port 8081 "$@"
