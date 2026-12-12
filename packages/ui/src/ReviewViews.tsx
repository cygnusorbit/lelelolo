import { useState, type ReactNode } from 'react';
import { Image, Pressable, Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, minHitArea, radius, scaledToText, sizes, spacing, textStyles } from '@lelelolo/tokens';
import {
  MAX_CUSTOMER_NOTE, MAX_REVIEW_BODY, MAX_REVIEW_PHOTOS, MAX_REVIEW_TAGS, ratingBarShares, reviewDateText, reviewReasonLabel, reviewReasons, reviewSortLabel, reviewSorts,
  reviewTagLabel, toggleReviewTag, topTags, type RatingStats, type ReviewDraft, type ReviewReason, type ReviewSort, type ReviewView,
} from '@lelelolo/types';
import { Button } from './Button';
import { Card } from './Card';
import { TextField } from './TextField';
import { ToggleSwitch } from './ToggleSwitch';
import { H2, Caption } from './Typography';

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
        <Text style={{ ...textStyles.h1, color: n <= value ? colors.warning : colors.border }}>★</Text>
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
        <Text style={{ ...textStyles.h1 }}>{stats.average === null ? '–' : (Math.round(stats.average * 10) / 10).toFixed(1)}</Text>
        <View>
          <StarRating value={stats.average ?? 0} />
          <Caption>{translate('review.count', { n: stats.count })}</Caption>
        </View>
      </View>
      {ratingBarShares(stats).map((b) => (
        <Pressable
          key={b.stars} accessibilityRole="button" accessibilityState={{ selected: stars === b.stars }} accessibilityLabel={`${translate('review.starsLabel', { n: b.stars })}: ${b.count}`}
          onPress={() => onStars(stars === b.stars ? null : b.stars)} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: minHitArea }}
        >
          <Text style={{ ...(stars === b.stars ? textStyles.h3 : textStyles.body), color: stars === b.stars ? colors.primaryInk : colors.text, minWidth: scaledToText(sizes.labelColumn / 2) }}>{b.stars} ★</Text>
          <View style={{ flex: 1, height: spacing.sm, backgroundColor: colors.border, borderRadius: radius.pill }}>
            <View style={{ width: `${Math.round(b.share * 100)}%`, height: spacing.sm, backgroundColor: stars === b.stars ? colors.primary : colors.warning, borderRadius: radius.pill }} />
          </View>
          <Text style={{ ...textStyles.caption, minWidth: spacing.xl, textAlign: 'right' }}>{b.count}</Text>
        </Pressable>
      ))}
      {tags.length > 0 ? (
        <View style={{ gap: spacing.sm }}>
          <Caption>{translate('review.topics')}</Caption>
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
      <Caption>{reviewDateText(review.createdAtMs)}</Caption>
    </View>
    <Caption>{review.reviewerReviewCount > 0 ? translate('review.reviewerCount', { name: review.reviewerName, n: review.reviewerReviewCount }) : review.reviewerName}</Caption>
    {review.hidden ? <Text style={{ ...textStyles.caption, color: colors.warning }}>{translate('review.hiddenNote')}</Text> : null}
    {review.body !== '' ? <Text style={{ ...textStyles.body }}>{review.body}</Text> : null}
    {review.tags.length > 0 ? <Caption>{review.tags.map(reviewTagLabel).join(' · ')}</Caption> : null}
    {review.photoUrls.length > 0 ? (
      <Wrap>
        {review.photoUrls.map((url, i) => <Image key={url} accessibilityLabel={translate('review.photoN', { n: i + 1 })} source={{ uri: url }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md }} />)}
      </Wrap>
    ) : null}
    {review.vendorReply ? (
      <View style={{ backgroundColor: colors.background, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <Text style={{ ...textStyles.label }}>{translate('review.shopReply')}</Text>
        <Text style={{ ...textStyles.body }}>{review.vendorReply}</Text>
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
    return <View style={{ gap: spacing.sm }}><H2>{translate('review.title')}</H2><Caption>{translate('review.none')}</Caption></View>;
  }
  return (
    <View style={{ gap: spacing.md }}>
      <H2>{translate('review.title')}</H2>
      <ReviewSummary stats={stats} stars={stars} onStars={onStars} tag={tag} onTag={onTag} />
      <View style={{ gap: spacing.sm }}>
        <Caption>{translate('review.sortBy')}</Caption>
        <Wrap>{reviewSorts.map((s) => <Button key={s} label={reviewSortLabel[s]} variant={s === sort ? 'primary' : 'secondary'} onPress={() => onSort(s)} />)}</Wrap>
        <ToggleSwitch label={translate('review.withPhotos')} value={withPhotos} onValueChange={onWithPhotos} />
      </View>
      {note ? <Text accessibilityLiveRegion="polite" style={{ ...textStyles.bodyMuted }}>{note}</Text> : null}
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
                  <Caption>{translate('review.reportWhy')}</Caption>
                  <Wrap>{reviewReasons.map((reason) => <Button key={reason} label={reviewReasonLabel[reason]} variant="secondary" onPress={() => { void report(r.id, reason); }} />)}</Wrap>
                  <Button label={translate('review.cancel')} variant="secondary" onPress={() => setReporting(null)} />
                </View>
              ) : null}
            </View>
          ) : undefined}
        />
      ))}
      {loading ? <Caption>{translate('common.loading')}</Caption> : null}
      {!loading && items.length === 0 && !error ? <Caption>{translate('review.noMatch')}</Caption> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...textStyles.error }}>{error}</Text> : null}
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
      <H2>{translate('review.write.title')}</H2>
      <Caption>{translate('review.write.public')}</Caption>
      <Text style={{ ...textStyles.h3 }}>{translate('review.write.rating')}</Text>
      <StarInput value={draft.rating} onChange={(rating) => onChange({ ...draft, rating })} disabled={busy} />
      <TextField label={translate('review.write.body')} value={draft.body} onChangeText={(body) => onChange({ ...draft, body })} maxLength={MAX_REVIEW_BODY} multiline />
      <Text style={{ ...textStyles.h3 }}>{translate('review.write.tags', { n: MAX_REVIEW_TAGS })}</Text>
      {tagCodes.map((code) => (
        <ToggleSwitch key={code} label={reviewTagLabel(code)} value={draft.tags.includes(code)} disabled={busy || (full && !draft.tags.includes(code))} onValueChange={() => onChange({ ...draft, tags: toggleReviewTag(draft.tags, code) })} />
      ))}
      <Text style={{ ...textStyles.h3 }}>{translate('review.write.photos', { n: MAX_REVIEW_PHOTOS })}</Text>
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
      {photoProblem ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...textStyles.error }}>{photoProblem ?? error}</Text> : null}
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
    <H2>{translate('rate.title')}</H2>
    <Caption>{translate('rate.private')}</Caption>
    <StarInput value={rating} onChange={onRating} disabled={busy} />
    <TextField label={translate('rate.note')} value={note} onChangeText={onNote} maxLength={MAX_CUSTOMER_NOTE} />
    {error ? <Text accessibilityLiveRegion="polite" style={{ ...textStyles.error }}>{error}</Text> : null}
    <Button label={translate('rate.save')} disabled={busy || rating < 1} onPress={onSubmit} />
  </Card>
);
