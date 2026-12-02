-- Re-score after publishing: the judge changes a score in /admin, this re-ranks the contest and
-- moves prize stars to the new podium (resize, move or take back each 'prize' row). Safe to run again.
create or replace function public.rerank_contest(p_contest_id uuid) returns void
language plpgsql security definer set search_path = public as $$
declare
  c public.contests;
begin
  if not public.is_admin() then raise exception 'admin_only'; end if;
  select * into c from public.contests where id = p_contest_id for update;
  if c.id is null then raise exception 'contest_not_found'; end if;
  if not c.results_published then raise exception 'not_published'; end if;

  -- Clear first: submissions_one_rank_per_contest is checked row by row, so swapping places in one UPDATE would collide.
  update public.submissions set rank = null where contest_id = p_contest_id;
  update public.submissions sub set rank = ranked.place
  from (
    select id, row_number() over (order by score desc nulls last, created_at asc) as place
    from public.submissions where contest_id = p_contest_id
  ) ranked
  where sub.id = ranked.id;

  delete from public.point_ledger l
  where l.reason = 'prize' and l.ref = p_contest_id::text
    and not exists (
      select 1 from public.submissions s
      where s.contest_id = p_contest_id and s.device_id = l.device_id
        and s.rank <= 3 and s.score is not null and c.prizes[s.rank] is not null
    );
  insert into public.point_ledger (device_id, delta, reason, ref)
    select device_id, c.prizes[rank], 'prize', p_contest_id::text
    from public.submissions
    where contest_id = p_contest_id and rank <= 3 and score is not null and c.prizes[rank] is not null
  on conflict (device_id, reason, ref) where reason in ('entry', 'prize', 'purchase')
  do update set delta = excluded.delta;
end $$;

revoke execute on function public.rerank_contest(uuid) from anon;
