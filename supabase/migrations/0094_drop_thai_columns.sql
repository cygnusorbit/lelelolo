-- 0094: drop the old Thai columns (step 5d-3, part 2). IRREVERSIBLE.
-- Thai now lives only in `translations` (0093). Before the drop, any Thai that exists
-- ONLY in a column (older databases) is copied into translations, so nothing is lost.
-- Kept on purpose: notifications / push_outbox title_th + body_th (inbox and push copies)
-- and home_promos.picture_th_path (a file path, not a text).

insert into translations (entity, entity_id, field, language_code, text_value, source)
select s.entity, s.id, s.field, 'th', btrim(s.txt), 'typed'
from (
  select 'badge' entity, id, 'title' field, name_th txt from badges
  union all select 'category', id, 'body', disclaimer_th from categories
  union all select 'country', id, 'title', name_th from countries
  union all select 'franchise', id, 'body', invite_template_th from franchises
  union all select 'promo', id, 'title', title_th from home_promos
  union all select 'promo', id, 'body', body_th from home_promos
  union all select 'tier', id, 'title', name_th from member_tiers
  union all select 'tier', id, 'body', benefits_th from member_tiers
  union all select 'notice', id, 'title', title_th from notices
  union all select 'notice', id, 'body', body_th from notices
) s
where btrim(coalesce(s.txt, '')) <> ''
  and char_length(btrim(s.txt)) <= app.translation_limit(s.entity, s.field)
  and exists (select 1 from languages where code = 'th')
on conflict (entity, entity_id, field, language_code) do nothing;

-- Dropping a column also drops its check constraint.
alter table badges        drop column if exists name_th;
alter table categories    drop column if exists disclaimer_th;
alter table countries     drop column if exists name_th;
alter table franchises    drop column if exists invite_template_th;
alter table home_promos   drop column if exists title_th, drop column if exists body_th;
alter table member_tiers  drop column if exists name_th, drop column if exists benefits_th;
alter table notices       drop column if exists title_th, drop column if exists body_th;
