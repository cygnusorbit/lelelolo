import { PGlite } from '@electric-sql/pglite';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const migration = (name: string): string => readFileSync(join(here, '../../../supabase/migrations', name), 'utf8');

// Fixed ids so tests read clearly.
export const ID = {
  fA: '00000000-0000-0000-0000-0000000000a1', // franchise A
  fB: '00000000-0000-0000-0000-0000000000b1', // franchise B
  master: '00000000-0000-0000-0000-00000000000f',
  staffA: '00000000-0000-0000-0000-0000000000a2',
  vendorA: '00000000-0000-0000-0000-0000000000a3',
  vendorA2: '00000000-0000-0000-0000-0000000000a4',
  custA: '00000000-0000-0000-0000-0000000000a5',
  custA2: '00000000-0000-0000-0000-0000000000a6',
  vendorB: '00000000-0000-0000-0000-0000000000b3',
  custB: '00000000-0000-0000-0000-0000000000b5',
  cat: '00000000-0000-0000-0000-0000000000c1',
  offerA: '00000000-0000-0000-0000-0000000000d1',
  offerA2: '00000000-0000-0000-0000-0000000000d2',
  orderA: '00000000-0000-0000-0000-0000000000e1',
  orderB: '00000000-0000-0000-0000-0000000000e2',
  conv: '00000000-0000-0000-0000-0000000000f1',
  tokenType: '00000000-0000-0000-0000-0000000000a9',
} as const;

export const makeDb = async (): Promise<PGlite> => {
  const db = new PGlite();
  await db.exec(`
    create role anon nologin; create role authenticated nologin;
    create schema auth;
    create function auth.uid() returns uuid language sql stable as
      $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
    grant usage on schema auth to anon, authenticated;
    create table auth.users (id uuid primary key default gen_random_uuid(), phone text, raw_user_meta_data jsonb not null default '{}'::jsonb);
  `);
  // Minimal stand-in for Supabase Storage so bucket policies can be tested.
  await db.exec(`
    create schema storage;
    create table storage.buckets (id text primary key, name text not null, public boolean not null default false);
    create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text not null references storage.buckets(id), name text not null, owner uuid);
    alter table storage.objects enable row level security;
    create function storage.foldername(name text) returns text[] language sql immutable as $$ select string_to_array(name, '/') $$;
    grant usage on schema storage to anon, authenticated;
    grant select, insert, update, delete on storage.objects to anon, authenticated;
    grant select on storage.buckets to anon, authenticated;
  `);
  await db.exec(migration('0001_core.sql'));
  await db.exec(migration('0003_orders_booking_chat.sql'));
  await db.exec(migration('0004_signup_profiles.sql'));
  await db.exec(migration('0005_vendor_shop_sync.sql'));
  await db.exec(migration('0006_requests_tracking_photos.sql'));
  await db.exec(migration('0007_rewards_affiliates_admin.sql'));
  await db.exec(migration('0008_push_tokens.sql'));
  await db.exec(migration('0009_push_outbox.sql'));
  await db.exec(migration('0010_fix_search_paths.sql'));
  await db.exec(migration('0011_push_language.sql'));
  await db.exec(migration('0012_reviews.sql'));
  await db.exec(migration('0013_platform_basics.sql'));
  await db.exec(migration('0014_order_trust.sql'));
  await db.exec(migration('0015_shop_front_cart.sql'));
  await db.exec(migration('0016_rewards_invites.sql'));
  await db.exec(migration('0017_deletion_handling.sql'));
  await db.exec(migration('0018_level_search_path.sql'));
  await db.exec(migration('0019_appearance_widgets_inbox.sql'));
  await db.exec(migration('0020_coin_value_rules_badges.sql'));
  await db.exec(migration('0021_affiliate_program.sql'));
  await db.exec(migration('0022_account_safety_home.sql'));
  await db.exec(migration('0023_dispatch_alerts.sql'));
  await db.exec(migration('0024_franchise_territory_brand.sql'));
  await db.exec(migration('0025_invite_campaigns.sql'));
  await db.exec(migration('0026_shop_images.sql'));
  await db.exec(migration('0027_category_verification.sql'));
  await db.exec(migration('0028_pro_plans.sql'));
  await db.exec(migration('0029_vendor_earnings.sql'));
  await db.exec(migration('0030_chat_upgrades.sql'));
  await db.exec(migration('0031_customer_alerts.sql'));
  await db.exec(migration('0032_beta_founding.sql'));
  await db.exec(migration('0033_billing.sql'));
  await db.exec(migration('0034_billing_franchise_report.sql'));
  await db.exec(migration('0035_billing_set_price.sql'));
  await db.exec(migration('0036_auto_affiliate_payouts.sql'));
  await db.exec(migration('0037_unpaid_franchise_rule.sql'));
  await db.exec(migration('0038_app_typography.sql'));
  await db.exec(migration('0039_translation_cache.sql'));
  await db.exec(migration('0040_web_theme.sql'));
  await db.exec(migration('0041_web_colours.sql'));
  await db.exec(migration('0042_pin_web_colours_search_path.sql'));
  await db.exec(migration('0043_category_icon.sql'));
  await db.exec(migration('0044_category_groups.sql'));
  await db.exec(migration('0045_payment_methods_switch.sql'));
  await db.exec(migration('0046_team_drivers.sql'));
  await db.exec(migration('0047_team_invite_preview.sql'));
  await db.exec(migration('0048_assign_orders.sql'));
  await db.exec(migration('0049_admin_drivers.sql'));
  await db.exec(migration('0050_driver_push.sql'));
  await db.exec(migration('0051_team_status.sql'));
  await db.exec(migration('0052_driver_sos.sql'));
  await db.exec(migration('0053_home_notification_prompt.sql'));
  await db.exec(migration('0054_coin_vouchers.sql'));
  await db.exec(migration('0055_ways_to_earn.sql'));
  await db.exec(migration('0056_voucher_stock_left.sql'));
  await db.exec(migration('0057_notices.sql'));
  await db.exec(migration('0058_popular_and_offer_shops.sql'));
  await db.exec(migration('0059_offer_photos.sql'));
  await db.exec(migration('0060_profile_avatar.sql'));
  await db.exec(migration('0061_category_icon_image.sql'));
  await db.exec(migration('0062_vendor_ranking.sql'));
  await db.exec(migration('0063_review_ranking.sql'));
  await db.exec(migration('0064_member_tiers.sql'));
  await db.exec(migration('0065_promo_banners.sql'));
  await db.exec(migration('0066_sponsored_vendors.sql'));
  await db.exec(migration('0067_countries.sql'));
  await db.exec(migration('0068_country_language.sql'));
  await db.exec(migration('0069_sponsored_country.sql'));
  await db.exec(migration('0070_franchise_pins.sql'));
  await db.exec(migration('0071_ranking_tuning.sql'));
  await db.exec(migration('0072_country_settings.sql'));
  await db.exec(migration('0073_discount_price.sql'));
  await db.exec(migration('0074_offer_cards.sql'));
  await db.exec(migration('0075_service_badges.sql'));
  await db.exec(migration('0076_my_ranking.sql'));
  await db.exec(migration('0077_road_route.sql'));
  await db.exec(migration('0078_font_outfit.sql'));
  await db.exec(migration('0079_languages.sql'));
  await db.exec(migration('0080_translations.sql'));
  await db.exec(migration('0081_translation_tools.sql'));
  await db.exec(migration('0082_country_language_sync.sql'));
  await db.exec(migration('0083_read_translations.sql'));
  await db.exec(migration('0084_my_languages.sql'));
  await db.exec(migration('0085_app_wording.sql'));
  await db.exec(migration('0086_category_disclaimer_translations.sql'));
  await db.exec(migration('0087_category_name_translations.sql'));
  await db.exec(migration('0088_member_tier_translations.sql'));
  await db.exec(migration('0089_badge_name_translations.sql'));
  await db.exec(migration('0090_country_name_translations.sql'));
  await db.exec(migration('0091_franchise_invite_translations.sql'));
  await db.exec(migration('0092_english_only_required.sql'));
  await db.exec(migration('0093_thai_only_in_translations.sql'));
  await db.exec(migration('0094_drop_thai_columns.sql'));
  await db.exec(migration('0095_pin_search_path.sql'));
  await db.exec(migration('0096_message_templates.sql'));
  await db.exec(migration('0097_seed_message_templates.sql'));
  await db.exec(migration('0098_messages_orders_chat.sql'));
  await db.exec(migration('0099_messages_requests_dispatch.sql'));
  await db.exec(migration('0100_messages_favourites_alerts.sql'));
  await db.exec(migration('0101_messages_billing.sql'));
  await db.exec(migration('0102_messages_payouts_documents.sql'));
  await db.exec(migration('0103_messages_unpaid_sos.sql'));
  await db.exec(migration('0104_messages_driver_team.sql'));
  await db.exec(migration('0105_my_notification_texts.sql'));
  await db.exec(migration('0106_drop_notification_thai_columns.sql'));
  await db.exec(migration('0107_messages_invite.sql'));
  // Stand-ins for Supabase Vault and the service role, so the translation key storage can be tested.
  await db.exec(`
    create role service_role nologin;
    create schema vault;
    create table vault.secrets (id uuid primary key default gen_random_uuid(), name text unique, description text, secret text not null);
    create view vault.decrypted_secrets as select id, name, secret as decrypted_secret from vault.secrets;
    create function vault.create_secret(new_secret text, new_name text default null, new_description text default '') returns uuid language sql as $$ insert into vault.secrets (secret, name, description) values (new_secret, new_name, new_description) returning id $$;
    create function vault.update_secret(secret_id uuid, new_secret text default null, new_name text default null, new_description text default null) returns void language sql as $$ update vault.secrets set secret = coalesce(new_secret, secret) where id = secret_id $$;
  `);
  await db.exec(migration('0108_translation_services.sql'));
  await db.exec(migration('0109_vendor_wording_messages.sql'));
  await db.exec(migration('0110_services_and_products.sql'));
  await db.exec(migration('0111_shop_currency.sql'));
  await db.exec(migration('0112_delivery_and_options.sql'));
  await db.exec(migration('0113_kitchen_backstore.sql'));
  await db.exec(migration('0114_declined_list.sql'));
  await db.exec(migration('0115_driver_app_push.sql'));
  await db.exec(migration('0116_app_look.sql'));
  await db.exec(migration('0117_pick_country.sql'));
  await db.exec(migration('0118_visitor_offers.sql'));
  await db.exec(migration('0119_address_details.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
    insert into profiles (id, role, franchise_id, display_name, phone) values
      ('${ID.master}','master',null,'Master','+660'),
      ('${ID.staffA}','franchise','${ID.fA}','Staff A','+661'),
      ('${ID.vendorA}','vendor','${ID.fA}','Vendor A','+662'),
      ('${ID.vendorA2}','vendor','${ID.fA}','Vendor A2','+663'),
      ('${ID.custA}','customer','${ID.fA}','Cust A','+664'),
      ('${ID.custA2}','customer','${ID.fA}','Cust A2','+665'),
      ('${ID.vendorB}','vendor','${ID.fB}','Vendor B','+666'),
      ('${ID.custB}','customer','${ID.fB}','Cust B','+667');
    insert into categories (id, group_name, name) values ('${ID.cat}','Test services','Plumbing'); -- own group: a group may not hold two categories with the same name
    insert into vendors (id, franchise_id, shop_name, category_id, approved, published, online, lat, lng) values
      ('${ID.vendorA}','${ID.fA}','Shop A','${ID.cat}',true,true,true,13.75,100.5),
      ('${ID.vendorA2}','${ID.fA}','Shop A2 (offline)','${ID.cat}',true,true,false,13.76,100.5),
      ('${ID.vendorB}','${ID.fB}','Shop B (unapproved)','${ID.cat}',false,true,true,13.77,100.5);
    insert into offers (id, franchise_id, vendor_id, category_id, title, price_minor) values
      ('${ID.offerA}','${ID.fA}','${ID.vendorA}','${ID.cat}','Fix tap',30000),
      ('${ID.offerA2}','${ID.fA}','${ID.vendorA2}','${ID.cat}','Fix pipe',50000);
    update vendors set schedule = (select jsonb_agg(jsonb_build_object('weekday', d, 'start', '08:00', 'end', '20:00')) from generate_series(0, 6) d);
    update offers set duration_minutes = 60 where id = '${ID.offerA}';
    insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values
      ('${ID.orderA}','${ID.fA}','${ID.custA}','${ID.vendorA}',30000),
      ('${ID.orderB}','${ID.fB}','${ID.custB}','${ID.vendorB}',20000);
    insert into order_private_location (order_id, lat, lng) values ('${ID.orderA}',13.756331,100.501762);
    insert into vendor_live_location (order_id, lat, lng) values ('${ID.orderA}',13.7,100.5);
    insert into conversations (id, franchise_id, order_id) values ('${ID.conv}','${ID.fA}','${ID.orderA}');
    insert into conversation_members values ('${ID.conv}','${ID.custA}'),('${ID.conv}','${ID.vendorA}');
    insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','hello');
    insert into token_types (id, code, name) values ('${ID.tokenType}','COIN','Coins');
    insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values
      ('${ID.custA}','${ID.tokenType}',100,100,'seed'),('${ID.custB}','${ID.tokenType}',50,50,'seed');
  `);
  return db;
};

/** Run SQL as a Supabase user (role authenticated + jwt sub) or as anon. Always restores the superuser. */
export const as = async <T = Record<string, unknown>>(db: PGlite, who: string | 'anon', sql: string): Promise<T[]> => {
  await db.exec(`reset role; select set_config('request.jwt.claim.sub', '${who === 'anon' ? '' : who}', false); set role ${who === 'anon' ? 'anon' : 'authenticated'};`);
  try {
    const res = await db.query<T>(sql);
    return res.rows;
  } finally {
    await db.exec('reset role');
  }
};

/** Resolves to the error message if the statement throws, otherwise null. */
export const errorOf = async (db: PGlite, who: string | 'anon', sql: string): Promise<string | null> => {
  try {
    await as(db, who, sql);
    return null;
  } catch (e) {
    return e instanceof Error ? e.message : String(e);
  }
};
