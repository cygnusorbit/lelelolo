import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { translate, useLanguage } from '@lelelolo/i18n';
import type { SupabaseClient } from '@supabase/supabase-js';
import { emptyRatingStats, seedCategories, unreadCount, type NotificationView, type ShopInviteView, type StoreBoardView, type CategoryInfo, type RatingStats, MAX_CHAT_PHOTOS, noBeta, type BetaInfo, type MessageView, type OpenRequestView, type OrderView, type RequestOfferView, type RequestView, type HomeApp, type InboxItem, type WidgetSetting } from '@lelelolo/types';
import { createChatApi, type ChatApi, type ChatLive } from './chat';
import { createShopApi, type ShopApi } from './shop';
import { createOrdersApi, type OrderDetail, type OrdersApi } from './orders';
import { createRequestsApi, type RequestsApi } from './requests';
import { createPhotosApi, type OrderPhoto, type PhotosApi } from './photos';
import { createTrackingApi, type LiveLocation, type TrackingApi } from './tracking';
import { createPlatformApi, type PlatformApi } from './platform';
import { createTrustApi, type TrustApi } from './trust';
import { createShopFrontApi, type ShopFrontApi } from './shopfront';
import { createDeliveryApi, type DeliveryApi } from './delivery';
import { createVerificationApi, type VerificationApi } from './verification';
import { createEarningsApi, type EarningsApi } from './earnings';
import { createAlertsApi, type AlertsApi } from './alerts';
import { createBetaApi, type BetaApi } from './beta';
import { createBillingApi, type BillingApi } from './billing';
import { createTranslateApi, type TranslateApi } from './translate';
import { createRewardsApi, type RewardsApi } from './rewards';
import { createVouchersApi, type VouchersApi } from './vouchers';
import { createAppearanceApi, type AppearanceApi } from './appearance';
import { createAffiliateApi, type AffiliateApi } from './affiliate';
import { createAccountApi, type AccountApi } from './account';
import { createCampaignApi, type CampaignApi } from './campaigns';
import { createTeamApi, type TeamApi } from './team';
import { createStoreApi, type StoreApi } from './store';
import { createReviewsApi, REVIEW_PAGE_SIZE, type ReviewItem, type ReviewQuery, type ReviewsApi } from './reviews';

export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi; requests: RequestsApi; photos: PhotosApi; tracking: TrackingApi; reviews: ReviewsApi; platform: PlatformApi; trust: TrustApi; shopFront: ShopFrontApi; delivery: DeliveryApi; rewards: RewardsApi; vouchers: VouchersApi; appearance: AppearanceApi; affiliate: AffiliateApi; account: AccountApi; campaigns: CampaignApi; verification: VerificationApi; earnings: EarningsApi; alerts: AlertsApi; beta: BetaApi; billing: BillingApi; translate: TranslateApi; team: TeamApi; store: StoreApi };

const REQUEST_POLL_MS = 4000;
const OPEN_REQUESTS_POLL_MS = 8000;
const STORE_POLL_MS = 5000;

/** The data hooks both apps use. `client` is null while Supabase is not configured: hooks then stay empty. */
export const createDataHooks = (getClient: () => SupabaseClient | null, getUserId: () => string | null) => {
  const useApis = (): Apis | null => {
    const client = getClient();
    // getUserId reads React context, so it may only run while rendering. The APIs ask for the user later (in an effect or a tap), so they read this copy.
    const userIdRef = useRef<string | null>(null);
    userIdRef.current = getUserId();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client), requests: createRequestsApi(client), photos: createPhotosApi(client), tracking: createTrackingApi(client), reviews: createReviewsApi(client), platform: createPlatformApi(client), trust: createTrustApi(client), shopFront: createShopFrontApi(client), delivery: createDeliveryApi(client), rewards: createRewardsApi(client), vouchers: createVouchersApi(client, () => userIdRef.current), appearance: createAppearanceApi(client), affiliate: createAffiliateApi(client), account: createAccountApi(client, () => userIdRef.current), campaigns: createCampaignApi(client), verification: createVerificationApi(client), earnings: createEarningsApi(client), alerts: createAlertsApi(client), beta: createBetaApi(client, () => userIdRef.current), billing: createBillingApi(client), translate: createTranslateApi(client), team: createTeamApi(client), store: createStoreApi(client) } : null), [client]);
  };

  /** A shop's public reviews with its numbers. Changing sort or filters starts again from the first page; late answers from an older choice are ignored. */
  const useVendorReviews = (vendorId: string | null, query: Omit<ReviewQuery, 'offset'>) => {
    const apis = useApis();
    const { sort, stars, withPhotos, tag } = query;
    const [items, setItems] = useState<ReviewItem[]>([]);
    const [stats, setStats] = useState<RatingStats>(emptyRatingStats);
    const [loading, setLoading] = useState(true);
    const [hasMore, setHasMore] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const latest = useRef(0);
    const fetchPage = useCallback(async (offset: number) => {
      if (!apis || !vendorId) { setLoading(false); return; }
      const mine = ++latest.current;
      const r = await apis.reviews.listReviews(vendorId, { sort, stars, withPhotos, tag, offset });
      if (mine !== latest.current) return;
      setLoading(false);
      if (!r.ok) { setError(r.message); return; }
      setError(null);
      setItems((cur) => (offset === 0 ? r.data : [...cur, ...r.data]));
      setHasMore(r.data.length >= REVIEW_PAGE_SIZE);
    }, [apis, vendorId, sort, stars, withPhotos, tag]);
    useEffect(() => { setLoading(true); void fetchPage(0); }, [fetchPage]);
    useEffect(() => {
      if (!apis || !vendorId) return undefined;
      let alive = true;
      void apis.reviews.stats(vendorId).then((r) => { if (alive && r.ok) setStats(r.data); });
      return () => { alive = false; };
    }, [apis, vendorId]);
    const loadMore = useCallback(() => fetchPage(items.length), [fetchPage, items.length]);
    const reload = useCallback(() => fetchPage(0), [fetchPage]);
    const setVote = useCallback((id: string, voted: boolean, count: number) => setItems((cur) => cur.map((i) => (i.id === id ? { ...i, votedByMe: voted, helpfulCount: count } : i))), []);
    return { items, stats, loading, error, hasMore, loadMore, reload, setVote };
  };

  /** The vendor's own published reviews (newest first), for the vendor app. */
  const useShopReviews = () => {
    const apis = useApis();
    const [items, setItems] = useState<ReviewItem[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.reviews.listForShop();
      if (r.ok) { setItems(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => { void reload(); }, [reload]);
    return { items, error, reload };
  };

  /** My notification centre, newest first, with the number not read yet. Reloads when the screen opens and on demand. */
  const useNotifications = () => {
    const apis = useApis();
    const [items, setItems] = useState<NotificationView[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.platform.listNotifications();
      if (r.ok) { setItems(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => { void reload(); }, [reload]);
    const markAllRead = useCallback(async () => {
      if (!apis) return;
      const r = await apis.platform.markRead();
      if (r.ok) setItems((cur) => (cur ? cur.map((n) => ({ ...n, read: true })) : cur)); else setError(r.message);
    }, [apis]);
    const remove = useCallback(async (id: string) => {
      if (!apis) return;
      const r = await apis.platform.deleteNotification(id);
      if (r.ok) setItems((cur) => (cur ? cur.filter((n) => n.id !== id) : cur)); else setError(r.message);
    }, [apis]);
    return { items, unread: items ? unreadCount(items) : 0, error, reload, markAllRead, remove };
  };

  /** All orders I can see, refreshed live. */
  const useOrders = () => {
    const apis = useApis();
    const [orders, setOrders] = useState<OrderView[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.orders.listOrders();
      if (r.ok) { setOrders(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { orders, error, reload, configured: apis !== null };
  };

  /** One order with its items, extra charges and chat id, refreshed live. */
  const useOrderDetail = (orderId: string) => {
    const apis = useApis();
    const [detail, setDetail] = useState<OrderDetail | null>(null);
    const [conversationId, setConversationId] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const [d, c] = await Promise.all([apis.orders.getOrder(orderId), apis.chat.conversationForOrder(orderId)]);
      if (d.ok) { setDetail(d.data); setError(null); } else setError(d.message);
      if (c.ok) setConversationId(c.data);
    }, [apis, orderId]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { detail, conversationId, error, reload };
  };

  /** Whether the beta is open, when it ends and the Founding vendor reward, loaded once. Until it arrives the beta is treated as closed. */
  const useBetaInfo = (): BetaInfo => {
    const apis = useApis();
    const [info, setInfo] = useState<BetaInfo>(noBeta);
    useEffect(() => {
      if (!apis) return;
      let alive = true;
      void apis.beta.info().then((r) => { if (alive && r.ok) setInfo(r.data); });
      return () => { alive = false; };
    }, [apis]);
    return info;
  };

  /** Messages of one chat: loads history, adds new ones live, and sends as me. */
  const useChat = (conversationId: string) => {
    const apis = useApis();
    const userId = getUserId();
    const [messages, setMessages] = useState<MessageView[]>([]);
    const [error, setError] = useState<string | null>(null);
    /** When the other person last read this chat, and whether they are typing now. */
    const [seenAtMs, setSeenAtMs] = useState<number | null>(null);
    const [otherTyping, setOtherTyping] = useState(false);
    const live = useRef<ChatLive | null>(null);
    const typingTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
    const seen = useRef(new Set<string>());
    const add = useCallback((m: MessageView) => {
      if (seen.current.has(m.id)) return;
      seen.current.add(m.id);
      setMessages((list) => [...list, m].sort((a, b) => a.createdAtMs - b.createdAtMs));
    }, []);
    useEffect(() => {
      if (!apis) return;
      let alive = true;
      seen.current = new Set();
      setMessages([]);
      setSeenAtMs(null); setOtherTyping(false);
      const refreshSeen = () => { void apis.chat.seenAt(conversationId).then((r) => { if (alive && r.ok) setSeenAtMs(r.data); }); };
      const channel = userId ? apis.chat.live(conversationId, userId, { onTyping: (typing) => { if (alive) setOtherTyping(typing); }, onSeen: refreshSeen }) : null;
      live.current = channel;
      // A new message from the other person is read at once while this chat is open: mark it and tell them.
      const onMessage = (m: MessageView) => {
        add(m);
        if (userId && m.senderId !== userId) { void apis.chat.markRead(conversationId, userId).then(() => channel?.announceSeen()); }
        refreshSeen();
      };
      const stop = apis.chat.subscribe(conversationId, onMessage);
      void apis.chat.listMessages(conversationId).then((r) => {
        if (!alive) return;
        if (r.ok) r.data.forEach(add); else setError(r.message);
      });
      refreshSeen();
      if (userId) void apis.chat.markRead(conversationId, userId).then(() => channel?.announceSeen());
      return () => {
        alive = false; stop(); live.current = null; channel?.stop();
        if (typingTimer.current) clearTimeout(typingTimer.current);
      };
    }, [apis, conversationId, userId, add]);
    /** Call on every keystroke: shares "typing" with the other person and clears it a few seconds after the last key. */
    const typing = useCallback((on: boolean) => {
      live.current?.setTyping(on);
      if (typingTimer.current) clearTimeout(typingTimer.current);
      if (on) typingTimer.current = setTimeout(() => live.current?.setTyping(false), 4000);
    }, []);
    /** Resolves to an error message, or null when sent. */
    const send = useCallback(async (text: string): Promise<string | null> => {
      if (!apis || !userId) return translate('err.signInFirst');
      const r = await apis.chat.send(conversationId, userId, text);
      if (!r.ok) return r.message;
      add(r.data);
      return null;
    }, [apis, userId, conversationId, add]);
    /** Uploads a photo from this device and sends it as a message. Resolves to an error message, or null when sent. */
    const sendPhoto = useCallback(async (uri: string): Promise<string | null> => {
      if (!apis || !userId) return translate('err.signInFirst');
      const up = await apis.photos.uploadChatPhoto(conversationId, uri);
      if (!up.ok) return up.message;
      const r = await apis.chat.sendImage(conversationId, userId, up.data);
      if (!r.ok) return r.message;
      add(r.data);
      return null;
    }, [apis, userId, conversationId, add]);
    /** Uploads up to four photos from this device and sends them as one message with an optional caption. Resolves to an error message, or null when sent. */
    const sendPhotos = useCallback(async (uris: readonly string[], caption: string): Promise<string | null> => {
      if (!apis || !userId) return translate('err.signInFirst');
      if (uris.length > MAX_CHAT_PHOTOS) return translate('chat.maxPhotos', { n: MAX_CHAT_PHOTOS });
      const paths: string[] = [];
      for (const uri of uris) {
        const up = await apis.photos.uploadChatPhoto(conversationId, uri);
        if (!up.ok) return up.message;
        paths.push(up.data);
      }
      const r = await apis.chat.sendImages(conversationId, userId, paths, caption);
      if (!r.ok) return r.message;
      add(r.data);
      return null;
    }, [apis, userId, conversationId, add]);
    /** Turns a stored photo path into a link the picture can load from. */
    const photoUrl = useCallback(async (path: string): Promise<string | null> => (apis ? apis.photos.chatPhotoUrl(path) : null), [apis]);
    return { messages, send, sendPhoto, sendPhotos, photoUrl, error, userId, seenAtMs, otherTyping, typing };
  };

  /** Categories from Supabase, or the built-in starting list when it is not configured or cannot be reached. */
  const useCategories = (): { categories: readonly CategoryInfo[]; source: 'live' | 'sample' } => {
    const apis = useApis();
    const { language } = useLanguage();
    const [live, setLive] = useState<CategoryInfo[] | null>(null);
    useEffect(() => {
      if (!apis) return;
      let alive = true;
      void apis.shop.listCategories().then((r) => { if (alive && r.ok && r.data.length > 0) setLive(r.data); });
      return () => { alive = false; };
    }, [apis, language]);
    return live ? { categories: live, source: 'live' } : { categories: seedCategories, source: 'sample' };
  };

  /** One "Request now" for the customer: the request and the offers coming in, refreshed live and by polling as a safety net. */
  const useRequest = (requestId: string) => {
    const apis = useApis();
    const [request, setRequest] = useState<RequestView | null>(null);
    const [offers, setOffers] = useState<RequestOfferView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const [r, o] = await Promise.all([apis.requests.getRequest(requestId), apis.requests.offersFor(requestId)]);
      if (r.ok) { setRequest(r.data); setError(null); } else setError(r.message);
      if (o.ok) setOffers(o.data);
    }, [apis, requestId]);
    useEffect(() => {
      void reload();
      if (!apis) return undefined;
      const stop = apis.requests.subscribe(requestId, () => { void reload(); });
      const timer = setInterval(() => { void reload(); }, REQUEST_POLL_MS);
      return () => { stop(); clearInterval(timer); };
    }, [apis, requestId, reload]);
    return { request, offers, error, reload, apis };
  };

  /** The signed-in customer's own requests. Refresh with reload. */
  const useMyRequests = () => {
    const apis = useApis();
    const userId = getUserId();
    const [requests, setRequests] = useState<RequestView[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis || !userId) return;
      const r = await apis.requests.listMyRequests(userId);
      if (r.ok) { setRequests(r.data); setError(null); } else setError(r.message);
    }, [apis, userId]);
    useEffect(() => { void reload(); }, [reload]);
    return { requests, error, reload, configured: apis !== null };
  };

  /** For vendors: requests near them that they can answer, refreshed by polling. */
  const useOpenRequests = (enabled: boolean) => {
    const apis = useApis();
    const [requests, setRequests] = useState<OpenRequestView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.requests.openForVendor();
      if (r.ok) { setRequests(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => {
      if (!enabled) { setRequests([]); return undefined; }
      void reload();
      const timer = setInterval(() => { void reload(); }, OPEN_REQUESTS_POLL_MS);
      return () => clearInterval(timer);
    }, [enabled, reload]);
    return { requests, error, reload, apis };
  };

  /** The vendor's live position for an order, or null when none is shared. */
  const useVendorLocation = (orderId: string, enabled: boolean) => {
    const apis = useApis();
    const [location, setLocation] = useState<LiveLocation | null>(null);
    useEffect(() => {
      if (!apis || !enabled) { setLocation(null); return undefined; }
      let alive = true;
      void apis.tracking.getLocation(orderId).then((r) => { if (alive && r.ok) setLocation(r.data); });
      const stop = apis.tracking.subscribe(orderId, (l) => { if (alive) setLocation(l); });
      return () => { alive = false; stop(); };
    }, [apis, orderId, enabled]);
    return location;
  };

  /** Photos on an order (proof, before, after), refreshed with the order. */
  const useOrderPhotos = (orderId: string) => {
    const apis = useApis();
    const [photos, setPhotos] = useState<OrderPhoto[]>([]);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.photos.listOrderPhotos(orderId);
      if (r.ok) setPhotos(r.data);
    }, [apis, orderId]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { photos, reload, apis };
  };

  /** The Address details of a delivery, refreshed with the order. `details` is undefined until the first answer; `enabled` false asks nothing. */
  const useOrderAddress = (orderId: string, enabled: boolean) => {
    const apis = useApis();
    const [details, setDetails] = useState<string | null | undefined>(undefined);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis || !enabled) return;
      const r = await apis.orders.address(orderId);
      if (r.ok) { setDetails(r.data); setError(null); } else setError(r.message);
    }, [apis, orderId, enabled]);
    useEffect(() => {
      void reload();
      return apis && enabled ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, enabled, reload]);
    return { details, error, reload };
  };

  /** The messages inbox. The Messages tab calls reload each time it comes into view. */
  const useInbox = () => {
    const apis = useApis();
    const userId = getUserId();
    const [items, setItems] = useState<InboxItem[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      // Only a signed-in person has an inbox (the database refuses guests); signed out there is nothing to load and nothing went wrong.
      if (!apis || !userId) { setItems(null); setError(null); return; }
      const r = await apis.chat.inbox();
      if (r.ok) { setItems(r.data); setError(null); } else setError(r.message);
    }, [apis, userId]);
    useEffect(() => { void reload(); }, [reload]);
    return { items, error, reload, configured: apis !== null };
  };

  /** Home-screen widget settings set by the admin. null until loaded, and when not connected or the request fails: the app then shows its built-in list. */
  const useHomeWidgets = (app: HomeApp): WidgetSetting[] | null => {
    const apis = useApis();
    const [settings, setSettings] = useState<WidgetSetting[] | null>(null);
    useEffect(() => {
      if (!apis) return undefined;
      let alive = true;
      void apis.appearance.homeWidgets(app).then((r) => { if (alive && r.ok) setSettings(r.data); });
      return () => { alive = false; };
    }, [apis, app]);
    return settings;
  };

  /**
   * Kitchen / BackStore: the shop's order lists, asked again every few seconds (Shop staff cannot read the orders table, so there is no live channel).
   * `board` is undefined until the first answer and null when this person has no shop to work for; then `invites` holds the shops that invited them. The last good lists stay when a request fails.
   */
  const useStoreBoard = () => {
    const apis = useApis();
    const userId = getUserId();
    const [board, setBoard] = useState<StoreBoardView | null | undefined>(undefined);
    const [invites, setInvites] = useState<ShopInviteView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const latest = useRef(0);
    const reload = useCallback(async () => {
      if (!apis || !userId) return;
      const mine = ++latest.current;
      const r = await apis.store.board();
      const forMe = r.ok && r.data === null ? await apis.store.invitesForMe() : null;
      if (mine !== latest.current) return;
      if (!r.ok) { setError(r.message); return; }
      setBoard(r.data);
      setInvites(forMe?.ok ? forMe.data : []);
      setError(forMe && !forMe.ok ? forMe.message : null);
    }, [apis, userId]);
    useEffect(() => {
      latest.current += 1;
      setBoard(undefined); setInvites([]); setError(null);
      void reload();
      const timer = setInterval(() => { void reload(); }, STORE_POLL_MS);
      return () => clearInterval(timer);
    }, [reload]);
    return { board, invites, error, reload };
  };

  return { useApis, useStoreBoard, useNotifications, useVendorReviews, useShopReviews, useOrders, useOrderDetail, useChat, useBetaInfo, useCategories, useRequest, useMyRequests, useOpenRequests, useVendorLocation, useOrderPhotos, useOrderAddress, useInbox, useHomeWidgets };
};
