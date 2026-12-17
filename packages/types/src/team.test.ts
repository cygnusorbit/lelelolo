import { describe, expect, it } from 'vitest';
import { DriverInfoRowSchema, MyTeamRowSchema, partnerAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, toDriverInfoView, toMyTeamView } from './team';

const ID = '00000000-0000-4000-8000-000000000001';

describe('Team views', () => {
  it('turns the database answer into camelCase and rejects a code that is not 16 hex characters', () => {
    const ok = MyTeamRowSchema.parse({ members: [{ driver_id: ID, name: null, phone: '+66812345678', joined_at: 'x' }], invites: [{ id: ID, token: '0123456789abcdef', phone: null, expires_at: 'y', created_at: 'z' }] });
    expect(toMyTeamView(ok)).toEqual({
      members: [{ driverId: ID, name: null, phone: '+66812345678', joinedAt: 'x', openJobs: 0, doneJobs: 0 }],
      invites: [{ id: ID, token: '0123456789abcdef', phone: null, expiresAt: 'y', createdAt: 'z' }],
    });
    expect(MyTeamRowSchema.safeParse({ members: [], invites: [{ id: ID, token: 'nope', phone: null, expires_at: 'y', created_at: 'z' }] }).success).toBe(false);
  });
  it('reads "not on a Team" as null', () => {
    expect(toDriverInfoView(DriverInfoRowSchema.parse(null))).toBeNull();
    expect(toDriverInfoView(DriverInfoRowSchema.parse({ vendor_id: ID, shop_name: 'Shop', joined_at: 'x' }))).toEqual({ vendorId: ID, shopName: 'Shop', joinedAt: 'x' });
  });
  it('labels a driver by name, else by phone', () => {
    expect(teamMemberLabel({ name: 'Somchai', phone: '+668' })).toBe('Somchai');
    expect(teamMemberLabel({ name: null, phone: '+66812345678' })).toBe('+66812345678');
    expect(teamMemberLabel({ name: null, phone: null })).toBe('');
  });
  it('builds the web link and the vendor-app link', () => {
    expect(teamInviteLink('https://x.test/', '0123456789abcdef')).toBe('https://x.test/team/0123456789abcdef');
    expect(partnerAppTeamUrl('0123456789abcdef')).toBe('lelelolo-partner://team/0123456789abcdef');
  });
  it('checks a typed phone number like the database does', () => {
    for (const ok of ['', '  ', '0812345678', '+66 81 234 5678', '(02) 123-4567']) expect(teamPhoneProblem(ok), ok).toBe(false);
    for (const bad of ['12345', 'abc', '0812345678x', '1234567890123456']) expect(teamPhoneProblem(bad), bad).toBe(true);
  });
});
