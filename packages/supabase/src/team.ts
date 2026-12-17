import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  DriverInfoRowSchema, JoinedTeamRowSchema, MyTeamRowSchema, OfferedTeamInviteRowSchema, TEAM_INVITE_TOKEN, TeamInvitePreviewRowSchema, toDriverInfoView, toJoinedTeam, toMyTeamView, toOfferedTeamInvite,
  toTeamInvitePreview,
  type DriverInfoView, type JoinedTeam, type MyTeamView, type OfferedTeamInvite,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** The vendor's Team and Driver mode (migration 0046). Both tables are closed; everything goes through database functions. */
export const createTeamApi = (client: SupabaseClient) => {
  const call = async (fn: string, args?: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    /** Vendor: the drivers on the Team and the invitations still open. */
    async myTeam(): Promise<ApiResult<MyTeamView>> {
      const { data, error } = await client.rpc('my_team');
      if (error) return failed(error);
      const parsed = MyTeamRowSchema.safeParse(data);
      return parsed.success ? ok(toMyTeamView(parsed.data)) : unexpected();
    },
    /** Vendor: a new invitation. With a phone number only that phone can accept it; with none it is a QR invitation. Answers with the code. */
    async createInvite(phone: string | null): Promise<ApiResult<string>> {
      const { data, error } = await client.rpc('create_team_invite', { p_phone: phone === null || phone.trim() === '' ? null : phone.trim() });
      if (error) return failed(error);
      const parsed = z.string().regex(TEAM_INVITE_TOKEN).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    revokeInvite: (inviteId: string): Promise<ApiResult<null>> => call('revoke_team_invite', { p_invite: inviteId }),
    removeMember: (driverId: string): Promise<ApiResult<null>> => call('remove_team_member', { p_driver: driverId }),
    /** Driver (or a new vendor-app sign-up): invitations written for this phone number. */
    async invitesForMe(): Promise<ApiResult<OfferedTeamInvite[]>> {
      const { data, error } = await client.rpc('my_team_invites_for_me');
      if (error) return failed(error);
      const parsed = z.array(OfferedTeamInviteRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toOfferedTeamInvite)) : unexpected();
    },
    async accept(token: string): Promise<ApiResult<JoinedTeam>> {
      if (!TEAM_INVITE_TOKEN.test(token)) return unexpected();
      const { data, error } = await client.rpc('accept_team_invite', { p_token: token });
      if (error) return failed(error);
      const parsed = JoinedTeamRowSchema.safeParse(data);
      return parsed.success ? ok(toJoinedTeam(parsed.data)) : unexpected();
    },
    /** Driver: the vendor this driver works for, or null when not on a Team. */
    async myDriverInfo(): Promise<ApiResult<DriverInfoView | null>> {
      const { data, error } = await client.rpc('my_driver_info');
      if (error) return failed(error);
      const parsed = DriverInfoRowSchema.safeParse(data);
      return parsed.success ? ok(toDriverInfoView(parsed.data)) : unexpected();
    },
    /** Anyone, signed in or not: the shop name behind an open invitation code, or null when the code is not valid (migration 0047). */
    async preview(token: string): Promise<ApiResult<string | null>> {
      if (!TEAM_INVITE_TOKEN.test(token)) return ok(null);
      const { data, error } = await client.rpc('team_invite_preview', { p_token: token });
      if (error) return failed(error);
      const parsed = TeamInvitePreviewRowSchema.safeParse(data);
      return parsed.success ? ok(toTeamInvitePreview(parsed.data)) : unexpected();
    },
    leave: (): Promise<ApiResult<null>> => call('leave_team'),
  };
};
export type TeamApi = ReturnType<typeof createTeamApi>;
