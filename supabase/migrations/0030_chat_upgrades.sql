-- 0030: chat read receipts and up to four photos per message (Phase 23A).
-- Typing is not stored anywhere: the apps share it live over Realtime presence, so this file has no table for it.

-- ===== Several photos per message =====
-- image_path stays for old messages and for the inbox preview; for a new message it is always the first of image_paths.
alter table messages add column image_paths text[] not null default '{}';
alter table messages add constraint messages_image_paths_max check (cardinality(image_paths) <= 4);

create or replace function app.check_message_image() returns trigger language plpgsql set search_path = public as $$
declare p text; pat text := '^' || new.conversation_id::text || '/[A-Za-z0-9._-]{1,100}$';
begin
  if cardinality(new.image_paths) > 0 then new.image_path := new.image_paths[1]; end if;
  if new.image_path is not null and new.image_path !~ pat then raise exception 'invalid photo path'; end if;
  foreach p in array new.image_paths loop
    if p !~ pat then raise exception 'invalid photo path'; end if;
  end loop;
  return new;
end $$;

-- ===== Read receipts =====
-- The read time is always the server's clock, never the phone's, so "Seen" compares like with like even if a phone's clock is wrong.
create function app.stamp_last_read() returns trigger language plpgsql set search_path = public as $$
begin
  -- Only for a signed-in person's own update; the server's own jobs and tests may still set any time.
  if auth.uid() is not null and new.last_read_at is distinct from old.last_read_at then new.last_read_at := now(); end if;
  return new;
end $$;
revoke all on function app.stamp_last_read() from public, anon, authenticated;
create trigger conversation_members_stamp_read before update of last_read_at on conversation_members for each row execute function app.stamp_last_read();

-- conversation_members is readable only by its own row, so the other side's read time comes through this function, for members only.
create function public.chat_seen(p_conversation uuid) returns timestamptz
language plpgsql stable security definer set search_path = public as $$
begin
  if auth.uid() is null or not exists (select 1 from conversation_members where conversation_id = p_conversation and user_id = auth.uid()) then
    raise exception 'this is not your chat';
  end if;
  return (select max(last_read_at) from conversation_members where conversation_id = p_conversation and user_id <> auth.uid());
end $$;
revoke all on function public.chat_seen(uuid) from public, anon;
grant execute on function public.chat_seen(uuid) to authenticated;
