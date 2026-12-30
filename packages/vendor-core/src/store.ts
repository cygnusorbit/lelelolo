import type { ScheduleSlot } from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { canGoOnline, isSameOffer, publishBlockers, shouldGoOffline, type ApprovalState, type OfferDraft, type ShopDraft } from './shop';
import { normalizeSlots } from './schedule';

export type VendorState = ShopDraft & {
  approval: ApprovalState;
  online: boolean;
  lastActiveAtMs: number;
  notice: string | null; // last thing the vendor should be told (e.g. why going online failed)
};

export const initialVendorState = (nowMs: number): VendorState => ({
  shopName: '', categoryId: null, profilePhotoUri: null, profilePhotoPath: null, location: null, offers: [], schedule: [],
  approval: 'draft', online: false, lastActiveAtMs: nowMs, notice: null,
});

/** What the server holds for this vendor (offers carry their ids). */
export type ServerShop = Pick<ShopDraft, 'shopName' | 'categoryId' | 'profilePhotoPath' | 'location' | 'offers' | 'schedule'> & { approval: ApprovalState; online: boolean };

/** True while nothing has been entered yet, so the server copy can be adopted without losing work. */
export const isBlankShop = (s: ShopDraft): boolean =>
  s.shopName.trim() === '' && s.categoryId === null && !s.profilePhotoUri && !s.profilePhotoPath && !s.location && s.offers.length === 0 && s.schedule.length === 0;

export type VendorAction =
  | { type: 'set_name'; name: string }
  | { type: 'set_category'; categoryId: string }
  | { type: 'set_photo'; uri: string }
  | { type: 'set_location'; lat: number; lng: number }
  | { type: 'photo_uploaded'; path: string }
  | { type: 'offers_loaded'; offers: readonly OfferDraft[] } // what the server holds now
  | { type: 'server_status'; approval: ApprovalState; online: boolean } // the server's current answer
  | { type: 'adopt_server'; shop: ServerShop } // load what is saved online into an empty shop
  | { type: 'add_offer'; offer: OfferDraft }
  | { type: 'change_offer'; before: OfferDraft; offer: OfferDraft }
  | { type: 'remove_offer'; offer: OfferDraft }
  | { type: 'set_schedule'; schedule: readonly ScheduleSlot[] }
  | { type: 'submit_for_approval' }
  | { type: 'set_approval'; approval: ApprovalState } // admin/server decides; used by sync and dev tools
  | { type: 'set_online'; online: boolean; nowMs: number }
  | { type: 'heartbeat'; nowMs: number }
  | { type: 'check_inactivity'; nowMs: number; limitMinutes: number }
  | { type: 'clear_notice' };

/** Any edit to an approved or pending shop sends it back to review only for fields customers see. Kept simple: edits keep approval. */
export const vendorReducer = (state: VendorState, action: VendorAction): VendorState => {
  switch (action.type) {
    case 'set_name': return { ...state, shopName: action.name };
    case 'set_category': return { ...state, categoryId: action.categoryId };
    case 'set_photo': return { ...state, profilePhotoUri: action.uri, profilePhotoPath: null };
    case 'set_location': return { ...state, location: { lat: action.lat, lng: action.lng } };
    case 'photo_uploaded': return { ...state, profilePhotoPath: action.path };
    case 'offers_loaded':
      // The server decides about saved items (they may have changed elsewhere); drafts it has not seen yet stay.
      return { ...state, offers: [...action.offers, ...state.offers.filter((o) => o.id === undefined)] };
    case 'server_status': return { ...state, approval: action.approval, online: action.approval === 'approved' && action.online, notice: state.notice };
    case 'adopt_server':
      return { ...state, ...action.shop, profilePhotoUri: null, notice: null, online: action.shop.approval === 'approved' && action.shop.online };
    case 'add_offer': return { ...state, offers: [...state.offers, action.offer] };
    case 'change_offer': return { ...state, offers: state.offers.map((o) => (isSameOffer(o, action.before) ? action.offer : o)) };
    case 'remove_offer': return { ...state, offers: state.offers.filter((o) => !isSameOffer(o, action.offer)) };
    case 'set_schedule': return { ...state, schedule: normalizeSlots(action.schedule) };
    case 'submit_for_approval': {
      const blockers = publishBlockers(state);
      if (blockers.length > 0) return { ...state, notice: translate('store.finishDetails') };
      if (state.approval === 'pending' || state.approval === 'approved') return state;
      return { ...state, approval: 'pending', notice: null };
    }
    case 'set_approval': return { ...state, approval: action.approval, online: action.approval === 'approved' ? state.online : false };
    case 'set_online': {
      if (!action.online) return { ...state, online: false, notice: null, lastActiveAtMs: action.nowMs };
      const check = canGoOnline(state.approval, publishBlockers(state));
      if (!check.ok) return { ...state, online: false, notice: check.reason };
      return { ...state, online: true, notice: null, lastActiveAtMs: action.nowMs };
    }
    case 'heartbeat': return state.online ? { ...state, lastActiveAtMs: action.nowMs } : state;
    case 'check_inactivity':
      return state.online && shouldGoOffline(state.lastActiveAtMs, action.nowMs, action.limitMinutes)
        ? { ...state, online: false, notice: translate('store.setOffline') }
        : state;
    case 'clear_notice': return { ...state, notice: null };
  }
};
