"""Patch 326 - Kitchen / BackStore: New order alarm shows a bell icon in place of its words (ToggleSwitch can show an icon); plan and changelog. Asked for by the user 2026-12-31. Needs patch 325.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_326_alarm_bell.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('326_alarm_bell')

p.replace_once('apps/store/app/index.tsx',
'''  );
  const left = board ? <ToggleSwitch label={t('store.alarm')} value={alarm} onValueChange={setAlarm} /> : null;
  return (
''',
'''  );
  const left = board ? <ToggleSwitch icon={alarm ? 'notifications' : 'notifications-off-outline'} label={t('store.alarm')} value={alarm} onValueChange={setAlarm} /> : null;
  return (
''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built with Manual (migration 0113), Auto is not built yet |
| **New order alarm** | Kitchen / BackStore: the slide toggle at the top left that turns the ringing for New orders off and on | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
| **Close Empty Tab** | Kitchen / BackStore in landscape: the button beside Settings that folds every empty list someone opened by hand | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
''',
'''| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built with Manual (migration 0113), Auto is not built yet |
| **New order alarm** | Kitchen / BackStore: the slide toggle at the top left that turns the ringing for New orders off and on, shown with a bell icon in place of the words | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
| **Close Empty Tab** | Kitchen / BackStore in landscape: the button beside Settings that folds every empty list someone opened by hand | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
''')

p.replace_once('packages/ui/src/ToggleSwitch.tsx',
'''import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';

''',
'''import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, type IconName } from './AppIcon';

''')

p.replace_once('packages/ui/src/ToggleSwitch.tsx',
'''  disabled?: boolean;
};
''',
'''  disabled?: boolean;
  /** Shows this icon in place of the text (a tight bar). The label is then only read out by a screen reader. */
  icon?: IconName;
};
''')

p.replace_once('packages/ui/src/ToggleSwitch.tsx',
'''/** Slide toggle. Used everywhere instead of check marks (project rule 4): filters, online/offline, settings. */
export const ToggleSwitch = ({ value, onValueChange, label, disabled = false }: ToggleSwitchProps) => {
  const x = useRef(new Animated.Value(value ? 1 : 0)).current;
''',
'''/** Slide toggle. Used everywhere instead of check marks (project rule 4): filters, online/offline, settings. */
export const ToggleSwitch = ({ value, onValueChange, label, disabled = false, icon }: ToggleSwitchProps) => {
  const x = useRef(new Animated.Value(value ? 1 : 0)).current;
''')

p.replace_once('packages/ui/src/ToggleSwitch.tsx',
'''    >
      <Text style={{ ...nativeText.body, flexShrink: 1 }}>{label}</Text>
      <Animated.View style={{ width: TRACK_W, height: TRACK_H, borderRadius: radius.pill, backgroundColor: trackColor, justifyContent: 'center' }}>
''',
'''    >
      {icon ? <AppIcon name={icon} size={sizes.tabIcon} color={value ? colors.primaryInk : colors.textMuted} /> : <Text style={{ ...nativeText.body, flexShrink: 1 }}>{label}</Text>}
      <Animated.View style={{ width: TRACK_W, height: TRACK_H, borderRadius: radius.pill, backgroundColor: trackColor, justifyContent: 'center' }}>
''')

p.replace_once('readme.txt',
'''  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patches 323 and 324).
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322).
  2026-12-31  Kitchen / BackStore: each list has a light background in the colour of its top line, open and folded (patch 321).
''',
'''  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patches 323 and 324).
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322). It shows a bell in place of the words, crossed out when off (patch 326).
  2026-12-31  Kitchen / BackStore: each list has a light background in the colour of its top line, open and folded (patch 321).
''')

p.apply()
