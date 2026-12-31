"""Patch 334, found in the Simulator: (1) on both Home screens the clock no longer runs over the content while scrolling: a strip in the Header colour stays
at the top; (2) the Rewards tab asks a visitor to sign in, like Activity and Messages (it was blank). Plan: section 19, Header; Rewards tab."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch('334_status_strip_guest_rewards')
u = 'packages/ui/src/HomeViews.tsx'
p.replace_once(u, "/** The coloured top of a home screen. It clears the status bar itself (home screens have no native header). Without",
"""/** The part of a home screen behind the clock and battery. First child of the home ScrollView, with stickyHeaderIndices={[0]}: it stays while the rest scrolls, so the clock is always readable. */
export const HomeStatusStrip = () => <View style={{ height: useSafeAreaInsets().top, backgroundColor: colors.header }} />;

/** The coloured top of a home screen, under HomeStatusStrip (which clears the status bar). Without""")
p.replace_once(u, """export const HomeHeader = ({ greeting, children }: { greeting?: string; children?: ReactNode }) => {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ backgroundColor: colors.header, paddingTop: insets.top + spacing.lg,""", """export const HomeHeader = ({ greeting, children }: { greeting?: string; children?: ReactNode }) => {
  return (
    <View style={{ backgroundColor: colors.header, paddingTop: spacing.lg,""")
for f, old, new in (
    ('apps/customer/app/(tabs)/index.tsx', "HomeHeader, HomeSheet, SearchBar }", "HomeHeader, HomeSheet, HomeStatusStrip, SearchBar }"),
    ('apps/vendor/app/(tabs)/index.tsx', "HomeHeader, HomeSheet, MenuGroup,", "HomeHeader, HomeSheet, HomeStatusStrip, MenuGroup,"),
):
    p.replace_once(f, old, new)
    p.replace_once(f, "<ScrollView style={{ flex: 1, backgroundColor: colors.header }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>\n",
        "<ScrollView stickyHeaderIndices={[0]} style={{ flex: 1, backgroundColor: colors.header }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>\n      <HomeStatusStrip />\n")
r = 'apps/customer/app/(tabs)/rewards.tsx'
p.replace_once(r, "import { useMemo, useState } from 'react';\n", "import { useRouter } from 'expo-router';\nimport { useMemo, useState } from 'react';\n")
p.replace_once(r, "import { Chip, HandymanInviteCard,", "import { Chip, EmptyState, HandymanInviteCard,")
p.replace_once(r, "  const apis = useApis();\n", "  const apis = useApis();\n  const router = useRouter();\n")
p.replace_once(r, "    <Screen scroll>\n", "    <Screen scroll>\n      {status === 'signed_out' ? <EmptyState title={t('home.signInTitle')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}\n")
p.replace_once('readme.txt', "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-31  Home of the customer and vendor apps: the clock stays readable while scrolling. Customer app, Rewards: a visitor is asked to sign in; the tab was blank (patch 334).\n", done_if='(patch 334)')
p.replace_once('docs/STATUS.md', "- Next for the look: Activity, Messages, Account, Rewards (blank for a guest today), Look Around,", "- Next for the look: Activity, Messages, Account, Rewards, Look Around,")
p.apply()
