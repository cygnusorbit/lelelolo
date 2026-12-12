-- Phase 28B: AI Translate for text that providers type (shop names, service titles, descriptions), shown to customers in the app language.
-- The translate-text Edge Function (with the ANTHROPIC_API_KEY secret) is the only reader and writer of both tables: they have row level security and no policies,
-- so the apps and the website cannot touch them. The feature stays off until that secret is set.

-- One row per text and language, so each text is translated once for everybody. Only the hash of the original is stored, not the original.
create table text_translations (
  source_hash text not null,
  target_lang text not null check (target_lang in ('en', 'th')),
  translated text not null,
  created_at timestamptz not null default now(),
  primary key (source_hash, target_lang)
);
alter table text_translations enable row level security;
revoke all on text_translations from anon, authenticated;

-- How many new texts a person asked to translate today (Bangkok date), to keep the cost bounded. The limit is in the function (TRANSLATE_LIMITS.dailyTexts).
create table translate_usage (
  user_id uuid not null references profiles(id) on delete cascade,
  day date not null,
  texts integer not null default 0 check (texts >= 0),
  primary key (user_id, day)
);
alter table translate_usage enable row level security;
revoke all on translate_usage from anon, authenticated;
