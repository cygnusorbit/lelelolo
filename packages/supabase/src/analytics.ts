/** The only things the apps ever report. No names, phone numbers, addresses or message text, ever. */
export const ANALYTICS_EVENTS = ['onboarding_done', 'sign_in', 'request_now', 'order_placed', 'invite_accepted'] as const;
export type AnalyticsEvent = (typeof ANALYTICS_EVENTS)[number];

/** Property names that could carry personal data. Dropped even if a caller passes them by mistake. */
const PERSONAL_KEY = /name|phone|email|message|text|address|note|body|token|password|lat|lng|location|contact/i;
const MAX_VALUE_LENGTH = 40;

/** Keeps only short plain values under harmless names. */
export const safeProps = (props: Record<string, unknown> | undefined): Record<string, string | number | boolean> => {
  const out: Record<string, string | number | boolean> = {};
  for (const [key, value] of Object.entries(props ?? {})) {
    if (PERSONAL_KEY.test(key)) continue;
    if (typeof value === 'number' || typeof value === 'boolean') out[key] = value;
    else if (typeof value === 'string' && value.length <= MAX_VALUE_LENGTH) out[key] = value;
  }
  return out;
};

export type AnalyticsConfig = {
  /** The PostHog project key. Null or empty means analytics is switched off for this build. */
  key: string | null | undefined;
  host: string;
  /** A random id kept on the phone. It is not linked to the account. */
  distinctId: () => string;
  send: (url: string, body: string) => Promise<unknown>;
  now?: () => Date;
};

/**
 * Anonymous usage counts, sent only when a key is set AND the person agreed. Starts switched off. Failing to send is never shown to the
 * person and never blocks anything: analytics is optional, so a lost event is the right outcome.
 */
export const createAnalytics = (config: AnalyticsConfig) => {
  let consent = false;
  const enabled = () => consent && !!config.key?.trim();
  return {
    setConsent(value: boolean): void { consent = value; },
    isOn: enabled,
    track(event: AnalyticsEvent, props?: Record<string, unknown>): void {
      if (!enabled()) return;
      const body = JSON.stringify({
        api_key: config.key, event, distinct_id: config.distinctId(), timestamp: (config.now?.() ?? new Date()).toISOString(),
        properties: { ...safeProps(props), $process_person_profile: false },
      });
      void config.send(`${config.host.replace(/\/+$/, '')}/capture/`, body).catch(() => undefined);
    },
  };
};
export type Analytics = ReturnType<typeof createAnalytics>;

/** A random id for this phone. Not derived from anything about the person. */
export const randomDistinctId = (random: () => number = Math.random): string =>
  Array.from({ length: 4 }, () => Math.floor(random() * 0x100000000).toString(16).padStart(8, '0')).join('');
