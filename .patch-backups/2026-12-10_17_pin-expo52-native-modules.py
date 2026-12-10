import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

# react-native-screens and react-native-safe-area-context are required peers of expo-router but were
# not declared, so npm installed the newest releases (4.31.0 / 5.11.1). Those need a newer React
# Native than 0.76 and their native side must match Expo Go's SDK 52 build. Declare the versions listed
# in node_modules/expo/bundledNativeModules.json for SDK 52 in both apps.
p = Patch("pin-expo52-native-modules")
p.replace_once(
    "apps/customer/package.json",
    '    "react-native-maps": "1.18.0",\n    "react-native-url-polyfill"',
    '    "react-native-maps": "1.18.0",\n    "react-native-safe-area-context": "4.12.0",\n    "react-native-screens": "~4.4.0",\n    "react-native-url-polyfill"',
)
p.replace_once(
    "apps/vendor/package.json",
    '    "react-native": "0.76.5",\n    "react-native-url-polyfill"',
    '    "react-native": "0.76.5",\n    "react-native-safe-area-context": "4.12.0",\n    "react-native-screens": "~4.4.0",\n    "react-native-url-polyfill"',
)
p.apply()
