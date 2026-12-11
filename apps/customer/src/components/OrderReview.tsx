import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { REVIEW_TAGS, emptyReviewDraft, type ReviewDraft } from '@lelelolo/types';
import { ReviewCard, WriteReviewCard } from '@lelelolo/ui';
import type { ReviewItem } from '@lelelolo/supabase';
import { choosePhoto } from '../state/device';
import { useApis, useAuth } from '../state/session';

/** Shown on a finished order: the form to write a review, or the review already written (with the shop's reply). */
export const OrderReview = ({ orderId }: { orderId: string }) => {
  const t = useT();
  const apis = useApis();
  const { userId } = useAuth();
  const [mine, setMine] = useState<ReviewItem | null | undefined>(undefined);
  const [codes, setCodes] = useState<readonly string[]>(REVIEW_TAGS);
  const [draft, setDraft] = useState<ReviewDraft>(emptyReviewDraft);
  const [busy, setBusy] = useState(false);
  const [thanks, setThanks] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void (async () => {
      const [r, c] = await Promise.all([apis.reviews.myReview(orderId), apis.reviews.tagCodes()]);
      if (!alive) return;
      if (r.ok) setMine(r.data); else setError(r.message);
      setCodes(c);
    })();
    return () => { alive = false; };
  }, [apis, orderId]);

  const submit = async () => {
    if (!apis || !userId || busy) return;
    setBusy(true); setError(null);
    const r = await apis.reviews.submit(userId, orderId, draft);
    if (!r.ok) { setBusy(false); setError(r.message); return; }
    const again = await apis.reviews.myReview(orderId);
    setBusy(false);
    if (again.ok) setMine(again.data);
    setThanks(true);
  };

  if (!apis) return null;
  if (mine === undefined) return error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null;
  if (mine) {
    return (
      <View style={{ gap: spacing.sm }}>
        <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('review.write.yours')}</Text>
        {thanks ? <Text accessibilityLiveRegion="polite" style={{ color: colors.success, fontSize: fontSizes.body }}>{t('review.write.thanks')}</Text> : null}
        <ReviewCard review={mine} />
      </View>
    );
  }
  return <WriteReviewCard draft={draft} onChange={setDraft} tagCodes={codes} pickPhoto={choosePhoto} onSubmit={() => { void submit(); }} busy={busy} error={error} />;
};
