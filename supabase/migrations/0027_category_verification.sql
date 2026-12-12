-- Phase 21B: what each category requires before a provider is "verified", and the documents that prove it.
-- A provider is verified when their category lists required documents and every one of them is approved.
-- A category with no required documents never shows a verified badge (there is nothing to check).
alter table categories
  add column required_documents text[] not null default '{}',
  add column disclaimer_en text check (disclaimer_en is null or char_length(disclaimer_en) <= 500),
  add column disclaimer_th text check (disclaimer_th is null or char_length(disclaimer_th) <= 500),
  add column privacy_level text not null default 'standard' check (privacy_level in ('standard', 'private'));
-- Categories are readable by everyone already; the new columns (documents list, disclaimer, privacy) are too.
grant select (required_documents, disclaimer_en, disclaimer_th, privacy_level) on categories to anon, authenticated;

alter table vendors add column verified boolean not null default false;
grant select (verified) on vendors to anon, authenticated;

create table vendor_documents (
  id uuid primary key default gen_random_uuid(),
  vendor_id uuid not null references vendors(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  label text not null check (char_length(label) between 2 and 60),
  path text not null check (char_length(path) <= 200),
  status text not null default 'pending' check (status in ('pending', 'approved', 'rejected')),
  reason text check (reason is null or char_length(reason) <= 200),
  reviewed_by uuid references profiles(id),
  reviewed_at timestamptz,
  created_at timestamptz not null default now(),
  unique (vendor_id, label)
);
create index vendor_documents_queue_idx on vendor_documents (franchise_id, created_at) where status = 'pending';
alter table vendor_documents enable row level security;
create policy vendor_documents_read on vendor_documents for select to authenticated
  using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
revoke all on vendor_documents from anon, authenticated;
grant select on vendor_documents to authenticated;

-- Recomputes the verified flag of one provider.
create function app.refresh_verified(p_vendor uuid) returns void language plpgsql security definer set search_path = public as $$
declare v vendors; req text[]; ok boolean;
begin
  select * into v from vendors where id = p_vendor;
  if v.id is null then return; end if;
  select c.required_documents into req from categories c where c.id = v.category_id;
  ok := v.approved and coalesce(array_length(req, 1), 0) > 0
    and not exists (select 1 from unnest(req) l where not exists (select 1 from vendor_documents d where d.vendor_id = v.id and d.label = l and d.status = 'approved'));
  if v.verified is distinct from ok then update vendors set verified = ok where id = v.id; end if;
end $$;
revoke all on function app.refresh_verified(uuid) from public, anon, authenticated;

create function app.vendors_verified_trigger() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform app.refresh_verified(new.id);
  return null;
end $$;
revoke all on function app.vendors_verified_trigger() from public, anon, authenticated;
create trigger vendors_z_verified after update of approved, category_id on vendors for each row execute function app.vendors_verified_trigger();

-- Master: the requirements of one category.
create function public.set_category_requirements(p_category uuid, p_documents text[], p_disclaimer_en text, p_disclaimer_th text, p_privacy text) returns void
language plpgsql security definer set search_path = public as $$
declare docs text[]; d text; en text := nullif(btrim(coalesce(p_disclaimer_en, '')), ''); th text := nullif(btrim(coalesce(p_disclaimer_th, '')), ''); v uuid;
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if not exists (select 1 from categories where id = p_category) then raise exception 'category not found'; end if;
  docs := '{}';
  foreach d in array coalesce(p_documents, '{}') loop
    d := btrim(d);
    if d = '' then continue; end if;
    if char_length(d) not between 2 and 60 then raise exception 'document names must be 2 to 60 characters'; end if;
    if not (d = any(docs)) then docs := docs || d; end if;
  end loop;
  if array_length(docs, 1) > 8 then raise exception 'a category can require 8 documents at most'; end if;
  if char_length(coalesce(en, '')) > 500 or char_length(coalesce(th, '')) > 500 then raise exception 'disclaimer is too long'; end if;
  if p_privacy not in ('standard', 'private') then raise exception 'privacy level is not allowed'; end if;
  update categories set required_documents = docs, disclaimer_en = en, disclaimer_th = th, privacy_level = p_privacy where id = p_category;
  for v in select id from vendors where category_id = p_category loop perform app.refresh_verified(v); end loop;
end $$;

-- Provider: send (or replace) one required document. The file is already in their own folder of the private vendor-documents bucket.
create function public.submit_vendor_document(p_label text, p_path text) returns void language plpgsql security definer set search_path = public as $$
declare v vendors; req text[];
begin
  select * into v from vendors where id = auth.uid();
  if v.id is null then raise exception 'only providers can send documents'; end if;
  select c.required_documents into req from categories c where c.id = v.category_id;
  if p_label is null or not (p_label = any(coalesce(req, '{}'))) then raise exception 'this document is not required for your category'; end if;
  if p_path is null or p_path !~ ('^' || v.id::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  insert into vendor_documents (vendor_id, franchise_id, label, path) values (v.id, v.franchise_id, p_label, p_path)
  on conflict (vendor_id, label) do update set path = excluded.path, status = 'pending', reason = null, reviewed_by = null, reviewed_at = null, created_at = now();
  perform app.refresh_verified(v.id);
end $$;

-- Franchise staff (own franchise) or the Master: approve or reject. A rejection needs a reason the provider can read.
create function public.review_vendor_document(p_document uuid, p_approve boolean, p_reason text) returns void language plpgsql security definer set search_path = public as $$
declare d vendor_documents; why text := nullif(btrim(coalesce(p_reason, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into d from vendor_documents where id = p_document;
  if d.id is null then raise exception 'document not found'; end if;
  if not (app.is_master() or app.is_staff_of(d.franchise_id)) then raise exception 'not allowed'; end if;
  if d.status <> 'pending' then raise exception 'document was already reviewed'; end if;
  if not p_approve and (why is null or char_length(why) not between 3 and 200) then raise exception 'say why the document was rejected'; end if;
  update vendor_documents set status = case when p_approve then 'approved' else 'rejected' end, reason = case when p_approve then null else why end, reviewed_by = auth.uid(), reviewed_at = now() where id = d.id;
  perform app.refresh_verified(d.vendor_id);
  perform app.queue_push(d.vendor_id,
    case when p_approve then 'Document approved' else 'Document rejected' end, d.label || case when p_approve then '' else ': ' || why end,
    case when p_approve then 'เอกสารได้รับการอนุมัติ' else 'เอกสารไม่ผ่าน' end, d.label || case when p_approve then '' else ': ' || why end,
    jsonb_build_object('kind', 'alerts'));
end $$;

-- The public web page hides the address and description of a shop in a private category.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified,
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;

revoke all on function public.set_category_requirements(uuid, text[], text, text, text) from public, anon;
revoke all on function public.submit_vendor_document(text, text) from public, anon;
revoke all on function public.review_vendor_document(uuid, boolean, text) from public, anon;
grant execute on function public.set_category_requirements(uuid, text[], text, text, text) to authenticated;
grant execute on function public.submit_vendor_document(text, text) to authenticated;
grant execute on function public.review_vendor_document(uuid, boolean, text) to authenticated;

-- True when the caller may read the documents in a provider's folder: the Master, or staff of that provider's franchise.
create function app.can_review_documents(p_folder text) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(p_folder) then exists (select 1 from vendors v where v.id = p_folder::uuid and (app.is_master() or app.is_staff_of(v.franchise_id))) else false end
$$;
revoke all on function app.can_review_documents(text) from public, anon;
grant execute on function app.can_review_documents(text) to authenticated;

-- ===== Storage: private documents. The provider writes and reads their own folder; their franchise staff and the Master read. =====
do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('vendor-documents', 'vendor-documents', false) on conflict (id) do nothing;
    execute $p$create policy vendor_documents_own_write on storage.objects for insert to authenticated
      with check (bucket_id = 'vendor-documents' and (storage.foldername(name))[1] = auth.uid()::text and exists (select 1 from vendors where id = auth.uid()))$p$;
    execute $p$create policy vendor_documents_own_update on storage.objects for update to authenticated
      using (bucket_id = 'vendor-documents' and (storage.foldername(name))[1] = auth.uid()::text and exists (select 1 from vendors where id = auth.uid()))$p$;
    execute $p$create policy vendor_documents_read on storage.objects for select to authenticated
      using (bucket_id = 'vendor-documents' and ((storage.foldername(name))[1] = auth.uid()::text or app.can_review_documents((storage.foldername(name))[1])))$p$;
  end if;
end $$;
