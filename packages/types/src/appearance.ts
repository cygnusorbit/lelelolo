import { z } from 'zod';

/** Home-screen widgets an admin can switch on, off and reorder (website: Widgets). Same lists and order as app.default_home_widgets in migration 0019. */
export const CUSTOMER_WIDGETS = ['wallet', 'services', 'promos', 'offer_cards', 'notification_prompt', 'request_now', 'promo_invite', 'nearby', 'map_preview', 'coins', 'recent_orders'] as const;
export const VENDOR_WIDGETS = ['today', 'new_requests', 'upcoming_orders', 'rating', 'coins'] as const;
export type HomeApp = 'customer' | 'vendor';
export type CustomerWidget = (typeof CUSTOMER_WIDGETS)[number];
export type VendorWidget = (typeof VENDOR_WIDGETS)[number];
export type WidgetSetting = { key: string; enabled: boolean; sortOrder: number };

export const WidgetRowSchema = z.object({ widget_key: z.string(), enabled: z.boolean(), sort_order: z.number().int() });
export const toWidgetSetting = (r: z.infer<typeof WidgetRowSchema>): WidgetSetting => ({ key: r.widget_key, enabled: r.enabled, sortOrder: r.sort_order });

const isKnown = <K extends string>(known: readonly K[], key: string): key is K => known.some((k) => k === key);

/**
 * The widgets to draw, in order: switched on and known to this app version. null (not loaded, not connected) means the built-in list.
 * A key from a newer database is skipped, never drawn as an empty box.
 */
export const visibleWidgets = <K extends string>(settings: readonly WidgetSetting[] | null, known: readonly K[]): K[] => {
  if (settings === null) return [...known];
  return [...settings]
    .sort((a, b) => a.sortOrder - b.sortOrder || a.key.localeCompare(b.key))
    .filter((s) => s.enabled)
    .map((s) => s.key)
    .filter((k): k is K => isKnown(known, k));
};

/** One row of get_appearance(). The colours are checked by parsePalette in packages/tokens before use. */
export const AppearanceRowSchema = z.object({
  primary_color: z.string(), primary_text: z.string(), background: z.string(), surface: z.string(), border: z.string(), text_color: z.string(), text_muted: z.string(),
});
export const toPaletteInput = (r: z.infer<typeof AppearanceRowSchema>) => ({
  primary: r.primary_color, primaryText: r.primary_text, background: r.background, surface: r.surface, border: r.border, text: r.text_color, textMuted: r.text_muted,
});

/** One row of get_typography(): text size in percent, weight style and font family. Checked by parseTypography in packages/tokens before use. */
export const TypographyRowSchema = z.object({ text_scale_pct: z.number(), font_weight: z.string(), font_family: z.string() });
export const toTypographyInput = (r: z.infer<typeof TypographyRowSchema>) => ({ textScalePct: r.text_scale_pct, weight: r.font_weight, family: r.font_family });

/** One chat in the messages inbox (my_inbox()). `name` is a shop name or a first name; null when the other person has none. */
export const InboxRowSchema = z.object({
  conversation_id: z.string().uuid(), order_id: z.string().uuid().nullable(), other_name: z.string().nullable(),
  last_body: z.string().nullable(), last_has_image: z.boolean().nullable(), last_at: z.string().nullable(), unread: z.number().int(),
});
export type InboxItem = { id: string; orderId: string | null; name: string | null; lastText: string | null; lastHasImage: boolean; lastAtMs: number | null; unread: number };
export const toInboxItem = (r: z.infer<typeof InboxRowSchema>): InboxItem => ({
  id: r.conversation_id, orderId: r.order_id, name: r.other_name, lastText: r.last_body, lastHasImage: r.last_has_image ?? false,
  lastAtMs: r.last_at === null ? null : Date.parse(r.last_at), unread: r.unread,
});
