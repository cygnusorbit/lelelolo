#!/usr/bin/env bash
# Builds and runs the Driver app as a native dev build (no Expo Go). Run on the Mac, not in the VM:
#   bash scripts/dev-driver-build.sh                 # Simulator
#   bash scripts/dev-driver-build.sh --device        # a connected iPhone (needs an Apple Developer team in Xcode)
# After the first build, scripts/dev-driver.sh is enough to start its Metro server again.
set -euo pipefail
cd "$(dirname "$0")/../apps/driver"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
npx expo prebuild --platform ios
# npm install can move a package to another node_modules folder; this points the iOS project at the place where it is now.
(cd ios && LANG=en_US.UTF-8 pod install)
exec npx expo run:ios --port 8084 "$@"
