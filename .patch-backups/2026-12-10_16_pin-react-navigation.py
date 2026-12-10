import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

# expo-router 4.0.22 (published 2025-12-16) still imports 'query-string', which it expects to arrive
# through @react-navigation/core. Core dropped query-string in 7.23, and a fresh install resolved
# 7.25.1, so Metro failed with: Unable to resolve "query-string". Pin the whole React Navigation
# family to the newest releases published before expo-router 4.0.22, so they stay a compatible set.
p = Patch("pin-react-navigation")
p.replace_once(
    "package.json",
    '  "overrides": {\n    "react-native-reanimated": "~3.16.1"\n  },',
    '  "overrides": {\n'
    '    "react-native-reanimated": "~3.16.1",\n'
    '    "@react-navigation/core": "7.13.6",\n'
    '    "@react-navigation/native": "7.1.25",\n'
    '    "@react-navigation/routers": "7.5.2",\n'
    '    "@react-navigation/elements": "2.9.2",\n'
    '    "@react-navigation/native-stack": "7.8.6",\n'
    '    "@react-navigation/bottom-tabs": "7.8.12"\n'
    '  },',
)
p.apply()
