/** The browser's own lists of time zones and currencies; older browsers without them get a short list. */
export const browserList = (kind: 'timeZone' | 'currency', fallback: string[]): string[] => {
  const fn = (Intl as unknown as { supportedValuesOf?: (k: string) => string[] }).supportedValuesOf;
  return fn ? fn(kind) : fallback;
};
export const CURRENCIES = browserList('currency', ['THB', 'USD', 'EUR', 'JPY', 'VND', 'IDR', 'MYR', 'SGD', 'PHP', 'CNY', 'INR', 'GBP', 'AUD']);
