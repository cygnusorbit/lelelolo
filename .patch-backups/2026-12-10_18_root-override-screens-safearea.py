import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

# expo-router sits at the repo root and resolves react-native-screens / safe-area-context from
# there, so the app-level pins alone leave root on 4.31.0 / 5.11.1. Force one SDK 52 copy of each.
p = Patch("root-override-screens-safearea")
p.replace_once(
    "package.json",
    '    "react-native-reanimated": "~3.16.1",\n',
    '    "react-native-reanimated": "~3.16.1",\n    "react-native-screens": "~4.4.0",\n    "react-native-safe-area-context": "4.12.0",\n',
)
p.apply()
