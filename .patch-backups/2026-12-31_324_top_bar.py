"""Patch 324 - Kitchen / BackStore: the bar above the lists is drawn by the app, so Close Empty Tab is not cut off on the iPad. Needs patch 323.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_324_top_bar.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('324_top_bar')

p.create('apps/store/src/components/TopBar.tsx', '''import type { ReactNode } from 'react';
import { Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';

/**
 * The bar above the order lists: something on the left, the title in the middle, buttons on the right. On a narrow screen the left part moves under the title.
 * Drawn here and not by the system: the iPad's own bar keeps the first size of its buttons, so one that appears later is cut off.
 */
export const TopBar = ({ title, left, right, narrow }: { title: string; left: ReactNode; right: ReactNode; narrow: boolean }) => {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ paddingTop: insets.top, paddingLeft: insets.left, paddingRight: insets.right, backgroundColor: colors.background }}>
      <View style={{ minHeight: sizes.button, flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingHorizontal: spacing.md }}>
        {narrow ? null : <View style={{ flex: 1, alignItems: 'flex-start' }}>{left}</View>}
        <View style={{ flexShrink: 1, flexGrow: narrow ? 1 : 0 }}><Text accessibilityRole="header" numberOfLines={1} style={{ ...nativeText.h3 }}>{title}</Text></View>
        <View style={{ flex: narrow ? undefined : 1, flexDirection: 'row', justifyContent: 'flex-end', alignItems: 'center', gap: spacing.md }}>{right}</View>
      </View>
      {narrow && left ? <View style={{ alignItems: 'flex-start', paddingHorizontal: spacing.md }}>{left}</View> : null}
    </View>
  );
};
''')

p.replace_once('apps/store/app/index.tsx',
'''import { useState } from 'react';
import { Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeLists } from '@lelelolo/types';
''',
'''import { useState } from 'react';
import { Text, useWindowDimensions } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, sizes } from '@lelelolo/tokens';
import { isListOpen, storeLists } from '@lelelolo/types';
''')

p.replace_once('apps/store/app/index.tsx',
'''import { hasColumns, OrderLists, type ListTaps } from '../src/components/OrderLists';
import { useAuth, useStoreBoard } from '../src/state/AuthProvider';
''',
'''import { hasColumns, OrderLists, type ListTaps } from '../src/components/OrderLists';
import { TopBar } from '../src/components/TopBar';
import { useAuth, useStoreBoard } from '../src/state/AuthProvider';
''')

p.replace_once('apps/store/app/index.tsx',
'''  const closeEmpty = () => setTaps((all) => Object.fromEntries(Object.entries(all).filter(([list]) => !openAndEmpty.some((l) => l === list))));
  const inHeader = width >= sizes.pageNarrow; // on a phone the title needs that room, so the switch sits just under it
  const alarmSwitch = <ToggleSwitch label={t('store.alarm')} value={alarm} onValueChange={setAlarm} />;
  return (
    <>
      <Stack.Screen options={{ title: name, headerLeft: board && inHeader ? () => <View style={{ paddingHorizontal: spacing.md }}>{alarmSwitch}</View> : undefined, headerRight: () => (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
          {board && hasColumns(width) ? <Button size="small" variant="secondary" label={t('store.closeEmpty')} disabled={openAndEmpty.length === 0} onPress={closeEmpty} /> : null}
          <HeaderButton icon="settings-outline" label={t('plat.settings')} onPress={() => router.push('/settings')} />
        </View>
      ) }} />
      {board && !inHeader ? <View style={{ alignItems: 'flex-start', paddingHorizontal: spacing.md, backgroundColor: colors.background }}>{alarmSwitch}</View> : null}
      {board ? <OrderLists board={board} alarm={alarm} taps={taps} setTaps={setTaps} error={error} reload={reload} />
''',
'''  const closeEmpty = () => setTaps((all) => Object.fromEntries(Object.entries(all).filter(([list]) => !openAndEmpty.some((l) => l === list))));
  const right = (
    <>
      {board && hasColumns(width) ? <Button size="small" variant="secondary" label={t('store.closeEmpty')} disabled={openAndEmpty.length === 0} onPress={closeEmpty} /> : null}
      <HeaderButton icon="settings-outline" label={t('plat.settings')} onPress={() => router.push('/settings')} />
    </>
  );
  const left = board ? <ToggleSwitch label={t('store.alarm')} value={alarm} onValueChange={setAlarm} /> : null;
  return (
    <>
      <Stack.Screen options={{ title: name, header: () => <TopBar title={name} left={left} right={right} narrow={width < sizes.pageNarrow} /> }} />
      {board ? <OrderLists board={board} alarm={alarm} taps={taps} setTaps={setTaps} error={error} reload={reload} />
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patch 323).
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patches 323 and 324).
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322).
''')

p.apply()
