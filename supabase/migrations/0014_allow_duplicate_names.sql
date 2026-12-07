-- Kids may share a nickname; the app tells entries apart by submission id, not by name.
drop index if exists public.players_name_unique;

-- Kept for older app builds that still call it: every name is available now.
create or replace function public.name_available(p_name text) returns boolean
language sql stable security definer set search_path = public as $$ select true $$;

notify pgrst, 'reload schema';
