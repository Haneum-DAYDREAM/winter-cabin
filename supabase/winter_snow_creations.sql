-- ────────────────────────────────────────────────────────────────
--  Winter Daydream · 눈사람/눈오리 공유 저장소 (12시간 동안 서버에 남김)
--  Supabase 대시보드 → SQL Editor 에 그대로 붙여 실행하세요.
--  · 읽기/추가/삭제: 누구나(anon) 가능 — 만든 사람 id(owner_id)로 '내 것'을 구분합니다
--  · 12시간이 지난 행은 조회(created_at >= now() - 12h)에서 빠지므로 화면에 뜨지 않습니다
-- ────────────────────────────────────────────────────────────────

create table if not exists public.winter_snow_creations (
  id          text        primary key,                -- 클라이언트가 발급 (s…/d…/room_…/vote_…/chat_…/visit_…)
  kind        text        not null,                   -- 'snowman' | 'duck' | 'vote' | 'room_tree' | 'room_fire' | 'room_frame' | 'chat' | 'visit'
  x           double precision not null,
  z           double precision not null,
  rot         double precision not null default 0,
  scarf       integer     not null default 0,         -- 목도리 색 (0이면 기본색). integer 라 글자는 못 담습니다
  nickname    text        not null default '',
  species     text        not null default 'deer',    -- deer | cat | dog | mouse (투표: 선택한 머리색 / 채팅: 채팅 내용 / 접속: admin|guest)
  owner_id    text        not null default '',        -- 기기별 영구 식별자
  created_at  timestamptz not null default now()
);

-- 만든 시각으로 12시간 안의 것만 빠르게 조회
create index if not exists winter_snow_creations_created_at_idx
  on public.winter_snow_creations (created_at desc);

-- ── 행 종류별로 어떤 칸에 무엇을 담는지 (관리자 로그 조회)
--   snowman / duck : x, z, rot, scarf, nickname, species(캐릭터 · 황금은 deer_gold / duck_gold), owner_id
--   vote_…         : species = 투표한 머리색 키, owner_id = 투표자
--   room_tree_…    : scarf = 트리 색 인덱스 / room_fire : scarf = 1(켜짐) · 0(꺼짐) / room_frame_… : scarf = 사진 번호
--   chat_…         : nickname = 보낸 사람 닉네임, species = 채팅 내용(최대 40자), created_at = 보낸 시각
--   visit_…        : nickname = 들어온 사람 닉네임, species = 'admin'(관리자 URL) | 'guest'(일반), created_at = 입장 시각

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

-- 2) 추가 — 누구나 (눈사람·눈오리·투표·방 상태·채팅·접속 기록)
create policy "winter snow creations write"
  on public.winter_snow_creations
  for insert
  to anon, authenticated
  with check (kind in ('snowman', 'duck', 'vote', 'room_tree', 'room_fire', 'room_frame', 'chat', 'visit'));

-- 3) 삭제 — 누구나 (내가 만든 것만 화면에서 치울 수 있습니다)
create policy "winter snow creations delete"
  on public.winter_snow_creations
  for delete
  to anon, authenticated
  using (true);
