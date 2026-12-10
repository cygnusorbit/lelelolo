import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

# expo-linking has a native iOS/Android module but is only a peer of expo-router, so autolinking
# skipped it in the vendor dev build ("Cannot find native module 'ExpoLinking'"). expo-constants is
# the other required peer. Declare both at the SDK 52 versions in each app.
# Also ignore the native folders that `expo run:ios` generates (managed workflow: regenerate, don't commit).
OLD = '    "expo-image-picker": "~16.0.3",\n    "expo-location": "~18.0.4",\n'
NEW = ('    "expo-constants": "~17.0.8",\n'
       '    "expo-image-picker": "~16.0.3",\n'
       '    "expo-linking": "~7.0.5",\n'
       '    "expo-location": "~18.0.4",\n')

p = Patch("declare-expo-linking-constants")
p.replace_once("apps/customer/package.json", OLD, NEW)
p.replace_once("apps/vendor/package.json", OLD, NEW)
p.replace_once(".gitignore", "*.tsbuildinfo\n", "*.tsbuildinfo\napps/*/ios/\napps/*/android/\n")
p.apply()
