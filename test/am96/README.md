# am96 검증 기록 (2027-01-01)

윤승 님 확정 요청(`attachments/2027-01-01/IMG_7398-…jpg`) — 🎧 상단 BGM 미니 배지(`#bgm-now-pill`) 위로 이동 · 10초 자동 숨김

## feat(am96) 커밋
- `7e1651b` feat(am96): 광장 BGM 미니 필 위로 이동(모바일 2번째 줄 중앙 · 데스크톱 `.topbar` 바로 아래) + 곡 시작·전환·라디오 복귀 뒤 10초만 표시 후 opacity 페이드아웃(`pointer-events:none`) · `v=20270101am96`

## 바뀐 것
- `index.html`
  - `.bgm-now-pill` 기본 `opacity:0 · pointer-events:none · transition:opacity .55s ease` → `.vis` 일 때만 `opacity:.94 · pointer-events:auto` (`.hud button{pointer-events:auto}` 보다 우선하도록 `.hud .bgm-now-pill` 특이도 사용)
  - `.bgm-now-pill.row2{ transform:translate(-50%,-50%) }` — 모바일에서 JS 가 2번째 줄 중심의 `top`·`max-width` 를 실측 px 로 넣는다
  - `@media (max-width:430px){ .hint{ top:calc(var(--safe-t) + 96px) } }` — 필이 숨은 뒤 안내 문구 기본값도 콘서트장 버튼 줄 아래로
  - 캐시버스터 `main.js?v=20270101am96`
- `main.js`
  - `BGM_PILL_SHOW_MS = 10000` · `bgmPillRevealUntil` · `bgmPillKey` · `bgmPillWasAudible` · `bgmPillHideTimer`
  - `bgmNowPillState()`: 표시(`show`)가 참일 때 ① 처음 재생 시작(`wasAudible` false→true) ② 곡 전환(`bgmIdx|audio.src` 키 변경) ③ 전광판/콘서트 소리 양보 뒤 라디오 복귀 → 10초 타이머 새로 시작. 만료 시 `.vis` 제거(opacity 페이드아웃 .55s · `pointer-events:none`), 700ms 뒤 `hidden`. 양보·꺼짐은 예전처럼 즉시 `hidden`
  - `layoutBgmNowPill()`: ≤430px 에서 실제 DOM 사각형으로 — 세로 기준 = 콘서트장 버튼 중심(없으면 `.topbar` 2번째 줄), 좌우 장애물(콘서트장 버튼 · 상단 아이콘/배지 · 안내문구)과 안 겹치는 `max-width` 를 계산해 `.row2` 로 배치. 자리가 없으면(≤360 등) `.topbar` 바로 아래로 폴백. 바텀시트가 여는 동안(`html.sheet-open`)은 고정 버튼이 숨으므로 재배치를 쉰다
  - `window.__wcBgm.pill()` 검증 훅 추가 · `world.js?v=20270101am96`
- `world.js` 변경 없음

## 로컬 QA — `qa_am96.py local` → `qa_am96_local.json` (70/70 PASS)
- 정적: 캐시버스터 · 10초 상수 · CSS(`opacity:0`/`pointer-events:none`/`transition`/`.vis`/`.row2`/힌트) · 탭 핸들러 유지 · am94/am95 기능 문자열(19곡 · 세로 TV 16편 · 소원 비번 SHA-256 · 복주머니 히트박스 · 불꽃 완화 상수)
- 데스크톱 1280×800: 첫 재생 시작 → 10초 타이머(showMs 10000) · t≈2s 표시(`.vis` · opacity .94 · pe auto) · `.topbar` 바로 아래 중앙(y=topbar.bottom+4=50) · 겹침 0 · 필 실제 좌표 탭 → `#bgm-sheet` 열림 · 10초 만료 시각(+17ms)에 숨김 시작 · 최종 opacity 0 · pe none · hidden · aria-hidden · 숨은 필은 elementFromPoint ≠ 필(탭 안 가로챔)
- 곡 전환(다음 곡): 제목 변경 + 새 10초 타이머 → t≈2s 다시 표시 → 10초 뒤 숨김(+259ms)
- 라디오 복귀: 전광판 소리 ON → 즉시 숨김(hidden true · pe none) → OFF → 광장 BGM 복귀와 함께 다시 10초 표시(remain 9993ms) → t≈2s 표시 → 10초 뒤 숨김(+246ms)
- 모바일 390×844 · 402×874 · 430×932 (+375×812 · 402×700 inapp-short): t≈2s 표시 · 30/30 눈송이 배지 아래 · 가로 중앙(±1px) · 콘서트장 버튼과 같은 줄(`row2`) · 겹침 0(콘서트장 · 프로필 · 음소거 · 상단 HUD · `#hint`) · 390 은 터치 탭 → `#bgm-sheet` 열림 · 390 은 10초 뒤 숨김(+6ms)
  - 402(줄바꿈 흉내: `.topright` 215px 로 실기기처럼 👤·🔇 가 2번째 줄로 내려간 2줄 `.topbar`): 필이 2번째 줄 중앙(y 59.5~83.5 · x 119~283) — 콘서트장(오른쪽 끝 113)과 👤(왼쪽 339) 사이, 겹침 0
- pageerror 0 · console error 0 · 4xx/5xx 0 (모든 컨텍스트) · 실 DB 쓰기 0(`/rest/v1` 전부 mock 이 201 로 가로챔 · supabase 누수 0)

## 라이브 QA — `qa_am96.py live` → `qa_am96_live.json` (15/15 PASS)
- GitHub Pages `built` (`7e1651b`, 2027-01-01T14:24:29Z) 확인 후
- md5 일치: index.html `f6e17bd8f98e0adc8f8c679f3b3cc071` · main.js `7571e4fe64a6835f069cb0f676ce87a3` · world.js `a7fec5c89f55e15894a26f9bf4a5272f`
- 라이브 모바일 402×874: 첫 재생 표시 → t≈2s 겹침 0 · 2번째 줄 중앙(y 59.5 · x 133.7~268.3) → 10초 만료 뒤 숨김(+40ms · opacity 0 · pe none · hidden)
- 라이브 데스크톱 1280×800: t≈2s 표시 · `.topbar` 아래 중앙(y 50) · 겹침 0 · 필 탭 → `#bgm-sheet` → 다음 곡 전환 시 다시 표시 → 10초 뒤 숨김(+432ms)
- 콘솔/4xx 0 · 실 DB 쓰기 0

## 스크린샷
- `downloads/am96_live_mobile_pill.png` — 라이브 모바일 402×874 · 표시 중(t≈2s) (같은 파일 아님 · `shots/` 에 로컬본)
- `shots/mobile_402_wrapped_t2.png` — 실기기처럼 2줄 `.topbar`(👤·🔇 둘째 줄) 흉내 · 2번째 줄 중앙 배치
- `shots/desktop_1280_t2.png` · `shots/mobile_390_t2.png` · `shots/mobile_402_t2.png` · `shots/mobile_430_t2.png` · `shots/mobile_375_t2.png`
- `shots/mobile_390_t115.png` — t≈11.5s 숨김 뒤 · `shots/live_desktop_1280_t2.png` — 라이브 데스크톱
