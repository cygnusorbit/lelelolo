import { describe, expect, it } from 'vitest';
import { friendlyOrderError } from './orderView';

describe('admin and affiliate error messages', () => {
  it('turns database errors into plain words', () => {
    expect(friendlyOrderError('only the master account can approve affiliates')).toBe('Only the master account can do this');
    expect(friendlyOrderError('rate must be between 0 and 20 percent')).toMatch(/0% and 20%/);
    expect(friendlyOrderError('code not found')).toMatch(/not found/);
    expect(friendlyOrderError('not allowed')).toMatch(/do not have access/);
    expect(friendlyOrderError('user not found')).toMatch(/phone number/);
  });
  it('never shows raw database text', () => {
    expect(friendlyOrderError('duplicate key value violates unique constraint "affiliates_code_key"')).toBe('Something went wrong. Please try again');
  });
});
