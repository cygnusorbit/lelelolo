const SHOP_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const withoutTrailingSlash = (text: string): string => text.replace(/\/+$/, '');

/** True when the text is a shop id (the vendor's id). */
export const isShopId = (text: string | undefined): text is string => text !== undefined && SHOP_ID.test(text);

/** The web page of a shop (the phone camera opens it). The Name card QR holds this when the website address is known. */
export const nameCardLink = (webBase: string, vendorId: string): string => `${withoutTrailingSlash(webBase)}/shop/${vendorId}`;
/** Opens the customer app on the shop when it is installed (the customer app's own address scheme). */
export const customerAppShopUrl = (vendorId: string): string => `lelelolo://shop/${vendorId}`;

/** The shop id inside a scanned Name card, or null when the text is anything else. Only this app's own address and this website's shop pages count. */
export const parseNameCard = (scanned: string, webBase?: string): string | null => {
  const text = scanned.trim();
  const prefixes = ['lelelolo://shop/', ...(webBase ? [`${withoutTrailingSlash(webBase)}/shop/`] : [])];
  const prefix = prefixes.find((p) => text.toLowerCase().startsWith(p.toLowerCase()));
  if (prefix === undefined) return null;
  const id = text.slice(prefix.length).split(/[/?#]/)[0] ?? '';
  return SHOP_ID.test(id) ? id.toLowerCase() : null;
};
