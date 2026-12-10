import type { ScheduleSlot } from '@lelelolo/types';
import { canGoOnline, publishBlockers, shouldGoOffline, type ApprovalState, type OfferDraft, type ShopDraft } from './shop';
import { normalizeSlots } from './schedule';

export type VendorState = ShopDraft & {
  approval: ApprovalState;
  online: boolean;
  lastActiveAtMs: number;
  notice: string | null; // last thing the vendor should be told (e.g. why going online failed)
};

export const initialVendorState = (nowMs: number): VendorState => ({
  shopName: '', categoryId: null, profilePhotoUri: null, offers: [], schedule: [],
  approval: 'draft', online: false, lastActiveAtMs: nowMs, notice: null,
});

export type VendorAction =
  | { type: 'set_name'; name: string }
  | { type: 'set_category'; categoryId: string }
  | { type: 'set_photo'; uri: string }
  | { type: 'add_offer'; offer: OfferDraft }
  | { type: 'toggle_offer'; index: number }
  | { type: 'remove_offer'; index: number }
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
    case 'set_photo': return { ...state, profilePhotoUri: action.uri };
    case 'add_offer': return { ...state, offers: [...state.offers, action.offer] };
    case 'toggle_offer':
      return { ...state, offers: state.offers.map((o, i) => (i === action.index ? { ...o, active: !o.active } : o)) };
    case 'remove_offer': return { ...state, offers: state.offers.filter((_, i) => i !== action.index) };
    case 'set_schedule': return { ...state, schedule: normalizeSlots(action.schedule) };
    case 'submit_for_approval': {
      const blockers = publishBlockers(state);
      if (blockers.length > 0) return { ...state, notice: 'Finish your shop details before sending for approval' };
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
        ? { ...state, online: false, notice: 'You were set offline after a period of inactivity' }
        : state;
    case 'clear_notice': return { ...state, notice: null };
  }
};
