"""Top margin fix. Screen added a safe-area top gap even under a native header (double gap), and the Look Around
filters Modal had no safe area at all (text under the clock). Follows: packages/ui Screen, tokens only."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("2026-12-11_69_top-margin")
U = "packages/ui/src/ToggleSwitch.tsx"
p.replace_once(U, """/** Pass `title` only when it adds something the native header does not already show (a screen without a header, a shop name). */
export const Screen = ({ title, children, scroll = false }: { title?: string; children?: React.ReactNode; scroll?: boolean }) => {""",
"""/** Pass `title` only when it adds something the native header does not already show (a screen without a header, a shop name).
 *  Pass `safeTop` only on a screen that has NO native header (it then clears the status bar and notch itself). */
export const Screen = ({ title, children, scroll = false, safeTop = false }: { title?: string; children?: React.ReactNode; scroll?: boolean; safeTop?: boolean }) => {""")
p.replace_once(U, """  // Top edge only: under a native header the inset is 0, without a header it clears the status bar and notch.
  if (scroll) return <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.background }}><ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>{body}</ScrollView></SafeAreaView>;
  return <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.background }}><View style={{ flex: 1, padding: spacing.lg, gap: spacing.md }}>{body}</View></SafeAreaView>;""",
"""  // Under a native header the header already clears the status bar, so a top inset here would double the gap.
  const edges = safeTop ? (['top'] as const) : ([] as const);
  if (scroll) return <SafeAreaView edges={edges} style={{ flex: 1, backgroundColor: colors.background }}><ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>{body}</ScrollView></SafeAreaView>;
  return <SafeAreaView edges={edges} style={{ flex: 1, backgroundColor: colors.background }}><View style={{ flex: 1, padding: spacing.lg, gap: spacing.md }}>{body}</View></SafeAreaView>;""")
p.replace_once("apps/customer/app/index.tsx", "<Screen title={t('c.home.title')}>", "<Screen title={t('c.home.title')} safeTop>")
F = "apps/customer/src/components/FilterPanel.tsx"
p.replace_once(F, "import { ScrollView, Text, View } from 'react-native';\n", "import { ScrollView, Text, View } from 'react-native';\nimport { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';\n")
p.replace_once(F, "  <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.xs }} style={{ backgroundColor: colors.background }}>",
"  // A Modal is its own root: it needs its own provider, and its content must clear the status bar and notch itself.\n  <SafeAreaProvider><SafeAreaView edges={['top', 'bottom']} style={{ flex: 1, backgroundColor: colors.background }}>\n  <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.xs }} style={{ backgroundColor: colors.background }}>")
p.apply()
