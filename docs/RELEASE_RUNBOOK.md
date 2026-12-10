# Real device, EAS, TestFlight, push and billing runbook

Status: prepared 2026-12-10. Everything below that needs your Apple, Expo or Stripe account is marked **YOU**.

## 1. Vendor app on its own Metro server
1. `bash scripts/dev-vendor.sh` (Terminal tab 1, port 8081).
2. `bash scripts/dev-customer.sh` for the customer app (port 8082), or Expo Go as before.
3. In the vendor app: Dev menu, Configure Bundler, Reset to Default. It must load vendor screens (My shop), not Look Around.
4. Re-check checklist steps 14, 16 and 18-20 in the real vendor app; record results in docs/TEST_CHECKLIST.md.

## 2. Both apps on a physical iPhone  (YOU)
- Needs: an iPhone with Developer Mode on, a paid Apple Developer team selected in Xcode (Signing and Capabilities), phone and Mac on one network.
- `bash scripts/dev-customer.sh --device`, then the same for the vendor from apps/vendor (`npx expo run:ios --device --port 8081`).
- Check on the phone: camera for chat and proof photos, GPS accuracy, vendor live location (foreground), Thai and English.

## 3. EAS dev build and TestFlight  (YOU)
- `npm i -g eas-cli`, `eas login`, then in each app folder `eas init` (writes the project id into app.json) and `eas build -p ios --profile development`.
- Register the iPhone: `eas device:create`.
- TestFlight: `eas build -p ios --profile production` then `eas submit -p ios`. Needs an App Store Connect app record per bundle id (com.lelelolo.customer, com.lelelolo.vendor).
- eas.json files are in apps/customer and apps/vendor.

## 4. Push notifications
- Done: migration 0008 (device_push_tokens, register_push_token, unregister_push_token) with 3 tests.
- Done: `createPushApi` in packages/supabase/src/push.ts (permission, Expo token, save/remove through the two functions; 4 tests) and the sender `supabase/functions/send-push/index.ts` (called with header x-push-secret; removes dead tokens).
- Still to do: apply migration 0008 to the TEST project (the Supabase connector's question must be answered first); `npx expo install expo-notifications expo-device` in both apps; after sign-in call `createPushApi(client, Notifications).register({...})` and `unregister` on sign-out; `supabase secrets set PUSH_SEND_SECRET=...`; deploy the function; add a database webhook on orders, request_offers and messages that calls it. None of this can be tested without a real iPhone.
- Needs: Apple push key uploaded to EAS (`eas credentials`), Firebase `google-services.json` for Android.

## 5. Release 1.1 billing  (YOU, after the beta)
- Per section 7 of docs/MASTER_PLAN.md: Stripe Billing for Pro and franchise plans, prices from beta data, then affiliate commissions start. Needs a Stripe account (Thailand), products and prices, a webhook Edge Function, and the `fee_plans` table switched from free. Not started: the beta is still free and no payment data exists.
