import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

# Root cause: babel-preset-expo (hoisted to the repo root) resolves 'expo-router' from its own
# location to decide whether to inline process.env.EXPO_ROUTER_APP_ROOT. expo-router was only
# installed under apps/customer and apps/vendor, so the preset could not see it and Metro failed
# with "First argument of require.context should be a string". Declaring it in the root package.json
# makes npm hoist one shared copy to the repo root, which fixes both apps.
p = Patch("hoist-expo-router")
p.replace_once(
    "package.json",
    '  "devDependencies": {\n    "turbo"',
    '  "dependencies": {\n    "expo-router": "~4.0.0"\n  },\n  "devDependencies": {\n    "turbo"',
)
p.apply()
