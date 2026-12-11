"""Phase 8d (part 2): reviews in the customer app (shop reviews with filters, write a review after a done order) and the vendor app
(Reviews screen with public reply, private rating of a customer after a done order).
Follows: apps/customer/src/components pattern, hooks in packages/supabase (useVendorReviews, useShopReviews), UI parts from packages/ui/ReviewViews.tsx,
vendor Screens Stack in app/_layout.tsx. Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_55_reviews-apps.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_55_reviews-apps")

VENDOR_REVIEWS = r'''import { useState } from 'react';
import type { ReviewSort } from '@lelelolo/types';
import { ReviewList, type ReviewCardItem } from '@lelelolo/ui';
import type { ReviewReason } from '@lelelolo/types';
import { useApis, useAuth, useVendorReviews } from '../state/session';

/** A shop's public reviews on its page: sort, filter by stars, photos or topic, mark helpful, report. Voting and reporting need a signed-in customer. */
export const VendorReviews = ({ vendorId }: { vendorId: string }) => {
  const { status } = useAuth();
  const apis = useApis();
  const [sort, setSort] = useState<ReviewSort>('relevant');
  const [stars, setStars] = useState<number | null>(null);
  const [withPhotos, setWithPhotos] = useState(false);
  const [tag, setTag] = useState<string | null>(null);
  const reviews = useVendorReviews(vendorId, { sort, stars, withPhotos, tag });
  const signedIn = status === 'signed_in' && apis !== null;

  const helpful = async (item: ReviewCardItem): Promise<string | null> => {
    if (!apis) return null;
    const r = await apis.reviews.setHelpful(item.id, !item.votedByMe);
    if (!r.ok) return r.message;
    reviews.setVote(item.id, !item.votedByMe, r.data);
    return null;
  };
  const report = async (id: string, reason: ReviewReason): Promise<string | null> => {
    if (!apis) return null;
    const r = await apis.reviews.report(id, reason, '');
    return r.ok ? null : r.message;
  };

  return (
    <ReviewList
      items={reviews.items} stats={reviews.stats} loading={reviews.loading} error={reviews.error} hasMore={reviews.hasMore} onLoadMore={() => { void reviews.loadMore(); }}
      sort={sort} onSort={setSort} stars={stars} onStars={setStars} withPhotos={withPhotos} onWithPhotos={setWithPhotos} tag={tag} onTag={setTag}
      onHelpful={signedIn ? helpful : undefined} onReport={signedIn ? report : undefined}
    />
  );
};
'''

ORDER_REVIEW = r'''import { useEffect, useState } from 'react';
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
'''

RATE_CUSTOMER = r'''import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes } from '@lelelolo/tokens';
import { Card, RateCustomerCard } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Shown on a finished order: the shop's private rating of the customer, once per order. */
export const RateCustomer = ({ orderId }: { orderId: string }) => {
  const t = useT();
  const apis = useApis();
  const [rated, setRated] = useState<boolean | null>(null);
  const [rating, setRating] = useState(0);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.reviews.customerRated(orderId).then((r) => { if (alive && r.ok) setRated(r.data); });
    return () => { alive = false; };
  }, [apis, orderId]);

  const save = async () => {
    if (!apis || busy) return;
    setBusy(true); setError(null);
    const r = await apis.reviews.rateCustomer(orderId, rating, note);
    setBusy(false);
    if (r.ok) setRated(true); else setError(r.message);
  };

  if (rated === null) return null;
  if (rated) return <Card><Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('rate.done')}</Text></Card>;
  return <RateCustomerCard rating={rating} note={note} onRating={setRating} onNote={setNote} onSubmit={() => { void save(); }} busy={busy} error={error} />;
};
'''

REVIEWS_SCREEN = r'''import { Redirect } from 'expo-router';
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
'''

p.create("apps/customer/src/components/VendorReviews.tsx", VENDOR_REVIEWS)
p.create("apps/customer/src/components/OrderReview.tsx", ORDER_REVIEW)
p.create("apps/vendor/src/components/RateCustomer.tsx", RATE_CUSTOMER)
p.create("apps/vendor/app/reviews.tsx", REVIEWS_SCREEN)

# customer wiring
p.replace_once("apps/customer/src/state/session.ts", "useVendorLocation, useOrderPhotos } = kit;", "useVendorLocation, useOrderPhotos, useVendorReviews } = kit;")
p.replace_once("apps/customer/app/order/[vendorId].tsx", "import { useSearchCenter } from '../../src/state/useSearchCenter';\n", "import { useSearchCenter } from '../../src/state/useSearchCenter';\nimport { VendorReviews } from '../../src/components/VendorReviews';\n")
p.replace_once("apps/customer/app/order/[vendorId].tsx", "      <Button label={placing ? t('c.place.placing') : t('c.place.placeOrder')} onPress={place} disabled={!canPlace} />\n    </Screen>",
               "      <Button label={placing ? t('c.place.placing') : t('c.place.placeOrder')} onPress={place} disabled={!canPlace} />\n      <VendorReviews vendorId={vendorId} />\n    </Screen>")
p.replace_once("apps/customer/app/orders/[id].tsx", "import { currentPosition } from '../../src/state/device';\n", "import { OrderReview } from '../../src/components/OrderReview';\nimport { currentPosition } from '../../src/state/device';\n")
p.replace_once("apps/customer/app/orders/[id].tsx", "      {conversationId ? <Button label={t('c.order.chat')}", "      {order.status === 'done' ? <OrderReview orderId={order.id} /> : null}\n      {conversationId ? <Button label={t('c.order.chat')}")

# vendor wiring
p.replace_once("apps/vendor/src/state/AuthProvider.tsx", "useOrderPhotos, useCategories } = kit;", "useOrderPhotos, useCategories, useShopReviews } = kit;")
p.replace_once("apps/vendor/app/_layout.tsx", "          <Stack.Screen name=\"requests\" options={{ title: t('vh.requests') }} />\n", "          <Stack.Screen name=\"requests\" options={{ title: t('vh.requests') }} />\n          <Stack.Screen name=\"reviews\" options={{ title: t('review.title') }} />\n")
p.replace_once("apps/vendor/app/index.tsx", "        <Button label={t('vh.requestsNear')} onPress={() => router.push('/requests')} />\n", "        <Button label={t('vh.requestsNear')} onPress={() => router.push('/requests')} />\n        <Button label={t('review.title')} onPress={() => router.push('/reviews')} />\n")
p.replace_once("apps/vendor/app/orders/[id].tsx", "import { useLiveShare } from '../../src/state/useLiveShare';\n", "import { useLiveShare } from '../../src/state/useLiveShare';\nimport { RateCustomer } from '../../src/components/RateCustomer';\n")
p.replace_once("apps/vendor/app/orders/[id].tsx", "      {conversationId ? <Button label={t('vd.chatCustomer')}", "      {order.status === 'done' ? <RateCustomer orderId={order.id} /> : null}\n      {conversationId ? <Button label={t('vd.chatCustomer')}")

for k, en, th in [
    ('review.shop.empty', 'No reviews yet. They appear here after customers review finished orders.', 'ยังไม่มีรีวิว รีวิวจะแสดงที่นี่หลังจากลูกค้ารีวิวงานที่เสร็จแล้ว'),
    ('review.shop.replyLabel', 'Your reply (everyone can see it)', 'คำตอบของคุณ (ทุกคนมองเห็น)'),
    ('review.shop.send', 'Post reply', 'โพสต์คำตอบ'),
]:
    p.add(k, en, th)
p.finish()
print("\n".join(p.notes) if p.notes else "ok")
