"""Patch 248: the booking-info fallback is the person's Country time zone (was Bangkok in code)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("248_orders_api_test_zone")
T = "packages/supabase/src/api.test.ts"
p.replace_once(T, "import { createPhoneAuth, type AuthClient } from './auth';", "import { createPhoneAuth, type AuthClient } from './auth';\nimport { setCountrySettings } from '@lelelolo/types';")
p.replace_once(T, """  it('reads the provider hours and falls back to the default time zone', async () => {
    const { client } = fakeClient({ data: { shop_name: 'Shop', schedule: [{ weekday: 1, start: '08:00', end: '17:00' }], franchises: null } });
    const r = await createOrdersApi(client).getBookingInfo(uuid(2));
    expect(r.ok && r.data.timeZone).toBe('Asia/Bangkok');
  });""", """  it('reads the vendor hours and falls back to the time zone of the Country', async () => {
    setCountrySettings({ code: 'VN', currency: 'VND', language: 'en', timeZone: 'Asia/Ho_Chi_Minh', phoneCode: '+84', dateFormat: 'dmy', distanceUnit: 'km' });
    const { client } = fakeClient({ data: { shop_name: 'Shop', schedule: [{ weekday: 1, start: '08:00', end: '17:00' }], franchises: null } });
    const r = await createOrdersApi(client).getBookingInfo(uuid(2));
    setCountrySettings(null);
    expect(r.ok && r.data.timeZone).toBe('Asia/Ho_Chi_Minh');
  });
  it('uses the time zone of the franchise when the database gives one', async () => {
    const { client } = fakeClient({ data: { shop_name: 'Shop', schedule: [], franchises: { timezone: 'Asia/Bangkok' } } });
    const r = await createOrdersApi(client).getBookingInfo(uuid(2));
    expect(r.ok && r.data.timeZone).toBe('Asia/Bangkok');
  });""")
p.apply()
