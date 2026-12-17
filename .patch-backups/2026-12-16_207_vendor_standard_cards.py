"""Patch 207: Vendor app follows the box standard (MASTER_PLAN section 16): cards use the shared Card (radius 16, padding 16), no literal sizes."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("207_vendor_standard_cards")
C = "apps/vendor/app/catalog.tsx"
p.replace_once(C, "import { Button, Chip, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';", "import { Button, Card, Chip, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';")
p.replace_once(C, "        <View key={`${o.title}-${i}`} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>", "        <Card key={`${o.title}-${i}`}>")
p.replace_once(C, "onPress={() => dispatch({ type: 'remove_offer', index: i })} />\n        </View>", "onPress={() => dispatch({ type: 'remove_offer', index: i })} />\n        </Card>")
S = "apps/vendor/app/schedule.tsx"
p.replace_once(S, "import { Button, Screen, ToggleSwitch } from '@lelelolo/ui';", "import { Button, Card, Screen, ToggleSwitch } from '@lelelolo/ui';")
p.replace_once(S, "          <View key={name} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>", "          <Card key={name}>")
p.replace_once(S, "save(copyDayToAll(state.schedule, weekday))} /> : null}\n          </View>\n        );", "save(copyDayToAll(state.schedule, weekday))} /> : null}\n          </Card>\n        );")
E = "apps/vendor/app/earnings.tsx"
p.replace_once(E, "import { colors, radius, spacing, nativeText } from '@lelelolo/tokens';", "import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';")
p.replace_once(E, "alignItems: 'flex-end', gap: 2, height: CHART_HEIGHT", "alignItems: 'flex-end', gap: spacing.xs, height: CHART_HEIGHT")
p.replace_once(E, "Math.max(h * CHART_HEIGHT, 2)", "Math.max(h * CHART_HEIGHT, sizes.borderThick)")
p.apply()
