-- ────────────────────────────────────────────────────────────────
--  Winter Daydream · 눈사람/눈오리 공유 저장소 (12시간 동안 서버에 남김)
--  Supabase 대시보드 → SQL Editor 에 그대로 붙여 실행하세요.
--  · 읽기/추가/삭제: 누구나(anon) 가능 — 만든 사람 id(owner_id)로 '내 것'을 구분합니다
--  · 12시간이 지난 행은 조회(created_at >= now() - 12h)에서 빠지므로 화면에 뜨지 않습니다
-- ────────────────────────────────────────────────────────────────

create table if not exists public.winter_snow_creations (
  id          text        primary key,                -- 클라이언트가 발급 (s…/d…)
  kind        text        not null,                   -- 'snowman' | 'duck'
  x           double precision not null,
  z           double precision not null,
  rot         double precision not null default 0,
  scarf       integer     not null default 0,         -- 목도리 색 (0이면 기본색)
  nickname    text        not null default '',
  species     text        not null default 'deer',    -- deer | cat | dog | mouse
  owner_id    text        not null default '',        -- 기기별 영구 식별자
  created_at  timestamptz not null default now()
);

-- 만든 시각으로 12시간 안의 것만 빠르게 조회
create index if not exists winter_snow_creations_created_at_idx
  on public.winter_snow_creations (created_at desc);

-- 행 수준 보안
alter table public.winter_snow_creations enable row level security;

drop policy if exists "winter snow creations read"   on public.winter_snow_creations;
drop policy if exists "winter snow creations write"  on public.winter_snow_creations;
drop policy if exists "winter snow creations delete" on public.winter_snow_creations;

-- 1) 읽기 — 누구나 (12시간 안의 눈사람·눈오리를 모두 받아 봅니다)
create policy "winter snow creations read"
  on public.winter_snow_creations
  for select
  to anon, authenticated
  using (true);

-- 2) 추가 — 누구나
create policy "winter snow creations write"
  on public.winter_snow_creations
  for insert
  to anon, authenticated
  with check (kind in ('snowman', 'duck'));

-- 3) 삭제 — 누구나 (내가 만든 것만 화면에서 치울 수 있습니다)
create policy "winter snow creations delete"
  on public.winter_snow_creations
  for delete
  to anon, authenticated
  using (true);
