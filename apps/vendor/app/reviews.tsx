import { Redirect } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { MAX_REVIEW_REPLY } from '@lelelolo/types';
import { Button, ReviewCard, Screen, TextField } from '@lelelolo/ui';
import { useApis, useAuth, useShopReviews } from '../src/state/AuthProvider';

/** The shop's own reviews, newest first. A shop can answer each review once, in public. */
export default function Reviews() {
  const t = useT();
  const { status } = useAuth();
  const apis = useApis();
  const { items, error, reload } = useShopReviews();
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [busyId, setBusyId] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  if (status === 'signed_out') return <Redirect href="/sign-in" />;

  const send = async (id: string) => {
    if (!apis || busyId) return;
    setBusyId(id); setProblem(null);
    const r = await apis.reviews.reply(id, drafts[id] ?? '');
    setBusyId(null);
    if (!r.ok) { setProblem(r.message); return; }
    await reload();
  };

  return (
    <Screen scroll>
      {items === null ? <Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? t('common.loading')}</Text> : null}
      {items !== null && items.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('review.shop.empty')}</Text> : null}
      {(items ?? []).map((r) => (
        <ReviewCard
          key={r.id} review={r}
          footer={r.vendorReply ? undefined : (
            <View style={{ gap: spacing.sm }}>
              <TextField label={t('review.shop.replyLabel')} value={drafts[r.id] ?? ''} onChangeText={(text) => setDrafts((d) => ({ ...d, [r.id]: text }))} maxLength={MAX_REVIEW_REPLY} multiline />
              <Button label={t('review.shop.send')} disabled={busyId !== null || (drafts[r.id] ?? '').trim() === ''} onPress={() => { void send(r.id); }} />
            </View>
          )}
        />
      ))}
      {problem ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem}</Text> : null}
    </Screen>
  );
}
