import { describe, expect, it } from 'vitest';
import { TeamInvitePreviewRowSchema, toTeamInvitePreview } from './team';

describe('Team invitation preview', () => {
  it('reads the shop name', () => {
    expect(toTeamInvitePreview(TeamInvitePreviewRowSchema.parse({ shop_name: 'Noi Delivery' }))).toBe('Noi Delivery');
  });
  it('reads null as "not a valid invitation"', () => {
    expect(toTeamInvitePreview(TeamInvitePreviewRowSchema.parse(null))).toBeNull();
  });
  it('rejects anything else', () => {
    expect(TeamInvitePreviewRowSchema.safeParse({ name: 'x' }).success).toBe(false);
  });
});
