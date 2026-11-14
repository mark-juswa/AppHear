-- AppHear two-device conversation (twoDeviceConversation flag), on top of 20261102_remote_conversation.sql.
-- Run that file first, then this one (SQL Editor -> paste -> Run). Safe to re-run.
--
-- What changes:
-- * Every message says who it came from:
--     signed  - the Deaf user's signed message, said aloud by the hearing user's phone (host)
--     hearing - the hearing person's spoken or typed reply (host)
--     typed   - the Deaf user typed it on the receiver phone (viewer)
--   Older clients that send no kind get 'hearing', which is what they always sent.
-- * The viewer may now send messages, but only of kind 'typed'.
-- * plan: the sign clips the avatar plays for a message (filled from phase 2; null until then).
-- * Fix for the 20261102 file: Supabase keeps pgcrypto in the "extensions" schema, so the invite
--   functions need it on their search path (gen_random_bytes, digest).

alter table public.remote_conversation_messages
    add column if not exists kind text not null default 'hearing';
alter table public.remote_conversation_messages
    drop constraint if exists remote_conversation_messages_kind_check;
alter table public.remote_conversation_messages
    add constraint remote_conversation_messages_kind_check check (kind in ('signed', 'hearing', 'typed'));
alter table public.remote_conversation_messages
    add column if not exists plan jsonb check (plan is null or pg_column_size(plan) <= 16384);

-- Host: signed and hearing messages. Viewer: typed messages. Both only while the conversation is open
-- and both phones have joined.
drop policy if exists remote_messages_host_insert on public.remote_conversation_messages;
create policy remote_messages_host_insert on public.remote_conversation_messages
    for insert to authenticated with check (sender_id = auth.uid() and kind in ('signed', 'hearing') and exists (
        select 1 from public.remote_conversations c
        where c.id = conversation_id and c.host_id = auth.uid()
          and c.viewer_id is not null and c.ended_at is null));

drop policy if exists remote_messages_viewer_insert on public.remote_conversation_messages;
create policy remote_messages_viewer_insert on public.remote_conversation_messages
    for insert to authenticated with check (sender_id = auth.uid() and kind = 'typed' and plan is null and exists (
        select 1 from public.remote_conversations c
        where c.id = conversation_id and c.viewer_id = auth.uid() and c.ended_at is null));

revoke insert on public.remote_conversation_messages from authenticated;
grant insert (id, conversation_id, body, kind, plan) on public.remote_conversation_messages to authenticated;

alter function public.remote_new_invite(uuid) set search_path = public, extensions;
alter function public.join_remote_conversation(text, text, text) set search_path = public, extensions;
