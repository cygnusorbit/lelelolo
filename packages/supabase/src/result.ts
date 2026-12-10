import { friendlyOrderError } from '@lelelolo/types';

export type ApiResult<T> = { ok: true; data: T } | { ok: false; message: string };

export const ok = <T>(data: T): ApiResult<T> => ({ ok: true, data });
/** Database errors are turned into plain words; raw text never reaches the screen. */
export const failed = (error: { message: string }): { ok: false; message: string } => ({ ok: false, message: friendlyOrderError(error.message) });
export const unexpected = (): { ok: false; message: string } => ({ ok: false, message: 'Something went wrong. Please try again' });
