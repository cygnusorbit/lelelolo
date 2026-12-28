// Fills the {name} places of a message template text with the message's values (the same rule as app.render_message in the database).
export const fillMessage = (text: string, params: Record<string, unknown>): string =>
  Object.entries(params).reduce((out, [key, value]) => (typeof value === 'object' && value !== null ? out : out.split(`{${key}}`).join(String(value))), text);

/** The values of a message, read from a notification's data (empty when there are none). */
export const messageParamsOf = (data: Record<string, unknown> | undefined): Record<string, unknown> => {
  const raw = data?.['messageParams'];
  return typeof raw === 'object' && raw !== null && !Array.isArray(raw) ? (raw as Record<string, unknown>) : {};
};
