import { describe, expect, it } from 'vitest';
import { driverActions } from './orderView';

describe('driverActions', () => {
  it('lets a driver go on the way, arrive, start and finish, never cancel or accept', () => {
    expect(driverActions('accepted', 0).map((a) => a.to)).toEqual(['on_the_way', 'started']);
    expect(driverActions('on_the_way', 0).map((a) => a.to)).toEqual(['arrived']);
    expect(driverActions('arrived', 0).map((a) => a.to)).toEqual(['started']);
    expect(driverActions('started', 1).map((a) => a.to)).toEqual(['done']);
    expect(driverActions('requested', 0)).toEqual([]);
    expect(driverActions('done', 1)).toEqual([]);
  });
  it('blocks Done until a proof photo is added', () => {
    expect(driverActions('started', 0)[0]?.blockedReason).toBeDefined();
    expect(driverActions('started', 1)[0]?.blockedReason).toBeUndefined();
  });
});
