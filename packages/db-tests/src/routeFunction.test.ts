import { describe, expect, it } from 'vitest';
import { parseRouteBody, parseRoutesResponse, routesRequestBody } from '../../../supabase/functions/_shared/route';

const id = '11111111-1111-4111-8111-111111111111';

describe('route-eta helpers', () => {
  it('reads a good body and refuses a bad order id or place', () => {
    expect(parseRouteBody({ orderId: id, lat: 13.7, lng: 100.5 })).toEqual({ ok: true, orderId: id, lat: 13.7, lng: 100.5 });
    for (const bad of [null, {}, { orderId: 'x', lat: 1, lng: 1 }, { orderId: id, lat: 91, lng: 1 }, { orderId: id, lat: 1, lng: 181 }, { orderId: id, lat: '1', lng: 1 }, { orderId: id, lat: Number.NaN, lng: 1 }]) {
      expect(parseRouteBody(bad).ok).toBe(false);
    }
  });
  it('asks Google from the Vendor to the Customer, traffic unaware', () => {
    expect(routesRequestBody({ lat: 1, lng: 2 }, { lat: 3, lng: 4 })).toMatchObject({
      origin: { location: { latLng: { latitude: 1, longitude: 2 } } }, destination: { location: { latLng: { latitude: 3, longitude: 4 } } }, travelMode: 'DRIVE', routingPreference: 'TRAFFIC_UNAWARE',
    });
  });
  it("reads Google's answer, and gives null for anything unexpected", () => {
    expect(parseRoutesResponse({ routes: [{ duration: '754s', distanceMeters: 5120, polyline: { encodedPolyline: '_p~iF~ps|U' } }] })).toEqual({ polyline: '_p~iF~ps|U', distanceM: 5120, seconds: 754 });
    for (const bad of [null, {}, { routes: [] }, { routes: [{ duration: 'x', distanceMeters: 1, polyline: { encodedPolyline: 'a' } }] }, { routes: [{ duration: '5s', distanceMeters: 1 }] }, { routes: [{ duration: '5s', distanceMeters: 1, polyline: { encodedPolyline: '' } }] }]) {
      expect(parseRoutesResponse(bad)).toBeNull();
    }
  });
});
