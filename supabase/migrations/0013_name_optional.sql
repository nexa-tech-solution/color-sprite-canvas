-- Ask for the artist name only when entering a contest, never on first launch.
-- A device gets a nameless players row so it can collect stars (daily gift) before choosing a name.
alter table public.players alter column name drop not null;

create or replace function public.claim_daily_checkin() returns boolean
language plpgsql security definer set search_path = public as $$
begin
 if auth.uid() is null then raise exception 'not_signed_in'; end if;
 insert into public.players(device_id) values(auth.uid()) on conflict (device_id) do nothing;
 perform pg_advisory_xact_lock(hashtext(auth.uid()::text));
 insert into public.point_ledger(device_id, delta, reason, ref)
 values(auth.uid(), 10, 'daily', (now() at time zone 'Asia/Ho_Chi_Minh')::date::text)
 on conflict do nothing;
 return found;
end $$;

notify pgrst, 'reload schema';
