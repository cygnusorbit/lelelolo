import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { currencyLabel, emptyChoice, emptyGroup, MAX_OPTION_CHOICES, MAX_OPTION_GROUPS, optionPicks, type ChoiceDraft, type GroupDraft } from '@lelelolo/types';
import { Button, Card, Chip, TextField, ToggleSwitch } from '@lelelolo/ui';

type Props = { groups: readonly GroupDraft[]; currency: string | null; disabled: boolean; onChange: (groups: GroupDraft[]) => void };

/** Options of one item: groups of choices (Pick one or Pick several), each choice with its own extra price. */
export const OptionsEditor = ({ groups, currency, disabled, onChange }: Props) => {
  const t = useT();
  const setGroup = (gi: number, next: Partial<GroupDraft>) => onChange(groups.map((g, i) => (i === gi ? { ...g, ...next } : g)));
  const setChoice = (gi: number, ci: number, next: Partial<ChoiceDraft>) => setGroup(gi, { choices: (groups[gi]?.choices ?? []).map((c, i) => (i === ci ? { ...c, ...next } : c)) });
  return (
    <View style={{ gap: spacing.md }}>
      <Text style={{ ...nativeText.h3 }}>{t('opt.title')}</Text>
      <Text style={{ ...nativeText.caption }}>{t('opt.help')}</Text>
      {groups.map((g, gi) => (
        <Card key={gi}>
          <TextField label={t('opt.group')} value={g.title} onChangeText={(title) => setGroup(gi, { title })} maxLength={60} />
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {optionPicks.map((p) => <Chip key={p} label={t(p === 'one' ? 'opt.one' : 'opt.several')} selected={g.pick === p} onPress={() => setGroup(gi, { pick: p })} />)}
          </View>
          {g.choices.map((c, ci) => (
            <View key={ci} style={{ gap: spacing.sm }}>
              <TextField label={t('opt.choice', { n: ci + 1 })} value={c.title} onChangeText={(title) => setChoice(gi, ci, { title })} maxLength={60} />
              <TextField kind="money" currency={currency ?? undefined} label={t('opt.extra', { currency: currencyLabel(currency) })} value={c.extra} onChangeText={(extra) => setChoice(gi, ci, { extra })} keyboardType="decimal-pad" />
              <ToggleSwitch label={t('opt.available')} value={c.available} onValueChange={(available) => setChoice(gi, ci, { available })} />
              {g.choices.length > 1 ? <Button label={t('opt.removeChoice')} variant="secondary" disabled={disabled} onPress={() => setGroup(gi, { choices: g.choices.filter((_, i) => i !== ci) })} /> : null}
            </View>
          ))}
          {g.choices.length < MAX_OPTION_CHOICES ? <Button label={t('opt.addChoice')} variant="secondary" disabled={disabled} onPress={() => setGroup(gi, { choices: [...g.choices, emptyChoice] })} /> : null}
          <Button label={t('opt.removeGroup')} variant="secondary" disabled={disabled} onPress={() => onChange(groups.filter((_, i) => i !== gi))} />
        </Card>
      ))}
      {groups.length < MAX_OPTION_GROUPS ? <Button label={t('opt.addGroup')} variant="secondary" disabled={disabled} onPress={() => onChange([...groups, emptyGroup])} /> : null}
    </View>
  );
};
