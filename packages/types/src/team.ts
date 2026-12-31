import { z } from 'zod';

/** A Team invitation code: 16 hex characters, the same shape as a vendor invitation code. */
export const TEAM_INVITE_TOKEN = /^[0-9a-f]{16}$/;

export const TeamMemberRowSchema = z.object({ driver_id: z.string().uuid(), name: z.string().nullable(), phone: z.string().nullable(), joined_at: z.string(), open_jobs: z.number().int().default(0), done_jobs: z.number().int().default(0) });
export const TeamInviteRowSchema = z.object({ id: z.string().uuid(), token: z.string().regex(TEAM_INVITE_TOKEN), phone: z.string().nullable(), expires_at: z.string(), created_at: z.string() });
export const MyTeamRowSchema = z.object({ members: z.array(TeamMemberRowSchema), invites: z.array(TeamInviteRowSchema) });
export const OfferedTeamInviteRowSchema = z.object({ token: z.string().regex(TEAM_INVITE_TOKEN), shop_name: z.string() });
export const JoinedTeamRowSchema = z.object({ vendor_id: z.string().uuid(), shop_name: z.string() });
export const DriverInfoRowSchema = z.object({ vendor_id: z.string().uuid(), shop_name: z.string(), joined_at: z.string() }).nullable();

export type TeamMemberView = { driverId: string; name: string | null; phone: string | null; joinedAt: string; openJobs: number; doneJobs: number };
export type TeamInviteView = { id: string; token: string; phone: string | null; expiresAt: string; createdAt: string };
export type MyTeamView = { members: TeamMemberView[]; invites: TeamInviteView[] };
export type OfferedTeamInvite = { token: string; shopName: string };
export type JoinedTeam = { vendorId: string; shopName: string };
export type DriverInfoView = { vendorId: string; shopName: string; joinedAt: string };

export const toMyTeamView = (row: z.infer<typeof MyTeamRowSchema>): MyTeamView => ({
  members: row.members.map((m) => ({ driverId: m.driver_id, name: m.name, phone: m.phone, joinedAt: m.joined_at, openJobs: m.open_jobs, doneJobs: m.done_jobs })),
  invites: row.invites.map((i) => ({ id: i.id, token: i.token, phone: i.phone, expiresAt: i.expires_at, createdAt: i.created_at })),
});
export const toOfferedTeamInvite = (row: z.infer<typeof OfferedTeamInviteRowSchema>): OfferedTeamInvite => ({ token: row.token, shopName: row.shop_name });
export const toJoinedTeam = (row: z.infer<typeof JoinedTeamRowSchema>): JoinedTeam => ({ vendorId: row.vendor_id, shopName: row.shop_name });
export const toDriverInfoView = (row: z.infer<typeof DriverInfoRowSchema>): DriverInfoView | null =>
  row === null ? null : { vendorId: row.vendor_id, shopName: row.shop_name, joinedAt: row.joined_at };

export const TeamInvitePreviewRowSchema = z.object({ shop_name: z.string() }).nullable();
/** The shop name behind an open Team invitation, or null when the code is wrong, used, cancelled or expired. */
export const toTeamInvitePreview = (row: z.infer<typeof TeamInvitePreviewRowSchema>): string | null => (row === null ? null : row.shop_name);

/** What the vendor shows a driver: the person's name when they have one, else their phone number. */
export const teamMemberLabel = (m: Pick<TeamMemberView, 'name' | 'phone'>): string => m.name ?? m.phone ?? '';

/** The web page for a Team invitation (shown when the phone camera scans the QR code). */
export const teamInviteLink = (base: string, token: string): string => `${base.replace(/\/+$/, '')}/team/${token}`;
/** Opens the vendor app on the Team invitation when it is installed (the vendor app's own address scheme). */
export const DRIVER_APP_URL = 'lelelolo-driver://';
export const driverAppTeamUrl = (token: string): string => `${DRIVER_APP_URL}team/${token}`;

/** The same check the database makes on a typed phone number: empty (a QR invitation) or 8 to 15 digits, with spaces, dashes, brackets and a leading plus allowed. */
export const teamPhoneProblem = (raw: string): boolean => {
  const text = raw.trim();
  if (text === '') return false;
  if (!/^[+0-9 ().-]+$/.test(text)) return true;
  const digits = text.replace(/[^0-9]/g, '').length;
  return digits < 8 || digits > 15;
};
