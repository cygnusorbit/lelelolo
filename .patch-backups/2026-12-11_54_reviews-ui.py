"""Phase 8d (part 1): shared review screens parts in packages/ui (stars, summary with bars and topics, review card, filtered list,
write-a-review card, rate-a-customer card) and their Thai/English text. TextField gets an optional multiline mode.
Follows: packages/ui/OrderViews.tsx (translate() inside shared components, tokens only), Card/Button/ToggleSwitch/TextField reuse (rules 4, 16).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_54_reviews-ui.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_54_reviews-ui")

VIEWS = r'''import { useState, type ReactNode } from 'react';
import { Image, Pressable, Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import {
  MAX_CUSTOMER_NOTE, MAX_REVIEW_BODY, MAX_REVIEW_PHOTOS, MAX_REVIEW_TAGS, ratingBarShares, reviewDateText, reviewReasonLabel, reviewReasons, reviewSortLabel, reviewSorts,
  reviewTagLabel, toggleReviewTag, topTags, type RatingStats, type ReviewDraft, type ReviewReason, type ReviewSort, type ReviewView,
} from '@lelelolo/types';
import { Button } from './Button';
import { Card } from './Card';
import { TextField } from './TextField';
import { ToggleSwitch } from './ToggleSwitch';

const Muted = ({ children }: { children: ReactNode }) => <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{children}</Text>;
const Heading = ({ children }: { children: ReactNode }) => <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{children}</Text>;
const Wrap = ({ children }: { children: ReactNode }) => <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>{children}</View>;

/** Read-only stars (whole numbers). */
export const StarRating = ({ value, size = fontSizes.body }: { value: number; size?: number }) => {
  const filled = Math.max(0, Math.min(5, Math.round(value)));
  return (
    <Text accessibilityLabel={translate('review.starsOf', { n: filled })} style={{ color: colors.warning, fontSize: size }}>
      {'★'.repeat(filled)}<Text style={{ color: colors.border }}>{'★'.repeat(5 - filled)}</Text>
    </Text>
  );
};

/** Five tappable stars. Tapping the chosen star again keeps it (a review needs at least one star). */
export const StarInput = ({ value, onChange, disabled = false }: { value: number; onChange: (n: number) => void; disabled?: boolean }) => (
  <View style={{ flexDirection: 'row', gap: spacing.xs }}>
    {[1, 2, 3, 4, 5].map((n) => (
      <Pressable
        key={n} accessibilityRole="button" accessibilityLabel={translate('review.starsLabel', { n })} accessibilityState={{ selected: n === value, disabled }}
        disabled={disabled} onPress={() => onChange(n)} style={{ minWidth: minHitArea, minHeight: minHitArea, alignItems: 'center', justifyContent: 'center' }}
      >
        <Text style={{ color: n <= value ? colors.warning : colors.border, fontSize: fontSizes.headline }}>★</Text>
      </Pressable>
    ))}
  </View>
);

export type ReviewSummaryProps = {
  stats: RatingStats;
  stars: number | null;
  onStars: (n: number | null) => void;
  tag: string | null;
  onTag: (code: string | null) => void;
};

/** The average, one bar per star count and the topics people mention. Tapping a bar or a topic filters the list below. */
export const ReviewSummary = ({ stats, stars, onStars, tag, onTag }: ReviewSummaryProps) => {
  const tags = topTags(stats);
  return (
    <Card>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
        <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{stats.average === null ? '–' : (Math.round(stats.average * 10) / 10).toFixed(1)}</Text>
        <View>
          <StarRating value={stats.average ?? 0} />
          <Muted>{translate('review.count', { n: stats.count })}</Muted>
        </View>
      </View>
      {ratingBarShares(stats).map((b) => (
        <Pressable
          key={b.stars} accessibilityRole="button" accessibilityState={{ selected: stars === b.stars }} accessibilityLabel={`${translate('review.starsLabel', { n: b.stars })}: ${b.count}`}
          onPress={() => onStars(stars === b.stars ? null : b.stars)} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: minHitArea }}
        >
          <Text style={{ color: stars === b.stars ? colors.primary : colors.text, fontSize: fontSizes.body, width: sizes.labelColumn / 2, fontWeight: stars === b.stars ? '700' : '400' }}>{b.stars} ★</Text>
          <View style={{ flex: 1, height: spacing.sm, backgroundColor: colors.border, borderRadius: radius.pill }}>
            <View style={{ width: `${Math.round(b.share * 100)}%`, height: spacing.sm, backgroundColor: stars === b.stars ? colors.primary : colors.warning, borderRadius: radius.pill }} />
          </View>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption, minWidth: spacing.xl, textAlign: 'right' }}>{b.count}</Text>
        </Pressable>
      ))}
      {tags.length > 0 ? (
        <View style={{ gap: spacing.sm }}>
          <Muted>{translate('review.topics')}</Muted>
          <Wrap>
            {tags.map((t) => <Button key={t.code} label={`${reviewTagLabel(t.code)} (${t.count})`} variant={tag === t.code ? 'primary' : 'secondary'} onPress={() => onTag(tag === t.code ? null : t.code)} />)}
          </Wrap>
        </View>
      ) : null}
    </Card>
  );
};

export type ReviewCardItem = ReviewView & { photoUrls: readonly string[] };

/** One review: stars, who and when, the text, topics, photos and the shop's public reply. `footer` holds the buttons for the screen. */
export const ReviewCard = ({ review, footer }: { review: ReviewCardItem; footer?: ReactNode }) => (
  <Card>
    <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: spacing.sm }}>
      <StarRating value={review.rating} size={fontSizes.title} />
      <Muted>{reviewDateText(review.createdAtMs)}</Muted>
    </View>
    <Muted>{review.reviewerReviewCount > 0 ? translate('review.reviewerCount', { name: review.reviewerName, n: review.reviewerReviewCount }) : review.reviewerName}</Muted>
    {review.hidden ? <Text style={{ color: colors.warning, fontSize: fontSizes.caption }}>{translate('review.hiddenNote')}</Text> : null}
    {review.body !== '' ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{review.body}</Text> : null}
    {review.tags.length > 0 ? <Muted>{review.tags.map(reviewTagLabel).join(' · ')}</Muted> : null}
    {review.photoUrls.length > 0 ? (
      <Wrap>
        {review.photoUrls.map((url, i) => <Image key={url} accessibilityLabel={translate('review.photoN', { n: i + 1 })} source={{ uri: url }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md }} />)}
      </Wrap>
    ) : null}
    {review.vendorReply ? (
      <View style={{ backgroundColor: colors.background, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <Text style={{ color: colors.text, fontSize: fontSizes.caption, fontWeight: '700' }}>{translate('review.shopReply')}</Text>
        <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{review.vendorReply}</Text>
      </View>
    ) : null}
    {footer}
  </Card>
);

export type ReviewListProps = {
  items: readonly ReviewCardItem[];
  stats: RatingStats;
  loading: boolean;
  error: string | null;
  hasMore: boolean;
  onLoadMore: () => void;
  sort: ReviewSort; onSort: (s: ReviewSort) => void;
  stars: number | null; onStars: (n: number | null) => void;
  withPhotos: boolean; onWithPhotos: (on: boolean) => void;
  tag: string | null; onTag: (code: string | null) => void;
  /** Leave out when signed out: the helpful and report buttons are hidden. Resolves to an error text, or null when it worked. */
  onHelpful?: (review: ReviewCardItem) => Promise<string | null>;
  onReport?: (reviewId: string, reason: ReviewReason) => Promise<string | null>;
};

/** A shop's public reviews with sorting and filters (stars, with photos, topic). */
export const ReviewList = (props: ReviewListProps) => {
  const { items, stats, loading, error, hasMore, onLoadMore, sort, onSort, stars, onStars, withPhotos, onWithPhotos, tag, onTag, onHelpful, onReport } = props;
  const [reporting, setReporting] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);

  const helpful = async (r: ReviewCardItem) => { if (onHelpful) setNote(await onHelpful(r)); };
  const report = async (id: string, reason: ReviewReason) => {
    if (!onReport) return;
    const problem = await onReport(id, reason);
    setNote(problem ?? translate('review.reported'));
    setReporting(null);
  };

  if (stats.count === 0 && items.length === 0 && !loading && !error) {
    return <View style={{ gap: spacing.sm }}><Heading>{translate('review.title')}</Heading><Muted>{translate('review.none')}</Muted></View>;
  }
  return (
    <View style={{ gap: spacing.md }}>
      <Heading>{translate('review.title')}</Heading>
      <ReviewSummary stats={stats} stars={stars} onStars={onStars} tag={tag} onTag={onTag} />
      <View style={{ gap: spacing.sm }}>
        <Muted>{translate('review.sortBy')}</Muted>
        <Wrap>{reviewSorts.map((s) => <Button key={s} label={reviewSortLabel[s]} variant={s === sort ? 'primary' : 'secondary'} onPress={() => onSort(s)} />)}</Wrap>
        <ToggleSwitch label={translate('review.withPhotos')} value={withPhotos} onValueChange={onWithPhotos} />
      </View>
      {note ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{note}</Text> : null}
      {items.map((r) => (
        <ReviewCard
          key={r.id} review={r}
          footer={onHelpful || onReport ? (
            <View style={{ gap: spacing.sm }}>
              <Wrap>
                {onHelpful ? <Button label={translate('review.helpfulCount', { n: r.helpfulCount })} variant={r.votedByMe ? 'primary' : 'secondary'} onPress={() => { void helpful(r); }} /> : null}
                {onReport ? <Button label={translate('review.report')} variant="secondary" onPress={() => setReporting(reporting === r.id ? null : r.id)} /> : null}
              </Wrap>
              {reporting === r.id ? (
                <View style={{ gap: spacing.sm }}>
                  <Muted>{translate('review.reportWhy')}</Muted>
                  <Wrap>{reviewReasons.map((reason) => <Button key={reason} label={reviewReasonLabel[reason]} variant="secondary" onPress={() => { void report(r.id, reason); }} />)}</Wrap>
                  <Button label={translate('review.cancel')} variant="secondary" onPress={() => setReporting(null)} />
                </View>
              ) : null}
            </View>
          ) : undefined}
        />
      ))}
      {loading ? <Muted>{translate('common.loading')}</Muted> : null}
      {!loading && items.length === 0 && !error ? <Muted>{translate('review.noMatch')}</Muted> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {hasMore && !loading ? <Button label={translate('review.more')} variant="secondary" onPress={onLoadMore} /> : null}
    </View>
  );
};

export type WriteReviewCardProps = {
  draft: ReviewDraft;
  onChange: (next: ReviewDraft) => void;
  tagCodes: readonly string[];
  /** Opens the camera or library; resolves to a picture address or null when cancelled. */
  pickPhoto: () => Promise<string | null>;
  onSubmit: () => void;
  busy: boolean;
  error: string | null;
};

/** The form a customer fills after a finished order: stars, text, topics (slide toggles) and photos. */
export const WriteReviewCard = ({ draft, onChange, tagCodes, pickPhoto, onSubmit, busy, error }: WriteReviewCardProps) => {
  const [photoProblem, setPhotoProblem] = useState<string | null>(null);
  const addPhoto = async () => {
    setPhotoProblem(null);
    try {
      const uri = await pickPhoto();
      if (uri && draft.photoUris.length < MAX_REVIEW_PHOTOS) onChange({ ...draft, photoUris: [...draft.photoUris, uri] });
    } catch {
      setPhotoProblem(translate('review.write.photoFailed'));
    }
  };
  const full = draft.tags.length >= MAX_REVIEW_TAGS;
  return (
    <Card>
      <Heading>{translate('review.write.title')}</Heading>
      <Muted>{translate('review.write.public')}</Muted>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{translate('review.write.rating')}</Text>
      <StarInput value={draft.rating} onChange={(rating) => onChange({ ...draft, rating })} disabled={busy} />
      <TextField label={translate('review.write.body')} value={draft.body} onChangeText={(body) => onChange({ ...draft, body })} maxLength={MAX_REVIEW_BODY} multiline />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{translate('review.write.tags', { n: MAX_REVIEW_TAGS })}</Text>
      {tagCodes.map((code) => (
        <ToggleSwitch key={code} label={reviewTagLabel(code)} value={draft.tags.includes(code)} disabled={busy || (full && !draft.tags.includes(code))} onValueChange={() => onChange({ ...draft, tags: toggleReviewTag(draft.tags, code) })} />
      ))}
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{translate('review.write.photos', { n: MAX_REVIEW_PHOTOS })}</Text>
      {draft.photoUris.length > 0 ? (
        <Wrap>
          {draft.photoUris.map((uri, i) => (
            <View key={uri} style={{ gap: spacing.xs }}>
              <Image accessibilityLabel={translate('review.photoN', { n: i + 1 })} source={{ uri }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md }} />
              <Button label={translate('review.write.removePhoto', { n: i + 1 })} variant="secondary" disabled={busy} onPress={() => onChange({ ...draft, photoUris: draft.photoUris.filter((u) => u !== uri) })} />
            </View>
          ))}
        </Wrap>
      ) : null}
      {draft.photoUris.length < MAX_REVIEW_PHOTOS ? <Button label={translate('review.write.addPhoto')} variant="secondary" disabled={busy} onPress={() => { void addPhoto(); }} /> : null}
      {photoProblem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{photoProblem ?? error}</Text> : null}
      <Button label={busy ? translate('review.write.posting') : translate('review.write.submit')} disabled={busy || draft.rating < 1} onPress={onSubmit} />
    </Card>
  );
};

export type RateCustomerCardProps = {
  rating: number; note: string;
  onRating: (n: number) => void; onNote: (t: string) => void;
  onSubmit: () => void; busy: boolean; error: string | null;
};

/** The shop's private rating of a customer after a finished job. */
export const RateCustomerCard = ({ rating, note, onRating, onNote, onSubmit, busy, error }: RateCustomerCardProps) => (
  <Card>
    <Heading>{translate('rate.title')}</Heading>
    <Muted>{translate('rate.private')}</Muted>
    <StarInput value={rating} onChange={onRating} disabled={busy} />
    <TextField label={translate('rate.note')} value={note} onChangeText={onNote} maxLength={MAX_CUSTOMER_NOTE} />
    {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
    <Button label={translate('rate.save')} disabled={busy || rating < 1} onPress={onSubmit} />
  </Card>
);
'''

p.create("packages/ui/src/ReviewViews.tsx", VIEWS)
p.replace_once("packages/ui/src/index.ts", "export * from './OrderViews';\n", "export * from './OrderViews';\nexport * from './ReviewViews';\n")

T = "packages/ui/src/TextField.tsx"
p.replace_once(T, "  maxLength?: number;\n};", "  maxLength?: number;\n  /** A taller box that wraps long text (for example a review). */\n  multiline?: boolean;\n};")
p.replace_once(T, "export const TextField = ({ label, value, onChangeText, error, keyboardType, placeholder, maxLength }: TextFieldProps) => (", "export const TextField = ({ label, value, onChangeText, error, keyboardType, placeholder, maxLength, multiline = false }: TextFieldProps) => (")
p.replace_once(T, "      maxLength={maxLength}\n      style={{ minHeight: minHitArea, borderWidth", "      maxLength={maxLength}\n      multiline={multiline}\n      textAlignVertical={multiline ? 'top' : undefined}\n      style={{ minHeight: multiline ? minHitArea * 2 : minHitArea, ...(multiline ? { paddingVertical: spacing.sm } : {}), borderWidth")

add = p.add
for k, en, th in [
    ('review.title', 'Reviews', 'รีวิว'),
    ('review.none', 'No reviews yet.', 'ยังไม่มีรีวิว'),
    ('review.noMatch', 'No reviews match these filters.', 'ไม่มีรีวิวที่ตรงกับตัวกรอง'),
    ('review.count', '{{n}} reviews', '{{n}} รีวิว'),
    ('review.starsOf', 'Rating: {{n}} out of 5', 'คะแนน {{n}} จาก 5'),
    ('review.starsLabel', '{{n}} stars', '{{n}} ดาว'),
    ('review.topics', 'What people mention', 'สิ่งที่ลูกค้าพูดถึง'),
    ('review.sortBy', 'Sort by', 'เรียงตาม'),
    ('review.withPhotos', 'Only reviews with photos', 'เฉพาะรีวิวที่มีรูปภาพ'),
    ('review.reviewerCount', '{{name}} · {{n}} reviews', '{{name}} · {{n}} รีวิว'),
    ('review.shopReply', 'Reply from the shop', 'ตอบกลับจากร้าน'),
    ('review.helpfulCount', 'Helpful ({{n}})', 'เป็นประโยชน์ ({{n}})'),
    ('review.report', 'Report', 'รายงาน'),
    ('review.reportWhy', 'Why are you reporting this review?', 'ทำไมคุณจึงรายงานรีวิวนี้'),
    ('review.reported', 'Thanks. Our team will take a look.', 'ขอบคุณ ทีมงานจะตรวจสอบ'),
    ('review.cancel', 'Cancel', 'ยกเลิก'),
    ('review.more', 'Show more reviews', 'ดูรีวิวเพิ่มเติม'),
    ('review.hiddenNote', 'This review was hidden by our team.', 'ทีมงานซ่อนรีวิวนี้แล้ว'),
    ('review.photoN', 'Photo {{n}}', 'รูปที่ {{n}}'),
    ('review.write.title', 'How was the service?', 'บริการเป็นอย่างไรบ้าง'),
    ('review.write.public', 'Your review is public. Only your first name is shown.', 'รีวิวของคุณเป็นสาธารณะ แสดงเฉพาะชื่อแรกของคุณ'),
    ('review.write.rating', 'Your rating', 'คะแนนของคุณ'),
    ('review.write.body', 'Your review (optional)', 'รีวิวของคุณ (ไม่บังคับ)'),
    ('review.write.tags', 'What went well? (up to {{n}})', 'อะไรที่ทำได้ดี (สูงสุด {{n}})'),
    ('review.write.photos', 'Photos (up to {{n}})', 'รูปภาพ (สูงสุด {{n}})'),
    ('review.write.addPhoto', 'Add a photo', 'เพิ่มรูป'),
    ('review.write.removePhoto', 'Remove photo {{n}}', 'ลบรูปที่ {{n}}'),
    ('review.write.submit', 'Post review', 'โพสต์รีวิว'),
    ('review.write.posting', 'Posting…', 'กำลังโพสต์…'),
    ('review.write.photoFailed', 'Could not add that photo. Please try again.', 'เพิ่มรูปนั้นไม่ได้ กรุณาลองอีกครั้ง'),
    ('review.write.thanks', 'Thank you for your review!', 'ขอบคุณสำหรับรีวิว'),
    ('review.write.yours', 'Your review', 'รีวิวของคุณ'),
    ('rate.title', 'Rate this customer', 'ให้คะแนนลูกค้า'),
    ('rate.private', 'Private: only you and our team can see this.', 'เป็นส่วนตัว: เห็นเฉพาะคุณและทีมงาน'),
    ('rate.note', 'Note (optional)', 'บันทึก (ไม่บังคับ)'),
    ('rate.save', 'Save rating', 'บันทึกคะแนน'),
    ('rate.done', 'You rated this customer. Thank you.', 'คุณให้คะแนนลูกค้าคนนี้แล้ว ขอบคุณ'),
]:
    add(k, en, th)
p.finish()
print("\n".join(p.notes) if p.notes else "ok")
