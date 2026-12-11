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
- Done: migration 0008 (device_push_tokens, register_push_token, unregister_push_token), applied to the TEST project.
- Done: migration 0009 (push_outbox plus triggers for new orders, status changes, chat messages and new offers; the notification text never contains chat text, prices or locations), applied to the TEST project. Triggers checked on TEST in a rolled-back transaction. 118 database tests pass.
- Done: the sender Edge Function `send-push` is deployed on the TEST project (no JWT needed; it checks the x-push-secret header against a secret kept in Vault). It accepts the database-webhook body, removes dead tokens and deletes each queued row once sent.
- Done: `supabase/setup/push_webhook.sql` applied to TEST: pg_net, a Vault secret made inside the database (nobody types or sees it), `get_push_secret()` for the function only, and the trigger on push_outbox that calls send-push. End-to-end check on TEST passed: a queued test row reached the function (HTTP 200), the fake token was removed and the queue row was deleted. For any other project (production later) edit the URL in that file and run it there.
- Done in code: `expo-notifications` and `expo-device` are in both apps; `PushRegistration` (apps/*/src/state) saves the token after sign-in. A build without the native modules logs a warning and keeps push off. The notification plugin is only added when `ENABLE_PUSH=1` (apps/*/app.config.js), because Apple's push entitlement cannot be signed with a free Apple account.
- YOU, after `git pull`: run `npm install` in the repo root, then rebuild the native dev builds so the new native modules exist: `bash scripts/dev-customer.sh` (customer, port 8082) and `bash scripts/dev-vendor-build.sh` (vendor, port 8081). Afterwards `bash scripts/dev-vendor.sh` restarts the vendor Metro.
- Needs the paid Apple Developer Program: set `ENABLE_PUSH=1`, upload the Apple push key to EAS (`eas credentials`), and test on a real iPhone. Android needs a Firebase `google-services.json` (free).
- App language: the apps start in the phone's language (Thai or English) and a slide toggle switches it (vendor Shop profile, customer My orders). Before the public beta, send docs/i18n-review.csv (`npm run i18n:export`) to a native Thai speaker and put the fixes in packages/i18n/src/messages/th.ts. The push text for notifications lives in SQL (migration 0011), so check it in the same review.
- Notification language: each phone saves its language (Thai or English, from the phone's own setting) with its token (migration 0011); every queued notification carries both texts and `send-push` picks per phone. The Thai wording was written by Claude and needs a Thai speaker's review before the public beta. Screens inside the apps are still English only until i18next is added.
- Tap to open: tapping a notification opens its chat, order or request (`notificationTarget` in packages/supabase/src/pushTap.ts, only accepts plain ids). Needs a real phone with a development build to see, so it is covered by unit tests only so far.
- Reviews (migration 0012): apply it before the apps that use reviews (the new apps show no reviews, and the catalog shows no stars, until it is applied). It adds the public bucket `review-photos` when the storage schema exists. The Master adds the coin rules `review_written`, `review_with_photo` and `review_5_star` in the admin Rewards page. Moderation is on the website page Reviews (franchise staff and Master). A new review topic needs a Thai and English label `tag.<code>` in packages/i18n/src/messages before it reads nicely in the apps.
- Order of work when moving a project forward: apply migration 0011 first, then deploy `send-push`, then use the new apps (an app that sends its language to a database without 0011 gets an error from `register_push_token`).
- Sign-out: the Sign out button (customer My orders, vendor Shop profile) removes this phone's token before signing out. To check on a phone: sign out, then queue a notification for that account; nothing should arrive.
- Phases 9-13 (migrations 0013 to 0018): apply them to a project in order, after 0012 and before using the new apps (the new apps call functions that exist only after them). 0016 drops and recreates app.award, so apply it when nobody is placing orders. Reward rules for the new actions are added by the Master in the admin Rewards page (0016 seeds the three invite rules). Account deletion: the Master sees the request on the website Moderation page, removes the sign-in account in the Supabase dashboard (the service key is never used by the apps), then marks the request as done. Real delivery of push for the new events needs the same push setup as section 4.
- Phase 14 (migration 0019): apply it after 0018 and before the new apps (they call get_appearance, get_home_widgets and my_inbox; without it they fall back to the built-in colours and widget list, and the Messages tab shows an error). It seeds the platform colours (#1494B8) and both widget lists. Colours and widgets are changed on the website (Appearance, Home widgets) by the Master and by white-label franchises.
- Phase 15 (migration 0020): apply it after 0019. It replaces app.award, submit_review and my_progress (same signatures) and adds token_rates, badges and the new reward rule columns; it refuses to apply if a reward rule gives nothing (coins and XP both 0), so check the rules first. Set the coin value afterwards on the website (Rewards).
- Phase 16 (migration 0021): apply it after 0020. It replaces record_commission (same first three arguments plus an optional fee plan) and use_referral_code, and removes mark_commissions_paid (payouts now go through monthly batches). The website needs `npm install` for the qrcode package. Set the affiliate settings (website address, tax withheld) on the website afterwards.
- Phase 17 (migration 0022): apply it after 0021. It closes direct writes to profiles (only update_my_profile), replaces export_my_data and app.default_home_widgets (adds the customer widgets wallet and promos, switched on in saved lists), and seeds account_settings (191, 1669). After it, set the support phone and email on the website (Safety and help) if wanted.
- Phase 18 (migration 0023): apply it after 0022, then run supabase/setup/dispatch_cron.sql once in the project (it enables pg_cron and schedules the once-a-minute sweep for request widening and booked-slot reminders; it also schedules the idle-provider clean-up from Phase 5, which never ran without pg_cron). Redeploy the push sender: `supabase functions deploy send-push --no-verify-jwt` (it now includes ring.ts; keep the jwt setting as it is today). Then set the distances on the website page Request now and reminders if the defaults (3, 5, 10 km) do not suit.

## 5. Release 1.1 billing  (YOU, after the beta)
- Per section 7 of docs/MASTER_PLAN.md: Stripe Billing for Pro and franchise plans, prices from beta data, then affiliate commissions start. Needs a Stripe account (Thailand), products and prices, a webhook Edge Function, and the `fee_plans` table switched from free. Not started: the beta is still free and no payment data exists.
