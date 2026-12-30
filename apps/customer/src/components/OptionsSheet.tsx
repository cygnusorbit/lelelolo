import { useState } from 'react';
import { Modal, ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { choicesComplete, extrasMinor, formatMoney, pickChoice, type OfferFront } from '@lelelolo/types';
import { BottomSheet, Button, Chip, TranslatedText } from '@lelelolo/ui';

/** Choose the options of one item: Pick one groups must be answered, Pick several groups may stay empty. Shows the price with the choices. */
export const OptionsSheet = ({ item, onAdd, onClose }: { item: OfferFront; onAdd: (choiceIds: string[]) => void; onClose: () => void }) => {
  const t = useT();
  const [picked, setPicked] = useState<string[]>([]);
  return (
    <Modal visible transparent animationType="slide" onRequestClose={onClose}>
      <BottomSheet title={t('opt.choose')} closeLabel={t('common.cancel')} onClose={onClose} height="75%">
        <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>
          <TranslatedText style={{ ...nativeText.h2 }} text={item.title} />
          {item.options.map((g) => (
            <View key={g.id ?? g.title} style={{ gap: spacing.sm }}>
              <Text style={{ ...nativeText.h3 }}>{g.title}</Text>
              <Text style={{ ...nativeText.caption }}>{t(g.pick === 'one' ? 'opt.one' : 'opt.several')}</Text>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
                {g.choices.map((c) => {
                  const id = c.id;
                  if (id === undefined) return null;
                  return <Chip key={id} label={c.extraMinor > 0 ? `${c.title} +${formatMoney(c.extraMinor, item.currency)}` : c.title} disabled={!c.available} selected={picked.includes(id)} onPress={() => setPicked((p) => pickChoice(g, id, p))} />;
                })}
              </View>
            </View>
          ))}
          <Text style={{ ...nativeText.h1 }}>{formatMoney(item.payMinor + extrasMinor(item.options, picked), item.currency)}</Text>
          <Button label={t('opt.add')} disabled={!choicesComplete(item.options, picked)} onPress={() => onAdd(picked)} />
        </ScrollView>
      </BottomSheet>
    </Modal>
  );
};
