import { useRouter } from 'expo-router';
import { useCallback } from 'react';
import type { PromoView } from '@lelelolo/types';

/** What happens when a promo is opened (Home carousel and the Offers page share this). Some actions need a signed-in person. */
export const usePromoOpen = (signedIn: boolean) => {
  const router = useRouter();
  return useCallback((p: PromoView) => {
    switch (p.action) {
      case 'look_around': router.push('/look-around'); return;
      case 'request_now': router.push(signedIn ? '/request/new' : '/sign-in'); return;
      case 'rewards': case 'invite': router.push('/rewards'); return;
      case 'affiliate': router.push(signedIn ? '/affiliate' : '/sign-in'); return;
      case 'category': router.push(p.categoryId ? { pathname: '/look-around', params: { category: p.categoryId } } : '/look-around'); return;
      default: {
        const unknown: never = p.action;
        return unknown;
      }
    }
  }, [router, signedIn]);
};
