import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

# Root cause of the ERESOLVE after hoisting expo-router: expo-router has an optional peer on
# react-native-reanimated, and npm tried the newest release (4.x), which needs react-native 0.87+.
# Expo SDK 52 / react-native 0.76 uses reanimated ~3.16. The override pins that range without
# adding reanimated as a dependency of any app.
p = Patch("pin-reanimated-override")
p.replace_once(
    "package.json",
    '  "packageManager": "npm@10.9.9"\n}',
    '  "overrides": {\n    "react-native-reanimated": "~3.16.1"\n  },\n  "packageManager": "npm@10.9.9"\n}',
)
p.apply()
