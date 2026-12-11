import { useState } from 'react';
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
