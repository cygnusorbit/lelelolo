import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("screen-safe-area")
F = "packages/ui/src/ToggleSwitch.tsx"

# Root cause: Screen had no safe-area padding, so screens without a native header (Look Around) drew under the status bar.
p.replace_once(F,
    "import { Animated, Pressable, ScrollView, Text, View } from 'react-native';\n",
    "import { Animated, Pressable, ScrollView, Text, View } from 'react-native';\nimport { SafeAreaView } from 'react-native-safe-area-context';\n")
p.replace_once(F,
    "  if (scroll) return <ScrollView style={{ flex: 1, backgroundColor: colors.background }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>{body}</ScrollView>;\n"
    "  return <View style={{ flex: 1, backgroundColor: colors.background, padding: spacing.lg, gap: spacing.md }}>{body}</View>;\n",
    "  // Top edge only: under a native header the inset is 0, without a header it clears the status bar and notch.\n"
    "  if (scroll) return <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.background }}><ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>{body}</ScrollView></SafeAreaView>;\n"
    "  return <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.background }}><View style={{ flex: 1, padding: spacing.lg, gap: spacing.md }}>{body}</View></SafeAreaView>;\n")
p.replace_once("packages/ui/package.json",
    '    "react": "*",\n    "react-native": "*"\n  },',
    '    "react": "*",\n    "react-native": "*",\n    "react-native-safe-area-context": "*"\n  },')
p.replace_once("package-lock.json",
    '      "peerDependencies": {\n        "react": "*",\n        "react-native": "*"\n      }\n    },\n    "packages/vendor-core"',
    '      "peerDependencies": {\n        "react": "*",\n        "react-native": "*",\n        "react-native-safe-area-context": "*"\n      }\n    },\n    "packages/vendor-core"')
p.apply()
