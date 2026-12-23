// iOS Safari / X 인앱 브라우저 강제 확대(핀치·더블탭·입력창 줌) 완전 차단
// (2026-12-11) 전광판은 3D VideoTexture 라 iframe 예외가 필요 없다 — 채널 목록만 예외.
if (typeof document !== 'undefined') {
  const inVideoFrame = (t) => {
    try { return !!(t && t.closest && t.closest('#tiktok-modal')); } catch { return false; }
  };
  ['gesturestart', 'gesturechange', 'gestureend'].forEach((ev) => {
    document.addEventListener(ev, (e) => { if (inVideoFrame(e.target)) return; e.preventDefault(); }, { passive: false });
  });
  document.addEventListener('touchstart', (e) => {
    if (e.touches && e.touches.length > 1 && !inVideoFrame(e.target)) e.preventDefault();
  }, { passive: false });
  let lastTapAt = 0;
  document.addEventListener('touchend', (e) => {
    const t = Date.now();
    if (t - lastTapAt < 260 && e.target && !/^(INPUT|TEXTAREA|BUTTON)$/i.test(e.target.tagName)) {
      e.preventDefault();
    }
    lastTapAt = t;
  }, { passive: false });

  function resetViewportZoom() {
    try {
      const vp = document.querySelector('meta[name="viewport"]');
      if (vp) {
        vp.setAttribute('content', 'width=device-width, initial-scale=1.0, minimum-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover');
      }
      window.scrollTo(0, 0);
      if (document.documentElement) document.documentElement.scrollTop = 0;
      if (document.body) document.body.scrollTop = 0;
    } catch {}
  }
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', () => {
      if (window.visualViewport.scale > 1.02) {
        setTimeout(resetViewportZoom, 40);
      }
    });
  }
}

/*
 * 한음의 크리스마스 트리 — 조작 · 밤비 캐릭터 · 오너먼트/메모 · 실시간 함께 꾸미기
 */
import * as THREE from './three.module.min.js';
import {
  buildWorld, groundHeight, clamp, lerp, createOrnament, createOrnamentPreview, SNOWMAN_HEAD_Y,
  ORNAMENT_SHAPES, ORNAMENT_SHAPE_LABEL, ORNAMENT_COLORS, ORNAMENT_COLOR_LABEL,
  ORNAMENT_PATTERNS, ORNAMENT_PATTERN_LABEL,
} from './world.js?v=20261223pm8';
import {
  SPECIES, SPECIES_LABEL, SPECIES_EMOJI, FUR_TONES, furTones, SCARF_COLORS, SCARF_NAMES,
  HAT_TYPES, HAT_NAMES, HAT_NAMES_DEER, PRESETS, randomStyle, normalizeStyle,
  styleKey, buildPet, animateDeer,
  setPartyMode, applyParty, attachParty, detachParty, applyPartyLook,
  buildLightstick, applyAllWhite, buildSnowmanPartyHat, buildSnowmanSantaHat,
} from './characters.js?v=20261223pm8';

/* ------------------------------------------- 콘서트장 무대 뒤 전용 전광판 (2026-12-14)
   윤승 님 — "뒤에 전광판, 콘서트장 뒤에도 전광판 두어서 그 영상들 나오게 할 거야."
   "콘서트장 스크린응 cartoon이랑 omnibus 라이브클립도 추가해줘"
   "전광판 소리 들리게 / 조정할수있게 채널조종버튼이뜨게해줘"
   광장 전광판(TV_CHANNELS)과는 따로 가는 콘서트장 전용 화면이다.
   winter-tv-media 저장소의 영상들을 무대 뒤 LED 에서 재생하고, 소리 ON 및 채널 변경 지원. */
const CONCERT_SCREEN_SRC = '';                  // 한 편만 틀 때 쓰는 칸 (전체 URL 또는 TV_MEDIA 기준 파일명)
/* ------------------------------------------- 콘서트장 무대 LED 재생 목록 (2026-12-23pm1 · 팬콘 8편 · 눔이는 맨 마지막)
   2026-12-23 윤승 님 지시("콘서트장에 있는 영상들. 어, 지금 거 대신에 제보함에 있던 영상들로 교체해 줘.")로
   응원법·라이브 클립 대신 새 팬콘 영상 8편(광장 전광판 🎤 팬콘 탭과 같은 tv_fancon_01~07 + tv_edit_new_01 · 1280×720 · 4:3 블러 레터박스)을
   무대 뒤 LED 에서 순서대로 튼다. src 는 concertScreenListNow() 에서 TV_MEDIA 기준 파일명으로 이어진다.
   2026-12-23pm1 윤승 님 "눔이영상은 맨마지막으로 무조건" — [팬콘] 눔이(tv_edit_new_01.mp4)를 맨 마지막 순서로 옮겼다.
   · 이전 목록(응원법 5편 + 라이브 클립 13편)은 아래 CONCERT_SCREEN_PLAYLIST_LEGACY 에 그대로 보존했다(파일도 삭제 안 함). */
const CONCERT_SCREEN_PLAYLIST = [
  { title: "[팬콘] 빵 · 이매진 데이드림 파플", src: 'tv_fancon_01.mp4', poster: 'assets/tv_fancon_01_poster.jpg', dur: 509.87 },
  { title: "[팬콘] 빵 · 아앤아 (i&i)", src: 'tv_fancon_02.mp4', poster: 'assets/tv_fancon_02_poster.jpg', dur: 170.57 },
  { title: "[팬콘] 빵 · 믿썸나 헬라스 워너", src: 'tv_fancon_03.mp4', poster: 'assets/tv_fancon_03_poster.jpg', dur: 319.96 },
  { title: "[팬콘] elv · 스물셋", src: 'tv_fancon_04.mp4', poster: 'assets/tv_fancon_04_poster.jpg', dur: 113.73 },
  { title: "[팬콘] elv · Standing next to you", src: 'tv_fancon_05.mp4', poster: 'assets/tv_fancon_05_poster.jpg', dur: 207.3 },
  { title: "[팬콘] elv · MidsummerNight", src: 'tv_fancon_06.mp4', poster: 'assets/tv_fancon_06_poster.jpg', dur: 85.23 },
  { title: "[팬콘] elv · 자작곡🎄", src: 'tv_fancon_07.mp4', poster: 'assets/tv_fancon_07_poster.jpg', dur: 262.1 },
  /* 2026-12-23 pm5 윤승 님 추가 6편 → 총 13편 (빵 7 + elv 4 + 먕ㅇㅣ 1 + 쩰리 1) */
  { title: "[팬콘] 빵 · Lucky boy", src: 'tv_fancon_08.mp4', poster: 'assets/tv_fancon_08_poster.jpg', dur: 176.9 },
  { title: "[팬콘] 빵 · kingdom come", src: 'tv_fancon_09.mp4', poster: 'assets/tv_fancon_09_poster.jpg', dur: 203.33 },
  { title: "[팬콘] 빵 · Imperfect", src: 'tv_fancon_10.mp4', poster: 'assets/tv_fancon_10_poster.jpg', dur: 193.58 },
  { title: "[팬콘] 먕ㅇㅣ · After the Dream", src: 'tv_fancon_11.mp4', poster: 'assets/tv_fancon_11_poster.jpg', dur: 159.91 },
  { title: "[팬콘] 쩰리 · 261220 킹덤컴", src: 'tv_fancon_12.mp4', poster: 'assets/tv_fancon_12_poster.jpg', dur: 207.4 },
  { title: "[팬콘] 빵 · It's christmas", src: 'tv_fancon_13.mp4', poster: 'assets/tv_fancon_13_poster.jpg', dur: 189.9 },
  /* 2026-12-23 pm4 윤승 님 선택 — "눔이 · 7.12초 (전광판 8번 + 제보함에서 삭제)": [팬콘] 눔이(tv_edit_new_01.mp4) 제거 → 총 7편(빵 3 + elv 4) */
];
/* (백업 · 2026-12-23 이전) 콘서트장 무대 LED 재생 목록 — 되돌리기용, 지우지 않는다 */
const CONCERT_SCREEN_PLAYLIST_LEGACY = [               // 여러 편을 순서대로 (응원법 영상 최상단 배치)
  { title: "CARTOON 응원법", src: 'fanchant_cartoon.mp4', poster: 'assets/tv_ch36_poster.jpg' },
  { title: "Omnibus 응원법", src: 'fanchant_omnibus.mp4', poster: 'assets/tv_ch37_poster.jpg' },
  { title: "SHINE 응원법", src: 'fanchant_shine.mp4', poster: 'assets/tv_ch39_poster.jpg' },
  { title: "LUCKY BOY 응원법", src: 'fanchant_lucky_boy.mp4', poster: 'assets/tv_ch40_poster.jpg' },
  { title: "친구에게 떨릴 수는 없는 거잖아 응원법", src: 'fanchant_friend.mp4', poster: 'assets/tv_ch38_poster.jpg' },
  { title: "Omnibus ㅣ O'CLOCK (딩고뮤직)", src: 'tv_dingo_omnibus.mp4', poster: 'assets/tv_dingo_omnibus_poster.jpg' },
  { title: "CARTOON Live Clip", src: 'tv_live_cartoon.mp4', poster: 'assets/tv_live_cartoon_poster.jpg' },
  { title: "CARTOON (아이돌 라디오 올라이브)", src: 'tv_idol_radio_cartoon.mp4', poster: 'assets/tv_idol_radio_cartoon_poster.jpg' },
  /* 2026-12-20 윤승 님 — TJ 노래방 '장한음 - CARTOON (노래방)' (1276×720 · 1분 41초 · 출처 @cha0llasseum) */
  { title: "🎵 장한음 - CARTOON (노래방)", src: 'tv_cartoon_karaoke.mp4', poster: 'assets/tv_cartoon_karaoke_poster.jpg' },
  { title: "Omnibus Live Clip", src: 'tv_live_omnibus.mp4', poster: 'assets/tv_ch35_poster.jpg' },
  { title: "i&i 최초 공개 무대 (쇼! 챔피언)", src: './assets/tv_ch02.mp4', poster: 'assets/tv_ch02_poster.jpg' },
  { title: "i&i (더쇼 260728 방송)", src: 'tv_theshow_ii.mp4', poster: 'assets/tv_theshow_ii_poster.jpg' },
  { title: "Only 1 (3주년 스페셜 라이브)", src: 'tv_live_only1_3rd.mp4', poster: 'assets/tv_live_only1_3rd_poster.jpg' },
  { title: "Kingdom Come (3주년 스페셜 라이브)", src: 'tv_live_kingdom_3rd.mp4', poster: 'assets/tv_live_kingdom_3rd_poster.jpg' },
  { title: "Constellation (2026 Kstyle PARTY)", src: 'tv_kstyle_constellation.mp4', poster: 'assets/tv_kstyle_constellation_poster.jpg' },
  { title: "Only 1 (2026 Kstyle PARTY)", src: 'tv_kstyle_only1.mp4', poster: 'assets/tv_kstyle_only1_poster.jpg' },
  { title: "Kingdom Come (2026 Kstyle PARTY)", src: 'tv_kstyle_kingdom.mp4', poster: 'assets/tv_kstyle_kingdom_poster.jpg' },
  { title: "WANNA (2026 Kstyle PARTY)", src: 'tv_kstyle_wanna.mp4', poster: 'assets/tv_kstyle_wanna_poster.jpg' },
];


/* ------------------------------------------- 장한음 TV 전광판 채널 (MP4 직접 재생, 2026-12-11)
   유튜브 iframe 대신 이 MP4 들을 3D 전광판 화면에 VideoTexture 로 입혀 재생한다.
   지금 16개 채널 — 2026-12-12 윤승 님 지시로 6개(WANNA 엠카운트다운 · 첫사랑 MV · SHINE MV ·
   부산 버스킹 3곡)를 더하고 전체 순서를 랜덤으로 다시 섞었다(파일 이름은 그대로 두고 배열 순서·n 만 1~16 재정렬).
   · WANNA Official MV — 1280×720 · 3분 13초 · 24.1MB (장한음 JANGHANEUM)
   · i&i 최초 공개 무대 — 쇼! 챔피언 · 1280×720 · 3분 00초 · 23.5MB
   · 내일에서 기다릴게 풀직캠 — 계급 결정전(BOYS PLANET) · 1280×720 · 1분 26초 · 18.1MB
   · WANNA · 뮤직뱅크 — KBS 뮤직뱅크 무대 · 1280×720 · 3분 00초 · 43.9MB (2026-12-11 고화질 1.8Mbps)
   · WANNA · 쇼! 음악중심 — MBC 260404 방송 · 1280×720 · 3분 04초 · 44.7MB (2026-12-11 고화질 1.8Mbps)
   · 친구에게 떨릴 수는 없는 거잖아 · 뮤직뱅크 — KBS 260717 방송 · 1280×720 · 3분 41초 · 44.2MB
   · Florist · 엠카운트다운 — Mnet 240328 방송 · 1280×720 · 3분 00초 · 43.7MB
   · Little Star · Cover — 원곡 스탠딩 에그 · 1280×720 · 3분 28초 · 43.9MB
   · Omnibus · 쇼! 음악중심 — MBC 251213 방송 · 1280×720 · 3분 40초 · 44.0MB
   · Seishun Sick · Cover — 원곡 Fujii Kaze · 1280×720 · 4분 30초 · 50.0MB
   · WANNA · 엠카운트다운 — Mnet 260409 방송 · 1280×720 · 3분 03초 · 50.1MB (2026-12-12 추가)
   · 첫사랑 Official MV — 한음 HANEUM · 1280×720 · 3분 30초 · 22.6MB (2026-12-12 추가)
   · SHINE Official MV — 장한음 JANGHANEUM · 1280×720 · 2분 56초 · 16.0MB (2026-12-12 추가)
   · i&i · 부산 버스킹 — BEAT ON STREET VOL.2 IN BUSAN · 1280×720 · 2분 56초 · 25.0MB (2026-12-12 추가, .mov 리먹싱)
   · 친구에게 떨릴 수는 없는 거잖아 · 부산 버스킹 — BEAT ON STREET VOL.2 IN BUSAN · 1280×720 · 3분 35초 · 38.4MB
   · Only1 · 부산 버스킹 — BEAT ON STREET VOL.2 IN BUSAN · 1280×720 · 3분 27초 · 44.5MB
   2026-12-13 — CH 17~31(자컨 브이로그)은 고화질 원본을 새 저장소(winter-tv-media)로 옮겼다.
   긴 영상은 parts/partDur 로 조각을 나눠 두고 플레이어가 이어서 재생한다(포스터는 여기 assets 에 그대로).
   채널을 더하려면 여기에 한 줄만 추가하면 전광판 ◀ ▶ · 목록이 자동으로 따라온다.
   (전광판은 2026-12-10 부터 본섭 전체 공개 — TV_PUBLIC 스위치) */
/* 고화질 영상 저장소 (2026-12-13) — GitHub 파일 업로드 한도 때문에 긴 영상은 조각으로 나뉘어 있고,
   플레이어가 조각을 차례로 이어 붙여 하나의 영상처럼 재생한다(parts/partDur). */
const TV_MEDIA = 'https://haneum-daydream.github.io/winter-tv-media/';

/* ------------------------------------------- 오두막 벽난로 위 세로형(9:16) TV 재생 목록 (2026-12-23am1)
   윤승 님 — "이 자리에 세로형 티비 두고 세로형 영상도 틀고싶어" · 릴스 링크 추가("ㅇㅇ")
   · 1번 It's Christmas (선공개곡) — X @1002millionstar 2134535888818635001 (1440×2560 · 4:05)
        → tv_vertical_01.mp4 (720×1280 · H.264 yuv420p 30fps · AAC 44.1kHz · 43.8MB)
   · 2번 MidsummerNight (낮공) — X @1002millionstar 2135573026536370505 (2160×3840 · 1:24) [인스타 릴스 DhMIEHZvqTD 도 같은 영상 — 릴스가 막히면 쓰라고 백업 X 링크]
        → tv_vertical_02.mp4 (720×1280 · H.264 yuv420p 30fps · AAC 44.1kHz)
   오두막에 들어가면 세로형 TV 가 바로 자동 재생(기본 무음 · 두 편 순환)되고,
   TV 화면을 터치하면 소리 ON/OFF 토글 토스트가 뜬다. 세로 영상을 더 받으면 이 배열에 한 줄만 추가하면 된다. */
const VERTICAL_TV_PLAYLIST = [
  { title: "It's Christmas (선공개곡)", sub: '261220 팬콘 · @1002millionstar · 4:05', src: 'tv_vertical_01.mp4', poster: 'assets/tv_vertical_01_poster.jpg', dur: 245.17 },
  { title: 'MidsummerNight (낮공)', sub: '261220 낮공 · @1002millionstar · 1:24', src: 'tv_vertical_02.mp4', poster: 'assets/tv_vertical_02_poster.jpg', dur: 83.97 },
  { title: '몽이 · 스물셋', sub: '제보함 · 몽이 · 1:00', src: 'tv_vertical_03.mp4', poster: 'assets/tv_vertical_03_poster.jpg', dur: 60.02 },
];
/* 🕒 2026-12-23 윤승 님 — "그리고 전광판 영상들은 모두 동기화되기"
   UTC(Date.now()) 시계 기반 동기화: 각 영상 dur(초) 합 TOTAL 로 pos = (Date.now()/1000 % TOTAL) →
   지금 나와야 할 idx·offset 을 모든 접속자가 똑같이 계산한다. (dur 는 실제 파일 길이 — ffprobe 확인) */
function clockLoopAt(list, nowMs = Date.now()) {
  const arr = Array.isArray(list) ? list : [];
  const total = arr.reduce((s, it) => s + Math.max(0, Number(it && it.dur) || 0), 0);
  if (!(total > 0)) return null;
  const pos = (((nowMs / 1000) % total) + total) % total;
  let acc = 0;
  for (let i = 0; i < arr.length; i++) {
    const d = Math.max(0, Number(arr[i] && arr[i].dur) || 0);
    if (pos < acc + d || i === arr.length - 1) return { idx: i, off: Math.max(0, pos - acc), pos, total };
    acc += d;
  }
  return { idx: 0, off: 0, pos, total };
}
function verticalTvListNow() {
  return VERTICAL_TV_PLAYLIST.map((item) => {
    const f = item.src || '';
    return (/^https?:/i.test(f) || f.startsWith('./') || f.startsWith('assets/')) ? f : TV_MEDIA + f;
  });
}
function verticalTvPostersNow() {
  return VERTICAL_TV_PLAYLIST.map((item) => item.poster || '');
}
/* 세로형 TV UTC 시계 동기화 — 두 편(It's Christmas ↔ MidsummerNight) 루프를 모두 같은 장면으로
   · 2026-12-23 pm4 — 채널 시트에서 직접 고른 채널(verticalTvManual)은 시계 동기화로 덮지 않는다. */
let verticalTvManual = false;
function verticalTvClockSync(force = false) {
  const r = world && world.roomTV;
  if (!r || !state.inCabin || !VERTICAL_TV_PLAYLIST.length) return false;
  if (verticalTvManual) return false;
  const c = clockLoopAt(VERTICAL_TV_PLAYLIST);
  if (!c) return false;
  if (r.plIdx !== c.idx) {
    if (typeof r.setIndex === 'function') r.setIndex(c.idx, Date.now() - c.off * 1000);
    return true;
  }
  const v = r.video;
  if (!v) return false;
  if (v.readyState >= 1) {
    const cur = Number(v.currentTime) || 0;
    const diff = Math.abs(cur - c.off);
    if ((diff > 2.5 || (force && diff > 1.2)) && c.off < (Number(v.duration) || 1e9)) {
      try { v.currentTime = c.off; } catch (e) {}
    }
  }
  if (v.paused && !v.ended) { try { v.play().catch(() => {}); } catch (e) {} }
  return true;
}
let verticalTvStarted = false;
/* 오두막에 들어가면 세로형 TV 재생 시작 — 2026-12-23 윤승 님 "오두막안에들어오면 밖에 비지엠안들리고 세로형 영상소리가 들리게"
   · 들어오는 순간 소리 ON(muted=false) 자동 재생 시도(입장 버튼 = 사용자 제스처)
   · 브라우저가 자동재생을 막으면 무음으로 폴백하고 "TV를 누르면 소리가 켜져요" 안내 */
function startVerticalTv() {
  if (!world || !world.setVerticalTvPlaylist || !VERTICAL_TV_PLAYLIST.length) return;
  const r = world.roomTV;
  verticalTvManual = false;        // 2026-12-23 pm4 — 오두막에 들어오면 기본은 UTC 시계 동기화로 시작
  const trySoundPlay = () => {
    if (!r) return;
    let p = null;
    try { p = r.playSound ? r.playSound() : null; } catch (e) { p = null; }
    if (p && typeof p.catch === 'function') {
      p.catch(() => {
        try { r.setMuted(true); r.resume(); } catch (e) {}
        toast('📺 TV를 누르면 소리가 켜져요', 2400);
      });
    }
  };
  if (!verticalTvStarted) {
    verticalTvStarted = true;
    try {
      world.setVerticalTvPlaylist(verticalTvListNow(), { loop: true, muted: false, posters: verticalTvPostersNow() });
      if (r) r.onEnded = () => { try {
        if (verticalTvManual) {
          /* 시트에서 직접 고른 채널(수동) — 끝나면 다음 채널로 이어서 (시계 동기화는 건너뜀) */
          const n = VERTICAL_TV_PLAYLIST.length;
          const next = (((r.plIdx || 0) + 1) % n + n) % n;
          r.setIndex(next, Date.now());
          try { r.resume(); } catch (e) {}
          try { paintVtvSheet(); } catch (e) {}
          return;
        }
        verticalTvClockSync(true);
      } catch (e) {} };
    } catch (e) {}
    try { verticalTvClockSync(true); } catch (e) {}
    trySoundPlay();
  } else {
    try { verticalTvClockSync(true); } catch (e) {}
    trySoundPlay();
  }
}
/* 오두막 밖으로 나가면 세로형 TV 일시정지 + 음소거 — 배터리·BGM 겹침 방지 */
function stopVerticalTv() {
  const r = world && world.roomTV;
  if (!r) return;
  try { r.pause(); } catch (e) {}
  try { r.setMuted(true); } catch (e) {}
}
function verticalTvNow() {
  const r = world && world.roomTV;
  if (!r) return null;
  const item = VERTICAL_TV_PLAYLIST[r.plIdx] || VERTICAL_TV_PLAYLIST[0] || null;
  const v = r.video;
  return { idx: r.plIdx, title: item ? item.title : null, muted: !!r.muted, usingVideo: !!r.usingVideo,
    readyState: v ? v.readyState : 0, paused: v ? v.paused : null, currentTime: v ? +v.currentTime.toFixed(2) : null,
    duration: v && isFinite(v.duration) ? +v.duration.toFixed(2) : null, w: v ? v.videoWidth : 0, h: v ? v.videoHeight : 0 };
}

/* ------------------------------------------- 📺 오두막 세로형 TV 채널 목록 시트 (2026-12-23 pm4)
   윤승 님 — "새로형티비누르면 채널목록보이게": 오두막 세로형 TV 2대 중 아무거나 누르면 이 시트가 열린다.
   · 채널(VERTICAL_TV_PLAYLIST)을 누르면 두 TV 모두 그 영상으로 바로 바뀐다(수동 · verticalTvManual)
   · [소리 켜기/끄기] 음소거 토글 · [자동(동기화) 복귀] ↦ UTC 시계 동기화로 복귀 */
function verticalTvSelect(idx) {
  const r = world && world.roomTV;
  const n = VERTICAL_TV_PLAYLIST.length;
  if (!r || !n) return false;
  const i = ((Math.trunc(Number(idx) || 0) % n) + n) % n;
  verticalTvManual = true;
  if (typeof r.setIndex === 'function') r.setIndex(i, Date.now());
  try { r.resume(); } catch (e) {}
  try { paintVtvSheet(); } catch (e) {}
  return r.plIdx === i;
}
function verticalTvReturnAuto() {
  verticalTvManual = false;
  const ok = verticalTvClockSync(true);
  try { paintVtvSheet(); } catch (e) {}
  return ok;
}
function paintVtvSheet() {
  const modal = document.getElementById('vtv-modal');
  if (!modal) return;
  const r = world && world.roomTV;
  const now = verticalTvNow();
  const nowEl = document.getElementById('vtv-now');
  if (nowEl) {
    const t = now && now.title ? now.title : '—';
    nowEl.textContent = t + (now && now.title ? (verticalTvManual ? ' · 직접 선택' : ' · 자동 동기화') : '');
  }
  const snd = document.getElementById('vtv-sound');
  if (snd) {
    const on = !!(r && !r.muted);
    snd.textContent = on ? '🔊 소리 켜짐' : '🔇 소리 꺼짐';
    snd.classList.toggle('on', on);
  }
  const syncBtn = document.getElementById('vtv-sync');
  if (syncBtn) {
    syncBtn.textContent = verticalTvManual ? '🕒 자동(동기화) 복귀' : '🕒 자동 동기화 중';
    syncBtn.classList.toggle('on', !verticalTvManual);
  }
  modal.querySelectorAll('[data-vtv-i]').forEach((row) => {
    const i = Number(row.dataset.vtvI);
    const on = !!now && now.idx === i;
    row.classList.toggle('on', on);
    const badge = row.querySelector('.vtv-badge');
    if (badge) badge.textContent = on ? '▶ 재생 중' : '';
  });
}
function buildVtvRows() {
  const listEl = document.getElementById('vtv-list');
  if (!listEl || listEl._built) return;
  listEl._built = true;
  VERTICAL_TV_PLAYLIST.forEach((item, i) => {
    const row = document.createElement('button');
    row.type = 'button';
    row.className = 'vtv-row';
    row.dataset.vtvI = String(i);
    const num = document.createElement('span'); num.className = 'vtv-num'; num.textContent = `${i + 1}`;
    const th = document.createElement('img'); th.className = 'vtv-thumb'; th.src = item.poster || ''; th.alt = '';
    const info = document.createElement('span'); info.className = 'vtv-info';
    const nm = document.createElement('b'); nm.className = 'vtv-name'; nm.textContent = item.title || '';
    const sb = document.createElement('small'); sb.className = 'vtv-sub2'; sb.textContent = item.sub || '';
    info.append(nm, sb);
    const badge = document.createElement('span'); badge.className = 'vtv-badge';
    row.append(num, th, info, badge);
    listEl.appendChild(row);
  });
}
function openVerticalTvSheet() {
  const modal = document.getElementById('vtv-modal');
  if (!modal) return false;
  buildVtvRows();
  modal.classList.add('open');
  paintVtvSheet();
  return true;
}
function closeVerticalTvSheet() {
  document.getElementById('vtv-modal')?.classList.remove('open');
}
(function initVerticalTvSheet() {
  const modal = document.getElementById('vtv-modal');
  if (!modal) return;
  document.getElementById('vtv-close')?.addEventListener('click', (e) => { e.stopPropagation(); closeVerticalTvSheet(); });
  document.getElementById('vtv-sound')?.addEventListener('click', (e) => {
    e.stopPropagation();
    if (world && world.roomTV) { world.roomTV.toggleMuted(); paintVtvSheet(); }
  });
  document.getElementById('vtv-sync')?.addEventListener('click', (e) => { e.stopPropagation(); verticalTvReturnAuto(); });
  modal.addEventListener('click', (e) => { if (e.target === modal) closeVerticalTvSheet(); });
  document.getElementById('vtv-list')?.addEventListener('click', (e) => {
    const row = e.target.closest('[data-vtv-i]');
    if (!row) return;
    verticalTvSelect(Number(row.dataset.vtvI));
  });
  document.addEventListener('keydown', (e) => {
    const m = document.getElementById('vtv-modal');
    if (e.key === 'Escape' && m && m.classList.contains('open')) closeVerticalTvSheet();
  });
})();

const TV_CHANNELS = [
  {
    n: 51,
    cat: 'music',
    title: "한음 (HANEUM) - ‘별자리 (Constellation)’ Lyric Video",
    sub: '장한음 (JANG HANEUM) · 별자리 Lyric Video · 3:15',
    src: TV_MEDIA + 'tv_constellation_lyric.mp4',
    poster: 'assets/tv_constellation_lyric_poster.jpg',
  },
  /* 2026-12-14 윤승 님 — "아까준영상 일반 퍼블릭전광판애도 올려줘" / "일반에만"
     영상 방송 채널 맨 앞에 새로 올린 라이브 클립 2편 + 응원법 3편을 넣는다.
     (콘서트장 무대 뒤 LED 는 CONCERT_SCREEN_PLAYLIST 로 따로 — 여기에는 넣지 않는다) */
  {
    n: 50,
    cat: 'music',
    title: "‘WANNA’ · 2026 Kstyle PARTY",
    sub: '장한음 (JANG HANEUM) · Kstyle PARTY 라이브 · 3:01',
    src: TV_MEDIA + 'tv_kstyle_wanna.mp4',
    poster: 'assets/tv_kstyle_wanna_poster.jpg',
  },
  {
    n: 49,
    cat: 'music',
    title: "‘Kingdom Come’ · 2026 Kstyle PARTY",
    sub: '장한음 (JANG HANEUM) · Kstyle PARTY 라이브 · 3:25',
    src: TV_MEDIA + 'tv_kstyle_kingdom.mp4',
    poster: 'assets/tv_kstyle_kingdom_poster.jpg',
  },
  {
    n: 48,
    cat: 'music',
    title: "‘Only 1’ · 2026 Kstyle PARTY",
    sub: '장한음 (JANG HANEUM) · Kstyle PARTY 라이브 · 3:05',
    src: TV_MEDIA + 'tv_kstyle_only1.mp4',
    poster: 'assets/tv_kstyle_only1_poster.jpg',
  },
  {
    n: 47,
    cat: 'music',
    title: "‘Constellation (별자리)’ · Kstyle PARTY",
    sub: '장한음 (JANG HANEUM) · Kstyle PARTY 라이브 · 3:23',
    src: TV_MEDIA + 'tv_kstyle_constellation.mp4',
    poster: 'assets/tv_kstyle_constellation_poster.jpg',
  },
  {
    n: 46,
    cat: 'music',
    title: "‘Kingdom Come’ 3rd Anniv. Live Clip",
    sub: '장한음 (JANG HANEUM) · 3주년 스페셜 · 3:31',
    src: TV_MEDIA + 'tv_live_kingdom_3rd.mp4',
    poster: 'assets/tv_live_kingdom_3rd_poster.jpg',
  },
  {
    n: 45,
    cat: 'music',
    title: "‘Only 1’ 3rd Anniv. Live Clip",
    sub: '장한음 (JANG HANEUM) · 3주년 스페셜 · 3:31',
    src: TV_MEDIA + 'tv_live_only1_3rd.mp4',
    poster: 'assets/tv_live_only1_3rd_poster.jpg',
  },
  {
    n: 44,
    cat: 'music',
    title: "i&i · 더쇼 (THE SHOW)",
    sub: '장한음 (JANG HANEUM) · 260728 방송 · 3:07',
    src: TV_MEDIA + 'tv_theshow_ii.mp4',
    poster: 'assets/tv_theshow_ii_poster.jpg',
  },
  {
    n: 43,
    cat: 'music',
    title: "CARTOON (아이돌 라디오 올라이브)",
    sub: '장한음 (JANG HANEUM) · IDOL RADIO · 3:45',
    src: TV_MEDIA + 'tv_idol_radio_cartoon.mp4',
    poster: 'assets/tv_idol_radio_cartoon_poster.jpg',
  },
  {
    n: 42,
    cat: 'music',
    title: "‘CARTOON’ Live Clip",
    sub: '장한음 (JANG HANEUM) · 라이브 클립 · 3:46',
    src: TV_MEDIA + 'tv_live_cartoon.mp4',
    poster: 'assets/tv_live_cartoon_poster.jpg',
  },
  {
    n: 41,
    cat: 'music',
    title: "‘Omnibus’ ㅣ O’CLOCK (딩고뮤직)",
    sub: '장한음 (JANG HANEUM) · dingo Music · 4:16',
    src: TV_MEDIA + 'tv_dingo_omnibus.mp4',
    poster: 'assets/tv_dingo_omnibus_poster.jpg',
  },
  {
    n: 34,
    cat: 'music',
    title: "‘비(Rain) - I Do’ Live Clip",
    sub: '한음 (HANEUM) · 라이브 클립 · 1:52',
    src: TV_MEDIA + 'tv_live_ido.mp4',
    poster: 'assets/tv_ch34_poster.jpg',
  },
  {
    n: 35,
    cat: 'music',
    title: "‘Omnibus’ Live Clip",
    sub: '장한음 (JANG HANEUM) · 라이브 클립 · 3:46',
    src: TV_MEDIA + 'tv_live_omnibus.mp4',
    poster: 'assets/tv_ch35_poster.jpg',
  },
  {
    n: 33,
    cat: 'music',
    title: '복면가왕 · 서커스 정체 공개',
    sub: "MBC 복면가왕 251214 방송 · '내가 웃고 있나요~ 서커스' · 3:44",
    src: TV_MEDIA + 'tv_ch33.mp4',
    poster: 'assets/tv_ch33_poster.jpg',
  },
  {
    n: 32,
    cat: 'music',
    title: '여보세요? · Day 1',
    sub: '원곡: Red Velvet · MBC 뮤니버스 〈여보세요?〉 EP.3 · 1:08',
    src: TV_MEDIA + 'tv_ch32.mp4',
    poster: 'assets/tv_ch32_poster.jpg',
  },
  {
    n: 1,
    title: 'Little Star · Cover',
    sub: '원곡: 스탠딩 에그 · 공식 커버 · 3:28',
    src: 'assets/tv_ch08.mp4?v=20261213hq',
    poster: 'assets/tv_ch08_poster.jpg',
  },
  {
    n: 2,
    title: 'WANNA · 엠카운트다운',
    sub: 'Mnet 엠카운트다운 260409 방송 · 3:03',
    src: 'assets/tv_ch11.mp4',
    poster: 'assets/tv_ch11_poster.jpg',
  },
  {
    n: 3,
    title: '친구에게 떨릴 수는 없는 거잖아 · 뮤직뱅크',
    sub: 'KBS 뮤직뱅크 260717 방송 · 3:41',
    src: 'assets/tv_ch06.mp4?v=20261213hq',
    poster: 'assets/tv_ch06_poster.jpg',
  },
  {
    n: 4,
    title: 'i&i 최초 공개 무대',
    sub: '쇼! 챔피언 · 3:00',
    src: 'assets/tv_ch02.mp4',
    poster: 'assets/tv_ch02_poster.jpg',
  },
  {
    n: 5,
    title: 'Florist · 엠카운트다운',
    sub: 'Mnet 엠카운트다운 240328 방송 · 3:00',
    src: 'assets/tv_ch07.mp4?v=20261213hq',
    poster: 'assets/tv_ch07_poster.jpg',
  },
  {
    n: 6,
    title: 'WANNA · 쇼! 음악중심',
    sub: 'MBC 쇼! 음악중심 260404 방송 · 3:04',
    src: 'assets/tv_ch05.mp4?v=20261213hq',
    poster: 'assets/tv_ch05_poster.jpg',
  },
  {
    n: 7,
    title: '내일에서 기다릴게 풀직캠',
    sub: '계급 결정전 · BOYS PLANET · 1:26',
    src: 'assets/tv_ch03.mp4',
    poster: 'assets/tv_ch03_poster.jpg',
  },
  {
    n: 8,
    title: 'SHINE Official MV',
    sub: '장한음 JANGHANEUM · 2:56',
    src: 'assets/tv_ch13.mp4',
    poster: 'assets/tv_ch13_poster.jpg',
  },
  {
    n: 9,
    title: '친구에게 떨릴 수는 없는 거잖아 · 부산 페스티벌',
    sub: 'BEAT ON STREET VOL.2 IN BUSAN · 3:35',
    src: 'assets/tv_ch15.mp4',
    poster: 'assets/tv_ch15_poster.jpg',
  },
  {
    n: 10,
    title: 'Omnibus · 쇼! 음악중심',
    sub: 'MBC 쇼! 음악중심 251213 방송 · 3:40',
    src: 'assets/tv_ch09.mp4?v=20261213hq',
    poster: 'assets/tv_ch09_poster.jpg',
  },
  {
    n: 11,
    title: 'WANNA · 뮤직뱅크',
    sub: 'KBS 뮤직뱅크 무대 · 3:00',
    src: 'assets/tv_ch04.mp4?v=20261213hq',   // 영상 파일 자체는 mh 때 그대로 — 코드 버전(mi)만 올리고 다시 44MB를 받지 않게 둔다
    poster: 'assets/tv_ch04_poster.jpg',
  },
  {
    n: 12,
    title: 'Only1 · 부산 페스티벌',
    sub: 'BEAT ON STREET VOL.2 IN BUSAN · 3:27',
    src: 'assets/tv_ch16.mp4',
    poster: 'assets/tv_ch16_poster.jpg',
  },
  {
    n: 13,
    title: '첫사랑 Official MV',
    sub: '한음 HANEUM · 3:30',
    src: 'assets/tv_ch12.mp4',
    poster: 'assets/tv_ch12_poster.jpg',
  },
  {
    n: 14,
    title: 'WANNA Official MV',
    sub: '장한음 JANGHANEUM · 3:14',
    src: 'assets/tv_ch01.mp4',
    poster: 'assets/tv_ch01_poster.jpg',
  },
  {
    n: 15,
    title: 'Seishun Sick · Cover',
    sub: '원곡: Fujii Kaze · 공식 커버 · 4:30',
    src: 'assets/tv_ch10.mp4?v=20261213hq',
    poster: 'assets/tv_ch10_poster.jpg',
  },
  {
    n: 16,
    title: 'i&i · 부산 페스티벌',
    sub: 'BEAT ON STREET VOL.2 IN BUSAN · 2:56',
    src: 'assets/tv_ch14.mp4',
    poster: 'assets/tv_ch14_poster.jpg',
  },
  {
    n: 17,
    cat: 'vlog',
    title: '너네는 무슨 양꼬치 집에서 이런 얘기를',
    sub: '자체 콘텐츠 · 9:16',
    src: TV_MEDIA + 'tv_ch17_1.mp4',
    parts: [TV_MEDIA + 'tv_ch17_1.mp4', TV_MEDIA + 'tv_ch17_2.mp4'],
    partDur: [282.433, 273.904],
    poster: 'assets/tv_ch17_poster.jpg',
  },
  {
    n: 18,
    cat: 'vlog',
    title: '미공개로 어디까지 푸는데',
    sub: '자체 콘텐츠 · 6:27',
    src: TV_MEDIA + 'tv_ch18_1.mp4',
    parts: [TV_MEDIA + 'tv_ch18_1.mp4', TV_MEDIA + 'tv_ch18_2.mp4'],
    partDur: [233.567, 154.147],
    poster: 'assets/tv_ch18_poster.jpg',
  },
  {
    n: 19,
    cat: 'vlog',
    title: "2027 SEASON'S GREETINGS BEHIND",
    sub: '장한음 JANGHANEUM · 5:27',
    src: TV_MEDIA + 'tv_ch19_1.mp4',
    parts: [TV_MEDIA + 'tv_ch19_1.mp4', TV_MEDIA + 'tv_ch19_2.mp4'],
    partDur: [182.205, 145.113],
    poster: 'assets/tv_ch19_poster.jpg',
  },
  {
    n: 20,
    cat: 'vlog',
    title: '장말랑님이 선물을 보내셨습니다 🎁',
    sub: '"밤비즈~ 내가 행복하게 해주께" · 8:27',
    src: TV_MEDIA + 'tv_ch20_1.mp4',
    parts: [TV_MEDIA + 'tv_ch20_1.mp4', TV_MEDIA + 'tv_ch20_2.mp4'],
    partDur: [256.022, 251.297],
    poster: 'assets/tv_ch20_poster.jpg',
  },
  {
    n: 21,
    cat: 'vlog',
    title: "한음 (HANEUM) - 'VLOG' Video #Lotte world",
    sub: '장한음 JANGHANEUM · 3:56',
    src: TV_MEDIA + 'tv_ch21_1.mp4',
    parts: [TV_MEDIA + 'tv_ch21_1.mp4', TV_MEDIA + 'tv_ch21_2.mp4'],
    partDur: [123.624, 112.704],
    poster: 'assets/tv_ch21_poster.jpg',
  },
  {
    n: 22,
    cat: 'vlog',
    title: "‘WANNA' 음악방송 비하인드 🫧🤍",
    sub: '댄스 가수 한음이의 음악방송 정복기 · 10:38',
    src: TV_MEDIA + 'tv_ch22_1.mp4',
    parts: [TV_MEDIA + 'tv_ch22_1.mp4', TV_MEDIA + 'tv_ch22_2.mp4'],
    partDur: [350.05, 288.114],
    poster: 'assets/tv_ch22_poster.jpg',
  },
  {
    n: 23,
    cat: 'vlog',
    bundle: 'camping-diary',
    title: '한음 (HANEUM) - 캠핑 다이어리 1편',
    sub: '장한음 JANGHANEUM · 8:23',
    src: TV_MEDIA + 'tv_ch23_1.mp4',
    parts: [TV_MEDIA + 'tv_ch23_1.mp4', TV_MEDIA + 'tv_ch23_2.mp4'],
    partDur: [277.644, 225.759],
    poster: 'assets/tv_ch23_poster.jpg',
  },
  {
    n: 24,
    cat: 'vlog',
    bundle: 'camping-diary',
    title: '한음 (HANEUM) - 캠핑 다이어리 2편',
    sub: '장한음 JANGHANEUM · 7:45',
    src: TV_MEDIA + 'tv_ch24_1.mp4',
    parts: [TV_MEDIA + 'tv_ch24_1.mp4', TV_MEDIA + 'tv_ch24_2.mp4'],
    partDur: [261.595, 205.607],
    poster: 'assets/tv_ch24_poster.jpg',
  },
  {
    n: 25,
    cat: 'vlog',
    title: '동방예대 23학번 장한음 모교 축제 비하인드',
    sub: '동아방송예술대(DIMA) 축제 · 5:02',
    src: TV_MEDIA + 'tv_ch25_1.mp4',
    parts: [TV_MEDIA + 'tv_ch25_1.mp4', TV_MEDIA + 'tv_ch25_2.mp4'],
    partDur: [185.275, 116.386],
    poster: 'assets/tv_ch25_poster.jpg',
  },
  {
    n: 26,
    cat: 'vlog',
    title: '무대 장인, 화보 장인 모셔왔습니다',
    sub: 'BOF • @Style Behind · 8:25',
    src: TV_MEDIA + 'tv_ch26_1.mp4',
    parts: [TV_MEDIA + 'tv_ch26_1.mp4', TV_MEDIA + 'tv_ch26_2.mp4', TV_MEDIA + 'tv_ch26_3.mp4'],
    partDur: [175.363, 165.966, 163.43],
    poster: 'assets/tv_ch26_poster.jpg',
  },
  {
    n: 27,
    cat: 'vlog',
    bundle: 'kstyle-2026',
    title: 'Kstyle PARTY 2026 Behind 1편',
    sub: '한음이와 밤비즈만의 별자리가 되어 ✨ · 6:11',
    src: TV_MEDIA + 'tv_ch27_1.mp4',
    parts: [TV_MEDIA + 'tv_ch27_1.mp4', TV_MEDIA + 'tv_ch27_2.mp4'],
    partDur: [200.557, 170.17],
    poster: 'assets/tv_ch27_poster.jpg',
  },
  {
    n: 28,
    cat: 'vlog',
    bundle: 'kstyle-2026',
    title: 'Kstyle PARTY 2026 Behind 2편',
    sub: '한음이와 밤비즈만의 별자리가 되어 ✨ · 5:35',
    src: TV_MEDIA + 'tv_ch28_1.mp4',
    parts: [TV_MEDIA + 'tv_ch28_1.mp4', TV_MEDIA + 'tv_ch28_2.mp4'],
    partDur: [187.544, 147.003],
    poster: 'assets/tv_ch28_poster.jpg',
  },
  {
    n: 29,
    cat: 'vlog',
    title: "'친구에게 떨릴 수는 없는 거잖아' MV Behind",
    sub: '밤비즈, 그래서 우리 무슨 사이인데 · 4:11',
    src: TV_MEDIA + 'tv_ch29_1.mp4',
    parts: [TV_MEDIA + 'tv_ch29_1.mp4', TV_MEDIA + 'tv_ch29_2.mp4'],
    partDur: [138.595, 111.935],
    poster: 'assets/tv_ch29_poster.jpg',
  },
  {
    n: 30,
    cat: 'vlog',
    bundle: 'chintteol-ep01',
    title: "'친.떨' 음방 비하인드 Ep.01 1편",
    sub: '몸보다 손이 더 바쁜 장말랑 · 7:03',
    src: TV_MEDIA + 'tv_ch30_1.mp4',
    parts: [TV_MEDIA + 'tv_ch30_1.mp4', TV_MEDIA + 'tv_ch30_2.mp4'],
    partDur: [215.882, 206.783],
    poster: 'assets/tv_ch30_poster.jpg',
  },
  {
    n: 31,
    cat: 'vlog',
    bundle: 'chintteol-ep01',
    title: "'친.떨' 음방 비하인드 Ep.01 2편",
    sub: '몸보다 손이 더 바쁜 장말랑 · 8:05',
    src: TV_MEDIA + 'tv_ch31_1.mp4',
    parts: [TV_MEDIA + 'tv_ch31_1.mp4', TV_MEDIA + 'tv_ch31_2.mp4'],
    partDur: [254.254, 230.464],
    poster: 'assets/tv_ch31_poster.jpg',
  },
];

/* ------------------------------------------- 팬콘 8편 (빵 새 제보 3편 + elv X 4편 + 눔이 · 2026-12-23am1 교체 → pm1 눔이 맨 마지막으로 이동)
   2026-12-23 윤승 님 지시("관리자 전용 상태 유지해 두고 빵 3편으로 교체해 줘" → "지금 올리는 것들도 다 추가해 줘"
   → "아야영상 재외해주고 / 눔이는 추가해줘" → "눔이영상은 맨마지막으로 무조건")로 어제(12-22pm4) 구성 중 아야(tv_edit_new_02.mp4 · 0:04)만 빼고,
   눔이(tv_edit_new_01.mp4 · 0:07)를 포함한 8편으로 교체했다(탭 표기 cat 'edit' · DB 키 edit_public_2026 유지).
   2026-12-22 밤부터 edit_public_2026 은 ON(전체 공개) — 일반 링크에서도 🎤 팬콘 탭이 보인다.
   2026-12-23pm1 — 눔이는 순서상 맨 마지막(8번 · n 58)으로 옮겼다(빵 3 → elv 4 → 눔이).
   · 1번 빵 · 이매진 데이드림 파플 — 제보함 12-23 00:43 KST (vl_mxzesn8g_1bibcs · YouTube YCTdV9YFNmo) → tv_fancon_01.mp4 · 8:30
   · 2번 빵 · 아앤아 (i&i) — 제보함 12-23 00:43 KST (vl_mxzetcdt_0i8xh6 · X @ppang_hm 2134817064590414285) → tv_fancon_02.mp4 · 2:51
   · 3번 빵 · 믿썸나 헬라스 워너 — 제보함 12-23 00:44 KST (vl_mxzetpte_f26zpa · X @ppang_hm 2134790192703868969) → tv_fancon_03.mp4 · 5:20
   · 4번 elv · 스물셋 — X @12elv21 2134703895280836979 첫째 영상(113.7초) → tv_fancon_04.mp4 · 1:54
   · 5번 elv · Standing next to you — X @12elv21 2134703895280836979 둘째 영상(207.3초) → tv_fancon_05.mp4 · 3:27
   · 6번 elv · MidsummerNight — X @12elv21 2134572599128752168(85.2초) → tv_fancon_06.mp4 · 1:25
   · 7번 elv · 자작곡🎄 — X @12elv21 2134548550189273118(262.1초) → tv_fancon_07.mp4 · 4:22
   · 8번 눔이 — 제보함 12-22 20:55 KST (27993.mp4 · 세로 1080×1920 · 0:07) → tv_edit_new_01.mp4 (기존 파일 재사용) · 맨 마지막
   · 전광판 채널 시트의 전용 탭 [🎤 팬콘 (8)] 에 모여 보인다(탭 개수는 editCnt = TV_EDIT_CHANNELS.length 로 동적).
   · 새 7편(tv_fancon_01~07) 원본은 모두 4:3(2880×2160 · X는 1440×1080) — 1280×720 H.264 High@4.0(yuv420p·bt709)·
     30fps · AAC 128k 44.1kHz stereo · faststart 로 맞췄고, 비율을 그대로 두고 좌우를 원본 블러로 채운 레터박스다
     (파일당 50MB 이하). 눔이는 어제 인코딩 그대로(세로 1080×1920 → 1280×720 블러 레터박스 · 무음 AAC).
   · 영상 파일은 winter-tv-media 저장소의 tv_edit_new_01.mp4 · tv_fancon_01~07.mp4,
     포스터는 이 저장소 assets/tv_edit_new_01_poster.jpg · assets/tv_fancon_01~07_poster.jpg
   · 이전 영상(tv_edit_00~19 · tv_edit_new_01~02)과 포스터는 winter-tv-media·assets 에 그대로 보존돼 있다
     (아야 tv_edit_new_02.mp4 · assets/tv_edit_new_02_poster.jpg 도 삭제하지 않고 목록에서만 뺐다).
   · 일반 방문자의 TV_CHANNELS index 를 바꾸지 않게 TV_CHANNELS 맨 뒤에 붙는다(기본 채널 index 0~45 그대로).
     edit_public_2026 OFF 일 때는 tv_sync(같이 보기) 방송·DB 저장을 하지 않는다. */
const TV_EDIT_CHANNELS = [
  {
    n: 51,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 빵 · 이매진 데이드림 파플',
    sub: '제보함 팬콘 · 빵 · 8:30',
    src: TV_MEDIA + 'tv_fancon_01.mp4',
    poster: 'assets/tv_fancon_01_poster.jpg',
    dur: 509.87,
  },
  {
    n: 52,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 빵 · 아앤아 (i&i)',
    sub: '제보함 팬콘 · 빵 · 2:51',
    src: TV_MEDIA + 'tv_fancon_02.mp4',
    poster: 'assets/tv_fancon_02_poster.jpg',
    dur: 170.57,
  },
  {
    n: 53,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 빵 · 믿썸나 헬라스 워너',
    sub: '제보함 팬콘 · 빵 · 5:20',
    src: TV_MEDIA + 'tv_fancon_03.mp4',
    poster: 'assets/tv_fancon_03_poster.jpg',
    dur: 319.96,
  },
  {
    n: 54,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] elv · 스물셋',
    sub: 'X @12elv21 · 261220 · 1:54',
    src: TV_MEDIA + 'tv_fancon_04.mp4',
    poster: 'assets/tv_fancon_04_poster.jpg',
    dur: 113.73,
  },
  {
    n: 55,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] elv · Standing next to you',
    sub: 'X @12elv21 · 261220 · 3:27',
    src: TV_MEDIA + 'tv_fancon_05.mp4',
    poster: 'assets/tv_fancon_05_poster.jpg',
    dur: 207.3,
  },
  {
    n: 56,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] elv · MidsummerNight',
    sub: 'X @12elv21 · 261220 · 1:25',
    src: TV_MEDIA + 'tv_fancon_06.mp4',
    poster: 'assets/tv_fancon_06_poster.jpg',
    dur: 85.23,
  },
  {
    n: 57,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] elv · 자작곡🎄',
    sub: 'X @12elv21 · 261220 · 4:22',
    src: TV_MEDIA + 'tv_fancon_07.mp4',
    poster: 'assets/tv_fancon_07_poster.jpg',
    dur: 262.1,
  },
  /* 2026-12-23 pm5 윤승 님 추가 6편 — n 58~63 · 총 13편 (빵 7 + elv 4 + 먕ㅇㅣ 1 + 쩰리 1) */
  {
    n: 58,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 빵 · Lucky boy',
    sub: 'X @ppang_hm · 261220 낮공 · 2:57',
    src: TV_MEDIA + 'tv_fancon_08.mp4',
    poster: 'assets/tv_fancon_08_poster.jpg',
    dur: 176.9,
  },
  {
    n: 59,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 빵 · kingdom come',
    sub: 'X @ppang_hm · 261220 밤공 · 3:23',
    src: TV_MEDIA + 'tv_fancon_09.mp4',
    poster: 'assets/tv_fancon_09_poster.jpg',
    dur: 203.33,
  },
  {
    n: 60,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 빵 · Imperfect',
    sub: 'X @ppang_hm · 261220 밤공 · 3:14',
    src: TV_MEDIA + 'tv_fancon_10.mp4',
    poster: 'assets/tv_fancon_10_poster.jpg',
    dur: 193.58,
  },
  {
    n: 61,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 먕ㅇㅣ · After the Dream',
    sub: '제보함 · 먕ㅇㅣ · 2:40',
    src: TV_MEDIA + 'tv_fancon_11.mp4',
    poster: 'assets/tv_fancon_11_poster.jpg',
    dur: 159.91,
  },
  {
    n: 62,
    cat: 'edit',
    adminOnly: true,
    title: '[팬콘] 쩰리 · 261220 킹덤컴',
    sub: 'X @jelluvee · 261220 · 3:27',
    src: TV_MEDIA + 'tv_fancon_12.mp4',
    poster: 'assets/tv_fancon_12_poster.jpg',
    dur: 207.4,
  },
  {
    n: 63,
    cat: 'edit',
    adminOnly: true,
    title: "[팬콘] 빵 · It's christmas",
    sub: 'X @ppang_hm · 261220 낮공 · 3:10',
    src: TV_MEDIA + 'tv_fancon_13.mp4',
    poster: 'assets/tv_fancon_13_poster.jpg',
    dur: 189.9,
  },
  /* 2026-12-23 pm4 윤승 님 선택 — "눔이 · 7.12초 (전광판 8번 + 제보함에서 삭제)": 8번 [팬콘] 눔이(n 58 · tv_edit_new_01.mp4) 삭제 → 팬콘 7편(빵 3 + elv 4) */
];

/* 전광판 카테고리 자동 분류: 음악방송(music) / 자컨 브이로그(vlog) / 팬콘(edit) */
function tvChannelCat(ch) {
  if (!ch) return 'music';
  if (ch.cat === 'vlog' || ch.cat === 'music' || ch.cat === 'edit') return ch.cat;
  return /자체 콘텐츠|비하인드|BEHIND|VLOG|선물|캠핑|다이어리/i.test(`${ch.title || ''} ${ch.sub || ''}`) ? 'vlog' : 'music';
}
/* 🎤 팬콘 탭은 관리자(?admin=1)이거나 '팬콘 채널 일반 공개' ON 일 때만 보인다 */
function editTabAllowed() { return !!(IS_ADMIN || EDIT_PUB); }

/* 랜덤 순서로 섞을 때도 같은 bundle(예: 캠핑 다이어리 1·2편)은 한 묶음으로 같이 이동한다 */
function shuffleTvChannels(list) {
  const units = [];
  const byBundle = new Map();
  for (const ch of list) {
    if (ch.bundle) {
      let arr = byBundle.get(ch.bundle);
      if (!arr) { arr = []; byBundle.set(ch.bundle, arr); units.push(arr); }
      arr.push(ch);
    } else {
      units.push([ch]);
    }
  }
  for (let i = units.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [units[i], units[j]] = [units[j], units[i]];
  }
  return units.flat().map((ch, idx) => ({ ...ch, n: idx + 1 }));
}


/* ------------------------------------------------------------------ DOM */
const $ = (id) => document.getElementById(id);
const canvas = $('scene');
const hud = $('hud');
const introEl = $('intro');
const introBtn = $('intro-start');
const introNick = $('intro-nick');
const charRow = $('char-row');
const toastEl = $('toast');
const floatersEl = $('floaters');
const stickEl = $('stick');
const knobEl = $('knob');
const actionsEl = $('actions');
const btnSnow = $('btn-snow');
const btnWave = $('btn-wave');

const chatBar = $('chat-bar');
const chatLogEl = $('chat-log');
const CHAT_LOG_TTL = 180000;   // 근처 말풍선 채팅 기록 3분 유지
const CHAT_LOG_RANGE = 28;     // 같은 공간(실내/실외) 내 말풍선이 보이는 거리(m)
const CHAT_LOG_MAX = 6;
const chatLogItems = [];
let chatLogTimer = null;
function renderChatLog() {
  const now = Date.now();
  while (chatLogItems.length && now - chatLogItems[0].at >= CHAT_LOG_TTL) {
    chatLogItems.shift();
  }
  if (chatLogEl) {
    chatLogEl.innerHTML = '';
    for (const item of chatLogItems) {
      const row = document.createElement('div');
      row.className = 'chat-log-line';
      const b = document.createElement('b');
      b.textContent = item.nick;
      row.appendChild(b);
      row.appendChild(document.createTextNode(item.msg));
      chatLogEl.appendChild(row);
    }
    chatLogEl.setAttribute('aria-hidden', chatLogItems.length ? 'false' : 'true');
  }
  if (chatLogTimer) { clearTimeout(chatLogTimer); chatLogTimer = null; }
  if (chatLogItems.length) {
    const wait = Math.max(500, CHAT_LOG_TTL - (Date.now() - chatLogItems[0].at) + 50);
    chatLogTimer = setTimeout(renderChatLog, wait);
  }
}
function pushChatLog(nick, msg) {
  const n = String(nick || '').trim();
  const m = String(msg || '').trim();
  if (!n || !m) return;
  chatLogItems.push({ nick: n, msg: m, at: Date.now() });
  while (chatLogItems.length > CHAT_LOG_MAX) chatLogItems.shift();
  renderChatLog();
}
const chatInput = $('chat-input');
const BAD_WORDS = [
  '시발','씨발','씨팔','씨바','시바','시벌','씨벌','ㅅㅂ','ㅆㅂ','ㅆㅃ',
  '개새끼','새끼','색기','ㅅㄲ','병신','ㅂㅅ','빙신',
  '지랄','ㅈㄹ','지럴','미친놈','미친년','미친새끼','ㅁㅊ',
  '존나','ㅈㄴ','졸라','개같','개년','개놈','느금','니애미','니엄마','엠창','에미','애미',
  '창녀','창년','걸레년','걸레놈','자지','ㅂㅈ','ㅈㅈ','섹스','야동','딸딸이',
  '뒤져','뒈져','썅','씹할','씹새','씹년','씹놈','염병','닥쳐','엿먹',
  'fuck','shit','bitch','asshole','dick','pussy','bastard','motherfucker'
];
function hasProfanity(text) {
  const raw = String(text || '').toLowerCase();
  const compact = raw.replace(/[\s\d!@#$%^&*()_+=\-\[\]{};:'",.<>/?\\|~`·…]+/g, '');
  for (const w of BAD_WORDS) {
    if (raw.includes(w) || compact.includes(w)) return true;
  }
  return false;
}
let adminBannerTimer = null;
function showAdminBanner(text, ms = 6000, raw = false) {
  const el = document.getElementById('admin-banner');
  if (!el) { toast(raw ? text : `📢 [공지] ${text}`, ms); return; }
  el.textContent = raw ? text : `📢 [공지] ${text}`;
  el.classList.add('on');
  /* 공지가 상단을 차지하는 동안은 왼쪽 위 선물찾기 HUD 를 아래로 비켜 둔다 */
  document.body.classList.add('ab-on');
  clearTimeout(adminBannerTimer);
  adminBannerTimer = setTimeout(() => {
    el.classList.remove('on');
    document.body.classList.remove('ab-on');
  }, ms);
}
const isAdminUser = (() => {
  try {
    const q = new URLSearchParams(location.search);
    if (q.get('admin') === 'seung' || q.get('admin') === '1') localStorage.setItem('wc_admin', 'seung');
    return localStorage.getItem('wc_admin') === 'seung';
  } catch { return false; }
})();
/* 관리자 전용 기능(공지 배너 · #전체 채팅)의 스위치 — ?admin=seung URL 에서만.
   (TV 전광판은 2026-12-10 부로 아래 TV_PUBLIC 으로 분리해 본섭 공개했다.)
   기존 isAdminUser는 ?admin=seung 방문을 localStorage에 남겨 두므로, 그 값을 그대로 쓰면
   한 번 admin으로 들어온 기기에서는 일반 URL(?admin 없음)에서도 true가 되어 전광판이 보인다.
   "?admin=seung 이 붙은 URL에서만" 을 지키려고 이 기능은 URL 쿼리를 직접 확인한다. */
const IS_ADMIN = (() => {
  try { const v = new URLSearchParams(location.search).get('admin'); return v === 'seung' || v === '1'; } catch { return false; }
})();
/* TV 전광판 공개 스위치.
   2026-12-10 윤승 님 지시로 본섭 전체 공개 — 일반 링크에서도 채널 전환(◀ ▶)·📺 전광판 보기·
   같이 보기(tv_sync)·BGM 일시정지가 모두 동작한다. 다시 감출 때는 이 줄만 `false` 로. */
const TV_PUBLIC = true;
/* 🎤 팬콘 채널(TV_EDIT_CHANNELS · 현재 8편) 일반 공개 스위치 (2026-12-21 — 기본 OFF · 관리자 패널 실시간 토글로 ON/OFF)
   · OFF(기본): 관리자 모드(?admin=1)에서만 광장 전광판 TV_CHANNELS 에 팬콘 편이 추가되고,
     채널 시트의 전용 탭 [🎤 팬콘 (N)] 이 보인다(N = TV_EDIT_CHANNELS.length — 탭 라벨은 editCnt 로 동적).
   · ON : 일반 링크에서도 팬콘 편이 채널 목록에 추가되고 전용 탭 [🎤 팬콘 (N)] 이 보인다.
     관리자 토글 → cfg(edit_public_2026) 저장 + broadcast('admin_toggle') → 모든 접속자에게 즉시 반영(refreshParty → applyEditPublic).
   · 팬콘은 항상 TV_CHANNELS 맨 뒤(TV_BASE_COUNT ~)에 붙으므로 기본 채널 index(0~45)는 그대로다. */
const TV_BASE_COUNT = TV_CHANNELS.length;
let EDIT_PUB = false;
if (IS_ADMIN || EDIT_PUB) TV_CHANNELS.push(...TV_EDIT_CHANNELS);
/* 정각 선물찾기(하늘색 상자 3개 · 가장 먼저 찾은 선착 1명 · 21분 황금 버프)의 단일 스위치.
   2026-12-10 윤승 님 지시로 본섭 공개 — 일반 링크에서도 상자·HUD·공지가 나온다.
   2026-12-18 윤승 님 — "이제부터 선물찾기는 안해도ㅡ딜듯" → 이벤트 종료(OFF).
   새 상자 스폰·정각 안내·당첨 처리만 멈고, 이미 DB에 남은 당첨 기록은 건드리지 않는다. */
const GIFT_EVENT = false;
/* ⛸️ 얼음 스케이트장(북쪽 확장 빙판 + 좌우/본선/갈래 얼음길 + ⛸️ 버튼)의 단일 스위치.
   2026-12-16 윤승 님 지시로 본섭 공개 — 일반 링크에서도 빙판·얼음길·⛸️ 버튼이 나오고,
   그 자리에 겹치던 북쪽 눈싸움 대회장 표식만 스케이트장이 켜져 있는 동안 숨겨진다.
   이 값은 buildWorld opts.skatePublic(world.js)와 SKATE_AVAILABLE(main.js)이 함께 본다.
   (다시 감출 때는 이 줄만 `false` 로 — 관리자 모드에서는 예전처럼 계속 동작한다) */
const SKATE_PUBLIC = true;
let lastChatAt = 0;
function sendChatMsg() {
  if (!chatInput || state.intro) return;
  const rawMsg = chatInput.value.trim().replaceAll('밤비승', '승이짱');
  if (!rawMsg) { chatInput.blur(); return; }
  if (isAdminUser && rawMsg.startsWith('#전체 ')) {
    const notice = rawMsg.slice(4).trim().slice(0, 60);
    if (notice) {
      showAdminBanner(notice);
      broadcast('admin_notice', { text: notice, key: 'seung' });
    }
    chatInput.value = '';
    chatInput.blur();
    return;
  }
  const msg = rawMsg.slice(0, 40);
  if (hasProfanity(msg)) {
    toast('고운 말을 사용해 주세요 ❄️', 2000);
    return;
  }
  const now = Date.now();
  if (now - lastChatAt < 800) {
    toast('잠시 후 다시 입력해 주세요', 1200);
    return;
  }
  lastChatAt = now;
  showBubble(deer.root, msg, 4.2);
  pushChatLog(myNick, msg);
  playChatSfx(true);
  /* 🦌 2026-12-19 — 한음이 앞에서 "생일 축하해" 같은 인사·축하를 채팅으로 건네면
     걷던 걸 멈추고 바라보며 인사한다 (근처일 때만 — npcReact 가 거리를 본다) */
  if (npcIsGreetText(msg)) npcReact('wave', player.pos);
  broadcast('chat', { nick: myNick, msg, style: myStyleState });
  pushChatRemote(myNick, msg);   // 관리자 로그용 — 서버 저장 실패는 채팅에 영향 없음
  chatInput.value = '';
  chatInput.blur();
}
let _lastChatSendFire = 0;
function triggerChatSend(e) {
  if (e) { try { e.preventDefault(); e.stopPropagation(); } catch (_) {} }
  const now = Date.now();
  if (now - _lastChatSendFire < 250) return;
  _lastChatSendFire = now;
  sendChatMsg();
}
if (chatInput) {
  chatInput.addEventListener('pointerdown', (e) => { e.stopPropagation(); });
  chatInput.addEventListener('blur', () => { resetViewportZoom(); setTimeout(resetViewportZoom, 120); });
}
const chatSendBtn = $('chat-send');
if (chatSendBtn) {
  chatSendBtn.addEventListener('pointerdown', triggerChatSend);
  chatSendBtn.addEventListener('click', triggerChatSend);
}
if (chatBar) {
  chatBar.addEventListener('pointerdown', (e) => { e.stopPropagation(); });
  chatBar.addEventListener('submit', triggerChatSend);
}

const btnDance = $('btn-dance');
const btnJump = $('btn-jump');
const btnSound = $('btn-sound');
const btnTree = $('btn-tree');
const ctxFire = $('ctx-fire');
const ctxSled = $('ctx-sled');
const ctxRudolph = $('ctx-rudolph');    // 🦌 루돌프 타기 (2026-12-16)
const ctxSign = $('ctx-sign');
const ctxCabin = $('ctx-cabin');
const ctxPose = $('ctx-pose');
const ctxVote = $('ctx-vote');
const ctxSongVote = $('ctx-songvote');
const ctxTiktok = $('ctx-tiktok');
const ctxGift = $('ctx-gift');
const ctxRoomFire = $('ctx-roomfire');
const ctxMusic = $('ctx-music');
const ctxCake = $('ctx-cake');          // 🕯️ 촛불 붙이기 / 끄기 (2026-12-14)
const ctxCakePhoto = $('ctx-cake-photo'); // 📸 생일 포토존 찍기 (2026-12-15)
/* 2026-12-18 윤승 님 — "생일케이크 후 불기더없애줘": #ctx-cake-blow (후— 촛불 불기) 버튼·기능 제거 */
const btnFw = $('firework-btn');        // 🎆 폭죽 1/1
const cakeEatBtn = $('cake-eat-btn');    // 🍰 케이크 먹기 (2026-12-19 — 케이크 근처에서만 표시)
const roastEl = $('roast');
const roastFill = $('roast-fill');
const roastStage = $('roast-stage');
const hintEl = $('hint');
const onlinePill = $('online-pill');
const onlineCount = $('online-count');
const ornPill = $('orn-pill');
const ornCountEl = $('orn-count');

const decoSheet = $('deco');
const decoClose = $('deco-close');
const decoPreview = $('orn-preview');
const decoCaption = $('preview-cap');
const shapeRow = $('shape-row');
const colorRow = $('color-row');
const patternRow = $('pattern-row');
const decoNick = $('deco-nick');
const decoMsg = $('deco-msg');
const decoNickCount = $('deco-nick-count');
const decoMsgCount = $('deco-msg-count');
const decoPin = $('deco-pin');
const decoSubmit = $('deco-submit');
const decoStatus = $('deco-status');
const decoCountLine = $('deco-count-line');

const listSheet = $('list');
const listClose = $('list-close');
const listBody = $('list-body');
const listSub = $('list-sub');

const memoPop = $('memo');
const memoBody = $('memo-body');

const whoSheet = $('who');
const whoClose = $('who-close');
const whoNick = $('who-nick');
const whoBody = $('who-body');
const whoSave = $('who-save');
const whoList = $('who-list');

/* ------------------------------------------------------------------ 렌더러 */
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'default' });
} catch (err) {
  try {
    renderer = new THREE.WebGLRenderer({ canvas });
  } catch (err2) {
    if (window.__wcShowFail) window.__wcShowFail('WebGL을 시작할 수 없어요: ' + (err2 && err2.message ? err2.message : err2));
    throw err2;
  }
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.35));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.domElement.addEventListener('webglcontextlost', (e) => {
  e.preventDefault();
  toast('화면을 다시 불러오는 중이에요... 잠시만요! ❄️', 2500);
});
window.addEventListener('pagehide', () => {
  try { renderer.dispose(); } catch {}
});
const QS = new URLSearchParams(location.search);
const NO_SHADOW = QS.get('noshadow') === '1';
const SKIP = new Set((QS.get('skip') || '').split(',').filter(Boolean));
const MAX_FRAMES = Number(QS.get('frames') || 0);
const STOP = Number(QS.get('stop') || 0);
const stopAt = (n) => { if (STOP && STOP <= n) throw new Error('STOP@' + n); };
let frameCount = 0;
renderer.shadowMap.enabled = true;
/* 2026-12-17 경량화 — 모바일(아이폰 사파리 등)은 그림자 필터를 PCF(픽셀당 탭 4)로 낸다.
   PCFSoft 는 탭 9라 그림자 경계를 부드럽게 만드는 대신 프래그먼트 비용이 두 배 이상이다.
   데스크톱은 지금처럼 PCFSoft 그대로 둔다. */
const IS_TOUCH_DEVICE = (() => {
  const ua = navigator.userAgent || '';
  const appleTouch = navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1;
  return /iPad|iPhone|iPod|Android/.test(ua) || appleTouch ||
    ((navigator.maxTouchPoints || 0) > 0 && window.matchMedia('(pointer: coarse)').matches);
})();
renderer.shadowMap.type = IS_TOUCH_DEVICE ? THREE.PCFShadowMap : THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x17263f, 0.0105);

const camera = new THREE.PerspectiveCamera(56, window.innerWidth / window.innerHeight, 0.1, 480);

const world = buildWorld(scene, renderer, { admin: IS_ADMIN, skatePublic: SKATE_PUBLIC, tvChannels: TV_CHANNELS });
stopAt(1);

/* 그림자는 큰 오브제(트리·오두막·눈사람)만 — 모바일에서도 가볍게 */
scene.traverse((o) => { if (o.isMesh) o.castShadow = false; });
const keepShadow = (root) => {
  if (!root) return;
  root.traverse((o) => { if (o.isMesh && !o.isInstancedMesh) o.castShadow = true; });
};
keepShadow(world.tree.group);
keepShadow(world.tree2.group);
keepShadow(world.cabin);

const myStyle = (() => {
  try {
    const raw = localStorage.getItem('wt_style');
    if (raw) return normalizeStyle(JSON.parse(raw));
  } catch (e) {}
  const s = normalizeStyle(PRESETS[0]);
  try { localStorage.setItem('wt_style', JSON.stringify(s)); } catch (e) {}
  return s;
})();

const deer = buildPet(myStyle);
if (!SKIP.has('pet')) scene.add(deer.root);
let myLabel = null;   // 내 캐릭터 머리 위 닉네임 (다른 밤비와 같은 라벨)
stopAt(2);

/* ------------------------------------------------------------------ 상태 */
const player = {
  pos: new THREE.Vector3(0, 0, 12.5),
  yaw: Math.PI,
  targetYaw: Math.PI,
  speed: 0,
  moving: false,
  baseY: 0,
  vy: 0,
  jumpY: 0,
  holdT: 0,
  holdDir: null,
  walkDist: 0,
};
player.baseY = groundHeight(player.pos.x, player.pos.z);
player.pos.y = player.baseY;
if (!deer.root._noCull) { deer.root._noCull = true; deer.root.traverse((o) => { o.frustumCulled = false; }); }
  deer.root.position.copy(player.pos);
deer.root.rotation.y = player.yaw;

const state = {
  intro: true,
  started: false,
  riding: false, inCabin: false, roomPose: null, outSeat: null, outSofa: null,
  mode: 'walk',
  throwT: 0,
  throwCooldown: 0,
  hitT: 0,
  hitCooldown: 0,
  score: 0,
  firstHit: false,
};
const HIT_DUR = 0.85;

const view = {
  yaw: 0,
  pitch: 0.22,
  dist: 12.5,
  target: new THREE.Vector3(0, 3.5, -4),
};
/* 사용자가 화면을 직접 돌린 직후 잠깐은 카메라가 마음대로 따라가지 않는다 */
let manualCamT = 0;
camera.position.set(0, 9, 30);
camera.lookAt(view.target);

/* ------------------------------------------------------------------ 이름 */
/* 12/21 생일 파티의 '모두 익명' 잠금 — 켜져 있으면 입장 화면·닉네임 변경이 막힌다 */
var anonLocked = false;
let myNick = (() => {
  try {
    const n = localStorage.getItem('wt_nick');
    if (n) return n;
  } catch (e) {}
  return '밤비즈 #' + (1000 + Math.floor(Math.random() * 9000));
})();

/* ------------------------------------------------------------------ 입력 */
const stick = { x: 0, y: 0, id: null };
const keys = { left: false, right: false, up: false, down: false };

function setStickFromEvent(e) {
  const r = stickEl.getBoundingClientRect();
  const cx = r.left + r.width / 2;
  const cy = r.top + r.height / 2;
  let dx = e.clientX - cx;
  let dy = e.clientY - cy;
  const max = r.width * 0.33;
  const len = Math.hypot(dx, dy);
  if (len > max) { dx *= max / len; dy *= max / len; }
  knobEl.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
  stick.x = dx / max;
  stick.y = dy / max;
}

const STICK_SIZE_KEY = 'wc_stick_size';
let stickSize = (() => {
  try {
    const v = Number(localStorage.getItem(STICK_SIZE_KEY));
    if (v >= 72 && v <= 190) return v;
  } catch {}
  return 0;
})();
function applyStickSize(sz) {
  if (!stickEl) return;
  const clamped = Math.round(Math.max(72, Math.min(190, sz)));
  stickSize = clamped;
  stickEl.style.width = clamped + 'px';
  stickEl.style.height = clamped + 'px';
  if (knobEl) {
    const k = Math.round(clamped * 0.42);
    knobEl.style.width = k + 'px';
    knobEl.style.height = k + 'px';
  }
  try { localStorage.setItem(STICK_SIZE_KEY, String(clamped)); } catch {}
}
if (stickSize) applyStickSize(stickSize);

const stickPointers = new Map();
let stickPinchStart = 0;
let stickPinchSize = 0;
/* 조이스틱 크기 조절은 '두 손가락이 거의 동시에' 닿았을 때만 인정한다.
   왼손 엄지로 걷다가 다른 손가락이 스치면 예전엔 크기가 막 바뀌었다 (2026-12-10 제보). */
let stickResizeOK = false;
let stickDownAt = 0;
const STICK_RESIZE_GRACE = 130;   // ms — 이 안에 두 번째 손가락이 닿아야 크기 조절

stickEl.addEventListener('pointerdown', (e) => {
  const now = performance.now();
  stickPointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  try { stickEl.setPointerCapture(e.pointerId); } catch {}
  if (stickPointers.size === 1) {
    stickDownAt = now;
    stickResizeOK = false;
    stick.id = e.pointerId;
    setStickFromEvent(e);
  } else if (stickPointers.size === 2) {
    stickResizeOK = (now - stickDownAt) < STICK_RESIZE_GRACE;
    stick.id = null;
    stick.x = 0; stick.y = 0;
    knobEl.style.transform = 'translate(0px, 0px)';
    if (stickResizeOK) {
      const [a, b] = [...stickPointers.values()];
      stickPinchStart = Math.max(24, Math.hypot(a.x - b.x, a.y - b.y));
      stickPinchSize = stickSize || stickEl.getBoundingClientRect().width || 112;
    } else {
      stickPinchStart = 0;
    }
  }
  e.stopPropagation();
  e.preventDefault();
});
stickEl.addEventListener('pointermove', (e) => {
  if (stickPointers.has(e.pointerId)) stickPointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (stickResizeOK && stickPointers.size === 2 && stickPinchStart > 0) {
    const [a, b] = [...stickPointers.values()];
    const cur = Math.hypot(a.x - b.x, a.y - b.y);
    applyStickSize(stickPinchSize * (cur / stickPinchStart));
    e.stopPropagation();
    e.preventDefault();
    return;
  }
  if (e.pointerId !== stick.id) return;
  setStickFromEvent(e);
  e.preventDefault();
});
const endStick = (e) => {
  stickPointers.delete(e.pointerId);
  if (stickPointers.size < 2) { stickPinchStart = 0; stickResizeOK = false; }
  if (e.pointerId !== stick.id) return;
  stick.id = null;
  stick.x = 0; stick.y = 0;
  knobEl.style.transform = 'translate(0px, 0px)';
};
stickEl.addEventListener('pointerup', endStick);
stickEl.addEventListener('pointercancel', endStick);

const pointers = new Map();
let dragMoved = 0;
let dragLast = { x: 0, y: 0 };
let pinchStart = 0;
let pinchDist = 0;
let tapStart = 0;

canvas.addEventListener('pointerdown', (e) => {
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pointers.size === 1) {
    dragMoved = 0;
    dragLast = { x: e.clientX, y: e.clientY };
    tapStart = performance.now();
  } else if (pointers.size === 2) {
    /* 왼손이 조이스틱을 잡고 있으면 두 손가락은 '시선 회전'일 뿐 — 줌으로 보지 않는다.
       (엄지로 걷다가 손가락이 하나 더 닿아 화면이 멋대로 줌되던 문제, 2026-12-10)
       단 앉아 있을 때는 조이스틱을 밀어도 걷지 않고 일어서기만 하므로 엄지가 조이스틱에
       얹혀 있어도 줌을 막지 않는다 — 2026-12-11 윤승 님 "전광판 앞에 앉았더니 줌아웃이 안 돼". */
    if (stickBlocksPinch()) {
      pinchStart = 0;
      pinchDist = 0;
    } else {
      const [a, b] = [...pointers.values()];
      pinchStart = Math.hypot(a.x - b.x, a.y - b.y);
      pinchDist = view.dist;
    }
  }
});

canvas.addEventListener('pointermove', (e) => {
  if (!pointers.has(e.pointerId)) return;
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pointers.size === 1) {
    const dx = e.clientX - dragLast.x;
    const dy = e.clientY - dragLast.y;
    dragLast = { x: e.clientX, y: e.clientY };
    if (state.intro) return;
    /* 2026-12-14 윤승 님 — "위로 시점올렸을때 바딕 비중을 줄이고 하늘이잘보이게" →
       이어 "하늘이 과하게 꺾이지 않고 트리·케이크·폭죽이 한 화면에 예쁘게 담기는 정도까지만"(IMG_5286) —
       위로 올려다보는 pitch 하한을 -0.30 으로 줄인다. 아래로 내려다보는 상한은 1.25 그대로. */
    view.yaw -= dx * 0.0062;
    view.pitch = clamp(view.pitch + dy * 0.0042, -0.24, 1.2);
    dragMoved += Math.abs(dx) + Math.abs(dy);
    if (dragMoved > 8) manualCamT = 1.4;
  } else if (pointers.size === 2 && pinchStart > 0 && !stickBlocksPinch()) {
    const [a, b] = [...pointers.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y);
    if (d > 0) view.dist = clamp(pinchDist * (pinchStart / d), 5, 34);
  }
});

/* 조이스틱에 얹힌 손가락이 핀치(줌)를 막을지 — 걷는 중이면 막고(2026-12-10),
   앉아서 구경 중이면 막지 않는다(2026-12-11). */
function stickBlocksPinch() {
  if (isSittingOutside()) return false;
  return stick.id !== null || stickPointers.size > 0;
}

function endPointer(e) {
  const wasSingle = pointers.size === 1;
  pointers.delete(e.pointerId);
  if (pointers.size === 0) {
    if (wasSingle && !state.intro && dragMoved < 9 && performance.now() - tapStart < 420) {
      handleTap(e.clientX, e.clientY);
    }
    pinchStart = 0;
  } else {
    pinchStart = 0;
  }
}
canvas.addEventListener('pointerup', endPointer);
canvas.addEventListener('pointercancel', endPointer);

canvas.addEventListener('wheel', (e) => {
  if (state.intro) return;
  view.dist = clamp(view.dist + e.deltaY * 0.006, 5, 34);
  manualCamT = 1.2;
  e.preventDefault();
}, { passive: false });

/* 글자를 적는 중이거나 모달이 열려 있으면 게임 키를 가로채지 않는다 (스페이스·화살표 포함) */
function isTypingTarget(el) {
  if (!el || !el.tagName) return false;
  const tag = el.tagName.toLowerCase();
  return tag === 'input' || tag === 'textarea' || tag === 'select' || el.isContentEditable === true;
}
function anySheetOpen() {
  return [decoSheet, listSheet, memoPop, whoSheet].some((el) => el && el.classList.contains('open')) || photoSheetOpen();
}
/* 화면에 보이는 입력 칸에 커서가 있을 때 (닫힌 모달의 input 은 offsetParent 가 null) */
function typingNow(e) {
  if (isTypingTarget(e.target)) return true;
  const a = document.activeElement;
  return !!a && isTypingTarget(a) && a.offsetParent !== null;
}

window.addEventListener('keydown', (e) => {
  const k = e.key.toLowerCase();
  if (k === 'escape') {
    if (!state.intro) closeTopSheet();
    return;
  }
  if (state.intro) return;
  if (typingNow(e) || anySheetOpen()) return;
  if (k === 'w' || k === 'arrowup') keys.up = true;
  else if (k === 's' || k === 'arrowdown') keys.down = true;
  else if (k === 'a' || k === 'arrowleft') keys.left = true;
  else if (k === 'd' || k === 'arrowright') keys.right = true;
  else if (k === ' ' || k === 'spacebar' || k === 'j' || k === 'shift') { doJump(); if (k === ' ' || k === 'spacebar') e.preventDefault(); }
  else if (k === 'g') { throwSnowball(); }
  else if (k === 'e') { contextAction(); }
});
window.addEventListener('keyup', (e) => {
  const k = e.key.toLowerCase();
  if (k === 'w' || k === 'arrowup') keys.up = false;
  else if (k === 's' || k === 'arrowdown') keys.down = false;
  else if (k === 'a' || k === 'arrowleft') keys.left = false;
  else if (k === 'd' || k === 'arrowright') keys.right = false;
});

const raycaster = new THREE.Raycaster();
const ndc = new THREE.Vector2();
const dist2 = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
let lastSelfTapAt = 0;
const snowAngel = { active: false, t: 0, dur: 4.2, x: 0, z: 0, yaw: 0, stamped: false };
const snowAngelDecals = [];
let _angelTex = null;
function getAngelTex() {
  if (_angelTex) return _angelTex;
  const cv = document.createElement('canvas');
  cv.width = 256; cv.height = 256;
  const ctx = cv.getContext('2d');
  ctx.save();
  ctx.shadowColor = 'rgba(82, 148, 228, 0.78)';
  ctx.shadowBlur = 12;
  ctx.fillStyle = 'rgba(104, 166, 238, 0.84)';
  // Soft round head imprint
  ctx.beginPath(); ctx.arc(128, 62, 24, 0, Math.PI * 2); ctx.fill();
  // Soft rounded torso
  ctx.beginPath(); ctx.ellipse(128, 118, 22, 34, 0, 0, Math.PI * 2); ctx.fill();
  // Soft curved angel wings (left & right)
  ctx.beginPath();
  ctx.moveTo(116, 94);
  ctx.bezierCurveTo(66, 62, 30, 96, 42, 136);
  ctx.bezierCurveTo(56, 156, 94, 146, 116, 126);
  ctx.closePath();
  ctx.fill();
  ctx.beginPath();
  ctx.moveTo(140, 94);
  ctx.bezierCurveTo(190, 62, 226, 96, 214, 136);
  ctx.bezierCurveTo(200, 156, 162, 146, 140, 126);
  ctx.closePath();
  ctx.fill();
  // Soft rounded legs fan
  ctx.beginPath();
  ctx.moveTo(112, 140);
  ctx.bezierCurveTo(96, 176, 80, 206, 94, 218);
  ctx.bezierCurveTo(112, 226, 144, 226, 162, 218);
  ctx.bezierCurveTo(176, 206, 160, 176, 144, 140);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
  _angelTex = new THREE.CanvasTexture(cv);
  return _angelTex;
}
function spawnSnowAngelDecal(x, z, yaw) {
  const mat = new THREE.MeshBasicMaterial({
    map: getAngelTex(),
    transparent: true,
    opacity: 0.95,
    depthWrite: false,
    side: THREE.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -4,
    polygonOffsetUnits: -4
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 3.4), mat);
  mesh.rotation.order = 'YXZ';
  mesh.rotation.y = yaw || 0;
  mesh.rotation.x = -Math.PI / 2;
  const ang = yaw || 0;
  const cx = x - Math.sin(ang) * 0.45;
  const cz = z - Math.cos(ang) * 0.45;
  const gy = groundHeight(cx, cz);
  const hx = (groundHeight(cx + 0.6, cz) - groundHeight(cx - 0.6, cz)) / 1.2;
  const hz = (groundHeight(cx, cz + 0.6) - groundHeight(cx, cz - 0.6)) / 1.2;
  const qSlope = new THREE.Quaternion().setFromUnitVectors(
    new THREE.Vector3(0, 1, 0),
    new THREE.Vector3(-hx, 1, -hz).normalize()
  );
  const qYaw = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ang);
  mesh.quaternion.copy(qSlope).multiply(qYaw);
  mesh.rotateX(-Math.PI / 2);
  mesh.position.set(cx, gy + 0.06, cz);
  scene.add(mesh);
  snowAngelDecals.push({ mesh, mat, born: Date.now() });
  if (snowAngelDecals.length > 24) {
    const old = snowAngelDecals.shift();
    scene.remove(old.mesh);
    old.mat.dispose();
  }
}
function startSnowAngel() {
  if (state.inCabin || state.riding || state.intro) return;
  player.moving = false;
  player.vy = 0;
  player.jumpY = 0;
  player.yaw = view.yaw;
  player.targetYaw = view.yaw;
  snowAngel.active = true;
  snowAngel.t = 0;
  snowAngel.x = player.pos.x;
  snowAngel.z = player.pos.z;
  snowAngel.yaw = view.yaw;
  snowAngel.stamped = false;
  toast('👼 눈밭에 누워 눈천사를 만들어요!', 2400);
}

/* 2026-12-23 pm4 — "투표판도 안눌려": 클릭 처리(handleTap)가 world.xmasOn 인 날(12/23~)
   `isDescendant(hit, world.xmasRudolph)` 를 부르는데 이 함수가 정의돼 있지 않아 ReferenceError 가 났다
   → 광장의 모든 톡(투표판·전광판·NPC 등)이 첫 줄에서 멈췄다. */
function isDescendant(o, root) {
  let p = o;
  while (p) { if (p === root) return true; p = p.parent; }
  return false;
}

function handleTap(x, y) {
  ndc.set((x / window.innerWidth) * 2 - 1, -(y / window.innerHeight) * 2 + 1);
  raycaster.setFromCamera(ndc, camera);
  if (!state.inCabin && !state.riding && !state.intro && deer && deer.root) {
    const sHits = raycaster.intersectObject(deer.root, true);
    if (sHits.length) {
      const nowTap = performance.now();
      if (nowTap - lastSelfTapAt < 480) {
        lastSelfTapAt = 0;
        startSnowAngel();
        return;
      }
      lastSelfTapAt = nowTap;
      return;
    }
  }

  /* 0) 하늘색 선물상자를 톡 — 가까이 있을 때만 수집 (관리자 테스트 모드) */
  if (GIFT_EVENT && !state.inCabin && !state.riding && world.giftBoxes && world.giftBoxes.length) {
    /* 마감으로 숨긴 상자는 보이지도·집히지도 않는다 */
    const boxes = world.giftBoxes.filter((b) => b && !b.taken && !b.hidden && b.group && b.group.visible).map((b) => b.group);
    const gHits = boxes.length ? raycaster.intersectObjects(boxes, true) : [];
    if (gHits.length) {
      let o = gHits[0].object;
      while (o && (o.userData.giftIdx == null)) o = o.parent;
      if (o && o.userData.giftIdx != null) {
        const rec = world.giftBoxes.find((b) => b.idx === o.userData.giftIdx && !b.taken && !b.hidden);
        if (rec) {
          const d = Math.hypot(player.pos.x - rec.group.position.x, player.pos.z - rec.group.position.z);
          if (d <= 6.5) collectGiftBox(rec.idx);
          else toast('선물상자에 조금 더 가까이 가 볼까요? 🎁', 1800);
          return;
        }
      }
    }
  }

  if (state.inCabin && world.roomTrees && world.roomTrees.length) {
    const tHits = raycaster.intersectObjects(world.roomTrees, true);
    if (tHits.length && tHits[0].distance < 70) {
      const ud = tHits[0].object.userData;
      if (ud && ud.isRoomTree) {
        const tg = world.roomTrees[ud.treeIdx];
        if (tg) {
          const nextIdx = (tg.userData.colorIdx + 1) % ROOM_TREE_PALETTE.length;
          const pick = applyRoomTreeColor(ud.treeIdx, nextIdx);
          if (pick) toast(pick.name + '로 변신!');
          saveRoomStateRemote('room_tree_' + ud.treeIdx, 'room_tree', nextIdx);
          broadcast('room_tree', { treeIdx: ud.treeIdx, colorIdx: nextIdx });
          return;
        }
      }
    }
  }
  /* 📺 세로형(9:16) TV 2대(벽난로 위 + 문 쪽 벽) — 누르면 채널 목록 시트가 열린다 (2026-12-23 pm4 윤승 님 "새로형티비누르면 채널목록보이게") */
  if (state.inCabin && (world.roomTVGroups || world.roomTVGroup)) {
    /* 화면에서 숨긴 TV(남쪽 벽 바깥 카메라일 때 숨기는 문 쪽 TV)는 톡 판정에서도 뺀다 */
    const tvGroups = (world.roomTVGroups || [world.roomTVGroup]).filter((g) => g && g.visible);
    const tvHits = tvGroups.length ? raycaster.intersectObjects(tvGroups, true) : [];
    /* 기본 시점(모바일 카메라 z≈22.3 · 북쪽 TV z≈-19.7)에서도 닿도록 거리 한도를 70 으로 (예전 30 은 모바일에서 닿지 않았다) */
    if (tvHits.length && tvHits[0].distance < 70) {
      openVerticalTvSheet();
      return;
    }
  }
  if (state.inCabin && world.roomFrames && world.roomFrames.length) {
    const fHits = raycaster.intersectObjects(world.roomFrames, true);
    /* 기본 시점에서도 액자를 누를 수 있게 거리 한도 70 (방 대각선·최대 카메라 거리 안) */
    if (fHits.length && fHits[0].distance < 70) {
      let o = fHits[0].object;
      while (o && typeof o.userData.frameIdx !== 'number') o = o.parent;
      if (o && typeof o.userData.frameIdx === 'number') {
        /* 2026-12-23 pm8 — 침대 쪽 액자 2·3 은 영상 ↔ 팬 후기 사진 슬라이드 순환 (나머지 액자는 그대로 랜덤 사진) */
        if (isCabinFrameVideoIdx(o.userData.frameIdx)) cycleCabinFrameVideoPhoto(o);
        else randomizeFramePhoto(o);
        return;
      }
    }
  }
  /* 1) 손에 든 마시멜로를 직접 톡 — 다 구웠으면 냠냠 */
  if (roast.active) {
    const mp = new THREE.Vector3();
    deer.marsh.getWorldPosition(mp);
    const sp = mp.clone().project(camera);
    const mx = (sp.x * 0.5 + 0.5) * window.innerWidth;
    const my = (-sp.y * 0.5 + 0.5) * window.innerHeight;
    const nearMarsh = sp.z < 1 && Math.hypot(mx - x, my - y) < 54;
    const hitMarsh = raycaster.intersectObject(deer.marsh, false).length > 0;
    if (nearMarsh || hitMarsh) {
      if (roast.ready) eatMarshmallow();
      else toast('아직 하얘요! 조금만 더 구워 볼까요? 🍡', 2000);
      return;
    }
  }

  /* 2) 내가 만든 눈사람을 톡 — 치우기 (톡한 자리에 캐릭터가 있으면 캐릭터가 먼저) */
  const nearChar = characterNearTap(x, y, 56);
  const sm = nearChar ? null : pickSnowmanAt(x, y);
  if (sm) {
    if (sm.mine) {
      if (sm.gold) openGoldSnowmanConfirm(sm);
      else meltMySnowman(sm);
    } else if (sm.mine === false) {
      toast('다른 밤비즈가 만든 눈사람이에요 ⛄');
    } else {
      toast('이 눈사람은 구경만 할 수 있어요 ⛄');
    }
    return;
  }

  /* 2-1) 눈오리를 톡 — 녹아서 사라짐 */
  const duck = nearChar ? null : pickDuckAt(x, y);
  if (duck) {
    if (duck.mine === false) toast('다른 밤비즈가 만든 눈오리예요 🦆');
    else meltSnowDuckByTap(duck);
    return;
  }

  /* 3) 트리 위 오너먼트 — 넉넉한 히트박스 + 화면 거리 판정으로 먼저 잡는다 */
  const rec = nearChar ? null : pickOrnamentAt(x, y);
  if (rec) {
    if (dist2(player.pos, world.tree.pos) < 20) {
      world.highlightOrnament(rec.data.id, { dur: 1.5, rings: 2, sparks: 5 });
      openMemo(rec.data);
    } else {
      toast('트리 가까이 가서 오너먼트를 눌러 보세요 🎄');
    }
    return;
  }

  const targets = [world.tree.group, world.tree2.group];
  if (world.voteBoard && world.voteBoard.group && world.voteBoard.visible) targets.push(world.voteBoard.group);
  if (world.songVoteBoard && world.songVoteBoard.group && world.songVoteBoard.visible) targets.push(world.songVoteBoard.group);
  if (world.tiktokBoard && world.tiktokBoard.group) targets.push(world.tiktokBoard.group);
  if (world.concertScreen && world.concertScreen.mesh && CONC.applied) targets.push(world.concertScreen.mesh);
  if (world.sofas) for (const sf of world.sofas) targets.push(sf.group);
  if (world.giantSnowman && world.giantSnowman.group) targets.push(world.giantSnowman.group);
  if (world.interactives.sign) targets.push(world.interactives.sign.group);
  if (world.gramophone) targets.push(world.gramophone.group);
  if (world.duckSignGroup) targets.push(world.duckSignGroup);
  if (world.xmasOn && world.xmasRudolph && world.xmasRudolph.visible) targets.push(world.xmasRudolph);
  if (dk.active && world.gameDucks) for (const gd of world.gameDucks) targets.push(gd.group);
  for (const oa of others.values()) targets.push(oa.root);
  if (npc.root) targets.push(npc.root);          // 장한음도 다른 밤비처럼 눌러서 대결 신청
  const hits = raycaster.intersectObjects(targets, true);
  if (!hits.length) {
    /* 아무것도 없는 빈 눈밭 — 짧은 톡이면 눈오리 */
    tapSnowDuckGround(x, y);
    return;
  }
  const hit = hits[0].object;
  if (world.xmasOn && world.xmasRudolph && isDescendant(hit, world.xmasRudolph)) {
    const msgs = [
      '호호호! 메리 크리스마스 🎅🎁',
      '밤비즈에게 행운이 가득하길 ✨',
      '선물 한가득 싣고 왔어요 🦌🎄',
      '오늘도 따뜻한 하루 보내세요 ❤️',
      '루돌프 코가 반짝반짝 🔴✨',
    ];
    const m = msgs[Math.floor(Math.random() * msgs.length)];
    showBubble(world.xmasRudolph, m, 3.0);
    if (world.xmasGroundPos) spawnGoldFx(new THREE.Vector3(world.xmasGroundPos.x, world.xmasGroundPos.y + 1.4, world.xmasGroundPos.z), 14);
    try { playPickSfx(); } catch (e) {}
    toast('🦌 ' + m, 2400);
    return;
  }
  if (dk.active) {
    let gp = hit;
    while (gp && !gp.userData.gameDuckId) gp = gp.parent;
    if (gp && gp.userData.gameDuckId) {
      if (gp.userData.gameDuckTeam !== dk.myTeam) {
        const gid = gp.userData.gameDuckId;
        world.removeGameDuck(gid);
        broadcast('dk_kill', { matchId: dk.matchId, duckId: gid });
        paintDkHud();
        toast('💥 상대 눈오리 삭제!', 900);
      } else {
        toast('우리 팀 눈오리예요! 상대 색을 눌러 없애세요 🐥', 1100);
      }
      return;
    }
  }

  const isVoteBoard = world.voteBoard && world.voteBoard.group && (() => { let p = hit; while (p) { if (p === world.voteBoard.group) return true; p = p.parent; } return false; })();
  if (isVoteBoard) {
    if (dist2(player.pos, world.voteBoard.pos) < 9.5) openVoteSheet();
    else toast('투표판 가까이 가서 스티커를 붙여 보세요 🗳️');
    return;
  }
  const isSongVoteBoard = world.songVoteBoard && world.songVoteBoard.group && (() => { let p = hit; while (p) { if (p === world.songVoteBoard.group) return true; p = p.parent; } return false; })();
  if (isSongVoteBoard) {
    if (dist2(player.pos, world.songVoteBoard.pos) < 10.5) openSongVoteSheet();
    else toast('최애곡 투표판 가까이 가서 하이라이트를 들어 보세요 🎵');
    return;
  }
  const isTiktok = world.tiktokBoard && world.tiktokBoard.group && (() => { let p = hit; while (p) { if (p === world.tiktokBoard.group) return true; p = p.parent; } return false; })();
  if (isTiktok) {
    if (!TV_PUBLIC) return;
    const tb = world.tiktokBoard;
    if (state.outSofa != null) {
      if (tv.muted) { tvSetSound(true); toast('🔊 전광판 소리를 켰어요', 1200); return; }
      openTvSheet();
      return;
    }
    if (dist2(player.pos, tb.pos) >= TV_AUDIBLE_RANGE) { toast('전광판 가까이 가서 눌러 보세요 📺'); return; }
    tvBoardTap();
    return;
  }
  if (world.concertScreen && world.concertScreen.mesh && hit === world.concertScreen.mesh) {
    if (world.concertScreen.muted) {
      world.concertScreen.setMuted(false);
      if (audio) { audio.muted = true; try { audio.pause(); } catch (e) {} }
      if (musicOn) CONC.resumeBgm = true;
      try { if (CONC.audio) CONC.audio.pause(); } catch (e) {}
    }
    openConcertTvSheet();
    return;
  }
  const gs = world.giantSnowman;
  const isGiantSnowman = gs && gs.group && (() => { let p = hit; while (p) { if (p === gs.group) return true; p = p.parent; } return false; })();
  /* 전광판 앞 관람용 소파 — 직접 톡 누르면 그 소파의 빈자리에 앉는다 */
  if (world.sofas && world.sofas.length) {
    let sp = hit, sofaIdx = -1;
    while (sp) { if (sp.userData && sp.userData.sofaIdx != null) { sofaIdx = sp.userData.sofaIdx; break; } sp = sp.parent; }
    if (sofaIdx >= 0) {
      const fi = nearestSofaSeat(6.0, sofaIdx);
      if (fi < 0) { toast('소파 가까이 가서 눌러 보세요 🛋️'); return; }
      /* 이미 앉아 있는 그 자리를 다시 톡했다면 그대로 둔다 — 일어났다 앉으며
         카메라 줌이 처음 값으로 되돌아가던 문제(2026-12-11). */
      if (state.outSofa === fi) return;
      if (isSittingOutside()) standUpOutside();
      sitOnSofa(fi);
      return;
    }
  }
  /* 장한음 NPC — 다른 밤비와 똑같이 대결 신청 창 */
  if (npc.root) {
    let q = hit;
    while (q) {
      if (q === npc.root) { askChallengePlayer(NPC_ID, NPC_NAME); return; }
      q = q.parent;
    }
  }
  for (const [oid, oa] of others.entries()) {
    let p = hit;
    while (p) {
      if (p === oa.root) {
        askChallengePlayer(oid, oa.nick || '밤비즈');
        return;
      }
      p = p.parent;
    }
  }
  if (isGiantSnowman) {
    openList('snowman');
    return;
  }
  const sign = world.interactives.sign;
  const isSign = sign && (hit === sign.group || (sign.group && (() => { let p = hit; while (p) { if (p === sign.group) return true; p = p.parent; } return false; })()));
  if (isSign) {
    openList('all');
    return;
  }
  const isGram = world.gramophone && world.gramophone.group && (() => { let p = hit; while (p) { if (p === world.gramophone.group) return true; p = p.parent; } return false; })();
  if (isGram) {
    onGramophoneTap();
    return;
  }
  const isDuckSign = world.duckSignGroup && (() => { let p = hit; while (p) { if (p === world.duckSignGroup) return true; p = p.parent; } return false; })();
  if (isDuckSign) {
    openSfSheet();
    document.getElementById('mg-tab-dk')?.click();
    return;
  }
  if (dist2(player.pos, world.tree.pos) < 19 || dist2(player.pos, world.tree2.pos) < 19) openDeco();
  else toast('가운데 트리 쪽으로 조금 더 가까이 가 볼까요? 🎄');
}

/* 톡한 자리에 캐릭터(장한음·다른 밤비)가 겹쳐 있으면 캐릭터를 먼저 고른다
   — 눈사람·눈오리 화면거리 판정이 캐릭터 탭을 가로채지 않게 */
function characterNearTap(x, y, maxPx) {
  const v = new THREE.Vector3();
  const near = (obj, h) => {
    if (!obj) return false;
    obj.getWorldPosition(v);
    v.y += h;
    const sp = v.clone().project(camera);
    if (sp.z > 1) return false;
    const sx = (sp.x * 0.5 + 0.5) * window.innerWidth;
    const sy = (-sp.y * 0.5 + 0.5) * window.innerHeight;
    return Math.hypot(sx - x, sy - y) < maxPx;
  };
  if (npc.root && near(npc.root, 1.0 * NPC_SCALE)) return true;
  for (const a of others.values()) {
    if (a && a.root && !a.inCabin && near(a.root, 0.85)) return true;
  }
  return false;
}

function pickSnowmanAt(x, y) {
  const list = world.snowmen || [];
  if (!list.length) return null;
  const v = new THREE.Vector3();
  let best = null;
  let bestD = 62;
  for (const s of list) {
    if (s.melting != null) continue;
    s.group.getWorldPosition(v);
    v.y += 1.15 * s.scale;
    const sp = v.clone().project(camera);
    if (sp.z > 1) continue;
    const sx = (sp.x * 0.5 + 0.5) * window.innerWidth;
    const sy = (-sp.y * 0.5 + 0.5) * window.innerHeight;
    const d = Math.hypot(sx - x, sy - y);
    if (d < bestD) { bestD = d; best = s; }
  }
  return best;
}

/* 눈사람이 눈보라와 함께 사르르 - 내 화면과 다른 밤비 화면에서도 */
let pendingGoldSnowman = null;
const goldSnowConfirmEl = document.getElementById('gold-snow-confirm');
const goldSnowCancelBtn = document.getElementById('gsc-cancel');
const goldSnowOkBtn = document.getElementById('gsc-ok');
function closeGoldSnowmanConfirm() {
  pendingGoldSnowman = null;
  if (!goldSnowConfirmEl) return;
  goldSnowConfirmEl.classList.remove('on');
  goldSnowConfirmEl.setAttribute('aria-hidden', 'true');
}
function openGoldSnowmanConfirm(s) {
  if (!s || s.melting != null) return;
  if (!goldSnowConfirmEl) { meltMySnowman(s); return; }
  pendingGoldSnowman = s;
  goldSnowConfirmEl.classList.add('on');
  goldSnowConfirmEl.setAttribute('aria-hidden', 'false');
}
if (goldSnowCancelBtn) goldSnowCancelBtn.addEventListener('click', closeGoldSnowmanConfirm);
if (goldSnowOkBtn) goldSnowOkBtn.addEventListener('click', () => {
  const target = pendingGoldSnowman;
  closeGoldSnowmanConfirm();
  if (target && target.melting == null) meltMySnowman(target);
});
if (goldSnowConfirmEl) goldSnowConfirmEl.addEventListener('click', (e) => {
  if (e.target === goldSnowConfirmEl) closeGoldSnowmanConfirm();
});

function meltMySnowman(s) {
  if (!s || s.melting != null) return;
  const c = s.center.clone();
  burst(c, 26, 3.4, 2.2);
  spawnGoldFx(c, 5);
  forgetSnowman(s);
  world.meltSnowman(s);
  if (s.snowId) {
    deleteSnowRemote(s.snowId);              // 서버에서도 지운다 (12시간 보관 중이던 것)
    broadcast('snowmelt', { id: s.snowId }); // 다른 밤비 화면에서도 즉시 녹아내리게
  } else {
    broadcast('snowman-gone', { x: +s.center.x.toFixed(2), z: +s.center.z.toFixed(2) });
  }
  toast('⛄ 눈사람을 사르르 치웠어요', 2200);
}

/* ------------------------------------------------ 눈오리 — 빈 눈밭을 톡 누르면 뿅 */
/* 2026-12-14 윤승 님 — "19-22일 이벤트기간동안에는 눈오리가 하트로 나오게할까" / "핑크랑 흰색 다양하게"
   한국시간 2026-12-19 00:00 ~ 12-22 23:59 에는 빈 눈밭을 누르면 눈오리 대신 눈하트가 뿅.
   2026-12-22 윤승 님 — "이제 눈 하트 말고 눈오리 모양으로만 만들어지게 해 줘" → 이벤트 종료.
   앞으로 새로 만드는 눈오리는 기본 눈오리(duck / duck_gold)로만 나온다.
   이미 DB·기기에 저장된 눈하트 행(species 'heart_...')은 world.js 가 그대로 하트로 그린다. */
function heartSnowActive() {
  return false;
}
const HEART_SPECIES = ['heart_pink', 'heart_rose', 'heart_white'];
function pickHeartSpecies(gold) {
  if (gold) return 'heart_gold';
  return HEART_SPECIES[Math.floor(Math.random() * HEART_SPECIES.length)];
}
const SNOWMAN_CAP = 10;
const DUCK_CAP = 10;
/* 황금 버프(21분) 동안에는 눈사람을 1개까지만 — 지우면 다시 1개 만들 수 있다.
   눈오리는 따로 세지 않고 기존 눈오리 최대 5마리 규칙만 따른다(버프 중에 만드는 눈오리는 모두 황금). */
const GOLD_SNOWMAN_MAX = 1;   // 한 판(정각 라운드) 안에서 1개 — 판이 바뀌면 또 1개 (2026-12-11 윤승 님 지시)
const LS_GOLD_ROUND_USED = 'wc_gold_snow_rounds_v1';   // { [giftRoundKey]: 만든 시각 } — 최근 8판만 보관
const isGoldSpecies = (sp) => /_gold$/.test(String(sp || ''));
function trimSnowmen() {
  const live = (world.snowmen || []).filter((s) => s.melting == null && s.mine);
  if (live.length <= SNOWMAN_CAP) return;
  for (const s of live.slice(0, live.length - SNOWMAN_CAP)) {
    forgetSnowman(s);
    world.meltSnowman(s);
    if (s.snowId) {
      deleteSnowRemote(s.snowId);
      broadcast('snowmelt', { id: s.snowId });
    }
  }
}
function pickDuckAt(x, y) {
  const list = world.ducks || [];
  if (!list.length) return null;
  const v = new THREE.Vector3();
  let best = null;
  let bestD = 46;
  for (const d of list) {
    if (d.melting != null) continue;
    d.group.getWorldPosition(v);
    v.y += 0.32 * d.scale;
    const sp = v.clone().project(camera);
    if (sp.z > 1) continue;
    const sx = (sp.x * 0.5 + 0.5) * window.innerWidth;
    const sy = (-sp.y * 0.5 + 0.5) * window.innerHeight;
    const dd = Math.hypot(sx - x, sy - y);
    if (dd < bestD) { bestD = dd; best = d; }
  }
  return best;
}

function trimDucks() {
  const live = (world.ducks || []).filter((d) => d.melting == null && d.mine);
  if (live.length <= DUCK_CAP) return;
  for (const d of live.slice(0, live.length - DUCK_CAP)) {
    forgetDuck(d);
    world.meltSnowDuck(d);
    if (d.duckId) {
      deleteSnowRemote(d.duckId);
      broadcast('snowmelt', { id: d.duckId });
    }
  }
}

function meltSnowDuckByTap(d) {
  if (!d) return;
  const c = d.center.clone();
  burst(c, 12, 1.7, 1.3);
  forgetDuck(d);
  world.meltSnowDuck(d);
  if (d.duckId) {
    deleteSnowRemote(d.duckId);
    broadcast('snowmelt', { id: d.duckId });
  } else {
    broadcast('snowduck-gone', { x: +c.x.toFixed(2), z: +c.z.toFixed(2) });
  }
  playPickSfx();
  toast(d && d.heart ? '💗 눈하트가 사르르 녹았어요' : '🦆 눈오리가 사르르 녹았어요', 1700);
}

function spawnSnowDuck(x, z, rot, mine = true, remember = true, shared = false, opt = {}) {
  [x, z] = clampOutOfTvNoSnowZone(x, z);
  /* species 'duck_gold' = 황금 눈오리 — DB·방송 모두 이 문자열 그대로 오간다.
     옛 클라이언트는 이 값을 모르고 그냥 눈오리로 그리므로 이전 화면도 깨지지 않는다. */
  const gold = !!opt.gold || isGoldSpecies(opt.species);
  /* 금빛 버프 중에도 눈하트 이벤트면 'heart_gold' — 눈오리로 바꾸지 않는다 (2026-12-14) */
  const species = /^heart_/.test(String(opt.species || ''))
    ? (gold ? 'heart_gold' : String(opt.species))
    : (gold ? 'duck_gold' : String(opt.species || 'duck'));
  const rec = world.addSnowDuck({ x, z, rot, mine, gold, species });
  if (!rec) return null;
  rec.info = { x: +Number(x).toFixed(2), z: +Number(z).toFixed(2), rot: +Number(rot || 0).toFixed(3), species };
  rec.gold = gold;
  rec.shared = shared;
  if (!opt.silent) burst(new THREE.Vector3(x, groundHeight(x, z) + 0.28, z), 12, 1.7, 1.3);
  trimDucks();
  if (mine && remember && !rec.melting) rememberDuck(rec, rec.info);
  return rec;
}

/* 짧은 탭이 빈 눈밭에 닿으면 그 자리에 눈오리 */
function isInConcertNoSnowZone(x, z) {
  return Math.hypot(x - 61, z - 27) < 28;
}
function isInTvNoSnowZone(x, z) {
  const zc = world.tvNoSnowZone;
  if (!zc) return false;
  const dx = x - zc.tkx, dz = z - zc.tkz;
  const lx = dx * zc.rx + dz * zc.rz;
  const lz = dx * zc.nx + dz * zc.nz;
  const d = Math.hypot(lx, lz);
  if (d < zc.minD || d > zc.maxD) return false;
  const ang = Math.atan2(lx, lz);
  return Math.abs(ang - zc.centerAng) <= zc.halfAngle;
}
function clampOutOfTvNoSnowZone(x, z) {
  const zc = world.tvNoSnowZone;
  if (!zc || !isInTvNoSnowZone(x, z)) return [x, z];
  const dx = x - zc.tkx, dz = z - zc.tkz;
  const lx = dx * zc.rx + dz * zc.rz;
  const lz = dx * zc.nx + dz * zc.nz;
  const d = Math.hypot(lx, lz);
  const ang = Math.atan2(lx, lz);
  let lxOut, lzOut;
  if (d >= 12.0) {
    const dOut = zc.maxD + 0.6;
    lxOut = Math.sin(ang) * dOut;
    lzOut = Math.cos(ang) * dOut;
  } else {
    const side = ang >= zc.centerAng ? 1 : -1;
    const angOut = zc.centerAng + side * (zc.halfAngle + 0.08);
    lxOut = Math.sin(angOut) * d;
    lzOut = Math.cos(angOut) * d;
  }
  return [zc.tkx + zc.rx * lxOut + zc.nx * lzOut, zc.tkz + zc.rz * lxOut + zc.nz * lzOut];
}
function tapSnowDuckGround(x, y) {
  if (!world.snowField) return false;
  ndc.set((x / window.innerWidth) * 2 - 1, -(y / window.innerHeight) * 2 + 1);
  raycaster.setFromCamera(ndc, camera);
  const hit = raycaster.intersectObject(world.snowField, false)[0];
  if (!hit) return false;
  const p = hit.point;
  if (dk.active) {
    if (dk.prepUntil && Date.now() < dk.prepUntil) return true;
    const gid = `${myId}_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
    const rot = Math.random() * Math.PI * 2;
    world.spawnGameDuck(gid, p.x, p.z, dk.myTeam, rot, dk.matchId);
    broadcast('dk_spawn', { matchId: dk.matchId, duckId: gid, x: p.x, z: p.z, team: dk.myTeam, rot });
    paintDkHud();
    return true;
  }
  const d = Math.hypot(p.x - player.pos.x, p.z - player.pos.z);
  if (d < 0.7) return false;
  if (d > 26) {
    toast(heartSnowActive() ? '조금 더 가까운 눈밭을 살짝 눌러 볼까요? 💗' : '조금 더 가까운 눈밭을 살짝 눌러 볼까요? 🦆', 2000);
    return true;
  }
  if (window.__concInHall || isInConcertNoSnowZone(p.x, p.z)) {
    toast('🎤 콘서트장 안에는 눈오리를 만들 수 없어요!', 2200);
    return true;
  }
  if (isInTvNoSnowZone(p.x, p.z)) {
    toast('📺 전광판 관람석 구역에는 눈오리를 만들 수 없어요!', 2400);
    return true;
  }
  const rot = Math.atan2(player.pos.x - p.x, player.pos.z - p.z);
  /* 황금 버프 중에는 만드는 눈오리가 모두 황금 눈오리 — 수량은 기존 눈오리 최대 5마리 규칙 그대로 */
  const goldBuff = isGoldBuff();
  const heartMode = heartSnowActive();
  const speciesOut = goldBuff
    ? (heartMode ? 'heart_gold' : 'duck_gold')
    : (heartMode ? pickHeartSpecies(false) : 'duck');
  const rec = spawnSnowDuck(p.x, p.z, rot, true, true, !!rtJoined, { gold: goldBuff, species: speciesOut });
  if (rec) {
    bumpProfile('ducks');
    if (goldBuff) bumpProfile('goldDucks');
  }
  if (heartMode) playPickSfx(); else playQuackSfx();
  broadcast('snowduck', {
    ...(rec && rec.duckId ? { id: rec.duckId } : {}), ownerId: myOwnerId,
    x: +p.x.toFixed(2), z: +p.z.toFixed(2), rot: +rot.toFixed(3), species: speciesOut,
  });
  if (goldBuff) {
    spawnGoldFx(new THREE.Vector3(p.x, groundHeight(p.x, p.z) + 0.45, p.z), 12);
    toast(heartMode ? '✨ 금빛 눈하트를 만들었어요! 💛' : '✨ 황금 눈오리를 만들었어요!', 3200);
  } else if (heartMode) {
    if (!state.heartTip) {
      state.heartTip = true;
      toast('💗 눈하트가 뿅! 눈하트를 다시 톡 누르면 살며시 녹아요', 2800);
    }
  } else if (!state.duckTip) {
    state.duckTip = true;
    toast('🦆 눈오리가 뿅! 눈오리를 다시 톡 누르면 살며시 녹아요', 2800);
  }
  return true;
}

/* 화면에서 손가락이 닿은 오너먼트를 넉넉하게 찾는다 */
function pickOrnamentAt(x, y) {
  const recs = world.tree.ornaments;
  if (!recs.length) return null;
  const hitMeshes = recs.map((r) => r.hit).filter(Boolean);
  if (hitMeshes.length) {
    const hh = raycaster.intersectObjects(hitMeshes, false);
    if (hh.length && hh[0].object.userData.ornamentRec) return hh[0].object.userData.ornamentRec;
  }
  const v = new THREE.Vector3();
  let best = null;
  let bestD = 46;
  for (const r of recs) {
    r.group.getWorldPosition(v);
    v.project(camera);
    if (v.z > 1) continue;
    const sx = (v.x * 0.5 + 0.5) * window.innerWidth;
    const sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
    const d = Math.hypot(sx - x, sy - y);
    if (d < bestD) { bestD = d; best = r; }
  }
  return best;
}

/* ------------------------------------------------------------------ 토스트 */
let toastTimer = 0;
function toast(msg, ms = 2600) {
  toastEl.textContent = msg;
  toastEl.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove('show'), ms);
}

const tmpV = new THREE.Vector3();
function floatText(text, worldPos) {
  tmpV.copy(worldPos).project(camera);
  if (tmpV.z > 1) return;
  const x = (tmpV.x * 0.5 + 0.5) * window.innerWidth;
  const y = (-tmpV.y * 0.5 + 0.5) * window.innerHeight;
  const el = document.createElement('div');
  el.className = 'floater';
  el.textContent = text;
  el.style.left = x + 'px';
  el.style.top = y + 'px';
  floatersEl.appendChild(el);
  setTimeout(() => el.remove(), 1000);
}

/* ------------------------------------------------------------------ 👋 인사 (팔 흔들기 + 말풍선 + 띠링) */
const WAVE_MSGS = ['안녕! 👋', '반가워요 ✨', '메리 크리스마스 🎄'];
const BDAY_WAVE_MSGS = ['메리 크리스마스 🎄', '해피 크리스마스! ✨', '메리 크리스마스예요 🎅'];
const WAVE_DUR = 1.8;       // 인사 모션 길이(초)
const WAVE_CD = 1.2;        // 연타 방지 쿨타임
const BUBBLE_DUR = 2.5;     // 말풍선이 떠 있는 시간
const BUBBLE_S = 2;         // 말풍선 캔버스 배율(2배로 그려 또릿하게)
const BUBBLE_PX = 0.0074;   // 캔버스 1css px → 월드 크기
const wave = { t: -1, cd: 0, msg: '' };
let lastWaveMsg = '';

const bubbleCache = new Map();
function bubbleArt(text) {
  const txt = String(text || WAVE_MSGS[0]).slice(0, 36);
  let art = bubbleCache.get(txt);
  if (art) return art;
  const S = BUBBLE_S;
  const F = 44;          // 글자 크기(css px)
  const LINE_H = 54;
  const PADX = 30;
  const PADY = 15;
  const TAIL = 18;
  const font = `600 ${F * S}px "Jua", "Apple SD Gothic Neo", system-ui, sans-serif`;
  const probe = document.createElement('canvas').getContext('2d');
  probe.font = font;
  probe.textAlign = 'center';
  probe.textBaseline = 'middle';
  let lines = [txt];
  if (txt.length > 18) {
    const mid = Math.ceil(txt.length / 2);
    const sp = txt.lastIndexOf(' ', mid + 2);
    const cut = (sp > 6 && sp < txt.length - 3) ? sp : 18;
    lines = [txt.slice(0, cut).trim(), txt.slice(cut).trim()].filter(Boolean);
    if (lines.length > 2) lines = [lines[0], lines.slice(1).join(' ')];
  }
  let maxW = 0;
  for (const ln of lines) {
    const m = probe.measureText(ln);
    const bL = typeof m.actualBoundingBoxLeft === 'number' ? m.actualBoundingBoxLeft : m.width / 2;
    const bR = typeof m.actualBoundingBoxRight === 'number' ? m.actualBoundingBoxRight : m.width / 2;
    maxW = Math.max(maxW, m.width, bL + bR);
  }
  const bA = F * S * 0.45;
  const bD = F * S * 0.45;
  const contentH = lines.length === 2 ? (F + LINE_H) : F;
  const W = Math.ceil(maxW + PADX * 2 * S);
  const H = Math.ceil((contentH + PADY * 2 + TAIL) * S);
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d');
  const boxH = (contentH + PADY * 2) * S;
  const r = 26 * S;
  const cx = W / 2;
  // 종이빛 말풍선 + 부드러운 그림자
  g.save();
  g.shadowColor = 'rgba(6,12,24,.4)';
  g.shadowBlur = 10 * S;
  g.shadowOffsetY = 4 * S;
  g.fillStyle = '#fffcf2';
  g.beginPath();
  g.roundRect(2 * S, 3 * S, W - 4 * S, boxH - 6 * S, r);
  g.fill();
  g.restore();
  g.strokeStyle = 'rgba(122,86,52,.5)';
  g.lineWidth = 2.4 * S;
  g.beginPath();
  g.roundRect(2 * S, 3 * S, W - 4 * S, boxH - 6 * S, r);
  g.stroke();
  // 아래로 향한 꼬리 — 상자 아랫변을 덮고 두 변만 잇는다
  g.fillStyle = '#fffcf2';
  g.beginPath();
  g.moveTo(cx - 16 * S, boxH - 8 * S);
  g.lineTo(cx, boxH + (TAIL - 6) * S);
  g.lineTo(cx + 16 * S, boxH - 8 * S);
  g.closePath();
  g.fill();
  g.beginPath();
  g.moveTo(cx - 16 * S, boxH - 8 * S);
  g.lineTo(cx, boxH + (TAIL - 6) * S);
  g.lineTo(cx + 16 * S, boxH - 8 * S);
  g.stroke();
  // 글자 — 실제 잉크 바운딩 박스 기준 상하좌우 정중앙 정렬
  g.fillStyle = '#4a2f18';
  g.font = font;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  const drawX = cx;
  const drawY = boxH / 2 + (bA - bD) / 2;
  if (lines.length === 1) { g.fillText(lines[0], drawX, drawY); } else { g.fillText(lines[0], cx, boxH / 2 - (LINE_H * S) * 0.48); g.fillText(lines[1], cx, boxH / 2 + (LINE_H * S) * 0.48); }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  art = { tex, w: (W / S) * BUBBLE_PX, h: (H / S) * BUBBLE_PX };
  bubbleCache.set(txt, art);
  return art;
}

const bubbles = [];
function removeBubblesOf(host) {
  for (let i = bubbles.length - 1; i >= 0; i--) {
    if (bubbles[i].host !== host) continue;
    const b = bubbles.splice(i, 1)[0];
    if (b.spr.parent) b.spr.parent.remove(b.spr);
    b.spr.material.dispose();
  }
}

/* 닉네임 라벨 바로 위에 말풍선을 띄운다 (내 캐릭터 · 다른 밤비 공통)
   dur 은 **초** 단위다 — 2500 처럼 ms 를 넣으면 41분 동안 떠 있다. */
function showBubble(host, text, dur = BUBBLE_DUR, lift = 0) {
  if (!host) return null;
  removeBubblesOf(host);
  const art = bubbleArt(text);
  /* 2026-12-23 pm4 윤승 님 — "한음이 말풍선크기는 우리랑똑같이":
     말풍선은 캐릭터의 자식이라 캐릭터 몸집 배율만큼 같이 커진다 → 큰 캐릭터(한음이 NPC 0.96 등)는
     그 비율만큼 스프라이트를 줄여 일반 플레이어(0.82) 말풍선과 월드 크기·글자 크기를 똑같이 맞춘다. */
  const BUBBLE_REF_SCALE = 0.82;
  const hs = (host.userData && typeof host.userData.baseScale === 'number' && host.userData.baseScale > 0.01)
    ? host.userData.baseScale : ((host.scale && host.scale.x > 0.01) ? host.scale.x : BUBBLE_REF_SCALE);
  const bk = (hs > 0.01) ? (BUBBLE_REF_SCALE / hs) : 1;
  const bw = art.w * bk, bh = art.h * bk;
  const spr = new THREE.Sprite(new THREE.SpriteMaterial({ map: art.tex, transparent: true, depthWrite: false, depthTest: false }));
  spr.renderOrder = 999;
  spr.scale.set(bw, bh, 1);
  const baseY = 2.82 + lift + bh / 2;   // lift — 이름표가 더 큰 NPC 처럼 라벨을 비켜 띄울 때
  spr.position.set(0, baseY, 0);
  spr.material.opacity = 0;
  host.add(spr);
  const b = { spr, host, t: 0, dur, baseY, w: bw, h: bh, text: String(text) };
  bubbles.push(b);
  return b;
}

function updateBubbles(dt) {
  for (let i = bubbles.length - 1; i >= 0; i--) {
    const b = bubbles[i];
    b.t += dt;
    if (b.t >= b.dur) {
      bubbles.splice(i, 1);
      if (b.spr.parent) b.spr.parent.remove(b.spr);
      b.spr.material.dispose();
      continue;
    }
    // 통통 튀며 등장 → 살랑살랑 → 스르르 사라짐
    let sc = 1;
    if (b.t < 0.44) {
      const k = b.t / 0.44;
      sc = 0.32 + (1 - Math.pow(1 - k, 3)) * 0.68 + Math.sin(k * Math.PI) * 0.16;
    }
    const bob = Math.sin(b.t * 5.2) * 0.035;
    b.spr.position.y = b.baseY + bob + (1 - sc) * 0.08;
    b.spr.scale.set(b.w * sc, b.h * sc, 1);
    const fade = b.t > b.dur - 0.55 ? Math.max(0, (b.dur - b.t) / 0.55) : 1;
    b.spr.material.opacity = Math.min(1, b.t / 0.1) * fade;
  }
}

/* 0~1 인사 모션 세기 — 시작/끝을 부드럽게 */
function waveAmountOf(t) {
  if (t == null || t < 0 || t >= WAVE_DUR) return 0;
  const p = t / WAVE_DUR;
  return Math.min(1, p / 0.16, (1 - p) / 0.24);
}

function updateWave(dt) {
  if (wave.cd > 0) wave.cd = Math.max(0, wave.cd - dt);
  if (wave.t >= 0) {
    wave.t += dt;
    if (wave.t >= WAVE_DUR) wave.t = -1;
  }
  if (btnWave && btnWave._cool !== (wave.cd > 0)) {
    btnWave._cool = wave.cd > 0;
    btnWave.classList.toggle('cool', wave.cd > 0);
  }
}

/* 👋 인사 버튼 · 다른 밤비의 인사 수신 — 둘 다 이 함수를 탄다(내 화면에서는 소리도) */
function doWave(silent = false) {
  if (state.intro || !state.started) return false;
  if (GD.on) { if (!silent) toast('💃 지금은 전원 군무 타임!', 1800); return false; }
  if (wave.cd > 0) return false;
  if (roast.active || eat.active) {
    if (!silent) toast('지금은 두 손이 바빠요! 잠시 뒤에 인사해요 🍡', 1800);
    return false;
  }
  wave.cd = WAVE_CD;
  stopDance();
  const pool = (typeof BDAY !== 'undefined' && BDAY.applied) ? BDAY_WAVE_MSGS : WAVE_MSGS;
  let msg = pool[Math.floor(Math.random() * pool.length)];
  if (msg === lastWaveMsg) msg = pool[(pool.indexOf(msg) + 1) % pool.length];
  lastWaveMsg = msg;
  wave.msg = msg;
  wave.t = 0;
  showBubble(deer.root, msg);
  if (!silent) {
    playWaveSfx();
    broadcast('wave', { nick: myNick, msg, style: myStyleState });
  }
  npcReact('wave', player.pos);        // 장한음 NPC 근처면 같이 인사해 준다
  return true;
}

/* 띠링~ — 맑고 귀여운 인사 종소리 (상단 소리 끔이면 조용) */
function playWaveSfx() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime + 0.01;
  [1046.5, 1567.98, 2093].forEach((f, i) => {
    const t0 = now + i * 0.055;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = i === 2 ? 'sine' : 'triangle';
    osc.frequency.setValueAtTime(f, t0);
    osc.frequency.exponentialRampToValueAtTime(f * 1.004, t0 + 0.34);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.linearRampToValueAtTime(i === 0 ? 0.10 : i === 1 ? 0.075 : 0.052, t0 + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0004, t0 + 0.52);
    osc.connect(g);
    g.connect(sfxBusOf(ctx));
    osc.start(t0);
    osc.stop(t0 + 0.54);
  });
}

/* ------------------------------------------------------------------ 💃 춤 (음표 파티클 + 띠링) */
const DANCE_DUR = 2.7;      // 춤 길이(초)
const dance = { t: -1, cd: 0, noteAcc: 0 };

/* 💃 전원 군무 (2026-12-21 — 관리자 패널 토글 · 실시간 동기화)
   관리자가 켜면 접속 중인 모든 밤비 + 장한음 NPC 가 같은 춤(dstyle)·같은 박자(gdBeatSec)로
   OFF 를 누를 때까지 계속 춘다. 새로 입장한 밤비도 cfg(group_dance_2026)로 바로 합류한다.
   - startedAt(ms) 는 모두가 공유하는 시작 시각 → gdBeatSec() = (Date.now()-startedAt)/1000 이 전광판처럼 공용 박자.
   - baseStyle 위에 20초마다 0→1→2 로 한 바퀴씩 돌아 모두 같은 동작으로 바뀐다. */
const GD = { on: false, startedAt: 0, baseStyle: 0, _wasOn: false };
function gdBeatSec() { return GD.on ? Math.max(0, (Date.now() - (GD.startedAt || Date.now())) / 1000) : 0; }
function gdStyleNow() { if (!GD.on) return 0; return (((GD.baseStyle | 0) + Math.floor(gdBeatSec() / 20)) % 3 + 3) % 3; }

const noteTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 96;
  const g = c.getContext('2d');
  g.font = '700 64px "Apple SD Gothic Neo", system-ui, sans-serif';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.shadowColor = 'rgba(255,208,110,.95)';
  g.shadowBlur = 16;
  g.fillStyle = '#fff1c4';
  g.fillText('♪', 46, 52);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

const danceNotes = [];
function spawnDanceNotes(pos, n = 2) {
  for (let i = 0; i < n; i++) {
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({
      map: noteTex, transparent: true, opacity: 0, depthWrite: false,
      blending: THREE.AdditiveBlending,
    }));
    const s = 0.17 + Math.random() * 0.13;
    spr.scale.set(s, s, 1);
    spr.material.color.setHSL(0.10 + Math.random() * 0.07, 0.9, 0.74);   // 금빛~살구빛
    spr.position.set(
      pos.x + (Math.random() - 0.5) * 1.0,
      pos.y + 1.55 + Math.random() * 0.35,
      pos.z + (Math.random() - 0.5) * 0.5
    );
    scene.add(spr);
    danceNotes.push({
      spr, t: 0, life: 0.95 + Math.random() * 0.55, s0: s,
      vx: (Math.random() - 0.5) * 0.5, vy: 0.85 + Math.random() * 0.75,
      phase: Math.random() * 6.283,
    });
  }
}

function updateDanceNotes(dt) {
  for (let i = danceNotes.length - 1; i >= 0; i--) {
    const n = danceNotes[i];
    n.t += dt;
    if (n.t >= n.life) {
      danceNotes.splice(i, 1);
      scene.remove(n.spr);
      n.spr.material.dispose();
      continue;
    }
    const p = n.t / n.life;
    n.spr.position.x += (n.vx + Math.sin(n.t * 6 + n.phase) * 0.34) * dt;
    n.spr.position.y += n.vy * dt;
    n.spr.position.z += Math.cos(n.t * 5 + n.phase) * 0.18 * dt;
    const grow = 0.72 + Math.sin(Math.min(1, p * 1.7) * Math.PI * 0.5) * 0.45;
    n.spr.scale.set(n.s0 * grow, n.s0 * grow, 1);
    n.spr.material.opacity = Math.sin(Math.min(1, p) * Math.PI) * 0.95;
    n.spr.material.rotation = Math.sin(n.t * 4 + n.phase) * 0.35;
  }
}

/* 귀엽고 조그마한 반짝반짝 팅클 소리 — 춤출 때 (2026-12-14 윤승 님: "원어 노래 말고 그냥 조그맣게 춤추는 반짝반짝 소리만") */
function playDanceSfx() {
  const ctx = ensureSfx();
  if (!ctx) return;
  const play = () => {
    const now = ctx.currentTime + 0.01;
    [1046.50, 1318.51, 1567.98, 2093.00, 2637.02].forEach((f, i) => {
      const t0 = now + i * 0.055;
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(f, t0);
      osc.frequency.exponentialRampToValueAtTime(f * 1.02, t0 + 0.18);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.linearRampToValueAtTime(0.24, t0 + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.2);
      osc.connect(g);
      g.connect(sfxBusOf(ctx));
      osc.start(t0);
      osc.stop(t0 + 0.22);
    });
  };
  if (ctx.state === 'suspended') ctx.resume().then(play).catch(play);
  else play();
}

function playLightstickSfx() {
  const ctx = ensureSfx();
  if (!ctx) return;
  const play = () => {
    const now = ctx.currentTime + 0.01;
    [783.99, 1174.66, 1567.98].forEach((f, i) => {
      const t0 = now + i * 0.042;
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = i === 0 ? 'triangle' : 'sine';
      osc.frequency.setValueAtTime(f, t0);
      osc.frequency.exponentialRampToValueAtTime(f * 1.06, t0 + 0.14);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.linearRampToValueAtTime(0.24, t0 + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.16);
      osc.connect(g);
      g.connect(sfxBusOf(ctx));
      osc.start(t0);
      osc.stop(t0 + 0.18);
    });
  };
  if (ctx.state === 'suspended') ctx.resume().then(play).catch(play);
  else play();
}

function danceAmount() {
  return dance.t >= 0 ? Math.min(1, dance.t / DANCE_DUR) : 0;
}

function stopDance() {
  if (GD.on) return;                  // 💃 전원 군무 중에는 관리자 OFF 전까지 계속 춘다
  if (dance.t < 0) return;
  broadcast('dance-stop', {});
  dance.t = -1;
  if (deer && deer.root && !state.roomPose && !snowAngel.active) { deer.root.rotation.z = 0; deer.root.rotation.x = 0; }
  if (dance.stageAuto) {
    dance.stageAuto = false;
    if (state._discoTimer) { clearTimeout(state._discoTimer); state._discoTimer = null; }
    if (state._discoAudio) state._discoAudio.pause();
    if (state._discoWasPlaying && musicOn && audio && !bgmMustYield()) audio.play().catch(() => {});
  }
  if (state._wannaAudio) {
    state._wannaAudio.pause();
    if (state._wannaWasPlaying && musicOn && audio && !bgmMustYield()) audio.play().catch(() => {});
    state._wannaWasPlaying = false;
  }
  dance.cd = 0.4;
}

function doDance(silent = false) {
  if (state.intro || !state.started) return false;
  if (GD.on) { if (!silent) toast('💃 지금은 전원 군무 타임!', 1800); return true; }
  if (dance.t >= 0) { stopDance(); return true; }        // 다시 누르면 멈춤
  if (dance.cd > 0) return false;
  if (roast.active || eat.active) {
    if (!silent) toast('지금은 두 손이 바빠요! 잠시 뒤에 춤춰요 🍡', 1800);
    return false;
  }
  wave.t = -1;                                          // 인사 중이면 정리
  dance.t = 0;
  dance.style = ((dance.style || 0) + 1 + Math.floor(Math.random() * 2)) % 3;
  dance.noteAcc = 0;
  dance.cd = 0.35;
  if (!silent) {
    /* 2026-12-14 윤승 님: "원어 노래 말고 그냥 조그맣게 춤추는 반짝반짝 소리만 들리게 해 줘" */
    playDanceSfx();
    /* 2026-12-16 — onDiscoStage 가 없는 이름이라 여기서 매번 ReferenceError 가 났다.
       (= 그 아래 장한음 반응 코드까지 못 가서 한음이가 같이 춤을 안 췘다) → 디스코 무대 여부는 dance.stageAuto 로 */
    broadcast('dance', { nick: myNick, style: myStyleState, disco: !!dance.stageAuto, dstyle: dance.style });
    if (!state.danceTip) {
      state.danceTip = true;
      toast('💃 신나는 춤! 머리 위로 음표가 퐁퐁~', 2400);
    }
  }
  /* 2026-12-16 윤승 님: "장한음npc 춤따라추게해주ㅜ" / "아니 본섭에더 춤추게"
     — 본섭에서 누구든 춤을 추면 장한음이 그 춤 그대로(0·1·2)를 따라 춘다 */
  npcDanceNotice(null, dance.style, player.pos);
  return true;
}

function updateDance(dt) {
  if (dance.cd > 0) dance.cd = Math.max(0, dance.cd - dt);
  if (btnDance) btnDance.classList.toggle('on', dance.t >= 0);
  /* 💃 전원 군무 — 광장에 있으면 모두 같은 박자·같은 춤으로 계속 춘다 (걸어도 멈추지 않음) */
  if (GD.on && !state.intro && !state.inCabin) {
    if (dance.t < 0) { dance.t = 0; wave.t = -1; }
    dance.t = gdBeatSec();
    dance.style = gdStyleNow();
    dance.noteAcc += dt;
    if (dance.noteAcc > 0.26) {
      dance.noteAcc = 0;
      spawnDanceNotes(player.pos.clone(), 2);
      if (Math.random() < 0.4) spawnGoldFx(new THREE.Vector3(player.pos.x, player.pos.y + 1.1, player.pos.z), 1);
    }
    return;
  }
  if (dance.t < 0) return;
  if (player.moving) { stopDance(); return; }           // 걷기 시작하면 멈춤
  dance.t += dt;
  if (dance.t >= DANCE_DUR) { if (dance.stageAuto) { dance.t = 0.5; } else { stopDance(); return; } }
  dance.noteAcc += dt;
  if (dance.noteAcc > 0.26) {
    dance.noteAcc = 0;
    spawnDanceNotes(player.pos.clone(), 2);
    if (Math.random() < 0.5) spawnGoldFx(new THREE.Vector3(player.pos.x, player.pos.y + 1.1, player.pos.z), 1);
    if (Math.random() < 0.3) playDanceSfx();
  }
}

/* ------------------------------------------------------------------ 🦌 장한음 NPC (마을 호스트)
   · 외형: 갈색 사슴(밤비) 몸에 밤비보다 살짝 큰 키 · 산타 차림(빨간 니트 + 흰 털 트리밍 · 흰 털 목도리 · 산타모자 · 반짝이는 루돌프 코)
   · 머리 위: 다른 밤비와 같은 둥근 틀에 금빛 테두리 + 파란 [NPC] 배지 + '장한음' (말풍선 대사는 관리자 모드에서만)
   · 마을을 순찰하고(걷기·잠깐 구경·충돌 회피), 사람이 적으면 곁에서 따라다니며
     곁에서 하는 행동(마시멜로 굽기·눈사람 만들기·춤)을 흉내 낸다.
   · 인사/춤에 같이 반응하고, 눈덩이를 던지면 같이 던지고(사람과 비슷한 명중률) 맞으면 받아친다.
   · 혼자일 때 할리갈리 테이블에 1:1 상대로 앉는다. 대사는 전부 다정한 반말. */
const NPC_ID = 'npc-haneum';
const NPC_NAME = '장한음';
const NPC_STYLE = { species: 'deer', fur: 0, scarf: 0, hat: 1 };    // 갈색 사슴(밤비) 몸 + 빨간 목도리 + 산타모자
const NPC_SCALE = 0.96;              // 밤비 0.82·쥐양이 0.72 보다 살짝 큰 정도 (2026-12-12 윤승 님 지시)
const NPC_HOME_X = -3.1;             // 처음 서 있는 자리 — 광장 입구 안쪽 왼편
const NPC_HOME_Z = 5.3;
const NPC_NEAR_WAVE = 5.5;           // 인사에 반응하는 거리(m)
const NPC_NEAR_DANCE = 6.0;          // 춤에 반응하는 거리(m)
const NPC_DELAY = 0.34;              // 부르면 한 박자 늦게 반응
const NPC_WAVE_CD = 3.6;
const NPC_DANCE_CD = 2.0;
/* 2026-12-19 윤승 님 — "한음이앞에서 생일축하해 인사하면 가만히 좀 멈춰서 바라보면서 인사하게 해줘"
   · 인사(또는 축하)를 받으면 하던 걷기·스케이트·춤 따라추기를 멈추고, 그 자리에 서서 상대 쪽을
     바라보며 2.6초간 손을 흔든다 (예약 0.34초 + 손 흔들기 1.8초 + 여운).
   · 채팅으로 "생일 축하해" 같은 말을 건네도 같다. */
const NPC_WAVE_ACT_DUR = 2.6;        // 인사할 때 멈춰 서서 바라보며 흔드는 시간(초)
const NPC_GREET_RE = /생일|축하|생축|해피|happy|hbd|한음데이|안녕|반가|사랑해|크리스마스|메리|xmas|merry/i;
function npcIsGreetText(msg) { return NPC_GREET_RE.test(String(msg || '')); }

/* 랜덤 행동 AI — 걷기만 하지 않고 다른 밤비들이 하는 행동을 똑같이 한다 (2026-12-12 윤승 님 지시)
   "NPC도 다른 유저들이랑 똑같이 걸어다니는 거 외에도 눈오리도 만들고, 의자도 앉고,
    의자도 점프해서 넘어다니고, 그 춤출 때나 눈싸움할 때도 모션이 똑같이 들어갔으면 좋겠어."
   행동 하나하나(앉기·뛰어넘기·춤 3종·눈오리·눈싸움·유저 따라다니기)는 아래 랜덤 AI(npcB)가
   끝날 때마다 새로 골라 이어 간다. 말풍선은 이 AI 에서 띄우지 않는다(무발화 유지). */
const NPC_WALK_SPEED = 2.0;          // 평소 순찰 속도
const NPC_TROT_SPEED = 2.9;          // 따라갈 때
const NPC_RUN_SPEED = 4.9;           // 대결장으로 달려갈 때(일반 밤비 달리기 4.7)
const NPC_JUMP_H = 0.78;             // 통나무 의자를 뛰어넘는 높이(m)
const NPC_SOFA_JUMP_H = 1.06;        // 소파 등받이를 넘는 높이(m)
const NPC_MOUNT_SEC = 0.5;           // 의자 위로 폴짝 올라가는 시간

/* world.js 가 만든 실제 좌표에서 가까운 통나무 의자·소파 자리를 그대로 찾아 쓴다 */
function npcStoolNear(tx, tz) {
  const list = world.campStools || [];
  let best = null, bd = 1e9;
  for (const st of list) {
    const d = Math.hypot(st.pos.x - tx, st.pos.z - tz);
    if (d < bd) { bd = d; best = st; }
  }
  if (!best) return { x: tx, z: tz, yaw: 0, lift: 0.5 };
  return { x: best.pos.x, z: best.pos.z, yaw: best.yaw, lift: 0.5 };
}
function npcSofaSeatNear(sofaIdx, tx, tz) {
  const list = world.sofaSeats || [];
  let best = null, bd = 1e9;
  for (const s of list) {
    if (s.sofa !== sofaIdx) continue;
    const d = Math.hypot(s.pos.x - tx, s.pos.z - tz);
    if (d < bd) { bd = d; best = s; }
  }
  if (!best) return { x: tx, z: tz, yaw: 0, lift: 0.62 };
  const sitY = best.sitY != null ? best.sitY : best.pos.y + 0.62;
  return { x: best.pos.x, z: best.pos.z, yaw: best.yaw, lift: Math.max(0.2, sitY - groundHeight(best.pos.x, best.pos.z)) };
}

/* ============================================ 랜덤 행동 AI (2026-12-12 윤승 님 지시)
   "NPC 장한음 움직임이 뭔가 저장돼 있는 걸 계속 반복되는 것 같아서 완전 랜덤으로 하게 해주고,
    최대한 그래도 유저들 자연스럽게 따라다니게 해주고 …"
   · 예전의 134.59초 고정 타임라인을 없앴다. 행동이 끝날 때마다 주사위를 굴려 다음 행동을 고른다.
   · 곁(16m)에 밤비가 있으면 절반 남짓 확률로 그쪽으로 슬슬 다가가 잠깐 어울린다
     (같이 춤 · 두리번 · 눈덩이 한두 발 · 눈오리 · 손 흔들기). 2.4~4.2m 거리를 두고,
     한 번 어울리면 9~18초는 다시 제멋대로 돌아다닌다 — 끈적하게 붙어 다니지 않는다.
   · 아무도 없으면 광장 입구·트리 앞뒤·모닥불·전광판 소파·눈싸움 대회장·눈오리 경기장·
     투표판·오두막 앞을 오가며 통나무 앉기, 소파 앉기, 통나무·소파 뛰어넘기, 춤 3종,
     눈오리 만들기, 눈싸움, 두리번거리기를 마음대로 한다.
   · 이동·충돌은 일반 밤비와 같은 규칙(resolveWorldCollision + 눈사람 회피, 0.48 반경).
   · 이 AI 는 말풍선을 띄우지 않는다(인사·춤·피격·대결 같은 상호작용 리액션만 그대로). */

const npcB = {
  phase: 'think',            // think → 다음 행동 고르기 · travel → 이동 · act → 행동
  act: '',                   // 지금(또는 도착하면 할) 행동
  t: 0, dur: 0,
  tx: NPC_HOME_X, tz: NPC_HOME_Z, speed: NPC_WALK_SPEED,
  travelT: 0, travelMax: 8, travelKind: '',
  path: null, pathI: 0, pathLen: 0,
  seat: null, sitFrom: null, jump: null,
  throws: null, throwIdx: 0, throwTarget: null,
  danceStyle: 0, noteAcc: 0, duckPopped: false, duckPopAt: 2.4,
  lookFocus: 0, lookYawT: 0,
  hasBuddy: false, buddyId: null, buddyUntil: 0, socialCd: 0, inWar: false,
  /* 🎂 2026-12-20 장한음 케이크 연출 — 꼭대기 올라가기·내려오기 */
  onCake: false, cakeUp: false, cakeT: 0, cakeDur: 0, cakeA0: 0, cakeA1: 0, cakeP0: 0, cakeP1: 0,
  cakeTopCd: 3 + Math.random() * 4,          // 2026-12-20 윤승 님 — 첫 등장 뒤 몇 초 지나면 바로 꼭대기로 (예전 18~30초)
  cakeStayUntil: 0,                          // 꼭대기 체류 마감 시각(performance.now 기준, 5~6분)
};

const npcPose = {
  kind: 'idle', y: 0, yaw: 0, moving: false, speed: 0, sitting: false, jumping: false,
  crouch: 0, dance: 0, danceUp: 0, danceStyle: 0, danceSpin: 0, throwT: 0,
  lean: 0,
};

/* ============================================ 💃 장한음 춤 연출 (2026-12-19 · 지속 상태)
   윤승 님 — "한음이 움직임에 렉걸려" · "약간 버벅여 1번" · "춤이랑 / 특히춤"
   예전에는 npcPose.dance 가 춤 진행도(0→1)를 그대로 animateDeer 에 넘겨서
     · 진행도가 1 에 닿는 순간 세기 곡선(up)이 0 으로 떨어져 팔·몸짓이 뚝 꺼졌고(따라 추기 2.7초 뒤),
     · 점프 자세(jumping)가 팔을 덮어쓰고,
     · 춤 종류별 몸통 회전이 animateDeer 의 회전과 매 프레임 싸웠다.
   이제 춤 세기(up)·박자(cyc)·빙글빙글(spin)·몸통 회전(rx/ry/rz)을 여기서 한 번에,
   모두 부드럽게 이어 가며 관리한다 — 다시 추기 시작해도, 종류가 바뀌어도, 끝날 때도 끊기지 않는다. */
const npcDanceVis = {
  up: 0,        // 춤 세기 0~1 (부드럽게 오르내린다)
  cyc: 0,       // 춤 리듬 시계(초) — 이어 추는 동안 계속 흐른다
  spin: 0,      // 스타일 0 빙글빙글 누적 각도(rad)
  style: 0,     // 지금 추는 춤 종류 0·1·2
  rx: 0, ry: 0, rz: 0,   // 부드럽게 따라가는 몸통 회전
};
function npcDanceVisReset() {
  npcDanceVis.up = 0; npcDanceVis.cyc = 0; npcDanceVis.spin = 0; npcDanceVis.style = 0;
  npcDanceVis.rx = 0; npcDanceVis.ry = 0; npcDanceVis.rz = 0;
}
/* 춤 높낮이 — 콩콩(스타일 1 은 크게) + 4.2초마다 한 번 크게 폴짝 */
function npcDanceBob(style) {
  const c = npcDanceVis.cyc;
  const bobY = style === 1 ? Math.abs(Math.sin(c * 9.5)) * 0.24 : Math.abs(Math.sin(c * 6.8)) * 0.06;
  const hopT = c % 4.2;
  const bigHop = hopT < 0.75 ? 4 * 0.55 * (hopT / 0.75) * (1 - hopT / 0.75) : 0;
  return bobY + bigHop;
}

/* ============================================ ⛸️ 장한음 스케이트 (2026-12-18)
   윤승 님 — "장한음 썰매타기가 아니라 스케이트인듯"
   · 스케이트장(북쪽 타원 빙판 + 외곽 순환 얼음길) 위를 장한음이 스케이트를 타고 활주한다.
   · 이따금 스스로 빙판으로 달려가 한 바퀴(타원 빙판 또는 썰매 언덕→서쪽 외곽 순환길→메인 얼음길 코스)를 돌고
     다시 광장으로 돌아온다. 루돌프 동승·춤 따라추기·대결 중에는 양보하고 멈춘다.
   · 발에는 밤비들과 같은 스케이트 날(buildSkateBlades)이 붙고, 활주 자세·커브 기울기·눈가루가 보인다. */
const npcSkate = {
  on: false, path: null, i: 0, total: 0,
  spd: 0, lean: 0, t: 0, cool: 6000, fxT: 0, stuckT: 0, store: { blades: [] },
};

const npcDuel = { nextThrow: 0.8 };
const npcDk = { t: 0, mode: 'make', target: null, popped: false };

const npcEase = (x) => {
  const k = Math.max(0, Math.min(1, x));
  return k * k * (3 - 2 * k);
};
const npcDist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

/* 지금 곁에 있는 밤비(나 + 다른 유저) — 가까운 순서 */
function npcUsersNear(maxD) {
  const list = [];
  if (!npc.root) return list;
  const p = npc.root.position;
  if (!state.inCabin) {
    const d = npcDist(p, player.pos);
    if (d <= maxD) list.push({ id: null, pos: player.pos, d });
  }
  for (const a of others.values()) {
    if (!a || !a.root || a.inCabin) continue;
    const d = npcDist(p, a.root.position);
    if (d <= maxD) list.push({ id: a.id, pos: a.root.position, d });
  }
  list.sort((a, b) => a.d - b.d);
  return list;
}
function npcBuddyPos(id) {
  if (id === null) return state.inCabin ? null : player.pos;
  const a = others.get(id);
  if (!a || !a.root || a.inCabin) return null;
  return a.root.position;
}

/* ============================================ 🎂 장한음 생일 케이크 연출 (2026-12-20)
   윤승 님 — "한음이가 가끔 생일 케이크 꼭대기로 올라가게" · "케이크 아래로 내려가는데 그래도
   케이크 근처에 있게 무조건"
   · 생일 모드(BDAY.applied && 케이크 표시 중)에서는 한음이가 케이크 곁을 벗어나지 않는다 —
     걷기·곁놀이·스케이트 마무리 목적지를 모두 케이크 받침 바로 바깥 ~ cakeNearR 안쪽으로 제한하고
     오두막·모닥불·스케이트장·눈오리 경기장 등 멀리 있는 행동은 고르지 않는다.
   · 가끔 계단 아래로 걸어가 계단 통로(케이크 충돌체 예외 구역 inCakeStairZone)를 따라 폴짝폴짝
     꼭대기로 오른 뒤 구경·인사·춤을 하고, 행동이 끝나면(또는 인사를 받으면) 계단으로 안전하게
     내려온다. 꼭대기 자리는 촛불이 비어 있는 계단 통로 쪽(중심에서 4.35m) — 촛불·별 토퍼와
     겹치지 않는다. 높이는 cakeHeightAt(계단·단별 윗면)으로 매 프레임 계산해 끼이지 않는다. */
const NPC_CAKE_TOP_ALONG = 4.6;    // 꼭대기 자리(중심에서 계단 통로 쪽) — 토퍼 별 옆으로 살짝 비켜(perp ±1.2~1.8)
const NPC_CAKE_CLIMB_UP = 2.9;      // 계단 아래 → 꼭대기
const NPC_CAKE_CLIMB_DOWN = 2.6;    // 꼭대기 → 계단 아래
function npcCakeInfo() {
  if (!world.birthdayCakePos || !world.cakeStairInfo) return null;
  const c = world.birthdayCakePos;
  const si = world.cakeStairInfo(c.x, c.z);
  if (!si) return null;
  return { cx: c.x, cz: c.z, gy: c.y, ux: si.ux, uz: si.uz, rIn: si.rIn, rOut: si.rOut, halfW: si.halfW, topY: si.topY };
}
function npcCakeMode() {
  /* 2026-12-22 윤승 님 "한음이위치 자유롭게" — 생일 모드에서도 한음이가 케이크 곁에 묶이지 않고
     광장 전체를 자유롭게 돌아다니도록 케이크 전용 모드를 끈다(케이크·촛불·고깔모자 연출은 그대로).
     다시 케이크 곁에 묶으려면 아래 주석의 원래 식을 되살리면 된다. */
  // return !!(typeof BDAY !== 'undefined' && BDAY.applied && world.birthdayCakeOn && world.birthdayCakePos && world.cakeStairInfo);
  return false;
}
/* 케이크 위(계단·단)일 때 지면 위로 더해 줄 높이 — cakeHeightAt 은 케이크 바닥(gy) 기준 높이 */
function npcCakeLift(x, z) {
  if (!world.cakeHeightAt || !world.birthdayCakePos) return 0;
  const h = world.cakeHeightAt(x, z) || 0;
  return Math.max(0, world.birthdayCakePos.y + h - groundHeight(x, z));
}
function npcCakePt(ci, along, perp) {
  const pp = perp || 0;
  return { x: ci.cx + ci.ux * along - ci.uz * pp, z: ci.cz + ci.uz * along + ci.ux * pp };
}
/* 케이크 곁인가 — 받침 바로 밖 ~ cakeNearR(+0.5) 안쪽 */
function npcInCakeZone(x, z) {
  const c = world.birthdayCakePos;
  if (!c) return false;
  const rMax = (world.cakeNearR || 23.2) + 0.5;
  return Math.hypot(x - c.x, z - c.z) <= rMax;
}
/* 계단 아래 — 계단 통로 바로 밖의 빈 자리 */
function npcCakeFoot() {
  const ci = npcCakeInfo();
  if (!ci) return null;
  const cands = [[ci.rOut + 1.6, 0], [ci.rOut + 2.5, 0], [ci.rOut + 1.9, 1.7], [ci.rOut + 1.9, -1.7], [ci.rOut + 2.8, 2.4], [ci.rOut + 2.8, -2.4], [ci.rOut + 3.4, 0]];
  for (const [a, pp] of cands) {
    const q = npcCakePt(ci, a, pp);
    if (world.inCakeStairZone && world.inCakeStairZone(q.x, q.z)) continue;
    if (npcPointFree(q.x, q.z, NPC_RADIUS)) return q;
  }
  return null;
}
/* 케이크 둘레(계단 쪽 앞을 중심으로) — 생일 모드에서 한음이가 맴도는 자리들 */
function npcCakeSpots() {
  const ci = npcCakeInfo();
  if (!ci) return [];
  const out = [];
  const baseAng = Math.atan2(ci.ux, ci.uz);
  const R0 = (world.cakeColliderR || 16.9) + 0.95;
  const R1 = Math.max(R0 + 1.6, (world.cakeNearR || 23.2) - 1.4);
  for (let i = 0; i < 11; i++) {
    const ang = baseAng + (i - 5) * 0.38;
    for (let r = R0; r <= R1 + 0.01; r += 1.55) {
      const x = ci.cx + Math.sin(ang) * r, z = ci.cz + Math.cos(ang) * r;
      if (world.inCakeStairZone && world.inCakeStairZone(x, z)) continue;
      if (!npcPointFree(x, z, NPC_RADIUS)) continue;
      out.push({ x, z });
    }
  }
  return out;
}
/* 🎂 2026-12-20 윤승 님 — "사람몰리는쪽으로"
   주변 유저들이 가장 많이 몰린 그룹의 중심(가중 평균 위치)을 찾는다.
   반경 8m 안에 가장 많은 유저가 있는 곳을 고르고, 동률이면 NPC에서 가까운 쪽을 고른다. */
function npcCakeCrowd(maxD) {
  const near = npcUsersNear(maxD || 35);
  if (!near.length) return null;
  const p = npc.root.position;
  let best = null;
  for (const u of near) {
    let cx = 0, cz = 0, cnt = 0, nearest = null, nd = Infinity;
    for (const v of near) {
      const dx = v.pos.x - u.pos.x, dz = v.pos.z - u.pos.z;
      if (dx * dx + dz * dz <= 64) {
        cx += v.pos.x; cz += v.pos.z; cnt++;
        const dv = Math.hypot(v.pos.x - p.x, v.pos.z - p.z);
        if (dv < nd) { nd = dv; nearest = v; }
      }
    }
    const score = cnt * 10000 - u.d;
    if (!best || score > best.score) {
      best = { score, cnt, x: cx / cnt, z: cz / cnt, user: nearest, nearestDist: nd };
    }
  }
  return best;
}
/* 꼭대기 안전 반경 — 별 토퍼(r<1.8m) 밖, 촛불 고리 안쪽(2·3단 위 cakeTiers[2].r * 0.65) */
function npcCakeTopSafeR() {
  const t = world.cakeTiers && world.cakeTiers[2];
  const r = t ? t.r * 0.65 : 4.3;
  return Math.max(3.5, Math.min(4.25, r - 0.1));
}
/* 꼭대기에서 사람들이 몰린 쪽을 바라보도록 시선(it npc.targetYaw/faceT) 설정 */
function npcCakeFaceCrowd(maxD) {
  const ci = npcCakeInfo();
  if (!ci || !npc.root) return null;
  const p = npc.root.position;
  const crowd = npcCakeCrowd(maxD || 35);
  if (crowd) {
    npc.targetYaw = Math.atan2(crowd.x - p.x, crowd.z - p.z);
    npc.faceT = Math.max(npc.faceT || 0, 2.4);
  } else {
    /* 사람이 없으면 계단으로 내려가는 정면(광장 쪽)을 바라본다 */
    npc.targetYaw = Math.atan2(ci.ux, ci.uz);
    npc.faceT = Math.max(npc.faceT || 0, 1.2);
  }
  return crowd;
}
/* 꼭대기 체류 중 매 프레임 — 사람들이 몰린 쪽으로 바라보고, 안전 반경 안에서 그쪽으로 살짝 이동 */
function npcCakeTopUpdate(dt) {
  if (!npcB.onCake || !npcB.cakeUp || npcB.phase === 'cake' || !npc.root) return;
  const ci = npcCakeInfo();
  if (!ci) return;
  const p = npc.root.position;
  const crowd = npcCakeFaceCrowd(35);
  npc.faceT = Math.max(npc.faceT || 0, 0.9);          // 체류하는 동안 계속 사람 쪽을 본다
  if (!crowd) return;
  const dx = crowd.x - ci.cx, dz = crowd.z - ci.cz;
  const dc = Math.hypot(dx, dz);
  if (dc < 0.5) return;
  const safeR = npcCakeTopSafeR();
  const tx = ci.cx + (dx / dc) * safeR;
  const tz = ci.cz + (dz / dc) * safeR;
  const k = 1 - Math.exp(-1.5 * dt);                  // 1~2초에 걸쳐 스르르 다가가는 느낌
  let nx = p.x + (tx - p.x) * k, nz = p.z + (tz - p.z) * k;
  /* 안전 반경(토퍼·촛불 고리 밖으로 안 나가게) 안으로 묶는다 */
  const rx = nx - ci.cx, rz = nz - ci.cz, rr = Math.hypot(rx, rz);
  const minR = 3.5, maxR = safeR;
  if (rr > maxR && rr > 0.001) { nx = ci.cx + (rx / rr) * maxR; nz = ci.cz + (rz / rr) * maxR; }
  else if (rr < minR && rr > 0.001) { nx = ci.cx + (rx / rr) * minR; nz = ci.cz + (rz / rr) * minR; }
  p.x = nx; p.z = nz;
}
/* 꼭대기에서 한가롭게 이어 갈 행동 — 서 있기·춤·손 흔들기·두리번 (모두 사람들 쪽을 바라봄) */
function npcCakeTopAct() {
  const r = Math.random();
  const kind = r < 0.30 ? 'cakeidle' : (r < 0.62 ? 'dance' : (r < 0.86 ? 'wave' : 'look'));
  npcActStart(kind);
  if (kind === 'dance') npcB.dur = 5.5 + Math.random() * 4.5;
  else if (kind === 'wave') npcB.dur = 2.6 + Math.random() * 1.4;
  else if (kind === 'look') npcB.dur = 3.5 + Math.random() * 3.0;
  else npcB.dur = 2.8 + Math.random() * 2.8;
  npcCakeFaceCrowd(35);
}

/* 계단 아래에 선 자리에서 꼭대기로 오르기 시작 */
function npcCakeBeginClimb() {
  const ci = npcCakeInfo();
  if (!ci || !npc.root) return false;
  const p = npc.root.position;
  const cur = world.cakeStairInfo(p.x, p.z);
  const a0 = Math.max(ci.rOut + 0.6, Math.min(ci.rOut + 4.6, cur.along));
  npcB.phase = 'cake';
  npcB.act = '';
  npcB.t = 0; npcB.dur = 0;
  npcB.seat = null; npcB.jump = null; npcB.throws = null;
  npcB.hasBuddy = false;
  npcB.onCake = true;
  npcB.cakeUp = true;
  npcB.cakeT = 0;
  npcB.cakeDur = NPC_CAKE_CLIMB_UP;
  npcB.cakeA0 = a0; npcB.cakeA1 = NPC_CAKE_TOP_ALONG;
  npcB.cakeP0 = Math.max(-ci.halfW * 0.55, Math.min(ci.halfW * 0.55, cur.perp));
  /* 별 토퍼(중심) 바로 뒤에 가리지 않게 계단 통로 안(촛불 없는 폭 ±3.15m)에서 옆으로 살짝 비킨다 */
  npcB.cakeP1 = (Math.random() < 0.5 ? -1 : 1) * (1.15 + Math.random() * 0.65);
  npc.yaw = Math.atan2(-ci.ux, -ci.uz); npc.targetYaw = npc.yaw; npc.faceT = 0;
  return true;
}
/* 꼭대기(또는 계단 중간)에서 계단 통로를 따라 안전하게 내려가기 시작 */
function npcCakeBeginDescend() {
  npcB.cakeStayUntil = 0;
  const ci = npcCakeInfo();
  if (!ci || !npc.root) { npcB.onCake = false; npcB.phase = 'think'; return false; }
  const p = npc.root.position;
  const cur = world.cakeStairInfo(p.x, p.z);
  const foot = npcCakeFoot();
  const fdx = foot ? foot.x - ci.cx : 0, fdz = foot ? foot.z - ci.cz : 0;
  const a1 = foot ? (fdx * ci.ux + fdz * ci.uz) : (ci.rOut + 1.6);
  const p1 = foot ? (-fdx * ci.uz + fdz * ci.ux) : 0;
  npcB.phase = 'cake';
  npcB.act = '';
  npcB.t = 0; npcB.dur = 0;
  npcB.seat = null; npcB.jump = null; npcB.throws = null;
  npcB.onCake = true;
  npcB.cakeUp = false;
  npcB.cakeT = 0;
  npcB.cakeDur = NPC_CAKE_CLIMB_DOWN;
  npcB.cakeA0 = cur.inZone ? cur.along : NPC_CAKE_TOP_ALONG;
  npcB.cakeA1 = a1;
  npcB.cakeP0 = cur.perp;
  npcB.cakeP1 = p1;
  npc.yaw = Math.atan2(ci.ux, ci.uz); npc.targetYaw = npc.yaw; npc.faceT = 0;
  return true;
}
/* 'cake' 페이즈 — 계단 통로 축을 따라 오르내리며 폴짝폴짝 */
function npcCakeStep(dt, t) {
  const ci = npcCakeInfo();
  const p = npc.root.position;
  if (!ci) { npcB.phase = 'think'; npcB.onCake = false; npcB.cakeStayUntil = 0; return; }
  npcB.cakeT += dt;
  const u = Math.max(0, Math.min(1, npcB.cakeT / Math.max(0.1, npcB.cakeDur)));
  const e = u * u * (3 - 2 * u);
  const a = npcB.cakeA0 + (npcB.cakeA1 - npcB.cakeA0) * e;
  const pp = (npcB.cakeP0 || 0) + ((npcB.cakeP1 || 0) - (npcB.cakeP0 || 0)) * e;
  const q = npcCakePt(ci, a, pp);
  p.x = q.x; p.z = q.z;
  const goingOut = npcB.cakeA1 > npcB.cakeA0;
  const yaw = goingOut ? Math.atan2(ci.ux, ci.uz) : Math.atan2(-ci.ux, -ci.uz);
  npcPose.kind = 'walk';
  npcPose.moving = true;
  npcPose.speed = 2.2;
  npcPose.yaw = yaw;
  npcPose.y = Math.abs(Math.sin(u * Math.PI * 5)) * 0.26;   // 계단을 폴짝폴짝
  npcPose.jumping = false;
  if (npcB.cakeT < npcB.cakeDur) return;
  if (npcB.cakeUp) {
    /* 꼭대기 도착 — 2026-12-20 윤승 님: "대부분의 시간을 꼭대기로" · 5~6분 머물며 구경 · 춤 · 인사 */
    npcB.onCake = true;
    npcB.cakeStayUntil = performance.now() + (300 + Math.random() * 60) * 1000;   // 5분~6분
    npcCakeTopAct();
  } else {
    /* 계단 아래 도착 — 다시 케이크 곁에서 논다. 12~22초 뒤 바로 다시 꼭대기로 */
    npcB.onCake = false;
    npcB.phase = 'think';
    npcB.act = '';
    npcB.cakeStayUntil = 0;
    npcB.cakeTopCd = 12 + Math.random() * 10;
  }
  npcPose.y = 0;
}
/* 생일 모드 — 케이크 곁에서만 노는 다음 행동 고르기 */
function npcChooseCakeNext() {
  const now = performance.now();
  const p = npc.root.position;
  const ci = npcCakeInfo();
  if (!ci) { npcPickWander(); return; }
  /* 꼭대기 체류 — 5~6분이 지나기 전에는 내려오지 않고 꼭대기에서 구경·춤·인사·서 있기를 이어 간다 */
  if (npcB.onCake) {
    if (npcB.cakeUp && now < (npcB.cakeStayUntil || 0)) { npcCakeTopAct(); return; }
    npcCakeBeginDescend();
    return;
  }
  /* 케이크 곁 밖이면(생일 모드가 막 켜졌을 때 등) 케이크 곁으로 돌아온다 */
  if (!npcInCakeZone(p.x, p.z)) {
    const spots = npcCakeSpots();
    const s = spots.length ? spots[Math.floor(Math.random() * spots.length)] : npcCakeFoot();
    if (s) { npcB.hasBuddy = false; npcTravelTo(s.x, s.z, NPC_RUN_SPEED, 'ground', 'ground'); return; }
  }
  /* 2026-12-20 윤승 님 — 쿨다운이 끝나면 확률 없이 바로 계단으로 향해 꼭대기로 올라간다 */
  if (npcB.cakeTopCd <= 0) {
    const foot = npcCakeFoot();
    if (foot) {
      npcB.cakeTopCd = 2.5;
      npcB.hasBuddy = false;
      npcTravelTo(foot.x, foot.z, NPC_TROT_SPEED, 'ground', 'cakeClimb');
      return;
    }
  }
  /* 케이크 아래에 내려왔을 때 — 사람들이 몰려 있는 쪽(npcUsersNear(18))으로 다가가 인사 */
  const crowd = npcCakeCrowd(18);
  const cUser = crowd && crowd.user && npcInCakeZone(crowd.user.pos.x, crowd.user.pos.z) ? crowd.user : null;
  if (cUser && npcB.socialCd <= 0 && Math.random() < 0.75) {
    const u = cUser;
    const d = npcDist(p, u.pos);
    const a = Math.atan2(p.x - u.pos.x, p.z - u.pos.z) + (Math.random() - 0.5) * 0.55;
    const r = d > 4.2 ? (2.7 + Math.random() * 1.0) : 2.9;
    let q = { x: u.pos.x + Math.sin(a) * r, z: u.pos.z + Math.cos(a) * r };
    if (!npcInCakeZone(q.x, q.z) || !npcPointFree(q.x, q.z, NPC_RADIUS)) {
      const spots = npcCakeSpots();
      q = spots.length ? spots.reduce((best, s) => (npcDist(s, u.pos) < npcDist(best, u.pos) ? s : best), spots[0]) : null;
    }
    if (q && npcDist(p, q) > 1.2) {
      npcB.socialCd = 5000 + Math.random() * 4000;
      npcTravelTo(q.x, q.z, NPC_WALK_SPEED, 'ground', 'cakeGreet');
      return;
    }
  }
  /* 케이크 둘레를 한가롭게 맴돌기 · 구경 · 춤 */
  const r = Math.random();
  if (r < 0.38) {
    const spots = npcCakeSpots();
    if (spots.length) {
      let best = spots[Math.floor(Math.random() * spots.length)];
      for (let i = 0; i < 3; i++) {
        const s = spots[Math.floor(Math.random() * spots.length)];
        if (npcDist(p, s) < npcDist(p, best)) best = s;
      }
      if (npcDist(p, best) > 0.8) {
        npcTravelTo(best.x, best.z, NPC_WALK_SPEED, 'ground', 'ground');
        return;
      }
    }
  }
  if (r < 0.70) npcActStart('look');
  else if (r < 0.90) npcActStart('dance');
  else npcActStart('duck');
}

/* 구경·춤·눈오리를 할 수 있는 빈 눈밭 자리 */
function npcGroundSpots() {
  const out = [];
  const push = (x, z) => { if (Number.isFinite(x) && Number.isFinite(z)) out.push({ x, z }); };
  push(NPC_HOME_X + 3.0, NPC_HOME_Z + 1.2);        // 광장 입구
  push(2.6, 2.4);                                  // 트리 앞
  push(9.8, 3.6);                                  // 광장 동쪽
  push(-6.8, 12.5);                                // 트리 뒤편 눈밭
  if (world.tree && world.tree.pos) {
    push(world.tree.pos.x + 6.6, world.tree.pos.z + 4.8);
    push(world.tree.pos.x - 6.4, world.tree.pos.z + 5.2);
  }
  if (world.campFirePos) push(world.campFirePos.x - 4.8, world.campFirePos.z - 4.6);
  if (world.duckArenaPos && !world.duckArenaHidden) push(world.duckArenaPos.x - 5.8, world.duckArenaPos.z - 3.6);
  if (world.arena && world.arena.pos) push(world.arena.pos.x + 5.2, world.arena.pos.z + 4.4);
  if (world.voteBoard && world.voteBoard.pos) push(world.voteBoard.pos.x - 3.6, world.voteBoard.pos.z - 3.2);
  if (world.cabinDoorPos) push(world.cabinDoorPos.x + 2.8, world.cabinDoorPos.z + 2.8);
  if (world.tiktokBoard && world.tiktokBoard.pos) push(world.tiktokBoard.pos.x - 3.4, world.tiktokBoard.pos.z + 5.6);
  return out.length ? out : [{ x: NPC_HOME_X, z: NPC_HOME_Z }];
}

function npcSeatBusy(x, z) {
  if (!state.inCabin && Math.hypot(player.pos.x - x, player.pos.z - z) < 1.2) return true;
  for (const a of others.values()) {
    if (a && a.root && !a.inCabin && Math.hypot(a.root.position.x - x, a.root.position.z - z) < 1.2) return true;
  }
  return false;
}

/* 앉을 자리 — 모닥불 통나무 / 전광판 소파 (가까운 자리를 먼저 고른다) */
function npcPickSeat(kind, maxD) {
  const p = npc.root.position;
  if (kind === 'stool') {
    const list = (world.campStools || []).filter((s) => s && s.pos && !npcSeatBusy(s.pos.x, s.pos.z));
    if (!list.length) return null;
    let pool = list;
    if (maxD) {
      const close = list.filter((s) => npcDist(p, s.pos) <= maxD);
      if (close.length) pool = close;
      else pool = [list.reduce((a, b) => (npcDist(p, a.pos) < npcDist(p, b.pos) ? a : b))];
    }
    const s = pool[Math.floor(Math.random() * pool.length)];
    const cf = world.campFirePos || { x: s.pos.x, z: s.pos.z - 1 };
    let ox = s.pos.x - cf.x, oz = s.pos.z - cf.z;
    const d = Math.hypot(ox, oz) || 1;
    ox /= d; oz /= d;
    return {
      x: s.pos.x, z: s.pos.z, lift: 0.52, yaw: s.yaw,
      ax: s.pos.x + ox * 1.2, az: s.pos.z + oz * 1.2,
    };
  }
  const seats = (world.sofaSeats || []).filter((s) => s && s.pos && !s.concert && !npcSeatBusy(s.pos.x, s.pos.z));
  if (!seats.length) return null;
  let pool = seats;
  if (maxD) {
    const close = seats.filter((s) => npcDist(p, s.pos) <= maxD);
    if (close.length) pool = close;
    else pool = [seats.reduce((a, b) => (npcDist(p, a.pos) < npcDist(p, b.pos) ? a : b))];
  }
  const s = pool[Math.floor(Math.random() * pool.length)];
  const sitY = s.sitY != null ? s.sitY : s.pos.y + 0.6;
  return {
    x: s.pos.x, z: s.pos.z, yaw: s.yaw,
    lift: Math.max(0.2, sitY - groundHeight(s.pos.x, s.pos.z)),
    ax: s.pos.x + Math.sin(s.yaw) * 1.2, az: s.pos.z + Math.cos(s.yaw) * 1.2,
  };
}

/* ⛸️ 장한음 스케이트 코스 — 북쪽 빙판 타원 한 바퀴(loop) + 외곽 순환 코스(loop) */
function npcSkatePaths() {
  const sk = world.skate;
  if (!sk || !sk.visible || !sk.visible()) return [];
  if (npcSkate._paths && npcSkate._pathsFor === sk) return npcSkate._paths;
  const paths = [];
  /* 1) 북쪽 타원 빙판 안쪽 라인을 따라 한 바퀴 */
  const oval = [];
  const N = 52;
  for (let i = 0; i < N; i++) {
    const a = (i / N) * Math.PI * 2;
    oval.push([sk.cx + Math.cos(a) * sk.rx * 0.74, sk.cz + Math.sin(a) * sk.rz * 0.74]);
  }
  paths.push({ name: 'oval', pts: oval });
  /* 2) 외곽 순환 코스 — 썰매 언덕(SK_HILL) → 서쪽 외곽 순환길(SK_WEST) → 빙판 가로지르기 → 메인 얼음길(SK_MAIN) */
  const R = sk.routes || [];
  const main = R[0] || [], hill = R[2] || [], west = R[3] || [];
  if (hill.length > 4 && west.length > 4 && main.length > 4) {
    const outer = [];
    for (const p of hill) outer.push([p[0], p[1]]);
    for (let i = west.length - 1; i >= 0; i--) outer.push([west[i][0], west[i][1]]);
    const a = outer[outer.length - 1], b = main[0];
    for (let i = 1; i < 8; i++) {
      const u = i / 8;
      outer.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]);
    }
    for (const p of main) outer.push([p[0], p[1]]);
    paths.push({ name: 'outer', pts: outer });
  }
  npcSkate._pathsFor = sk;
  npcSkate._paths = paths;
  return paths;
}
function npcSkateNearestEntry(px, pz) {
  const paths = npcSkatePaths();
  let best = null;
  for (const path of paths) {
    for (let i = 0; i < path.pts.length; i++) {
      const q = path.pts[i];
      const d = Math.hypot(q[0] - px, q[1] - pz);
      if (!best || d < best.d) best = { d, x: q[0], z: q[1], name: path.name };
    }
  }
  return best;
}
function npcSkateStart() {
  const paths = npcSkatePaths();
  if (!paths.length || !npc.root) { npcB.phase = 'think'; return false; }
  const p = npc.root.position;
  /* 타원 빙판(60%) · 외곽 순환 코스(40%) — 지금 자리에서 가까운 지점부터 돈다 */
  const path = (Math.random() < 0.6 || !paths[1]) ? paths[0] : paths[1];
  const pts = path.pts;
  let j = 0, bd = 1e9;
  for (let i = 0; i < pts.length; i++) {
    const d = Math.hypot(pts[i][0] - p.x, pts[i][1] - p.z);
    if (d < bd) { bd = d; j = i; }
  }
  const dir = (path.name === 'oval' && Math.random() < 0.5) ? -1 : 1;
  const ordered = [];
  for (let k = 0; k < pts.length; k++) {
    const idx = ((j + dir * k) % pts.length + pts.length) % pts.length;
    ordered.push(pts[idx]);
  }
  /* 첫 지점에 거의 서 있으니 바로 다음 지점부터 향한다 */
  npcSkate.on = true;
  try { syncSantaCapeFor(npc.deer); } catch (e) {}
  npcSkate.path = ordered;
  npcSkate.i = 1;
  npcSkate.total = ordered.length;
  npcSkate.spd = 3.2;
  npcSkate.lean = 0;
  npcSkate.t = 0;
  npcSkate.stuckT = 0;
  npcSkate.fxT = 0;
  const nxt = ordered[1 % ordered.length];
  npc.yaw = Math.atan2(nxt[0] - p.x, nxt[1] - p.z);
  npc.targetYaw = npc.yaw;
  npc.faceT = 0;
  try { buildSkateBlades(npc.deer, npcSkate.store); } catch (e) {}
  for (const b of npcSkate.store.blades) b.visible = true;
  npcB.phase = 'skate';
  npcB.act = 'skate';
  npcB.t = 0; npcB.dur = 1e4;
  npcSkate.cool = 0;
  try { burst(new THREE.Vector3(p.x, p.y + 0.1, p.z), 5, 1.2, 0.8); } catch (e) {}
  return true;
}
function npcSkateStop(reason) {
  if (!npcSkate.on) return;
  npcSkate.on = false;
  try { syncSantaCapeFor(npc.deer); } catch (e) {}
  npcSkate.path = null;
  for (const b of npcSkate.store.blades) b.visible = false;
  if (npc.deer && npc.deer.rig) { npc.deer.rig.rotation.z = 0; npc.deer.rig.rotation.x = 0; }
  npcPose.kind = 'idle'; npcPose.moving = false; npcPose.speed = 0; npcPose.lean = 0;
  if (npcB.phase === 'skate' || npcB.act === 'skate') { npcB.phase = 'think'; npcB.act = ''; npcB.t = 0; npcB.dur = 0; }
  npcSkate.cool = 20000 + Math.random() * 16000;
  if (reason === 'done' && npc.root) {
    /* 한 바퀴 마쳤으면 광장으로 천천히 돌아간다 (생일 모드에선 케이크 곁으로) */
    const spots = npcCakeMode() ? npcCakeSpots() : npcGroundSpots();
    const s = spots.length ? spots[Math.floor(Math.random() * spots.length)] : { x: NPC_HOME_X, z: NPC_HOME_Z };
    npcTravelTo(s.x, s.z, NPC_TROT_SPEED, 'ground', 'ground');
  }
}
/* 매 프레임 — 경로를 따라 부드럽게 활주(가속·커브 기울기·빙판 밖으로 안 나가기) */
function npcSkateStep(dt, t) {
  const path = npcSkate.path;
  if (!path || !path.length || !npc.root) { npcSkateStop('abort'); return; }
  const p = npc.root.position;
  const sk = world.skate;
  npcSkate.t += dt;
  npcSkate.spd = Math.min(7.4, npcSkate.spd + 3.2 * dt);
  let wp = path[npcSkate.i % path.length];
  let d = Math.hypot(wp[0] - p.x, wp[1] - p.z);
  let guard = 0;
  while (d < 1.8 && guard < 3) {
    npcSkate.i++;
    if (npcSkate.i >= npcSkate.total) { npcSkateStop('done'); return; }
    wp = path[npcSkate.i % path.length];
    d = Math.hypot(wp[0] - p.x, wp[1] - p.z);
    guard++;
  }
  const wantYaw = Math.atan2(wp[0] - p.x, wp[1] - p.z);
  const prevYaw = npc.yaw;
  npc.yaw = angleLerp(npc.yaw, wantYaw, 1 - Math.exp(-4.8 * dt));
  const yawRate = angDiff(prevYaw, npc.yaw) / Math.max(dt, 1e-3);
  npcSkate.lean = lerp(npcSkate.lean, clamp(yawRate / 3.2, -1, 1), 1 - Math.exp(-8 * dt));
  const step = npcSkate.spd * dt;
  let nx = p.x + Math.sin(npc.yaw) * step;
  let nz = p.z + Math.cos(npc.yaw) * step;
  if (sk && sk.iceAt && !sk.iceAt(nx, nz)) {
    /* 길 밖(눈)으로 미끄러져 나가지 않게 — 조금만 움직여 본다 */
    nx = p.x + Math.sin(npc.yaw) * step * 0.3;
    nz = p.z + Math.cos(npc.yaw) * step * 0.3;
    if (!sk.iceAt(nx, nz)) { nx = p.x; nz = p.z; }
  }
  const moved = Math.hypot(nx - p.x, nz - p.z);
  p.x = nx; p.z = nz;
  if (moved < step * 0.35) npcSkate.stuckT += dt; else npcSkate.stuckT = Math.max(0, npcSkate.stuckT - dt * 2);
  if (npcSkate.stuckT > 1.6) { npcSkateStop('abort'); return; }
  npc.targetYaw = npc.yaw;
  npc.faceT = 0;
  npc.moving = true;
  npc.speed = npcSkate.spd;
  npcPose.kind = 'skate';
  npcPose.yaw = npc.yaw;
  npcPose.moving = true;
  npcPose.speed = npcSkate.spd;
  npcPose.lean = npcSkate.lean;
  npcPose.y = 0.06;                 // 얼음 표면 높이
  /* 활주 눈가루 */
  npcSkate.fxT -= dt;
  if (npcSkate.fxT <= 0 && npcSkate.spd > 3.4) {
    npcSkate.fxT = 0.09;
    const bp = new THREE.Vector3(p.x, p.y + 0.06, p.z);
    burst(bp, 1, 0.9, 0.5);
  }
  if (npcSkate.t > 75) npcSkateStop('done');
}

function npcTravelTo(x, z, speed, kind, act) {
  if (!Number.isFinite(x) || !Number.isFinite(z)) { npcB.phase = 'think'; return; }
  npc.greetOn = false;          // 인사 끝 — 이제 갈 길을 간다
  npcB.phase = 'travel';
  npcB.tx = x; npcB.tz = z;
  npcB.speed = speed || NPC_WALK_SPEED;
  npcB.travelKind = kind || '';
  npcB.act = act || '';
  npcB.travelT = 0;
  npcB.path = null; npcB.pathI = 0; npcB.pathLen = 0;   // 새 목적지 — 길을 다시 찾는다
  npc.avoidSide = 0; npc.avoidT = 0; npc.stuckT = 0;   // 새 목적지 — 비켜 걷기 상태를 물려받지 않는다
  const d = Math.hypot(x - npc.root.position.x, z - npc.root.position.z);
  npcB.travelMax = d / Math.max(0.6, npcB.speed) + 6;
}


/* ============================================ 📺 야외 전광판 소파 응원 (2026-12-23 pm5)
   윤승 님 — "전광판 소파에 사람들있으면 / 장힌음엔피씨가 옆에앉아서 / 응원봉흔들게해줘" (IMG_6399)
   · 야외 전광판 앞 관람 소파(world.sofaSeats · 4줄)에 나(state.outSofa) 또는 다른 밤비(act==='sit')가
     앉아 있고 빈자리가 있으면 → 장한음이 사람 옆의 가장 가까운 빈자리에 나란히 앉아
     응원봉을 살랑살랑 흔든다(animateDeer stickShake).
   · 모두 일어나면 자연스럽게 일어나(0.5초) 원래 동선으로 복귀하고 응원봉을 내린다.
   · 소파에 아무도 없으면 아무 것도 하지 않는다 — 기존 랜덤 AI·인사·선물 반응 그대로. */
const npcTvCheer = { on: false, seatIdx: -1, traveling: false, idx: 0, colorT: 0, bestD: 1e9, noProg: 0, coolT: 0, repathT: 0 };

function npcTvCheerOccupiedSeats() {
  const seats = world.sofaSeats || [];
  const occ = new Set();
  if (!state.inCabin && state.outSofa != null && seats[state.outSofa] && !seats[state.outSofa].concert) occ.add(state.outSofa);
  for (const a of others.values()) {
    if (!a || !a.root || a.inCabin) continue;
    if (a.act !== 'sit') continue;
    let bi = -1, bd = 1.0;
    for (let i = 0; i < seats.length; i++) {
      const s = seats[i];
      if (!s || s.concert) continue;
      const d = Math.hypot(a.root.position.x - s.pos.x, a.root.position.z - s.pos.z);
      if (d < bd) { bd = d; bi = i; }
    }
    if (bi >= 0) occ.add(bi);
  }
  return occ;
}

/* 사람들 옆 — 사람이 앉은 자리와 가장 가까운 '빈' 좌석 (같은 소파 줄이 먼저) */
function npcTvCheerPickSeat(occ) {
  const seats = world.sofaSeats || [];
  const np = npc.root ? npc.root.position : null;
  let best = -1, bd = 1e9;
  for (let i = 0; i < seats.length; i++) {
    const s = seats[i];
    if (!s || s.concert) continue;
    if (occ.has(i)) continue;
    if (i === npcTvCheer.seatIdx) continue;
    if (npcSeatBusy(s.pos.x, s.pos.z)) continue;
    let dmin = 1e9;
    for (const oi of occ) {
      const o = seats[oi];
      if (!o) continue;
      const d = Math.hypot(s.pos.x - o.pos.x, s.pos.z - o.pos.z);
      if (d < dmin) dmin = d;
    }
    /* 사람 옆 자리 우선 + (비슷하면) NPC 가 지금 서 있는 곳에 더 가까운 자리 */
    const dn = np ? Math.hypot(s.pos.x - np.x, s.pos.z - np.z) : 0;
    const score = dmin + dn * 0.18;
    if (score < bd) { bd = score; best = i; }
  }
  return best;
}

/* 이미 소파 아무 자리에나 앉아 있는 NPC — 사람들이 그 소파 줄에 앉으면 그 자리에서 바로 응원 시작 */
function npcTvCheerAdoptCurrentSeat(occ) {
  if (!(npcB.phase === 'act' && npcB.act === 'sit' && npcB.seat)) return false;
  const seats = world.sofaSeats || [];
  let ci = -1;
  for (let i = 0; i < seats.length; i++) {
    const s = seats[i];
    if (!s || s.concert) continue;
    if (Math.hypot(s.pos.x - npcB.seat.x, s.pos.z - npcB.seat.z) < 0.3) { ci = i; break; }
  }
  if (ci < 0 || occ.has(ci)) return false;
  const cs = seats[ci];
  for (const oi of occ) {
    const o = seats[oi];
    if (!o || o.sofa !== cs.sofa) continue;
    /* 같은 소파 줄에 사람이 앉아 있다 — 지금 자리에서 응원봉을 들고 흔들기 시작 */
    npcTvCheer.seatIdx = ci;
    npcTvCheer.on = true;
    npcTvCheer.traveling = false;
    npcTvCheer.colorT = 0;
    npcB.seat.cheer = true;
    npcTvCheerLight(true);
    return true;
  }
  return false;
}

function npcTvCheerSeatObj(s) {
  const sitY = s.sitY != null ? s.sitY : s.pos.y + 0.6;
  return {
    x: s.pos.x, z: s.pos.z, yaw: s.yaw,
    lift: Math.max(0.2, sitY - groundHeight(s.pos.x, s.pos.z)),
    ax: s.pos.x + Math.sin(s.yaw) * 1.25, az: s.pos.z + Math.cos(s.yaw) * 1.25,
    cheer: true,
  };
}

function npcTvCheerLight(on) {
  try {
    if (on) {
      setPetLightstick(npc.deer, true);
      placeLightstick(npc.deer, 'R');
      lightstickSetIdx(npc.deer, npcTvCheer.idx);
    } else if (!LIGHT.on) {
      setPetLightstick(npc.deer, false);
    }
  } catch (e) {}
}

function npcTvCheerGo(seats, idx) {
  npcTvCheer.seatIdx = idx;
  npcTvCheer.on = true;
  npcTvCheer.traveling = true;
  npcTvCheer.colorT = 0;
  npcTvCheer.bestD = 1e9; npcTvCheer.noProg = 0; npcTvCheer.repathT = 0;
  npcTvCheerLight(true);
  const seat = npcTvCheerSeatObj(seats[idx]);
  npcB.seat = seat;
  npcB.jump = null; npcB.throws = null; npcB.hasBuddy = false;
  npcB.tx = seat.ax; npcB.tz = seat.az; npcB.speed = NPC_TROT_SPEED;
  npcB.travelKind = 'tvcheer'; npcB.act = 'tvcheer';
  npcB.travelT = 0; npcB.path = null; npcB.pathI = 0; npcB.pathLen = 0; npcB.travelMax = 40;
  npcB.phase = 'travel';
  npc.greetOn = false;
  npc.avoidSide = 0; npc.avoidT = 0; npc.stuckT = 0;
  if (npcSkate.on) npcSkateStop('abort');
}

function npcTvCheerEnd(immediate) {
  if (!npcTvCheer.on) return;
  npcTvCheer.on = false;
  const seated = npcB.phase === 'act' && npcB.act === 'sit' && npcB.seat && npcB.seat.cheer;
  if (seated) {
    npcB.dur = Math.min(npcB.dur, npcB.t + 0.5);       // 스르륵 일어나기
  } else if (npcB.phase === 'travel' && npcB.act === 'tvcheer') {
    npcB.phase = 'think'; npcB.act = ''; npcB.path = null; npcB.pathI = 0; npc.stuckT = 0;
  }
  npcTvCheer.traveling = false;
  npcTvCheer.seatIdx = -1;
  npcTvCheer.bestD = 1e9; npcTvCheer.noProg = 0;
  if (!LIGHT.on) { try { setPetLightstick(npc.deer, false); } catch (e) {} }
}

/* 매 프레임 — true 를 돌려주면 이번 프레임 NPC 는 '소파 응원'만 한다 */
function npcTvSofaCheerTick(dt, t) {
  if (!npc.root || state.inCabin || npcB.onCake || npcB.phase === 'cake' || npcRide.on) {
    if (npcTvCheer.on) npcTvCheerEnd(true);
    return false;
  }
  if (npcTvCheer.coolT > 0) npcTvCheer.coolT = Math.max(0, npcTvCheer.coolT - dt);
  const seats = world.sofaSeats || [];
  const occ = npcTvCheerOccupiedSeats();
  if (!occ.size) { if (npcTvCheer.on) npcTvCheerEnd(false); return false; }

  /* 지금 앉아 있는/가려던 자리가 사람에게 뺏겼으면 다른 빈자리로 */
  if (npcTvCheer.on && (npcTvCheer.seatIdx < 0 || !seats[npcTvCheer.seatIdx] || seats[npcTvCheer.seatIdx].concert || occ.has(npcTvCheer.seatIdx))) {
    const alt = npcTvCheerPickSeat(occ);
    if (alt < 0) { npcTvCheerEnd(false); return false; }
    npcTvCheerGo(seats, alt);
  } else if (!npcTvCheer.on) {
    if (npcTvCheerAdoptCurrentSeat(occ)) {
      /* 이미 소파에 앉아 있었다 — 그 자리에서 바로 응원 */
    } else if (npcTvCheer.coolT > 0) {
      return false;      // 막혀서 그만둔 직후엔 잠시 쉬었다 다시
    } else {
      const first = npcTvCheerPickSeat(occ);
      if (first < 0) return false;
      npcTvCheerGo(seats, first);
    }
  }

  /* 가는 중 */
  if (npcB.phase === 'travel' && npcB.act === 'tvcheer') {
    npcTvCheer.traveling = true;
    const p = npc.root.position;
    const seat = npcB.seat;
    if (!seat) { npcTvCheerEnd(true); return false; }
    npcB.travelT += dt;
    /* 길찾기 — 경로가 비어 있으면(첫 호출이 null 이었거나 지나간 뒤) 0.6초마다 다시 찾아본다 */
    if (!npcB.path || !npcB.path.length) {
      npcB.path = npcNavPath(p.x, p.z, npcB.tx, npcB.tz) || [];
      npcB.pathI = 0;
    }
    while (npcB.pathI < npcB.path.length - 1 && Math.hypot(npcB.path[npcB.pathI].x - p.x, npcB.path[npcB.pathI].z - p.z) < 0.55) npcB.pathI++;
    const wp = (npcB.pathI < npcB.path.length) ? npcB.path[npcB.pathI] : { x: npcB.tx, z: npcB.tz };
    npcWalkTo(wp.x, wp.z, dt, npcB.speed, 0);
    npcPose.kind = 'walk';
    npcPose.moving = npc.moving;
    npcPose.speed = npc.speed;
    npcPose.yaw = npc.targetYaw;
    const dTot = Math.hypot(npcB.tx - p.x, npcB.tz - p.z);
    /* 진행 감시 — 눈사람·오리 떼 같은 동적 장애물에 막혀 제자리를 맴돌면(이동 거리는 있지만 목표에 가까워지지 않음)
       경로를 다시 찾고, 그래도 안 되면 잠시 포기했다가 나중에 다시 시도한다 */
    if (dTot < npcTvCheer.bestD - 0.25) { npcTvCheer.bestD = dTot; npcTvCheer.noProg = 0; npcTvCheer.repathT = 0; }
    else npcTvCheer.noProg += dt;
    if (npcTvCheer.noProg > 1.6 && npcTvCheer.repathT < 2 && npcTvCheer.repathT >= 0) {
      npcTvCheer.repathT += dt;
      if (npcTvCheer.repathT > 0.6) { npcB.path = null; npcB.pathI = 0; }   // 다시 길찾기
    }
    if (dTot < 0.6 || (npc.stuckT > 2.6 && dTot < 4.0) || (npcTvCheer.noProg > 1.5 && dTot < 2.2)) {
      npcTvCheer.traveling = false;
      npcB.sitFrom = { x: p.x, z: p.z };
      npc.targetYaw = seat.yaw; npc.faceT = 0;
      npcActStart('sit');
      npcB.seat = seat;
      npcB.dur = npcB.t + 60;
    } else if (npcTvCheer.noProg > 5.0 || npc.stuckT > 4.0) {
      /* 너무 오래 못 가면 이번 응원은 접는다 (잠깐 뒤 지금 위치에서 다시 시도) */
      npcTvCheerEnd(true);
      npcTvCheer.coolT = 3;
      return false;
    }
    return true;
  }

  /* 착석 중 — 계속 앉아서 응원봉을 살랑살랑 */
  if (npcB.phase === 'act' && npcB.act === 'sit' && npcB.seat && npcB.seat.cheer) {
    npcB.t += dt;
    npcRunAct(dt, t);
    npcB.dur = npcB.t + 60;      // 사람들이 앉아 있는 동안 계속
    npcTvCheer.colorT += dt;
    if (npcTvCheer.colorT > 2.2) {
      npcTvCheer.colorT = 0;
      npcTvCheer.idx = (npcTvCheer.idx + 1) % LS_COLORS.length;
      try { lightstickSetIdx(npc.deer, npcTvCheer.idx); } catch (e) {}
    }
    return true;
  }
  /* sit 이 막 끝났으면 다음 틱에 다시 보낸다 */
  if (npcB.phase === 'think' || (npcB.phase === 'act' && npcB.act !== 'sit')) {
    npcTvCheer.traveling = false;
    npcTvCheer.on = false;
    return false;
  }
  return false;
}

/* ============================================ 장한음 길찾기 (2026-12-19)
   윤승 님 — "한음이 움직임에 렉걸려" · "약간 버벅여 1번" — 소파 4줄·전광판·모닥불 스툴 같은
   큰 장애물은 그저 방향을 꺾어 직진하는 것만으로는 돌아가지 못해서, 장한음이 장애물 앞에서
   오래 서성였다. 그래서 콜라이더를 0.5m 격자로 구워 두고, 곧장 가는 길이 막혔을 때만
   격자 위 A* 로 돌아가는 길을 찾는다 (지름길로 당기며 — string pulling).
   ★ 격자는 정적 콜라이더 전용 — 눈사람·다른 사람은 기존의 비켜 걷기(npcWalkTo)가 맡는다. */
/* 🎂 2026-12-20 — 격자 오른쪽 끝을 케이크(64,-37)·콘서트장 구역까지 늘렸다(46→90).
   전에는 케이크가 격자 밖이라 생일 모드에서 케이크로 건너오는 길을 A* 로 찾지 못했다. */
const NPC_NAV = { cell: 0.5, x0: -40, z0: -70, w: 260, h: 264, blocked: null, ver: -1 };

function npcNavGrid() {
  const cols = world.colliders || [];
  const ver = cols.length;
  if (NPC_NAV.blocked && NPC_NAV.ver === ver) return NPC_NAV.blocked;
  const { cell, x0, z0, w, h } = NPC_NAV;
  const g = new Uint8Array(w * h);
  const rad = NPC_RADIUS + 0.04;
  for (let i = 0; i < cols.length; i++) {
    const c = cols[i];
    if (c.type === 'circle') {
      const r = c.r + rad;
      const ix0 = Math.max(0, Math.floor((c.x - r - x0) / cell)), ix1 = Math.min(w - 1, Math.floor((c.x + r - x0) / cell));
      const iz0 = Math.max(0, Math.floor((c.z - r - z0) / cell)), iz1 = Math.min(h - 1, Math.floor((c.z + r - z0) / cell));
      for (let iz = iz0; iz <= iz1; iz++) {
        const dz = z0 + (iz + 0.5) * cell - c.z;
        for (let ix = ix0; ix <= ix1; ix++) {
          const dx = x0 + (ix + 0.5) * cell - c.x;
          if (dx * dx + dz * dz < r * r) g[iz * w + ix] = 1;
        }
      }
    } else if (c.type === 'box') {
      const cosR = Math.cos(c.rot), sinR = Math.sin(c.rot);
      const ex = Math.abs(c.hw * cosR) + Math.abs(c.hd * sinR) + rad;
      const ez = Math.abs(c.hw * sinR) + Math.abs(c.hd * cosR) + rad;
      const ix0 = Math.max(0, Math.floor((c.x - ex - x0) / cell)), ix1 = Math.min(w - 1, Math.floor((c.x + ex - x0) / cell));
      const iz0 = Math.max(0, Math.floor((c.z - ez - z0) / cell)), iz1 = Math.min(h - 1, Math.floor((c.z + ez - z0) / cell));
      for (let iz = iz0; iz <= iz1; iz++) {
        const pz = z0 + (iz + 0.5) * cell - c.z;
        for (let ix = ix0; ix <= ix1; ix++) {
          const px = x0 + (ix + 0.5) * cell - c.x;
          const lx = px * cosR - pz * sinR, lz = px * sinR + pz * cosR;
          const ex2 = lx - clamp(lx, -c.hw, c.hw), ez2 = lz - clamp(lz, -c.hd, c.hd);
          if (ex2 * ex2 + ez2 * ez2 < rad * rad) g[iz * w + ix] = 1;
        }
      }
    }
  }
  NPC_NAV.blocked = g;
  NPC_NAV.ver = ver;
  return g;
}

function npcNavCellIdx(x, z) {
  const { cell, x0, z0, w, h } = NPC_NAV;
  const ix = Math.floor((x - x0) / cell), iz = Math.floor((z - z0) / cell);
  if (ix < 0 || iz < 0 || ix >= w || iz >= h) return -1;
  return iz * w + ix;
}

/* 목표 칸이 벽에 걸려 있으면 근처 빈 칸으로 (가장 가까운 것) */
function npcNavNearestFree(g, i) {
  if (i < 0) return -1;
  if (!g[i]) return i;
  const { w, h } = NPC_NAV;
  const ix0 = i % w, iz0 = (i - ix0) / w;
  for (let r = 1; r <= 6; r++) {
    let best = -1, bd = 1e9;
    for (let dz = -r; dz <= r; dz++) {
      for (let dx = -r; dx <= r; dx++) {
        if (Math.max(Math.abs(dx), Math.abs(dz)) !== r) continue;
        const x = ix0 + dx, z = iz0 + dz;
        if (x < 0 || z < 0 || x >= w || z >= h) continue;
        if (g[z * w + x]) continue;
        const d = dx * dx + dz * dz;
        if (d < bd) { bd = d; best = z * w + x; }
      }
    }
    if (best >= 0) return best;
  }
  return -1;
}

/* 두 점을 이은 선분이 막힌 칸을 지나지 않는지 (칸 중심 샘플링) */
function npcNavLineClear(x1, z1, x2, z2) {
  const g = NPC_NAV.blocked;
  if (!g) return false;
  const { cell, x0, z0, w, h } = NPC_NAV;
  const dx = x2 - x1, dz = z2 - z1;
  const L = Math.hypot(dx, dz);
  const n = Math.max(1, Math.ceil(L / (cell * 0.5)));
  for (let i = 1; i <= n; i++) {
    const t = i / n;
    const ix = Math.floor((x1 + dx * t - x0) / cell), iz = Math.floor((z1 + dz * t - z0) / cell);
    if (ix < 0 || iz < 0 || ix >= w || iz >= h) return false;
    if (g[iz * w + ix]) return false;
  }
  return true;
}

/* 출발지 → 목표지 경유점 배열. 곧장 갈 수 있으면 목표점 하나만. 길이 없으면 null */
function npcNavPath(sx, sz, gx, gz) {
  const g = npcNavGrid();
  const { cell, x0, z0, w, h } = NPC_NAV;
  const sIdx0 = npcNavCellIdx(sx, sz), gIdx0 = npcNavCellIdx(gx, gz);
  if (sIdx0 < 0 || gIdx0 < 0) return null;              // 격자 밖 — 기존 직선 주행으로
  if (npcNavLineClear(sx, sz, gx, gz)) return [{ x: gx, z: gz }];
  const si = npcNavNearestFree(g, sIdx0), gi = npcNavNearestFree(g, gIdx0);
  if (si < 0 || gi < 0) return null;
  if (si === gi) return [{ x: gx, z: gz }];
  const N = w * h;
  const gix = gi % w, giz = (gi - gix) / w;
  const gs = new Float32Array(N).fill(1e9);
  const came = new Int32Array(N).fill(-1);
  const closed = new Uint8Array(N);
  const heap = [];
  const hOf = (idx) => {
    const ix = idx % w, iz = (idx - ix) / w;
    const dx = Math.abs(ix - gix), dz = Math.abs(iz - giz);
    return (dx + dz) + (Math.SQRT2 - 2) * Math.min(dx, dz);
  };
  const fOf = (idx) => gs[idx] + hOf(idx);
  const push = (idx) => {
    heap.push(idx);
    let i = heap.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (fOf(heap[p]) <= fOf(idx)) break;
      heap[i] = heap[p]; heap[p] = idx; i = p;
    }
  };
  const pop = () => {
    const top = heap[0];
    const last = heap.pop();
    if (heap.length) {
      heap[0] = last;
      let i = 0;
      for (;;) {
        const l = i * 2 + 1, r = l + 1;
        let m = i;
        if (l < heap.length && fOf(heap[l]) < fOf(heap[m])) m = l;
        if (r < heap.length && fOf(heap[r]) < fOf(heap[m])) m = r;
        if (m === i) break;
        const t = heap[i]; heap[i] = heap[m]; heap[m] = t; i = m;
      }
    }
    return top;
  };
  gs[si] = 0; push(si);
  let found = false, iter = 0;
  while (heap.length && iter++ < 6000) {
    const cur = pop();
    if (closed[cur]) continue;
    closed[cur] = 1;
    if (cur === gi) { found = true; break; }
    const cx = cur % w, cz = (cur - cx) / w;
    for (let dz = -1; dz <= 1; dz++) {
      for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dz) continue;
        const nx = cx + dx, nz = cz + dz;
        if (nx < 0 || nz < 0 || nx >= w || nz >= h) continue;
        const ni = nz * w + nx;
        if (closed[ni] || g[ni]) continue;
        if (dx && dz && (g[cz * w + nx] || g[nz * w + cx])) continue;   // 모서리 벽을 대각선으로 자르지 않는다
        const nd = gs[cur] + ((dx && dz) ? Math.SQRT2 : 1);
        if (nd < gs[ni]) { gs[ni] = nd; came[ni] = cur; push(ni); }
      }
    }
  }
  if (!found) return null;
  const pts = [];
  for (let c = gi; c !== -1; c = came[c]) {
    const ix = c % w, iz = (c - ix) / w;
    pts.push({ x: x0 + (ix + 0.5) * cell, z: z0 + (iz + 0.5) * cell });
    if (c === si) break;
  }
  pts.reverse();
  pts[pts.length - 1] = { x: gx, z: gz };
  /* string pulling — 보이는 가장 먼 경유점으로 곧장 */
  const out = [];
  let cur = 0, cx = sx, cz = sz;
  while (cur < pts.length - 1) {
    let far = cur + 1;
    const lim = Math.min(pts.length - 1, cur + 48);
    for (let j = lim; j > cur + 1; j--) {
      if (npcNavLineClear(cx, cz, pts[j].x, pts[j].z)) { far = j; break; }
    }
    out.push(pts[far]);
    cx = pts[far].x; cz = pts[far].z;
    cur = far;
  }
  return out;
}

/* 행동 시작 — 지금 자리에서 바로 */
function npcActStart(kind) {
  npcB.phase = 'act';
  npcB.act = kind;
  npcB.t = 0;
  npc.greetOn = false;          // 새 행동 — 인사하며 바라보던 상대는 지운다
  npcB.throws = null;
  npcB.throwIdx = 0;
  npcB.duckPopped = false;
  if (kind === 'look') {
    npcB.dur = 2.0 + Math.random() * 3.2;
    npcB.lookFocus = npc.yaw;
    npcB.lookYawT = 0.6 + Math.random() * 1.2;
  } else if (kind === 'dance') {
    npcB.dur = 5.0 + Math.random() * 9.0;
    npcB.danceStyle = Math.floor(Math.random() * 3);
    npcB.noteAcc = 0;
    const u = npcUsersNear(13)[0];
    if (u) { npc.targetYaw = Math.atan2(u.pos.x - npc.root.position.x, u.pos.z - npc.root.position.z); npc.faceT = 0.5; }
    else if (world.tree && world.tree.pos) { npc.targetYaw = Math.atan2(world.tree.pos.x - npc.root.position.x, world.tree.pos.z - npc.root.position.z); npc.faceT = 0.5; }
  } else if (kind === 'duck') {
    npcB.dur = 5.0 + Math.random() * 3.0;
    npcB.duckPopAt = 2.2 + Math.random() * 0.8;
  } else if (kind === 'sit') {
    npcB.dur = 4.5 + Math.random() * 4.5;
  } else if (kind === 'jump') {
    npcB.dur = npcB.jump ? npcB.jump.dur : 0.9;
  } else if (kind === 'snowfight') {
    const n = 3 + Math.floor(Math.random() * 3);
    npcB.throws = [];
    let tt = 0.7;
    for (let i = 0; i < n; i++) { npcB.throws.push(tt); tt += 1.15 + Math.random() * 1.5; }
    npcB.dur = tt + 0.5;
    if (world.duckArenaPos) { npc.targetYaw = Math.atan2(world.duckArenaPos.x - npc.root.position.x, world.duckArenaPos.z - npc.root.position.z); npc.faceT = 0.6; }
  } else if (kind === 'snowthrow') {
    const n = 1 + Math.floor(Math.random() * 3);
    npcB.throws = [];
    let tt = 0.35;
    for (let i = 0; i < n; i++) { npcB.throws.push(tt); tt += 0.9 + Math.random() * 0.7; }
    npcB.dur = tt + 0.4;
  } else if (kind === 'wave') {
    npcB.dur = 1.5;
    if (npc.waveT < 0) npc.waveT = 0;
  } else if (kind === 'cakeidle') {
    /* 꼭대기에서 잠깐 서 있기 — 자세는 기본 idle */
    npcB.dur = 2.8 + Math.random() * 2.8;
  } else if (kind === 'angel') {
    npcB.dur = 4.2;
    npcB.angelStamped = false;
  }
}

/* 이동이 끝났을 때 — 도착한 자리에서 할 행동을 정한다 */
function npcArrive() {
  const want = npcB.act;
  const p = npc.root.position;
  npcB.act = '';
  /* 춤 따라추기로 뛰어온 것이면 도착한 자리에서 그 춤을 같이 춘다 */
  if (npcDance.on && npcB.travelKind === 'dancefollow') { npcDanceBegin(); return; }
  /* 🎂 2026-12-20 — 계단 아래에 도착하면 꼭대기로 올라가기 시작 (계단 통로 밖이면 그냥 다음 행동) */
  if (want === 'cakeClimb') {
    const ci = npcCakeInfo();
    const cur = ci && world.cakeStairInfo ? world.cakeStairInfo(p.x, p.z) : null;
    if (ci && cur && cur.along <= ci.rOut + 4.5 && cur.along >= ci.rIn - 1.0 && npcCakeBeginClimb()) return;
    npcB.phase = 'think';
    return;
  }
  /* 🎂 사람들이 몰려 있는 곳에 도착 — 그쪽을 바라보고 손을 흔들어 인사 */
  if (want === 'cakeGreet') {
    npcActStart('wave');
    npcB.dur = 2.4 + Math.random() * 1.4;
    npcCakeFaceCrowd(18);
    return;
  }
  if (want === 'seat') {
    const seat = npcB.seat;
    /* 자리까지 못 갔으면(막혔다·시간 초과) 앉지 않고 다음 행동으로 */
    if (!seat || Math.hypot(p.x - seat.ax, p.z - seat.az) > 1.7) { npcB.phase = 'think'; return; }
    npcB.sitFrom = { x: p.x, z: p.z };
    npc.targetYaw = seat.yaw;
    npcActStart('sit');
    return;
  }
  if (want === 'jump') {
    const j = npcB.jump;
    if (!j || Math.hypot(p.x - j.fx, p.z - j.fz) > 1.7) { npcB.phase = 'think'; return; }
    npcActStart('jump');
    return;
  }
  if (want === 'snowfight') { npcActStart('snowfight'); return; }
  if (want === 'buddy') { npcBeginSocial(); return; }
  if (want === 'skate') {
    /* 스케이트장 입구에 도착 — 가까우면 바로 활주 시작 */
    const entry = npcSkateNearestEntry(p.x, p.z);
    if (entry && entry.d < 4.0) npcSkateStart();
    else npcB.phase = 'think';
    return;
  }
  /* 빈 눈밭에 도착 — 두리번 / 춤 / 눈오리 중 하나 */
  const r = Math.random();
  npcActStart(r < 0.42 ? 'look' : r < 0.78 ? 'dance' : 'duck');
}

/* 곁에 있는 밤비에게 다가가기 (다가갔으면 곁에서 어울린다) */
function npcBuddyStep(bp) {
  const p = npc.root.position;
  const d = npcDist(p, bp);
  if (d > 4.2) {
    /* 정면으로 들이대지 않고 옆으로 비껴 선다 */
    const a = Math.atan2(p.x - bp.x, p.z - bp.z) + (Math.random() - 0.5) * 0.85;
    const r = 2.8 + Math.random() * 1.1;
    npcTravelTo(bp.x + Math.sin(a) * r, bp.z + Math.cos(a) * r, d > 11 ? NPC_RUN_SPEED : d > 7 ? NPC_TROT_SPEED : NPC_WALK_SPEED, 'buddy', 'buddy');
    return true;
  }
  if (d < 2.3) {
    const a = Math.atan2(p.x - bp.x, p.z - bp.z);
    npcTravelTo(bp.x + Math.sin(a) * 2.9, bp.z + Math.cos(a) * 2.9, NPC_WALK_SPEED, 'buddy', 'buddy');
    return true;
  }
  return false;
}

/* 곁에서 잠깐 어울리기 — 앉아 있으면 옆자리에 같이 앉는다 */
function npcBeginSocial() {
  const bp = npcBuddyPos(npcB.buddyId);
  if (!bp) { npcB.hasBuddy = false; npcB.phase = 'think'; return; }
  const p = npc.root.position;
  const d = npcDist(p, bp);
  npc.targetYaw = Math.atan2(bp.x - p.x, bp.z - p.z);
  npc.faceT = 1.4;
  /* 내가 앉아 있으면 곁의 빈자리에 따라 앉는다 */
  if (npcB.buddyId === null && isSittingOutside() && d < 8) {
    const seat = npcPickSeat(state.outSofa != null ? 'sofa' : 'stool');
    if (seat && Math.hypot(seat.x - bp.x, seat.z - bp.z) < 4.2) {
      npcB.seat = seat;
      npcTravelTo(seat.ax, seat.az, NPC_WALK_SPEED, 'seat', 'seat');
      return;
    }
  }
  const r = Math.random();
  if (d < 8 && r < 0.28) { npcActStart('dance'); return; }
  if (d < 11 && r < 0.44) { npcActStart('angel'); return; }
  if (d < 9 && r < 0.60) { npcActStart('look'); return; }
  if (d < 13 && r < 0.76) { npcB.throwTarget = bp.clone(); npcActStart('snowthrow'); return; }
  if (r < 0.88) { npcActStart('duck'); return; }
  npcActStart('wave');
}

/* 다음 행동 고르기 */
function npcChooseNext() {
  npcB.phase = 'think';
  npcB.act = '';
  npcB.seat = null;
  npcB.jump = null;
  npcB.throws = null;
  const now = performance.now();
  const p = npc.root.position;

  /* 🎂 2026-12-20 윤승 님 — 생일 모드에서는 한음이가 케이크 곁을 벗어나지 않는다
     (오두막·모닥불·스케이트장·눈오리 경기장 등 멀리 가지 않고, 가끔 케이크 꼭대기에도 오른다) */
  if (npcCakeMode()) { npcB.hasBuddy = false; npcChooseCakeNext(); return; }

  /* 1) 어울리던 밤비가 아직 곁에 있으면 계속 */
  if (npcB.hasBuddy) {
    const bp = npcBuddyPos(npcB.buddyId);
    if (bp && now < npcB.buddyUntil && npcDist(p, bp) < 20) {
      if (npcBuddyStep(bp)) return;
      npcBeginSocial();
      return;
    }
    npcB.hasBuddy = false;
    npcB.socialCd = 9000 + Math.random() * 9000;
  }

  /* 2) 곁에 있는 밤비에게 새로 다가가 볼까 */
  const users = npcUsersNear(16);
  if (users.length && npcB.socialCd <= 0 && Math.random() < 0.5) {
    const u = Math.random() < 0.7 ? users[0] : users[Math.floor(Math.random() * users.length)];
    npcB.hasBuddy = true;
    npcB.buddyId = u.id;
    npcB.buddyUntil = now + 12000 + Math.random() * 12000;
    if (npcBuddyStep(u.pos)) return;
    npcBeginSocial();
    return;
  }
  npcB.hasBuddy = false;
  npcPickWander();
}

/* 아무도 없을 때 — 제멋대로 돌아다니기 (멀리 있는 자리일수록 고를 확률이 낮다) */
function npcPickWander() {
  const p = npc.root.position;
  /* ⛸️ 이따금 스케이트장으로 달려가 한 바퀴 — 춤·대결 중이 아니고 쿨타임이 지났을 때 */
  if (!npcSkate.on && !npcDance.on && !npcB.inWar && npcSkate.cool <= 0) {
    const entry = npcSkateNearestEntry(p.x, p.z);
    if (entry && Math.random() < 0.5) {
      npcTravelTo(entry.x, entry.z, NPC_RUN_SPEED, 'skate', 'skate');
      return;
    }
  }
  const spots = npcGroundSpots();
  let groundSpot = spots[Math.floor(Math.random() * spots.length)];
  for (let i = 0; i < 3; i++) {
    const s = spots[Math.floor(Math.random() * spots.length)];
    if (npcDist(p, s) < npcDist(p, groundSpot)) groundSpot = s;
  }
  const stool = npcPickSeat('stool', 26);
  const sofa = npcPickSeat('sofa', 26);
  const logD = stool ? npcDist(p, stool) : 99;
  const sofaD = sofa ? npcDist(p, sofa) : 99;
  const da = world.duckArenaPos || { x: 34, z: 24 };
  /* 콘서트장이 켜져 눈오리 경기장을 숨긴 동안에는 NPC 가 그 자리로 놀러 가지 않는다 */
  const arenaD = world.duckArenaHidden ? 999 : Math.hypot(p.x - (da.x - 5.6), p.z - (da.z - 3.8));
  const decay = (d) => Math.max(0.15, 1 - d / 46);
  const cand = [
    { kind: 'ground', w: 26 * decay(npcDist(p, groundSpot)) },
    { kind: 'stool', w: stool ? 13 * decay(logD) : 0 },
    { kind: 'sofa', w: sofa ? 11 * decay(sofaD) : 0 },
    { kind: 'log', w: logD < 99 ? 12 * decay(logD) : 0 },
    { kind: 'sofaHop', w: sofaD < 99 ? 7 * decay(sofaD) : 0 },
    { kind: 'snowfight', w: 10 * decay(arenaD) },
    { kind: 'look', w: 9 },
    { kind: 'duck', w: 6 },
  ];
  let total = 0;
  for (const c of cand) total += c.w;
  let pick = Math.random() * total;
  let kind = 'look';
  for (const c of cand) { pick -= c.w; if (pick <= 0) { kind = c.kind; break; } }
  if (kind === 'ground') {
    npcTravelTo(groundSpot.x, groundSpot.z, NPC_WALK_SPEED, 'ground', 'ground');
    return;
  }
  if (kind === 'stool' && stool) { npcB.seat = stool; npcTravelTo(stool.ax, stool.az, NPC_WALK_SPEED, 'seat', 'seat'); return; }
  if (kind === 'sofa' && sofa) { npcB.seat = sofa; npcTravelTo(sofa.ax, sofa.az, NPC_WALK_SPEED, 'seat', 'seat'); return; }
  if (kind === 'log') { if (npcStartHop('log')) return; npcActStart('look'); return; }
  if (kind === 'sofaHop') { if (npcStartHop('sofa')) return; npcActStart('look'); return; }
  if (kind === 'snowfight') {
    if (arenaD < 9) { npcActStart('snowfight'); return; }
    npcTravelTo(da.x - 5.6, da.z - 3.8, NPC_WALK_SPEED, 'ground', 'snowfight');
    return;
  }
  if (kind === 'duck') { npcActStart('duck'); return; }
  npcActStart('look');
}

/* 이 점(반지름 rad)에 장한음이 걸어서 설 수 있는지 — 콜라이더·눈사람으로 막혀 있으면 false */
function npcPointFree(x, z, rad) {
  const cols = world.colliders || [];
  for (let i = 0; i < cols.length; i++) {
    const c = cols[i];
    if (c.cake && world.inCakeStairZone && world.inCakeStairZone(x, z)) continue;
    if (c.type === 'circle') {
      const dx = x - c.x, dz = z - c.z;
      if (dx * dx + dz * dz < (c.r + rad) * (c.r + rad)) return false;
    } else if (c.type === 'box') {
      const cosR = Math.cos(c.rot), sinR = Math.sin(c.rot);
      const dx = x - c.x, dz = z - c.z;
      const lx = dx * cosR - dz * sinR, lz = dx * sinR + dz * cosR;
      const ex = lx - clamp(lx, -c.hw, c.hw), ez = lz - clamp(lz, -c.hd, c.hd);
      if (ex * ex + ez * ez < rad * rad) return false;
    }
  }
  if (world.snowmen && world.snowmen.length) {
    for (let i = 0; i < world.snowmen.length; i++) {
      const s = world.snowmen[i];
      if (!s || s.melting != null || !s.center) continue;
      const dx = x - s.center.x, dz = z - s.center.z;
      const minR = 0.72 + rad;
      if (dx * dx + dz * dz < minR * minR) return false;
    }
  }
  return true;
}

/* 통나무·소파를 폴짝 뛰어넘기 */
function npcStartHop(kind) {
  const p = npc.root.position;
  if (kind === 'log') {
    const stools = world.campStools || [];
    let best = null, bd = 1e9;
    for (let i = 0; i < stools.length; i++) {
      const s = stools[i];
      if (!s || !s.pos || npcSeatBusy(s.pos.x, s.pos.z)) continue;
      const d = npcDist(p, s.pos);
      if (d < bd && d < 24) { bd = d; best = s; }
    }
    if (!best) return false;
    const cf = world.campFirePos || { x: best.pos.x, z: best.pos.z - 1 };
    let ox = best.pos.x - cf.x, oz = best.pos.z - cf.z;
    const d = Math.hypot(ox, oz) || 1;
    ox /= d; oz /= d;
    /* 지금 서 있는 쪽에서 출발해 반대쪽으로 뛰어넘는다 — 예전에는 늘 모닥불 쪽(안쪽)에서
       출발해서, 바깥에 있는 장한음이 스툴에 막혀 닿지 못한 채 서성였다 */
    let side = ((p.x - best.pos.x) * ox + (p.z - best.pos.z) * oz) >= 0 ? 1 : -1;
    let j = null;
    for (let k = 0; k < 2 && !j; k++) {
      const s2 = k === 0 ? side : -side;
      const fx = best.pos.x + ox * 1.3 * s2, fz = best.pos.z + oz * 1.3 * s2;
      const tx = best.pos.x - ox * 1.3 * s2, tz = best.pos.z - oz * 1.3 * s2;
      if (npcPointFree(fx, fz, NPC_RADIUS) && npcPointFree(tx, tz, NPC_RADIUS)) {
        j = { fx, fz, tx, tz, h: NPC_JUMP_H, dur: 0.9 };
      }
    }
    if (!j) return false;
    npcB.jump = j;
    npcTravelTo(npcB.jump.fx, npcB.jump.fz, NPC_TROT_SPEED, 'log', 'jump');
    return true;
  }
  const sofas = world.sofas || [];
  let best = null, bd = 1e9;
  for (let i = 0; i < sofas.length; i++) {
    const s = sofas[i];
    if (!s || !s.pos) continue;
    const d = npcDist(p, s.pos);
    if (d < bd && d < 26) { bd = d; best = s; }
  }
  if (!best) return false;
  const dirX = Math.sin(best.yaw), dirZ = Math.cos(best.yaw);
  /* 지금 서 있는 쪽에서 출발해 소파를 뛰어넘는다 — 반대쪽 출발점은 소파 줄에 막혀 있다 */
  const side0 = ((p.x - best.pos.x) * dirX + (p.z - best.pos.z) * dirZ) >= 0 ? 1 : -1;
  let j = null;
  for (let k = 0; k < 2 && !j; k++) {
    const s2 = k === 0 ? side0 : -side0;
    const fx = best.pos.x + dirX * 1.6 * s2, fz = best.pos.z + dirZ * 1.6 * s2;
    const tx = best.pos.x - dirX * 1.6 * s2, tz = best.pos.z - dirZ * 1.6 * s2;
    if (npcPointFree(fx, fz, NPC_RADIUS) && npcPointFree(tx, tz, NPC_RADIUS)) {
      j = { fx, fz, tx, tz, h: NPC_SOFA_JUMP_H, dur: 1.05 };
    }
  }
  if (!j) return false;
  npcB.jump = j;
  npcTravelTo(npcB.jump.fx, npcB.jump.fz, NPC_TROT_SPEED, 'sofa', 'jump');
  return true;
}

/* 지금 하는 행동의 자세·효과 */
function npcRunAct(dt, t) {
  const p = npc.root.position;
  const kind = npcB.act;
  if (kind === 'look') {
    npcPose.kind = 'look';
    npcB.lookYawT -= dt;
    if (npcB.lookYawT <= 0) {
      npcB.lookYawT = 0.9 + Math.random() * 1.4;
      npcB.lookFocus = (npcB.lookFocus || npc.yaw) + (Math.random() - 0.5) * 2.2;
      if (Math.random() < 0.4) {
        const u = npcUsersNear(11)[0];
        if (u) npcB.lookFocus = Math.atan2(u.pos.x - p.x, u.pos.z - p.z);
      }
    }
    npcPose.yaw = npcB.lookFocus;
    return;
  }
  if (kind === 'dance') {
    /* 2026-12-19 — 춤 세기·박자·회전은 npcDanceVis 가 부드럽게 이어 간다 (updateNpc 참고).
       여기서는 이번 프레임의 춤 자세와 높낮이·음표만 정한다. */
    npcPose.kind = 'dance';
    npcPose.danceStyle = npcB.danceStyle;
    npcPose.y = npcDanceBob(npcB.danceStyle) * npcDanceVis.up;
    npcB.noteAcc += dt;
    if (npcB.noteAcc >= 0.4) {
      npcB.noteAcc = 0;
      spawnDanceNotes(p.clone(), Math.random() < 0.4 ? 2 : 1);
    }
    return;
  }
  if (kind === 'duck') {
    const up = Math.max(0, Math.min(1, npcB.t / 0.8, (npcB.dur - npcB.t) / 0.7));
    npcPose.kind = 'duck';
    npcPose.crouch = up * (0.84 + 0.16 * Math.sin(npcB.t * 4.6));
    if (!npcB.duckPopped && npcB.t >= npcB.duckPopAt) {
      npcB.duckPopped = true;
      const fx = Math.sin(npc.yaw), fz = Math.cos(npc.yaw);
      npcSpawnDuckProp(p.x + fx * 0.8, p.z + fz * 0.8, npc.yaw + Math.PI);
    }
    return;
  }
  if (kind === 'snowfight' || kind === 'snowthrow') {
    npcPose.kind = 'snowfight';
    const aim = kind === 'snowthrow' ? npcB.throwTarget : (world.duckArenaPos || null);
    if (aim) npcPose.yaw = Math.atan2(aim.x - p.x, aim.z - p.z);
    const throws = npcB.throws || [];
    while (npcB.throwIdx < throws.length && npcB.t >= throws[npcB.throwIdx]) {
      const i = npcB.throwIdx++;
      let target = null;
      if (kind === 'snowthrow') target = npcB.throwTarget ? npcB.throwTarget.clone() : null;
      else target = npcArenaThrowTarget(i);
      if (npc.throwCd <= 0) npcThrowSnowball(target);
    }
    return;
  }
  if (kind === 'sit') {
    const seat = npcB.seat;
    if (!seat) return;
    const from = npcB.sitFrom || { x: seat.x, z: seat.z };
    const mount = npcEase(npcB.t / NPC_MOUNT_SEC);
    const unmount = npcEase((npcB.dur - npcB.t) / 0.45);
    const k = Math.min(mount, unmount);
    p.x = from.x + (seat.x - from.x) * k;
    p.z = from.z + (seat.z - from.z) * k;
    npcPose.kind = 'sit';
    npcPose.sitting = k > 0.28;
    npcPose.y = Math.max(0, seat.lift * k + 4 * 0.18 * k * (1 - k));
    npcPose.yaw = seat.yaw;
    return;
  }
  if (kind === 'jump') {
    const j = npcB.jump;
    if (!j) return;
    const u = Math.max(0, Math.min(1, npcB.t / j.dur));
    p.x = j.fx + (j.tx - j.fx) * u;
    p.z = j.fz + (j.tz - j.fz) * u;
    npcPose.kind = 'jump';
    npcPose.y = 4 * j.h * u * (1 - u);
    npcPose.jumping = npcPose.y > 0.05;
    npcPose.moving = true;
    npcPose.speed = 2.4;
    npcPose.yaw = Math.atan2(j.tx - j.fx, j.tz - j.fz);
    return;
  }
  if (kind === 'greet' || kind === 'wave' || kind === 'reactdance') {
    /* 2026-12-19 — 인사·축하는 그 자리에 서서 상대를 바라본다 (걷거나 춤추며 지나가지 않는다).
       'reactdance' 는 생일 선물을 받았을 때의 반응 춤(npc.danceT) — 선 자리에서 돈다. */
    npcPose.kind = kind === 'reactdance' ? 'idle' : 'wave';
    npcPose.moving = false;
    npcPose.speed = 0;
    npcPose.y = 0;
    /* 흔들기가 끝난 뒤(act 이 조금 더 남아 서 있는 동안) 다시 0 으로 되돌려 계속 흔들지 않는다 */
    if (kind === 'wave' && npc.waveT < 0 && npcB.t <= 0.09) npc.waveT = 0;
    if (npc.greetOn) {
      const gf = (npc.greetMe && !state.inCabin) ? player.pos : npc.greetFrom;
      if (gf) {
        npc.targetYaw = Math.atan2(gf.x - p.x, gf.z - p.z);
        npcPose.yaw = npc.targetYaw;
        npc.faceT = Math.max(npc.faceT, 0.4);
      }
    }
    return;
  }
  if (kind === 'angel') {
    npcPose.kind = 'angel';
    npcPose.y = 0.44;
    if (!npcB.angelStamped && npcB.t >= 0.25) {
      npcB.angelStamped = true;
      spawnSnowAngelDecal(p.x, p.z, npc.yaw);
    }
    return;
  }
}

/* ============================ 1:1 대결 — 내가 신청하면 장한음이 상대로 나선다 */
function npcSfOpponent() {
  try { return !!(sf.active && sf.oppId === NPC_ID); } catch (e) { return false; }
}
function npcDkOpponent() {
  try { return !!(dk.active && dk.teams && dk.teams[NPC_ID]); } catch (e) { return false; }
}
function npcDuelSpot() {
  const a = (world.arena && world.arena.pos) || { x: -2, z: -32 };
  return { x: a.x - 4.3, z: a.z + 0.4 };
}

function npcSfDuelStep(dt) {
  const spot = npcDuelSpot();
  const p = npc.root.position;
  if (npcDist(p, spot) > 1.4) {
    npcWalkTo(spot.x, spot.z, dt, NPC_RUN_SPEED, 0);
    npcPose.kind = 'walk';
    npcPose.moving = npc.moving;
    npcPose.speed = npc.speed;
    npcPose.yaw = npc.targetYaw;
    npcDuel.nextThrow = 0.7;
    return true;
  }
  npcPose.kind = 'snowfight';
  npcPose.yaw = Math.atan2(player.pos.x - p.x, player.pos.z - p.z);
  if (npc.faceT > 0) npc.targetYaw = npcPose.yaw;
  npcDuel.nextThrow -= dt;
  if (npcDuel.nextThrow <= 0) {
    npcDuel.nextThrow = 0.85 + Math.random() * 0.95;
    if (npc.throwCd <= 0) npcThrowSnowball(player.pos.clone());
  }
  return true;
}

function npcDkStep(dt) {
  const base = world.duckArenaPos || { x: 34, z: 24 };
  const p = npc.root.position;
  const start = { x: base.x - 3.4, z: base.z + 1.2 };
  if (npcDist(p, start) > 2.2) {
    npcWalkTo(start.x, start.z, dt, NPC_RUN_SPEED, 0);
    npcPose.kind = 'walk';
    npcPose.moving = npc.moving;
    npcPose.speed = npc.speed;
    npcPose.yaw = npc.targetYaw;
    return true;
  }
  npc.faceT = 0;
  if (npcDk.mode === 'make') {
    npcDk.t += dt;
    const up = Math.max(0, Math.min(1, npcDk.t / 0.7, (1.6 - npcDk.t) / 0.5));
    npcPose.kind = 'duck';
    npcPose.crouch = Math.max(0, up) * (0.84 + 0.16 * Math.sin(npcDk.t * 4.6));
    npcPose.yaw = Math.atan2(player.pos.x - p.x, player.pos.z - p.z);
    if (npcDk.t > 0.9 && !npcDk.popped) {
      npcDk.popped = true;
      const fx = Math.sin(npcPose.yaw), fz = Math.cos(npcPose.yaw);
      npcSpawnDuckProp(p.x + fx * 0.8, p.z + fz * 0.8, npcPose.yaw + Math.PI);
    }
    if (npcDk.t >= 1.6) { npcDk.mode = 'move'; npcDk.t = 0; npcDk.target = null; npcDk.popped = false; }
    return true;
  }
  if (!npcDk.target) {
    npcDk.target = { x: base.x + (Math.random() - 0.5) * 7.5, z: base.z + (Math.random() - 0.5) * 7.5 };
  }
  if (npcDist(p, npcDk.target) > 0.9) {
    npcWalkTo(npcDk.target.x, npcDk.target.z, dt, 2.8, 0);
    npcPose.kind = 'walk';
    npcPose.moving = npc.moving;
    npcPose.speed = npc.speed;
    npcPose.yaw = npc.targetYaw;
  } else {
    npcDk.mode = 'make';
    npcDk.t = 0;
    npcDk.popped = false;
  }
  return true;
}

/* 장한음이 대결을 수락했을 때 */
function npcAcceptSnowfight() {
  if (!npc.root || sf.active || dk.active) return;
  if (npcSkate.on) npcSkateStop('abort');
  npcDuel.nextThrow = 0.8;
  const spot = npcDuelSpot();
  npc.root.position.set(spot.x, groundHeight(spot.x, spot.z), spot.z);
  npc.targetYaw = Math.PI * 0.5;
  npc.root.rotation.y = npc.targetYaw;
  npcB.mode = 'wander';
  npcB.action = null;
  npcB.target = null;
  npc.avoidSide = 0; npc.avoidT = 0; npc.stuckT = 0;
  startDuel(NPC_ID, NPC_NAME, true, Date.now() + 30000);
}
function npcAcceptDuckWar() {
  if (!npc.root || sf.active || dk.active) return;
  if (npcSkate.on) npcSkateStop('abort');
  const base = world.duckArenaPos || { x: 34, z: 24 };
  const nx = base.x - 2.0, nz = base.z - 2.2;
  npc.root.position.set(nx, groundHeight(nx, nz), nz);
  npc.targetYaw = 0;
  npc.root.rotation.y = 0;
  npcB.mode = 'wander';
  npcB.action = null;
  npcB.target = null;
  npc.avoidSide = 0; npc.avoidT = 0; npc.stuckT = 0;
  const myTeam = Math.random() < 0.5 ? 'pink' : 'sky';
  const oppTeam = myTeam === 'pink' ? 'sky' : 'pink';
  startDuckWar({
    matchId: `dk_npc_${Date.now()}`,
    mode: `1:1 · ${NPC_NAME}`,
    teams: { [myId]: myTeam, [NPC_ID]: oppTeam },
    names: { [myId]: myNick, [NPC_ID]: NPC_NAME },
    isHost: true,
    isBot: true,
  });
}

/* 매 프레임 — 위치·자세를 정한다 */
function npcBrainStep(dt, t) {
  npcPose.kind = 'idle';
  npcPose.y = 0;
  npcPose.moving = false;
  npcPose.speed = 0;
  npcPose.sitting = false;
  npcPose.jumping = false;
  npcPose.crouch = 0;
  npcPose.dance = 0;
  npcPose.danceUp = 0;
  npcPose.throwT = 0;
  npcPose.yaw = npc.yaw;
  npcB.socialCd = Math.max(0, npcB.socialCd - dt);
  npcSkate.cool = Math.max(0, npcSkate.cool - dt);
  if (npcB.cakeTopCd > 0) npcB.cakeTopCd = Math.max(0, npcB.cakeTopCd - dt);
  /* 🎂 케이크가 꺼지거나 생일 모드가 끝나면 꼭대기 상태를 정리한다 (다시 땅으로) */
  if (npcB.onCake && !npcCakeMode()) {
    npcB.onCake = false;
    npcB.cakeStayUntil = 0;
    if (npcB.phase === 'cake') { npcB.phase = 'think'; npcB.act = ''; }
  }
  /* 🎂 꼭대기 체류 중 — 사람들이 몰린 쪽을 바라보고 안전 반경 안에서 그쪽으로 살짝 이동 */
  if (npcCakeMode()) npcCakeTopUpdate(dt);

  /* 대결 중에는 그 대결만 한다 (끝나면 하던 행동을 버리고 새로 시작한다) */
  if (npcSfOpponent() || npcDkOpponent()) {
    if (!npcB.inWar) {
      npcB.inWar = true;
      npcB.phase = 'think';
      npcB.act = '';
      npcB.t = 0; npcB.dur = 0;
      npcB.seat = null; npcB.jump = null; npcB.throws = null;
      npcB.hasBuddy = false;
    }
    if (npcSfOpponent()) npcSfDuelStep(dt);
    else npcDkStep(dt);
    return;
  }
  if (npcB.inWar) {
    npcB.inWar = false;
    npcB.phase = 'think';
    npcB.act = '';
    npcB.seat = null; npcB.jump = null; npcB.throws = null;
    npcB.hasBuddy = false;
    npcB.socialCd = 1200;
  }
  /* 📺 2026-12-23 pm5 — 야외 전광판 앞 소파에 사람들이 앉아 있으면 그 옆 빈자리에서 응원봉을 흔들며 함께 본다 */
  if (npcTvSofaCheerTick(dt, t)) return;

  npcPose.kind = 'idle';
  /* 춤 따라추기 — 춤추는 사람이 있으면 그 춤을 우선해서 같이 춘다 */
  npcDanceUpdate(dt);
  /* 💃 전원 군무 — 관리자가 켜 둔 동안 장한음도 광장의 모든 밤비와 같은 춤·박자로 계속 춘다 */
  if (GD.on && npc.root) {
    if (npcSkate.on) npcSkateStop('abort');
    if (npcB.onCake || npcB.phase === 'cake') {
      try { npcCakeBeginDescend(); } catch (e) {}
    } else {
      if (!(npcB.phase === 'act' && npcB.act === 'dance')) {
        npcB.phase = 'act'; npcB.act = 'dance'; npcB.t = 0; npcB.noteAcc = 0;
        npcB.throws = null; npcB.duckPopped = false; npcB.seat = null; npcB.jump = null; npcB.hasBuddy = false;
      }
      npcB.dur = npcB.t + 60;
      npcB.gd = true;
      npcB.danceStyle = gdStyleNow();
      npcPose.kind = 'dance';
    }
  } else if (npcB.gd) {
    /* 💃 전원 군무 종료(또는 새로 고침으로 꺼짐) — 계속 추던 춤을 부드럽게 마무리한다 */
    if (npcB.phase === 'act' && npcB.act === 'dance' && !npcDance.on) npcB.dur = npcB.t + NPC_DANCE_TAIL;
    npcB.gd = false;
  }
  /* ⛸️ 스케이트 활주 중 — 춤 따라추기가 끼어들지 않았을 때만 경로를 따라 활주 */
  if (npcSkate.on) {
    if (npcDance.on) npcSkateStop('abort');
    else { npcSkateStep(dt, t); return; }
  }
  /* 🎂 2026-12-20 윤승 님 — "대부분의 시간을 꼭대기로": 쿨다운이 끝나면 하던 짧은 행동·이동을 접고
     바로 다음 선택(npcChooseCakeNext)에서 계단으로 올라가게 한다 */
  if (npcCakeMode() && !npcB.onCake && npcB.cakeTopCd <= 0 && npcB.phase !== 'cake' && npcB.act !== 'cakeClimb' && !GD.on) {
    if (npcB.phase === 'travel') { npcB.phase = 'think'; npcB.act = ''; npcB.path = null; npcB.pathI = 0; npc.stuckT = 0; }
    else if (npcB.phase === 'act') { npcB.phase = 'think'; npcB.act = ''; }
  }
  if (npcB.phase === 'think') {
    /* 춤이 막 끝났으면 세기가 자연스럽게 빠질 때까지(약 0.5초) 잠깐 쉬었다가 다음 행동으로 —
       바로 걷거나 앉기로 넘어가며 팔이 뚝 끊기는 것을 막는다 */
    if (npcDanceVis.up > 0.05) npcPose.kind = 'idle';
    else npcChooseNext();
  }
  /* 🎂 2026-12-20 — 케이크 계단을 따라 꼭대기로 오르거나 내려오는 중 */
  if (npcB.phase === 'cake') { npcCakeStep(dt, t); return; }
  /* 🎂 2026-12-20 — 생일 모드에서는 케이크 곁 밖을 향해 걷던 길도(예: 곁놀이·스케이트 마무리)
     곧장 케이크 곁으로 바꿔 잡는다 */
  if (npcCakeMode() && npcB.phase === 'travel' && !npcB.onCake && npcB.act !== 'cakeClimb' && !npcInCakeZone(npcB.tx, npcB.tz) && !GD.on) {
    const cs = npcCakeSpots();
    if (cs.length) {
      const s = cs[Math.floor(Math.random() * cs.length)];
      npcTravelTo(s.x, s.z, NPC_RUN_SPEED, 'ground', 'ground');
    }
  }
  if (npcB.phase === 'travel') {
    npcB.travelT += dt;
    const p = npc.root.position;
    if (!npcB.path) {
      /* 곧장 가는 길이 막혔을 때만 격자 A* 로 돌아가는 길을 찾는다 (장애물을 끼고 서성이는 시간이 없어짐) */
      const path = npcNavPath(p.x, p.z, npcB.tx, npcB.tz);
      npcB.path = path || [];
      npcB.pathI = 0;
      let len = 0, px = p.x, pz = p.z;
      for (let i = 0; i < npcB.path.length; i++) { len += Math.hypot(npcB.path[i].x - px, npcB.path[i].z - pz); px = npcB.path[i].x; pz = npcB.path[i].z; }
      npcB.pathLen = len;
      if (len > 0) npcB.travelMax = Math.max(npcB.travelMax, len / Math.max(0.6, npcB.speed) + 5);
    }
    /* 지금 향하는 경유점 — 가까워지면 다음 경유점으로 (마지막은 목표점 그 자체) */
    while (npcB.pathI < npcB.path.length - 1 && Math.hypot(npcB.path[npcB.pathI].x - p.x, npcB.path[npcB.pathI].z - p.z) < 0.55) npcB.pathI++;
    const wp = (npcB.pathI < npcB.path.length) ? npcB.path[npcB.pathI] : { x: npcB.tx, z: npcB.tz };
    npcWalkTo(wp.x, wp.z, dt, npcB.speed, 0);
    npcPose.kind = 'walk';
    npcPose.moving = npc.moving;
    npcPose.speed = npc.speed;
    npcPose.yaw = npc.targetYaw;
    const dTot = Math.hypot(npcB.tx - p.x, npcB.tz - p.z);
    if (dTot < 0.5 || npcB.travelT > npcB.travelMax) npcArrive();
    else if (npc.stuckT > 2.2) { npcB.phase = 'think'; npcB.act = ''; npc.stuckT = 0; }   // 꼼짝도 못 하면 오래 붙잡지 않고 다른 행동으로
    return;
  }

  if (npcB.phase === 'act') {
    npcB.t += dt;
    npcRunAct(dt, t);
    if (npcB.t >= npcB.dur) { npcB.phase = 'think'; npcB.act = ''; npc.greetOn = false; }
    return;
  }
  npcB.phase = 'think';
}

const NPC_FOLLOW_MIN = 2.6;          // 따라다닐 때 유지 거리
const NPC_FOLLOW_MAX = 4.0;
const NPC_FEW_USERS = 2;             // 다른 밤비가 이 수 이하면 곁으로 온다
const NPC_RADIUS = 0.48;             // 충돌 반경 — 일반 밤비(resolveWorldCollision 0.48)와 같게

/* 말풍선 대사 — 오픈 링크에서도 한음이가 말풍선으로 다정하게 대화한다 */
const NPC_TALK = true;
const NPC_BUBBLE_LIFT = 0.5;         // NPC 이름표를 가리지 않게 띄우는 높이
const NPC_WAVE_MSGS = ['왔어어? 기다렸어', '안녕 반가워', '같이 트리 꾸밀래?'];
const NPC_DANCE_MSGS = ['같이 춤추자', '신난다아', '너도 따라해봐'];
const NPC_IDLE_MSGS = [
  '오늘 좀 추웠어!!',
  '오늘도 잘 보냈나아',
  '안녀엉 뭐해',
  '나랑 놀아줘서 고마워',
];
const NPC_IDLE_NIGHT_MSG = '잘자아 너무 늦게 자지 마';
const NPC_IDLE_EVERY = 45;           // 대기 대사 간격(초) — 가까이 있을 때만
const NPC_IDLE_NEAR = 6.5;
const NPC_HIT_MSGS = ['앗 차가워', '야 잘 맞히네!!', '이거 받아아', '한 번 더 할래?'];
const NPC_THROW_TEASE = ['나랑 눈싸움 할래?', '받아라아'];
const NPC_ROAST_MSGS = ['같이 구워먹자아', '마시멜로 구워볼까?', '여기 따뜻하다아'];
const NPC_SNOWMAN_MSGS = ['나도 같이 만들어도 돼?', '눈사람 눈 크다아', '옆에서 도와줄게'];

/* 발밑·코 은은한 광원용 부드러운 원형 텍스처 */
const npcGlowTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 2, 64, 64, 63);
  gr.addColorStop(0, 'rgba(255,232,186,.85)');
  gr.addColorStop(0.42, 'rgba(255,206,132,.42)');
  gr.addColorStop(1, 'rgba(255,190,110,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

/* 산타복 니트 (256×256) — 빨간 바탕 + 위·아래 흰 털 트리밍. 장한음 NPC 재질에만 쓴다 */
const santaKnitTex = (() => {
  const W = 256, H = 256;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d');
  g.fillStyle = '#c8342c';
  g.fillRect(0, 0, W, H);
  /* 니트 세로 결 */
  g.lineWidth = 3;
  for (let x = -H; x < W + H; x += 14) {
    g.strokeStyle = 'rgba(120,18,14,.28)';
    g.beginPath(); g.moveTo(x, 0); g.lineTo(x + H, H); g.stroke();
    g.strokeStyle = 'rgba(255,158,146,.16)';
    g.beginPath(); g.moveTo(x + 7, 0); g.lineTo(x + H + 7, H); g.stroke();
  }
  /* 작은 눈송이 자수 */
  g.fillStyle = 'rgba(255,246,238,.92)';
  for (let i = 0; i < 10; i++) {
    const x = 20 + (i % 5) * 48 + (i > 4 ? 16 : 0);
    const y = 78 + Math.floor(i / 5) * 62;
    for (let k = 0; k < 3; k++) {
      g.save();
      g.translate(x, y);
      g.rotate((k / 3) * Math.PI);
      g.fillRect(-1.6, -6, 3.2, 12);
      g.restore();
    }
  }
  /* 위·아래 흰 털 트리밍 */
  const trim = (y0, y1) => {
    g.fillStyle = '#fdf6ec';
    g.fillRect(0, y0, W, y1 - y0);
    for (let i = 0; i < 120; i++) {
      const x = Math.random() * W;
      const y = y0 + Math.random() * (y1 - y0);
      const r = 5 + Math.random() * 7;
      const gr = g.createRadialGradient(x, y, 0, x, y, r);
      gr.addColorStop(0, 'rgba(255,255,255,.95)');
      gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr;
      g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
    }
  };
  trim(0, 28);
  trim(H - 30, H);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(2, 1);   // 기본 니트와 같은 결
  return t;
})();

/* 머리 위 라벨 — 어두운 둥근 틀 + 금빛 테두리에 [NPC] 배지와 이름을 나란히 */
function makeNpcLabel(name, opt = {}) {
  const plain = !!opt.plain;
  const fontFor = (px, w) => `${w || 600} ${px}px "Jua", "Apple SD Gothic Neo", "Apple Color Emoji", "Segoe UI Emoji", system-ui, sans-serif`;
  if (plain) {
    const label = `NPC ${name}`;
    const c = document.createElement('canvas');
    const g0 = c.getContext('2d');
    g0.font = fontFor(34, 600);
    const W = Math.ceil(g0.measureText(label).width + 56);
    const H = 84;
    c.width = W;
    c.height = H;
    const g = c.getContext('2d');
    g.clearRect(0, 0, W, H);
    g.font = fontFor(34, 600);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.shadowColor = 'rgba(8, 14, 28, .35)';
    g.shadowBlur = 4;
    g.shadowOffsetY = 1;
    g.fillStyle = '#eef6ff';
    g.fillText(label, W / 2, H / 2 + 2);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false }));
    const bh = 0.52 / NPC_SCALE;
    const bw = (W / H) * bh;
    sp.userData.aspect = W / H;
    sp.userData.baseW = bw;
    sp.userData.baseH = bh;
    sp.scale.set(bw, bh, 1);
    return sp;
  }
  const c = document.createElement('canvas');
  const g0 = c.getContext('2d');
  g0.font = fontFor(30, 800);
  const badgeW = Math.ceil(g0.measureText('NPC').width) + 26;
  g0.font = fontFor(44, 600);
  const nameW = Math.ceil(g0.measureText(name).width);
  const PADX = 14, GAP = 12, H = 96, BADGE_H = 46;
  const W = PADX * 2 + badgeW + GAP + nameW;
  c.width = W;
  c.height = H;
  const g = c.getContext('2d');
  g.clearRect(0, 0, W, H);
  /* 둥근 틀 — 거의 투명한 연한 회색 바탕 + 은은한 테두리 (2026-12-13) */
  const pillY = 14, pillH = 68;
  g.fillStyle = 'rgba(28,34,46,.16)';
  g.beginPath();
  g.roundRect(1, pillY, W - 2, pillH, 30);
  g.fill();
  g.strokeStyle = 'rgba(255,214,120,.38)';
  g.lineWidth = 1.6;
  g.stroke();
  /* [NPC] 배지 */
  const bx = PADX, by = (H - BADGE_H) / 2;
  const bgr = g.createLinearGradient(bx, by, bx, by + BADGE_H);
  bgr.addColorStop(0, 'rgba(155,216,255,.78)');
  bgr.addColorStop(1, 'rgba(84,164,238,.78)');
  g.fillStyle = bgr;
  g.beginPath();
  g.roundRect(bx, by, badgeW, BADGE_H, 15);
  g.fill();
  g.fillStyle = '#08243c';
  g.font = fontFor(30, 800);
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText('NPC', bx + badgeW / 2, by + BADGE_H / 2 + 1);
  /* 이름 */
  g.fillStyle = 'rgba(255,244,218,.92)';
  g.font = fontFor(44, 600);
  g.textAlign = 'left';
  g.fillText(name, bx + badgeW + GAP, H / 2 + 1);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false }));
  sp.userData.aspect = W / H;
  /* 라벨은 보통 크기로 줄이고 몸집 배율과 무관하게 일정하게 보이게 단다 */
  const bh = 0.58 / NPC_SCALE;
  const bw = (W / H) * bh;
  sp.userData.baseW = bw;
  sp.userData.baseH = bh;
  sp.scale.set(bw, bh, 1);
  return sp;
}

var npcBuilt = false;   // paintOnline/paintWhoList 가 NPC 를 목록에 넣을지 (var: 로딩 중 먼저 불려도 안전)

const npc = {
  root: null, deer: null, label: null, halo: null,
  homeYaw: 0, yaw: 0, targetYaw: 0,
  waveT: -1, waveCd: 0, danceT: -1, danceCd: 0,
  reactIn: 0, reactKind: '', reactFrom: null, reactMe: false, faceT: 0,
  greetFrom: null, greetMe: false, greetOn: false,   // 인사하며 바라볼 상대 (2026-12-19)
  noteAcc: 0, msgIdx: { wave: 0, dance: 0, idle: 0 }, idleT: 0,
  noseMat: null, noseGlow: null,
  /* 이동·AI · 타임라인 */
  mode: 'patrol', kind: '', moving: false, speed: 0, sitting: false,
  fxKey: '', duckKey: '', noteKey: '',
  wp: 0, pauseT: 1.2, holdT: 0, avoidSide: 0, avoidT: 0, stuckT: 0, travelT: 0,
  followId: null, pickT: 0, lookT: 0,
  /* 흉내내기 */
  mimicKind: '', mimicUntil: 0, mimicSrc: null, performing: false,
  /* 눈덩이 */
  throwCd: 0, throwIn: 0, throwTarget: null, throwT: 0, hitT: 0,
  /* 할리갈리 */
  hgRoom: null, hgBellAt: 0,
};

/* 🦌 2026-12-17 — 루돌프 썰매 뒤 자리 동승 상태 (npcRideStep/npcRideMount/npcRideDismount 가 쓴다) */
const NPC_RIDE_MSGS = [
  '와아, 마을이 다 보인다! ✨',
  '여기서 보는 트리가 제일 예뻐 🎄',
  '루돌프가 신나서 달린다 🦌',
  '한 바퀴만 더! …농담이야 😆',
  '내려갈 땐 살살 부탁해요~',
  /* 2026-12-18 윤승 님 — "털이 다 날려버리겠어 빼고 다른것들도 더 투가해줘" → ["1,2 5랑 마지막빼죠"] */
  '눈 오는 날 하늘 산책 최고다 ❄️',
  '어디까지 날아가는 거야~ ✨',
  '조금만 더 천천히 날면 안 될까요~ 😌',
];
const npcRide = { on: false, sled: null, bubbleT: 0, at: 0 };
const _npcRideV = new THREE.Vector3();

/* 장한음의 말풍선 — 말풍선 없이 행동·게임으로만 담백하게 상호작용한다 (2026-12-15 윤승 님) */
function npcSay() {
  return;
}

function buildNpc() {
  const d = buildPet(NPC_STYLE);
  const root = d.root;
  const gy = groundHeight(NPC_HOME_X, NPC_HOME_Z);
  root.position.set(NPC_HOME_X, gy + 0.01, NPC_HOME_Z);
  npcB.tx = NPC_HOME_X; npcB.tz = NPC_HOME_Z;
  root.scale.setScalar(NPC_SCALE);
  root.userData.baseScale = NPC_SCALE;
  root.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  const homeYaw = Math.atan2(0 - NPC_HOME_X, 9.5 - NPC_HOME_Z);   // 광장으로 들어오는 밤비 쪽을 바라본다
  root.rotation.y = homeYaw;
  /* ---- 장한음만의 산타 차림 (이 캐릭터의 재질만 바꾼다 — 다른 밤비는 그대로) ---- */
  if (d.body && d.body.material) {
    d.body.material.map = santaKnitTex;
    d.body.material.color.set(0xffffff);
    d.body.material.roughness = 0.95;
    d.body.material.needsUpdate = true;
  }
  if (d.scarf && d.scarf.material) d.scarf.material.color.set(0xfdf6ec);   // 흰 털 목도리
  /* 루돌프 빨간 코 — 원래 작은 코 앞을 덮도록 조금 크게 */
  const noseMat = new THREE.MeshStandardMaterial({
    color: 0xe6202a, emissive: 0xd91824, emissiveIntensity: 0.85, roughness: 0.22, metalness: 0.05,
  });
  const redNose = new THREE.Mesh(new THREE.SphereGeometry(0.082, 18, 14), noseMat);
  redNose.position.set(0, -0.108, 0.652);
  redNose.scale.set(1.04, 0.96, 0.9);
  d.head.add(redNose);
  const noseGlint = new THREE.Mesh(new THREE.SphereGeometry(0.019, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffd9d4 }));
  noseGlint.position.set(-0.026, -0.068, 0.722);
  d.head.add(noseGlint);
  const noseGlow = new THREE.Sprite(new THREE.SpriteMaterial({
    map: npcGlowTex, color: 0xff5a4a, transparent: true, opacity: 0.5,
    blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  noseGlow.position.set(0, -0.055, 0.70);
  noseGlow.scale.set(0.52, 0.52, 1);
  d.head.add(noseGlow);
  /* 머리 위 라벨 — 커진 몸집(1.45배)에 맞춰 높이를 올리고 크기는 그대로 보이게 */
  const label = makeNpcLabel(NPC_NAME);
  label.position.y = 3.05;
  root.add(label);
  /* 발밑 광원 */
  const halo = new THREE.Mesh(
    new THREE.CircleGeometry(1.45, 30),
    new THREE.MeshBasicMaterial({ map: npcGlowTex, transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending })
  );
  halo.rotation.x = -Math.PI / 2;
  halo.position.y = 0.02;
  halo.renderOrder = 2;
  halo.raycast = () => {};         // 발밑 광원은 눌러도 반응하지 않는다 (주변 눈밭을 눌렀을 때 오작동 방지)
  root.add(halo);
  scene.add(root);
  npc.root = root;
  npc.deer = d;
  npc.label = label;
  npc.halo = halo;
  npc.noseMat = noseMat;
  npc.noseGlow = noseGlow;
  npc.homeYaw = homeYaw;
  npc.yaw = homeYaw;
  npc.targetYaw = homeYaw;
  npcBuilt = true;
}

/* ============================================ 인사 · 춤 반응 (가까이서 부르면 같이) */
/* 🦌 2026-12-19 — 인사·축하를 받으면 하던 행동을 멈추고 그 자리에서 상대를 바라본다.
   걷기(여행)·스케이트·춤 따라추기·다른 행동을 모두 접고 act 로 전환한다.
   썰매 동승 중이거나 눈싸움·눈오리 대결 중일 때는 끊지 않는다(대결·비행이 우선). */
function npcStopForReact(act, dur) {
  if (!npc.root) return false;
  if (npcRide.on || npcSfOpponent() || npcDkOpponent()) return false;
  if (npcSkate.on) npcSkateStop('abort');
  if (npcDance.on) npcDanceEnd();
  npcB.phase = 'act';
  npcB.act = act;                  // 'greet' | 'wave' | 'reactdance'
  npcB.t = 0;
  npcB.dur = dur;
  npcB.seat = null; npcB.jump = null; npcB.throws = null;
  npcB.path = null; npcB.pathI = 0; npcB.pathLen = 0;
  npc.moving = false; npc.speed = 0;
  npc.avoidSide = 0; npc.avoidT = 0; npc.stuckT = 0;
  npcPose.moving = false; npcPose.speed = 0; npcPose.y = 0;
  return true;
}

function npcReact(kind, fromPos) {
  if (!npc.root || state.inCabin) return false;
  const p = fromPos || player.pos;
  const dx = p.x - npc.root.position.x;
  const dz = p.z - npc.root.position.z;
  /* 🎂 2026-12-20 — 케이크 꼭대기에 있을 때는 아래 돌을 지나는 밤비의 인사도 알아듣는다
     (케이크가 커서 꼭대기↔가장자리 거리가 5.5m 를 넘는다 — 케이크 곁 전체가 인사 거리) */
  const waveMax = (npcB.onCake || npcB.phase === 'cake') ? 20.5 : NPC_NEAR_WAVE;
  if (Math.hypot(dx, dz) > (kind === 'dance' ? NPC_NEAR_DANCE : waveMax)) return false;
  if (npc.reactIn > 0) return false;                    // 이미 반응을 예약했다
  if (kind === 'dance') {
    if (npc.danceCd > 0 || npc.danceT >= 0) return false;
  } else {
    /* 2026-12-23 pm4 윤승 님 — "인사할때마다 한번씩 대답하게":
       예전엔 3.6초 쿨타임(npc.waveCd)과 1.8초 인사 동작(npc.waveT) 중이던 다음 인사를 무시했다.
       → 인사할 때마다 대답하되, 같은 순간에 두 번 들어오는 호출(버튼+채팅 등)만 0.4초 디바운스로 막는다. */
    if (performance.now() < (npc.greetDebounceUntil || 0)) return false;
    npc.greetDebounceUntil = performance.now() + 400;
  }
  npc.reactIn = NPC_DELAY;                              // 초 단위 — 게임 시간으로 한 박자
  npc.reactKind = kind;
  npc.reactFrom = p.clone();
  npc.reactMe = (fromPos == null || fromPos === player.pos);
  if (kind === 'wave') {
    /* 부르는 소리를 들은 즉시 하던 걸 멈추고 그쪽을 바라본다 — 0.34초 뒤 팔을 흔들기 시작 */
    npc.greetFrom = p.clone();
    npc.greetMe = npc.reactMe;
    npc.greetOn = true;
    npc.targetYaw = Math.atan2(dx, dz);
    npc.faceT = Math.max(npc.faceT || 0, NPC_DELAY + NPC_WAVE_ACT_DUR);
    /* 앉아 있을 때는 자리에서 일어나지 않고 앉은 채로 고개만 돌려 인사한다 */
    const sittingAct = npcB.phase === 'act' && npcB.act === 'sit';
    if (!sittingAct) npcStopForReact('greet', NPC_DELAY + NPC_WAVE_ACT_DUR);
  }
  return true;
}

function npcStartReact(kind) {
  const from = npc.reactFrom || npc.greetFrom;
  if (from && npc.root) {
    npc.targetYaw = Math.atan2(from.x - npc.root.position.x, from.z - npc.root.position.z);
    npc.faceT = Math.max(npc.faceT || 0, NPC_WAVE_ACT_DUR + 0.4);
  }
  if (kind === 'dance') {
    npc.danceT = 0;
    npc.danceCd = NPC_DANCE_CD;
    npc.noteAcc = 0;
    if (from && npc.root) {
      npc.greetFrom = from.clone();
      npc.greetMe = !!npc.reactMe;
      npc.greetOn = true;
      const sittingAct = npcB.phase === 'act' && npcB.act === 'sit';
      if (!sittingAct) npcStopForReact('reactdance', DANCE_DUR + 0.2);
    }
    spawnDanceNotes(npc.root.position.clone(), 2);
    showBubble(npc.root, '🎶', BUBBLE_DUR, NPC_BUBBLE_LIFT);
  } else {
    npc.waveT = 0;
    npc.waveCd = NPC_WAVE_CD;
    /* 아직 서 있지 않으면(예약 뒤 상황이 바뀌었거나 앉기 등) 여기서라도 멈춰 세운다 */
    const sittingAct = npcB.phase === 'act' && npcB.act === 'sit';
    if (!sittingAct) npcStopForReact('wave', NPC_WAVE_ACT_DUR);
    /* 2026-12-23 윤승 님 확정 — 한음이 인사 반응 말풍선 크리스마스·연말 7종 */
    const pool = (typeof BDAY !== 'undefined' && BDAY.applied)
      ? ['메리크리스마스!!', '행복한 크리스마스 보내자요!!', '즐거운 연말 보내자', '연말에도 함께할수있어서 넘 좋다', '올해 같이 잘 마무리 하자아!', '캐롤 들으면서 연말 분위기 내보자~', '산타복장 귀엽다!']
      : ((typeof WAVE_MSGS !== 'undefined' && WAVE_MSGS.length) ? WAVE_MSGS : ['안녕! 👋']);
    const wm = pool[npc.msgIdx.wave % pool.length];
    npc.msgIdx.wave += 1;
    showBubble(npc.root, wm, BUBBLE_DUR, NPC_BUBBLE_LIFT);
  }
  npc.reactIn = 0;
  npc.reactKind = '';
  npc.reactFrom = null;
}

/* ============================================ 흉내내기 (곁에서 같이) */
function npcStartMimic(kind, srcPos) {
  if (!npc.root || state.inCabin) return;
  const src = srcPos || player.pos;
  npc.mimicKind = kind;
  npc.mimicUntil = performance.now() + (kind === 'roast' ? 16000 : kind === 'snowman' ? 9000 : 6000);
  npc.mimicSrc = new THREE.Vector3(src.x, src.y || 0, src.z);
  npc.performing = false;
  npc._mimicDanced = false;
  npc.mimicT = 0;
  npc.holdT = 0;
  /* 다가가면서 한 마디 — 모닥불/눈사람 */
  if (kind === 'roast' || kind === 'snowman') {
    const list = kind === 'roast' ? NPC_ROAST_MSGS : NPC_SNOWMAN_MSGS;
    const k = kind === 'roast' ? 'roast' : 'snowman';
    npc.msgIdx[k] = (npc.msgIdx[k] || 0) + 1;
    npcSay(list[(npc.msgIdx[k] - 1) % list.length], 2.6);
  }
}

/* ============================================ 춤 따라추기 (본섭 전체 · 관리자 전용 아님)
   2026-12-16 윤승 님: "장한음npc 춤따라추게해주ㅜ" / "아니 본섭에더 춤추게"
   · 광장에서 누구든(나 또는 다른 밤비) 춤을 추면 장한음이 그 사람이 춘 그 춤(0·1·2)을 그대로 따라 춘다.
     예전에는 6m 안에서만, 그것도 무작위 종류로 한 번 추고 끝났다.
   · 6.5m 안이면 그 자리에서 바로 같이 추고, 멈면(18m까지) 뛰어가 것(2.6m)에 서서 같이 춘다.
   · 상대가 추는 동안은 계속(디스코 무대처럼 길게 추는 춤도 따라간다), 멈추면 0.7초 부드럽게 마무리한다.
   · 눈싸움·눈오리 대결 중에는 끼어들지 않는다. 말풍선도 띄우지 않는다(기존 무발화 유지). */
const NPC_DANCE_NOTICE = 18.0;   // 춤을 알아채는 거리(m) — 광장 어디서 춤춰도 눈치채고 뛰어간다
const NPC_DANCE_JOIN = 6.5;      // 이 안이면 그 자리에서 바로 같이 춘다
const NPC_DANCE_LINE = 2.6;      // 멀리서 뛰어갈 때 곁에 서는 거리(m)
const NPC_DANCE_TAIL = 0.7;      // 상대가 멈춘 뒤 마무리 시간(초)
const NPC_DANCE_GRACE = 1.2;     // 뛰어가는 중 상대가 멈췄을 때 기다려 주는 시간(초)

const npcDance = { on: false, srcId: null, style: 0, phase: '', pos: null, seenAt: 0 };

/* 지금 따라 출 만한 춤이 있는 사람 — 나(null) 또는 광장의 다른 밤비 */
function npcDanceSource(id) {
  if (id == null) {
    if (state.inCabin) return null;
    return { pos: player.pos, on: dance.t >= 0, style: dance.style || 0 };
  }
  const a = others.get(id);
  if (!a || !a.root || a.inCabin) return null;
  const on = a.danceT != null || !!(a.discoUntil && Date.now() < a.discoUntil);
  return { pos: a.root.position, on: !!on, style: (typeof a.danceStyle === 'number' && a.danceStyle >= 0) ? a.danceStyle : -1 };
}

/* 춤이 시작됐다 */
function npcDanceNotice(id, style, pos) {
  if (!npc.root || state.inCabin) return false;
  if (npcSfOpponent() || npcDkOpponent()) return false;      // 대결 중에는 그 대결만 한다
  const src = (pos && Number.isFinite(pos.x) && Number.isFinite(pos.z)) ? pos
    : (id == null ? player.pos : null);
  if (!src) return false;
  const d = Math.hypot(src.x - npc.root.position.x, src.z - npc.root.position.z);
  if (d > NPC_DANCE_NOTICE) return false;
  npcDance.on = true;
  npcDance.srcId = (id == null) ? null : id;
  npcDance.style = (typeof style === 'number' && style >= 0) ? (style % 3) : Math.floor(Math.random() * 3);
  npcDance.phase = d <= NPC_DANCE_JOIN ? 'dance' : 'approach';
  npcDance.pos = new THREE.Vector3(src.x, src.y || 0, src.z);
  npcDance.seenAt = performance.now();
  /* 하던 일(순찰·곁놀이·다른 춤·앉기·스케이트)은 접고 이 춤으로 */
  if (npcSkate.on) npcSkateStop('abort');
  npcB.hasBuddy = false;
  npcB.socialCd = Math.max(npcB.socialCd, 5000);
  npcB.act = '';
  npcB.seat = null; npcB.jump = null; npcB.throws = null;
  npcB.t = 0; npcB.dur = 0;
  if (npcDance.phase === 'dance') npcDanceBegin();
  else npcB.phase = 'think';
  return true;
}

/* 같은 춤을 추기 시작한다 (자세·음표는 기존 npcRunAct 의 dance 를 그대로 쓴다) */
function npcDanceBegin() {
  if (!npc.root) return;
  npcDance.phase = 'dance';
  npcB.phase = 'act';
  npcB.act = 'dance';
  npcB.t = 0;
  npcB.dur = 1e4;                       // 상대가 추는 동안 계속 (멈추면 npcDanceEnd 가 마무리 시간을 준다)
  npcB.danceStyle = npcDance.style;
  npcB.noteAcc = 0;
  npcB.throws = null;
  npcB.duckPopped = false;
  const s = npcDance.pos;
  if (s) { npc.targetYaw = Math.atan2(s.x - npc.root.position.x, s.z - npc.root.position.z); npc.faceT = 2.2; }
}

/* 춤이 끝났다 — 추던 춤은 부드럽게 마무리하고 원래 하던 일로 돌아간다 */
function npcDanceEnd(id) {
  if (!npcDance.on) return false;
  if (id !== undefined && id !== null && npcDance.srcId !== id) return false;   // 다른 밤비가 추는 중이면 그대로
  npcDance.on = false;
  npcDance.phase = '';
  npcDance.pos = null;
  if (npcB.phase === 'act' && npcB.act === 'dance' && npcB.dur > 1e3) {
    npcB.dur = npcB.t + NPC_DANCE_TAIL;     // 춤 자세가 서서히 풀리며 끝난다
  } else if (npcB.phase === 'travel' && npcB.travelKind === 'dancefollow') {
    npcB.phase = 'think';                   // 뛰어가던 중이면 그만두고 제 할 일로
    npcB.act = '';
  }
  npcB.hasBuddy = false;
  npcB.socialCd = Math.max(npcB.socialCd, 4000);
  return true;
}

/* 매 프레임 — 춤추는 사람이 있으면 npcB 를 춤(또는 그쪽으로 이동)으로 잡아 둔다 */
function npcDanceUpdate(dt) {
  /* 💃 전원 군무 중에는 따라추기(특정 밤비 쫓아가기) 대신 npcBrainStep 이 모든 밤비와 같이 추게 한다 */
  if (GD.on) { if (npcDance.on) { npcDance.on = false; npcDance.phase = ''; npcDance.pos = null; } return false; }
  if (!npcDance.on || !npc.root) return false;
  /* 🎂 2026-12-20 — 케이크 위·계단을 오르내리는 중에는 춤 따라가기로 끌어내리지 않는다 */
  if (npcB.onCake || npcB.phase === 'cake') { npcDanceEnd(); return false; }
  const src = npcDanceSource(npcDance.srcId);
  if (!src) { npcDanceEnd(); return false; }
  npcDance.pos = src.pos;                       // 상대 위치를 매 프레임 갱신
  const now = performance.now();
  if (src.on) npcDance.seenAt = now;
  else {
    /* 상대가 춤을 잠깐 멈춰도 바로 끊지 않고 조금 기다렸다가(0.45초) 부드럽게 마무리한다.
       다시 춤을 추면 이어서 계속 춘다 (춤 세기는 npcDanceVis.up 이 끊김 없이 이어 준다). */
    const wait = (npcDance.phase === 'approach' ? NPC_DANCE_GRACE : 0.45) * 1000;
    if (now - npcDance.seenAt > wait) { npcDanceEnd(); return false; }
  }
  if (src.style >= 0) npcDance.style = src.style % 3;
  const p = npc.root.position;
  const d = Math.hypot(src.pos.x - p.x, src.pos.z - p.z);
  if (npcDance.phase === 'approach') {
    if (d <= NPC_DANCE_LINE + 0.55) { npcDanceBegin(); return true; }
    const a = Math.atan2(p.x - src.pos.x, p.z - src.pos.z);
    const tx = src.pos.x + Math.sin(a) * NPC_DANCE_LINE;
    const tz = src.pos.z + Math.cos(a) * NPC_DANCE_LINE;
    const speed = d > 9 ? NPC_RUN_SPEED : d > 4.5 ? NPC_TROT_SPEED : NPC_WALK_SPEED;
    if (npcB.phase !== 'travel' || npcB.travelKind !== 'dancefollow' || Math.hypot(npcB.tx - tx, npcB.tz - tz) > 0.6) {
      npcTravelTo(tx, tz, speed, 'dancefollow', 'dance');
    }
    return true;
  }
  /* 같이 추는 중 — 같은 춤으로 이어 가고 상대 쪽을 바라본다 */
  if (!(npcB.phase === 'act' && npcB.act === 'dance')) npcDanceBegin();
  npcB.danceStyle = npcDance.style;
  if (npcB.dur < npcB.t + 2) npcB.dur = npcB.t + 60;      // 오래 추는 춤(디스코 무대처럼)도 계속 이어 간다
  if (d > 1.1) {
    npc.targetYaw = Math.atan2(src.pos.x - p.x, src.pos.z - p.z);
    npc.faceT = Math.max(npc.faceT, 1.2);
  }
  return true;
}

/* 지금 곁에서 따라 할 만한 행동이 있는지 */
function npcFindMimicSource() {
  if (state.inCabin) return null;
  if (roast.active) return { kind: 'roast', pos: player.pos };
  for (const a of others.values()) {
    if (!a || !a.root || a.inCabin) continue;
    if (a.act === 'roast') {
      const d = Math.hypot(a.root.position.x - npc.root.position.x, a.root.position.z - npc.root.position.z);
      if (d < 14) return { kind: 'roast', pos: a.root.position };
    }
  }
  return null;
}

/* ============================================ 이동 (일반 밤비와 같은 충돌 규칙)
   2026-12-19 — 윤승 님 "한음이 움직임에 렉걸려" · "약간 버벅여 1번" · "춤이랑 / 특히춤"
   예전에는 막히면 1.5초 동안 1.05rad 꺾어 걷다가, 시간이 끝나면 다시 정면으로 꺾어 박고,
   또 막히면 무작위로 반대쪽… 을 반복해서 장애물 앞에서 지그재그로 부들부들 떨었다.
   이제는 매 프레임:
     ① 목적지 쪽으로 곧장 가 본다.
     ② 실제로 덜 움직였으면(막혔으면) 한 쪽 방향(avoidSide)을 골라 장애물을 옆으로 끼고 돌고,
        그 방향을 잠시 기억한다(좌우로 왔다 갔다 하지 않게).
     ③ 곧장 가는 길이 트이면(V자형으로 자동으로 원래 방향으로 모인다) 회피 기억을 지운다.
   걷기 자세가 깜빡이지 않도록 "아주 조금 밀릴 때"는 걷기로 치지 않는다. */
const NPC_AVOID_ANGLES = [0.95, 1.25, 1.5];   // 막혔을 때 꺾어 보는 각도(rad) — 점점 더 옆으로
const _npcProbeV = new THREE.Vector3();
const _npcStepOut = [{ x: 0, z: 0 }, { x: 0, z: 0 }];

/* p 에서 (dx,dz) 방향으로 step 만큼 가 본다 — 충돌을 풀어 낸 결과를 out 에 담고 실제 이동거리를 돌려준다 */
function npcTryStep(p, dx, dz, step, lift, out) {
  const probe = _npcProbeV;
  probe.set(p.x + dx * step, p.y, p.z + dz * step);  /* 다른 밤비와 겹치지 않게 살짝 밀어내기 */
  for (const a of others.values()) {
    if (!a || !a.root || a.inCabin) continue;
    const ax = probe.x - a.root.position.x;
    const az = probe.z - a.root.position.z;
    const ad = Math.hypot(ax, az);
    const minD = 1.15;
    if (ad > 1e-4 && ad < minD) {
      probe.x += (ax / ad) * (minD - ad) * 0.6;
      probe.z += (az / ad) * (minD - ad) * 0.6;
    }
  }
  resolveWorldCollision(probe, NPC_RADIUS, lift || 0);
  /* 설치된 눈사람도 뚫고 지나가지 않는다(updateNpc 와 같은 규칙) */
  if ((lift || 0) <= 0.45 && world.snowmen && world.snowmen.length) {
    for (let i = 0; i < world.snowmen.length; i++) {
      const s = world.snowmen[i];
      if (!s || s.melting != null || !s.center) continue;
      const sx = probe.x - s.center.x;
      const sz = probe.z - s.center.z;
      const minR = 0.72 + NPC_RADIUS;
      const sd = Math.hypot(sx, sz);
      if (sd < minR) {
        if (sd > 1e-5) {
          const push = (minR - sd) / sd;
          probe.x += sx * push;
          probe.z += sz * push;
        } else {
          probe.z += minR;
        }
      }
    }
  }
  out.x = probe.x; out.z = probe.z;
  /* 🎂 2026-12-20 — 케이크 위(계단 타기)가 아닐 때는 계단 통로(케이크 충돌 예외 구역)로
     걸어 들어가지 못하게 막는다: 들어가려는 발을 ‘막힘’으로 쳐서 돌아가게 한다 */
  if (!npcB.onCake && npcB.act !== 'cakeClimb' && world.inCakeStairZone && world.inCakeStairZone(probe.x, probe.z)) {
    out.x = p.x; out.z = p.z;
    return 0;
  }
  return Math.hypot(probe.x - p.x, probe.z - p.z);
}

/* 막혔을 때 어느 쪽으로 돌아 갈지 — 양쪽 모두 시험해 크게 움직이는 쪽으로 */
function npcPickAvoidSide(p, bearing, step, lift) {
  let bestSide = 1, bestMoved = -1;
  for (const s of [1, -1]) {
    let m = 0;
    for (let i = 0; i < NPC_AVOID_ANGLES.length; i++) {
      const a = bearing + s * NPC_AVOID_ANGLES[i];
      m = Math.max(m, npcTryStep(p, Math.sin(a), Math.cos(a), step, lift, _npcStepOut[1]));
      if (m >= step * 0.55) break;
    }
    if (m > bestMoved + 1e-5) { bestMoved = m; bestSide = s; }
  }
  return bestSide;
}

function npcWalkTo(tx, tz, dt, speed, lift) {
  const p = npc.root.position;
  const dx = tx - p.x, dz = tz - p.z;
  const d = Math.hypot(dx, dz);
  if (d < 0.05) {
    npc.moving = false;
    npc.speed = 0;
    return 0;
  }
  const bearing = Math.atan2(dx, dz);
  const step = Math.min(d, speed * dt);

  /* ① 곧장 가 본다 */
  let moved = npcTryStep(p, Math.sin(bearing), Math.cos(bearing), step, lift, _npcStepOut[0]);
  let ang = bearing;

  if (moved < step * 0.55) {
    /* ② 막혔다 — 정해 둔 쪽(avoidSide)으로 꺾어 본다. 방향은 잠시 기억해 좌우로 왔다 갔다 하지 않게. */
    if (npc.avoidSide === 0) npc.avoidSide = npcPickAvoidSide(p, bearing, step, lift);
    npc.avoidT = 0.9;
    let bestM = moved, bestA = bearing, bestX = _npcStepOut[0].x, bestZ = _npcStepOut[0].z, better = false;
    for (let i = 0; i < NPC_AVOID_ANGLES.length; i++) {
      const a = bearing + npc.avoidSide * NPC_AVOID_ANGLES[i];
      const m = npcTryStep(p, Math.sin(a), Math.cos(a), step, lift, _npcStepOut[1]);
      if (m > bestM + 1e-5) { bestM = m; bestA = a; bestX = _npcStepOut[1].x; bestZ = _npcStepOut[1].z; better = true; }
      if (m >= step * 0.55) break;
    }
    /* 고른 쪽이 완전히 막혀 있으면 반대쪽도 시험해 본다 */
    if (bestM < step * 0.25) {
      let flipped = false;
      for (let i = 0; i < NPC_AVOID_ANGLES.length; i++) {
        const a = bearing - npc.avoidSide * NPC_AVOID_ANGLES[i];
        const m = npcTryStep(p, Math.sin(a), Math.cos(a), step, lift, _npcStepOut[1]);
        if (m > bestM + 1e-5) { bestM = m; bestA = a; bestX = _npcStepOut[1].x; bestZ = _npcStepOut[1].z; better = true; flipped = true; }
        if (m >= step * 0.55) break;
      }
      if (flipped) npc.avoidSide = -npc.avoidSide;
    }
    if (better) { moved = bestM; ang = bestA; _npcStepOut[0].x = bestX; _npcStepOut[0].z = bestZ; }
  } else if (npc.avoidT > 0) {
    /* ③ 길이 트였다 — 잠시 뒤에 회피 기억을 지운다 */
    npc.avoidT -= dt;
    if (npc.avoidT <= 0) npc.avoidSide = 0;
  }

  p.x = _npcStepOut[0].x;
  p.z = _npcStepOut[0].z;
  npc.targetYaw = ang;
  if (!lift) p.y = groundHeight(p.x, p.z) + 0.01;
  /* 아주 조금만 밀릴 때(moved≈0.002)까지 걷기로 치면 장애물 앞에서 걷기 자세가 깜빡인다 */
  npc.moving = moved > Math.max(0.0015, step * 0.08);
  npc.speed = npc.moving ? Math.min(speed, moved / Math.max(dt, 1e-4)) : 0;
  /* 현재는 못 움직이고 있다 — 오래면 이동을 포기하도록(이동 단계에서) */
  if (moved < step * 0.3) npc.stuckT += dt;
  else npc.stuckT = Math.max(0, npc.stuckT - dt * 2.5);
  return d;
}

function npcStop() {
  npc.moving = false;
  npc.speed = 0;
}

/* ============================================ 눈덩이 주고받기 */
function npcThrowSnowball(target, deterministic) {
  if (!npc.root || npc.throwCd > 0) return false;
  const p = npc.root.position;
  const start = new THREE.Vector3(p.x, p.y + 1.02 * NPC_SCALE, p.z);
  if (npc.deer && npc.deer.hand) {
    npc.deer.hand.updateWorldMatrix(true, false);
    npc.deer.hand.getWorldPosition(start);
  }
  const to = (target ? target.clone() : player.pos.clone());
  to.y += 0.74;
  const dist = start.distanceTo(to) || 1;
  const speed = 17.5;
  const tFly = dist / speed;
  to.y += 0.5 * 15 * tFly * tFly;                        // 낙차만큼 위로 겨눈다
  /* 사람처럼 정확하지 않게 — 가까우면 잘 맞고 멀면 흔들린다.
     타임라인 눈싸움(deterministic)은 모든 기기에서 같은 궤적이 되도록 흔들림을 넣지 않는다. */
  if (!deterministic) {
    const spread = 0.55 + Math.min(0.55, dist * 0.035);
    to.x += (Math.random() - 0.5) * 2 * spread;
    to.z += (Math.random() - 0.5) * 2 * spread;
    to.y += (Math.random() - 0.5) * 0.8;
  }
  const vel = to.sub(start).normalize().multiplyScalar(speed);
  const mesh = new THREE.Mesh(snowballGeo, snowballMat);
  mesh.position.copy(start);
  mesh.castShadow = true;
  scene.add(mesh);
  snowballs.push({ mesh, vel, life: 3.2, remote: true, gold: false, trail: 0, fromNpc: true });
  if (snowballs.length > 20) {
    const old = snowballs.shift();
    scene.remove(old.mesh);
  }
  npc.throwCd = 0.34;
  npc.throwT = 0.34;
  /* 던지는 순간에는 반드시 던지는 방향을 바라본다 — 즉시 몬을 돌리고 0.7초 고정 */
  npc.targetYaw = Math.atan2(vel.x, vel.z);
  npc.yaw = npc.targetYaw;
  npc.root.rotation.y = npc.yaw;
  npc.faceT = 0.7;
  npc.lastThrow = { yaw: +npc.yaw.toFixed(3), aim: +npc.targetYaw.toFixed(3), at: Date.now() };
  playThrowSfx();
  if (Math.random() < 0.35) npcSay(NPC_THROW_TEASE[Math.floor(Math.random() * NPC_THROW_TEASE.length)], 1.6);
  return true;
}

/* 누가 눈덩이를 던지면 같이 던져 본다 (사람과 비슷한 확률·정확도) */
function npcMaybeThrow(fromPos) {
  if (!npc.root || state.inCabin) return false;
  const src = fromPos || player.pos;
  const d = Math.hypot(src.x - npc.root.position.x, src.z - npc.root.position.z);
  if (d > 15 || d < 1.2) return false;
  if (npc.throwCd > 0) return false;
  if (Math.random() > 0.8) return false;                 // 가끔은 구경만
  npc.throwIn = 0.45 + Math.random() * 0.75;             // 사람처럼 살짝 늦게
  npc.throwTarget = (src === player.pos) ? player.pos.clone() : src.clone();
  return true;
}

function npcOnHit() {
  if (!npc.root) return;
  npc.hitT = 0.8;
  npc.throwCd = Math.max(npc.throwCd, 0.5);
  npc.throwIn = 0.9 + Math.random() * 0.6;
  npc.throwTarget = player.pos.clone();
  showBubble(npc.root, '앗 차거! ❄️', BUBBLE_DUR, NPC_BUBBLE_LIFT);
  playSnowHitSfx(true);
}

/* ============================================ 할리갈리 — 혼자면 1:1 상대로 앉는다 */
function npcHgJoinIfAlone(rno) {
  if (!npc.root) return;
  const rm = hg.rooms[rno];
  if (!rm || rm.active || rm.finished) return;
  if (others.size > NPC_FEW_USERS) return;
  if (rm.queue.length !== 1) return;                     // 나 혼자일 때만
  if (rm.queue.some((u) => u.id === NPC_ID)) return;
  rm.queue.push({ id: NPC_ID, nick: NPC_NAME });
  if (!Array.isArray(rm.readyIds)) rm.readyIds = [];
  if (!rm.readyIds.includes(NPC_ID)) rm.readyIds.push(NPC_ID);
  npc.hgRoom = rno;
  renderHgPill();
  renderHgRoomList();
  toast('🐭 장한음이 같이 앉았어요! 준비되면 시작하기를 눌러 줘 🎉', 3200);
}

function npcHgLeave(rno) {
  const rm = hg.rooms[rno || npc.hgRoom];
  npc.hgRoom = null;
  npc.hgBellAt = 0;
  if (!rm) return;
  rm.queue = rm.queue.filter((u) => u.id !== NPC_ID);
  if (Array.isArray(rm.readyIds)) rm.readyIds = rm.readyIds.filter((id) => id !== NPC_ID);
  renderHgPill();
  renderHgRoomList();
}

/* NPC 차례는 사람보다 조금 빠르게 넘긴다 */
function npcHgTuneTurn(rm) {
  if (!rm || !rm.active) return;
  const cur = rm.players[rm.turnIdx];
  if (cur && cur.id === NPC_ID && !cur.out) {
    const want = Date.now() + 2100;
    if (!rm.turnEndsAt || rm.turnEndsAt > want) rm.turnEndsAt = want;
  }
}

/* ============================================ 매 프레임 */
function updateNpc(dt, t) {
  if (!npc.root) return;
  const now = performance.now();
  if (npc.waveCd > 0) npc.waveCd = Math.max(0, npc.waveCd - dt);
  if (npc.danceCd > 0) npc.danceCd = Math.max(0, npc.danceCd - dt);
  if (npc.throwCd > 0) npc.throwCd = Math.max(0, npc.throwCd - dt);
  if (npc.throwT > 0) npc.throwT = Math.max(0, npc.throwT - dt);
  if (npc.hitT > 0) npc.hitT = Math.max(0, npc.hitT - dt);
  if (npc.reactIn > 0) {
    npc.reactIn -= dt;
    if (npc.reactIn <= 0) npcStartReact(npc.reactKind);
  }
  if (npc.faceT > 0) npc.faceT = Math.max(0, npc.faceT - dt);
  if (npc.waveT >= 0) {
    npc.waveT += dt;
    if (npc.waveT >= WAVE_DUR) npc.waveT = -1;
  }
  if (npc.danceT >= 0) {
    npc.danceT += dt;
    npc.noteAcc += dt;
    if (npc.noteAcc >= 0.3) {
      npc.noteAcc = 0;
      spawnDanceNotes(npc.root.position.clone(), 1);
    }
    if (npc.danceT >= DANCE_DUR) npc.danceT = -1;
  }
  /* 예약해 둔 눈덩이 던지기 */
  if (npc.throwIn > 0) {
    npc.throwIn -= dt;
    if (npc.throwIn <= 0) {
      npc.throwIn = 0;
      npcThrowSnowball(npc.throwTarget);
      npc.throwTarget = null;
    }
  }

  /* --- 🦌 루돌프 썰매에 동승 중이면 AI 대신 2번 자리에 붙어 있는다 --- */
  if (npcRideStep(dt, t)) return;

  /* --- 랜덤 행동 AI: 위치·자세를 여기서 정한다 (이동·충돌은 npcWalkTo 안에서) --- */
  npcBrainStep(dt, t);
  const p = npc.root.position;
  if (!Number.isFinite(p.x) || !Number.isFinite(p.z)) { p.set(NPC_HOME_X, groundHeight(NPC_HOME_X, NPC_HOME_Z) + 0.01, NPC_HOME_Z); }
  p.y = groundHeight(p.x, p.z) + (npcPose.y || 0) + (npcB.onCake ? npcCakeLift(p.x, p.z) : 0) + 0.01;
  npc.moving = !!npcPose.moving;
  npc.speed = npcPose.speed || 0;
  npc.sitting = !!npcPose.sitting;
  npc.kind = npcPose.kind;
  npc.mode = npcPose.moving ? 'patrol' : 'act';

  /* --- 시선 (앉거나 출 때는 조금 더 빨리 몸을 돌린다) --- */
  if (npc.faceT > 0) npc.faceT = Math.max(0, npc.faceT - dt);
  const yawRate = (npcPose.kind === 'sit' || npcPose.kind === 'dance' || npcPose.kind === 'duck' || npcPose.kind === 'snowfight') ? 11 : 8;
  if (npcPose.kind === 'jump') npc.yaw = npcPose.yaw;
  else {
    const aimYaw = npc.faceT > 0 ? npc.targetYaw : npcPose.yaw;
    let dyaw = angDiff(npc.yaw, aimYaw) * (1 - Math.exp(-yawRate * dt));
    /* 🦌 2026-12-19 — 걷는 중에 방향이 휙 뒤집혀도 제자리서 빙글빙글 돌지 않게 회전 속도에 상한(12 rad/s) */
    if (npcPose.kind === 'walk') {
      const cap = 12 * dt;
      if (dyaw > cap) dyaw = cap; else if (dyaw < -cap) dyaw = -cap;
    }
    npc.yaw += dyaw;
  }
  if (npcPose.kind === 'angel') {
    npc.root.rotation.order = 'YXZ';
    npc.root.rotation.y = npc.yaw;
    npc.root.rotation.x = -Math.PI / 2;
    npc.root.rotation.z = 0;
  } else {
    if (npc.root.rotation.x !== 0) { npc.root.rotation.order = 'XYZ'; npc.root.rotation.x = 0; }
    npc.root.rotation.y = npc.yaw;
  }

  /* --- 💃 춤 세기·박자·회전을 한 곳에서 부드럽게 이어 간다 (npcDanceVis) ---
     · 세기(up)는 춤 자세가 켜지고 꺼질 때 지수 곡선으로 오르내린다. 다시 추기 시작해도(따라 추기 재시작) 1 근처를 유지.
     · 박자(cyc)는 이어 추는 동안 계속 흐르고, 완전히 쉬었다가 다시 시작할 때만 0으로.
     · 스타일 0 빙글빙글(spin)은 끝날 때 남은 각도를 다음 한 바퀴(2π 배수)까지 마저 돌아 자연스럽게 멈춘다. */
  {
    const dv = npcDanceVis;
    const dancingNow = npcPose.kind === 'dance';
    const TAU = Math.PI * 2;
    if (dancingNow) {
      if (GD.on) {
        /* 💃 전원 군무 — 모든 밤비와 같은 박자(gdBeatSec)·같은 스타일·같은 회전각 */
        dv.style = gdStyleNow();
        dv.cyc = gdBeatSec();
        dv.spin = gdBeatSec() * 5.2;
      } else {
        if (dv.up < 0.02) dv.cyc = 0;
        dv.style = ((npcPose.danceStyle | 0) % 3 + 3) % 3;
        dv.cyc += dt;
        dv.spin += dt * 5.2 * dv.up;
      }
    } else {
      if (dv.up > 0.0005) dv.cyc += dt;
      /* 스타일 0 빙글빙글 마무리 — 시작한 한 바퀴는 다음 2π 배수에서 멈춘다.
         🦌 2026-12-19 — 예전에는 걷기·다른 행동으로 넘어간 뒤에도 남은 각도를 1.2 rad/s 로
         몇 초씩 이어 돌아서, "걸어갈 때 빙글빙글 도는" 것처럼 보였다.
         이제는 멈춰 서 있을 때만 여유 있게 마무리하고, 걷거나 다른 동작을 시작하면
         아주 짧게(최대 ~0.3초) 정리해 몸을 걷는 방향으로 곧장 돌려놓는다. */
      if (dv.style === 0 && dv.spin > 0) {
        /* 🦌 2026-12-19 — 종료 조건 수정: 예전엔 Math.ceil((spin + 1e-3)/TAU) 라서 2π 배수에
           딱 닿는 순간 +1e-3 때문에 '그 다음 바퀴'가 또 생겨 영원히 멈추지 않았다
           (춤 한 번 추고 나면 걷는 내내 몸이 계속 빙글빙글 돌던 원인).
           이제 배수에 닿으면 rem 이 0 이 되어 멈춘다. */
        const nextTurn = Math.ceil(dv.spin / TAU - 1e-6) * TAU;
        const rem = nextTurn - dv.spin;
        if (rem > 1e-4) {
          const quickSettle = npcPose.kind === 'walk' || npcPose.kind === 'jump' || npcPose.moving
            || npcPose.kind === 'wave' || npcB.act === 'greet' || npcB.act === 'reactdance';
          const rate = quickSettle
            ? Math.max(rem * 16, 18)                                                     // 걷기·인사 시작 — 빠르게 정리
            : Math.max(2.4, Math.min(6.5, 5.2 * dv.up + 2.4, rem * 9));                 // 서 있을 때 — 천천히
          dv.spin += Math.min(rem, dt * rate);
          if (nextTurn - dv.spin <= 1e-4) dv.spin = nextTurn;    // 한 바퀴 마침 — 2π 배수에서 딱 멈춘다
        }
      }
    }
    dv.up += ((dancingNow ? 1 : 0) - dv.up) * (1 - Math.exp(-(dancingNow ? 8.0 : 5.0) * dt));
    if (!dancingNow && dv.up < 0.004) dv.up = 0;
    npcPose.danceUp = dv.up;
    npcPose.dance = dv.up;
    npcPose.danceSpin = dv.spin;
  }

  /* --- 애니메이션 (다른 밤비와 같은 animateDeer 옵션을 그대로 쓴다) --- */
  if (npc.deer.skewer) npc.deer.skewer.visible = false;
  if (npc.deer.snowInHand) npc.deer.snowInHand.visible = (Math.max(npc.throwT, npcPose.throwT || 0) > 0.22);
  const triggeredDance = npc.danceT >= 0 ? Math.min(1, npc.danceT / DANCE_DUR) : 0;
  /* 계속 이어 추는 춤(npcPose.kind==='dance')은 진행도 대신 세기(danceAmt)를 넘긴다 —
     진행도가 1 에 닿아도 세기가 0 으로 떨어지지 않는다. 그 외 반응 춤(danceT)은 예전처럼 진행도로. */
  const visDancing = npcDanceVis.up > 0.0005;
  const dancing = visDancing ? 1 : triggeredDance;
  const danceAmt = visDancing ? npcDanceVis.up : undefined;
  animateDeer(npc.deer, dt, t, {
    moving: npc.moving, speed: npc.speed,
    roasting: false, roastT: 0,
    sitting: !!npcPose.sitting,
    angel: npcPose.kind === 'angel',
    throwing: Math.max(npc.throwT, npcPose.throwT || 0),
    waving: waveAmountOf(npc.waveT),
    dancing,
    danceAmt,
    danceT: GD.on ? gdBeatSec() : undefined,
    hit: npc.hitT > 0 ? npc.hitT / HIT_DUR : 0,
    jumping: !!npcPose.jumping,
    crouch: npcPose.crouch || 0,
    /* 2026-12-18 — ⛸️ 스케이트 활주 자세 */
    skating: npcPose.kind === 'skate',
    skateLean: npcPose.lean || 0,
    skateGlide: clamp((npcPose.speed || 0) / 9, 0, 1),
    /* 📺 2026-12-23 pm5 — 전광판 소파 응원: 앉아서 응원봉을 살랑살랑 (0.5 → 연속 흔들기) */
    stickShake: (npcTvCheer.on && npcB.phase === 'act' && npcB.act === 'sit') ? 0.5 : 0,
    stickSide: (npc.deer.lightstick && npc.deer.lightstick.visible) ? (npc.deer._stickSide || 'R') : 'R',
  });
  /* ⛸️ 스케이트 — 커브 방향으로 몸을 기울이고, 춤이 끝난 뒤에도 기울기가 남지 않게 */
  if (npcPose.kind === 'skate' && npc.deer.rig) {
    npc.deer.rig.rotation.z = -(npcPose.lean || 0) * 0.3;
    npc.deer.rig.rotation.x = 0.05;
  }
  /* 춤 종류별 몸통 회전 — 실제 밤비의 dance.style 0·1·2 와 같은 세 가지 춤.
     animateDeer 의 춤 몸짓(팔·머리·콩콩) 위에 겹쳐 쓰고, 종류가 바뀌거나 끝날 때도
     짧은 지수 곡선으로 부드럽게 따라가 서로 튀지 않는다. */
  if (npc.deer.rig) {
    const rig = npc.deer.rig;
    const dv = npcDanceVis;
    const spinEnding = dv.style === 0 && dv.spin > 0 && Math.abs(angDiff(0, dv.spin)) > 1e-4;
    let tx = 0, ty = 0, tz = 0;
    if (dv.up > 0.0005 || spinEnding) {
      const c = dv.cyc, up = dv.up;
      if (dv.style === 0) {                // 빙글빙글 도는 춤
        ty = dv.spin;
        tz = Math.sin(c * 10) * 0.14 * up;
      } else if (dv.style === 1) {         // 좌우로 흔들며 콩콩
        tz = Math.sin(c * 9.5) * 0.36 * up;
      } else if (dv.up > 0.0005) {         // 앞뒤로 까딱이며 흔드는 춤
        tx = Math.sin(c * 11.0) * 0.28 * up;
        ty = Math.sin(c * 5.5) * 0.45 * up;
      }
    }
    const kRot = 1 - Math.exp(-18 * dt);
    dv.rx += (tx - dv.rx) * kRot;
    dv.rz += (tz - dv.rz) * kRot;
    /* 몸통 좌우 회전(rY)은 한 바퀴씩 돌아가는 것도, 종류가 바뀠 때 제자리로 돌아오는 것도
       초당 6.5rad 을 넘지 않게 — 빙글빙글(5.2rad/s)은 그대로 따라가고, 
       회전 → 좌우 흔들기 같은 종류 전환도 휙 돌지 않고 부드럽게 돈다 */
    let turn = angleLerp(dv.ry, ty, kRot) - dv.ry;
    /* 🦌 2026-12-19 — 걷기·점프로 넘어가면 남은 회전을 빠르게 정리한다 (걸으며 빙글빙글 방지) */
    const walkSettle = npcPose.kind === 'walk' || npcPose.kind === 'jump' || npcPose.moving
      || npcPose.kind === 'wave' || npcB.act === 'greet' || npcB.act === 'reactdance';
    const maxTurn = (walkSettle ? 22 : 6.5) * dt;
    if (turn > maxTurn) turn = maxTurn;
    else if (turn < -maxTurn) turn = -maxTurn;
    dv.ry += turn;
    const live = dv.up > 0.0005 || spinEnding || Math.abs(dv.rx) > 0.003 || Math.abs(dv.rz) > 0.003 || Math.abs(angDiff(0, dv.ry)) > 0.003;
    if (live) {
      rig.rotation.x = dv.rx;
      rig.rotation.y = dv.ry;
      rig.rotation.z = dv.rz;
    } else if (dv.spin !== 0 || dv.ry !== 0 || dv.rx !== 0 || dv.rz !== 0) {
      /* 다 식은 뒤에는 다음 춤을 0 에서 다시 시작할 수 있게 정리 (지금 회전값은 이미 0 묶음) */
      dv.spin = 0; dv.ry = 0; dv.rx = 0; dv.rz = 0;
    }
  }
  npcUpdateDuckProp(dt);

  /* --- 코·광원 반짝임 --- */
  if (npc.halo) npc.halo.material.opacity = 0.40 + Math.sin(t * 1.5) * 0.10;
  if (npc.noseGlow) npc.noseGlow.material.opacity = 0.36 + Math.sin(t * 3.1) * 0.16;
  if (npc.noseMat) npc.noseMat.emissiveIntensity = 0.78 + Math.sin(t * 3.1) * 0.18;

  /* --- 대기 대사: 가까이 머무는 밤비에게 이따금 먼저 --- */
  const nearForIdle = Math.hypot(player.pos.x - p.x, player.pos.z - p.z) < NPC_IDLE_NEAR;
  if (nearForIdle && npc.reactIn <= 0 && npc.waveT < 0 && npc.danceT < 0 && !bubbles.some((b) => b.host === npc.root)) {
    npc.idleT += dt;
    if (npc.idleT >= NPC_IDLE_EVERY) {
      npc.idleT = 0;
      const kstHour = new Date(Date.now() + 9 * 3600000).getUTCHours();
      const isNight = kstHour >= 22 || kstHour < 4;
      const pool = isNight ? [...NPC_IDLE_MSGS, NPC_IDLE_NIGHT_MSG] : NPC_IDLE_MSGS;
      const m = pool[npc.msgIdx.idle % pool.length];
      npc.msgIdx.idle += 1;
      npcSay(m, 3.0);
    }
  } else if (!nearForIdle) {
    npc.idleT = 0;
  }
}


/* 눈오리 경기장 쪽으로 눈덩이를 던질 때의 조준점 (던질 때마다 조금씩 다른 자리) */
function npcArenaThrowTarget(i) {
  const base = world.duckArenaPos || new THREE.Vector3(34, 0, 24);
  const a = -0.55 + (i % 3) * 0.55;
  return new THREE.Vector3(base.x + Math.sin(a) * 4.4, base.y + 0.25, base.z + Math.cos(a) * 3.4);
}


/* 장한음이 만든 눈오리 — world 레코드를 건드리지 않는 장식용 소품(모든 기기에서 같은 자리) */
let npcDuckProp = null;
const npcDuckFx = { t: -1, baseY: 0 };

function npcBuildDuckProp() {
  const g = new THREE.Group();
  const snow = new THREE.MeshStandardMaterial({ color: 0xfbfdff, roughness: 0.78 });
  const body = new THREE.Mesh(new THREE.SphereGeometry(0.225, 16, 12), snow);
  body.position.set(0, 0.19, -0.02);
  body.scale.set(1, 0.86, 1.3);
  body.castShadow = true;
  g.add(body);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.152, 14, 12), snow);
  head.position.set(0, 0.41, 0.13);
  head.castShadow = true;
  g.add(head);
  const beak = new THREE.Mesh(new THREE.ConeGeometry(0.072, 0.16, 10), new THREE.MeshStandardMaterial({ color: 0xffa63c, roughness: 0.55 }));
  beak.position.set(0, 0.392, 0.28);
  beak.rotation.x = Math.PI / 2;
  g.add(beak);
  const eyeMat = new THREE.MeshStandardMaterial({ color: 0x2a2a33, roughness: 0.45 });
  for (const sx of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.026, 8, 8), eyeMat);
    eye.position.set(sx * 0.066, 0.44, 0.23);
    g.add(eye);
  }
  for (const sx of [-1, 1]) {
    const wing = new THREE.Mesh(new THREE.SphereGeometry(0.115, 12, 10), snow);
    wing.position.set(sx * 0.2, 0.21, -0.02);
    wing.scale.set(0.5, 0.7, 1.15);
    g.add(wing);
  }
  g.visible = false;
  scene.add(g);
  return g;
}

function npcSpawnDuckProp(x, z, rot) {
  if (!npcDuckProp) npcDuckProp = npcBuildDuckProp();
  const y = groundHeight(x, z);
  npcDuckProp.position.set(x, y, z);
  npcDuckProp.rotation.set(0, rot, 0);
  npcDuckProp.visible = true;
  npcDuckProp.scale.setScalar(0.001);
  npcDuckFx.t = 0;
  npcDuckFx.baseY = y;
}

function npcUpdateDuckProp(dt) {
  if (!npcDuckProp || npcDuckFx.t < 0) return;
  npcDuckFx.t += dt;
  const t = npcDuckFx.t;
  if (t < 9.5) {
    const pop = t < 0.42 ? 0.25 + 0.75 * (1 - Math.pow(1 - t / 0.42, 3)) : 1;
    npcDuckProp.scale.setScalar(pop);
    npcDuckProp.position.y = npcDuckFx.baseY + Math.sin(Math.min(1, t / 0.42) * Math.PI) * 0.12;
  } else if (t < 10.6) {
    const k = 1 - (t - 9.5) / 1.1;
    npcDuckProp.scale.set(Math.max(0.01, k), Math.max(0.01, k * 0.55), Math.max(0.01, k));
    npcDuckProp.position.y = npcDuckFx.baseY - 0.04 * (1 - k);
  } else {
    npcDuckProp.visible = false;
    npcDuckFx.t = -1;
  }
}

buildNpc();

/* ------------------------------------------------------------------ 눈덩이 */
const snowballGeo = new THREE.SphereGeometry(0.105, 12, 10);
const snowballMat = new THREE.MeshStandardMaterial({ color: 0xfcfdff, roughness: 0.55 });
/* 황금 눈덩이 — 정각 선물찾기 당첨 버프 21분 동안 이 재질로 날아간다 */
const snowballGoldMat = new THREE.MeshStandardMaterial({
  color: 0xffd45e, roughness: 0.24, metalness: 0.85,
  emissive: new THREE.Color(0xffab1f), emissiveIntensity: 0.55,
});
const snowballGoldGeo = new THREE.SphereGeometry(0.15, 14, 12);
/* 황금 눈덩이 메시 — 금빛 구슬 + 주위에 금빛 후광 */
function makeGoldBallMesh() {
  const mesh = new THREE.Mesh(snowballGoldGeo, snowballGoldMat);
  try {
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: goldTex, color: 0xffd479, transparent: true, opacity: 0.9,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    halo.scale.set(1.05, 1.05, 1);
    mesh.add(halo);
  } catch (e) {}
  return mesh;
}
const snowballs = [];
const throwDir = new THREE.Vector3();

function throwSnowball() {
  if (state.intro || roast.active) return;
  if (state.throwCooldown > 0) return;
  if (!sf.active && snowCount < 1) {
    toast('눈송이가 없어요 — 눈밭을 걸으며 ❄️ 를 모아 보세요!', 2600);
    return;
  }
  state.throwCooldown = 0.34;
  state.throwT = 0.34;
  if (!sf.active) addSnow(-1);

  const fx = Math.sin(player.yaw), fz = Math.cos(player.yaw);
  const aimY = state.riding ? -0.14 : 0.14;
  throwDir.set(fx, aimY, fz).normalize();
  player.targetYaw = player.yaw;

  const start = player.pos.clone();
  start.y += state.riding ? 1.15 : 0.95;
  start.addScaledVector(throwDir, 0.55);

  const vel = throwDir.clone().multiplyScalar(state.riding ? 21.0 : 17.5);
  const goldBall = isGoldBuff();
  const mesh = goldBall ? makeGoldBallMesh() : new THREE.Mesh(snowballGeo, snowballMat);
  mesh.position.copy(start);
  mesh.castShadow = true;
  scene.add(mesh);
  snowballs.push({ mesh, vel, life: 3.2, gold: goldBall, trail: 0 });
  bumpProfile('throws');
  if (goldBall) bumpProfile('goldThrows');
  playThrowSfx();
  broadcast('snowball', {
    x: +start.x.toFixed(2), y: +start.y.toFixed(2), z: +start.z.toFixed(2),
    vx: +vel.x.toFixed(2), vy: +vel.y.toFixed(2), vz: +vel.z.toFixed(2),
    gold: goldBall || undefined,
  });
  if (snowballs.length > 16) {
    const old = snowballs.shift();
    scene.remove(old.mesh);
  }
  if (typeof npcMaybeThrow === 'function') npcMaybeThrow(player.pos);   // 장한음도 같이 던져 본다
  deer.snowInHand.visible = true;
  setTimeout(() => { if (!roast.active) deer.snowInHand.visible = false; }, 120);
}

/* 다른 밤비가 던진 눈뭉치 */
function spawnRemoteSnowball(p) {
  if (typeof p.x !== 'number' || typeof p.y !== 'number' || typeof p.z !== 'number') return;
  const goldBall = !!p.gold;
  const mesh = goldBall ? makeGoldBallMesh() : new THREE.Mesh(snowballGeo, snowballMat);
  mesh.position.set(p.x, p.y, p.z);
  scene.add(mesh);
  snowballs.push({
    mesh, life: 3.2, remote: true, gold: goldBall, trail: 0,
    vel: new THREE.Vector3(Number(p.vx) || 0, Number(p.vy) || 0, Number(p.vz) || 0),
  });
  if (snowballs.length > 22) {
    const old = snowballs.shift();
    scene.remove(old.mesh);
  }
}

/* ------------------------------------------------------------------ 파티클 */
const PMAX = 480;
const pPos = new Float32Array(PMAX * 3);
const pVel = new Float32Array(PMAX * 3);
const pLife = new Float32Array(PMAX);
for (let i = 0; i < PMAX; i++) pPos[i * 3 + 1] = -999;
const pGeo = new THREE.BufferGeometry();
pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
const pPoints = new THREE.Points(pGeo, new THREE.PointsMaterial({
  size: 0.13, map: flakeTexture(), color: 0xffffff, transparent: true, opacity: 0.95,
  depthWrite: false, blending: THREE.AdditiveBlending,
}));
pPoints.frustumCulled = false;
scene.add(pPoints);
let pHead = 0;

function flakeTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.5, 'rgba(235,245,255,.8)');
  gr.addColorStop(1, 'rgba(230,242,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function burst(pos, n = 16, spread = 3.2, up = 2.4) {
  for (let i = 0; i < n; i++) {
    const idx = pHead++ % PMAX;
    pPos[idx * 3] = pos.x;
    pPos[idx * 3 + 1] = pos.y;
    pPos[idx * 3 + 2] = pos.z;
    const th = Math.random() * Math.PI * 2;
    const ph = Math.random() * Math.PI;
    const sp = spread * (0.35 + Math.random() * 0.75);
    pVel[idx * 3] = Math.cos(th) * Math.sin(ph) * sp;
    pVel[idx * 3 + 1] = Math.abs(Math.cos(ph)) * sp * 0.7 + up * (0.3 + Math.random() * 0.7);
    pVel[idx * 3 + 2] = Math.sin(th) * Math.sin(ph) * sp;
    pLife[idx] = 0.5 + Math.random() * 0.6;
  }
}

function updateParticles(dt) {
  let any = false;
  for (let i = 0; i < PMAX; i++) {
    if (pLife[i] <= 0) continue;
    any = true;
    pLife[i] -= dt;
    pVel[i * 3 + 1] -= 7.5 * dt;
    pPos[i * 3] += pVel[i * 3] * dt;
    pPos[i * 3 + 1] += pVel[i * 3 + 1] * dt;
    pPos[i * 3 + 2] += pVel[i * 3 + 2] * dt;
    if (pLife[i] <= 0 || pPos[i * 3 + 1] < groundHeight(pPos[i * 3], pPos[i * 3 + 2]) - 0.2) {
      pLife[i] = 0;
      pPos[i * 3 + 1] = -999;
    }
  }
  if (any) pGeo.attributes.position.needsUpdate = true;
  updateSnowfall(dt);
}

/* ------------------------------------------------------------------ 광장 상시 눈내림 (12/19~21 집중 눈내림) */
function heavySnowActive() {
  try {
    if (IS_ADMIN) return true;
    const kst = new Date(Date.now() + 9 * 3600 * 1000);
    const key = kst.getUTCFullYear() * 10000 + (kst.getUTCMonth() + 1) * 100 + kst.getUTCDate();
    return key >= 20261219 && key <= 20261221;
  } catch (e) { return false; }
}
const SNOWFALL_N = 960;
const SNOWFALL_BASE = 460;
const sfPos = new Float32Array(SNOWFALL_N * 3);
const sfSpd = new Float32Array(SNOWFALL_N);
const sfPh = new Float32Array(SNOWFALL_N);
for (let i = 0; i < SNOWFALL_N; i++) {
  sfPos[i * 3] = (Math.random() - 0.5) * 56;
  sfPos[i * 3 + 1] = 0.2 + Math.random() * 19;
  sfPos[i * 3 + 2] = (Math.random() - 0.5) * 56;
  sfSpd[i] = 1.05 + Math.random() * 1.25;
  sfPh[i] = Math.random() * Math.PI * 2;
}
const sfGeo = new THREE.BufferGeometry();
sfGeo.setAttribute('position', new THREE.BufferAttribute(sfPos, 3));
const sfMat = new THREE.PointsMaterial({
  size: 0.24,
  map: flakeTexture(),
  color: 0xf4faff,
  transparent: true,
  opacity: 0.85,
  depthWrite: false,
  alphaTest: 0.02,
});
const sfPoints = new THREE.Points(sfGeo, sfMat);
sfPoints.frustumCulled = false;
scene.add(sfPoints);

let sfTime = 0;
function updateSnowfall(dt) {
  sfTime += dt;
  const heavy = heavySnowActive();
  const count = heavy ? SNOWFALL_N : SNOWFALL_BASE;
  sfGeo.setDrawRange(0, count);
  sfMat.size = heavy ? 0.32 : 0.24;
  sfMat.opacity = heavy ? 0.94 : 0.85;
  const px = (typeof player !== 'undefined' && player && player.pos) ? player.pos.x : 0;
  const pz = (typeof player !== 'undefined' && player && player.pos) ? player.pos.z : 0;
  for (let i = 0; i < count; i++) {
    const idx = i * 3;
    sfPos[idx] += Math.sin(sfTime * 0.9 + sfPh[i]) * (heavy ? 0.45 : 0.35) * dt;
    sfPos[idx + 1] -= sfSpd[i] * (heavy ? 1.15 : 1.0) * dt;
    sfPos[idx + 2] += Math.cos(sfTime * 0.75 + sfPh[i]) * (heavy ? 0.36 : 0.28) * dt;
    if (sfPos[idx + 1] < 0.08 || Math.abs(sfPos[idx] - px) > 30 || Math.abs(sfPos[idx + 2] - pz) > 30) {
      sfPos[idx] = px + (Math.random() - 0.5) * 54;
      sfPos[idx + 1] = sfPos[idx + 1] < 0.08 ? (18.5 + Math.random() * 2) : (0.5 + Math.random() * 19);
      sfPos[idx + 2] = pz + (Math.random() - 0.5) * 54;
    }
  }
  sfGeo.attributes.position.needsUpdate = true;
}

/* ------------------------------------------------------------------ 눈송이 모으기 · 눈사람 */
const SNOW_MAX = 30;
/* 모은 눈송이 수 — 새로고침·재접속해도 그대로 이어진다 (wc_snowflakes_v1) */
const LS_SNOWFLAKES = 'wc_snowflakes_v1';
let snowCount = (() => {
  try {
    const v = Number(localStorage.getItem(LS_SNOWFLAKES));
    if (Number.isFinite(v) && v >= 0) return Math.min(30, Math.max(0, Math.round(v)));
  } catch (e) {}
  return 5;
})();
function saveSnowCount() {
  try { localStorage.setItem(LS_SNOWFLAKES, String(snowCount)); } catch (e) {}
}
const snowPillEl = $('snow-pill');
const snowCountEl = $('snow-count');
const snowBadgeEl = $('snow-badge');
const btnSnowman = $('btn-snowman');
const snowmanCntEl = $('snowman-count');
const btnDismount = $('dismount-btn');
if (snowCountEl) snowCountEl.textContent = String(snowCount);

const snowflakeTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 96;
  const g = c.getContext('2d');
  g.translate(48, 48);
  g.lineCap = 'round';
  g.strokeStyle = 'rgba(255,255,255,.96)';
  for (let i = 0; i < 6; i++) {
    g.save();
    g.rotate((i / 6) * Math.PI * 2);
    g.lineWidth = 5;
    g.beginPath(); g.moveTo(0, -3); g.lineTo(0, -34); g.stroke();
    g.lineWidth = 3.4;
    g.beginPath(); g.moveTo(0, -19); g.lineTo(-9, -28); g.stroke();
    g.beginPath(); g.moveTo(0, -19); g.lineTo(9, -28); g.stroke();
    g.beginPath(); g.moveTo(0, -30); g.lineTo(-6, -36); g.stroke();
    g.beginPath(); g.moveTo(0, -30); g.lineTo(6, -36); g.stroke();
    g.restore();
  }
  const gr = g.createRadialGradient(0, 0, 0, 0, 0, 16);
  gr.addColorStop(0, 'rgba(225,246,255,.95)');
  gr.addColorStop(1, 'rgba(200,236,255,0)');
  g.fillStyle = gr;
  g.beginPath(); g.arc(0, 0, 16, 0, 7); g.fill();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();
const snowHaloTex = flakeTexture();

const flakes = [];
const FLAKE_COUNT = 22;

function flakeSpot() {
  for (let n = 0; n < 26; n++) {
    const a = Math.random() * Math.PI * 2;
    const r = 6 + Math.random() * 23;
    const x = Math.cos(a) * r, z = -4 + Math.sin(a) * r;
    if (Math.hypot(x + 16.5, z + 17) < 8.5) continue;   // 오두막
    if (Math.hypot(x - 10.6, z - 1.6) < 3.2) continue;   // 모닥불
    if (Math.hypot(x + 21.5, z - 7) < 3.4) continue;    // 썰매
    return new THREE.Vector3(x, groundHeight(x, z), z);
  }
  return new THREE.Vector3(6, groundHeight(6, 8), 8);
}

function placeFlake(f) {
  const p = flakeSpot();
  f.baseY = p.y + 0.82;
  f.grp.position.set(p.x, f.baseY, p.z);
  f.grp.visible = true;
  f.alive = true;
  f.t = Math.random() * 3;
  f.phase = Math.random() * Math.PI * 2;
}

function buildFlakes() {
  for (let i = 0; i < FLAKE_COUNT; i++) {
    const grp = new THREE.Group();
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: snowHaloTex, color: 0xa9d8ff, transparent: true, opacity: 0.3,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    halo.scale.set(1.55, 1.55, 1);
    grp.add(halo);
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({
      map: snowflakeTex, color: 0xe6f6ff, transparent: true, opacity: 0.96,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    spr.scale.set(0.52, 0.52, 1);
    grp.add(spr);
    scene.add(grp);
    const f = { grp, spr, halo, alive: false, t: 0, phase: 0, baseY: 0, wait: 0 };
    placeFlake(f);
    flakes.push(f);
  }
}

function updateFlakes(dt) {
  for (const f of flakes) {
    if (!f.alive) {
      f.wait -= dt;
      if (f.wait <= 0) placeFlake(f);
      continue;
    }
    f.t += dt;
    f.grp.position.y = f.baseY + Math.sin(f.t * 1.8 + f.phase) * 0.13;
    f.spr.material.rotation = f.t * 0.5 + f.phase;
    const sc = 0.5 + Math.sin(f.t * 3.1 + f.phase) * 0.045;
    f.spr.scale.set(sc, sc, 1);
    f.halo.material.opacity = 0.2 + Math.max(0, Math.sin(f.t * 2.4 + f.phase)) * 0.24;
    if (!state.intro && !state.riding) {
      const dx = f.grp.position.x - player.pos.x;
      const dz = f.grp.position.z - player.pos.z;
      if (dx * dx + dz * dz < 1.45) collectFlake(f);
    }
  }
}

function collectFlake(f) {
  f.alive = false;
  f.grp.visible = false;
  f.wait = 4.5 + Math.random() * 4.5;
  addSnow(1, f.grp.position.clone());
}

function addSnow(n, at) {
  const before = snowCount;
  snowCount = clamp(snowCount + n, 0, SNOW_MAX);
  saveSnowCount();
  if (at && n > 0) {
    burst(at, 6, 1.3, 1.6);
    floatText('+1 ❄️', at);
  }
  if (n > 0) playPickSfx();
  paintSnow(true);
  if (n > 0 && before < SNOW_MAX && snowCount >= SNOW_MAX) {
    toast('❄️ 눈송이 30개를 모았어요! 눈사람 버튼을 눌러 보세요 ⛄', 3200);
  }
}

let snowBtnOn = false;
let snowmanOn = false;
let snowmanLabel = '';
/* 눈사람 버튼 — 늘 보이고, 모인 눈송이 수만큼 진행률을 보여 준다 */
let snowmanCabShown = null;
function refreshSnowmanBtn() {
  if (!btnSnowman) return;
  const inCab = !!state.inCabin || !!window.__concInHall;
  /* 매 프레임 같은 스타일을 다시 쓰면 모바일 사파리에서 스타일 재계산이 생긴다 — 바뀔 때만 */
  if (snowmanCabShown !== inCab) {
    snowmanCabShown = inCab;
    btnSnowman.disabled = inCab;
    btnSnowman.style.opacity = inCab ? '0.35' : '';
    btnSnowman.style.pointerEvents = inCab ? 'none' : '';
  }
  const ready = !inCab && snowCount >= SNOW_MAX;
  const txt = (snowCount >= SNOW_MAX && !inCab) ? '만들기!' : `${snowCount}/${SNOW_MAX}`;
  if (txt !== snowmanLabel) {
    snowmanLabel = txt;
    if (snowmanCntEl) snowmanCntEl.textContent = txt;
  }
  if (ready !== snowmanOn) {
    snowmanOn = ready;
    btnSnowman.classList.toggle('ready', ready);
    btnSnowman.classList.toggle('dim', !ready);
  }
}

function paintSnow(bump = false) {
  if (snowCountEl) snowCountEl.textContent = String(snowCount);
  if (snowBadgeEl) {
    snowBadgeEl.textContent = String(snowCount);
    snowBadgeEl.classList.toggle('empty', snowCount < 1);
    if (bump) {
      snowBadgeEl.classList.remove('pop');
      void snowBadgeEl.offsetWidth;
      snowBadgeEl.classList.add('pop');
    }
  }
  if (btnSnow) btnSnow.classList.toggle('empty', snowCount < 1);
  if (snowPillEl) snowPillEl.classList.toggle('full', snowCount >= SNOW_MAX);
  refreshSnowmanBtn();
}

function makePlayerSnowman(x, z, rot, scarf, nick, mine, species, opt = {}) {
  [x, z] = clampOutOfTvNoSnowZone(x, z);
  /* 종(species) 뒤에 _gold 가 붙어 있으면 황금 눈사람 — DB·방송 모두 이 문자열 그대로 오간다.
     기존 클라이언트는 모르는 값이면 밤비로 그리므로 이전 화면도 깨지지 않는다. */
  const rawSp = String(species || 'deer');
  const isGold = !!opt.gold || /_gold$/.test(rawSp);
  const baseSp = rawSp.replace(/_gold$/, '') || 'deer';
  const g = world.addSnowman({ x, z, rot, scarf, mine, species: baseSp, gold: isGold });
  if (!g) return null;
  const rec = world.snowmen[world.snowmen.length - 1] || null;
  if (rec) {
    rec.info = { x: +Number(x).toFixed(2), z: +Number(z).toFixed(2), rot: +Number(rot || 0).toFixed(3), scarf, nick: String(nick || '밤비즈').slice(0, 12), species: rawSp };
    rec.shared = !!opt.shared;
    rec.gold = isGold;
  }
  /* ⛄ 2026-12-19 윤승 님 "눈사람에도 고깔모자씌우ㅜ줘" — 생일 모드면 새로 만든 눈사람에도 고깔모자 */
  try {
    const hat = snowmanPartyHatOf(g);
    if (hat) hat.visible = !!(BDAY && BDAY.applied);
    /* 2026-12-23 pm6 — 산타모자(ALL_SANTA_DEFAULT)는 새로 만드는 눈사람에도 바로 */
    const sh = snowmanSantaHatOf(g);
    if (sh) sh.visible = !!ALL_SANTA_DEFAULT;
  } catch (e) {}
  /* 눈사람 이름표는 사람 이름표와 달리 주변 네모 틀을 두지 않는다(2026-12-11)
     — 눈사람이 많을 때 사람 이름표와 헷갈리지 않게, 이모지를 붙인 글씨만 외곽선 위에 띄운다. */
  const nickTx = String(nick || '밤비즈').slice(0, 12);
  const label = isGold
    ? makeLabel(`✨ ${nickTx}의 황금 눈사람`, { wide: true, gold: true, plain: true, maxLen: 22 })
    : makeLabel(`⛄ ${nickTx}`, { plain: true, snowman: true, maxLen: 15 });
  if (isGold) {
    /* 이름이 길어도 이름표가 지나치게 넓어지지 않게 폭을 4.4m 로 묶는다 */
    const asp = label.userData.aspect || 5.4;
    const h = Math.min(0.58, 4.4 / asp);
    label.scale.set(h * asp, h, 1);
    label.position.y = 2.42;
  } else {
    const asp = label.userData.aspect || 3.8;
    const h = Math.min(0.52, 2.9 / asp);
    label.scale.set(h * asp, h, 1);
    label.position.y = 2.16;
  }
  g.add(label);
  if (!opt.silent) {
    const at = new THREE.Vector3(x, groundHeight(x, z) + 1.1, z);
    burst(at, 24, 3.0, 2.4);
  }
  return rec;
}

/* ---------------------------------------------- 내 눈사람·눈오리를 기기에 저장 (24시간 유지) */
const LS_SNOWMEN = 'wc_my_snowmen_v1';
const LS_DUCKS = 'wc_my_snowducks_v1';
const LS_MAX = 40;
const SNOW_TTL_MS = 24 * 60 * 60 * 1000;
/* 2026-12-20 윤승 님 — "당분간은 눈사람안없어지게해주라"
   true 인 동안에는 시간이 지나도 눈사람·눈오리(눈하트)가 자동으로 녹아 사라지지 않는다.
   (기기 저장 복원 · 서버 로드 · 주기적 sweepOldSnow 모두 시간 제한 없음)
   다시 24시간 자동 소멸로 되돌리려면 이 값만 false 로 바꾸면 된다. */
const SNOW_KEEP_FOREVER = true;

/* 기기별 영구 식별자 — 서버에 올라간 눈사람이 '내 것'인지 알아보는 데 쓴다 */
const LS_OWNER = 'wc_owner_id_v1';
let myOwnerId = '';
try {
  myOwnerId = localStorage.getItem(LS_OWNER) || '';
  if (!myOwnerId) {
    myOwnerId = 'o' + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
    localStorage.setItem(LS_OWNER, myOwnerId);
  }
} catch (e) {
  myOwnerId = 'o' + Math.random().toString(36).slice(2, 12);
}

/* 이미 장면에 세운 눈사람·눈오리의 id — 기기 저장·서버 조회·실시간 방송이 겹쳐도 한 번만 세운다 */
const knownSnowIds = new Set();

function lsLoad(key) {
  try {
    const a = JSON.parse(localStorage.getItem(key) || '[]');
    if (!Array.isArray(a)) return [];
    if (SNOW_KEEP_FOREVER) return a.filter((e) => !!e);
    const now = Date.now();
    return a.filter((e) => e && (!e.createdAt || (now - Number(e.createdAt) < SNOW_TTL_MS)));
  } catch (e) { return []; }
}
function lsSave(key, arr) {
  try { localStorage.setItem(key, JSON.stringify((arr || []).slice(-LS_MAX))); } catch (e) {}
}
function newSnowId(pre) { return pre + Date.now().toString(36) + Math.random().toString(36).slice(2, 5); }

function rememberSnowman(rec, data, id) {
  if (!rec) return null;
  const now = Date.now();
  const entry = {
    id: id || newSnowId('s'),
    x: +Number(data.x).toFixed(2), z: +Number(data.z).toFixed(2),
    rot: +Number(data.rot || 0).toFixed(3),
    scarf: Number(data.scarf) || 0,
    nick: String(data.nick || myNick).slice(0, 12),
    species: data.species || myStyleState.species,
    ownerId: myOwnerId,
    createdAt: now,
  };
  rec.snowId = entry.id;
  rec.createdAt = now;
  rec.ownerId = myOwnerId;
  knownSnowIds.add(entry.id);
  const list = lsLoad(LS_SNOWMEN);
  list.push(entry);
  lsSave(LS_SNOWMEN, list);
  pushSnowRemote('snowman', entry);      // 기기 저장과 동시에 서버에도 (12시간)
  return entry;
}

function forgetSnowman(rec) {
  if (!rec || !rec.snowId) return;
  const id = rec.snowId;
  lsSave(LS_SNOWMEN, lsLoad(LS_SNOWMEN).filter((e) => !e || e.id !== id));
}

function rememberDuck(rec, data) {
  if (!rec) return null;
  const now = Date.now();
  const entry = {
    id: newSnowId('d'),
    x: +Number(data.x).toFixed(2), z: +Number(data.z).toFixed(2),
    rot: +Number(data.rot || 0).toFixed(3),
    species: data.species || (rec.gold ? 'duck_gold' : 'duck'),
    ownerId: myOwnerId,
    createdAt: now,
  };
  rec.duckId = entry.id;
  rec.createdAt = now;
  rec.ownerId = myOwnerId;
  knownSnowIds.add(entry.id);
  const list = lsLoad(LS_DUCKS);
  list.push(entry);
  lsSave(LS_DUCKS, list);
  pushSnowRemote('duck', entry);       // 기기 저장과 동시에 서버에도 (12시간)
  return entry;
}

function forgetDuck(rec) {
  if (!rec || !rec.duckId) return;
  const id = rec.duckId;
  lsSave(LS_DUCKS, lsLoad(LS_DUCKS).filter((e) => !e || e.id !== id));
}

/* id로 기기 저장에서 지운다 — 다른 기기에서 치운 내 눈사람·눈오리까지 */
function forgetSnowId(id) {
  if (!id) return;
  lsSave(LS_SNOWMEN, lsLoad(LS_SNOWMEN).filter((e) => !e || e.id !== id));
  lsSave(LS_DUCKS, lsLoad(LS_DUCKS).filter((e) => !e || e.id !== id));
}

/* 페이지에 다시 들어오면 저장된 내 눈사람·눈오리를 조용히 되살린다 (12시간 이내 것만)
   opt.onlyMissing = 서버에서 이미 받아온 것 말고, 서버에 못 올라간 내 것만 */
function restoreMySnow(opt = {}) {
  const now = Date.now();
  const onlyMissing = !!opt.onlyMissing;
  const pushMissing = [];
  const kept = [];
  lsLoad(LS_SNOWMEN).forEach((e) => {
    if (!e || !isFinite(e.x) || !isFinite(e.z)) return;
    if (!e.createdAt) e.createdAt = now;
    if (!SNOW_KEEP_FOREVER && now - Number(e.createdAt) >= SNOW_TTL_MS) return;
    if (e.id && knownSnowIds.has(e.id)) { kept.push(e); return; }
    const rec = makePlayerSnowman(
      Number(e.x), Number(e.z), Number(e.rot) || 0,
      Number(e.scarf) || SCARF_COLORS[0], e.nick || myNick, true, e.species || 'deer', { silent: true }
    );
    if (!rec) return;
    rec.snowId = e.id;
    rec.createdAt = Number(e.createdAt);
    rec.ownerId = e.ownerId || myOwnerId;
    rec.shared = false;      // rtJoined 되면 다른 밤비에게 한 번 알린다
    if (e.id) knownSnowIds.add(e.id);
    kept.push(e);
    if (onlyMissing) pushMissing.push(['snowman', e]);
  });
  lsSave(LS_SNOWMEN, kept);

  const keptD = [];
  lsLoad(LS_DUCKS).forEach((e) => {
    if (!e || !isFinite(e.x) || !isFinite(e.z)) return;
    if (!e.createdAt) e.createdAt = now;
    if (!SNOW_KEEP_FOREVER && now - Number(e.createdAt) >= SNOW_TTL_MS) return;
    if (e.id && knownSnowIds.has(e.id)) { keptD.push(e); return; }
    const rec = spawnSnowDuck(Number(e.x), Number(e.z), Number(e.rot) || 0, true, false, false, { silent: true, species: e.species });
    if (!rec) return;
    rec.duckId = e.id;
    rec.createdAt = Number(e.createdAt);
    rec.ownerId = e.ownerId || myOwnerId;
    rec.shared = false;
    if (e.id) knownSnowIds.add(e.id);
    keptD.push(e);
    if (onlyMissing) pushMissing.push(['duck', e]);
  });
  lsSave(LS_DUCKS, keptD);

  /* 서버에 못 올라간 내 것들은 이번에 다시 올려 본다 */
  if (onlyMissing) pushMissing.forEach(([kind, e]) => pushSnowRemote(kind, e));
}

/* 입장해서 실시간에 붙으면, 아직 알리지 않은 내 눈사람·눈오리를 한 번만 공유 */
let mySnowShared = false;
function shareMySnowOnce() {
  if (mySnowShared || !rtJoined) return;
  mySnowShared = true;
  (world.snowmen || []).forEach((rec) => {
    if (!rec.mine || rec.shared || rec.melting != null || !rec.info) return;
    rec.shared = true;
    broadcast('snowman', { ...(rec.snowId ? { id: rec.snowId } : {}), ownerId: rec.ownerId || myOwnerId, ...rec.info });
  });
  (world.ducks || []).forEach((rec) => {
    if (!rec.mine || rec.shared || rec.melting != null) return;
    rec.shared = true;
    broadcast('snowduck', {
      ...(rec.duckId ? { id: rec.duckId } : {}),
      ownerId: rec.ownerId || myOwnerId,
      ...(rec.info || { x: +rec.center.x.toFixed(2), z: +rec.center.z.toFixed(2), rot: +rec.homeRot.toFixed(3) }),
    });
  });
}

function buildMySnowman() {
  if (state.intro) return;
  if (state.riding || roast.active) return;
  if (snowCount < SNOW_MAX) {
    toast(`눈밭을 걸어 눈송이 30개를 모으면 내 눈사람을 만들 수 있어요! (현재 ${snowCount}/${SNOW_MAX})`, 3000);
    return;
  }
  const hadMaxSnowmen = (world.snowmen || []).filter((s) => s.melting == null && s.mine).length >= SNOWMAN_CAP;
  const goldBuff = isGoldBuff();
  /* 황금 눈사람은 '이번 판(라운드)'당 1개 — 예전엔 광장에 내 황금 눈사람이 있으면 막았는데,
     이제는 몇 시간 뒤 새 정각 판에서 또 당첨되면 이전 황금 눈사람이 아직 남아 있어도 하나 더 만들 수 있다.
     (전체 눈사람 5개 상한은 makePlayerSnowman · trimSnowmen 이 그대로 지킨다) */
  const goldRound = goldBuff ? goldBuffRoundKey() : '';
  if (goldBuff && goldRoundUsed(goldRound)) {
    toast('✨ 황금 눈사람은 한 판에 1개까지! 다음 정각 판에서 또 당첨되면 하나 더 만들 수 있어요', 3600);
    return;
  }
  const fx = Math.sin(player.yaw), fz = Math.cos(player.yaw);
  const x = player.pos.x + fx * 2.1;
  const z = player.pos.z + fz * 2.1;
  if (window.__concInHall || isInConcertNoSnowZone(x, z) || isInConcertNoSnowZone(player.pos.x, player.pos.z)) {
    toast('🎤 콘서트장 안에는 눈사람을 만들 수 없어요! 광장에서 만들어 주세요 ⛄', 2600);
    return;
  }
  if (isInTvNoSnowZone(x, z) || isInTvNoSnowZone(player.pos.x, player.pos.z)) {
    toast('📺 전광판 관람석 구역에는 눈사람을 만들 수 없어요! 차단봉 밖에서 만들어 주세요 ⛄', 3000);
    return;
  }
  const rot = player.yaw;
  const scarf = SCARF_COLORS[myStyleState.scarf];
  snowCount -= SNOW_MAX;
  saveSnowCount();
  paintSnow();
  const speciesOut = goldBuff ? myStyleState.species + '_gold' : myStyleState.species;
  const rec = makePlayerSnowman(x, z, rot, scarf, myNick, true, speciesOut, { gold: goldBuff });
  if (rec) {
    /* 장한음도 옆에서 같이 눈사람을 만든다 */
    if (typeof npcStartMimic === 'function') npcStartMimic('snowman', player.pos);
    if (goldBuff) { rec.goldRound = goldRound; markGoldRoundUsed(goldRound); }   // 이번 판 황금 눈사람 몫 사용
    bumpProfile('snowmen');
    if (goldBuff) bumpProfile('goldSnowmen');
    const entry = rememberSnowman(rec, { x, z, rot, scarf, nick: myNick, species: speciesOut });
    trimSnowmen();
    rec.shared = !!rtJoined;      // 지금 브로드캐스트로 알린다 (연결 전이면 입장 후 한 번)
    broadcast('snowman', {
      ...(entry ? { id: entry.id } : {}), ownerId: myOwnerId,
      x, z, rot, scarf, nick: myNick, species: speciesOut,
    });
    if (goldBuff) {
      spawnGoldFx(new THREE.Vector3(x, groundHeight(x, z) + 1.2, z), 26);
    }
  }
  playPopSfx();
  const madeCnt = (world.snowmen || []).filter((s) => s.melting == null && s.mine).length;
  const leftCnt = Math.max(0, SNOWMAN_CAP - madeCnt);
  if (hadMaxSnowmen) {
    /* 예전에는 같은 문구를 위쪽 관리자 배너와 아래 토스트에 두 번 띄워 중복이었다 — 아래 토스트 한 곳에만 */
    toast('⛄ 눈사람은 최대 10개까지만 만들 수 있어요! 처음 만든 눈사람은 자동으로 녹아요', 3600);
  } else {
    if (goldBuff) {
      toast('✨ 황금 눈사람을 만들었어요!', 3400);
    } else {
      toast(leftCnt > 0
        ? `⛄ 눈사람이 뿅! (${madeCnt}/${SNOWMAN_CAP} · ${leftCnt}개 남았어요)`
        : `⛄ 눈사람이 뿅! (${madeCnt}/${SNOWMAN_CAP} · 다 만들었어요!)`, 3200);
    }
  }
}

/* ------------------------------------------------------------------ 마시멜로 */
const GOLD_AT = 6.2;        // 노릇노릇 — 이때부터 손에 든 마시멜로를 눌러 먹을 수 있어요
const SLIGHT_BURN_AT = 10.2;
const roast = { active: false, t: 0, limit: 16, ready: false };
const eat = { active: false, t: 0, dur: 1.5 };
const C_WHITE = new THREE.Color(0xfff6e8);
const C_GOLD = new THREE.Color(0xf0bf7e);
const C_BROWN = new THREE.Color(0xc07a3a);
const C_DARK = new THREE.Color(0x6b3d1c);
const C_BURNT = new THREE.Color(0x241812);

function resetMarshColor() {
  if (deer.marshMat) {
    deer.marshMat.color.copy(C_WHITE);
    deer.marshMat.emissiveIntensity = 0;
  } else if (deer.marsh) {
    deer.marsh.material.color.copy(C_WHITE);
  }
  if (deer.marsh) deer.marsh.visible = true;
}

function nearestFirePos() {
  const list = (world.fires && world.fires.length) ? world.fires : [world.firePos];
  let best = list[0], bestD = Infinity;
  for (const f of list) {
    const d = dist2(player.pos, f);
    if (d < bestD) { bestD = d; best = f; }
  }
  return best;
}

function startRoast() {
  if (roast.active || eat.active || state.riding) return;
  const fp = nearestFirePos();
  if (dist2(player.pos, fp) > 7.0) return;
  roast.active = true;
  roast.t = 0;
  roast.ready = false;
  state.mode = 'roast';
  resetMarshColor();
  deer.skewer.visible = true;
  deer.snowInHand.visible = false;
  player.targetYaw = Math.atan2(fp.x - player.pos.x, fp.z - player.pos.z);
  roastEl.classList.add('show');
  roastEl.classList.remove('ready', 'tapable');
  hintEl.classList.remove('show');
  actionsEl.classList.add('roasting');
  ctxFire.querySelector('.lbl').textContent = '그만 굽기';
  ctxFire.classList.remove('ready');
  toast('모닥불 앞에서 마시멜로 꼬치를 손에 들고 구워요 🔥🍡', 2600);
  playRoastStartSfx();
  /* 장한음도 옆에 와서 같이 구워 먹는다 */
  if (typeof npcStartMimic === 'function') npcStartMimic('roast', player.pos);
}

function finishRoast(auto = false) {
  if (!roast.active) return;
  const t = roast.t;
  roast.active = false;
  roast.ready = false;
  state.mode = 'walk';
  deer.skewer.visible = false;
  roastEl.classList.remove('show', 'ready', 'tapable');
  actionsEl.classList.remove('roasting');
  ctxFire.querySelector('.lbl').textContent = '마시멜로 굽기';
  ctxFire.classList.remove('ready');

  let msg, pts = 0;
  if (t < 2.6) { msg = '아직 하얗고 딱딱해요… 조금만 더!'; }
  else if (t < GOLD_AT) { msg = '촉촉하게 데워졌어요 🙂'; pts = 4; }
  else if (t < SLIGHT_BURN_AT) { msg = '노릇노릇, 완벽하게 구웠어요! 🍡'; pts = 10; }
  else if (t < 13.6) { msg = '살짝 탔지만 바삭해요'; pts = 3; }
  else { msg = '숯덩이가 됐어요… 🥲'; }
  if (auto && pts === 0) msg = '마시멜로가 새까맣게 탔어요…';
  if (pts) { state.score += pts; }
  toast(msg, 3000);
  resetMarshColor();
}

/* 다 구운 마시멜로를 냠냠 — 클릭/탭에서 부른다 */
function eatMarshmallow() {
  if (!roast.active || eat.active) return false;
  if (!roast.ready) {
    toast('아직 하얘요! 노릇해질 때까지 조금만 더 구워요 🍡', 2000);
    return false;
  }
  const t = roast.t;
  const pos = new THREE.Vector3();
  deer.root.updateMatrixWorld(true);
  deer.marsh.getWorldPosition(pos);
  deer._eatFrom = null;   // animateDeer가 이번 프레임에 직접 계산

  let pts, msg;
  if (t < SLIGHT_BURN_AT) { pts = 12; msg = '노릇한 마시멜로 냠냠! 🍡💕'; }
  else if (t < 13.6) { pts = 7; msg = '바삭한 마시멜로 냠냠! 🍡✨'; }
  else { pts = 3; msg = '살짝 탄 마시멜로도 냠냠 🍡'; }
  state.score += pts;

  roast.active = false;
  roast.ready = false;
  state.mode = 'walk';
  eat.active = true;
  eat.t = 0;
  deer.skewer.visible = false;   // 꼬치는 먹는 동안 사라지고, 입으로 마시멜로가 날아간다
  roastEl.classList.remove('show', 'ready', 'tapable');
  actionsEl.classList.remove('roasting');
  ctxFire.querySelector('.lbl').textContent = '마시멜로 굽기';
  ctxFire.classList.remove('ready');

  spawnHearts(pos, 11);
  spawnGoldFx(pos, 8);
  floatText('냠!', pos.clone().add(new THREE.Vector3(0, 0.35, 0)));
  playEatSfx();
  toast(msg, 2800);
  return true;
}

function updateEat(dt) {
  if (!eat.active) return;
  eat.t += dt;
  if (eat.t >= eat.dur) {
    eat.active = false;
    eat.t = 0;
    roast.t = 0;
    deer._eatFrom = null;
    if (deer.eatMarsh) deer.eatMarsh.visible = false;
    resetMarshColor();
  }
}

function updateRoast(dt) {
  if (!roast.active) return;
  roast.t += dt;
  const t = roast.t;
  const k = Math.min(t / roast.limit, 1);
  roastFill.style.width = (k * 100).toFixed(1) + '%';

  const ready = t >= GOLD_AT;
  if (ready !== roast.ready) {
    roast.ready = ready;
    roastEl.classList.toggle('ready', ready);
    roastEl.classList.toggle('tapable', ready);
    ctxFire.classList.toggle('ready', ready);
    ctxFire.querySelector('.lbl').textContent = ready ? '냠냠 먹기' : '그만 굽기';
    if (ready) {
      playGoldenSfx();
      toast('노릇노릇 다 구웠어요! 마시멜로를 눌러서 냠냠 🍡', 2800);
    }
  }

  if (t < 2.6) roastStage.textContent = '하얀 마시멜로 · 지글지글';
  else if (t < GOLD_AT) roastStage.textContent = '말랑말랑 · 조금 더!';
  else if (t < SLIGHT_BURN_AT) roastStage.textContent = '노릇노릇! 눌러서 냠냠 🍡';
  else if (t < 13.6) roastStage.textContent = '살짝 탄 향 · 서둘러요';
  else roastStage.textContent = '까맣게 타고 있어요…!';

  const mat = deer.marshMat ? deer.marshMat.color : deer.marsh.material.color;
  if (t < 6.2) mat.lerpColors(C_WHITE, C_GOLD, clamp(t / 6.2, 0, 1));
  else if (t < SLIGHT_BURN_AT) mat.lerpColors(C_GOLD, C_BROWN, (t - 6.2) / 4);
  else if (t < 13.6) mat.lerpColors(C_BROWN, C_DARK, (t - SLIGHT_BURN_AT) / 3.4);
  else mat.lerpColors(C_DARK, C_BURNT, clamp((t - 13.6) / 2.4, 0, 1));

  if (t >= roast.limit) finishRoast(true);
}

/* ------------------------------------------------------------------ 썰매 */
const ride = {
  active: false, speed: 0, dir: new THREE.Vector3(), yaw: 0,
  time: 0, spray: 0, turn: 0, flatT: 0, sled: null,
};
let sledReturnTimer = 0;
const RIDE_R = 57;

/* 가까이 있는 썰매 찾기 (3대 중 아무거나) */
function nearestSled(maxD = 4.2) {
  const list = world.sleds || (world.sled ? [world.sled] : []);
  let best = null, bestD = maxD;
  for (const s of list) {
    if (!s.group.visible || s.riding) continue;
    const d = dist2(player.pos, s.group.position);
    if (d < bestD) { bestD = d; best = s; }
  }
  return best;
}

function startSled() {
  playSleighBellSfx();
  if (ride.active || roast.active) return;
  const s = nearestSled(4.2);
  if (!s) return;

  ride.active = true;
  ride.sled = s;
  s.riding = true;
  state.riding = true;
  state.mode = 'ride';
  ride.speed = 1.4;
  ride.time = 0;
  ride.turn = 0;
  ride.flatT = 0;
  ride.flyT = 0;
  ride.boostT = 0;
  ride.flyMax = 3.0;
  ride.yaw = s.homeRot;
  ride.dir.set(Math.sin(ride.yaw), 0, Math.cos(ride.yaw)).normalize();
  player.pos.copy(s.group.position);
  player.pos.y = s.group.position.y;
  player.yaw = Math.atan2(ride.dir.x, ride.dir.z);
  player.targetYaw = player.yaw;
  s.group.position.copy(player.pos);
  s.group.rotation.y = player.yaw;
  actionsEl.classList.add('riding');
  hideContexts();
  toast('썰매 출발! 조이스틱 좌우(또는 A/D·←/→)로 방향을 꺾어요 🛷', 3200);
}

function endSled() {
  playSleighBellSfx();
  if (!ride.active) return;
  ride.active = false;
  state.riding = false;
  state.mode = 'walk';
  ride.turn = 0;
  ride.flyT = 0;
  ride.boostT = 0;
  actionsEl.classList.remove('riding');
  deer.root.rotation.z = 0;
  player.pos.y = groundHeight(player.pos.x, player.pos.z);
  player.targetYaw = player.yaw;
  const s = ride.sled || world.sled;
  ride.sled = null;
  if (!s) return;
  s.riding = false;
  const g = s.group;
  g.visible = false;
  clearTimeout(sledReturnTimer);
  sledReturnTimer = setTimeout(() => {
    g.position.copy(s.home);
    g.rotation.set(0, s.homeRot, 0);
    g.visible = true;
    burst(s.home.clone().add(new THREE.Vector3(0, 0.4, 0)), 18, 2.2, 1.6);
    toast('썰매가 다시 언덕 위로 올라갔어요', 2200);
  }, 2400);
  toast('썰매 한 번, 시원했어요! ❄️', 2600);
}

function updateRide(dt) {
  if (!ride.active) return;
  ride.time += dt;

  /* 좌우 조향 입력 — 조이스틱 · A/D · ←/→ */
  let steer = 0;
  if (stick.id !== null || Math.abs(stick.x) > 0.01) steer += stick.x;
  if (keys.left) steer -= 1;
  if (keys.right) steer += 1;
  steer = clamp(steer, -1, 1);
  ride.turn = lerp(ride.turn, steer, 1 - Math.exp(-10 * dt));

  const eps = 0.8;
  const x = player.pos.x, z = player.pos.z;
  const gx = (groundHeight(x + eps, z) - groundHeight(x - eps, z)) / (2 * eps);
  const gz = (groundHeight(x, z + eps) - groundHeight(x, z - eps)) / (2 * eps);
  const slope = Math.hypot(gx, gz);

  // 손을 놓으면 언덕 아래쪽으로 아주 약하게만 흘러간다 (조작이 묻히지 않게)
  if (Math.abs(ride.turn) < 0.12 && slope > 0.03) {
    const downYaw = Math.atan2(-gx, -gz);
    ride.yaw = angleLerp(ride.yaw, downYaw, 1 - Math.exp(-0.5 * dt));
  }

  // 조향 — 속도와 상관없이 즉각적이고 안정적으로 (약 2.4 rad/s)
  ride.yaw -= ride.turn * 2.4 * dt;

  // 광장 경계 — 밖으로 향할 때만 안쪽으로 부드럽게 돌린다
  let hx = Math.sin(ride.yaw), hz = Math.cos(ride.yaw);
  const cx = player.pos.x, cz = player.pos.z + 4;
  const rad0 = Math.hypot(cx, cz);
  if (rad0 > RIDE_R - 3) {
    const nx = cx / (rad0 || 1), nz = cz / (rad0 || 1);
    const outward = hx * nx + hz * nz;
    if (outward > 0.05) {
      const inYaw = Math.atan2(-nx, -nz);
      const push = clamp((rad0 - (RIDE_R - 3)) / 3.5, 0, 1) * clamp(outward, 0, 1);
      ride.yaw = angleLerp(ride.yaw, inYaw, 1 - Math.exp(-(0.8 + 3.4 * push) * dt));
      hx = Math.sin(ride.yaw); hz = Math.cos(ride.yaw);
    }
  }
  // 트리·오두막 같은 큰 장애물 — 그쪽으로 달릴 때만 피한다
  const dTree = Math.hypot(player.pos.x, player.pos.z + 4);
  if (dTree < 4.6 && (-hx * player.pos.x - hz * (player.pos.z + 4)) / (dTree || 1) > 0.1) {
    const away = Math.atan2(player.pos.x, player.pos.z + 4);
    ride.yaw = angleLerp(ride.yaw, away, 1 - Math.exp(-4.5 * dt));
    hx = Math.sin(ride.yaw); hz = Math.cos(ride.yaw);
  }
  const dCabin = Math.hypot(player.pos.x + 16.5, player.pos.z + 17);
  if (dCabin < 7.6 && (-hx * player.pos.x - hz * (player.pos.z + 4)) / (dCabin || 1) > 0.1) {
    const away = Math.atan2(player.pos.x + 16.5, player.pos.z + 17);
    ride.yaw = angleLerp(ride.yaw, away, 1 - Math.exp(-4.5 * dt));
    hx = Math.sin(ride.yaw); hz = Math.cos(ride.yaw);
  }

  const slopeAlong = gx * hx + gz * hz;   // +면 오르막

  /* 출발 직후 1초는 천천히 — 조이스틱으로 방향을 잡을 틈을 준다 */
  /* 출발 직후 1초는 천천히 — 조이스틱으로 방향을 잡을 틈을 준다 */
  const warm = clamp(ride.time / 1.1, 0, 1);
  const easeW = warm * warm * (3 - 2 * warm);
  const push = 0.5 + 2.6 * easeW;
  if ((ride.boostT || 0) > 0) {
    ride.boostT = Math.max(0, ride.boostT - dt);
    ride.speed += 14 * dt;
    ride.speed = clamp(ride.speed, 1.2, 13.5);
  } else {
    ride.speed += (-slopeAlong * 16 * (0.3 + 0.7 * easeW) + push - ride.speed * 0.95) * dt;
    ride.speed = clamp(ride.speed, 1.2, 8.0);
  }

  player.pos.x += hx * ride.speed * dt;
  player.pos.z += hz * ride.speed * dt;

  // 안전장치 — 경계/트리 밖으로 밀려나지 않게
  const rx = player.pos.x, rz = player.pos.z + 4;
  const rr = Math.hypot(rx, rz);
  if (rr > RIDE_R) {
    const kk = RIDE_R / rr;
    player.pos.x = rx * kk;
    player.pos.z = rz * kk - 4;
  }
  const dTreeNow = Math.hypot(player.pos.x, player.pos.z + 4);
  if (dTreeNow < 3.8) {
    const kk = 3.8 / Math.max(dTreeNow, 1e-3);
    player.pos.x *= kk;
    player.pos.z = (player.pos.z + 4) * kk - 4;
  }
  let flyY = 0;
  let flyPitch = 0;
  if ((ride.flyT || 0) > 0) {
    ride.flyT = Math.max(0, ride.flyT - dt);
    const u = 1 - ride.flyT / (ride.flyMax || 3.0);
    flyY = Math.sin(u * Math.PI) * 5.2;
    flyPitch = -Math.cos(u * Math.PI) * 0.28;
    ride.flatT = 0;
    if (Math.random() < dt * 26) {
      const sp = player.pos.clone();
      sp.x += (Math.random() - 0.5) * 0.7;
      sp.z += (Math.random() - 0.5) * 0.7;
      burst(sp, 1, 1.1, 1.2);
    }
  } else {
    resolveWorldCollision(player.pos, 0.58);
  }

  player.pos.y = groundHeight(player.pos.x, player.pos.z) + 0.28 + flyY;
  player.yaw = Math.atan2(hx, hz);
  player.targetYaw = player.yaw;
  ride.dir.set(hx, 0, hz);

  deer.root.position.copy(player.pos);
  deer.root.rotation.y = player.yaw;
  deer.root.rotation.z = -ride.turn * 0.2 + Math.sin(ride.time * 9) * 0.05;

  const sledG = ride.sled ? ride.sled.group : world.sled.group;
  sledG.visible = true;
  sledG.position.set(player.pos.x, player.pos.y - 0.16, player.pos.z);
  sledG.rotation.y = player.yaw;
  sledG.rotation.z = -ride.turn * 0.24 + Math.sin(ride.time * 9) * 0.05;
  sledG.rotation.x = flyY > 0.05 ? flyPitch : -Math.atan(slopeAlong) * 0.6;

  // 눈보라 — 속도가 붙거나 크게 꺾을 때 발자국처럼 튄다
  ride.spray -= dt;
  if ((ride.speed > 4 || Math.abs(ride.turn) > 0.55) && ride.spray <= 0) {
    ride.spray = 0.045;
    const p = player.pos.clone();
    p.y -= 0.15;
    const rxv = Math.cos(player.yaw), rzv = -Math.sin(player.yaw);
    p.x += rxv * ride.turn * 0.9 - hx * 0.9;
    p.z += rzv * ride.turn * 0.9 - hz * 0.9;
    burst(p, 3, 1.4, 1.6);
  }

  // 카메라 — 드래그 중·직후가 아니면 썰매 뒤를 부드럽게 따라간다
  if (pointers.size === 0 && manualCamT <= 0) {
    view.yaw = angleLerp(view.yaw, Math.atan2(-hx, -hz), 1 - Math.exp(-3.2 * dt));
  }
  view.pitch = lerp(view.pitch, 0.34, 1 - Math.exp(-2 * dt));
  view.dist = lerp(view.dist, 10.5, 1 - Math.exp(-1.6 * dt));

  if (slope < 0.03 && ride.speed < 4.8) ride.flatT += dt; else ride.flatT = 0;
  if (ride.time > 1.0 && (ride.flatT > 1.0 || ride.time > 42)) endSled();
}

function angleLerp(a, b, t) {
  let d = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (d < -Math.PI) d += Math.PI * 2;
  return a + d * t;
}

function angDiff(a, b) {
  let d = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (d < -Math.PI) d += Math.PI * 2;
  return d;
}

/* ------------------------------------------- 🦌 루돌프 등 말타기 · 2인 동승 하늘 한 바퀴 비행
   2026-12-17 윤승 님
     · "루돌프 위에 내가 말타듯 타고 썰매를 날아다니는건 가능해?"
     · "친구랑 둘이서도 타게 ㅋㅋ" · "대신이때는 운전은못하고" · "그냥 한바퀴날아다니게"
   · 언덕 눈썰매(🛷 썰매 타기 · startSled/updateRide)는 그대로 두고 루돌프 썰매만 바꾼다.
   · 1번 자리 = 루돌프 등 안장(말타기 자세), 2번 자리 = 뒤쪽 썰매 좌석.
     혼자 타면 1번만 차고, 1번이 차 있을 때 다른 밤비가 다가와 타면 2번에 동승한다.
   · 타면 운전(조이스틱·WASD)은 잠기고, 마을 한 바퀴(약 45초)를 자동으로 날아 제자리에 내린다.
     카메라 드래그(둘러보기)는 그대로 된다. 하차 버튼은 언제든 누를 수 있다.
   · 실시간: 타는 사람이 pos 브로드캐스트에 { i: 썰매 번호, s: 자리, t: 비행 경과초 } 를 실어 보내고,
     모든 화면이 같은 경로 함수로 썰매 자세를 다시 계산해 하늘을 나는 썰매와 두 사람을 함께 그린다. */
const rudRide = {
  active: false, sled: null, seat: 1, t: 0,
  bellT: 0, spray: 0, spark: 0, camSaved: null,
};
const RUD_NEAR = 5.0;          // 지상 썰매 — 이 안에 들면 탑승 창
const RUD_JOIN_R = 15.0;       // 비행 중 썰매 — 지상 투영이 이 안에 들면 동승 창
const RUD_WALK_R = 62.5;       // 착지 자리 계산용 (걷기 경계와 같은 값)
const RUD_UP = 2.3;            // 이륙
const RUD_CRUISE = 40.0;       // 한 바퀴 순항
const RUD_DOWN = 2.8;          // 착지
const RUD_TOTAL = RUD_UP + RUD_CRUISE + RUD_DOWN;   // 약 45초

/* 비행 경로 — 마을을 크게 한 바퀴(2026-12-17 윤승 님 "중간에 두번정도 급커브하는데 크게 한바퀴 돌게해줘")
   [x, z, 지면 위 높이(m)] — 시계방향 단일 선회. 경유지는 13m 간격으로 고르게 놓아
   경로 전체의 곡률이 0.05(1/m) 이하, 최대 선회 0.37rad/s(약 21°/s)로 균일하다(급커브·S자·안쪽 유턴 없음).
   오두막(지붕 15m 상공) → 북쪽 스케이트장 → 트리·왕눈사람 외곽 → 콘서트장 → 투표판/남쪽 광장 → 출발지 */
const RUD_LOOP = [
  [-25.23,  -3.23, 12.4],   // 출발 — 서쪽 썰매 언덕 북쪽 사면
  [-23.30, -11.69, 13.8],
  [-20.77, -20.01, 15.0],   // 오두막 지붕 바로 위 (지붕 9.9m → 5m 위)
  [-17.83, -28.15, 14.2],   // 오두막 북쪽 설원
  [-14.43, -36.14, 13.9],
  [-10.17, -43.68, 13.7],   // 스케이트장 남서 진입
  [ -4.68, -50.40, 13.5],
  [  2.06, -55.77, 13.5],   // 북쪽 스케이트장 한복판
  [  9.98, -59.31, 13.7],
  [ 18.50, -60.48, 13.4],   // 빙판 북동쪽 끝
  [ 27.03, -59.04, 13.4],
  [ 34.72, -55.07, 13.5],   // 동쪽 설원
  [ 40.89, -49.01, 13.6],
  [ 45.17, -41.49, 13.3],   // 트리2 북동 외곽
  [ 47.45, -33.19, 13.5],
  [ 47.84, -24.54, 13.6],   // 메인 트리·트리2 동쪽 외곽
  [ 46.59, -15.98, 13.7],
  [ 44.06,  -7.66, 13.5],   // 왕눈사람 동쪽 외곽
  [ 40.79,   0.39, 13.4],
  [ 37.13,   8.24, 13.5],   // 콘서트장 데크 앞
  [ 33.09,  15.94, 13.5],
  [ 29.08,  23.63, 13.5],   // 콘서트장 남서
  [ 24.92,  31.22, 13.5],
  [ 19.94,  38.31, 13.6],   // 모닥불 옆
  [ 13.75,  44.41, 13.4],
  [  6.34,  48.86, 13.5],   // 머리색 투표판 위
  [ -2.04,  50.93, 13.5],
  [-10.57,  49.92, 13.8],   // 남쪽 광장
  [-18.09,  45.72, 14.1],
  [-23.63,  39.05, 14.3],   // 서쪽 숲
  [-26.89,  31.07, 14.5],
  [-28.17,  22.54, 13.6],   // 썰매 언덕 남쪽 사면
  [-27.95,  13.84, 12.4],
  [-26.79,   5.26, 12.4],   // 언덕 마루 → 출발지로
];

/* 자리 — 썰매 그룹의 로컬 좌표(스케일 1.18 은 좌표에 이미 반영하지 않고 곱해서 쓴다) */
const RUD_SEAT_LOCAL = [
  new THREE.Vector3(0, 0.64, 1.72),    // 1번 — 루돌프 등 안장 위(말타기)
  new THREE.Vector3(0, 0.36, -0.46),   // 2번 — 썰매 뒤쪽 좌석
];

const rudFlights = [];    // 썰매 번호 → { t, active, netT, netAt, trailT }
const rudSeats = [];      // 썰매 번호 → { 1: 밤비 id, 2: 밤비 id }
const _rudPoseA = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, roll: 0 };
const _rudPoseB = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, roll: 0 };
const _rudSeatV = new THREE.Vector3();
let rudPath = null;

/* 썰매 레코드에 번호를 붙인다 (world.sleds 순서는 항상 같다 — 화면마다 같은 번호) */
function rudInitSleds() {
  const list = world.sleds || [];
  for (let i = 0; i < list.length; i++) {
    const s = list[i];
    if (s.idx == null) s.idx = i;
    if (!rudFlights[i]) rudFlights[i] = { t: 0, active: false, netT: null, netAt: 0, trailT: 0 };
    if (!rudSeats[i]) rudSeats[i] = { 1: null, 2: null };
  }
}
function rudFlightFor(i) {
  rudInitSleds();
  if (!rudFlights[i]) rudFlights[i] = { t: 0, active: false, netT: null, netAt: 0, trailT: 0 };
  return rudFlights[i];
}

/* ------------------------------------------------ 경로(스플라인) 표 만들기 — 한 번만 */
function rudPathBuild() {
  if (rudPath) return rudPath;
  const N = RUD_LOOP.length;
  const SUB = 26;
  const raw = [];
  for (let i = 0; i < N * SUB; i++) {
    const u = i / (N * SUB);
    const x = ((u % 1) + 1) % 1 * N;
    const k = Math.floor(x), f = x - k;
    const p0 = RUD_LOOP[(k - 1 + N) % N], p1 = RUD_LOOP[k % N];
    const p2 = RUD_LOOP[(k + 1) % N], p3 = RUD_LOOP[(k + 2) % N];
    const f2 = f * f, f3 = f2 * f;
    const cr = (a, b, c, d) => 0.5 * (2 * b + (-a + c) * f + (2 * a - 5 * b + 4 * c - d) * f2 + (-a + 3 * b - 3 * c + d) * f3);
    raw.push({
      x: cr(p0[0], p1[0], p2[0], p3[0]),
      z: cr(p0[1], p1[1], p2[1], p3[1]),
      y: groundHeight(cr(p0[0], p1[0], p2[0], p3[0]), cr(p0[1], p1[1], p2[1], p3[1])) + cr(p0[2], p1[2], p2[2], p3[2]),
    });
  }
  /* 닫힌 폴리라인 전체 길이 */
  let total = 0;
  for (let i = 0; i < raw.length; i++) {
    const a = raw[i], b = raw[(i + 1) % raw.length];
    total += Math.hypot(b.x - a.x, b.z - a.z);
  }
  /* 일정 간격(약 0.6m)으로 다시 떠서 속도가 고른 경로로 만든다 */
  const n = Math.max(24, Math.round(total / 0.6));
  const stepLen = total / n;
  const pts = [];
  let seg = 0, along = 0;
  for (let k = 0; k < n; k++) {
    const want = k * stepLen;
    while (seg < raw.length) {
      const a = raw[seg], b = raw[(seg + 1) % raw.length];
      const len = Math.hypot(b.x - a.x, b.z - a.z);
      if (along + len >= want || seg === raw.length - 1) {
        const w = len > 1e-6 ? (want - along) / len : 0;
        pts.push({
          x: lerp(a.x, b.x, w), y: lerp(a.y, b.y, w), z: lerp(a.z, b.z, w),
        });
        break;
      }
      along += len;
      seg++;
    }
  }
  /* 진행 방향(yaw) · 오르내림(pitch) · 기울임(roll) */
  for (let i = 0; i < pts.length; i++) {
    const a = pts[(i - 1 + pts.length) % pts.length], b = pts[(i + 1) % pts.length];
    const dx = b.x - a.x, dz = b.z - a.z, dy = b.y - a.y;
    pts[i].yaw = Math.atan2(dx, dz);
    pts[i].pitch = -Math.atan2(dy, Math.hypot(dx, dz));
  }
  for (let i = 0; i < pts.length; i++) {
    const a = pts[(i - 2 + pts.length) % pts.length], b = pts[(i + 2) % pts.length];
    let turn = ((b.yaw - a.yaw + Math.PI) % (Math.PI * 2)) - Math.PI;
    if (turn < -Math.PI) turn += Math.PI * 2;
    pts[i].roll = clamp(turn * 4.2, -0.42, 0.42);
  }
  rudPath = { pts, len: total, step: stepLen };
  return rudPath;
}

/* 경로 위 거리 d(미터) 지점의 자세 */
function rudPathSample(d, out) {
  const P = rudPathBuild();
  const n = P.pts.length;
  const L = P.len;
  let s = ((d % L) + L) % L;
  const f = s / P.step;
  const i = Math.floor(f), w = f - i;
  const a = P.pts[i % n], b = P.pts[(i + 1) % n];
  out.x = lerp(a.x, b.x, w);
  out.y = lerp(a.y, b.y, w);
  out.z = lerp(a.z, b.z, w);
  out.yaw = angleLerp(a.yaw, b.yaw, w);
  out.pitch = lerp(a.pitch, b.pitch ?? 0, w);
  out.roll = lerp(a.roll ?? 0, b.roll ?? 0, w);
  return out;
}

/* 비행 경과초 → 썰매 자세 (모든 화면이 같은 함수로 계산한다) */
function rudFlightPose(t, s, out) {
  const P = rudPathBuild();
  const home = s.home;
  const cruiseEnd = RUD_UP + RUD_CRUISE;
  if (t <= RUD_UP) {
    /* 이륙 — 제자리에서 부드럽게 떠올라 경로 시작점으로 */
    const k = clamp(t / RUD_UP, 0, 1);
    const e = k * k * (3 - 2 * k);
    rudPathSample(0, _rudPoseA);
    out.x = lerp(home.x, _rudPoseA.x, e);
    out.z = lerp(home.z, _rudPoseA.z, e);
    out.y = lerp(home.y, _rudPoseA.y, e) + Math.sin(e * Math.PI) * 1.1;
    out.yaw = angleLerp(s.homeRot, _rudPoseA.yaw, e);
    out.pitch = lerp(0, _rudPoseA.pitch, e) - Math.sin(e * Math.PI) * 0.16;
    out.roll = lerp(0, _rudPoseA.roll, e) * 0.4;
    return out;
  }
  if (t <= cruiseEnd) {
    /* 순항 — 마을 한 바퀴 */
    const d = ((t - RUD_UP) / RUD_CRUISE) * P.len;
    rudPathSample(d, out);
    out.y += Math.sin(t * 1.15) * 0.16;          // 살짝 떠 있는 느낌
    out.pitch += Math.sin(t * 0.9) * 0.012;
    return out;
  }
  /* 착지 — 출발점에서 제자리로 내려앉는다 */
  const k = clamp((t - cruiseEnd) / RUD_DOWN, 0, 1);
  const e = k * k * (3 - 2 * k);
  rudPathSample(P.len, _rudPoseA);
  out.x = lerp(_rudPoseA.x, home.x, e);
  out.z = lerp(_rudPoseA.z, home.z, e);
  out.y = lerp(_rudPoseA.y, home.y, e) + Math.sin(e * Math.PI) * 0.8;
  out.yaw = angleLerp(_rudPoseA.yaw, s.homeRot, e);
  out.pitch = lerp(_rudPoseA.pitch, 0, e);
  out.roll = lerp(_rudPoseA.roll, 0, e);
  return out;
}

/* 내가 지금 앉은 자리의 월드 좌표 */
function sledSeatWorld(s, seat, out) {
  const g = s.group;
  const local = RUD_SEAT_LOCAL[seat === 2 ? 1 : 0];
  out.copy(local).multiplyScalar(g.scale.x || 1);
  out.applyEuler(g.rotation);
  out.add(g.position);
  return out;
}

/* 비행 중인 썰매 — 자세 적용 + 다리 공중 달리기 + 눈가루/금빛 궤적 */
function rudApplyFlight(i, dt) {
  const f = rudFlights[i];
  const s = (world.sleds || [])[i];
  if (!f || !f.active || !s) return;
  const g = s.group;
  const pose = rudFlightPose(f.t, s, _rudPoseB);
  g.rotation.order = 'YXZ';
  g.position.set(pose.x, pose.y, pose.z);
  g.rotation.set(pose.pitch, pose.yaw, pose.roll);
  g.visible = true;
  /* 루돌프 다리 — 공중에서 힘차게 달린다 */
  const ph = performance.now() / 1000 * 11;
  const legs = s.rudolphLegs || [];
  for (let k = 0; k < legs.length; k++) {
    const lg = legs[k];
    if (lg && lg.mesh) lg.mesh.rotation.x = Math.sin(ph + (lg.phase || 0) + k * 0.6) * 0.8;
  }
  /* 썰매 뒤 눈가루 + 금빛 반짝이 — 카메라 근처 썰매만(가볍게) */
  f.trailT -= dt;
  const near = camera.position.distanceTo(g.position) < 52;
  if (near && f.trailT <= 0) {
    f.trailT = 0.1;
    const back = _rudSeatV.set(0, 0.1, -1.3).multiplyScalar(g.scale.x || 1)
      .applyEuler(g.rotation).add(g.position);
    burst(back, 2, 1.1, 1.2);
    if (Math.random() < 0.55) spawnGoldTrail(back);
  }
}

/* 썰매의 비행 시간을 진행시킨다 — 모든 화면에서 각자 시계로 돌리되 수신값에 맞춘다 */
function updateSledFlights(dt) {
  if (!world.sleds || !world.sleds.length) return;
  rudInitSleds();
  for (let i = 0; i < world.sleds.length; i++) {
    const f = rudFlights[i];
    if (!f || !f.active) continue;
    f.t += dt;
    /* 다른 화면이 보내온 비행 경과초에 맞춰 준다 (내가 타고 있으면 내 시계가 기준) */
    if (!(rudRide.active && rudRide.sled && rudRide.sled.idx === i) && f.netT != null) {
      const err = f.netT - f.t;
      if (Math.abs(err) > 2.5) f.t = f.netT;
      else f.t += err * (1 - Math.exp(-3.2 * dt));
    }
    if (f.t >= RUD_TOTAL) { rudEndFlight(i); continue; }
    rudApplyFlight(i, dt);
  }
}

/* ------------------------------------------- 2026-12-23 pm6 — 썰매 비행(동승) 렉 완화
   실측(로컬 Playwright · 렌더러.info): 지상에 있을 때 드로우콜 ~1,700 / 썰매 비행 중에는 카메라가
   20~26m 로 올라가 광장 전체를 내려다보면서 드로우콜 ~5,000 · 삼각형 1.2M 으로 3배 이상 치솟았다.
   그 주범은 메인 트리 오너먼트 레이어(오너먼트 ~340개 = 메시 ~1,450개)로, 비행 뷰에서만
   이 레이어를 잴시 숨겼을 때 5,300 → 2,000 안팍으로 떨어졌다(로컬 실측).
   → 비행 중 카메라가 트리에서 24m 넘게 떨어져 있으면(비행 경로는 대개 25~55m) 오너먼트 레이어를
     잴시 숨기고 가까우면서 내린다. 확인: 지상·착지 후에는 항상 보인다.
   → 모바일은 비행 중에만 렌더 해상도를 1.35 → 1.0 으로 낮춰 픽셀 부담을 45% 줄인다 (착지 후 복구). */
let ornLodHidden = false;
function anyRudFlightActive() {
  if (rudRide.active) return true;
  for (let i = 0; i < rudFlights.length; i++) { if (rudFlights[i] && rudFlights[i].active) return true; }
  return false;
}
function updateFlightPerf() {
  /* 2026-12-23 pm6 ① — 내가 타고 있거나(rudRide.active), 다른 썰매가 날고 있고 카메라가 높이 올려다보는
     관점(camera.y > 12)일 때만 비행 LOD·해상도 절감을 켠다. 중도 하차하면 카메라가 내려오면서 바로 원래대로. */
  const flying = !state.inCabin && (rudRide.active || (anyRudFlightActive() && camera.position.y > 12));
  /* 1) 먼 오너먼트 레이어 잴시 숨김 */
  let hideOrn = false;
  if (flying && world.tree && world.tree.pos) {
    const dTree = Math.hypot(camera.position.x - world.tree.pos.x, camera.position.z - world.tree.pos.z);
    hideOrn = dTree > 24;
  }
  if (hideOrn !== ornLodHidden) {
    ornLodHidden = hideOrn;
    try { if (world.tree && world.tree.layer) world.tree.layer.visible = !hideOrn; } catch (e) {}
    try { if (world.tree2 && world.tree2.layer) world.tree2.layer.visible = !hideOrn; } catch (e) {}
  }
  /* 2) 비행 중 렌더 해상도 상한 1.0 */
  const low = flying && (window.devicePixelRatio || 1) > 1.0;
  if (low !== flightDprLow) {
    flightDprLow = low;
    try { applyRendererPixelRatio(); } catch (e) {}
  }
}

function rudEndFlight(i) {
  const f = rudFlights[i];
  const s = (world.sleds || [])[i];
  if (f) { f.active = false; f.t = 0; f.netT = null; f.netAt = 0; }
  if (rudSeats[i]) { rudSeats[i][1] = null; rudSeats[i][2] = null; }
  if (!s || !s.group) return;
  const g = s.group;
  s.riding = false;
  g.rotation.order = 'XYZ';
  const gx = (groundHeight(s.home.x + 1, s.home.z) - groundHeight(s.home.x - 1, s.home.z)) / 2;
  const gz = (groundHeight(s.home.x, s.home.z + 1) - groundHeight(s.home.x, s.home.z - 1)) / 2;
  const slopeF = gx * Math.sin(s.homeRot) + gz * Math.cos(s.homeRot);
  g.position.copy(s.home);
  g.rotation.set(-Math.atan(slopeF) * 0.85, s.homeRot, 0);
  g.visible = true;
  for (const lg of (s.rudolphLegs || [])) { if (lg && lg.mesh) lg.mesh.rotation.x = 0; }
  burst(s.home.clone().add(new THREE.Vector3(0, 0.45, 0)), 16, 2.0, 1.5);
}

/* ------------------------------------------------ 자리(좌석) 관리 — 실시간 */
function rudSeatOwner(i, seat) {
  const map = rudSeats[i];
  const id = map && map[seat];
  if (!id) return null;
  if (id === myId) {
    return (rudRide.active && rudRide.sled && rudRide.sled.idx === i && rudRide.seat === seat) ? id : null;
  }
  const a = others.get(id);
  if (!a || performance.now() - (a.last || 0) > 15000) return null;   // 끊긴 밤비 자리는 비워 둔다
  return id;
}
function rudSeatFree(i, seat) { return !rudSeatOwner(i, seat); }
function rudFirstFreeSeat(i) {
  if (rudSeatFree(i, 1)) return 1;
  if (rudSeatFree(i, 2)) return 2;
  return 0;
}
function rudReleasePeer(id) {
  for (const i in rudSeats) {
    const m = rudSeats[i];
    if (m && m[1] === id) m[1] = null;
    if (m && m[2] === id) m[2] = null;
  }
}

/* 탈 수 있는 썰매 찾기 — 지상 썰매(1번 자리) 또는 비행 중인 썰매(빈 자리) */
function rudMountTarget() {
  if (rudRide.active || state.intro || state.inCabin) return null;
  if (ride.active || roast.active || eat.active) return null;
  const list = world.sleds || [];
  let best = null, bestD = 1e9;
  for (const s of list) {
    if (!s.group || !s.group.visible || s.idx == null) continue;
    const f = rudFlights[s.idx];
    const flying = !!(f && f.active);
    if (!flying && s.riding) continue;                     // 다른 밤비가 언덕 썰매로 쓰는 중
    const g = s.group.position;
    const d = Math.hypot(player.pos.x - g.x, player.pos.z - g.z);
    if (flying ? d > RUD_JOIN_R : d > RUD_NEAR) continue;
    const seat = rudFirstFreeSeat(s.idx);
    if (d < bestD) { bestD = d; best = { sled: s, seat, full: seat === 0, flying }; }
  }
  return best;
}

/* 예전 이름 호환 — 근처에 탈 수 있는 루돌프 썰매가 있으면 그 썰매 */
function nearestRudolphSled(maxD = RUD_NEAR) {
  const t = rudMountTarget();
  return t && t.seat ? t.sled : null;
}

/* 내리기 버튼 — 썰매(🛷)와 루돌프(🦌)를 구분해서 보여 준다 */
function paintDismountBtn() {
  if (!btnDismount) return;
  const em = btnDismount.querySelector('.emo');
  if (em) em.textContent = rudRide.active ? '🦌' : '🛷';
}

/* 지금 타고 있는 것(썰매·루돌프)에서 안전하게 내린다 */
function exitAnyRide() {
  if (rudRide.active) { unmountRudolph(true); return true; }
  if (ride.active) { endSled(); return true; }
  return false;
}

function mountRudolph() {
  if (rudRide.active) return;
  if (state.intro || state.inCabin) return;
  if (ride.active || roast.active || eat.active) return;
  const tgt = rudMountTarget();
  if (!tgt) return;
  if (!tgt.seat) { toast('🦌 이미 2명이 타고 있어요! 다음 한 바퀴를 기다려 주세요', 2600); return; }
  const s = tgt.sled;
  const i = s.idx;
  const f = rudFlightFor(i);
  const starting = !f.active;
  if (starting) {
    f.t = 0; f.active = true; f.netT = null; f.netAt = 0;
    s.riding = true;
    s.group.rotation.order = 'YXZ';
  } else {
    f.netT = null;
    s.riding = true;
  }
  if (!rudSeats[i]) rudSeats[i] = { 1: null, 2: null };
  try { window.__trackClick('rudolph'); } catch (_) {}
  rudRide.active = true;
  rudRide.sled = s;
  rudRide.seat = tgt.seat;
  rudRide.t = f.t;
  rudRide.bellT = 0;
  rudRide.spray = 0;
  rudRide.spark = 0;
  rudSeats[i][tgt.seat] = myId;
  /* 혼자 타면(2번 자리가 비어 있으면) 장한음이 뒤쪽 자리에 함께 탄다 */
  if (tgt.seat === 1) npcRideMount(s);

  state.riding = true;
  state.mode = 'ride';
  player.speed = 0;
  actionsEl.classList.add('riding');
  paintDismountBtn();
  hideContexts();

  /* 하늘에서 마을이 잘 보이도록 카메라를 살짝 물린다 (내리면 되돌린다) */
  if (!rudRide.camSaved) rudRide.camSaved = { dist: view.dist, pitch: view.pitch };

  const pose = rudFlightPose(f.t, s, _rudPoseB);
  sledSeatWorld(s, tgt.seat, _rudSeatV);
  player.pos.copy(_rudSeatV);
  player.baseY = player.pos.y;
  player.yaw = pose.yaw;
  player.targetYaw = pose.yaw;
  deer.root.position.copy(player.pos);
  deer.root.rotation.set(pose.pitch * 0.7, pose.yaw, pose.roll * 0.8);
  view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));

  playSleighBellSfx();
  const mp = player.pos.clone();
  burst(mp, 12, 1.8, 1.6);
  if (tgt.seat === 2) toast('🛷 뒤쪽 자리에 동승! 함께 하늘 한 바퀴 날아요 ✨ (운전은 잠겨 있어요)', 3200);
  else if (starting) toast('🦌 루돌프 등에 올라탔어요! 하늘 한 바퀴 자동 비행 ✨ (운전은 잠겨 있어요)', 3400);
  else toast('🦌 빈 썰매에 올라탔어요! 남은 코스를 함께 날아요 ✨ (운전은 잠겨 있어요)', 3200);
  updateContextUI();
  broadcastPos();
}

function unmountRudolph(quiet) {
  if (!rudRide.active) return;
  const s = rudRide.sled;
  const seat = rudRide.seat;
  const air = !!(s && rudFlights[s.idx] && rudFlights[s.idx].active && rudFlights[s.idx].t > RUD_UP * 0.8);
  const yaw = player.yaw;

  if (s && rudSeats[s.idx] && rudSeats[s.idx][seat] === myId) rudSeats[s.idx][seat] = null;
  rudRide.active = false;
  rudCarolStop();            // 착지·하차 — 비행 캐롤·방울도 같이 멈춘다
  rudRide.sled = null;
  rudRide.seat = 1;
  rudRide.t = 0;
  state.riding = false;
  state.mode = 'walk';
  actionsEl.classList.remove('riding');
  paintDismountBtn();
  deer.root.rotation.set(0, yaw, 0);
  if ((player.jumpY || 0) > 0) { player.jumpY = 0; player.vy = 0; }

  /* 안전 착지 — 공중에서 내려도 지면 높이로 내려오고, 트리·오두막·썰매를 피해 옆자리에 선다 */
  let px = player.pos.x, pz = player.pos.z;
  if (air) {
    const probe = { x: px, z: pz };
    resolveWorldCollision(probe, 0.55);
    px = probe.x; pz = probe.z;
    const rad = Math.hypot(px, pz + 4);
    if (rad > RUD_WALK_R) { const k = RUD_WALK_R / rad; px *= k; pz = (pz + 4) * k - 4; }
  } else {
    /* 착지 직후에는 썰매 옆 빈 자리로 — 오른쪽 → 왼쪽 → 뒤쪽 */
    const dirs = [[Math.cos(yaw), -Math.sin(yaw)], [-Math.cos(yaw), Math.sin(yaw)], [-Math.sin(yaw), -Math.cos(yaw)]];
    for (const [dx, dz] of dirs) {
      const tx = px + dx * 1.7, tz = pz + dz * 1.7;
      if (Math.hypot(tx, tz + 4) > RUD_WALK_R - 1) continue;
      const probe = { x: tx, z: tz };
      resolveWorldCollision(probe, 0.48);
      if (Math.hypot(probe.x - tx, probe.z - tz) < 0.4) { px = probe.x; pz = probe.z; break; }
    }
  }
  player.pos.set(px, groundHeight(px, pz), pz);
  player.baseY = player.pos.y;
  player.targetYaw = yaw;
  deer.root.position.copy(player.pos);
  deer.root.rotation.set(0, yaw, 0);
  view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));

  /* 카메라 — 타기 전 구도로 되돌린다 */
  if (rudRide.camSaved) {
    view.dist = rudRide.camSaved.dist;
    view.pitch = rudRide.camSaved.pitch;
    rudRide.camSaved = null;
  }

  const p = player.pos.clone();
  p.y += 0.16;
  burst(p, air ? 26 : 10, air ? 2.6 : 1.5, air ? 2.4 : 1.2);
  playStepSfx(0.8);
  if (!quiet) toast(air ? '🦌 공중에서 내렸어요 — 눈밭에 안전하게 착지!' : '🦌 내렸어요', 2200);
  updateContextUI();
  broadcastPos();
}

/* ------------------------------------------- 🦌 2026-12-17 — 혼자 탈 때 장한음이 뒤쪽 자리에 동승
   윤승 님 "장한음도 뒤쪽 썰매 좌석(2번 자리)에 함께 타고 하늘을 날아다니게"
   · 1번 자리에 내가 타고 2번 자리가 비어 있으면 장한음이 2번 자리에 앉아 함께 난다.
   · 친구가 2번 자리에 동승하면 곧바로 자리를 비켜 주고 땅으로 내려가 다시 돌아다닌다.
   · 비행 중에만 아주 가끔 말풍선을 띄운다(평소처럼 말풍선 없이 행동으로만 하는 원칙은 그대로).
   · 내리거나 착지하면 지면 높이로 안전하게 내려놓는다. */
/* 지금 장한음이 뒤쪽 자리에 타야 하는 상황인가 */
function npcRideWanted() {
  if (!npc.root || !rudRide.active || !rudRide.sled || rudRide.seat !== 1) return false;
  if (npc.hgRoom) return false;                     // 할리갈리 대국 중에는 그대로 둔다
  const i = rudRide.sled.idx;
  const f = rudFlights[i];
  if (!f || !f.active) return false;
  return rudSeatFree(i, 2);            // 실제 친구가 앉으면 양보
}

function npcRideMount(sled) {
  if (!npc.root || npcRide.on || !sled) return;
  /* 스케이트 활주 중 루돌프에 동승하면 활주를 양보하고 멈춘다 */
  if (npcSkate.on) npcSkateStop('abort');
  npcRide.on = true;
  npcRide.sled = sled;
  npcRide.bubbleT = 2.2 + Math.random() * 2.2;
  npcRide.at = performance.now();
  /* 2026-12-17 윤승 님 "장한음 썰매탈때도 이름표보이게해줘" — 비행 중에도 이름표를 그대로 보여 준다 */
  if (npc.label) npc.label.visible = true;
  npc.waveT = -1; npc.danceT = -1; npc.faceT = 0; npc.reactIn = 0;
  npc.throwIn = 0; npc.throwTarget = null; npc.hitT = 0; npc.throwCd = 0.5;   // 하늘에서 눈덩이를 던지지 않게
  npcB.phase = 'think'; npcB.act = ''; npcB.t = 0;
  npcB.hasBuddy = false; npcB.buddyId = null; npcB.socialCd = 0;
  npcB.seat = null; npcB.sitFrom = null; npcB.inWar = false;
  npcPose.kind = 'idle'; npcPose.sitting = false; npcPose.moving = false;
  npcPose.jumping = false; npcPose.crouch = 0; npcPose.dance = 0; npcPose.danceUp = 0;
  npcDanceVisReset();
  sledSeatWorld(sled, 2, _npcRideV);
  burst(_npcRideV.clone(), 10, 1.5, 1.4);
  playSleighBellSfx();
  showBubble(npc.root, '나도 태워줘! 🦌', 1.9, NPC_BUBBLE_LIFT);
}

/* 비행 중 자리 양보·착지·하차 — 지면으로 안전하게 내려놓고 다시 돌아다니게 */
function npcRideDismount(reason) {
  if (!npcRide.on) return;
  npcRide.on = false;
  npcRide.sled = null;
  npcRide.bubbleT = 0;
  if (npc.label) npc.label.visible = true;
  removeBubblesOf(npc.root);
  /* 떨어질 자리 — 지금 위치의 지면(걷기 경계 안쪽) */
  const spot = { x: npc.root.position.x, z: npc.root.position.z };
  resolveWorldCollision(spot, 0.55);
  clampWalkBoundary(spot);
  const gy = groundHeight(spot.x, spot.z);
  npc.root.position.set(spot.x, gy + 0.01, spot.z);
  npc.root.rotation.order = 'YXZ';
  npc.root.rotation.set(0, npc.yaw, 0);
  if (npc.deer.rig) npc.deer.rig.rotation.set(0, 0, 0);
  npcPose.kind = 'idle'; npcPose.sitting = false; npcPose.moving = false; npcPose.speed = 0;
  npcPose.dance = 0; npcPose.danceUp = 0; npcPose.jumping = false;
  npcDanceVisReset();
  npc.moving = false; npc.speed = 0; npc.sitting = false; npc.kind = 'idle'; npc.mode = 'patrol';
  npcB.phase = 'think'; npcB.act = ''; npcB.t = 0; npcB.seat = null; npcB.sitFrom = null;
  npcB.tx = spot.x; npcB.tz = spot.z; npcB.travelKind = ''; npcB.hasBuddy = false;
  npcB.path = null; npcB.pathI = 0; npcB.pathLen = 0;
  burst(npc.root.position.clone().setY(gy + 0.4), 8, 1.4, 1.2);
  if (reason === 'friend') showBubble(npc.root, '자리.. 비켜줄게에 🛷', 1.7, NPC_BUBBLE_LIFT);
}

/* 매 프레임 — 동승 중이면 AI 대신 썰매 2번 자리 자세를 잡는다 (true = 처리함) */
function npcRideStep(dt, t) {
  if (!npcRide.on) {
    if (npcRideWanted()) npcRideMount(rudRide.sled);
    return false;
  }
  const sled = npcRide.sled;
  const i = sled ? sled.idx : -1;
  const f = i >= 0 ? rudFlights[i] : null;
  if (!sled || !f || !f.active || !rudRide.active || rudRide.seat !== 1) {
    npcRideDismount('land');
    return false;
  }
  if (!rudSeatFree(i, 2)) {              // 친구가 뒤 자리에 올라탔다
    npcRideDismount('friend');
    return false;
  }
  const g = sled.group;
  sledSeatWorld(sled, 2, _npcRideV);
  npc.root.position.copy(_npcRideV);
  npc.root.rotation.order = 'YXZ';
  npc.root.rotation.set(g.rotation.x * 0.7, g.rotation.y, g.rotation.z * 0.8);
  npc.yaw = g.rotation.y;
  /* 비행 중에는 이름표를 보여 준다 (2026-12-17 윤승 님) — 하늘에서 숨기지 않는다 */
  npc.moving = false; npc.speed = 0; npc.sitting = true; npc.kind = 'ride'; npc.mode = 'ride';
  animateDeer(npc.deer, dt, t, { moving: false, speed: 0, riding: true, straddle: false });
  if (npc.deer.rig) npc.deer.rig.rotation.y *= Math.max(0, 1 - dt * 8);
  if (npc.deer.skewer) npc.deer.skewer.visible = false;
  if (npc.deer.snowInHand) npc.deer.snowInHand.visible = false;
  if (npc.halo) npc.halo.material.opacity = 0.40 + Math.sin(t * 1.5) * 0.10;
  if (npc.noseGlow) npc.noseGlow.material.opacity = 0.36 + Math.sin(t * 3.1) * 0.16;
  if (npc.noseMat) npc.noseMat.emissiveIntensity = 0.78 + Math.sin(t * 3.1) * 0.18;
  /* 말풍선 — 8~15초에 한 번, 짧게 */
  npcRide.bubbleT -= dt;
  if (npcRide.bubbleT <= 0) {
    npcRide.bubbleT = 8 + Math.random() * 7;
    const m = NPC_RIDE_MSGS[Math.floor(Math.random() * NPC_RIDE_MSGS.length)];
    showBubble(npc.root, m, 2.2, NPC_BUBBLE_LIFT);
  }
  return true;
}

function updateRudRide(dt, t) {
  if (!rudRide.active) { if (RUD_CAROL.on) rudCarolStop(); return; }
  const s = rudRide.sled;
  if (!s) { unmountRudolph(true); return; }
  const f = rudFlightFor(s.idx);
  if (!f.active) { unmountRudolph(true); return; }
  /* 🎶 비행 중 캐롤·징글벨 — 소리가 켜져 있을 때만 (끄면 tick 이 스스로 멈춘다) */
  if (!RUD_CAROL.on && musicOn && !document.hidden) rudCarolStart();
  rudRide.t = f.t;

  const pose = rudFlightPose(f.t, s, _rudPoseB);
  sledSeatWorld(s, rudRide.seat, _rudSeatV);
  player.pos.copy(_rudSeatV);
  player.baseY = player.pos.y;
  player.yaw = pose.yaw;
  player.targetYaw = pose.yaw;
  player.speed = 0;
  player.moving = false;
  deer.root.position.copy(player.pos);
  deer.root.rotation.order = 'YXZ';
  deer.root.rotation.set(pose.pitch * 0.7, pose.yaw, pose.roll * 0.8);

  /* 카메라 — 하늘에서는 조금 멀리서 마을이 함께 보이게, 썰매 뒤를 따라간다 */
  if (rudRide.camSaved) {
    view.dist = lerp(view.dist, Math.max(rudRide.camSaved.dist, 18.0), 1 - Math.exp(-1.6 * dt));
    view.pitch = lerp(view.pitch, Math.max(rudRide.camSaved.pitch, 0.34), 1 - Math.exp(-1.6 * dt));
    /* 손으로 돌려 보는 중(드래그 직후)에는 잠시 그대로 둔다 */
    if (manualCamT <= 0) view.yaw = angleLerp(view.yaw, pose.yaw + Math.PI, 1 - Math.exp(-1.3 * dt));
  }

  /* 방울 소리 — 은은하게 */
  rudRide.bellT -= dt;
  if (rudRide.bellT <= 0) { rudRide.bellT = 2.6; playSleighBellSfx(); }
  /* 발밑 눈가루 — 2026-12-23 pm6: rudApplyFlight 가 이미 0.1초마다 같은 자리에 눈가루 burst 를 뿌리고 있어서
     여기서 또 0.12초마다 burst 를 냈다(같은 썰매에 파티클 2배). 중복 분사를 제거하고 그쪽 하나로 모은다. */

  /* 한 바퀴 다 돌면 자동으로 내려 준다 */
  if (f.t >= RUD_TOTAL - 0.02) {
    unmountRudolph(true);
    toast('🦌 한 바퀴 비행 끝! 안전하게 내렸어요 ✨', 3000);
  }
}

/* ------------------------------------------------------------------ 음악 */
const CAROL_TRACKS = [
  { src: './bgm_minihome.mp3', title: '포근한 겨울 오르골' },
  { src: './bgm_carol_cozy.mp3', title: '포근한 크리스마스 재즈' },
  { src: './bgm_carol_warm.mp3', title: '따뜻한 겨울 오르골 캐롤' },
];
/* HANEUM_TRACKS — 2026-12-11 부터 광장 BGM 은 사운드클라우드 12곡(REELS_BGM_TRACKS)으로 바뀌었고,
   이 iTunes 프리뷰 목록은 예전 목록이 필요할 때를 위해 남겨 둔다. 재생 목록으로는 쓰지 않는다.
   (한음시(00:21/12:21) '별자리'는 이 목록을 거치지 않고 startHaneumSiTrack 이 풀버전 파일을 직접 건다) */
const HANEUM_TRACKS = [
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/2c/a4/1c/2ca41c88-5828-3e29-ce3d-07382155c084/mzaf_9378101650266828387.plus.aac.p.m4a', title: '장한음 - Omnibus', match: 'omnibus' },
  /* 별자리 — 한음시(00:21/12:21) 전용. 외부 iTunes 프리뷰는 로드가 늦거나 막혀서
     30초 미리듣기를 저장소에 함께 두고(local) 이 곡만 iTunes 목록으로 덮어쓰지 않는다 */
  { src: './assets/bgm_haneumsi_constellation.mp3', title: '장한음 - 별자리 (Constellation)', match: 'constellation', lockSrc: true },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/ad/12/7b/ad127bfa-0a87-a60f-137d-a3b8a369ee77/mzaf_6441890773825497956.plus.aac.p.m4a', title: '장한음 - i&i', match: 'i&i' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/c7/af/ec/c7afec6c-2d39-19b4-2346-30cf62765df0/mzaf_3965081115831611843.plus.aac.p.m4a', title: '장한음 - CARTOON', match: 'cartoon' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/20/07/ed/2007eda4-1b04-bb6c-81d2-397cc551fbf3/mzaf_2105301224738420265.plus.aac.p.m4a', title: '장한음 - Imagine', match: 'imagine' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/e7/80/99/e780996d-3624-4efc-1e23-1e936064cd9c/mzaf_18031146055607278330.plus.aac.p.m4a', title: '장한음 - Daydream', match: 'daydream' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/a9/be/fe/a9befecb-a599-438a-49dd-33d80caeb03d/mzaf_13103528831597075870.plus.aac.p.m4a', title: '장한음 - Kingdom come', match: 'kingdom come' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/41/f7/f7/41f7f7ac-b7ec-45c1-a74d-2320693d6525/mzaf_5436949511004222734.plus.aac.p.m4a', title: '장한음 - WANNA', match: 'wanna' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/34/5f/6e/345f6ef6-3517-d6c5-06f5-06d46f8c7562/mzaf_10027740665379354301.plus.aac.p.m4a', title: '장한음 - Hélas (why do we live)', match: 'hélas (why do we live)' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/bb/f5/42/bbf54223-4ee9-57e1-eea6-7a4d9333add0/mzaf_1939758316834120166.plus.aac.p.m4a', title: '장한음 - Only 1', match: 'only 1' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/8c/97/30/8c97305b-84cd-4dc7-22d1-c630988b512a/mzaf_13270098939923255777.plus.aac.p.m4a', title: '장한음 - Imperfect', match: 'imperfect' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/8e/12/74/8e127486-5668-3230-5a5c-93447cff50e6/mzaf_1832392865269403821.plus.aac.p.m4a', title: '장한음 - After the dream', match: 'after the dream' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/47/0f/c3/470fc390-ba11-b5ba-54d8-e0438427082c/mzaf_12581048267976257322.plus.aac.p.m4a', title: '장한음 - MidsummerNight', match: 'midsummernight' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview116/v4/60/b1/c3/60b1c39e-4615-0e6d-8c13-7d2904bf5758/mzaf_1869255613408234450.plus.aac.p.m4a', title: '장한음 - 첫사랑 (FIRST LOVE)', match: 'first love' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/5a/64/9b/5a649bc0-0d02-87c0-2383-2ed6f7abc7c6/mzaf_16883757336857256481.plus.aac.p.m4a', title: '장한음 - Florist', match: 'florist' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/22/ea/d6/22ead6d1-ee18-64d3-096b-0771ac3cb5a4/mzaf_13182754072745480903.plus.aac.p.m4a', title: '장한음 - 얼굴 봐요 (Face to Face)', match: 'face to face' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/7b/ce/4b/7bce4b62-88cf-2e7c-0943-bbd38f52b2ed/mzaf_10343692385884940419.plus.aac.p.m4a', title: '장한음 - 기분내러가자 (Escape to You)', match: 'escape to you' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/87/af/f2/87aff281-3a0d-c080-f288-c0e151a3cd78/mzaf_12926824593158677411.plus.aac.p.m4a', title: '장한음 - MOONRISE', match: 'moonrise' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/35/e7/f3/35e7f341-8fd9-54e8-b5db-030639cb4aa3/mzaf_1210335260084155155.plus.aac.p.m4a', title: '장한음 - FIND YOUR OWN WAY', match: 'find your own way' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/21/bd/60/21bd604f-74ab-ba7b-3b11-a1ceeb454ac0/mzaf_1111490613861488535.plus.aac.p.m4a', title: '장한음 - SHINE', match: 'shine' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/de/a0/30/dea030f9-c635-0ce6-6cb6-e6e869d923cc/mzaf_5626873295544645550.plus.aac.p.m4a', title: '장한음 - LUCKY BOY', match: 'lucky boy' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/6a/87/a5/6a87a593-426a-c17e-6eb9-06eb12e4021d/mzaf_16581329564967073398.plus.aac.p.m4a', title: '장한음 - FIRE FLOWER', match: 'fire flower' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview221/v4/d9/91/94/d99194d2-ca10-3917-39d0-efea69f158e3/mzaf_16242799639237456701.plus.aac.p.m4a', title: '장한음 - REWIND', match: 'rewind' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/53/68/35/53683570-a963-f777-c7df-45e6da4a385e/mzaf_17678383985465113702.plus.aac.p.m4a', title: '장한음 - 친구에게 떨릴 수는 없는 거잖아', match: 'is it love?' },
  { src: 'https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview116/v4/93/7c/5f/937c5f92-8c05-9dde-c85f-b5ba71b1ce83/mzaf_3090136895298907927.plus.aac.p.m4a', title: '장한음 - Hatsukoi', match: 'hatsukoi' },
];
/* 테스트 서버 표시(?test=1 · ?admin=seung)
   2026-12-11 — 같은 날 저녁 "[#81271] BGM 본섭에도 적용해 주고" 지시로 사운드클라우드 12곡은
   본섭 기본 BGM 이 됐다. 이 쿼리는 이제 '테스트 진입' 표시(모드를 하네음으로 시작·시트 문구·
   window.__wcBgm.isTest)로만 쓰고, 곡 목록 분기에는 쓰지 않는다.
   isAdminUser 처럼 localStorage 에 남기지 않고 URL 쿼리만 본다. */
const IS_BGM_TEST = (() => {
  try {
    const q = new URLSearchParams(location.search);
    return q.get('test') === '1' || q.get('admin') === 'seung' || q.get('admin') === '1';
  } catch { return false; }
})();
/* ------------------------------------------------------------------ 광장 BGM (사운드클라우드 · 본섭 공통)
   2026-12-11 윤승 님 요청 — "지금 나오는 하느미(iTunes 프리뷰) 노래 대신에 배경음악으로 쓸 거라서… MP3로",
   이어서 "[#81236] 난 사운드 클럽에서 11번, 12번 빼고 올려줘" — 사운드클라우드 추출 MP3 14곡 중
   11번(Halo)·12번(서쪽하늘)을 빼고 12곡을 저장소(assets/bgm_sc)에 넣었다.
   같은 날 "[#81271] BGM 본섭에도 적용해 주고… 모든 사람이 같은 노래를 듣게" 로 테스트 전용에서
   본섭 전체로 넓히고, 아래 라디오 동기화(모두 같은 곡·같은 위치)를 붙였다.
   13~15번은 같은 날 추가 추출분 — 사계(태연 커버) · 친구에게 떨릴 수는 없는 거잖아 · 여보세요? EP.1-3.
   16번 WANNA 는 그 뒤 추가(린스 추출본), 17~21번 0+0·입춘·Florist·And July·소녀(릴스)도 같은 날 추가.
   22번 Oh Little Girl(라방 라이브) 추가, 4번 고백은 같은 날 릴스 버전(reel_Df9ZGI2B7PW, 30.23초)으로 교체.
   23번 2027 수능 응원 라이브 · 24번 Darling(도경수 커버) · 25번 Killer Joy(The Live Challenge)도 같은 날 추가.
   26~29번 CARTOON(Live Clip) · LUCKY BOY · SHINE MV 비하인드 · SHINE, 30번 SHINE Official MV 도 이어서 추가(총 30곡).
   dur = ffprobe 로 잰 실제 길이(초) — 라디오 위치 계산((Date.now()/1000) % 총길이)에 쓴다. */
const CONSTELLATION_ONLY_UNTIL = 0;
const CONSTELLATION_FULL_TRACK = { src: './assets/bgm_constellation_full.mp3', title: '장한음 - 별자리 (Full Ver.)', dur: 194.93, lockSrc: true };
const REELS_BGM_TRACKS = [
  { src: './assets/bgm_sc/01_sc_i_do.mp3', title: '장한음 - I DO (원곡: 비)', dur: 110.52, lockSrc: true },
  { src: './assets/bgm_sc/02_sc_firefly.mp3', title: '장한음 - 반딧불 (원곡: 도영)', dur: 59.86, lockSrc: true },
  { src: './assets/bgm_sc/03_sc_little_star.mp3', title: '장한음 - Little Star (스탠딩 에그)', dur: 208.05, lockSrc: true },
  { src: './assets/bgm_sc/04_sc_gobaek.mp3', title: '장한음 - 고백 (박혜경 커버)', dur: 30.23, lockSrc: true },
  { src: './assets/bgm_sc/05_sc_seishun_sick.mp3', title: '장한음 - 청춘병 (青春病) Seishun Sick', dur: 266.81, lockSrc: true },
  { src: './assets/bgm_sc/06_sc_like_you.mp3', title: '장한음 - 좋아해..', dur: 40.84, lockSrc: true },
  { src: './assets/bgm_sc/07_sc_moonlight.mp3', title: '장한음 - 달빛에 그려지는 녹음 ver.', dur: 49.11, lockSrc: true },
  { src: './assets/bgm_sc/08_sc_day1.mp3', title: '장한음 - Day 1', dur: 67.01, lockSrc: true },
  { src: './assets/bgm_sc/09_sc_oort_cloud.mp3', title: '장한음 - 오르트구름', dur: 67.98, lockSrc: true },
  { src: './assets/bgm_sc/10_sc_fox_rain.mp3', title: '장한음 - 여우비', dur: 232.10, lockSrc: true },
  { src: './assets/bgm_sc/11_sc_girl.mp3', title: '장한음 - 소녀', dur: 216.01, lockSrc: true },
  { src: './assets/bgm_sc/12_sc_kirari.mp3', title: '장한음 - Kirari', dur: 67.52, lockSrc: true },
  { src: './assets/bgm_sc/13_sc_four_seasons.mp3', title: '장한음 - 사계 (태연 커버)', dur: 102.03, lockSrc: true },
  { src: './assets/bgm_sc/14_sc_is_it_love.mp3', title: '장한음 - 친구에게 떨릴 수는 없는 거잖아', dur: 103.07, lockSrc: true },
  { src: './assets/bgm_sc/15_sc_muniverse_hello.mp3', title: '장한음 - 여보세요? EP.1-3 (Muniverse)', dur: 60.70, lockSrc: true },
  { src: './assets/bgm_sc/16_sc_wanna.mp3', title: '장한음 - WANNA', dur: 85.63, lockSrc: true },
  { src: './assets/bgm_sc/17_sc_0plus0.mp3', title: '장한음 - 0+0 (한로로 커버)', dur: 63.18, lockSrc: true },
  { src: './assets/bgm_sc/18_sc_ipchun.mp3', title: '장한음 - 입춘 (한로로 무반주 라이브)', dur: 110.57, lockSrc: true },
  { src: './assets/bgm_sc/19_sc_florist.mp3', title: '장한음 - Florist', dur: 71.91, lockSrc: true },
  { src: './assets/bgm_sc/20_sc_and_july.mp3', title: '장한음 - And July (헤이즈 커버)', dur: 37.52, lockSrc: true },
  { src: './assets/bgm_sc/21_sc_girl_reel.mp3', title: '장한음 - 소녀 (릴스 커버)', dur: 62.88, lockSrc: true },
  { src: './assets/bgm_sc/22_sc_oh_little_girl.mp3', title: '장한음 - Oh Little Girl (라방 라이브)', dur: 50.85, lockSrc: true },
  { src: './assets/bgm_sc/23_sc_suneung.mp3', title: '장한음 - 2027 수능 응원 라이브', dur: 59.67, lockSrc: true },
  { src: './assets/bgm_sc/24_sc_darling_new.mp3', title: '장한음 - Darling (도경수 커버)', dur: 49.74, lockSrc: true },
  { src: './assets/bgm_sc/25_sc_killer_joy.mp3', title: '장한음 - Killer Joy (The Live Challenge)', dur: 38.36, lockSrc: true },
  { src: './assets/bgm_sc/26_sc_cartoon_live.mp3', title: '장한음 - CARTOON (Live Clip)', dur: 225.77, lockSrc: true },
  { src: './assets/bgm_sc/27_sc_lucky_boy.mp3', title: '장한음 - LUCKY BOY', dur: 51.66, lockSrc: true },
  { src: './assets/bgm_sc/28_sc_shine_behind.mp3', title: '장한음 - SHINE MV 비하인드', dur: 14.33, lockSrc: true },
  { src: './assets/bgm_sc/29_sc_shine.mp3', title: '장한음 - SHINE', dur: 29.30, lockSrc: true },
  { src: './assets/bgm_sc/30_sc_shine_mv.mp3', title: '장한음 - SHINE Official MV', dur: 46.25, lockSrc: true },
];
const MIX_TRACKS = [];
HANEUM_TRACKS.forEach((t, i) => {
  MIX_TRACKS.push(t);
  MIX_TRACKS.push(CAROL_TRACKS[i % CAROL_TRACKS.length]);
});
let bgmMode = localStorage.getItem('wc_bgm_mode') === 'carol' ? 'carol' : 'haneum';
if (IS_BGM_TEST) bgmMode = 'haneum';   // 테스트 서버는 사운드클라우드 12곡부터 (캐롤은 버튼으로)
/* 들어올 때마다 BGM 순서를 섞는다 (2026-12-11 "순서 들어올 때마다 랜덤으로 바뀌게 해줘").
   원본 배열(HANEUM_TRACKS 등)은 건드리지 않고 복사본만 Fisher-Yates 로 섞는다 —
   한음시(00:21/12:21) '별자리'는 하이라이트 파일을 직접 걸므로(haneumSiTrack) 섞기와 상관없다.
   페이지 로드당 1회만 섞고(같은 목록이면 캐시 재사용) 이후 [다음 곡] 은 그 순서를 따라간다. */
const BGM_SHUFFLE_CACHE = new Map();
function shuffledTracks(list) {
  if (!Array.isArray(list)) return list;
  if (BGM_SHUFFLE_CACHE.has(list)) return BGM_SHUFFLE_CACHE.get(list);
  const a = list.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const t = a[i]; a[i] = a[j]; a[j] = t;
  }
  BGM_SHUFFLE_CACHE.set(list, a);
  return a;
}
function getActiveTracks() {
  if (Date.now() < CONSTELLATION_ONLY_UNTIL) return [CONSTELLATION_FULL_TRACK];
  if (bgmMode === 'carol') return CAROL_TRACKS;
  /* 하네음 모드 = 사운드클라우드 12곡. 라디오 모드면 모두 같은 결정토적 순서,
     [⏭️ 다음 곡] 으로 내려온 개인 모드면 로드당 1회 섞은 순서 */
  return radioSync ? radioOrder() : shuffledTracks(REELS_BGM_TRACKS);
}
/* ---------------------------------------------------- 광장 라디오 (모두 같은 곡 · 같은 위치)
   2026-12-11 "모든 사람이 같은 노래를 듣게 할 수 있었던지."
   · 12곡 순서는 KST 시(hour) 기반 시드로 결정토적하게 섞는다 — 같은 시간에 접속한
     모든 기기가 똑같은 순서를 얻고, 매시간 새 순서가 된다(새벽에도 항상 1번 곡이 되지 않게).
   · (Date.now()/1000) % 총길이 = 지금 플레이리스트 안의 초 → 곡 인덱스 + 곡 내 오프셋.
     그래서 누가 언제 들어와도 같은 곡의 같은 지점부터 흐른다.
   · [⏭️ 다음 곡] 을 직접 누른 사람만 개인 모드(radioSync=false)로 내려온다.
   · 한음시(00:21/12:21) '별자리' 하이라이트 1분은 라디오보다 우선 — startHaneumSiTrack 이 따로 걸고,
     끝나면 setBgmMode 로 다시 라디오 위치에 맞춘다. */
const RADIO_TOTAL_SEC = REELS_BGM_TRACKS.reduce((s, t) => s + (t.dur || 0), 0);
let radioSync = true;
let radioSeekPending = false;  // 곡을 새로 걸었을 때 메타데이터가 오면 라디오 위치로 옮긴다 (위치는 그때 다시 계산)
let radioErrSkip = 0;          // 이 기기에서 파일이 안 열려 건넌 곡 수 (다음 곡부터 시작)
const BGM_BAD = new Set();

function radioSeed() {
  /* KST 'YYYYMMDDHH' 를 정수로 — 모든 기기에서 같은 값이 나온다 */
  const kst = new Date(Date.now() + 9 * 3600 * 1000);
  return kst.getUTCFullYear() * 1e6 + (kst.getUTCMonth() + 1) * 1e4 + kst.getUTCDate() * 100 + kst.getUTCHours();
}
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
let radioOrderSeed = 0, radioOrderCache = null;
function radioOrder() {
  if (Date.now() < CONSTELLATION_ONLY_UNTIL) return [CONSTELLATION_FULL_TRACK];
  const seed = radioSeed();
  if (radioOrderCache && seed === radioOrderSeed) return radioOrderCache;
  const rnd = mulberry32(seed);
  const a = REELS_BGM_TRACKS.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    const t = a[i]; a[i] = a[j]; a[j] = t;
  }
  radioOrderSeed = seed; radioOrderCache = a;
  return a;
}
function radioNow(atMs = Date.now()) {
  const order = radioOrder();
  const pos = ((atMs / 1000) % RADIO_TOTAL_SEC + RADIO_TOTAL_SEC) % RADIO_TOTAL_SEC;
  let acc = 0;
  for (let i = 0; i < order.length; i++) {
    const d = order[i].dur || 0;
    if (pos < acc + d) return { order, idx: i, off: pos - acc, pos };
    acc += d;
  }
  return { order, idx: 0, off: 0, pos: 0 };
}
function loadStartSrc() {
  if (bgmMode !== 'haneum') return;
  const r = radioNow();
  BGM_TRACKS = r.order;
  bgmIdx = r.idx;
  radioSeekPending = true;
}
/* 지금 이 순간의 라디오 위치로 맞춘다 — 곡이 바뀌었으면 그 곡을 새로 건다.
   (로드가 늦어 처음 계산한 off 가 낡는 문제를 막으려고 옮기는 시점에 다시 계산한다) */
let radioMuteTimer = null;
function clearRadioSeekMute() {
  if (radioMuteTimer) { clearTimeout(radioMuteTimer); radioMuteTimer = null; }
  /* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — 전광판·무대 전광판이 소리를 내고 있으면 절대 음소거를 풀지 않는다 */
  if (audio && !tvBgmPaused && (haneumSiActive || !bgmMustYield())) audio.muted = false;
}
function trySeekRadio(off) {
  if (!audio || audio.readyState < 1) { radioSeekPending = true; return false; }
  if (Math.abs((audio.currentTime || 0) - off) <= 2) {
    radioSeekPending = false;
    clearRadioSeekMute();
    return true;
  }
  try { audio.currentTime = off; } catch (_) {}
  const ok = Math.abs((audio.currentTime || 0) - off) <= 2.5;
  radioSeekPending = !ok;
  if (ok) clearRadioSeekMute();
  return ok;
}
function radioSeekNow() {
  if (!audio || !radioSeekPending || bgmMode !== 'haneum' || !radioSync) return;
  const r = radioNow();
  if (r.idx !== bgmIdx) { radioSeekPending = false; clearRadioSeekMute(); return; }
  trySeekRadio(r.off);
}
function radioApply(forceNext = false, allowPlay = false) {
  if (!audio || bgmMode !== 'haneum' || !radioSync) return false;
  const r = radioNow();
  BGM_TRACKS = r.order;
  let idx = r.idx, off = r.off;
  if (radioErrSkip > 0) { idx = (r.idx + radioErrSkip) % r.order.length; off = 0; }
  else if (forceNext && idx === bgmIdx) { idx = (bgmIdx + 1) % r.order.length; off = 0; }
  const tr = r.order[idx];
  if (!tr) return false;
  bgmIdx = idx;
  const local = tr.src.replace(/^\.\//, '');
  const sameSong = !!audio.src && audio.src.indexOf(local) >= 0;
  if (sameSong) {
    if (audio.readyState >= 1 && !audio.ended) {
      /* 같은 곡이면 2초 넘게 어긋났을 때만 다시 맞춘다 (자주 튀지 않게) */
      if (Math.abs((audio.currentTime || 0) - off) > 2) trySeekRadio(off);
      else { radioSeekPending = false; clearRadioSeekMute(); }
    } else {
      radioSeekPending = true;
    }
  } else {
    radioSeekPending = true;
    audio.src = tr.src;
    try { audio.load(); } catch (_) {}
  }
  /* 2026-12-20 — 전광판·무대 전광판이 소리를 내고 있으면 라디오가 돌아와도 BGM 을 재생하지 않는다 */
  if (allowPlay && musicOn && audio.paused && (haneumSiActive || !bgmMustYield())) audio.play().catch(() => {});
  return true;
}

let bgmIdx = 0;
const audio = SKIP.has('audio') ? null : (() => { const a = new Audio(); return a; })();
let BGM_TRACKS = getActiveTracks();
if (audio) {
  if (bgmMode === 'haneum') loadStartSrc();
  const first = BGM_TRACKS[bgmIdx] || BGM_TRACKS[0];
  if (first) audio.src = first.src;
  audio.loop = false;
  audio.volume = 0.27;        // 2026-12-18 윤승 님 — iOS 화면 녹화에서 0 dB 클리핑(지지직) → BGM 피크 0.25~0.30 로 낮춤
  audio.preload = 'metadata';   // 2026-12-11 로딩 최적화 — 첫 화면에서 곡을 통째로 받지 않는다(입장 탭 뒤 play()가 받는다)
  /* 라디오 위치로 옮기는 작업은 메타데이터·버퍼가 준비되는 대로 시도한다 (iOS 사파리는 loadedmetadata 직후 seek 가 무시될 수 있어 canplay·timeupdate 에서도 재시도) */
  const onSeekReady = () => {
    if (!radioSeekPending || bgmMode !== 'haneum' || !radioSync || haneumSiActive) return;
    radioSeekNow();
  };
  audio.addEventListener('loadedmetadata', onSeekReady);
  audio.addEventListener('loadeddata', onSeekReady);
  audio.addEventListener('canplay', onSeekReady);
  audio.addEventListener('timeupdate', onSeekReady);
  /* 실제로 소리가 난 곡은 정상 — 오류로 건너뛴 카운트를 푼다.
     재생이 막혔다가(자동재생·탭) 늦게 시작한 경우 여기서 바로 라디오 위치로 맞춘다 */
  audio.addEventListener('playing', () => {
    radioErrSkip = 0;
    /* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — 전광판·무대 전광판 소리와 겹치면 광장 BGM 은 바로 끊는다 */
    if (!haneumSiActive && bgmMustYield()) {
      audio.muted = true;
      try { audio.pause(); } catch (e) {}
      return;
    }
    if (bgmMode !== 'haneum' || !radioSync || haneumSiActive) return;
    radioSeekNow();
  });
  audio.addEventListener('ended', () => {
    /* 한음시(54초 클립)가 끝나면 다음 라디오 곡으로 넘기지 않고 — 페이드아웃 후 광장 BGM 으로 되돌린다 */
    if (haneumSiActive) { finishHaneumSi('ended'); return; }
    if (musicOn) radioEndAdvance();
  });
}
let musicOn = false;
let musicFailed = false;
/* 전광판 영상 소리 때문에 우리가 잠시 멈춰 둔 BGM 인지 (영상이 끝나면 다시 이어 준다) */
let tvBgmPaused = false;
let tvBgmResumeAt = 0;      // 마지막으로 BGM 을 되살리려 play() 를 건 시각 (연속 재시도 간격)
/* 한음시(00:21 / 12:21) 1분 — 별자리 BGM 이 우선이라 전광판 덕킹에서 빼고, 영상 소리는 조용히 */
let haneumSiActive = false;
/* 한음시가 끝난 뒤 광장 BGM 을 0 → 원래 볼륨으로 페이드인하는 동안에는 setMusic 이 볼륨을 바로 올리지 않는다 */
let haneumSiFadeGuard = false;

let pendingAutoMusic = false;
let concSoundByUser = false;
function resumeAutoMusic() {
  if (CONC.inHall) {
    if (world.concertScreen && world.concertScreen.muted && !concSoundByUser && !state.inCabin) {
      world.concertScreen.setMuted(false);
      paintConcertTvUI();
    }
  } else if (!state.inCabin && pendingAutoMusic && !musicOn && !tvAudibleNow() && !stageScreenSounding()) {
    setMusic(true, true);
  }
  pendingAutoMusic = false;
}
['pointerdown', 'touchend', 'click'].forEach((ev) => {
  window.addEventListener(ev, () => {
    if (!state.started) return;
    if (CONC.inHall && world.concertScreen && world.concertScreen.muted && !concSoundByUser) {
      resumeAutoMusic();
      return;
    }
    /* 2026-12-23 pm6 — 야외 단일 소스가 무대 LED(콘서트장)이면 첫 제스처에서 바로 깨운다
       (iOS 자동재생 정책: 제스처 안에서 muted=false + play()). 깨우면 BGM 은 양보 상태 유지. */
    if (state.inCabin) return;                       // 오두막 안은 세로형 TV 만 — 여기서 깨우지 않는다
    if (unlockStageAudioOnGesture()) return;
    if (pendingAutoMusic && !musicOn && !tvAudibleNow() && !stageScreenSounding()) {
      resumeAutoMusic();
    }
  }, { passive: true, capture: true });
});

function setMusic(on, isAuto = false) {
  if (!on) cabinBgmWasOn = false;
  if (!isAuto) {
    /* 사람이 직접 '광장 노래'를 켜려 하면 전광판 소리를 먼저 끈다 — 두 소리가 겹치지 않게,
       그리고 버튼을 눌렀는데 아무 일도 일어나지 않는 것처럼 보이지 않게 (안내 토스트까지). */
    if (on) plazaMusicTakesOverTv();
    tvBgmPaused = false;     // 사람이 직접 소리를 만졌으면 '영상 때문에 멈춤' 상태는 풀린다
  }
  if (!audio) { musicOn = false; world.setMusicPlaying(false); paintSound(); return; }
  /* 2026-12-23 윤승 님 — 오두막(실내)에서는 야외 BGM 이 들리지 않게: 지금은 멈춰 두고 밖으로 나가면 이어서 재생 */
  if (on && state.inCabin) {
    cabinBgmPaused = true;
    cabinBgmWasOn = true;
    audio.muted = true;
    try { audio.pause(); } catch (e) {}
    musicOn = true;
    paintSound();
    return;
  }
  if (on && CONC.inHall) {
    CONC.resumeBgm = true;
    audio.muted = true;
    try { audio.pause(); } catch (e) {}
    musicOn = true;
    paintSound();
    return;
  }
  /* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — 광장 전광판 또는 무대 전광판이 소리를 내고 있으면
     광장 BGM 은 켜지 않는다 (전광판이 조용해지면 bgmDuckTick 이 이어서 재생한다).
     2026-12-23 pm6 — 콘서트 모드(CONC.applied)에서는 야외 단일 소스가 무대 LED 로 정해져 있으므로
     첫 프레임이 오기 전에도 BGM 은 양보(대기)한다 — 콘서트장 오디오가 자리를 잡는다. */
  if (on && (bgmMustYield() || stageIsDesignatedSource())) {
    audio.muted = true;
    try { audio.pause(); } catch (e) {}
    musicOn = true;
    tvBgmPaused = true;
    paintSound();
    return;
  }
  if (on && !musicFailed) {
    /* 첫 화면에서는 metadata 만 받아 두고(preload), 실제 재생을 시작하는 이때부터 곡을 받는다 */
    if (audio.preload !== 'auto') audio.preload = 'auto';
    /* 한음시 끝 광장 BGM 복귀 페이드인 중이면 볼륨을 0 에서 시작해야 하므로 여기서 올리지 않는다 */
    if (!haneumSiFadeGuard) audio.volume = Math.max(audio.volume || 0, 0.28);
    /* 광장 라디오 — 켜는 순간 모두가 같은 곡의 같은 지점으로 들어간다 */
    if (bgmMode === 'haneum' && radioSync && !haneumSiActive) {
      radioApply(false, false);
      const r = radioNow();
      if (isAuto && radioSeekPending && r.off > 2.5 && !tvBgmPaused) {
        audio.muted = true;
        if (radioMuteTimer) clearTimeout(radioMuteTimer);
        radioMuteTimer = setTimeout(() => { clearRadioSeekMute(); }, 1200);
      } else if (!tvBgmPaused) {
        audio.muted = false;
      }
    } else if (!tvBgmPaused) {
      audio.muted = false;
    }
    audio.play().then(() => {
      pendingAutoMusic = false;
      musicOn = true;
      world.setMusicPlaying(true);
      paintSound();
    }).catch((err) => {
      musicOn = false;
      world.setMusicPlaying(false);
      const name = err && err.name;
      /* AbortError = 재생을 거는 도중 pause() 가 겹쳐 끊긴 것 (전광판 소리 때문에 비켜 주거나
         곡을 바꾸는 순간). 실패가 아니므로 '재생 불가'로 굳히지 않는다 — 다음에 다시 이어 붙인다. */
      if (name === 'AbortError') { paintSound(); return; }
      if (isAuto || name === 'NotAllowedError') {
        pendingAutoMusic = true;
      } else {
        musicFailed = true;
        toast('노래 파일을 재생하지 못했어요', 2400);
      }
      paintSound();
    });
  } else {
    pendingAutoMusic = false;
    audio.pause();
    musicOn = false;
    world.setMusicPlaying(false);
  }
  paintSound();
}

function paintSound() {
  const active = musicOn && !tvBgmPaused;
  btnSound.textContent = active ? '🔊' : '🔇';
  btnSound.classList.toggle('off', !active);
  /* 전광판 소리 때문에 잠시 멈춰 둔 상태면 그 이유를 버튼에 적어 둔다 */
  btnSound.title = active ? '광장 노래 끄기'
    : (tvBgmPaused ? '전광판 소리가 켜져 있어요 — 누르면 전광판을 끄고 광장 노래를 켭니다' : '광장 노래 켜기');
  if (ctxMusic) ctxMusic.querySelector('.lbl').textContent = '노래 선택 🎶';
}

/* 곡이 끝났을 때 — 라디오 시계에 맞춰 다음 곡으로 넘긴다(끊지 않고, 곡이 다 끝난 뒤에만).
   2026-12-14 윤승 님 "곡이 잘려서 넘어가는거같아" — 예전에는 20초마다 radioApply 가 시계를
   따라가느라 재생 중인 곡을 중간에 끊었다. 이제 시계는 '곡이 끝난 뒤'에만 본다. */
let radioAdvanceAt = 0;
function radioEndAdvance() {
  if (!audio) return;
  const now = Date.now();
  if (now - radioAdvanceAt < 900) return;      // ended 이벤트와 1.5초 폴링이 겹쳐도 두 번 넘어가지 않게
  radioAdvanceAt = now;
  if (bgmMode !== 'haneum' || !radioSync) { nextBgmTrack(false); return; }
  const r = radioNow();
  const n = r.order.length;
  let idx = r.idx !== bgmIdx ? r.idx : (bgmIdx + 1) % n;   // 시계가 앞서 있으면 시계 곡의 지금 지점부터
  let off = r.idx === idx ? r.off : 0;
  if (radioErrSkip > 0) { idx = (idx + radioErrSkip) % n; off = 0; }
  const tr = r.order[idx];
  if (!tr) { nextBgmTrack(false); return; }
  bgmIdx = idx;
  /* 시계(r.idx)와 같은 곡으로 맞춘 경우에만 시계 오프셋으로 탐색한다.
     실제 파일 길이 오차로 일찍 끝나 다음 곡(idx !== r.idx)으로 넘어갔을 때는 0초부터 재생해야
     onSeekReady → radioSeekNow 가 방금 끝난 곡으로 되돌려 놓는 현상이 생기지 않는다. */
  radioSeekPending = (r.idx === idx && off > 1.5);
  try { audio.src = tr.src; audio.load(); } catch (e) {}
  if (musicOn && !tvBgmPaused && !haneumSiActive && !bgmMustYield()) {
    const p = audio.play();
    if (p && p.catch) p.catch(() => { setTimeout(() => { if (musicOn && audio.paused) audio.play().catch(() => {}); }, 300); });
  }
  updateBgmSheetUI();
}

/* 곡 넘기기 — 기본은 라디오(시계 기준 다음 곡), [⏭️ 다음 곡] 을 직접 누른 사람(manual)만 개인 모드 */
function nextBgmTrack(showToast = true, manual = false) {
  if (manual && bgmMode === 'haneum') {
    /* 개인 모드로 내려온다 — 지금 라디오 순서를 그대로 이어 받아 다음 곡부터 */
    radioSync = false;
    radioSeekPending = false;
    BGM_TRACKS = radioOrder().slice();
  }
  if (!manual && bgmMode === 'haneum' && radioSync) {
    radioApply(true, true);
    if (showToast) {
      const t = BGM_TRACKS[bgmIdx];
      if (t) toast(`🎶 지금 재생 중: ${t.title}`, 2200);
    }
    updateBgmSheetUI();
    return;
  }
  bgmIdx = (bgmIdx + 1) % BGM_TRACKS.length;
  const tr = BGM_TRACKS[bgmIdx];
  if (audio && tr) {
    audio.src = tr.src;
    audio.load();
    if (musicOn && !tvBgmPaused && !haneumSiActive && !bgmMustYield()) {
      const p = audio.play();
      if (p && p.catch) p.catch(() => {
        setTimeout(() => { if (musicOn && audio.paused) audio.play().catch(() => {}); }, 300);
      });
    }
  }
  if (showToast && tr) toast(`🎶 지금 재생 중: ${tr.title}`, 2200);
  updateBgmSheetUI();
}

function toggleMusic() {
  if (tvBgmPaused || (musicOn && audio && (audio.paused || audio.muted))) {
    tvBgmPaused = false;
    if (audio) audio.muted = false;
    setMusic(true);
    return;
  }
  if (!musicOn) musicFailed = false;
  setMusic(!musicOn);
}
/* 시트의 모드 버튼 문구를 실제 목록 길이로 (본섭·테스트 모두 12곡) */
{
  const bh = document.getElementById('bgm-mode-haneum');
  if (bh) bh.textContent = `🎤 한음이 노래 (${REELS_BGM_TRACKS.length}곡 무한 반복)`;
  if (IS_BGM_TEST) document.documentElement.setAttribute('data-bgm-test', '1');
}
/* 검증용 — 콘솔·자동 테스트에서 현재 BGM 목록/재생 상태를 확인한다 */
window.__wcBgm = {
  isTest: () => IS_BGM_TEST,
  mode: () => bgmMode,
  tracks: () => BGM_TRACKS.map((t) => t.title),
  count: () => BGM_TRACKS.length,
  /* 검증용 — 섞이기 전 원래 목록(설정 파일 순서) */
  sourceTracks: () => REELS_BGM_TRACKS.map((t) => t.title),
  /* 검증용 — 광장 라디오 상태 (모두 같은 시계를 본다) */
  radio: () => {
    const r = radioNow();
    return {
      sync: radioSync, seed: radioSeed(), totalSec: +RADIO_TOTAL_SEC.toFixed(2),
      pos: +r.pos.toFixed(2), idx: r.idx, off: +r.off.toFixed(2),
      order: r.order.map((t) => t.title), playingIdx: bgmIdx,
    };
  },
  state: () => ({
    isTest: IS_BGM_TEST, mode: bgmMode, idx: bgmIdx, musicOn, radioSync,
    title: (BGM_TRACKS[bgmIdx] || {}).title || null,
    want: (BGM_TRACKS[bgmIdx] || {}).src || null,
    src: audio ? String(audio.src).split('/').slice(-2).join('/') : null,
    paused: audio ? audio.paused : null,
    muted: audio ? audio.muted : null,
    currentTime: audio ? +Number(audio.currentTime || 0).toFixed(2) : null,
    duration: audio && isFinite(audio.duration) ? +Number(audio.duration).toFixed(2) : null,
    error: audio && audio.error ? audio.error.code : null,
  }),
};
function updateBgmSheetUI() {
  const nowEl = document.getElementById('bgm-now');
  const cur = BGM_TRACKS[bgmIdx] || BGM_TRACKS[0];
  if (nowEl) nowEl.textContent = `지금 재생 중: ${cur ? cur.title : '—'}`;
  const syncEl = document.getElementById('bgm-sync');
  if (syncEl) {
    syncEl.textContent = bgmMode === 'carol'
      ? '🎄 캐롤은 내 기기에서만 재생돼요'
      : (radioSync ? '🎧 광장 라디오 — 지금 모두 같은 곡의 같은 지점을 듣고 있어요' : '🎵 개인 재생 — 내 순서대로 (광장 라디오에서 내려옴)');
  }
  ['haneum', 'carol'].forEach((m) => {
    const b = document.getElementById(`bgm-mode-${m}`);
    if (b) b.className = m === bgmMode ? 'btn pri' : 'btn sec';
  });
}
function setBgmMode(mode, silent = false) {
  bgmMode = mode;
  localStorage.setItem('wc_bgm_mode', mode);
  if (mode === 'haneum' && radioSync) {
    /* 라디오로 돌아오면 모두와 같은 곡·같은 지점에 맞춘다 */
    BGM_TRACKS = radioOrder();
    radioApply(false, false);
  } else {
    BGM_TRACKS = getActiveTracks();
    bgmIdx = 0;
    if (audio && BGM_TRACKS[0]) {
      audio.src = BGM_TRACKS[0].src;
    }
  }
  setMusic(true);
  updateBgmSheetUI();
  const label = mode === 'carol' ? '🎄 겨울 캐롤만' : '🎤 한음이 노래만';
  const cur = BGM_TRACKS[bgmIdx] || BGM_TRACKS[0];
  if (!silent) toast(`${label}: ${cur ? cur.title : '—'}`, 2200);
}
function onGramophoneTap() {
  updateBgmSheetUI();
  document.getElementById('bgm-sheet')?.classList.add('open');
}
['bgm-close-x', 'bgm-close-btn'].forEach((cid) => document.getElementById(cid)?.addEventListener('click', () => document.getElementById('bgm-sheet')?.classList.remove('open')));
document.getElementById('bgm-sheet')?.addEventListener('click', (e) => { if (e.target && e.target.id === 'bgm-sheet') e.currentTarget.classList.remove('open'); });
document.getElementById('bgm-mode-haneum')?.addEventListener('click', () => setBgmMode('haneum'));
document.getElementById('bgm-mode-carol')?.addEventListener('click', () => setBgmMode('carol'));
document.getElementById('bgm-next-btn')?.addEventListener('click', () => {
  if (!musicOn) setMusic(true);
  nextBgmTrack(true, true);       // 직접 누른 사람만 개인 모드로
  updateBgmSheetUI();
});

btnSound.addEventListener('click', (e) => { e.stopPropagation(); toggleMusic(); });
if (ctxMusic) ctxMusic.addEventListener('click', (e) => { e.stopPropagation(); onGramophoneTap(); });
if (audio) {
  audio.addEventListener('error', () => {
    if (!musicOn) return;
    /* 광장 라디오: 이 기기에서 파일이 안 열리면 다음 곡으로 건너뛴다 (playing 이면 카운트 해제) */
    if (bgmMode === 'haneum' && radioSync) radioErrSkip = Math.min(radioErrSkip + 1, BGM_TRACKS.length - 1);
    setTimeout(() => nextBgmTrack(false), 300);
  });
  setInterval(() => { if (musicOn && audio.ended && !haneumSiActive) radioEndAdvance(); }, 1500);
  /* 광장 라디오 어긋남 보정 — 2026-12-14 윤승 님 "노래가 잘려서 넘어가는거같아 / 안 끊기게 최대한 동기화".
     곡이 정상 재생 중이면 절대 중간에 끊고 다음 곡으로 넘기지 않는다. 라디오 시계가 앞서 있어도
     지금 곡을 끝까지 들려주고, 같은 곡 안에서 3초 넘게 어긋났을 때만 살짝 당긴다. */
  setInterval(() => {
    if (bgmMode !== 'haneum' || !radioSync || !musicOn) return;
    if (haneumSiActive || tvBgmPaused || audio.paused || audio.ended) return;
    if (!(audio.currentTime > 0)) return;
    const r = radioNow();
    if (r.idx !== bgmIdx) return;
    if (Math.abs((audio.currentTime || 0) - r.off) > 3) trySeekRadio(r.off);
  }, 20000);
}

/* ------------------------------------------------------------------ 공유 저장소 */
const SB_URL = 'https://poqisxptpkuurzfhsalm.supabase.co';
const SB_KEY = 'sb_publishable_1gnmXLFyKYTOwN3MdLoNzg_UYQqrilo';
const TABLE = 'winter_tree_ornaments';
const LS_KEY = 'haneum_winter_tree_ornaments_v1';
const LS_ONCE = 'haneum_winter_tree_saved_ids_v1';

const SB_HEADERS = {
  apikey: SB_KEY,
  Authorization: 'Bearer ' + SB_KEY,
  Accept: 'application/json',
  'Content-Type': 'application/json',
};

/* ---------------------------------------------- 눈사람·눈오리 공유 저장소 (서버에 12시간) */
const SNOW_TABLE = 'winter_snow_creations';
const ROOM_TREE_PALETTE = [
  { hex: 0x1c5934, name: '🎄 클래식 그린 트리' },
  { hex: 0xf4f7fb, name: '🤍 화이트 트리' },
  { hex: 0x8fd7ff, name: '🩵 밝은 하늘색 트리' },
  { hex: 0xf8b3d0, name: '🩷 파스텔 핑크 트리' },
  { hex: 0xf3d27a, name: '💛 샴페인 골드 트리' },
];
function applyRoomTreeColor(treeIdx, colorIdx) {
  if (!world.roomTrees || !world.roomTrees[treeIdx]) return null;
  const tg = world.roomTrees[treeIdx];
  const ci = ((Number(colorIdx) || 0) % ROOM_TREE_PALETTE.length + ROOM_TREE_PALETTE.length) % ROOM_TREE_PALETTE.length;
  tg.userData.colorIdx = ci;
  const pick = ROOM_TREE_PALETTE[ci];
  if (tg.userData.mat) tg.userData.mat.color.setHex(pick.hex);
  return pick;
}
async function saveRoomStateRemote(id, kind, val) {
  if (!id || snowRemoteOK === false) return;
  const num = Number(val) || 0;
  try {
    const delRes = await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(id)}`, {
      method: 'DELETE',
      headers: SB_HEADERS,
    });
    if (delRes.status === 404) { snowRemoteOK = false; return; }
    const postRes = await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify({
        id: String(id),
        kind: String(kind),
        x: 0,
        z: 0,
        rot: 0,
        scarf: num,
        nickname: 'room',
        species: 'deer',
        owner_id: myOwnerId,
        created_at: new Date().toISOString(),
      }),
      keepalive: true,
    });
    if (postRes.ok) snowRemoteOK = true;
  } catch (err) {}
}
async function loadRoomStateRemote() {
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${SNOW_TABLE}?id=like.room_%25&select=id,kind,scarf,created_at&order=created_at.desc`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (!res.ok) return;
    const rows = await res.json();
    if (!Array.isArray(rows)) return;
    let frameChanged = false;
    for (const r of rows) {
      if (!r || !r.id) continue;
      if (r.id.startsWith('room_tree_')) {
        const ti = parseInt(r.id.slice('room_tree_'.length), 10);
        if (!isNaN(ti)) applyRoomTreeColor(ti, r.scarf);
      } else if (r.id === 'room_fire') {
        const on = Number(r.scarf) === 1;
        world.roomFireOn = on;
        if (world.roomFlame) world.roomFlame.visible = on;
      } else if (r.id.startsWith('room_frame_')) {
        const fi = parseInt(r.id.slice('room_frame_'.length), 10);
        if (!isNaN(fi) && typeof window.__applyRoomFrameByIdx === 'function') {
          if (window.__applyRoomFrameByIdx(fi, r.scarf)) frameChanged = true;
        }
      }
    }
    if (frameChanged && typeof window.__saveRoomFramesLocal === 'function') {
      window.__saveRoomFramesLocal();
    }
    /* 2026-12-23 — 서버의 예전 photoIdx 가 새 팬콘 24장에 접혀 들어와 같은 사진이 겹치면 다시 정리 */
    if (frameChanged) { try { if (typeof dedupeFanconFrames === 'function') dedupeFanconFrames(); } catch (e) {} }
  } catch (err) {}
}
const SNOW_LOAD_LIMIT = 500;      // 최근 것부터 500개 (SNOW_KEEP_FOREVER 동안 날짜 필터 없이 불러온다)
let snowRemoteOK = null;        // null 확인 전 · true 서버 사용 중 · false 이 기기 저장만
let loadingRemoteSnow = false;

/* 내가 만든 눈사람·눈오리를 서버에도 남긴다. 테이블이 없거나 망이 죽어 있으면 조용히 기기 저장만. */
function pushSnowRemote(kind, e) {
  if (!e || !e.id || snowRemoteOK === false) return;
  const row = {
    id: String(e.id),
    kind: kind === 'duck' ? 'duck' : 'snowman',
    x: Number(e.x) || 0,
    z: Number(e.z) || 0,
    rot: Number(e.rot) || 0,
    scarf: Number(e.scarf) || 0,
    nickname: String(e.nickname != null ? e.nickname : (e.nick || '')).slice(0, 12),
    species: e.species || 'deer',
    owner_id: myOwnerId,
  };
  try {
    fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify(row),
      keepalive: true,
    }).then((res) => {
      if (res.ok) { snowRemoteOK = true; return; }
      if (res.status === 404) snowRemoteOK = false;   // 테이블이 아직 없음 — 조용히 기기 저장으로
    }).catch(() => {});
  } catch (err) { /* 네트워크 오류는 그냥 넘긴다 */ }
}

/* 채팅 한 줄을 서버(winter_snow_creations)에 kind='chat' 으로 남긴다 — 관리자 로그 조회용.
   테이블의 scarf 는 integer 라 글자를 담을 수 없어서, 글자 칸인 nickname 에 닉네임,
   species 에 채팅 내용을 담는다(눈사람·방·투표 행은 kind·id 로 구분되므로 이 행과 섞이지 않는다).
   실패해도 화면에는 아무 일도 일어나지 않도록 조용히 넘긴다. */
function pushChatRemote(nick, text) {
  const msg = String(text || '').slice(0, 40);
  if (!msg) return;
  const row = {
    id: 'chat_' + Date.now() + '_' + Math.random().toString(36).slice(2, 6),
    kind: 'chat',
    x: 0,
    z: 0,
    rot: 0,
    scarf: 0,
    nickname: String(nick || '').slice(0, 12),
    species: msg,
    owner_id: myOwnerId,
  };
  try {
    fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify(row),
      keepalive: true,
    }).catch(() => {});
  } catch (err) { /* 네트워크 오류는 그냥 넘긴다 */ }
}

/* 광장에 들어온 것도 서버에 kind='visit' 으로 남긴다 — 관리자 로그 조회용.
   startTree() 안에서 부르므로 한 세션에 한 번(처음 입장·새로고침·재입장 모두)만 기록되고,
   화면에는 아무 표시도 띄우지 않는다.
   scarf 는 integer 라 권한 글자를 담을 수 없어서 nickname 에 닉네임, species 에 'admin'/'guest' 를 담는다. */
function pushVisitRemote() {
  const row = {
    id: 'visit_' + Date.now() + '_' + Math.random().toString(36).slice(2, 6),
    kind: 'visit',
    x: 0,
    z: 0,
    rot: 0,
    scarf: 0,
    nickname: String(myNick || '').slice(0, 12),
    species: IS_ADMIN ? 'admin' : 'guest',
    owner_id: myOwnerId,
  };
  try {
    fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify(row),
      keepalive: true,
    }).catch(() => {});
  } catch (err) { /* 실패해도 입장에는 영향 없음 */ }
}

/* 내가 치운 눈사람·눈오리를 서버에서도 지운다 */
function deleteSnowRemote(id) {
  if (!id || snowRemoteOK === false) return;
  try {
    fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(id)}`, {
      method: 'DELETE',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      keepalive: true,
    }).then((res) => {
      if (res.status === 404) snowRemoteOK = false;
    }).catch(() => {});
  } catch (err) { /* 위와 같음 */ }
}

/* 서버에 세워진 눈사람 하나 */
function spawnSnowRow(row, id, mine, createdMs) {
  const x = Number(row.x), z = Number(row.z);
  if (!isFinite(x) || !isFinite(z)) return null;
  const rec = makePlayerSnowman(
    x, z, Number(row.rot) || 0,
    Number(row.scarf) || SCARF_COLORS[0],
    String(row.nickname || '밤비즈').slice(0, 12),
    mine, row.species || 'deer', { silent: true, shared: true }
  );
  if (!rec) return null;
  rec.snowId = id;
  rec.createdAt = createdMs;
  rec.ownerId = row.owner_id || '';
  rec.shared = true;              // 이미 서버에 있으니 다시 알릴 필요 없다
  knownSnowIds.add(id);
  return rec;
}

/* 서버에 놓인 눈오리 하나 */
function spawnDuckRow(row, id, mine, createdMs) {
  const x = Number(row.x), z = Number(row.z);
  if (!isFinite(x) || !isFinite(z)) return null;
  const rec = spawnSnowDuck(x, z, Number(row.rot) || 0, mine, false, true, { silent: true, species: row.species });
  if (!rec) return null;
  rec.duckId = id;
  rec.createdAt = createdMs;
  rec.ownerId = row.owner_id || '';
  rec.shared = true;
  knownSnowIds.add(id);
  return rec;
}

/* 페이지 로드 때 서버에서 눈사람·눈오리를 받아 온다.
   SNOW_KEEP_FOREVER 동안에는 created_at 날짜 필터 없이 최신 SNOW_LOAD_LIMIT개까지 모두 불러온다.
   테이블이 아직 없으면(404) 조용히 이 기기 저장으로 돌아간다 — 화면 오류·토스트 없음. */
async function loadRemoteSnow() {
  if (loadingRemoteSnow) return false;
  loadingRemoteSnow = true;
  const since = encodeURIComponent(new Date(Date.now() - SNOW_TTL_MS).toISOString());
  const dateFilter = SNOW_KEEP_FOREVER ? '' : `&created_at=gte.${since}`;
  /* 2026-12-22 윤승 님 — 최신 SNOW_LOAD_LIMIT개 밖으로 밀려난 '나다' 눈사람 2개는
     DB created_at 을 바꾸지 않고 닉네임으로 따로 불러와 항상 광장에 보이게 한다.
     ('판짱' 눈사람은 포함하지 않는다) */
  const pinnedSnowQuery = `kind=eq.snowman&nickname=eq.${encodeURIComponent('나다')}`;
  let rows = null;
  try {
    const [res, pinnedRes] = await Promise.all([
      fetch(
        `${SB_URL}/rest/v1/${SNOW_TABLE}?kind=in.(snowman,duck)${dateFilter}&order=created_at.desc&limit=${SNOW_LOAD_LIMIT}`,
        { headers: SB_HEADERS, cache: 'no-store' }
      ),
      fetch(
        `${SB_URL}/rest/v1/${SNOW_TABLE}?${pinnedSnowQuery}&order=created_at.desc&limit=50`,
        { headers: SB_HEADERS, cache: 'no-store' }
      ).catch(() => null),
    ]);
    if (!res.ok) throw new Error('status ' + res.status);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('bad payload');
    /* 최근 것부터 받아 왔으니 스폰 순서는 오래된 것 → 최신 (최근 것으로 덮어 그리는 순서) */
    data.reverse();
    rows = data;
    if (pinnedRes && pinnedRes.ok) {
      const pinned = await pinnedRes.json().catch(() => null);
      if (Array.isArray(pinned) && pinned.length) {
        const have = new Set(rows.map((r) => String(r && r.id)));
        const extra = [];
        for (const p of pinned) {              // 최신 → 오래된 순으로 받아 왔으니
          if (!p || p.id == null) continue;
          const pid = String(p.id);
          if (have.has(pid)) continue;
          have.add(pid);
          extra.push(p);
        }
        extra.reverse();                       // 오래된 것 → 최신
        rows = extra.concat(rows);             // 지정 눈사람을 먼저 세우고 최신 500개를 뒤에
      }
    }
  } catch (err) {
    snowRemoteOK = false;
    loadingRemoteSnow = false;
    restoreMySnow();                                  // 기기 저장만으로 이어서 동작
    console.info('[winter-cabin] 눈사람 공유 저장소 대신 이 기기 저장으로 동작합니다.');
    return false;
  }

  snowRemoteOK = true;
  const now = Date.now();
  for (const row of rows) {
    if (!row || row.id == null) continue;
    const id = String(row.id);
    if (knownSnowIds.has(id)) continue;
    const createdMs = Date.parse(row.created_at);
    if (!isFinite(createdMs)) continue;
    if (!SNOW_KEEP_FOREVER && now - createdMs >= SNOW_TTL_MS) continue;
    const mine = !!row.owner_id && row.owner_id === myOwnerId;
    if (row.kind === 'snowman') spawnSnowRow(row, id, mine, createdMs);
    else if (row.kind === 'duck') spawnDuckRow(row, id, mine, createdMs);
  }
  restoreMySnow({ onlyMissing: true });   // 서버로 못 올라간 내 눈사람·눈오리도 잃지 않게
  loadingRemoteSnow = false;
  return true;
}

/* 화면에 떠 있는 동안에도 12시간이 지난 눈사람·눈오리는 사르르 사라진다
   — 단 SNOW_KEEP_FOREVER 동안에는 시간 경과로 지우지 않는다(직접 누르거나 개수 상한 초과로만 정리) */
function sweepOldSnow(now = Date.now()) {
  if (SNOW_KEEP_FOREVER) return 0;
  let n = 0;
  (world.snowmen || []).forEach((s) => {
    if (!s || s.melting != null || !s.createdAt) return;
    if (now - Number(s.createdAt) < SNOW_TTL_MS) return;
    forgetSnowId(s.snowId);
    world.meltSnowman(s);
    n++;
  });
  (world.ducks || []).forEach((d) => {
    if (!d || d.melting != null || !d.createdAt) return;
    if (now - Number(d.createdAt) < SNOW_TTL_MS) return;
    forgetSnowId(d.duckId);
    world.meltSnowDuck(d);
    n++;
  });
  return n;
}
setInterval(() => { sweepOldSnow(); }, 60 * 1000);

/* ══════════════════════════════════════════════════════════════════════════
   [관리자 테스트] 정각 선물찾기 · 하늘색 선물상자 3개 · 선착 1명 · 21분 황금 버프
  -------------------- 한 라운드에서 한 사람은 딱 1개만 찾는다 (가장 먼저 찾은 1명) --------------------
   ─ 매시 정각(KST HH:00)마다 새 라운드(YYYYMMDDHH)가 열리고 상자 3개가 다시 나타난다.
   ─ 상자 1개를 찾는 즉시 선착순 순번이 매겨지고, 3명 안에 들면 21분 황금 눈덩이·황금 눈사람.
   ─ 이미 1개를 찾은 사람에게는 다른 상자가 보여도 '찾았다!'가 뜨지 않고 수집되지 않는다.
   ─ 당첨 기록은 winter_snow_creations 의 kind='gift_win', species=라운드키, owner_id=기기 id.
     id 를 giftwin_<라운드키>_<owner_id> 로 고정해 같은 라운드 중복 당첨을 기본키로 막는다.
   ─ 지금은 GIFT_EVENT(= 관리자 URL) 에서만 동작하고, 일반 링크에서는 아무것도 그리지 않는다.
   ══════════════════════════════════════════════════════════════════════════ */
const GIFT_BOX_COUNT = 3;
const MAX_GIFT_WINNERS = 1;   // 정각 라운드당 당첨 인원 — 가장 먼저 찾은 1명 (상자는 3개 그대로)
const GIFT_GOLD_MS = 21 * 60 * 1000;   // 21분 (2026-12-10 윤승 님 지시로 10분 → 21분 연장)
const GIFT_NEAR = 4.2;
const LS_GIFT_ROUND = 'wc_gift_round_v1';
const LS_GIFT_GOLD = 'wc_gift_gold_v1';

/* 상자 3곳 — 광장을 걸어 다니며 만나는 보행 구역 안쪽, 콜라이더·지붕·맵 밖은 피했다.
   ① 큰 트리 뒤편 ② 썰매 언덕 옆 설원 ③ 캠프파이어 바깥 설원 — 광장 동선을 크게 세 갈래로 나눈 자리 */
const GIFT_SPOTS = [
  { x: 0.0, z: -9.6, rot: 0.4 },
  { x: -25.5, z: 7.5, rot: 1.1 },
  { x: 16.5, z: 41.0, rot: 0.8 },
];

const gift = {
  key: '',
  found: new Set(),
  boxes: [],
  winners: [],
  closed: false,
  claimed: false,
  goldUntil: 0,
  hudEl: null,
  hudTop: null,
  hudSub: null,
  hudHidden: false,
  /* 2026-12-14 윤승 님 — "그리고 선물이벤트 공지팝업 이제 안떠도 될듯" / "문구팝업이랑 안내바"
     첫 화면의 🎁 정각 선물찾기 안내 바(HUD)와 정각 오픈 문구 팝업을 숨긴다.
     (상자는 그대로 돌아간다 — 당첨돼 황금 버프를 받으면 HUD 가 다시 펼쳐진다) */
  hudQuiet: true,
  bannerEl: null,
  lastHud: '',
  lastPoll: 0,
  announcedKey: '',
  whistleKey: '',        // 정각 시작 휘슬을 울린 라운드 키 (한 라운드 1회)
  pendingWhistle: false, // 마감 여부를 확인한 뒤 울릴 휘슬
  winnersChecked: false, // 이번 라운드 당첨자 조회가 끝났는가
};
try { gift.goldUntil = loadGoldUntil(); } catch (e) {}
/* 2026-12-14 — 첫 화면에는 선물찾기 안내 바를 띄우지 않는다(접어 둔 상태로 시작) */
gift.hudHidden = true;
const KST_OFF = 9 * 60 * 60 * 1000;
function giftKst(ts) { return new Date(ts + KST_OFF); }
function giftRoundKey(ts = Date.now()) {
  const d = giftKst(ts);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}${p(d.getUTCHours())}`;
}
function giftNextHourAt(ts = Date.now()) {
  const d = giftKst(ts);
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), d.getUTCHours() + 1) - KST_OFF;
}
function giftFmt(ms) {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

function loadGoldUntil() {
  try {
    const v = Number(localStorage.getItem(LS_GIFT_GOLD) || 0);
    if (isFinite(v) && v > Date.now() && v - Date.now() <= GIFT_GOLD_MS) return v;
    if (v) localStorage.removeItem(LS_GIFT_GOLD);
  } catch (e) {}
  return 0;
}

function isGoldBuff() {
  return GIFT_EVENT && Date.now() < gift.goldUntil;
}

/* ---------------------------------------------- 황금 눈사람 '한 판 1개' (2026-12-11)
   판 = 황금 버프가 시작된 정각 라운드(giftRoundKey). 버프는 21분이라 보통 한 판 안에서 끝나고,
   몇 시간 뒤 새 정각 판에서 또 당첨되면 goldUntil 이 새로 잡혀 판 키가 바뀐다 → 그 판 몫으로 하나 더. */
function goldBuffRoundKey() {
  if (!isGoldBuff()) return '';
  return giftRoundKey(Math.max(0, gift.goldUntil - GIFT_GOLD_MS));
}
function goldRoundUsedRounds() {
  try {
    const raw = JSON.parse(localStorage.getItem(LS_GOLD_ROUND_USED) || '{}');
    return (raw && typeof raw === 'object') ? raw : {};
  } catch (e) { return {}; }
}
function goldRoundUsed(roundKey) {
  if (!roundKey) return false;
  if (goldRoundUsedRounds()[roundKey]) return true;          // 이 기기에서 이번 판 몫을 이미 씀
  /* 같은 판에 만든 황금 눈사람이 아직 광장에 서 있어도 그 판은 이미 쓴 것으로 본다 */
  return (world.snowmen || []).some((s) => s && s.melting == null && s.mine && s.gold && s.goldRound === roundKey);
}
function markGoldRoundUsed(roundKey) {
  if (!roundKey) return;
  try {
    const map = goldRoundUsedRounds();
    map[roundKey] = Date.now();
    const kept = {};
    Object.keys(map).sort().slice(-8).forEach((k) => { kept[k] = map[k]; });   // 최근 8판만
    localStorage.setItem(LS_GOLD_ROUND_USED, JSON.stringify(kept));
  } catch (e) {}
}

/* 황금 버프(21분) 동안 눈덩이 버튼 자체도 금빛 — 버프가 끝나면 원래 하늘색으로 돌아온다 */
function paintGoldSnowBtn() {
  if (!btnSnow) return;
  const on = isGoldBuff();
  if (btnSnow._gold !== on) {
    btnSnow._gold = on;
    btnSnow.classList.toggle('gold', on);
  }
}

function loadGiftFound(key) {
  try {
    const raw = JSON.parse(localStorage.getItem(LS_GIFT_ROUND) || 'null');
    if (raw && raw.key === key && Array.isArray(raw.found)) {
      return raw.found.filter((n) => Number.isInteger(n) && n >= 0 && n < GIFT_BOX_COUNT);
    }
  } catch (e) {}
  return [];
}
function saveGiftFound() {
  try {
    localStorage.setItem(LS_GIFT_ROUND, JSON.stringify({ key: gift.key, found: [...gift.found] }));
  } catch (e) {}
}

/* ---------------- HUD · 정각 공지 배너 (관리자 모드에서만 DOM 을 만든다) ---------------- */
function ensureGiftUi() {
  if (!GIFT_EVENT || gift.hudEl) return;
  let st = document.getElementById('gift-ui-style');
  if (!st) {
    st = document.createElement('style');
    st.id = 'gift-ui-style';
    st.textContent = `
/* 왼쪽 위 — 상단 🎄 트리·🏠 버튼(top: safe-t+10, 높이 ~36px) 바로 아래에 겹치지 않게 놓는다 */
#gift-hud { position:fixed; left:max(10px, calc(env(safe-area-inset-left, 0px) + 10px)); top:calc(env(safe-area-inset-top, 0px) + 58px); z-index:72;
  padding:7px 30px 8px 13px; border-radius:15px; max-width:min(66vw, 272px);
  background:linear-gradient(160deg, rgba(10,32,52,.9), rgba(8,20,34,.92));
  border:1.5px solid rgba(140,216,255,.55); color:#eaf7ff; font-family:var(--ui); line-height:1.35;
  box-shadow:0 10px 26px rgba(0,0,0,.42), 0 0 18px rgba(120,210,255,.16); backdrop-filter:blur(6px);
  pointer-events:none; transition:top .25s ease; }
#gift-hud.hidden { display:none; }
#gift-hud .gh-x { position:absolute; top:3px; right:3px; width:19px; height:19px; padding:0; border-radius:50%;
  border:1px solid rgba(180,220,255,.42); background:rgba(255,255,255,.1); color:#dceeff;
  font-family:var(--ui); font-size:11px; line-height:1; display:grid; place-items:center; cursor:pointer;
  pointer-events:auto; -webkit-tap-highlight-color:transparent; touch-action:manipulation; }
#gift-hud .gh-x:active { transform:scale(.9); }
/* 손가락 터치 영역은 보이는 원보다 넓게 (약 40px) */
#gift-hud .gh-x::before { content:''; position:absolute; inset:-10px; border-radius:50%; }
#gift-hud .gh-top { font-size:12.5px; font-weight:800; letter-spacing:.2px; }
#gift-hud .gh-sub { font-size:11px; color:#a9d8ef; margin-top:2px; font-weight:600; word-break:keep-all; overflow-wrap:break-word; }
#gift-hud.gold { border-color:rgba(255,214,110,.85); background:linear-gradient(160deg, rgba(58,42,10,.92), rgba(34,24,8,.94)); box-shadow:0 10px 26px rgba(0,0,0,.42), 0 0 22px rgba(255,200,80,.28); }
#gift-hud.gold .gh-top { color:#ffe9a8; }
#gift-hud.gold .gh-sub { color:#f0d79a; }
#gift-hud.closed { border-color:rgba(170,190,210,.5); }
#gift-hud.closed .gh-top { color:#d7e6f5; }
/* 좁은 화면: 가운데 안내(‘드래그로 둘러보기’)·상단 두 줄과도 겹치지 않게 한 칸 내린다 */
@media (max-width: 430px){ #gift-hud { top:calc(env(safe-area-inset-top, 0px) + 92px); max-width:min(64vw, 246px); } }
/* 상단 공지 배너('업데이트 안내' 등)가 떠 있는 동안은 그 아래로 비켜 준다 */
body.ab-on #gift-hud { top:calc(env(safe-area-inset-top, 0px) + 186px); }
@media (max-width: 430px){ body.ab-on #gift-hud { top:calc(env(safe-area-inset-top, 0px) + 196px); } }#gift-round-banner { position:fixed; top:calc(var(--safe-t) + 190px); left:50%; transform:translate(-50%,-8px); z-index:92;
  width:max-content; max-width:92vw; padding:12px 20px; border-radius:18px; text-align:center;
  background:linear-gradient(160deg, rgba(12,34,56,.94), rgba(10,22,38,.95));
  border:2px solid rgba(140,220,255,.9); color:#eaf9ff; font-family:var(--ui); font-size:13px; font-weight:800; line-height:1.5;
  box-shadow:0 14px 34px rgba(0,0,0,.5), 0 0 24px rgba(120,210,255,.24); backdrop-filter:blur(8px);
  opacity:0; pointer-events:none; transition:opacity .3s ease, transform .3s ease; }
#gift-round-banner.on { opacity:1; transform:translate(-50%,0); }
`;
    document.head.appendChild(st);
  }
  const hud = document.createElement('div');
  hud.id = 'gift-hud';
  hud.innerHTML = '<button class="gh-x" type="button" aria-label="선물찾기 접기">✕</button>'
    + '<div class="gh-top">🎁 정각 선물찾기</div><div class="gh-sub">준비 중…</div>';
  document.body.appendChild(hud);
  gift.hudEl = hud;
  gift.hudTop = hud.querySelector('.gh-top');
  gift.hudSub = hud.querySelector('.gh-sub');
  const hx = hud.querySelector('.gh-x');
  if (hx) hx.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); hideGiftHud(); });

  const bn = document.createElement('div');
  bn.id = 'gift-round-banner';
  document.body.appendChild(bn);
  gift.bannerEl = bn;
}

/* × 로 접기 — 새 정각 라운드가 시작되거나 황금 버프를 새로 받으면 다시 펼친다 */
function hideGiftHud() {
  gift.hudHidden = true;
  if (gift.hudEl) gift.hudEl.classList.add('hidden');
}
function showGiftHud() {
  if (!gift.hudHidden) return;
  gift.hudHidden = false;
  if (gift.hudEl) gift.hudEl.classList.remove('hidden');
  gift.lastHud = '';
}

let giftBannerTimer = null;
function showGiftBanner(text, ms = 7000, mode = 'open') {
  if (!GIFT_EVENT) return;
  ensureGiftUi();
  const el = gift.bannerEl;
  if (!el) return;
  el.textContent = text;
  el.style.whiteSpace = 'pre-line';
  if (mode === 'win') {
    el.style.borderColor = 'rgba(255,214,110,.95)';
    el.style.color = '#fff3cf';
  } else {
    el.style.borderColor = 'rgba(140,220,255,.9)';
    el.style.color = '#eaf9ff';
  }
  el.classList.add('on');
  clearTimeout(giftBannerTimer);
  giftBannerTimer = setTimeout(() => el.classList.remove('on'), ms);
}

function paintGiftHud() {
  if (!GIFT_EVENT) return;
  ensureGiftUi();
  if (!gift.hudEl) return;
  const nWin = Math.min(MAX_GIFT_WINNERS, gift.winners.length);
  const left = Math.max(0, MAX_GIFT_WINNERS - nWin);
  const goldLeft = Math.max(0, gift.goldUntil - Date.now());
  const roundLeft = Math.max(0, giftNextHourAt() - Date.now());
  let top, sub, subHtml = '', cls = '';
  if (goldLeft > 0) {
    top = `✨ 황금 눈 ${giftFmt(goldLeft)}`;
    sub = `🎁 선물찾기 마감 · 21분 황금 버프 중`;
    cls = 'gold';
  } else if (nWin >= MAX_GIFT_WINNERS) {
    top = '🎁 이번 시간 마감';
    sub = `다음 정각에 다시 오픈! · ${giftFmt(roundLeft)} 남음`;
    subHtml = `다음 정각에 다시 오픈!<br>${giftFmt(roundLeft)} 남음`;
    cls = 'closed';
  } else {
    top = `🎁 정각 선물찾기 · 아직 아무도 못 찾음`;
    /* '새 라운드'가 좁은 화면에서 '새 라 / 운드'로 쪼개지지 않도록 시간 앞에서 줄을 바꾼다 */
    const line1 = `내 상자 ${gift.found.size > 0 ? 1 : 0}/1 · 남은 자리 ${left}`;
    sub = `${line1} · ${giftFmt(roundLeft)} 후 새 라운드`;
    subHtml = `${line1}<br>${giftFmt(roundLeft)} 후 새 라운드`;
  }
  const sig = `${top}|${sub}|${cls}`;
  if (sig !== gift.lastHud) {
    gift.lastHud = sig;
    gift.hudEl.className = cls;
    if (gift.hudTop) gift.hudTop.textContent = top;
    if (gift.hudSub) gift.hudSub.innerHTML = subHtml || escapeHtml(sub);
  }
  gift.hudEl.classList.toggle('hidden', !!gift.hudHidden);
}

/* 정각 휘슬 — 라운드가 실제로 열린 순간에 한 번.
   ─ 접속 중 :00 (라운드 키 경계): 새 라운드는 반드시 열려 있으니 즉시 울린다.
   ─ 새로고칠·늦게 들어온 사람: 정각 +20초 창에서만, 그리고 "아직 마감 전"일 때만.
     마감 여부는 서버 당첨자 조회가 끝난 뒤에 판단한다(늦은 접속이 이미 끝난
     라운드에서 울리지 않게).
   ─ 화면을 보지 않는 탭, 소리 끔(🔇), 인트로 화면에서는 울리지 않는다. */
const GIFT_WHISTLE_GRACE_MS = 20 * 1000;
function giftRoundAge() {
  return Date.now() - (giftNextHourAt() - 60 * 60 * 1000);
}
function maybeGiftWhistle(isBoundary) {
  if (!GIFT_EVENT || !state.started || state.intro) return;
  if (!musicOn) return;                          // 상단 소리 끔(🔇)이면 조용히
  if (gift.whistleKey && gift.whistleKey === gift.key) return;   // 이번 라운드에 이미 울림
  if (document.hidden) return;
  const age = giftRoundAge();
  if (age < 0 || age > GIFT_WHISTLE_GRACE_MS) return;           // 정각 직후가 아니면 조용히
  if (isBoundary) { gift.whistleKey = gift.key; playWhistleSfx(); return; }
  if (gift.closed || gift.winners.length >= MAX_GIFT_WINNERS) return;   // 이미 마감
  if (gift.winnersChecked) { gift.whistleKey = gift.key; playWhistleSfx(); return; }
  gift.pendingWhistle = true;      // 첫 당첨자 조회가 끝나면 그때 판단한다
}
function flushGiftWhistle() {
  if (!gift.pendingWhistle) return;
  gift.pendingWhistle = false;
  if (!GIFT_EVENT || !state.started || state.intro || !musicOn) return;
  if (gift.whistleKey && gift.whistleKey === gift.key) return;
  if (gift.closed || gift.winners.length >= MAX_GIFT_WINNERS) return;   // 마감 — 울리지 않는다
  if (giftRoundAge() > GIFT_WHISTLE_GRACE_MS) return;
  gift.whistleKey = gift.key;
  playWhistleSfx();
}

function announceGiftRound(isBoundary) {
  if (!GIFT_EVENT) return;
  /* 첫 화면 정리(2026-12-14) — 안내 바를 접어 둔 상태면 정각 팝업·휘슬도 내보내지 않는다 */
  if (gift.hudQuiet && gift.hudHidden) return;
  maybeGiftWhistle(isBoundary);      // 배너와 별개로 정각 시작 휘슬은 반드시 1회
  if (!isBoundary) {
    if (gift.announcedKey === gift.key) return;
    /* 정각에 막 들어온 경우에만 — 라운드가 한참 지난 뒤 새로고침에는 조용히 */
    const startedAt = giftNextHourAt() - 60 * 60 * 1000;
    gift.announcedKey = gift.key;
    if (Date.now() - startedAt > 10 * 60 * 1000) return;
  }
  gift.announcedKey = gift.key;
  showGiftBanner('🎁 정각 선물찾기 오픈!\n하늘색 선물상자 중 1개를 가장 먼저 찾은 1명에게\n황금 눈덩이 · 황금 눈사람 · 황금 눈오리 21분!', 7000);
}

/* ---------------- 서버: 라운드 당첨자 ---------------- */
function applyGoldFromRow(row) {
  const t = Date.parse(row && row.created_at);
  if (!isFinite(t)) return;
  const remaining = GIFT_GOLD_MS - Math.max(0, Date.now() - t);
  if (remaining <= 0) return;
  const until = Date.now() + Math.min(GIFT_GOLD_MS, remaining);
  if (until > gift.goldUntil + 800) {
    gift.goldUntil = until;
    try { localStorage.setItem(LS_GIFT_GOLD, String(until)); } catch (e) {}
    gift.lastHud = '';
    showGiftHud();            // 황금 버프를 새로 받으면 접어 두었던 HUD 도 다시 펼친다
    paintGiftHud();
    paintGoldSnowBtn();       // 눈덩이 버튼도 바로 금빛으로
    setMyNickLabel();     // 👑 이름표
    broadcastPos();       // 다른 화면에도 곧바로 왕관
  }
}

/* 라운드가 마감(가장 먼저 찾은 1명)되면 광장의 하늘색 상자 3개를 숨기고, 다음 정각에 다시 보인다 */
function applyGiftBoxVisibility() {
  if (!GIFT_EVENT || !world || typeof world.setGiftBoxesVisible !== 'function') return;
  const hidden = !!gift.closed;
  if (gift._boxHidden === hidden) return;      // 이미 같은 상태
  gift._boxHidden = hidden;
  world.setGiftBoxesVisible(!hidden);
}

function applyGiftWinners(rows) {
  const seen = new Set();
  const uniq = [];
  for (const r of rows || []) {
    if (!r) continue;
    const oid = String(r.owner_id || '');
    const k = oid || String(r.id || '');
    if (seen.has(k)) continue;
    seen.add(k);
    uniq.push(r);
  }
  const wasClosed = gift.closed;
  gift.winners = uniq;
  gift.closed = uniq.length >= MAX_GIFT_WINNERS;
  applyGiftBoxVisibility();
  const mine = uniq.find((r) => r.owner_id && r.owner_id === myOwnerId);
  if (mine) applyGoldFromRow(mine);
  if (gift.closed && !wasClosed) {
    /* 마감 — 광장의 상자도 함께 사라진다(다음 정각에 다시) */
    toast(`🎁 이번 정각 선물찾기는 마감됐어요! 가장 먼저 찾은 1명이 당첨 🎁 다음 정각에 다시 오픈!`, 3600);
  }
  gift.lastHud = '';
  paintGiftHud();
  gift.winnersChecked = true;      // 당첨자 조회 결과를 알았으니 미뤄 둔 휘슬을 판단한다
  flushGiftWhistle();
}

async function fetchGiftWinners() {
  if (!GIFT_EVENT || !gift.key) return gift.winners;
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${SNOW_TABLE}?kind=eq.gift_win&species=eq.${encodeURIComponent(gift.key)}&select=id,owner_id,nickname,created_at&order=created_at.asc&limit=20`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (!res.ok) return gift.winners;
    const rows = await res.json();
    if (Array.isArray(rows)) applyGiftWinners(rows);
  } catch (e) {}
  return gift.winners;
}

async function claimGiftWin() {
  if (!GIFT_EVENT || !gift.key) return;
  if (gift.claimed) return;
  gift.claimed = true;
  await fetchGiftWinners();
  const preMine = gift.winners.findIndex((r) => r.owner_id === myOwnerId);
  if (preMine >= 0) {
    /* 이미 이번 라운드 당첨자 — 새로고침했을 때 같은 축하를 두 번 띄우지 않는다 */
    applyGoldFromRow(gift.winners[preMine]);
    gift.lastHud = '';
    paintGiftHud();
    return;
  }
  if (gift.closed) {
    toast('아쉽지만 이번 시간 마감이에요 — 다음 정각에 다시! 🎁', 3600);
    return;
  }
  const id = `giftwin_${gift.key}_${myOwnerId}`;   // 같은 라운드·같은 기기는 한 번만
  try {
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify({
        id,
        kind: 'gift_win',
        x: 0, z: 0, rot: 0, scarf: 0,
        nickname: String(myNick || '밤비즈').slice(0, 12),
        species: gift.key,
        owner_id: myOwnerId,
      }),
    });
  } catch (e) {}
  broadcast('gift_win', { key: gift.key, nick: myNick, ownerId: myOwnerId });
  const rows = await fetchGiftWinners();
  const rank = rows.findIndex((r) => r.owner_id === myOwnerId);
  if (rank >= 0 && rank < MAX_GIFT_WINNERS) {
    applyGoldFromRow(rows[rank]);
    bumpProfile('gifts');
    toast(`🎉 가장 먼저 찾았다! 21분 동안 황금 눈덩이 · 황금 눈사람 · 황금 눈오리!`, 4600);
    showBubble(deer.root, `🎁 정각 선물 찾았다! (선착 1명)`, 2.5);   // dur 는 초 단위
    showGiftBanner(`🎉 선착 1명 당첨!\n지금부터 21분, 황금 눈덩이 · 황금 눈사람 · 황금 눈오리!`, 8000, 'win');
    const at = player.pos.clone(); at.y += 1.2;
    spawnGoldFx(at, 30);
    playPopSfx();
  } else {
    gift.closed = true;
    applyGiftBoxVisibility();
    toast(`아쉽지만 이번 회차는 이미 마감됐어요 (선착 1명) — 다음 정각에 다시 도전! 🎁`, 4000);
  }
  gift.lastHud = '';
  paintGiftHud();
}

/* ---------------- 상자 배치 · 수집 ---------------- */
function buildGiftBoxes() {
  if (!GIFT_EVENT || !world || !world.addGiftBox) return;
  world.clearGiftBoxes();
  gift.boxes = [];
  GIFT_SPOTS.forEach((s, i) => {
    if (gift.found.has(i)) return;   // 내가 찾은 상자만 내 화면에서 사라진다
    const rec = world.addGiftBox({ x: s.x, z: s.z, rot: s.rot, idx: i });
    if (rec) gift.boxes.push(rec);
  });
}

function nearestGiftBox(maxDist = GIFT_NEAR) {
  if (!GIFT_EVENT || !world.giftBoxes) return null;
  if (gift.found.size > 0) return null;      // 이번 라운드에서 이미 1개 찾음 — 버튼을 띄우지 않는다
  if (gift.closed) return null;              // 마감
  let best = null;
  let bd = maxDist;
  for (const b of world.giftBoxes) {
    if (!b || b.taken) continue;
    const d = Math.hypot(player.pos.x - b.group.position.x, player.pos.z - b.group.position.z);
    if (d < bd) { bd = d; best = b; }
  }
  return best;
}

function collectGiftBox(idx) {
  if (!GIFT_EVENT) return false;
  if (gift.found.size > 0) { toast('이번 정각에는 이미 선물상자를 찾았어요 — 다음 정각에 다시! 🎁', 2600); return false; }
  if (gift.closed) { toast('이번 정각 선물찾기는 이미 마감됐어요 (선착 1명) — 다음 정각에 다시! 🎁', 2800); return false; }
  const rec = (world.giftBoxes || []).find((b) => b.idx === idx && !b.taken);
  if (!rec) return false;
  world.collectGiftBox(rec);
  gift.found.add(idx);
  saveGiftFound();
  const at = rec.group.position.clone();
  at.y += 0.45;
  burst(at, 26, 2.4, 2.2);
  spawnGoldFx(at, 6);
  playPopSfx();
  toast('🎁 하늘색 선물상자를 찾았다!', 2000);
  gift.lastHud = '';
  paintGiftHud();
  setTimeout(() => claimGiftWin(), 220);     // 찾는 즉시 선착순 순번 도전
  return true;
}

function setupGiftRound(force) {
  if (!GIFT_EVENT || !state.started) return;
  ensureGiftUi();
  const key = giftRoundKey();
  if (!force && key === gift.key && gift.boxes.length && !gift.closed) return;
  const prev = gift.key;
  gift.key = key;
  gift.found = new Set(loadGiftFound(key));
  gift.winners = [];
  gift.closed = false;
  gift._boxHidden = null;          // 새 라운드 — 상자를 다시 보이게
  gift.claimed = false;
  gift.lastPoll = 0;
  gift.lastHud = '';
  gift.winnersChecked = false;   // 새 라운드 — 당첨자 조회 전
  gift.pendingWhistle = false;
  gift.goldUntil = loadGoldUntil();
  if (prev && prev !== key && !gift.hudQuiet) showGiftHud();            // 새 정각 라운드가 시작되면 다시 보인다
  buildGiftBoxes();
  applyGiftBoxVisibility();
  paintGiftHud();
  paintGoldSnowBtn();
  fetchGiftWinners();
  announceGiftRound(!!prev && prev !== key);
  if (gift.found.size > 0) setTimeout(() => claimGiftWin(), 700);
}

function giftTick() {
  if (!GIFT_EVENT || !state.started) return;
  const key = giftRoundKey();
  if (key !== gift.key) { setupGiftRound(); return; }
  if (Date.now() >= gift.goldUntil && gift.goldUntil) {
    gift.goldUntil = 0;
    try { localStorage.removeItem(LS_GIFT_GOLD); } catch (e) {}
    toast('✨ 황금 모드가 끝났어요 — 상자는 다음 정각에 다시 나타나요!', 3200);
    gift.lastHud = '';
    paintGoldSnowBtn();
    setMyNickLabel();
    broadcastPos();
  }
  if (!gift.closed && gift.winners.length < MAX_GIFT_WINNERS && Date.now() - gift.lastPoll > 5000) {
    gift.lastPoll = Date.now();
    fetchGiftWinners();
  }
  applyGiftBoxVisibility();      // 서버·방송으로 마감이 늦게 들어와도 한 박자 안에 숨긴다
  paintGiftHud();
}
setInterval(giftTick, 1000);
document.addEventListener('visibilitychange', () => {
  if (!GIFT_EVENT || document.hidden) return;
  gift.lastPoll = 0;
  giftTick();
});

/* ══════════════════════════════════════════════════════════════════════════
   [관리자 테스트] 📊 내 프로필 · 활동 기록 — 캐릭터 꾸미기와 닉네임 변경을 한 창에
   ─ 수치는 localStorage(wc_profile_stats_v1)에 즉시 저장돼 새로고침해도 이어진다.
   ─ GIFT_EVENT(= 관리자 URL) 에서만 버튼·창이 생기고, 일반 링크는 기존 그대로다.
   ══════════════════════════════════════════════════════════════════════════ */
const LS_PROFILE = 'wc_profile_stats_v1';
const PROFILE_KEYS = ['throws', 'goldThrows', 'snowmen', 'goldSnowmen', 'ducks', 'goldDucks', 'gifts', 'wins'];
const profileStats = (() => {
  const out = {};
  PROFILE_KEYS.forEach((k) => { out[k] = 0; });
  try {
    const raw = JSON.parse(localStorage.getItem(LS_PROFILE) || '{}');
    if (raw && typeof raw === 'object') {
      PROFILE_KEYS.forEach((k) => { const v = Number(raw[k]); if (isFinite(v) && v > 0) out[k] = Math.floor(v); });
    }
  } catch (e) {}
  return out;
})();
function saveProfileStats() {
  try { localStorage.setItem(LS_PROFILE, JSON.stringify(profileStats)); } catch (e) {}
}
function bumpProfile(key, n = 1) {
  if (!PROFILE_KEYS.includes(key)) return;
  profileStats[key] = (Number(profileStats[key]) || 0) + n;
  saveProfileStats();
  if (profileOpen) paintProfile();
}

let pfModal = null;
let pfMeEl = null;
let pfStatsEl = null;
let profileOpen = false;

function ensureProfileUi() {
  if (pfModal) return;
  let st = document.getElementById('pf-style');
  if (!st) {
    st = document.createElement('style');
    st.id = 'pf-style';
    st.textContent = `
#pf-modal { position:fixed; inset:0; z-index:97; display:none; align-items:center; justify-content:center;
  background:rgba(4,10,20,.72); backdrop-filter:blur(8px); padding:calc(var(--safe-t) + 12px) 12px calc(var(--safe-b) + 12px); }
#pf-card { width:min(430px, 94vw); max-height:88svh; overflow:auto; -webkit-overflow-scrolling:touch; touch-action:pan-y;
  background:linear-gradient(170deg, #1b2b3f, #121c2b 60%, #0e1622);
  border:1.6px solid rgba(160,220,255,.42); border-radius:22px; color:#eaf6ff; font-family:var(--ui);
  box-shadow:0 26px 60px rgba(0,0,0,.62), 0 0 30px rgba(120,200,255,.16); padding:16px 16px 14px; }
#pf-card::-webkit-scrollbar { width:6px; }
#pf-card::-webkit-scrollbar-thumb { background:rgba(140,200,240,.32); border-radius:6px; }
#pf-card .who-card { width:100% !important; max-width:none !important; background:transparent !important; border:0 !important; box-shadow:none !important; padding:0 !important; margin:0 !important; }
#pf-card .who-card .sheet-head h2 { font-size:15px !important; color:#cfe9ff; }
#pf-card .who-card .sheet-head p { font-size:10.5px !important; color:#8fb4d8; }
#pf-head { display:flex; align-items:flex-start; justify-content:space-between; gap:10px; margin-bottom:10px; }
#pf-title { font-size:18px; font-weight:900; letter-spacing:.3px; }
#pf-sub { font-size:11px; color:#9dc2df; margin-top:3px; }
#pf-x { width:32px; height:32px; flex:0 0 auto; border-radius:50%; border:1px solid rgba(180,220,255,.35);
  background:rgba(255,255,255,.07); color:#eaf6ff; font-size:14px; cursor:pointer; }
#pf-me { display:flex; align-items:center; gap:10px; padding:10px 12px; margin-bottom:12px; border-radius:14px;
  background:linear-gradient(135deg, rgba(60,120,180,.22), rgba(30,60,95,.22)); border:1px solid rgba(150,210,255,.28); }
#pf-me .pf-emoji { font-size:26px; line-height:1; }
#pf-me .pf-name { font-size:16px; font-weight:800; }
#pf-me .pf-kind { font-size:11px; color:#9dc2df; margin-top:2px; }
#pf-crown { margin-left:auto; font-size:10.5px; font-weight:800; color:#3a2a06; background:linear-gradient(180deg,#ffe58f,#ffc93c);
  border-radius:999px; padding:4px 9px; box-shadow:0 0 12px rgba(255,200,80,.45); }
.pf-sec { font-size:11px; font-weight:800; color:#88b6d6; letter-spacing:.06em; margin:14px 0 6px; }
#pf-stats { display:flex; flex-direction:column; gap:6px; }
.pf-row { display:flex; align-items:center; gap:9px; padding:6px 11px; border-radius:12px;
  background:rgba(255,255,255,.055); border:1px solid rgba(255,255,255,.07); }
.pf-row .pf-em { font-size:17px; width:22px; text-align:center; }
.pf-row .pf-lb { font-size:12.5px; font-weight:700; }
.pf-row .pf-sb { font-size:10.5px; color:#9dc2df; margin-top:1px; }
.pf-row .pf-num { margin-left:auto; font-size:16px; font-weight:900; color:#ffd782; }
.pf-row .pf-num small { font-size:10px; color:#9dc2df; font-weight:600; margin-left:2px; }
#pf-card .who-members, #pf-card .who-members-title, #pf-card .who-card .sheet-head, #pf-card .who-card .who-note { display:none !important; }
#pf-card .who-card .who-nick-row { margin-top:8px !important; }
#pf-note { margin-top:12px; font-size:10.5px; color:#7fa3bf; text-align:center; line-height:1.5; }
`;
    document.head.appendChild(st);
  }
  const wrap = document.createElement('div');
  wrap.id = 'pf-modal';
  wrap.innerHTML = `
    <div id="pf-card">
      <div id="pf-head">
        <div>
          <div id="pf-title">👤 내 프로필</div>
          <div id="pf-sub">광장에서 쌓은 나의 겨울 기록</div>
        </div>
        <button id="pf-x" type="button" aria-label="닫기">✕</button>
      </div>
      <div id="pf-me"></div>
      <div class="pf-sec">내 캐릭터 · 닉네임</div>
      <div id="pf-who-slot"></div>
      <div class="pf-sec">활동 기록</div>
      <div id="pf-stats"></div>
      <div id="pf-note">기록은 이 기기에 저장돼요 · 새로고침해도 유지</div>
    </div>`;
  document.body.appendChild(wrap);
  pfModal = wrap;
  pfMeEl = wrap.querySelector('#pf-me');
  pfStatsEl = wrap.querySelector('#pf-stats');

  /* 기존 '내 캐릭터' 카드를 이 창 안으로 옮겨 하나의 프로필로 묶는다 */
  const whoCard = document.querySelector('#who .who-card');
  const slot = wrap.querySelector('#pf-who-slot');
  if (whoCard && slot) {
    slot.appendChild(whoCard);
    whoCard.style.maxHeight = 'none';
  }
  wrap.querySelector('#pf-x').addEventListener('click', closeProfile);
  wrap.addEventListener('click', (e) => { if (e.target === wrap) closeProfile(); });
  const whoClose = document.getElementById('who-close');
  if (whoClose) whoClose.addEventListener('click', (e) => { e.preventDefault(); closeProfile(); });
}

function paintProfile() {
  if (!pfMeEl) return;
  const emoji = SPECIES_EMOJI[myStyleState.species] || '🦌';
  const kind = SPECIES_LABEL[myStyleState.species] || '밤비';
  const crowned = GIFT_EVENT && isGoldBuff();   // 황금 버프는 정각 선물찾기가 열린 곳에서만
  pfMeEl.innerHTML = `
    <span class="pf-emoji">${emoji}</span>
    <div>
      <div class="pf-name">${escapeHtml(myNick)}</div>
      <div class="pf-kind">${kind} · 지금 이 광장의 나</div>
    </div>
    ${crowned ? `<span id="pf-crown">👑 ${BDAY.applied ? '생일 왕관 버프 중' : '황금 버프 중'}</span>` : ''}`;
  const st = profileStats;
  const rows = [
    ['❄️', '던진 눈덩이', st.throws, GIFT_EVENT ? `✨ 황금 눈덩이 ${st.goldThrows}` : '', ''],
    ['⛄', '만든 눈사람', st.snowmen, GIFT_EVENT ? `✨ 황금 눈사람 ${st.goldSnowmen}` : '', ''],
    ['🦆', '만든 눈오리', st.ducks, GIFT_EVENT ? `✨ 황금 눈오리 ${st.goldDucks}` : '', ''],
    ...(GIFT_EVENT ? [['🎁', '정각 선물 찾기', st.gifts, '선착순 당첨', '회']] : []),
    ['🏆', '미니게임 승리', st.wins, '1:1 눈싸움 · 눈오리 대결', '회'],
  ];
  pfStatsEl.innerHTML = rows.map(([em, lb, num, sb, unit]) => `
    <div class="pf-row">
      <span class="pf-em">${em}</span>
      <div><div class="pf-lb">${lb}</div>${sb ? `<div class="pf-sb">${sb}</div>` : ''}</div>
      <div class="pf-num">${num}<small>${unit}</small></div>
    </div>`).join('');
}

function openProfile() {
  ensureProfileUi();
  if (!pfModal) return;
  profileOpen = true;
  if (whoNick) whoNick.value = myNick;
  if (typeof paintWho === 'function') paintWho();
  paintProfile();
  pfModal.style.display = 'flex';
}
function closeProfile() {
  profileOpen = false;
  if (pfModal) pfModal.style.display = 'none';
}

const btnProfile = $('btn-profile');
if (btnProfile) {
  btnProfile.style.display = '';
  btnProfile.addEventListener('click', (e) => { e.stopPropagation(); openProfile(); });
}

const SAMPLE_ORNAMENTS = [
  { id: 'sample-1', nickname: '첫눈밤비', message: '올해도 한음이랑 같이 크리스마스 🎄', shape: 'star', color: 'gold', pattern: 'glitter', slot_index: 4 },
  { id: 'sample-2', nickname: '달빛밤비', message: '트리에 소원 빌었어요. 무대에서 만나요!', shape: 'ball', color: 'red', pattern: 'stripe', slot_index: 18 },
  { id: 'sample-3', nickname: '눈송이밤비', message: '한음이 노래 들으면서 꾸미는 중 ❄️', shape: 'snow', color: 'sky', pattern: 'plain', slot_index: 33 },
  { id: 'sample-4', nickname: '딸기밤비', message: '우리 모두 메리 크리스마스 🤍', shape: 'ribbon', color: 'pink', pattern: 'glitter', slot_index: 47 },
  { id: 'sample-5', nickname: '사탕밤비', message: '지팡이사탕처럼 달콤한 하루 되세요', shape: 'candy', color: 'mint', pattern: 'stripe', slot_index: 58 },
  { id: 'sample-6', nickname: '별밤비', message: '트리 꼭대기 별처럼 반짝이길 ⭐', shape: 'bell', color: 'silver', pattern: 'plain', slot_index: 66 },
  { id: 'sample-7', nickname: '겨울밤비', message: '오두막에서 마시멜로 굽는 소리 들려요', shape: 'ball', color: 'mint', pattern: 'glitter', slot_index: 72 },
  { id: 'sample-8', nickname: '노래밤비', message: 'DAYDREAM 트랙처럼 포근한 겨울 되기를', shape: 'star', color: 'sky', pattern: 'plain', slot_index: 79 },
].map((o, i) => ({ ...o, created_at: new Date(Date.now() - (i + 1) * 3600 * 1000 * 7).toISOString() }));

let ornamentList = [];       // 화면에 달린 오너먼트(데이터)
let remoteOK = false;        // 테이블 읽기/쓰기 가능 여부
let loadingOrnaments = false;

const seenIds = new Set();

function readLocal() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    const arr = raw ? JSON.parse(raw) : [];
    return Array.isArray(arr) ? arr : [];
  } catch (e) { return []; }
}
function writeLocal(list) {
  try {
    const old = readLocal();
    const merged = [...list, ...old].slice(0, 120);
    localStorage.setItem(LS_KEY, JSON.stringify(merged));
  } catch (e) {}
}

function parseRow(r) {
  return {
    id: String(r.id != null ? r.id : 'row-' + Math.random().toString(36).slice(2)),
    nickname: String(r.nickname || '').slice(0, 12),
    message: String(r.message || '').slice(0, 200),
    shape: ORNAMENT_SHAPES.includes(r.shape) ? r.shape : 'ball',
    color: ORNAMENT_COLORS[r.color] ? r.color : 'red',
    pattern: ORNAMENT_PATTERNS.includes(r.pattern) ? r.pattern : 'plain',
    slot_index: Number.isFinite(r.slot_index) ? r.slot_index : 0,
    created_at: r.created_at || new Date().toISOString(),
    pin: r.pin != null ? String(r.pin).slice(0, 16) : '',
  };
}

function addToTree(item, animate) {
  if (!item || seenIds.has(item.id)) return null;
  seenIds.add(item.id);
  ornamentList.push(item);
  const rec = world.addOrnament(item, item.slot_index, animate);
  paintCounts();
  return rec;
}

function paintCounts() {
  const n = ornamentList.length;
  if (ornCountEl) ornCountEl.textContent = String(n);
  if (decoCountLine) decoCountLine.textContent = `지금 트리에 ${n}개의 오너먼트가 달려 있어요`;
  if (listSub) listSub.textContent = n ? `${n}개의 메모가 트리에 달려 있어요` : '아직 달린 메모가 없어요';
}

async function loadOrnaments() {
  if (loadingOrnaments) return;
  loadingOrnaments = true;
  let list = [];
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${TABLE}?select=id,nickname,message,shape,color,pattern,slot_index,created_at&order=created_at.asc&limit=2000`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (!res.ok) throw new Error('status ' + res.status);
    const rawRows = await res.json();
    const rows = Array.isArray(rawRows) ? rawRows.filter((r) => Number(r.slot_index) < 250) : [];
    if (!Array.isArray(rows)) throw new Error('bad payload');
    remoteOK = true;
    list = rows.map(parseRow);
  } catch (err) {
    remoteOK = false;
    list = [...readLocal().map(parseRow), ...SAMPLE_ORNAMENTS];
  }
  // 중복 제거(로컬 + 원격)
  const uniq = [];
  const ids = new Set();
  for (const it of list) {
    if (ids.has(it.id)) continue;
    ids.add(it.id);
    uniq.push(it);
  }
  if (!uniq.length) uniq.push(...SAMPLE_ORNAMENTS);
  ornamentList = [];
  seenIds.clear();
  world.clearOrnaments();
  uniq.forEach((it) => addToTree(it, false));
  loadingOrnaments = false;
  paintCounts();
  if (!remoteOK) {
    // 테이블이 아직 없을 때 — 조용히 이 기기 저장으로 동작
    console.info('[winter-tree] 공유 저장소 대신 이 기기 저장 + 샘플 오너먼트로 동작합니다.');
  }
}

async function saveOrnament(data) {
  const slot = world.freeSlotIndex(decoTarget);
  const payload = { ...data, slot_index: slot };
  /* 저장은 remoteOK 와 상관없이 항상 서버로 시도한다 (2026-12-14).
     예전에는 remoteOK=false 일 때 POST 를 건너뛰고 이 기기(localStorage)에만 저장해,
     다는 데는 성공한 것처럼 보이지만 남에게는 보이지 않는 오너먼트가 조용히 생겼다.
     실패는 여기서 삼키지 않고 그대로 던져서 decoForm 쪽 catch 가 사용자에게 알린다. */
  const res = await fetch(`${SB_URL}/rest/v1/${TABLE}`, {
    method: 'POST',
    headers: { ...SB_HEADERS, Prefer: 'return=representation' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error('status ' + res.status);
  const rows = await res.json();
  if (!Array.isArray(rows) || !rows.length) throw new Error('no row');
  remoteOK = true;
  return parseRow(rows[0]);
}

/* 오너먼트 삭제 — 비밀번호 확인 */
function removeFromTree(id) {
  const idx = ornamentList.findIndex((x) => String(x.id) === String(id));
  if (idx >= 0) ornamentList.splice(idx, 1);
  seenIds.delete(String(id));
  world.removeOrnament(id);
  paintCounts();
  if (listSheet.classList.contains('open')) paintList();
}

async function removeOrnament(rec, pin) {
  const id = rec && rec.id;
  if (id == null) return { ok: false, reason: 'error' };
  const isLocal = String(id).startsWith('local-') || !remoteOK;
  if (isLocal) {
    const list = readLocal();
    const target = list.find((x) => String(x.id) === String(id));
    if (!target) return { ok: false, reason: 'error' };
    if (String(target.pin || '') !== String(pin)) return { ok: false, reason: 'pin' };
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(list.filter((x) => String(x.id) !== String(id))));
    } catch (e) {}
    removeFromTree(id);
    broadcast('remove', { id });
    return { ok: true };
  }
  // 1) RPC (pin 확인 후 삭제) — 테이블 pin 컬럼을 외부에 노출하지 않는 안전한 길
  try {
    const res = await fetch(`${SB_URL}/rest/v1/rpc/delete_ornament`, {
      method: 'POST',
      headers: SB_HEADERS,
      body: JSON.stringify({ p_id: Number(id), p_pin: String(pin) }),
    });
    if (res.ok) {
      const val = await res.json().catch(() => null);
      const deleted = val === true
        || (Array.isArray(val) && val[0] === true)
        || (val && val.delete_ornament === true);
      if (deleted) {
        removeFromTree(id);
        broadcast('remove', { id });
        return { ok: true };
      }
      return { ok: false, reason: 'pin' };
    }
    if (res.status !== 404) return { ok: false, reason: 'error' };
  } catch (e) { /* RPC 없음 → 아래 REST 로 */ }
  // 2) REST DELETE + pin 필터
  try {
    const res = await fetch(`${SB_URL}/rest/v1/${TABLE}?id=eq.${encodeURIComponent(id)}&pin=eq.${encodeURIComponent(pin)}`, {
      method: 'DELETE',
      headers: { ...SB_HEADERS, Prefer: 'return=representation' },
    });
    if (!res.ok) throw new Error('status ' + res.status);
    const rows = await res.json().catch(() => []);
    if (Array.isArray(rows) && rows.length) {
      removeFromTree(id);
      broadcast('remove', { id });
      return { ok: true };
    }
    return { ok: false, reason: 'pin' };
  } catch (e) {
    return { ok: false, reason: 'error' };
  }
}

async function updateOrnament(rec, pin, newMsg) {
  const id = rec && rec.id;
  if (id == null) return { ok: false, reason: 'error' };
  const isLocal = String(id).startsWith('local-') || !remoteOK;
  if (isLocal) {
    const list = readLocal();
    const target = list.find((x) => String(x.id) === String(id));
    if (!target) return { ok: false, reason: 'error' };
    if (String(target.pin || '') !== String(pin)) return { ok: false, reason: 'pin' };
    target.message = newMsg;
    try { localStorage.setItem(LS_KEY, JSON.stringify(list)); } catch (e) {}
    rec.message = newMsg;
    const o = ornamentList.find((x) => String(x.id) === String(id));
    if (o) o.message = newMsg;
    if (listSheet.classList.contains('open')) paintList();
    broadcast('ornament_update', { id, message: newMsg });
    return { ok: true };
  }
  try {
    const res = await fetch(`${SB_URL}/rest/v1/rpc/update_ornament`, {
      method: 'POST',
      headers: SB_HEADERS,
      body: JSON.stringify({ p_id: Number(id), p_pin: String(pin), p_message: String(newMsg) }),
    });
    if (res.ok) {
      const val = await res.json().catch(() => null);
      const updated = val === true || (Array.isArray(val) && val[0] === true) || (val && val.update_ornament === true);
      if (updated) {
        rec.message = newMsg;
        const o = ornamentList.find((x) => String(x.id) === String(id));
        if (o) o.message = newMsg;
        if (listSheet.classList.contains('open')) paintList();
        broadcast('ornament_update', { id, message: newMsg });
        return { ok: true };
      }
      return { ok: false, reason: 'pin' };
    }
    if (res.status !== 404) return { ok: false, reason: 'error' };
  } catch (e) {}
  try {
    const res = await fetch(`${SB_URL}/rest/v1/${TABLE}?id=eq.${encodeURIComponent(id)}&pin=eq.${encodeURIComponent(pin)}`, {
      method: 'PATCH',
      headers: { ...SB_HEADERS, 'Content-Type': 'application/json', Prefer: 'return=representation' },
      body: JSON.stringify({ message: String(newMsg) }),
    });
    if (!res.ok) throw new Error('status ' + res.status);
    const rows = await res.json().catch(() => []);
    if (Array.isArray(rows) && rows.length) {
      rec.message = newMsg;
      const o = ornamentList.find((x) => String(x.id) === String(id));
      if (o) o.message = newMsg;
      if (listSheet.classList.contains('open')) paintList();
      broadcast('ornament_update', { id, message: newMsg });
      return { ok: true };
    }
    return { ok: false, reason: 'pin' };
  } catch (e) {
    return { ok: false, reason: 'error' };
  }
}

/* ------------------------------------------------------------------ 오너먼트 SVG */
let svgSeq = 0;
function starPoints(cx, cy, outer, inner) {
  const pts = [];
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i / 10) * Math.PI * 2;
    const r = i % 2 === 0 ? outer : inner;
    pts.push(`${(cx + Math.cos(a) * r).toFixed(1)},${(cy + Math.sin(a) * r).toFixed(1)}`);
  }
  return pts.join(' ');
}
function snowArms() {
  let out = '';
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * 360;
    out += `<line x1="50" y1="50" x2="50" y2="18" transform="rotate(${a} 50 50)"/>`;
    out += `<line x1="50" y1="28" x2="44" y2="22" transform="rotate(${a} 50 50)"/>`;
    out += `<line x1="50" y1="28" x2="56" y2="22" transform="rotate(${a} 50 50)"/>`;
  }
  return out;
}
function shapeMarkup(shape, paint, extra = '') {
  switch (shape) {
    case 'star':
      return `<polygon points="${starPoints(50, 52, 35, 15)}" fill="${paint}" ${extra}/>`;
    case 'ribbon':
      return `<path d="M50 84C20 62 20 26 50 42C80 26 80 62 50 84Z" fill="${paint}" ${extra}/>`;
    case 'candy':
      return `<path d="M36 86L36 42A12 12 0 0 1 60 42" fill="none" stroke="${paint}" stroke-width="13" stroke-linecap="round" ${extra}/>`;
    case 'snow':
      return `<g stroke="${paint}" stroke-width="6" stroke-linecap="round" ${extra}>${snowArms()}</g>`;
    case 'bell':
      return `<path d="M50 26C37 26 35 38 33 50C31 61 25 65 25 69L75 69C75 65 69 61 67 50C65 38 63 26 50 26Z" fill="${paint}" ${extra}/><circle cx="50" cy="76" r="6" fill="${paint}" ${extra}/>`;
    default:
      return `<circle cx="50" cy="53" r="30" fill="${paint}" ${extra}/>`;
  }
}
function ornamentSVG(shape, colorKey, pattern, opts = {}) {
  const hex = ORNAMENT_COLORS[colorKey] || '#d93a34';
  const id = 'p' + (++svgSeq);
  let defs = '';
  if (pattern === 'stripe') {
    defs = `<pattern id="${id}" width="11" height="11" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="11" height="11" fill="${hex}"/><rect width="5.2" height="11" fill="#fff7ea" opacity="0.92"/></pattern>`;
  } else if (pattern === 'glitter') {
    defs = `<pattern id="${id}" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="${hex}"/><circle cx="3" cy="4" r="1.5" fill="#fffdf5" opacity="0.9"/><circle cx="9" cy="9" r="1.1" fill="#fffdf5" opacity="0.75"/></pattern>`;
  }
  const paint2 = defs ? `url(#${id})` : null;
  const strokeShape = shape === 'candy' || shape === 'snow';
  let overlay = '';
  if (defs) {
    if (strokeShape) {
      overlay = shape === 'candy'
        ? `<path d="M36 86L36 42A12 12 0 0 1 60 42" fill="none" stroke="#fff7ea" stroke-width="6" stroke-linecap="round" stroke-dasharray="${pattern === 'stripe' ? '5 7' : '2 6'}"/>`
        : `<g stroke="#fff7ea" stroke-width="2.4" stroke-linecap="round" opacity=".85">${snowArms()}</g>`;
    } else {
      overlay = shapeMarkup(shape, paint2);
    }
  }
  const cap = shape === 'ribbon' || shape === 'star'
    ? `<circle cx="50" cy="19" r="2.6" fill="#e8c27a"/>`
    : `<rect x="45" y="18" width="10" height="7" rx="2" fill="#e8c27a"/>`;
  const shadow = `<ellipse cx="50" cy="93" rx="20" ry="3.6" fill="#0b1524" opacity="0.28"/>`;
  const size = opts.size || 100;
  return `<svg viewBox="0 0 100 100" width="${size}" height="${size}" aria-hidden="true">
    <defs>${defs}</defs>
    ${shadow}${cap}
    <line x1="50" y1="10" x2="50" y2="22" stroke="#e8d7ad" stroke-width="2"/>
    ${shapeMarkup(shape, hex)}${overlay}
  </svg>`;
}

/* ------------------------------------------------------------------ 꾸미기 모달 */
const pick = { shape: 'ball', color: 'red', pattern: 'plain' };

function buildPickers() {
  shapeRow.innerHTML = '';
  for (const s of ORNAMENT_SHAPES) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'pick shape-pick';
    b.dataset.shape = s;
    b.innerHTML = `${ornamentSVG(s, 'silver', 'plain', { size: 34 })}<span>${ORNAMENT_SHAPE_LABEL[s]}</span>`;
    b.addEventListener('click', () => { pick.shape = s; paintPicks(); });
    shapeRow.appendChild(b);
  }
  colorRow.innerHTML = '';
  for (const c of Object.keys(ORNAMENT_COLORS)) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'swatch';
    b.dataset.color = c;
    b.style.setProperty('--sw', ORNAMENT_COLORS[c]);
    b.setAttribute('aria-label', ORNAMENT_COLOR_LABEL[c]);
    b.title = ORNAMENT_COLOR_LABEL[c];
    b.addEventListener('click', () => { pick.color = c; paintPicks(); });
    colorRow.appendChild(b);
  }
  patternRow.innerHTML = '';
  for (const p of ORNAMENT_PATTERNS) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'chip-pick';
    b.dataset.pattern = p;
    b.textContent = ORNAMENT_PATTERN_LABEL[p];
    b.addEventListener('click', () => { pick.pattern = p; paintPicks(); });
    patternRow.appendChild(b);
  }
}

function paintPicks() {
  [...shapeRow.children].forEach((b) => b.classList.toggle('on', b.dataset.shape === pick.shape));
  [...colorRow.children].forEach((b) => b.classList.toggle('on', b.dataset.color === pick.color));
  [...patternRow.children].forEach((b) => b.classList.toggle('on', b.dataset.pattern === pick.pattern));
  if (!setPreviewOrnament(pick.shape, pick.color, pick.pattern)) {
    // 3D 를 못 쓰는 환경에서는 기존 그림으로
    if (decoPreview && decoPreview.tagName !== 'CANVAS') {
      decoPreview.innerHTML = ornamentSVG(pick.shape, pick.color, pick.pattern, { size: 116 });
    }
  }
  decoCaption.textContent = `${ORNAMENT_SHAPE_LABEL[pick.shape]} · ${ORNAMENT_COLOR_LABEL[pick.color]} · ${ORNAMENT_PATTERN_LABEL[pick.pattern]}`;
}

/* ------------------------------------------------------------------ 꾸미기 3D 미리보기 */
/* 모달이 열려 있을 때만 작은 WebGL 캔버스에 실제 오너먼트를 돌려 보여 준다 */
let preview = null;          // null = 아직 안 만듦, false = 3D 불가
let shapeThumbsDone = false;

function initPreview() {
  if (preview !== null) return preview;
  const cv = decoPreview;
  if (!cv || cv.tagName !== 'CANVAS') { preview = false; return preview; }
  try {
    const r = new THREE.WebGLRenderer({
      canvas: cv, alpha: true, antialias: true,
      preserveDrawingBuffer: true, powerPreference: 'default',
    });
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.35));
    r.outputColorSpace = THREE.SRGBColorSpace;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.2;
    r.setClearAlpha(0);
    const s = new THREE.Scene();
    const cam = new THREE.PerspectiveCamera(30, 1, 0.1, 20);
    cam.position.set(0, 0.1, 2.95);
    cam.lookAt(0, 0.02, 0);
    s.add(new THREE.AmbientLight(0xa8c4ea, 1.35));
    const key = new THREE.DirectionalLight(0xfff3dd, 3.1);
    key.position.set(1.7, 2.6, 2.4); s.add(key);
    const rim = new THREE.DirectionalLight(0x9fd4ff, 2.0);
    rim.position.set(-2.0, 0.9, -1.6); s.add(rim);
    const warm = new THREE.PointLight(0xffc06a, 11, 8, 2);
    warm.position.set(-1.2, 0.2, 1.5); s.add(warm);
    const spark = new THREE.PointLight(0xfff0c0, 7, 6, 2);
    spark.position.set(0.6, 1.5, 0.7); s.add(spark);
    const pivot = new THREE.Group();
    s.add(pivot);
    preview = { r, s, cam, pivot, mesh: null, t: 0, cw: 0, ch: 0 };
  } catch (e) {
    preview = false;
  }
  return preview;
}

function disposePreviewMesh(g) {
  if (!g) return;
  g.traverse((o) => {
    if (!o.isMesh) return;
    if (o.geometry) o.geometry.dispose();
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) if (m && m.dispose) m.dispose();
  });
}

function setPreviewOrnament(shape, color, pattern) {
  const p = initPreview();
  if (!p) return false;
  const cur = p.mesh && p.mesh.userData.preview;
  if (cur && cur.shape === shape && cur.color === color && cur.pattern === pattern) return true;
  if (p.mesh) { p.pivot.remove(p.mesh); disposePreviewMesh(p.mesh); p.mesh = null; }
  const g = createOrnamentPreview(shape, color, pattern);
  g.position.y = -0.34;
  p.pivot.add(g);
  p.mesh = g;
  return true;
}

function updatePreview(dt) {
  const p = preview;
  if (!p) { if (decoSheet.classList.contains('open')) initPreview(); return; }
  const cv = p.r.domElement;
  const cw = cv.clientWidth, ch = cv.clientHeight;
  if (cw && ch && (cw !== p.cw || ch !== p.ch)) {
    p.cw = cw; p.ch = ch;
    p.r.setSize(cw, ch, false);
    p.cam.aspect = cw / Math.max(1, ch);
    p.cam.updateProjectionMatrix();
  }
  if (!p.mesh) return;
  p.t += dt;
  p.pivot.rotation.y += dt * 0.85;
  p.mesh.position.y = -0.34 + Math.sin(p.t * 1.4) * 0.035;
  p.mesh.rotation.z = Math.sin(p.t * 0.9) * 0.05;
  p.r.render(p.s, p.cam);
}

/* 모양 단추 아이콘도 실제 3D 렌더로 바꿔 준다 (한 번만) */
function paintShapeThumbs3D() {
  const p = initPreview();
  if (!p) return false;
  const ratio = p.r.getPixelRatio();
  const aspect = p.cam.aspect;
  const keep = p.mesh;
  if (keep) p.pivot.remove(keep);       // 미리보기 오너먼트는 잠시 빼기
  p.r.setPixelRatio(1);
  p.r.setSize(96, 96, false);
  p.cam.aspect = 1;
  p.cam.position.set(0, 0.05, 3.55);
  p.cam.lookAt(0, -0.05, 0);
  p.cam.updateProjectionMatrix();
  const urls = [];
  for (const s of ORNAMENT_SHAPES) {
    const g = createOrnamentPreview(s, 'silver', 'plain');
    // 모양이 잘 보이도록 아이콘은 은은한 백색 유리 재질로
    g.traverse((o) => {
      if (!o.isMesh || !o.material || !o.material.emissive) return;
      const m = o.material;
      m.map = null;
      m.color.setHex(0xdde9f6);
      m.emissive.setHex(0x8eb2d8);
      m.emissiveIntensity = 0.5;
      m.metalness = 0.26;
      m.roughness = 0.3;
      m.needsUpdate = true;
    });
    p.pivot.add(g);
    g.updateWorldMatrix(true, true);
    const bb = new THREE.Box3().setFromObject(g);
    const bcenter = new THREE.Vector3();
    bb.getCenter(bcenter);
    g.position.set(-bcenter.x, -bcenter.y, -bcenter.z);
    p.pivot.rotation.y = 0.5;
    p.r.render(p.s, p.cam);
    urls.push(p.r.domElement.toDataURL('image/png'));
    p.pivot.remove(g);
    disposePreviewMesh(g);
  }
  if (keep) p.pivot.add(keep);
  p.r.setPixelRatio(ratio);
  p.cw = 0; p.ch = 0;                 // 다음 프레임에 원래 크기로 복귀
  p.cam.aspect = aspect;
  p.cam.position.set(0, 0.1, 2.95);
  p.cam.lookAt(0, 0.02, 0);
  p.cam.updateProjectionMatrix();
  p.pivot.rotation.y = 0;

  [...shapeRow.children].forEach((b) => {
    const idx = ORNAMENT_SHAPES.indexOf(b.dataset.shape);
    if (idx < 0 || !urls[idx]) return;
    const img = document.createElement('img');
    img.className = 'shape-thumb';
    img.src = urls[idx];
    img.alt = ORNAMENT_SHAPE_LABEL[b.dataset.shape] || '';
    img.width = 36; img.height = 36;
    img.draggable = false;
    const old = b.querySelector('svg');
    if (old) old.replaceWith(img); else b.prepend(img);
  });
  return true;
}

let decoTarget = 'tree';
const decoTgtTree = document.getElementById('deco-tgt-tree');
const decoTgtSnowman = document.getElementById('deco-tgt-snowman');
function setDecoTarget(t) {
  decoTarget = t === 'snowman' ? 'snowman' : 'tree';
  if (decoTgtTree) decoTgtTree.classList.toggle('on', decoTarget === 'tree');
  if (decoTgtSnowman) decoTgtSnowman.classList.toggle('on', decoTarget === 'snowman');
}
if (decoTgtTree) decoTgtTree.addEventListener('click', () => setDecoTarget('tree'));
if (decoTgtSnowman) decoTgtSnowman.addEventListener('click', () => setDecoTarget('snowman'));

function openDeco(forceTarget) {
  if (forceTarget) setDecoTarget(forceTarget);
  playUiClickSfx();
  if (decoSheet.classList.contains('open')) return;
  decoSheet.classList.add('open');
  if (decoNick) decoNick.value = myNick;
  if (decoMsg) decoMsg.value = '';
  decoNickCount.textContent = `${(decoNick.value || '').length}/12`;
  decoMsgCount.textContent = '0/200';
  if (decoPin) decoPin.value = '';
  decoStatus.textContent = remoteOK ? '' : '지금은 이 기기에 먼저 달아 둘게요';
  decoStatus.classList.remove('err');
  paintPicks();
  paintCounts();
  if (!shapeThumbsDone) shapeThumbsDone = paintShapeThumbs3D();
  setTimeout(() => { try { decoNick.focus({ preventScroll: true }); } catch (e) {} }, 250);
}

function closeDeco() { decoSheet.classList.remove('open'); }

decoClose.addEventListener('click', closeDeco);
decoSheet.addEventListener('click', (e) => { if (e.target === decoSheet) closeDeco(); });
if (decoNick) decoNick.addEventListener('input', () => { decoNickCount.textContent = `${decoNick.value.length}/12`; });
if (decoMsg) decoMsg.addEventListener('input', () => { decoMsgCount.textContent = `${decoMsg.value.length}/200`; });

let submitting = false;
decoSubmit.addEventListener('click', async () => {
  if (submitting) return;
  const nick = (decoNick.value || '').trim().replace(/\s+/g, ' ');
  const msg = (decoMsg.value || '').trim().replace(/[ \t]+/g, ' ');
  const pin = (decoPin ? decoPin.value : '').trim().slice(0, 16);
  decoStatus.classList.remove('err');
  if (!nick) { decoStatus.textContent = '닉네임을 적어 주세요'; decoStatus.classList.add('err'); decoNick.focus(); return; }
  if (!msg) { decoStatus.textContent = '메모를 한 줄 적어 주세요'; decoStatus.classList.add('err'); decoMsg.focus(); return; }
  if (pin.length < 4) { decoStatus.textContent = '비밀번호를 4자 이상 정해 주세요 (삭제할 때 써요)'; decoStatus.classList.add('err'); decoPin.focus(); return; }
  myNick = nick.slice(0, 12);
  try { localStorage.setItem('wt_nick', myNick); } catch (e) {}
  setMyNickLabel();
  submitting = true;
  decoSubmit.disabled = true;
  decoStatus.textContent = remoteOK ? '트리에 다는 중…' : '이 기기에 다는 중…';
  try {
    const saved = await saveOrnament({ nickname: myNick, message: msg.slice(0, 200), shape: pick.shape, color: pick.color, pattern: pick.pattern, pin });
    const rec = addToTree(saved, true);
    broadcast('ornament', saved);
    if (decoPin) decoPin.value = '';
    closeDeco();
    if (whoNick) whoNick.value = myNick;
    rtHello();
    if (rec) {
      // 모달이 닫힌 뒤, 방금 단 오너먼트 자리로 카메라를 비춰 준다
      setTimeout(() => {
        focusOrnament(rec, { hold: 1.15, delay: 0.5 });
        burst(ornamentWorldPos(rec), 14, 2.0, 1.4);
        toast(remoteOK ? '오너먼트를 트리에 달았어요 🎄' : '이 기기의 트리에 달았어요 🎄', 2600);
      }, 170);
    }
  } catch (err) {
    /* 저장 실패는 서버에 남기지 못한 것이므로 조용히 이 기기 저장으로 넘기지 않고 그대로 알린다 */
    decoStatus.textContent = '서버에 저장하지 못했어요. 잠시 뒤 다시 시도해 주세요';
    decoStatus.classList.add('err');
  } finally {
    submitting = false;
    decoSubmit.disabled = false;
  }
});

/* ------------------------------------------------------------------ 메모 팝업 · 목록 */
function fmtDate(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return '';
  const k = new Date(d.getTime() + 9 * 3600 * 1000);
  const p = (n) => (n < 10 ? '0' : '') + n;
  return `${k.getUTCFullYear()}.${p(k.getUTCMonth() + 1)}.${p(k.getUTCDate())}`;
}

function openMemo(data) {
  clearTimeout(memoOpenTimer);
  // 레코드({ data })를 넘겨도, 데이터를 넘겨도 모두 받는다
  const d = data && data.data ? data.data : (data || {});
  try { if (typeof window.__watchAct === 'function') window.__watchAct('memo', String(d.nickname || d.id || '').slice(0, 20)); } catch (_) {}
  memoBody.innerHTML = `
    <button type="button" class="memo-x" id="memo-close-x" aria-label="닫기">✕</button>
    <div class="memo-orn">${ornamentSVG(d.shape, d.color, d.pattern, { size: 96 })}</div>
    <div class="memo-who">
      <b>${escapeHtml(d.nickname || '이름 없는 밤비즈')}</b>
      <span>${fmtDate(d.created_at)}</span>
    </div>
    <div class="memo-msg" id="memo-msg-box">${escapeHtml(d.message || '')}</div>
    <div class="memo-tag">${ORNAMENT_SHAPE_LABEL[d.shape] || '오너먼트'} · ${ORNAMENT_COLOR_LABEL[d.color] || ''}</div>
    <div class="memo-del">
      <input id="memo-pin" type="text" maxlength="16" autocomplete="off" placeholder="비밀번호">
      <button type="button" id="memo-edit-btn">수정</button>
      <button type="button" id="memo-del-btn">삭제</button>
    </div>
    <div class="memo-delmsg" id="memo-delmsg"></div>
    <button type="button" class="memo-close-btn" id="memo-close-btn">닫기</button>
  `;
  const closeX = memoBody.querySelector('#memo-close-x');
  const closeBtn = memoBody.querySelector('#memo-close-btn');
  if (closeX) closeX.addEventListener('click', (e) => { e.stopPropagation(); closeMemo(); });
  if (closeBtn) closeBtn.addEventListener('click', (e) => { e.stopPropagation(); closeMemo(); });
  const pinEl = memoBody.querySelector('#memo-pin');
  const editBtn = memoBody.querySelector('#memo-edit-btn');
  const btn = memoBody.querySelector('#memo-del-btn');
  const msgEl = memoBody.querySelector('#memo-delmsg');
  const msgBox = memoBody.querySelector('#memo-msg-box');
  let editing = false;
  if (editBtn) {
    editBtn.addEventListener('click', async () => {
      if (!editing) {
        editing = true;
        msgBox.innerHTML = `<textarea id="memo-edit-area" maxlength="200" style="width:100%;min-height:84px;padding:8px 9px;border-radius:9px;border:1px solid #c9a97c;font-family:var(--hand);font-size:16px;line-height:1.4;resize:vertical;box-sizing:border-box;background:#fffbf0;color:#3d2c1a;">${escapeHtml(d.message || '')}</textarea>`;
        editBtn.textContent = '완료';
        msgEl.classList.remove('err');
        msgEl.textContent = '내용을 고친 뒤 비밀번호를 입력하고 완료를 눌러 주세요';
        const area = memoBody.querySelector('#memo-edit-area');
        if (area) area.focus();
        return;
      }
      const pin = (pinEl.value || '').trim();
      const area = memoBody.querySelector('#memo-edit-area');
      const newMsg = (area ? area.value : '').trim().replace(/[ \t]+/g, ' ');
      if (!newMsg) { msgEl.textContent = '메모 내용을 적어 주세요'; msgEl.classList.add('err'); return; }
      if (!pin) { msgEl.textContent = '비밀번호를 적어 주세요'; msgEl.classList.add('err'); pinEl.focus(); return; }
      editBtn.disabled = true;
      msgEl.classList.remove('err');
      msgEl.textContent = '수정하는 중…';
      const res = await updateOrnament(d, pin, newMsg);
      editBtn.disabled = false;
      if (res.ok) {
        d.message = newMsg;
        editing = false;
        msgBox.textContent = newMsg;
        editBtn.textContent = '수정';
        msgEl.textContent = '수정했어요 ✏️';
        toast('오너먼트 메모를 수정했어요 ✏️', 2200);
      } else if (res.reason === 'pin') {
        msgEl.textContent = '비밀번호가 달라요';
        msgEl.classList.add('err');
      } else {
        msgEl.textContent = '지금은 수정할 수 없어요 (연결 확인)';
        msgEl.classList.add('err');
      }
    });
  }
  btn.addEventListener('click', async () => {
    const pin = (pinEl.value || '').trim();
    if (!pin) { msgEl.textContent = '비밀번호를 적어 주세요'; msgEl.classList.add('err'); return; }
    btn.disabled = true;
    msgEl.classList.remove('err');
    msgEl.textContent = '삭제하는 중…';
    const res = await removeOrnament(d, pin);
    btn.disabled = false;
    if (res.ok) {
      msgEl.textContent = '삭제했어요';
      setTimeout(closeMemo, 350);
      toast('오너먼트를 삭제했어요', 2200);
    } else if (res.reason === 'pin') {
      msgEl.textContent = '비밀번호가 달라요';
      msgEl.classList.add('err');
    } else {
      msgEl.textContent = '지금은 삭제할 수 없어요 (연결 확인)';
      msgEl.classList.add('err');
    }
  });
  memoPop.classList.add('open');
}
function closeMemo() { memoPop.classList.remove('open'); }
memoPop.addEventListener('pointerdown', (e) => { if (e.target === memoPop) closeMemo(); });
memoPop.addEventListener('click', (e) => { if (e.target === memoPop) closeMemo(); });

function escapeHtml(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

let listFilter = 'all';
const listTabAll = document.getElementById('list-tab-all');
const listTabSm = document.getElementById('list-tab-sm');
const listBtnSmAdd = document.getElementById('list-btn-sm-add');
function setListFilter(mode) {
  listFilter = mode === 'snowman' ? 'snowman' : 'all';
  if (listTabAll) listTabAll.classList.toggle('on', listFilter === 'all');
  if (listTabSm) listTabSm.classList.toggle('on', listFilter === 'snowman');
  if (listBtnSmAdd) listBtnSmAdd.style.display = listFilter === 'snowman' ? '' : 'none';
}
if (listTabAll) listTabAll.addEventListener('click', () => { setListFilter('all'); paintList(); });
if (listTabSm) listTabSm.addEventListener('click', () => { setListFilter('snowman'); paintList(); });
if (listBtnSmAdd) listBtnSmAdd.addEventListener('click', () => { closeList(); openDeco('snowman'); });

function openList(mode = 'all') {
  playUiClickSfx();
  setListFilter(mode);
  if (!listSheet.classList.contains('open')) {
    listSheet.classList.add('open');
  }
  paintList();
}
function closeList() { listSheet.classList.remove('open'); }

function paintList() {
  listBody.innerHTML = '';
  const sorted = ornamentList.slice().sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
  const items = listFilter === 'snowman'
    ? sorted.filter((it) => Number(it.slot_index) >= 210)
    : sorted;
  paintCounts();
  if (!items.length && listFilter === 'snowman') {
    listBody.innerHTML = '<div class="list-empty">아직 장한음 왕눈사람에 붙은 스티커가 없어요.<br>위에서 <b>+ 스티커 붙이기</b>로 첫 메모를 붙여 보세요 ⛄</div>';
    return;
  }
  if (!items.length) {
    listBody.innerHTML = '<div class="list-empty">아직 달린 메모가 없어요.<br>첫 번째 오너먼트를 달아 보세요 🎄</div>';
    return;
  }
  for (const it of items) {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'memo-card';
    card.innerHTML = `
      <span class="mc-orn">${ornamentSVG(it.shape, it.color, it.pattern, { size: 40 })}</span>
      <span class="mc-body">
        <span class="mc-top"><b>${escapeHtml(it.nickname)}</b><i>${fmtDate(it.created_at)}</i></span>
        <span class="mc-msg">${escapeHtml(it.message)}</span>
      </span>`;
    card.addEventListener('click', () => openMemoFromList(it));
    listBody.appendChild(card);
  }
}

/* 목록에서 고른 오너먼트 — 트리에서 그 자리를 비춰 주고 메모를 연다 */
let memoOpenTimer = 0;
function openMemoFromList(it) {
  const rec = world.tree.ornaments.find((o) => String(o.data.id) === String(it.id));
  if (listSheet.classList.contains('open')) closeList();
  if (!rec) { openMemo(it); return; }
  cancelFocus();
  focusOrnament(rec, { hold: 1.35, lift: 1.0, rings: 3, sparks: 10 });
  clearTimeout(memoOpenTimer);
  memoOpenTimer = setTimeout(() => openMemo(it), 900);
}

listClose.addEventListener('click', closeList);
listSheet.addEventListener('click', (e) => { if (e.target === listSheet) closeList(); });

/* ------------------------------------------------------------------ 내 밤비 · 함께 있는 밤비 */
let myStyleState = { ...myStyle };

function openWho() {
  if (whoSheet.classList.contains('open')) return;
  whoSheet.classList.add('open');
  whoNick.value = myNick;
  paintWho();
}
function closeWho() { whoSheet.classList.remove('open'); }

function petHeadSVG(style, size = 96) {
  const st = normalizeStyle(style);
  const tones = furTones(st.species);
  const fur = tones[st.fur];
  const furHex = '#' + fur.body.toString(16).padStart(6, '0');
  const lightHex = '#' + fur.light.toString(16).padStart(6, '0');
  const darkHex = '#' + fur.dark.toString(16).padStart(6, '0');
  const scarfHex = '#' + SCARF_COLORS[st.scarf].toString(16).padStart(6, '0');
  const hat = HAT_TYPES[st.hat];
  const sp = st.species;

  let back = '';
  if (sp === 'deer') {
    back = `<ellipse cx="27" cy="56" rx="10" ry="19" fill="${furHex}" transform="rotate(-26 27 56)"/>
      <ellipse cx="93" cy="56" rx="10" ry="19" fill="${furHex}" transform="rotate(26 93 56)"/>
      <ellipse cx="27" cy="56" rx="4.6" ry="11" fill="#f6bcc0" transform="rotate(-26 27 56)"/>
      <ellipse cx="93" cy="56" rx="4.6" ry="11" fill="#f6bcc0" transform="rotate(26 93 56)"/>
      <path d="M42 42 l-3 -11 M42 36 l-8 -3 M78 42 l3 -11 M78 36 l8 -3" stroke="#ece0c6" stroke-width="3.6" stroke-linecap="round" fill="none"/>`;
  } else if (sp === 'cat') {
    back = `<polygon points="32,58 38,26 56,46" fill="${furHex}"/><polygon points="88,58 82,26 64,46" fill="${furHex}"/>
      <polygon points="37,54 41,34 51,47" fill="#f6bcc0"/><polygon points="83,54 79,34 69,47" fill="#f6bcc0"/>`;
  } else if (sp === 'dog') {
    back = `<ellipse cx="24" cy="70" rx="11" ry="22" fill="${darkHex}" transform="rotate(14 24 70)"/>
      <ellipse cx="96" cy="70" rx="11" ry="22" fill="${darkHex}" transform="rotate(-14 96 70)"/>`;
  } else if (sp === 'pig') {
    // 아기돼지: 앞으로 살짝 접힌 넓은 귀 (바깥 뽀얀 피부 + 안쪽 진분홍)
    back = `<ellipse cx="25" cy="40" rx="14" ry="17" fill="${furHex}" transform="rotate(-22 25 40)"/>
      <ellipse cx="95" cy="40" rx="14" ry="17" fill="${furHex}" transform="rotate(22 95 40)"/>
      <ellipse cx="26" cy="42" rx="8" ry="10.5" fill="#f19dab" transform="rotate(-22 26 42)"/>
      <ellipse cx="94" cy="42" rx="8" ry="10.5" fill="#f19dab" transform="rotate(22 94 42)"/>`;
  } else {
    back = `<circle cx="26" cy="44" r="19" fill="${furHex}"/><circle cx="94" cy="44" r="19" fill="${furHex}"/>
      <circle cx="26" cy="44" r="11" fill="#f6bcc0"/><circle cx="94" cy="44" r="11" fill="#f6bcc0"/>`;
  }

  let hatMarkup = '';
  if (hat === 'santa') {
    hatMarkup = `<path d="M34 50 Q50 6 88 40 Q66 36 52 52 Z" fill="#d4554c"/><rect x="33" y="44" width="54" height="9" rx="4.5" fill="#fdf6e7"/><circle cx="88" cy="38" r="6.5" fill="#fdf6e7"/>`;
  } else if (hat === 'beanie') {
    hatMarkup = `<path d="M32 52 Q36 20 60 20 Q84 20 88 52 Z" fill="${scarfHex}"/><rect x="31" y="46" width="58" height="9" rx="4.5" fill="#fdf6e7"/><circle cx="60" cy="18" r="7" fill="#fdf6e7"/>`;
  } else if (hat === 'earmuff') {
    hatMarkup = `<path d="M28 52 Q60 10 92 52" stroke="${scarfHex}" stroke-width="6" fill="none"/><circle cx="26" cy="54" r="10" fill="#fdf6e7"/><circle cx="94" cy="54" r="10" fill="#fdf6e7"/>`;
  } else if (hat === 'ribbon') {
    hatMarkup = `<ellipse cx="50" cy="26" rx="10" ry="6.5" fill="#e98aa8" transform="rotate(-18 50 26)"/><ellipse cx="70" cy="26" rx="10" ry="6.5" fill="#e98aa8" transform="rotate(18 70 26)"/><circle cx="60" cy="27" r="4.5" fill="#e98aa8"/>`;
  }

  const spots = sp === 'deer'
    ? `<circle cx="60" cy="36" r="3.4" fill="#fffaf0"/><circle cx="50" cy="40" r="2.6" fill="#fffaf0"/><circle cx="70" cy="40" r="2.6" fill="#fffaf0"/>`
    : '';
  const whiskers = (sp === 'cat' || sp === 'mouse')
    ? `<g stroke="#fffdf6" stroke-width="1.8" stroke-linecap="round" opacity="0.95">
        <line x1="34" y1="76" x2="14" y2="72"/><line x1="34" y1="82" x2="14" y2="84"/>
        <line x1="86" y1="76" x2="106" y2="72"/><line x1="86" y1="82" x2="106" y2="84"/></g>`
    : '';
  // 얼굴 아래쪽 — 아기돼지는 작은 입매 대신 동그란 돼지코 + 콧구멍
  const faceMarkup = sp === 'pig'
    ? `<ellipse cx="60" cy="81" rx="13.5" ry="9.5" fill="#f6a6b6"/>
      <ellipse cx="56" cy="81" rx="2.1" ry="3.1" fill="#5c2b35"/>
      <ellipse cx="64" cy="81" rx="2.1" ry="3.1" fill="#5c2b35"/>
      <path d="M55 95 q5 3.6 10 0" stroke="#6b3e47" stroke-width="2.2" fill="none" stroke-linecap="round"/>`
    : `<path d="M53 80 q3.5 4 7 0 M60 80 q3.5 4 7 0" stroke="#3a2a20" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;
  const blush = sp === 'pig'
    ? ''
    : `<ellipse cx="36" cy="78" rx="7" ry="4" fill="#f6a4b0" opacity="0.45"/>
    <ellipse cx="84" cy="78" rx="7" ry="4" fill="#f6a4b0" opacity="0.45"/>`;

  return `<svg viewBox="0 0 120 128" width="${size}" height="${Math.round(size * 1.08)}" aria-hidden="true">
    ${back}
    <ellipse cx="60" cy="68" rx="34" ry="31" fill="${furHex}"/>
    <ellipse cx="60" cy="72" rx="26" ry="24" fill="${lightHex}" opacity="0.85"/>
    ${spots}
    <circle cx="47" cy="66" r="4.8" fill="#221a15"/>
    <circle cx="73" cy="66" r="4.8" fill="#221a15"/>
    <circle cx="45.4" cy="64" r="1.7" fill="#ffffff"/>
    <circle cx="71.4" cy="64" r="1.7" fill="#ffffff"/>
    ${faceMarkup}
    ${blush}
    ${whiskers}
    ${hatMarkup}
    <path d="M38 100 Q60 112 82 100" stroke="${scarfHex}" stroke-width="9" fill="none" stroke-linecap="round"/>
    <rect x="66" y="102" width="10" height="18" rx="4" fill="${scarfHex}"/>
  </svg>`;
}

function paintWho() {
  const species = myStyleState.species;
  const tones = furTones(species);
  const fur = tones[myStyleState.fur];
  const scarf = SCARF_COLORS[myStyleState.scarf];
  const hat = HAT_TYPES[myStyleState.hat];
  const hatName = species === 'deer' ? HAT_NAMES_DEER[hat] : HAT_NAMES[hat];
  whoBody.innerHTML = `
    <div class="who-preview">
      <div class="who-art">${petHeadSVG(myStyleState, 92)}</div>
      <div class="who-meta">
        <b>${SPECIES_EMOJI[species]} ${escapeHtml(myNick)}</b>
        <span>${SPECIES_LABEL[species]} · ${fur.name} 털 · ${SCARF_NAMES[myStyleState.scarf]} 목도리 · ${hatName}</span>
      </div>
      <button type="button" class="mini-btn" id="who-shuffle">🎲 다른 옷</button>
    </div>
    <div class="pick-label">동물</div>
    <div class="row-picks" id="species-row">
      ${SPECIES.map((sp) => `<button type="button" class="chip-pick ${sp === species ? 'on' : ''}" data-species="${sp}">${SPECIES_EMOJI[sp]} ${SPECIES_LABEL[sp]}</button>`).join('')}
    </div>
    <div class="pick-label">털 색</div>
    <div class="row-picks" id="fur-row">
      ${tones.map((f, i) => `<button type="button" class="swatch ${i === myStyleState.fur ? 'on' : ''}" data-fur="${i}" style="--sw:#${f.body.toString(16).padStart(6, '0')}"></button>`).join('')}
    </div>
    <div class="pick-label">목도리</div>
    <div class="row-picks" id="scarf-row">
      ${SCARF_COLORS.map((c, i) => `<button type="button" class="swatch ${i === myStyleState.scarf ? 'on' : ''}" data-scarf="${i}" style="--sw:#${c.toString(16).padStart(6, '0')}"></button>`).join('')}
    </div>
    <div class="pick-label">액세서리</div>
    <div class="row-picks wrap" id="hat-row">
      ${HAT_TYPES.map((h, i) => `<button type="button" class="chip-pick ${i === myStyleState.hat ? 'on' : ''}" data-hat="${i}">${species === 'deer' ? HAT_NAMES_DEER[h] : HAT_NAMES[h]}</button>`).join('')}
    </div>
    <div class="pick-label who-members-title">지금 함께 꾸미는 밤비즈 <em id="who-count">1</em></div>
    <div class="who-list who-members" id="who-list2"></div>
  `;
  whoBody.querySelector('#who-shuffle').addEventListener('click', () => {
    if (anonLocked) { toast('익명 타임 중에는 캐릭터와 이름을 바꿀 수 없어요 🐭🎭', 2200); return; }
    myStyleState = randomStyle(myStyleState.species);
    paintWho();
    applyMyStyle();
  });
  whoBody.querySelectorAll('[data-species]').forEach((b) => b.addEventListener('click', () => {
    if (anonLocked) { toast('익명 타임 중에는 캐릭터와 이름을 바꿀 수 없어요 🐭🎭', 2200); return; }
    myStyleState.species = b.dataset.species; paintWho(); applyMyStyle();
  }));
  whoBody.querySelectorAll('[data-fur]').forEach((b) => b.addEventListener('click', () => {
    if (anonLocked) { toast('익명 타임 중에는 캐릭터와 이름을 바꿀 수 없어요 🐭🎭', 2200); return; }
    myStyleState.fur = Number(b.dataset.fur); paintWho(); applyMyStyle();
  }));
  whoBody.querySelectorAll('[data-scarf]').forEach((b) => b.addEventListener('click', () => {
    if (anonLocked) { toast('익명 타임 중에는 캐릭터와 이름을 바꿀 수 없어요 🐭🎭', 2200); return; }
    myStyleState.scarf = Number(b.dataset.scarf); paintWho(); applyMyStyle();
  }));
  whoBody.querySelectorAll('[data-hat]').forEach((b) => b.addEventListener('click', () => {
    if (anonLocked) { toast('익명 타임 중에는 캐릭터와 이름을 바꿀 수 없어요 🐭🎭', 2200); return; }
    myStyleState.hat = Number(b.dataset.hat); paintWho(); applyMyStyle();
  }));
  paintWhoList();
}

function paintWhoList() {
  const el = whoBody.querySelector('#who-list2') || whoList;
  if (!el) return;
  const rows = [{ id: myId, nick: myNick, me: true, style: myStyleState }];
  if (typeof npcBuilt !== 'undefined' && npcBuilt) rows.push({ id: NPC_ID, nick: NPC_NAME, me: false, npc: true, style: NPC_STYLE });
  others.forEach((a) => rows.push({ id: a.id, nick: a.nick, me: false, style: a.style }));
  el.innerHTML = rows.map((r) => `
    <div class="who-row ${r.me ? 'me' : ''}">
      <span class="dot" style="--sw:${r.me ? '#ffd479' : r.npc ? '#ff8b7a' : '#9fd8ff'}"></span>
      <b>${escapeHtml(r.nick)}</b>${r.me ? '<i>나</i>' : r.npc ? '<i>NPC</i>' : ''}
    </div>`).join('');
  const c = whoBody.querySelector('#who-count');
  if (c) c.textContent = String(rows.length);
  paintBuddyList();          // 🦌 목록 창이 열려 있으면 함께 갱신
}

/* -------------------------------------------------- 🦌 함께 꾸미는 밤비즈 목록
   프로필 창과 별개로, 상단 🦌 N명 버튼은 지금 접속한 밤비즈 목록만 보여 준다. */
var buddySheet = null, buddyListEl = null, buddyCountEl = null;   // (var: 초기 로딩 중 paintWhoList 가 먼저 돌아도 안전)
function ensureBuddyUi() {
  if (buddySheet) return;
  const el = document.createElement('div');
  el.id = 'buddy-sheet';
  el.className = 'sheet';
  el.setAttribute('role', 'dialog');
  el.setAttribute('aria-modal', 'true');
  el.setAttribute('aria-label', '함께 꾸미는 밤비즈');
  el.innerHTML = `
    <div class="who-card">
      <div class="sheet-head" style="padding:0 0 8px">
        <div>
          <h2 style="font-size:20px">🦌 함께 꾸미는 밤비즈 <em id="buddy-count" style="font-style:normal;font-size:14px;color:#ffd782">1</em></h2>
          <p>지금 이 광장에서 함께 꾸미는 밤비즈예요</p>
        </div>
        <button class="xbtn" id="buddy-close" aria-label="닫기">✕</button>
      </div>
      <div class="who-list" id="buddy-list"></div>
    </div>`;
  document.body.appendChild(el);
  buddySheet = el;
  buddyListEl = el.querySelector('#buddy-list');
  buddyCountEl = el.querySelector('#buddy-count');
  el.querySelector('#buddy-close').addEventListener('click', closeBuddies);
  el.addEventListener('click', (e) => { if (e.target === el) closeBuddies(); });
}
function openBuddies() {
  ensureBuddyUi();
  paintBuddyList();
  if (buddySheet) buddySheet.classList.add('open');
}
function closeBuddies() { if (buddySheet) buddySheet.classList.remove('open'); }
function paintBuddyList() {
  if (!buddyListEl) return;
  const rows = [{ nick: myNick, me: true }];
  if (typeof npcBuilt !== 'undefined' && npcBuilt) rows.push({ nick: NPC_NAME, me: false, npc: true });
  others.forEach((a) => rows.push({ nick: a.nick, me: false }));
  buddyListEl.innerHTML = rows.map((r) => `
    <div class="who-row ${r.me ? 'me' : ''}">
      <span class="dot" style="--sw:${r.me ? '#ffd479' : r.npc ? '#ff8b7a' : '#9fd8ff'}"></span>
      <b>${escapeHtml(r.nick || '밤비즈')}</b>${r.me ? '<i>나</i>' : r.npc ? '<i>NPC</i>' : ''}
    </div>`).join('');
  if (buddyCountEl) buddyCountEl.textContent = String(rows.length);
}

let myDeerRoot = deer.root;
function applyMyStyle(opts) {
  const skipSave = !!(opts && opts.skipSave);
  const nd = buildPet(myStyleState);
  nd.root.position.copy(deer.root.position);
  nd.root.rotation.copy(deer.root.rotation);
  scene.add(nd.root);
  scene.remove(myDeerRoot);
  myDeerRoot = nd.root;
  // 기존 deer 객체를 새로 교체
  Object.assign(deer, nd);
  deer.root = nd.root;
  setMyNickLabel();
  if (!skipSave && !anonLocked) {
    try { localStorage.setItem('wt_style', JSON.stringify(myStyleState)); } catch (e) {}
  }
  try {
    if (typeof LIGHT !== 'undefined' && LIGHT.on) {
      setPetLightstick(deer, true);
      lightstickSetIdx(deer, LIGHT.idx);
    }
    if (typeof syncPartyLooks === 'function') syncPartyLooks();
  } catch (e) {}
  paintOnline();
  rtHello();
  if (profileOpen) paintProfile();      // 열려 있는 프로필 창의 내 캐릭터 줄도 바로 갱신
}

whoClose.addEventListener('click', closeWho);
whoSheet.addEventListener('click', (e) => { if (e.target === whoSheet) closeWho(); });
whoSave.addEventListener('click', () => {
  if (anonLocked) { toast('오늘은 모두 익명이에요 🎭 닉네임은 바꿀 수 없어요', 2400); closeWho(); return; }
  const n = (whoNick.value || '').trim().slice(0, 12);
  if (n) {
    myNick = n;
    try { localStorage.setItem('wt_nick', n); } catch (e) {}
  }
  setMyNickLabel();
  rtHello();
  paintWhoList();
  paintWho();                          // 카드 안의 내 이름·미리보기도 바로 갱신
  if (profileOpen) paintProfile();      // 프로필 창의 이름·캐릭터 줄도 바로 갱신
  closeWho();
});

onlinePill.addEventListener('click', () => { openBuddies(); });
ornPill.addEventListener('click', () => openList('all'));
btnTree.addEventListener('click', (e) => { e.stopPropagation(); const nearG = world.giantSnowman && Math.hypot(player.pos.x - world.giantSnowman.pos.x, player.pos.z - world.giantSnowman.pos.z) < 6.8; openDeco(nearG ? 'snowman' : 'tree'); });

/* 상단 바 🎄 트리로 — 트리 앞으로 날아간다 (2026-12-11)
   트리 꾸미기 버튼은 이제 트리 울타리 근처에서만 보이므로, 멀리 있어도 한 번에 돌아와
   버튼을 띄울 수 있는 길을 남겨 둔다. */
function jumpToTreeFront() {
  if (state.intro) return;
  if (state.riding) { toast('🦌 루돌프·썰매에서 내린 뒤에 움직일 수 있어요', 1800); return; }
  if (state.inCabin) { toast('🚪 오두막 밖으로 나간 뒤에 이동할 수 있어요', 1800); return; }
  if (state.outSofa != null || state.outSeat != null) standUpOutside();
  const tx = 0, tz = 2.6;                       // 트리(0,-4) 정면 · 울타리 안쪽
  player.pos.set(tx, groundHeight(tx, tz), tz);
  player.baseY = groundHeight(tx, tz);
  player.yaw = Math.PI;                         // 트리를 바라보게
  deer.root.position.copy(player.pos);
  deer.root.rotation.y = player.yaw;
  view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));
  view.yaw = 0;
  view.pitch = 0.16;
  snapCamera();
  updateContextUI();
  broadcastPos();
  toast('🎄 트리 앞으로 왔어요', 1400);
}
const btnTreeJump = $('btn-tree-jump');
btnTreeJump?.addEventListener('click', (e) => { e.stopPropagation(); jumpToTreeFront(); });

function closeTopSheet() {
  if (memoPop.classList.contains('open')) { closeMemo(); return; }
  if (decoSheet.classList.contains('open')) { closeDeco(); return; }
  if (listSheet.classList.contains('open')) { closeList(); return; }
  if (buddySheet && buddySheet.classList.contains('open')) { closeBuddies(); return; }
  if (profileOpen) { closeProfile(); return; }
  if (whoSheet.classList.contains('open')) { closeWho(); return; }
  if (photoSheetOpen()) { closePhoto(); return; }
}

/* ------------------------------------------------------------------ 실시간 (무료 Render WebSocket 중계 서버 — Supabase Realtime 사용량 0) */
const myId = 'wt' + Math.random().toString(36).slice(2, 10);
const RT_TOPIC = 'realtime:winter-tree-room';
const RT_URL = 'wss://winter-rt-relay.onrender.com';

let rtWs = null;
let rtJoined = false;
let rtAttempts = 0;
let rtHb = 0;
let rtPosTimer = 0;
let rtHbTimer = 0;
let rtRetryTimer = 0;
let rtStopped = false;
let rtRefSeq = 0;

const roster = new Map();  // key -> { nick, style }
const others = new Map();  // id -> avatar

const _rtEnc = (typeof TextEncoder !== 'undefined') ? new TextEncoder() : null;
/* 보낸 메시지의 UTF-8 바이트 수를 돌려준다 — 실패하면 0 (2026-12-23 pm7: 대역폭 통계용) */
function rtSend(obj) {
  if (!rtWs || rtWs.readyState !== 1) return 0;
  try {
    const s = JSON.stringify(obj);
    rtWs.send(s);
    return _rtEnc ? _rtEnc.encode(s).length : s.length;
  } catch (e) { return 0; }
}

function rtConnect() {
  if (rtStopped) return;
  try {
    rtWs = new WebSocket(RT_URL);
  } catch (e) {
    scheduleRtRetry();
    return;
  }
  rtWs.onopen = () => {
    rtSend({
      topic: RT_TOPIC,
      event: 'phx_join',
      payload: {
        config: {
          broadcast: { ack: false, self: false },
          presence: { key: myId },
          postgres_changes: [],
          private: false,
        },
        access_token: SB_KEY,
      },
      ref: 'join',
    });
  };
  rtWs.onmessage = (ev) => {
    let msg;
    try { msg = JSON.parse(ev.data); } catch (e) { return; }
    handleRt(msg);
  };
  rtWs.onclose = () => {
    rtJoined = false;
    clearInterval(rtHbTimer);
    clearInterval(rtPosTimer);
    /* 2026-12-23 pm7 — 다시 붙으면 첫 pos 는 닉네임·스타일까지 싣고 곧바로 보낸다 */
    rtPosLast.sent = false; rtPosLast.at = 0;
    paintOnline();
    scheduleRtRetry();
  };
  rtWs.onerror = () => {};
}

function scheduleRtRetry() {
  if (rtStopped) return;
  clearTimeout(rtRetryTimer);
  if (rtAttempts >= 12) { paintOnline(); return; }
  rtAttempts += 1;
  rtRetryTimer = setTimeout(() => rtConnect(), 2500 * Math.min(rtAttempts, 3));
}

function handleRt(msg) {
  if (!msg || typeof msg !== 'object') return;
  if (msg.event === 'phx_reply' && msg.ref === 'join') {
    if (msg.payload && msg.payload.status === 'ok') {
      rtJoined = true;
      rtAttempts = 0;
      startRtTimers();
      rtTrackPresence();
      rtHello();
      paintOnline();
      if (TV_PUBLIC) setTimeout(() => loadTvSyncRemote(), 1200);   // 재접속 뒤 최신 '같이 보기' 반영
      setTimeout(() => loadConcertTvSyncRemote(), 1400);
      setTimeout(shareMySnowOnce, 900);   // 입장 후 내 눈사람·눈오리를 한 번만 공유
    } else {
      try { rtWs.close(); } catch (e) {}
    }
    return;
  }
  if (msg.event === 'presence_state') { syncPresence(msg.payload); return; }
  if (msg.event === 'presence_diff') { diffPresence(msg.payload); return; }
  if (msg.event === 'broadcast' && msg.payload && msg.payload.event) {
    const ev = msg.payload.event;
    const p = msg.payload.payload || {};
    if (!p || p.id === myId) return;
    if (ev === 'hello') {
      const st = normalizeStyle(p.style);
      setRoster(p.id, p.nick, st);
      ensureAvatar(p.id, p.nick || '밤비즈', st);
      /* 새로 들어온 밤비가 나를 못 보고 지나치지 않도록, 내 정보와 위치를 바로 한 번 알린다.
         reply 플래그가 붙은 hello에는 다시 답장하지 않아 무한 응답이 되지 않는다. */
      if (rtJoined) {
        if (!p.reply) rtHelloReply();
        broadcastPos(true);           // 새로 온 밤비에게는 그대로인 자리라도 곧바로 한 번 알린다
      }
    } else if (ev === 'vote_cast') {
      if (p.ownerId && VOTE_KEYS.includes(p.option)) {
        voteServerMap[p.ownerId] = p.option;
        applyVotes();
      }
    } else if (ev === 'song_vote_cast') {
      if (p.ownerId && SONG_VOTE_KEYS.includes(p.option)) {
        songVoteServerMap[p.ownerId] = { key: p.option, text: String(p.text || '').slice(0, 30) };
        applySongVotes();
      }
    } else if (ev === 'song_vote_del') {
      if (p.ownerId) {
        delete songVoteServerMap[p.ownerId];
        applySongVotes();
      }
    } else if (ev === 'piano_play') {
      if (p.id !== myId && state.inCabin) {
        if (p.active) startPianoRoomEffect(p.nick);
        else stopPianoRoomEffect();
      }
    } else if (ev === 'pos') {
      handlePos(p);
    } else if (ev === 'sf_req' && p.toId === myId) {
      if (sf.active) return;
      const reqArenaMode = p.arenaMode || (state.inCabin ? 'cabin' : 'outdoor');
      showSfInvite(`❄️ ${p.fromNick || '밤비즈'}님이 30초 1:1 눈싸움을 신청했어요!`, '수락', '거절', () => {
        const endsAt = Date.now() + 30000;
        broadcast('sf_accept', { toId: p.fromId, fromId: myId, fromNick: myNick, endsAt, arenaMode: reqArenaMode });
        startDuel(p.fromId, p.fromNick || '밤비즈', false, endsAt, reqArenaMode);
      }, () => {
        broadcast('sf_decline', { toId: p.fromId, fromNick: myNick });
      });
    } else if (ev === 'sf_accept' && p.toId === myId) {
      startDuel(p.fromId, p.fromNick || '밤비즈', true, p.endsAt || (Date.now() + 30000), p.arenaMode);
    } else if (ev === 'sf_decline' && p.toId === myId) {
      toast(`❄️ ${p.fromNick || '상대'}님이 지금은 대결이 어렵대요!`, 2600);
    } else if (ev === 'sf_result' && p.player_a && p.player_b) {
      const local = loadSfLocal();
      local.unshift(p);
      saveSfLocal(local);
      sfRecords = local;
      paintSfBoard();
      toast(`🏆 1:1 결과: ${p.player_a} ${p.score_a} : ${p.score_b} ${p.player_b} — ${p.winner}`, 3800);
        } else if (ev === 'dk_req' && p.toId === myId) {
      if (dk.active) { broadcast('dk_decline', { toId: p.fromId, fromNick: myNick }); return; }
      const ok = window.confirm(`🐥 ${p.fromNick} 님이 [1:1 눈오리 땅따먹기]를 신청했어요! 수락할까요?`);
      if (ok) {
        const myTeam = Math.random() < 0.5 ? 'pink' : 'sky';
        const oppTeam = myTeam === 'pink' ? 'sky' : 'pink';
        const matchId = `dk_${Date.now()}`;
        const teams = { [myId]: myTeam, [p.fromId]: oppTeam };
        const names = { [myId]: myNick, [p.fromId]: p.fromNick };
        const arenaNo = pickFreeDuckArena();
        dkActiveArenas[arenaNo] = Date.now() + 33000;
        broadcast('dk_start', { matchId, mode: '1:1', teams, names, hostId: p.fromId, arenaNo });
        startDuckWar({ matchId, mode: '1:1', teams, names, isHost: false, arenaNo });
      } else {
        broadcast('dk_decline', { toId: p.fromId, fromNick: myNick });
      }
    } else if (ev === 'dk_decline' && p.toId === myId) {
      toast(`${p.fromNick} 님이 눈오리 대결을 거절했어요.`, 2200);
    } else if (ev === 'room_tree' && typeof p.treeIdx === 'number') {
      applyRoomTreeColor(p.treeIdx, p.colorIdx);
    } else if (ev === 'snow_angel' && p.id !== myId) {
      spawnSnowAngelDecal(p.x, p.z, p.yaw);
    } else if (ev === 'room_fire' && typeof p.on === 'boolean') {
      world.roomFireOn = p.on;
      if (world.roomFlame) world.roomFlame.visible = p.on;
      if (ctxRoomFire) ctxRoomFire._lastMode = null;
    } else if (ev === 'admin_notice') {
      if (p && p.key === 'seung' && p.text) showAdminBanner(p.text);
    } else if (ev === 'gift_win' && GIFT_EVENT) {
      /* 다른 밤비가 선물상자를 찾았다 — 이 화면의 N/3명 카운트를 즉시 올린다 */
      if (p.key && p.key === gift.key && p.ownerId) {
        if (!gift.winners.some((r) => r.owner_id === p.ownerId)) {
          gift.winners.push({ id: 'rt_' + p.ownerId, owner_id: String(p.ownerId), nickname: String(p.nick || '밤비즈').slice(0, 12), created_at: new Date().toISOString() });
        }
        if (p.ownerId === myOwnerId) {
          applyGoldFromRow({ created_at: new Date().toISOString() });
        } else {
          const n = Math.min(MAX_GIFT_WINNERS, gift.winners.length);
          /* 광장 채팅처럼 — 당첨자 머리 위 말풍선 + 시스템 안내 */
          const av = others.get(p.id);
          if (av && av.root) showBubble(av.root, `🎁 정각 선물 찾았다! (선착 1명)`, 2.5);
          toast(`🎁 ${String(p.nick || '어떤 밤비즈').slice(0, 12)}님이 정각 선물을 찾았습니다! (이번 회차 마감)`, 3000);
        }
        if (gift.winners.length >= MAX_GIFT_WINNERS && !gift.closed) {
          gift.closed = true;
          applyGiftBoxVisibility();
          toast(`🎁 이번 정각 선물찾기 마감! 가장 먼저 찾은 밤비가 당첨됐어요 🎁`, 3600);
        }
        gift.lastHud = '';
        paintGiftHud();
      }
    } else if (ev === 'hg_join' || ev === 'hg_leave' || ev === 'hg_sync' || ev === 'hg_state' || ev === 'hg_flip' || ev === 'hg_bell' || ev === 'hg_win' || ev === 'hg_presence') {
      handleHgBroadcast(ev, p);
    } else if (ev === 'room_frame' && typeof p.frameIdx === 'number') {
      if (typeof window.__applyRoomFrameByIdx === 'function') {
        window.__applyRoomFrameByIdx(p.frameIdx, p.photoIdx);
      }
      if (typeof window.__saveRoomFramesLocal === 'function') {
        window.__saveRoomFramesLocal();
      }
    } else if (ev === 'conc_sync') {
      /* 🕒 2026-12-23 — 자동 UTC 시계 동기화(기본) 중에는 시계가 기준 — 수동 선택 화면(CONC.screenManual)만 따로 반영 */
      if (!CONC.screenManual) return;
      /* 누군가 콘서트장 무대 전광판 채널을 골랐다 — 같은 채널·같은 타임스탬프로 같이 본다 */
      const ci = Number(p.idx);
      if (Number.isInteger(ci) && ci >= 0 && ci < CONCERT_SCREEN_PLAYLIST.length && world.concertScreen) {
        world.concertScreen.setIndex(ci, p.startedAt);
        paintConcertTvUI();
      }
    } else if (ev === 'tv_sync' && TV_PUBLIC) {
      /* 🕒 2026-12-23 — 자동 동시 시청 동기화(기본 ON) 중에는 UTC 시계가 기준 — 수동으로 고른 화면(tv.manual)만 따로 따라간다 */
      if (TV_AUTO_SYNC.on && !tv.manual && TV_CHANNELS.length >= TV_BASE_COUNT + TV_EDIT_CHANNELS.length) return;
      /* 누군가 전광판 채널을 골랐다 — 같은 채널·같은 시작시각으로 맞춰 같이 본다 */
      const ti = Number(p.videoIdx);
      if (!(Number.isInteger(ti) && ti >= 0)) return;
      const tStart = Number(p.startedAt) || Date.now();
      if (ti >= TV_CHANNELS.length) {
        /* 공개 직후 내 cfg 가 아직 EDIT_PUB=off 라 TV_CHANNELS 에 에딧 채널이 없을 때 — 보류하고 설정을 바로 다시 읽는다 */
        if (ti >= TV_BASE_COUNT && ti < TV_BASE_COUNT + TV_EDIT_CHANNELS.length) {
          pendingEditSync = { idx: ti, startedAt: tStart, paused: !!p.paused, at: p.at };
          try { cfgSync(false); } catch (err) {}
        }
        return;
      }
      tvLatest = { idx: ti, startedAt: tStart };
      const wasOn = tv.idx != null;
      tvJoin(ti, tStart, { paused: !!p.paused, at: p.at });
      if (!wasOn) {
        const nick = String(p.nick || '어떤 밤비즈').slice(0, 12);
        toast(`📺 ${nick}님과 같이 보는 중 — CH ${String(ti + 1).padStart(2, '0')}`, 2600);
      }
    } else if (ev === 'admin_toggle') {
      /* 관리자 패널의 실시간 토글 3종 (익명 가면무도회 · 전원 군무 · 에딧 채널 일반 공개) */
      handleAdminToggleBroadcast(p);
    } else if (ev === 'dk_lobby') {
      const inc = p.lobby || null;
      if (!inc) { dkLobby = null; paintDkLobby(); }
      else if (dkLobby && dkLobby.hostId === myId && inc.hostId === myId) {
        for (const m of (inc.members || [])) {
          if (dkLobby.members.length >= 4) break;
          if (!dkLobby.members.some((x) => x.id === m.id)) dkLobby.members.push(m);
        }
        paintDkLobby();
        if (dkLobby.members.length >= 4) launch2v2Match();
      } else {
        dkLobby = { hostId: inc.hostId, arenaNo: inc.arenaNo || 1, members: (inc.members || []).slice(0, 4) };
        paintDkLobby();
      }
      showDkLobbyBubbles(dkLobby);
    } else if (ev === 'dk_start') {
      dkActiveArenas[p.arenaNo || 1] = Date.now() + 33000;
      dkLobby = null;
      paintDkLobby();
      clearDuckLobbyBubbles(p.teams || {});
      if (p.teams && p.teams[myId]) {
        startDuckWar({ matchId: p.matchId, mode: p.mode, teams: p.teams, names: p.names, isHost: p.hostId === myId, arenaNo: p.arenaNo || 1 });
      }
    } else if (ev === 'dk_end') {
      if (p.arenaNo) dkActiveArenas[p.arenaNo] = 0;
      if (world.clearGameDucks && p.matchId) world.clearGameDucks(p.matchId);
    } else if (ev === 'dk_spawn' && dk.active && p.matchId === dk.matchId) {
      world.spawnGameDuck(p.duckId, p.x, p.z, p.team, p.rot || 0, p.matchId || '');
      paintDkHud();
    } else if (ev === 'dk_kill' && dk.active && p.matchId === dk.matchId) {
      world.removeGameDuck(p.duckId);
      paintDkHud();
    } else if (ev === 'dk_result' && p.player_a && p.player_b) {
      const local = loadDkLocal();
      local.unshift(p);
      saveDkLocal(local);
      dkRecords = local;
      paintDkBoard();
      toast(`🐥 눈오리 결과: 🌸 ${p.score_a} : ${p.score_b} 🩵 — ${p.winner}`, 3800);
    } else if (ev === 'sf_hit' && p.toId === myId && p.fromId === sf.oppId) {
      if (sf.active) sfOnHit(p.fromId, sf.oppNick, myId, myNick);
    } else if (ev === 'bye' && p.id != null) {
      deadIds.add(p.id); roster.delete(p.id); removeAvatar(p.id); paintOnline();
    } else if (ev === 'remove' && p.id != null) {
      removeFromTree(p.id);
    } else if (ev === 'ornament_update' && p.id != null) {
      const o = ornamentList.find((x) => String(x.id) === String(p.id));
      if (o) {
        o.message = String(p.message || '');
        if (listSheet.classList.contains('open')) paintList();
      }
    } else if (ev === 'snowball') {
      spawnRemoteSnowball(p);
      if (typeof p.x === 'number' && typeof p.z === 'number') {
        npcMaybeThrow(new THREE.Vector3(p.x, p.y || 0, p.z));   // 다른 밤비가 던지면 장한음도 한 번
      }
    } else if (ev === 'snowball-hit' && p.targetId != null) {
      if (p.targetId === myId) {
        if (state.hitCooldown <= 0) {
          state.hitT = HIT_DUR;
          state.hitCooldown = 0.5;
          const hp = player.pos.clone(); hp.y += 0.75;
          burst(hp, 20, 3.2, 2.4);
          showBubble(deer.root, '앗 차거! ❄️');
          toast(`${p.from || '누군가'}님의 눈덩이에 맞았어요! ❄️`, 1800);
        }
      } else {
        const av = others.get(p.targetId);
        if (av && (av.hitCooldown || 0) <= 0) {
          av.hitT = HIT_DUR;
          av.hitCooldown = 0.5;
          const hp = av.root.position.clone(); hp.y += 0.75;
          burst(hp, 20, 3.2, 2.4);
          showBubble(av.root, '앗 차거! ❄️');
        }
      }
    } else if (ev === 'chat') {
      const raw = String(p.msg || '').trim().replaceAll('밤비승', '승이짱').slice(0, 40);
      if (!raw || hasProfanity(raw)) return;
      const st = normalizeStyle(p.style || (roster.get(p.id) || {}).style);
      const a = ensureAvatar(p.id, p.nick || (roster.get(p.id) || {}).nick || '밤비즈', st);
      if (a) {
        a.last = performance.now();
        showBubble(a.root, raw, 4.2);
        /* 다른 밤비가 한음이에게 "생일 축하해" 같은 인사·축하를 건네면 그 아바타 쪽을 보고 인사한다 */
        if (!a.inCabin && npcIsGreetText(raw)) npcReact('wave', a.root.position);
        if (deer && deer.root && (a.root.position.y > 50) === (deer.root.position.y > 50)) {
          const d = Math.hypot(a.root.position.x - deer.root.position.x, a.root.position.z - deer.root.position.z);
          if (d <= CHAT_LOG_RANGE) pushChatLog(a.nick || p.nick || '밤비즈', raw);
        }
      }
      playChatSfx(false);
    } else if (ev === 'firework') {
      /* 다른 밤비가 터뜨린 폭죽 — 내 화면에도 같은 자리·같은 모양·같은 환호 모션 */
      if (typeof p.x === 'number' && typeof p.z === 'number') {
        launchFireworks(p.x, p.z, Number(p.seed) || 1, false, typeof p.yaw === 'number' ? p.yaw : null);
      }
    } else if (ev === 'bday_gift') {
      if (typeof p.x === 'number' && typeof p.z === 'number') {
        const av = others.get(p.id);
        const byNick = p.nick || (roster.get(p.id) || {}).nick || (av && av.nick) || '밤비즈';
        launchBdayGift({ x: p.x, y: Number(p.y) || 0, z: p.z }, false, byNick);
      }
    } else if (ev === 'cake_eat') {
      /* 다른 밤비가 케이크 한 입 — 팝콘처럼 손에 조각 접시가 보이고 냠냠 모션 */
      const av = others.get(p.id);
      if (av) {
        av.last = performance.now();
        av.nibbleT = POP_NIBBLE_DUR;
        av.cakeNibble = true;
        try { if (av.deer) setPetCakeSlice(av.deer, true); } catch (e) {}
        if (av.root) showBubble(av.root, '🍰 맛있다', 2.2);
      }
    } else if (ev === 'cake-candles') {
      const cnt = typeof p.count === 'number' ? p.count : (p.on ? CAKE_FX.max : 0);
      /* 2026-12-20 — 같은 날 촛불 수는 줄지 않는다: 받은 수가 지금보다 많을 때만 올린다 (서버 수·:21 72개 유지) */
      if (cnt > (CAKE_FX.count || 0)) setCakeCandles(cnt, { toast: false });
    } else if (ev === 'bday_blow_candles') {
      myLitCandles = 0;
      setCakeCandles(0, { toast: false });
      const bp = world.birthdayCakePos || { x: 64, z: -37 };
      for (let k = 0; k < 3; k++) {
        spawnFirework(bp.x + (k - 1) * 3.5, bp.z + (k % 2 === 0 ? -2 : 2), Math.floor(Math.random() * 10000));
      }
      const av = others.get(p.id);
      if (av && av.root) showBubble(av.root, '🌬️ 후— 생일 축하해!! 🎂', 2.6);
    } else if (ev === 'popcorn') {
      /* 다른 밤비가 팝콘 냠냠 */
      const av = others.get(p.id);
      if (av) {
        av.last = performance.now();
        av.nibbleT = POP_NIBBLE_DUR;
        spawnPopKernels(av.deer, 2);
      }
    } else if (ev === 'lightstick') {
      /* 다른 밤비가 응원봉 흔들기 — 그 아바타도 같이 흔들고 같은 다음 색으로 */
      const av = others.get(p.id);
      if (av) {
        av.last = performance.now();
        av.stickT = LIGHT_SHAKE_DUR;
        if (typeof p.c === 'number') av.stickIdx = p.c;
        try { setPetLightstick(av.deer, true); } catch (e) {}
        if (av.deer && av.deer.lightstick) {
          lightstickSetIdx(av.deer, typeof p.c === 'number' ? p.c : ((av._stickIdx || 0) + 1));
          placeLightstick(av.deer, av.pop ? 'L' : 'R');
          av.deer.lightstick.visible = true;
        }
      }
    } else if (ev === 'wave') {
      /* 다른 밤비가 인사 — 그 아바타도 팔을 흔들고 머리 위에 같은 말풍선 */
      const st = normalizeStyle(p.style || (roster.get(p.id) || {}).style);
      const a = ensureAvatar(p.id, p.nick || (roster.get(p.id) || {}).nick || '밤비즈', st);
      if (a) {
        a.last = performance.now();
        a.waveT = 0;
        showBubble(a.root, p.msg || WAVE_MSGS[0]);
        npcReact('wave', a.root.position);   // 근처 밤비의 인사면 장한음 NPC도 같이
      }
    } else if (ev === 'dance') {
      /* 다른 밤비가 춤 — 그 아바타도 3.6초 신나게 */
      const dst = normalizeStyle(p.style || (roster.get(p.id) || {}).style);
      const av = ensureAvatar(p.id, p.nick || (roster.get(p.id) || {}).nick || '밤비즈', dst);
      if (av) {
        av.last = performance.now();
        av.danceT = 0;
        av.noteAcc = 0;
        const nearStage = !!(world.danceStagePos && (av.root.position.y > 50 || av.target.y > 50) && Math.hypot(av.target.x - world.danceStagePos.x, av.root.position.z - world.danceStagePos.z) < 4.8);
        if (p.disco || nearStage) {
          av.discoUntil = Date.now() + 5000;
          av.discoJumpY = 0;
          av.discoJumpVy = 5.4;
          av.discoSpin = 0;
        } else {
          av.discoUntil = 0;
        }
        av.danceStyle = (typeof p.dstyle === 'number') ? ((p.dstyle % 3) + 3) % 3 : -1;
        npcDanceNotice(p.id, av.danceStyle, av.root.position);   // 근처 밤비의 춤이면 장한음도 같은 춤으로
      }
    } else if (ev === 'dance-stop') {
      const av = others.get(p.id);
      if (av) { av.danceT = null; av.discoUntil = 0; av.discoJumpY = 0; av.discoJumpVy = 0; av.discoSpin = 0; }
      npcDanceEnd(p.id);                    // 따라 추던 춤도 같이 마무리
    } else if (ev === 'jump') {
      const av = others.get(p.id);
      if (av) {
        av.last = performance.now(); av.jumpVy = 7.6; av.jumpY = 0.01;
        /* ⛸️ 더블·트리플 악셀 — 회전 수(axel)가 실려 오면 이 화면에서도 같은 높이·바퀴로 뜬다 */
        const axelLv = Math.max(0, Math.min(3, Number(p.axel) || 0));
        if (axelLv > 0) {
          if (p.skate) applyAvatarSkate(av, true);
          remoteAxel(av, axelLv);
        }
      }
    } else if (ev === 'skate') {
      /* ⛸️ 남이 스케이트를 켜고 끄면 그 아바타에도 날·반짝이는 피겨복이 따라온다 */
      const av = others.get(p.id);
      if (av) applyAvatarSkate(av, !!p.on);
    } else if (ev === 'snowman') {
      if (typeof p.x === 'number' && typeof p.z === 'number') {
        const rid = p.id != null ? String(p.id) : '';
        if (rid && knownSnowIds.has(rid)) return;      // 이미 세운 눈사람
        const rec = makePlayerSnowman(p.x, p.z, Number(p.rot) || 0, p.scarf, p.nick, false, p.species);
        if (rec) {
          rec.shared = true;
          rec.createdAt = Date.now();
          if (rid) { rec.snowId = rid; knownSnowIds.add(rid); }
          if (p.ownerId) {
            rec.ownerId = String(p.ownerId);
            if (rec.ownerId === myOwnerId) rec.mine = true;   // 내 다른 기기에서 만든 눈사람
          }
        }
        toast(p.species && /_gold$/.test(String(p.species))
          ? `✨ ${String(p.nick || '어떤 밤비즈').slice(0, 12)}님이 황금 눈사람을 만들었어요!`
          : `⛄ ${String(p.nick || '어떤 밤비즈').slice(0, 12)}님이 눈사람을 만들었어요`, 2600);
      }
    } else if (ev === 'snowmelt') {
      /* 다른 밤비가 눈사람·눈오리를 치웠다 — id 로 찾아 이 화면에서도 녹인다 */
      const rid = p.id != null ? String(p.id) : '';
      if (!rid) return;
      const sm = (world.snowmen || []).find((s) => s.snowId === rid && s.melting == null);
      if (sm) world.meltSnowman(sm);
      const dk = (world.ducks || []).find((d) => d.duckId === rid && d.melting == null);
      if (dk) world.meltSnowDuck(dk);
      forgetSnowId(rid);           // 내가 다른 기기에서 치운 것이면 기기 저장에서도 지운다
    } else if (ev === 'snowman-gone') {
      const rid = p.id != null ? String(p.id) : '';
      const target = rid
        ? world.snowmen.find((sm) => sm.snowId === rid && sm.melting == null)
        : (typeof p.x === 'number' && typeof p.z === 'number'
          ? world.snowmen.find((sm) => Math.hypot(sm.center.x - p.x, sm.center.z - p.z) < 1.2)
          : null);
      if (target) world.meltSnowman(target);
    } else if (ev === 'snowduck') {
      if (typeof p.x === 'number' && typeof p.z === 'number') {
        const rid = p.id != null ? String(p.id) : '';
        if (rid && knownSnowIds.has(rid)) return;
        const rec = spawnSnowDuck(p.x, p.z, Number(p.rot) || 0, false, false, true, { species: p.species });
        if (rec) {
          rec.createdAt = Date.now();
          if (rid) { rec.duckId = rid; knownSnowIds.add(rid); }
          if (p.ownerId) {
            rec.ownerId = String(p.ownerId);
            if (rec.ownerId === myOwnerId) rec.mine = true;
          }
        }
      }
    } else if (ev === 'snowduck-gone') {
      const rid = p.id != null ? String(p.id) : '';
      const target = rid
        ? (world.ducks || []).find((d) => d.duckId === rid && d.melting == null)
        : (typeof p.x === 'number' && typeof p.z === 'number'
          ? (world.ducks || []).find((d) => Math.hypot(d.center.x - p.x, d.center.z - p.z) < 0.9)
          : null);
      if (target) world.meltSnowDuck(target);
    } else if (ev === 'ornament' && p.ornament) {
      const item = parseRow(p.ornament);
      if (addToTree(item, true)) {
        toast(`${item.nickname || '어떤 밤비즈'}님이 오너먼트를 달았어요 🎄`, 2600);
        const rec = world.tree.ornaments[world.tree.ornaments.length - 1];
        if (rec) burst(new THREE.Vector3(rec.slotX, rec.slotY, rec.slotZ).add(rec.treePos || world.tree.pos), 22, 2.2, 1.6);
      }
    }
    return;
  }
}

function startRtTimers() {
  clearInterval(rtHbTimer);
  clearInterval(rtPosTimer);
  rtHbTimer = setInterval(() => {
    beforeHeartbeat();
    rtSend({ topic: 'phoenix', event: 'heartbeat', payload: {}, ref: 'hb' + (++rtRefSeq) });
  }, 25000);
  /* 2026-12-23 pm7 — Render 무료 대역폭 절감: 220ms(초당 ~4.5회) → RT_POS_MS(초당 ~2.2회) */
  rtPosTimer = setInterval(broadcastPos, RT_POS_MS);
}

function beforeHeartbeat() {
  if (!rtJoined) return;
  rtTrackPresence();
}

function rtTrackPresence() {
  rtSend({
    topic: RT_TOPIC,
    event: 'presence',
    payload: { type: 'presence', event: 'track', payload: { id: myId, nick: myNick, style: myStyleState } },
    ref: null,
  });
}

function rtHello() {
  if (!rtJoined) return;
  rtSend({
    topic: RT_TOPIC,
    event: 'broadcast',
    payload: { type: 'broadcast', event: 'hello', payload: { id: myId, nick: myNick, style: myStyleState } },
    ref: null,
  });
  rtTrackPresence();
  paintWhoList();
}

/* hello 에 대한 1회성 답장 — 상대는 reply:true 라 다시 답장하지 않는다 */
function rtHelloReply() {
  if (!rtJoined) return;
  rtSend({
    topic: RT_TOPIC,
    event: 'broadcast',
    payload: {
      type: 'broadcast',
      event: 'hello',
      payload: { id: myId, nick: myNick, style: myStyleState, reply: true },
    },
    ref: null,
  });
}

function broadcast(event, payload) {
  if (!rtJoined) return 0;
  return rtSend({
    topic: RT_TOPIC,
    event: 'broadcast',
    payload: { type: 'broadcast', event, payload: { id: myId, ...payload } },
    ref: null,
  });
}

/* 2026-12-23 pm7 — Render 무료 대역폭 절감 (윤승 님 승인: "전송 주기 완화 + 정지 시 스킵")
   · 전송 주기 220ms(초당 ~4.5회) → RT_POS_MS 450ms(초당 ~2.2회)
   · 위치(x·y·z)·시선(yaw)·상태(act·스케이트·루돌프·춤 등)가 직전 전송값과 사실상 같으면 보내지 않는다.
     접속 직후·상태 변경 시엔 즉시, 아주 오래 가만히 있으면 RT_POS_KEEPALIVE_MS 마다 1회만 keepalive
     (상대 화면은 12초 무신호면 아바타를 치우므로 그보다 짧게 — 같은 닉네임 유령 기준도 함께 맞췄다)
   · 바뀐 필드만 싣고(기본값 false·0·빈 문자열은 생략, 안 쓰는 sit 필드 제거), 좌표·각도는 소수 둘째 자리.
     닉네임·스타일은 구버전(pm6) 탭과 섞여 있어도 아바타가 깨지지 않도록 매 전송에 그대로 싣는다. */
const RT_POS_MS = 450;            // pos 전송 주기(전송 상한 간격)
const RT_POS_KEEPALIVE_MS = 8000; // 장기 정지 시 keepalive 주기 (아바타 정리 한도 12초보다 짧게)
const RT_POS_EPS = 0.03;          // m — 이보다 작은 위치 변화는 '같은 자리'로 본다
const RT_YAW_EPS = 0.03;          // rad — 약 1.7도
const rtPosStat = { sent: 0, skipped: 0, keepalive: 0, bytes: 0 };
let rtPosLast = { sent: false, at: 0, x: 0, y: 0, z: 0, yaw: 0, stateKey: '', nick: '', sKey: '' };

function broadcastPos(force = false) {
  if (!rtJoined || document.hidden) return;
  const rud = (rudRide.active && rudRide.sled && rudRide.sled.idx != null)
    ? { i: rudRide.sled.idx, s: rudRide.seat, t: +(+(rudRide.t || 0)).toFixed(2) }
    : undefined;
  const act = snowAngel.active ? 'angel' : state.mode === 'ride' ? 'ride' : roast.active ? 'roast'
    : isSittingOutside() ? 'sit'
    : (state.inCabin && state.roomPose === 'bed') ? 'bed' : player.moving ? 'walk' : 'idle';
  const r2 = (v) => Math.round(v * 100) / 100;
  const x = r2(player.pos.x);
  const y = r2(player.pos.y);
  const z = r2(player.pos.z);
  const yaw = r2(player.yaw);
  const hg = (typeof getMyHgRoom === 'function' && getMyHgRoom()) ? (getMyHgRoom().active ? 'play' : 'wait') : '';
  const gold = isGoldBuff();                // 황금 버프 — 다른 화면 이름표에 👑
  const pop = !!POP.applied;                // 🍿 팝콘을 들고 있음 — 다른 화면에도 같이 보임
  const disco = !!(dance.t >= 0 && dance.stageAuto);
  const dancing = dance.t >= 0;
  const inCabin = !!state.inCabin;
  const roastT = roast.active ? r2(Math.min(1, roast.t / roast.limit)) : 0;
  /* ⛸️ 스케이트 중이면 다른 화면에도 날·피겨복이 보이게, 점프 높이는 따로 보낸다 */
  const skate = !!SKATE.on && !state.inCabin;
  const jy = skate ? r2(player.jumpY || 0) : 0;
  const sKey = styleKey(myStyleState);
  const now = Date.now();
  /* 직전에 보낸 값과 비교 — 상태 문자열이 다르거나, 위치·각도가 살짝이라도 움직였으면 보낸다 */
  const rudKey = rud ? `${rud.i}:${rud.s}:${rud.t}` : '';
  const stateKey = [act, hg, disco ? 1 : 0, dancing ? 1 : 0, inCabin ? 1 : 0, roastT, gold ? 1 : 0, pop ? 1 : 0, skate ? 1 : 0, jy, rudKey].join('|');
  const L = rtPosLast;
  const sameState = stateKey === L.stateKey;
  const near = Math.abs(x - L.x) <= RT_POS_EPS && Math.abs(y - L.y) <= RT_POS_EPS
    && Math.abs(z - L.z) <= RT_POS_EPS && Math.abs(yaw - L.yaw) <= RT_YAW_EPS;
  const keepalive = L.sent && now - L.at >= RT_POS_KEEPALIVE_MS;
  const metaChanged = myNick !== L.nick || sKey !== L.sKey;
  /* 무대 자동 춤(disco)은 상대 화면의 discoUntil(2.5초)을 계속 연장해야 해서 계속 보낸다 */
  if (!force && L.sent && sameState && near && !disco && !keepalive && !metaChanged) { rtPosStat.skipped += 1; return; }
  const payload = { nick: myNick, style: myStyleState, x, y, z, yaw, act };
  if (hg) payload.hg = hg;
  if (disco) payload.disco = true;
  if (dancing) payload.dancing = true;
  if (inCabin) payload.inCabin = true;
  if (roastT) payload.roastT = roastT;
  if (gold) payload.gold = true;
  if (pop) payload.pop = true;
  if (skate) payload.skate = true;
  if (jy) payload.jy = jy;
  if (rud) payload.rud = rud;
  const bytes = broadcast('pos', payload);
  if (bytes) {
    rtPosStat.sent += 1;
    rtPosStat.bytes += bytes;
    if (keepalive && sameState && near) rtPosStat.keepalive += 1;
  }
  rtPosLast = { sent: true, at: now, x, y, z, yaw, stateKey, nick: myNick, sKey };
}

const deadIds = new Set();
function syncPresence(payload) {
  if (!payload || typeof payload !== 'object') return;
  const seen = new Set();
  for (const key of Object.keys(payload)) {
    const meta = payload[key] && payload[key].metas && payload[key].metas[0];
    if (!meta) continue;
    const id = meta.id || key;
    if (id === myId || deadIds.has(id)) continue;
    seen.add(id);
    const st = normalizeStyle(meta.style);
    setRoster(id, meta.nick, st);
    ensureAvatar(id, meta.nick || '밤비즈', st);
  }
  const now = performance.now();
  for (const id of [...others.keys()]) {
    if (seen.has(id)) continue;
    /* presence 목록이 잠깐 비어도, 최근 위치를 보낸 밤비는 지우지 않는다 (20초) */
    const a = others.get(id);
    if (a && now - (a.last || 0) < 20000) continue;
    removeAvatar(id);
  }
  paintOnline();
}

function diffPresence(payload) {
  if (!payload) return;
  const joins = payload.joins || {};
  const leaves = payload.leaves || {};
  for (const key of Object.keys(joins)) {
    const meta = joins[key] && joins[key].metas && joins[key].metas[0];
    if (!meta) continue;
    const id = meta.id || key;
    if (id === myId || deadIds.has(id)) continue;
    const st = normalizeStyle(meta.style);
    setRoster(id, meta.nick, st);
    ensureAvatar(id, meta.nick || '밤비즈', st);
  }
  for (const key of Object.keys(leaves)) {
    const meta = leaves[key] && leaves[key].metas && leaves[key].metas[0];
    const id = meta && meta.id ? meta.id : key;
    if (id === myId) continue;
    roster.delete(id);
    removeAvatar(id);
  }
  paintOnline();
}

function setRoster(id, nick, style) {
  roster.set(id, { nick: nick || '밤비즈', style: normalizeStyle(style) });
}

function paintOnline() {
  const n = Math.max(1, roster.size + 1 + ((typeof npcBuilt !== 'undefined' && npcBuilt) ? 1 : 0));
  if (onlineCount) onlineCount.textContent = String(n);
  onlinePill.classList.toggle('offline', !rtJoined);
  onlinePill.title = rtJoined ? '함께 꾸미는 밤비즈 목록' : '지금은 혼자 꾸미는 중이에요';
  paintWhoList();
}

/* ---- 닉네임 라벨 (나 · 다른 밤비 공통) ---- */
function setMyNickLabel() {
  if (!deer || !deer.root) return;
  if (myLabel) {
    if (myLabel.parent) myLabel.parent.remove(myLabel);
    try { myLabel.material.map.dispose(); myLabel.material.dispose(); } catch (e) {}
  }
  /* 황금 버프 21분 동안은 이름 앞에 👑 */
  const crowned = isGoldBuff();
  myLabel = makeLabel(crowned ? `👑 ${myNick}` : myNick, { maxLen: 18, gold: crowned, plain: state.outSofa != null || !!window.__concInHall });
  myLabel.position.y = 2.85;
  myLabel.visible = state.started;
  deer.root.add(myLabel);
}

/* ---- 다른 밤비 아바타 ---- */
function makeLabel(text, opt = {}) {
  const wide = !!opt.wide;
  const plain = !!opt.plain;          /* 눈사람 이름표 — 틀 없이 글씨 외곽선만 */
  const maxLen = opt.maxLen || 12;
  const label = String(text || '밤비즈').slice(0, maxLen);
  const fs = wide ? 26 : 34;
  const fontFor = (px) => `600 ${px}px "Jua", "Apple SD Gothic Neo", "Apple Color Emoji", "Segoe UI Emoji", system-ui, sans-serif`;
  const c = document.createElement('canvas');
  c.height = 84;
  let g = c.getContext('2d');
  let useFs = fs;
  if (plain) {
    /* 글자 폭에 맞춰 캔버스를 잡는다. 너무 길면 글자 크기를 줄여 폭을 묶는다 */
    const maxW = wide ? 620 : 470;
    g.font = fontFor(fs);
    let tw = g.measureText(label).width;
    if (tw > maxW) {
      useFs = Math.max(20, Math.floor(fs * maxW / tw));
      g.font = fontFor(useFs);
      tw = g.measureText(label).width;
    }
    c.width = Math.ceil(Math.min(maxW, tw) + 56);
  } else {
    c.width = wide ? 460 : 320;
  }
  g = c.getContext('2d');
  g.clearRect(0, 0, c.width, c.height);
  g.font = fontFor(useFs);
  if (plain) {
    /* 검정 외곽선 없이 은은한 그림자만 남기고 깔끔한 글씨로 표시 */
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    const cx = c.width / 2;
    const cy = c.height / 2 + 2;
    g.save();
    g.shadowColor = 'rgba(8, 14, 28, .35)';
    g.shadowBlur = 4;
    g.shadowOffsetY = 1;
    g.fillStyle = opt.gold ? '#ffe694' : '#ffffff';
    g.fillText(label, cx, cy);
    g.restore();
  } else {
    const w = Math.min(c.width - 12, g.measureText(label).width + 44);
    g.fillStyle = opt.gold ? 'rgba(46,30,4,.74)' : 'rgba(9,16,30,.62)';
    g.beginPath();
    g.roundRect((c.width - w) / 2, 12, w, 56, 26);
    g.fill();
    g.strokeStyle = opt.gold ? 'rgba(255,214,120,.9)' : 'rgba(200,225,255,.35)';
    g.lineWidth = opt.gold ? 2.6 : 2;
    g.stroke();
    g.fillStyle = opt.gold ? '#ffe9a8' : '#eef6ff';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(label, c.width / 2, 41);
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false }));
  const baseH = plain ? 0.52 : (wide ? 0.7 : 0.76);
  sp.userData.aspect = c.width / c.height;
  const baseScaleX = (c.width / c.height) * baseH;
  sp.scale.set(baseScaleX, baseH, 1);
  sp.userData.baseW = baseScaleX;
  sp.userData.baseH = baseH;
  return sp;
}

function refreshAllSitLabels() {
  const isSit = state.outSofa != null || !!window.__concInHall;
  setMyNickLabel();
  others.forEach((a) => {
    if (!a || !a.root) return;
    if (a.label) {
      a.root.remove(a.label);
      try { a.label.material.map.dispose(); a.label.material.dispose(); } catch (e) {}
    }
    a.label = makeLabel(a.gold ? `👑 ${a.nick}` : a.nick, { maxLen: 18, gold: !!a.gold, plain: isSit });
    a.label.position.y = 2.85;
    a.root.add(a.label);
  });
  if (npc && npc.root) {
    if (npc.label) {
      npc.root.remove(npc.label);
      try { npc.label.material.map.dispose(); npc.label.material.dispose(); } catch (e) {}
    }
    npc.label = makeNpcLabel(NPC_NAME, { plain: isSit });
    npc.label.position.y = 3.05;
    npc.label.visible = true;             // 썰매 동승(비행) 중에도 이름표를 보여 준다 (2026-12-17 윤승 님)
    npc.root.add(npc.label);
  }
}

function ensureAvatar(id, nick, style) {
  if (id === myId) return null;
  let a = others.get(id);
  const effectiveNick = anonMaskNick(id, nick);
  const effectiveStyle = anonLocked ? ANON_MOUSE_STYLE : style;
  const key = styleKey(effectiveStyle);
  const isSit = state.outSofa != null || !!window.__concInHall;
  if (a) {
    a.last = performance.now();
    if (effectiveNick && effectiveNick !== a.nick) {
      a.nick = effectiveNick;
      a.root.remove(a.label);
      a.label = makeLabel(a.gold ? `👑 ${effectiveNick}` : effectiveNick, { maxLen: 18, gold: !!a.gold, plain: isSit });
      a.label.position.y = 2.85;
      a.root.add(a.label);
    }
    if (key !== a.styleKey) {
      const nd = buildPet(effectiveStyle);
      nd.root.position.copy(a.root.position);
      nd.root.rotation.copy(a.root.rotation);
      scene.add(nd.root);
      scene.remove(a.root);
      a.root = nd.root;
      a.deer = nd;
      a.styleKey = key;
      a.style = effectiveStyle;
      if (LIGHT.on) { try { setPetLightstick(a.deer, true); lightstickSetIdx(a.deer, LIGHT.idx); } catch (e) {} }
      try {
        const bday = !!(BDAY.on || (IS_ADMIN && BDAY.preview));
        const conc = !!(CONC.on || (IS_ADMIN && CONC.preview));
        const pop = !!(POP.on || (IS_ADMIN && POP.preview));
        applyPartyLook(a.deer, { mask: anonLocked || pop, cone: bday && !ALL_SANTA_DEFAULT });
        applyAllWhite(a.deer, conc);
        applyAllSanta(a.deer);
      } catch (e) {}
      a.label = makeLabel(a.gold ? `👑 ${a.nick}` : a.nick, { maxLen: 18, gold: !!a.gold, plain: isSit });
      a.label.position.y = 2.85;
      a.root.add(a.label);
    }
    return a;
  }
  const d = buildPet(effectiveStyle);
  const root = d.root;
  root.position.set(
    (Math.random() - 0.5) * 4,
    groundHeight(0, 4) + 0.01,
    4 + (Math.random() - 0.5) * 4
  );
  root.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  scene.add(root);
  const label = makeLabel(effectiveNick, { plain: isSit });
  label.position.y = 2.85;
  root.add(label);
  a = {
    id, nick: effectiveNick || '밤비즈', style: effectiveStyle, styleKey: key,
    root, deer: d, label,
    target: root.position.clone(),
    yaw: 0, act: 'idle', last: performance.now(),
    moving: false, speed: 0,
  };
  others.set(id, a);
  /* 팬콘 모드 중에 들어온 밤비도 응원봉을 들고 있다 */
  if (LIGHT.on) { try { setPetLightstick(d, true); lightstickSetIdx(d, LIGHT.idx); } catch (e) {} }
  const bday = !!(BDAY.on || (IS_ADMIN && BDAY.preview));
  const pop = !!(POP.on || (IS_ADMIN && POP.preview));
  try { applyPartyLook(d, { mask: anonLocked || pop, cone: bday && !ALL_SANTA_DEFAULT }); } catch (e) {}
  try { applyAllSanta(d); } catch (e) {}
  paintOnline();
  return a;
}

function removeAvatar(id) {
  const a = others.get(id);
  if (!a) return;
  scene.remove(a.root);
  others.delete(id);
  rudReleasePeer(id);          // 🦌 떠난 밤비의 썰매 자리는 비운다
  paintOnline();
}

function clearOthers() {
  others.forEach((a) => scene.remove(a.root));
  others.clear();
  for (const i in rudSeats) { rudSeats[i][1] = null; rudSeats[i][2] = null; }
  paintOnline();
}

function handlePos(p) {
  if (p && p.id != null) deadIds.delete(p.id);
  if (typeof p.x !== 'number' || typeof p.z !== 'number') return;
  /* 2026-12-23 pm7 — 닉네임·스타일이 빠진 경량 pos 패킷이 와도 아바타가 깨지지 않게
     직전 아바타/로스터 값을 그대로 쓰고, 정말 처음 보는 밤비일 때만 기본값으로 채운다. */
  const prev = others.get(p.id);
  const ros = roster.get(p.id);
  const style = p.style ? normalizeStyle(p.style)
    : (prev && prev.style) || (ros && ros.style) || normalizeStyle(p.style);
  const nick = p.nick || (ros && ros.nick) || (prev && prev.nick) || '밤비즈';
  const a = ensureAvatar(p.id, nick, style);
  if (!a) return;
  a.last = performance.now();
  a.target.set(
    p.x,
    typeof p.y === 'number' ? (p.y - (p.skate ? (Number(p.jy) || 0) : 0)) : groundHeight(p.x, p.z),
    p.z
  );
  /* ⛸️ 스케이트를 타는 중이면 이 화면에도 날·반짝이는 피겨복을 입힌다 */
  applyAvatarSkate(a, !!p.skate && !p.inCabin);
  const nextCabin = !!p.inCabin || a.target.y > 50;
  if (a.inCabin !== nextCabin || a.root.position.distanceTo(a.target) > 25) {
    a.root.position.copy(a.target);
  }
  a.inCabin = nextCabin;
  a.targetYaw = typeof p.yaw === 'number' ? p.yaw : a.yaw;
  a.act = p.act || 'idle';
  /* 🦌 루돌프 썰매 비행 — 썰매 번호·자리·비행 경과초를 받아 이 화면의 썰매도 함께 날린다 */
  if (p.rud && typeof p.rud.i === 'number') {
    const ri = p.rud.i | 0;
    const rs = (world.sleds || [])[ri];
    if (rs) {
      const rf = rudFlightFor(ri);
      const rt = Number(p.rud.t) || 0;
      if (!rf.active) { rf.active = true; rf.t = rt; rf.netT = rt; }
      else if (Math.abs(rt - rf.t) > 2.5) rf.t = rt;
      rf.netT = rt;
      rf.netAt = performance.now();
      rs.riding = true;
      a.rud = { i: ri, s: p.rud.s === 2 ? 2 : 1 };
      if (!rudSeats[ri]) rudSeats[ri] = { 1: null, 2: null };
      /* 그 밤비가 잡고 있던 다른 자리는 비운다 */
      for (const k of [1, 2]) if (rudSeats[ri][k] === p.id && k !== a.rud.s) rudSeats[ri][k] = null;
      rudSeats[ri][a.rud.s] = p.id;
    }
  } else if (a.rud) {
    const ri = a.rud.i;
    if (rudSeats[ri]) {
      for (const k of [1, 2]) if (rudSeats[ri][k] === p.id) rudSeats[ri][k] = null;
    }
    a.rud = null;
  }
  a.roastT = typeof p.roastT === 'number' ? p.roastT : 0;
  if (p.disco) {
    a.discoUntil = Math.max(a.discoUntil || 0, Date.now() + 2500);
    a.root.visible = true;
  }
  if (p.dancing && a.danceT == null) a.danceT = 0;
  applyAvatarCrown(a, !!p.gold);
  /* 🍿 팝콘 — 상대 화면에서도 손에 들려 보이게 */
  a.pop = !!p.pop;
  try { if (a.deer) setPetPopcorn(a.deer, a.pop); } catch (e) {}
  try {
    if (a.deer && a.deer.lightstick && a.deer.lightstick.visible) placeLightstick(a.deer, a.pop ? 'L' : 'R');
  } catch (e) {}
  const bday = !!(BDAY.on || (IS_ADMIN && BDAY.preview));
  try { if (a.deer) applyPartyLook(a.deer, { mask: anonLocked || a.pop, cone: bday && !ALL_SANTA_DEFAULT }); } catch (e) {}
}

/* 🎅 산타 한음 모자 (12/24~25 크리스마스 모드) */
function setSantaHat(pet, on) {
  if (!pet || !pet.head) return;
  if (!pet._santaHat || pet._santaHat.parent !== pet.head) {
    const sg = new THREE.Group();
    const redMat = new THREE.MeshStandardMaterial({ color: 0xc9182b, roughness: 0.55 });
    const whiteMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 });
    const trim = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.07, 8, 20), whiteMat);
    trim.rotation.x = Math.PI / 2;
    trim.position.y = 0.02;
    sg.add(trim);
    const cone = new THREE.Mesh(new THREE.ConeGeometry(0.31, 0.62, 16), redMat);
    cone.position.set(0, 0.31, -0.02);
    cone.rotation.x = -0.18;
    sg.add(cone);
    const pom = new THREE.Mesh(new THREE.SphereGeometry(0.085, 10, 10), whiteMat);
    pom.position.set(0, 0.60, -0.08);
    sg.add(pom);
    sg.position.set(0, 0.42, 0.02);
    pet._santaHat = sg;
    pet.head.add(sg);
  }
  pet._santaHat.visible = !!on;
  if (pet.hatGroup) {
    if (on) {
      if (pet._santaPrevHatVis == null) pet._santaPrevHatVis = pet.hatGroup.visible;
      pet.hatGroup.visible = false;
    } else if (pet._santaPrevHatVis != null) {
      pet.hatGroup.visible = pet._santaPrevHatVis;
    }
  }
}

/* 🎅 2026-12-23 윤승 님 — "산타모자랑 산타망토로 바꿔주라 입장인원 다"
   입장하는 모든 밤비 캐릭터(본인 deer · 다른 방문자 others · 새로 들어오는 방문자 · 콘서트장 밤비즈)에게
   산타모자(기존 setSantaHat 재사용) + 빨간 산타망토를 기본으로 입힌다.
   ALL_SANTA_DEFAULT = false 로 바꾸면 원래 모자·복장으로 돌아간다.
   · 2026-12-23 윤승 님 — "망또는 360도 다 덮어줘": 망토 각도 292° → 360° 완전 닫힌 풀 케이프(판초).
   · 2026-12-23 윤승 님 — "스케이트모드에서는 망또안보이게": 스케이트 중에는 망토만 숨기고 모자는 유지. */
const ALL_SANTA_DEFAULT = true;
/* 이 캐릭터가 지금 스케이트 모드인지 (본인 SKATE · NPC npcSkate · 다른 방문자 a.skate.on) */
function petIsSkating(pet) {
  if (!pet) return false;
  try {
    if (pet === deer) return !!(typeof skateActive === 'function' && skateActive());
    if (pet === npc.deer) return !!(typeof npcSkate !== 'undefined' && npcSkate.on);
    for (const a of others.values()) {
      if (a && a.deer === pet) return !!(a.skate && a.skate.on && !a.inCabin);
    }
  } catch (e) {}
  return false;
}
function setSantaCape(pet, on) {
  if (!pet || !pet.rig) return;
  if (!pet._santaCape || pet._santaCape.parent !== pet.rig) {
    const red = new THREE.MeshStandardMaterial({ color: 0xc9182b, roughness: 0.74, metalness: 0.02, side: THREE.DoubleSide });
    const redDark = new THREE.MeshStandardMaterial({ color: 0xb01525, roughness: 0.78, metalness: 0.02, side: THREE.DoubleSide });
    const fur = new THREE.MeshStandardMaterial({ color: 0xfdf6e7, roughness: 0.95 });
    const gold = new THREE.MeshStandardMaterial({ color: 0xf3c64e, roughness: 0.35, metalness: 0.5 });
    const g = new THREE.Group();
    /* 2026-12-23 윤승 님 — "망또는 360도 다 덮어줘": 292°(5.1rad) → 360°(2π) 완전 닫힌 풀 케이프 */
    const arcLen = Math.PI * 2, arcStart = 0;
    const cape = new THREE.Mesh(new THREE.CylinderGeometry(0.31, 0.62, 0.66, 28, 1, true, arcStart, arcLen), red);
    cape.position.set(0, 0.69, 0);
    g.add(cape);
    /* 망토 아랫단 흰 털 트리밍 */
    const hem = new THREE.Mesh(new THREE.CylinderGeometry(0.585, 0.645, 0.13, 28, 1, true, arcStart, arcLen), fur);
    hem.position.set(0, 0.42, 0);
    g.add(hem);
    /* 망토 안감 느낌의 안쪽 어두운 겹 */
    const lining = new THREE.Mesh(new THREE.CylinderGeometry(0.30, 0.60, 0.62, 28, 1, true, arcStart, arcLen), redDark);
    lining.position.set(0, 0.69, 0);
    lining.scale.set(0.985, 1, 0.985);
    g.add(lining);
    /* 목 둘레 흰 털 칼라 */
    const collar = new THREE.Mesh(new THREE.TorusGeometry(0.305, 0.062, 9, 24), fur);
    collar.rotation.x = Math.PI / 2;
    collar.position.set(0, 1.015, 0);
    g.add(collar);
    /* 앞쪽 리본·금 단추 포인트 */
    for (const sx of [-1, 1]) {
      const bow = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 8), fur);
      bow.scale.set(1.25, 0.72, 0.55);
      bow.position.set(sx * 0.085, 0.90, 0.455);
      g.add(bow);
    }
    const knot = new THREE.Mesh(new THREE.SphereGeometry(0.034, 10, 8), gold);
    knot.position.set(0, 0.90, 0.475);
    g.add(knot);
    /* 망토 고정끈(앞 양쪽) */
    for (const sx of [-1, 1]) {
      const tie = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.20, 6), fur);
      tie.position.set(sx * 0.215, 0.985, 0.33);
      tie.rotation.z = sx * 0.45;
      tie.rotation.x = -0.28;
      g.add(tie);
    }
    pet._santaCape = g;
    pet.rig.add(g);
  }
  pet._santaCape.visible = !!on;
}
function applyAllSanta(pet) {
  if (!ALL_SANTA_DEFAULT || !pet) return;
  try { setSantaHat(pet, true); } catch (e) {}
  /* 2026-12-23 윤승 님 — "스케이트모드에서는 망또안보이게": 스케이트 중에는 산타망토만 숨김(모자 유지) */
  try { setSantaCape(pet, !petIsSkating(pet)); } catch (e) {}
}
/* 지금 상태에 맞게 산타망토 보임/숨김만 다시 맞춘다 — 스케이트를 켜고 끌 때 */
function syncSantaCapeFor(pet) {
  if (!pet) return;
  if (pet._santaCape) pet._santaCape.visible = ALL_SANTA_DEFAULT && !petIsSkating(pet);
}

/* 다른 밤비의 👑 표식 — 황금 버프가 켜지거나 꺼질 때 이름표 + 3D 생일 왕관을 맞춘다 */
function setPetBirthdayCrown(pet, on) {
  if (!pet || !pet.root) return;
  const host = pet.head || pet.root;
  if (!pet.bdayCrown) {
    const cg = new THREE.Group();
    const goldMat = new THREE.MeshStandardMaterial({
      color: 0xffd35c, emissive: 0x6b4500, emissiveIntensity: 0.35,
      metalness: 0.65, roughness: 0.28,
    });
    const gemMat = new THREE.MeshStandardMaterial({
      color: 0xd69eff, emissive: 0x9945ff, emissiveIntensity: 0.55,
      roughness: 0.2,
    });
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.21, 0.14, 16, 1, true), goldMat);
    band.material.side = THREE.DoubleSide;
    cg.add(band);
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2;
      const sx = Math.sin(a) * 0.21;
      const sz = Math.cos(a) * 0.21;
      const sp = new THREE.Mesh(new THREE.ConeGeometry(0.065, 0.19, 6), goldMat);
      sp.position.set(sx, 0.14, sz);
      cg.add(sp);
      const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.042, 0), gemMat);
      gem.position.set(sx, 0.25, sz);
      cg.add(gem);
    }
    cg.position.set(0, pet.head ? 0.52 : 1.72, 0);
    host.add(cg);
    pet.bdayCrown = cg;
  }
  pet.bdayCrown.visible = !!on;
}
function applyAvatarCrown(a, gold) {
  if (!a || !a.root) return;
  try { setPetBirthdayCrown(a.deer, !!(gold && BDAY.applied)); } catch (e) {}
  if (!!a.gold === !!gold) return;
  a.gold = !!gold;
  if (!a.label) return;
  a.root.remove(a.label);
  try { a.label.material.map.dispose(); a.label.material.dispose(); } catch (e) {}
  a.label = makeLabel(gold ? `👑 ${a.nick}` : a.nick, { maxLen: 18, gold });
  a.label.position.y = 2.85;
  a.root.add(a.label);
}

/* 오래된 아바타 정리 — 12초 이상 신호가 없거나(살아있으면 0.13초마다 전송), 같은 닉네임 유령이 4초 이상 멈춰 있으면 즉시 퇴장 */
setInterval(() => {
  const now = performance.now();
  let changed = false;
  for (const [id, a] of others) {
    /* 2026-12-23 pm7 — keepalive(8초) 사이에 같은 닉네임 아바타가 사라지지 않도록 4초 → 10초 */
    const limit = (a.nick && a.nick === myNick) ? 10000 : 12000;
    if (now - (a.last || 0) > limit) {
      deadIds.add(id);
      roster.delete(id);
      removeAvatar(id);
      changed = true;
    }
  }
  if (changed) paintOnline();
}, 2500);

/* ------------------------------------------------------------------ 상황 버튼 */
function hideContext(id) {
  if (!id) return;
  id.classList.remove('show');
  /* 캐시된 '지금 보임' 상태도 지운다 — 전광판을 닫은 뒤 📺 전광판 보기 버튼이
     다시 뜨지 않던 문제(2026-12-10). 조건이 맞으면 다음 프레임에 곧바로 다시 보인다. */
  if (id._lastShow !== undefined) id._lastShow = false;
}
function hideContexts() {
  [ctxFire, ctxSled, ctxRudolph, ctxSign, ctxMusic, ctxTiktok, ctxGift].forEach((el) => el && el.classList.remove('show'));
  if (ctxRudolph) ctxRudolph._lastShow = false;
  if (ctxGift) { ctxGift._shown = false; ctxGift._lastIdx = -1; }
}

/* -------------------------------------------------- 정각 선물찾기 '찾았다!' 말풍선
   오른쪽 버튼 줄에서 빼서, 가까운 선물상자 머리 위 1.35m 지점을 카메라로 화면 좌표에 투영해
   매 프레임 따라다니는 말풍선(position:fixed)으로 띄운다.
   상자가 카메라 뒤 · 화면 밖 · 4.2m 밖 · 이미 1개 수집 · 선착 1명 마감이면 숨긴다. */
const giftBubbleV = new THREE.Vector3();
function hideGiftBubble() {
  if (!ctxGift) return;
  if (ctxGift._shown || ctxGift._lastIdx !== -1) {
    ctxGift.classList.remove('show');
    ctxGift._shown = false;
    ctxGift._lastIdx = -1;
  }
}
function updateGiftBubble() {
  const btn = ctxGift;
  if (!btn) return;
  const free = !state.riding && !roast.active;
  const box = (GIFT_EVENT && state.started && free && !state.inCabin && !state.intro)
    ? nearestGiftBox(GIFT_NEAR) : null;
  if (!box || !box.group) { hideGiftBubble(); return; }
  const p = box.group.position;
  giftBubbleV.set(p.x, p.y + 1.35, p.z).project(camera);
  const sx = (giftBubbleV.x * 0.5 + 0.5) * window.innerWidth;
  const sy = (-giftBubbleV.y * 0.5 + 0.5) * window.innerHeight;
  const behind = Math.abs(giftBubbleV.z) > 1;   // 카메라 뒤쪽 · 클립 평면 밖
  if (behind || sx < -40 || sx > window.innerWidth + 40 || sy < 0 || sy > window.innerHeight + 80) {
    hideGiftBubble();
    return;
  }
  btn.style.left = sx.toFixed(1) + 'px';
  btn.style.top = sy.toFixed(1) + 'px';
  if (!btn._shown || btn._lastIdx !== box.idx) {
    btn._lastIdx = box.idx;
    btn._shown = true;
    btn.classList.remove('show');
    void btn.offsetWidth;
    btn.classList.add('show');
  }
}

function contextAction() {
  if (state.riding) { exitAnyRide(); return; }
  if (roast.active) { if (roast.ready) eatMarshmallow(); else finishRoast(false); return; }
  if (dist2(player.pos, nearestFirePos()) < 7.0) { startRoast(); return; }
  if (rudMountTarget()) { mountRudolph(); return; }
  if (nearestSled(4.2)) { startSled(); return; }
  if (dist2(player.pos, world.interactives.sign.pos) < 4.2) { openList('all'); return; }
  if (dist2(player.pos, world.gramophone.pos) < 3.4) { onGramophoneTap(); return; }
}

/* 피아노 오르골은 updateContextUI() 밖(모듈 범위)에 있어야 한다 —
   일어나기 버튼·조이스틱 자동 기상·오두막 나가기 어디서든 똑같이 꺼진다. */
let _pianoBannerTimer = null;
let _pianoActivePlayer = null;
function startPianoRoomEffect(nick) {
  if (!state.inCabin) return;
  _pianoActivePlayer = nick || '밤비즈';
  if (state._pianoWasPlaying == null) state._pianoWasPlaying = !!(musicOn || (audio && !audio.paused));
  if (audio && !audio.paused) audio.pause();
  if (typeof startHgOrgel === 'function') startHgOrgel();
  const ab = document.getElementById('admin-banner');
  if (ab) {
    clearTimeout(adminBannerTimer);
    clearTimeout(_pianoBannerTimer);
    ab.textContent = `🎹 ${_pianoActivePlayer}님이 피아노를 치고 있어요 🎶`;
    ab.classList.add('on');
  }
}
function stopPianoRoomEffect() {
  _pianoActivePlayer = null;
  state._pianoMine = false;
  try {
    /* 오르골 타이머뿐 아니라 이미 울리고 있는 음(오실레이터·게인)까지 바로 끊는다 */
    if (typeof stopHgOrgel === 'function') stopHgOrgel(true);
    else if (hgOrgelTimer) { clearInterval(hgOrgelTimer); hgOrgelTimer = null; }
    /* 앉기 전에 음악이 켜져 있었을 때만 되살린다 (꺼 둔 사람의 BGM을 켜지 않는다) */
    const shouldResume = !!state._pianoWasPlaying;
    state._pianoWasPlaying = null;
    if (shouldResume && typeof setMusic === 'function' && audio && audio.paused) setMusic(true, true);
  } catch (err) {}
  const ab = document.getElementById('admin-banner');
  if (ab && ab.textContent && ab.textContent.includes('피아노를 치고 있어요')) {
    ab.classList.remove('on');
    ab.textContent = '';
  }
  clearTimeout(_pianoBannerTimer);
  _pianoBannerTimer = null;
}

/* ---------------------------------------------- 한음이 머리색 취향 투표판 */
const VOTE_LS = 'haneum_hair_vote_v1';
const VOTE_KEYS = ['blonde', 'silver', 'brown', 'black', 'pink'];
const VOTE_LABEL = { blonde: '금발', silver: '은발', brown: '갈발', black: '흑발', pink: '핑크' };
const VOTE_COLOR = { blonde: '#f2c85a', silver: '#cfd8ea', brown: '#8a5a34', black: '#2b2530', pink: '#ff8fc0' };
/* 투표 시트에서 함께 보여 줄 대표 사진 5종 — 본섭 전체 공개 */
const VOTE_PHOTO = {
  blonde: './assets/solo_006.jpg',
  silver: './assets/vote_silver.jpg',
  brown: './assets/vote_brown.jpg',
  black: './assets/top_12.jpg',
  pink: './assets/vote_pink.jpg',
};
let voteServerMap = {};      // 서버에 남아 있는 투표 (ownerId -> key)
let voteCounts = {};         // key -> 득표수
let voteMine = null;         // 내가 고른 key
let voteSheetEl = null;
let voteLoading = false;
const myVoteOwnerId = () => myOwnerId || myId || 'me';
const voteRowId = () => 'vote_' + myVoteOwnerId();

function readVoteLocal() {
  try {
    const j = JSON.parse(localStorage.getItem(VOTE_LS) || '{}');
    return j && typeof j === 'object' ? j : {};
  } catch (e) { return {}; }
}
function writeVoteLocal(map) {
  try { localStorage.setItem(VOTE_LS, JSON.stringify(map)); } catch (e) {}
}
function applyVotes() {
  const local = readVoteLocal();
  const merged = { ...voteServerMap };
  for (const [k, v] of Object.entries(local)) if (VOTE_KEYS.includes(v)) merged[k] = v;
  const counts = {};
  for (const k of VOTE_KEYS) counts[k] = 0;
  for (const v of Object.values(merged)) if (counts[v] != null) counts[v] += 1;
  voteCounts = counts;
  voteMine = merged[myVoteOwnerId()] || null;
  if (world.voteBoard) world.voteBoard.render(counts);
  if (voteSheetEl && voteSheetEl.style.display !== 'none') paintVoteSheet();
}
async function loadVotesRemote() {
  if (voteLoading) return false;
  voteLoading = true;
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${SNOW_TABLE}?id=like.vote_%25&select=id,species,owner_id,created_at&order=created_at.asc&limit=3000`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (!res.ok) throw new Error('status ' + res.status);
    const rows = await res.json();
    if (!Array.isArray(rows)) throw new Error('bad payload');
    const map = {};
    for (const r of rows) {
      if (!r || !VOTE_KEYS.includes(r.species)) continue;
      map[(r.owner_id || r.id || '').replace(/^vote_/, '')] = r.species;
    }
    voteServerMap = map;
    applyVotes();
    voteLoading = false;
    return true;
  } catch (err) {
    voteLoading = false;
    applyVotes();
    return false;
  }
}
async function castHairVote(key) {
  if (!VOTE_KEYS.includes(key)) return;
  const owner = myVoteOwnerId();
  const local = readVoteLocal();
  local[owner] = key;
  writeVoteLocal(local);
  voteServerMap[owner] = key;
  applyVotes();
  broadcast('vote_cast', { ownerId: owner, option: key });
  playUiClickSfx();
  try {
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(voteRowId())}`, {
      method: 'DELETE', headers: SB_HEADERS,
    });
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify({
        id: voteRowId(), kind: 'vote', x: 0, z: 0, rot: 0, scarf: 0,
        nickname: String(myNick || '밤비즈').slice(0, 12), species: key,
        owner_id: owner, created_at: new Date().toISOString(),
      }),
      keepalive: true,
    });
  } catch (err) {}
  loadVotesRemote();
}
function buildVoteSheet() {
  const wrap = document.createElement('div');
  wrap.id = 'vote-sheet';
  wrap.style.cssText = 'position:fixed;inset:0;z-index:60;display:none;align-items:center;justify-content:center;background:rgba(8,12,24,.62);backdrop-filter:blur(3px);font-family:"Jua","Apple SD Gothic Neo","Malgun Gothic",sans-serif;';
  const panel = document.createElement('div');
  panel.style.cssText = 'width:min(420px,92vw);max-height:86vh;overflow:auto;background:linear-gradient(180deg,#2b1c12,#3c2618);border:2px solid rgba(255,210,150,.45);border-radius:20px;padding:18px 18px 14px;color:#ffe9c2;box-shadow:0 18px 50px rgba(0,0,0,.55);';
  panel.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">'
    + '<b style="font-size:19px;">🗳️ 한음이 머리색 취향 투표</b>'
    + '<button id="vote-close" style="background:none;border:none;color:#ffdca8;font-size:20px;cursor:pointer;">✕</button></div>'
    + '<div style="font-size:12.5px;line-height:1.5;opacity:.85;margin-bottom:12px;">마음에 드는 머리색에 스티커 1개! 한 사람당 한 표 · 다시 누르면 바뀌어요 🌟</div>'
    + '<div id="vote-opts" style="display:flex;flex-direction:column;gap:8px;"></div>'
    + '<div id="vote-foot" style="margin-top:12px;font-size:12px;opacity:.75;text-align:center;"></div>';
  wrap.appendChild(panel);
  document.body.appendChild(wrap);
  wrap.addEventListener('click', (e) => { if (e.target === wrap) closeVoteSheet(); });
  panel.querySelector('#vote-close').addEventListener('click', closeVoteSheet);
  return wrap;
}
/* ---------------------------------------------- 투표 사진 크게 보기 (관리자 전용)
   시트의 사진 썸네일을 누르면 이 라이트박스가 뜬다. 시트(#vote-sheet)보다 위에 뜨고,
   바깥(배경)·✕·Esc 로 닫는다. 썸네일 클릭은 stopPropagation 으로 투표를 건드리지 않는다. */
let votePhotoEl = null;
let votePhotoKey = null;
function buildVotePhoto() {
  const wrap = document.createElement('div');
  wrap.id = 'vote-photo';
  wrap.style.cssText = 'position:fixed;inset:0;z-index:80;display:none;flex-direction:column;align-items:center;justify-content:center;gap:12px;background:rgba(4,7,14,.88);backdrop-filter:blur(4px);font-family:"Jua","Apple SD Gothic Neo","Malgun Gothic",sans-serif;';
  const img = document.createElement('img');
  img.alt = '';
  img.style.cssText = 'max-width:92vw;max-height:80vh;border:3px solid rgba(255,220,170,.55);border-radius:16px;box-shadow:0 20px 60px rgba(0,0,0,.6);background:#1a1208;';
  /* 설명문(캡션)은 두지 않는다 — 사진만 깔끔하게 */
  const close = document.createElement('button');
  close.type = 'button';
  close.textContent = '✕';
  close.setAttribute('aria-label', '사진 닫기');
  close.style.cssText = 'position:absolute;top:14px;right:16px;width:42px;height:42px;border-radius:50%;border:2px solid rgba(255,220,170,.5);background:rgba(30,20,12,.8);color:#ffe9c2;font-size:20px;cursor:pointer;';
  wrap.appendChild(img);
  wrap.appendChild(close);
  document.body.appendChild(wrap);
  wrap.addEventListener('click', (e) => { if (e.target === wrap) closeVotePhoto(); });
  close.addEventListener('click', (e) => { e.stopPropagation(); closeVotePhoto(); });
  return wrap;
}
function openVotePhoto(key) {
  if (!VOTE_PHOTO[key]) return;
  if (!votePhotoEl) votePhotoEl = buildVotePhoto();
  const img = votePhotoEl.querySelector('img');
  if (img) img.src = VOTE_PHOTO[key];
  votePhotoEl.style.display = 'flex';
  if (!votePhotoKey) {
    votePhotoKey = (e) => { if (e.key === 'Escape') closeVotePhoto(); };
    document.addEventListener('keydown', votePhotoKey);
  }
}
function closeVotePhoto() {
  if (votePhotoEl) votePhotoEl.style.display = 'none';
  if (votePhotoKey) { document.removeEventListener('keydown', votePhotoKey); votePhotoKey = null; }
}

function paintVoteSheet() {
  if (!voteSheetEl) return;
  const box = voteSheetEl.querySelector('#vote-opts');
  if (!box) return;
  const total = VOTE_KEYS.reduce((a, k) => a + (voteCounts[k] || 0), 0);
  box.innerHTML = '';
  for (const key of VOTE_KEYS) {
    const n = voteCounts[key] || 0;
    const pct = total ? Math.round((n / total) * 100) : 0;
    const picked = voteMine === key;
    /* 사진 썸네일을 나란히 두려면 행이 버튼이면 안 된다(버튼 안에 버튼 금지) —
       사진이 있는 행은 div 로 만들고, 사진이 없을 때만 button 한 덩어리로 둔다. */
    const withPhoto = !!VOTE_PHOTO[key];
    const row = document.createElement(withPhoto ? 'div' : 'button');
    if (row.tagName === 'BUTTON') row.type = 'button';
    else { row.setAttribute('role', 'button'); row.tabIndex = 0; }
    row.style.cssText = 'display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:14px;cursor:pointer;box-sizing:border-box;'
      + (withPhoto ? 'flex:1 1 auto;min-width:0;' : 'width:100%;')
      + `border:2px solid ${picked ? '#ffd98a' : 'rgba(255,220,170,.25)'};`
      + `background:${picked ? 'rgba(255,217,138,.18)' : 'rgba(255,255,255,.06)'};color:#ffe9c2;font-size:15px;text-align:left;`;
    row.innerHTML = `<span style="width:22px;height:22px;border-radius:50%;background:${VOTE_COLOR[key]};border:2px solid #2b1c12;flex:0 0 auto;"></span>`
      + `<b style="flex:0 0 44px;">${VOTE_LABEL[key]}</b>`
      + `<span style="flex:1;height:9px;border-radius:6px;background:rgba(255,255,255,.12);overflow:hidden;">`
      + `<i style="display:block;height:100%;width:${pct}%;background:${VOTE_COLOR[key]};"></i></span>`
      + `<span style="flex:0 0 auto;font-size:13px;opacity:.9;">${n}표 <span style="opacity:.8;">(${pct}%)</span></span>`
      + (picked ? '<span style="flex:0 0 auto;">🌟</span>' : '');
    row.addEventListener('click', () => castHairVote(key));
    if (row.tagName !== 'BUTTON') {
      row.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); castHairVote(key); }
      });
    }
    if (!withPhoto) { box.appendChild(row); continue; }
    /* 행 오른쪽에 사진 썸네일 — 누르면 투표 대신 큰 사진이 뜬다 */
    const thumb = document.createElement('button');
    thumb.type = 'button';
    thumb.title = `${VOTE_LABEL[key]} 사진 크게 보기`;
    thumb.setAttribute('aria-label', `${VOTE_LABEL[key]} 사진 크게 보기`);
    thumb.style.cssText = 'flex:0 0 auto;align-self:center;position:relative;width:36px;height:46px;padding:0;border-radius:9px;overflow:hidden;cursor:zoom-in;border:2px solid rgba(255,220,170,.5);background:#1a1208;';
    thumb.innerHTML = `<img src="${VOTE_PHOTO[key]}" alt="" loading="lazy" style="width:100%;height:100%;object-fit:cover;display:block;">`
      + '<span style="position:absolute;right:1px;bottom:1px;font-size:11px;line-height:1;background:rgba(12,8,4,.72);border-radius:5px;padding:1px 2px;">🔍</span>';
    thumb.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); openVotePhoto(key); });
    const line = document.createElement('div');
    line.style.cssText = 'display:flex;align-items:stretch;gap:8px;';
    line.appendChild(row);
    line.appendChild(thumb);
    box.appendChild(line);
  }
  const foot = voteSheetEl.querySelector('#vote-foot');
  if (foot) foot.textContent = total ? `지금까지 ${total}명이 투표했어요` : '아직 아무도 투표하지 않았어요 — 첫 스티커를 붙여 보세요!';
}
function openVoteSheet() {
  if (world.loadVotePhotos) { try { world.loadVotePhotos(); } catch (_) {} }
  if (!voteSheetEl) voteSheetEl = buildVoteSheet();
  voteSheetEl.style.display = 'flex';
  paintVoteSheet();
  loadVotesRemote();
}
function closeVoteSheet() {
  closeVotePhoto();
  if (voteSheetEl) voteSheetEl.style.display = 'none';
}

/* ---------------------------------------------- 한음이 최애곡 투표판 (관리자 전용, 1인당 1회) */
const SONG_VOTE_LS = 'haneum_song_vote_v1';
const SONG_VOTE_OPTS = [
  { key: 'daydream', label: 'Daydream', color: '#f4b8ff', clip: './assets/song_vote/daydream.mp3' },
  { key: 'kingdom', label: 'Kingdom Come', color: '#d4a8ff', clip: './assets/song_vote/kingdom.mp3' },
  { key: 'midsummer', label: 'MidsummerNight', color: '#9ff0d3', clip: './assets/song_vote/midsummer.mp3' },
  { key: 'after_dream', label: 'After the dream', color: '#8ee6ff', clip: './assets/song_vote/after_dream.mp3' },
  { key: 'omnibus', label: 'Omnibus', color: '#ffd36e', clip: './assets/song_vote/omnibus.mp3' },
  { key: 'shine', label: 'SHINE', color: '#ff9fd0', clip: './assets/song_vote/shine.mp3?v=2' },
  { key: 'star', label: '별자리', color: '#9ec2ff', clip: './assets/song_vote/star.mp3' },
  { key: 'imperfect', label: 'Imperfect', color: '#b7f5a3', clip: './assets/song_vote/imperfect.mp3' },
  { key: 'other', label: '기타 (주관식)', color: '#d8d4c8', clip: '' },
];
const SONG_VOTE_KEYS = SONG_VOTE_OPTS.map((o) => o.key);
const SONG_VOTE_MAP = Object.fromEntries(SONG_VOTE_OPTS.map((o) => [o.key, o]));
let songVoteServerMap = {};      // ownerId -> { key, text }
let songVoteCounts = {};
let songVoteCustomList = [];     // 주관식 응답 목록
let songVoteMine = null;         // { key, text } | null
let songVoteSheetEl = null;
let songVoteLoading = false;
const songVoteRowId = () => 'songvote_' + myVoteOwnerId();

/* 10초 이내 하이라이트 미리듣기 오디오 + 재생바 상태 */
let songPreviewAudio = null;
let songPreviewKey = null;
let songPreviewWasBgm = false;
let songPreviewRaf = 0;

function stopSongPreview(restoreBgm = true) {
  if (songPreviewRaf) { cancelAnimationFrame(songPreviewRaf); songPreviewRaf = 0; }
  if (songPreviewAudio) {
    try { songPreviewAudio.pause(); songPreviewAudio.currentTime = 0; } catch (_) {}
  }
  const hadKey = songPreviewKey;
  songPreviewKey = null;
  if (restoreBgm && songPreviewWasBgm) {
    songPreviewWasBgm = false;
    if (musicOn && audio && !CONC.inHall && !haneumSiActive && !bgmMustYield() && !stageIsDesignatedSource()) audio.play().catch(() => {});
  }
  if (hadKey && songVoteSheetEl && songVoteSheetEl.style.display !== 'none') updateSongPreviewBars();
}
function ensureSongPreviewAudio() {
  if (songPreviewAudio) return songPreviewAudio;
  const a = new Audio();
  a.preload = 'auto';
  a.volume = 0.85;
  a.addEventListener('ended', () => stopSongPreview(true));
  a.addEventListener('error', () => {
    toast('하이라이트 음원을 불러오지 못했어요', 2000);
    stopSongPreview(true);
  });
  songPreviewAudio = a;
  return a;
}
function updateSongPreviewBars() {
  if (!songVoteSheetEl) return;
  const curKey = songPreviewKey;
  const a = songPreviewAudio;
  const playing = !!(curKey && a && !a.paused && !a.ended);
  const dur = (a && isFinite(a.duration) && a.duration > 0) ? Math.min(10, a.duration) : 9;
  const ct = (a && isFinite(a.currentTime)) ? Math.min(dur, a.currentTime) : 0;
  const pct = dur > 0 ? Math.min(100, (ct / dur) * 100) : 0;
  songVoteSheetEl.querySelectorAll('[data-sv-play]').forEach((btn) => {
    const k = btn.dataset.svPlay;
    btn.textContent = (playing && curKey === k) ? '⏸' : '▶';
  });
  songVoteSheetEl.querySelectorAll('[data-sv-bar-fill]').forEach((el) => {
    const k = el.dataset.svBarFill;
    el.style.width = (curKey === k ? pct : 0) + '%';
  });
  songVoteSheetEl.querySelectorAll('[data-sv-time]').forEach((el) => {
    const k = el.dataset.svTime;
    const sec = curKey === k ? Math.floor(ct) : 0;
    const tot = Math.round(dur);
    el.textContent = (curKey === k) ? `0:0${sec} / 0:0${tot}` : '0:09';
  });
}
function tickSongPreviewBar() {
  if (!songPreviewKey || !songPreviewAudio || songPreviewAudio.paused || songPreviewAudio.ended) {
    songPreviewRaf = 0;
    return;
  }
  if (songPreviewAudio.currentTime >= 9.5) {
    stopSongPreview(true);
    return;
  }
  updateSongPreviewBars();
  songPreviewRaf = requestAnimationFrame(tickSongPreviewBar);
}
function toggleSongPreview(key, seekFrac = null) {
  const opt = SONG_VOTE_MAP[key];
  if (!opt || !opt.clip) return;
  const a = ensureSongPreviewAudio();
  if (songPreviewKey === key && !a.paused && seekFrac == null) {
    stopSongPreview(true);
    return;
  }
  if (!songPreviewKey && musicOn && audio && !audio.paused) {
    songPreviewWasBgm = true;
    try { audio.pause(); } catch (_) {}
  }
  const needLoad = (songPreviewKey !== key);
  songPreviewKey = key;
  if (needLoad) {
    a.src = opt.clip;
    try { a.load(); } catch (_) {}
  }
  const startPlay = () => {
    if (seekFrac != null && isFinite(a.duration) && a.duration > 0) {
      a.currentTime = Math.max(0, Math.min(a.duration - 0.2, seekFrac * Math.min(10, a.duration)));
    } else if (needLoad) {
      a.currentTime = 0;
    }
    a.play().then(() => {
      updateSongPreviewBars();
      if (!songPreviewRaf) songPreviewRaf = requestAnimationFrame(tickSongPreviewBar);
    }).catch(() => {});
  };
  if (seekFrac != null && (!isFinite(a.duration) || a.duration <= 0)) {
    a.addEventListener('loadedmetadata', startPlay, { once: true });
    a.play().catch(() => {});
  } else {
    startPlay();
  }
}

function readSongVoteLocal() {
  try {
    const j = JSON.parse(localStorage.getItem(SONG_VOTE_LS) || '{}');
    return j && typeof j === 'object' ? j : {};
  } catch (e) { return {}; }
}
function writeSongVoteLocal(map) {
  try { localStorage.setItem(SONG_VOTE_LS, JSON.stringify(map)); } catch (e) {}
}
function applySongVotes() {
  const local = readSongVoteLocal();
  const merged = { ...songVoteServerMap };
  for (const [k, v] of Object.entries(local)) {
    if (v && SONG_VOTE_KEYS.includes(v.key)) merged[k] = v;
  }
  const counts = {};
  for (const k of SONG_VOTE_KEYS) counts[k] = 0;
  const customs = [];
  for (const v of Object.values(merged)) {
    if (!v) continue;
    const normKey = (v.key === 'other' && /imperfect/i.test(v.text || '')) ? 'imperfect' : v.key;
    if (counts[normKey] != null) {
      counts[normKey] += 1;
      if (normKey === 'other' && v.text) customs.push(v.text);
    }
  }
  songVoteCounts = counts;
  songVoteCustomList = customs;
  songVoteMine = merged[myVoteOwnerId()] || null;
  if (world.songVoteBoard) world.songVoteBoard.render(counts);
  if (songVoteSheetEl && songVoteSheetEl.style.display !== 'none') paintSongVoteSheet();
}
async function loadSongVotesRemote() {
  if (songVoteLoading) return false;
  songVoteLoading = true;
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${SNOW_TABLE}?id=like.songvote_%25&select=id,species,nickname,owner_id,created_at&order=created_at.asc&limit=3000`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (!res.ok) throw new Error('status ' + res.status);
    const rows = await res.json();
    if (!Array.isArray(rows)) throw new Error('bad payload');
    const map = {};
    for (const r of rows) {
      if (!r || !SONG_VOTE_KEYS.includes(r.species)) continue;
      const oid = (r.owner_id || r.id || '').replace(/^songvote_/, '');
      map[oid] = { key: r.species, text: r.species === 'other' ? String(r.nickname || '').slice(0, 30) : '' };
    }
    songVoteServerMap = map;
    applySongVotes();
    songVoteLoading = false;

    /* 로컬에 내 투표가 있는데 서버에 아직 안 올라갔다면 자동으로 복구 업로드 */
    try {
      const myOid = myVoteOwnerId();
      const local = readSongVoteLocal();
      const myLocal = local && local[myOid];
      if (myLocal && myLocal.key && SONG_VOTE_KEYS.includes(myLocal.key) && (!map[myOid] || map[myOid].key !== myLocal.key)) {
        await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(songVoteRowId())}`, {
          method: 'DELETE', headers: SB_HEADERS, keepalive: true,
        });
        await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
          method: 'POST',
          headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
          body: JSON.stringify({
            id: songVoteRowId(), kind: 'song_vote', x: 0, z: 0, rot: 0, scarf: 0,
            nickname: myLocal.key === 'other' ? String(myLocal.text || '').slice(0, 30) : String(myNick || '밤비즈').slice(0, 12),
            species: myLocal.key, owner_id: myOid, created_at: new Date().toISOString(),
          }),
          keepalive: true,
        });
        songVoteServerMap[myOid] = myLocal;
        applySongVotes();
      }
    } catch (_) {}
    return true;
  } catch (err) {
    songVoteLoading = false;
    applySongVotes();
    return false;
  }
}
async function castSongVote(key, customText = '') {
  if (!SONG_VOTE_KEYS.includes(key)) return;
  const hadVote = !!songVoteMine;
  const isEditOther = !!(songVoteMine && songVoteMine.key === 'other' && key === 'other');
  const cleanText = key === 'other' ? String(customText || '').trim().slice(0, 30) : '';
  if (key === 'other' && !cleanText) {
    toast('기타 곡 제목을 입력해 주세요 ✍️', 2000);
    return;
  }
  const owner = myVoteOwnerId();
  const entry = { key, text: cleanText };
  const local = readSongVoteLocal();
  local[owner] = entry;
  writeSongVoteLocal(local);
  songVoteServerMap[owner] = entry;
  applySongVotes();
  broadcast('song_vote_cast', { ownerId: owner, option: key, text: cleanText });
  playUiClickSfx();
  toast(
    isEditOther ? `✍️ 주관식 곡을 '${cleanText}'(으)로 수정했어요!`
      : hadVote ? `🔄 '${SONG_VOTE_MAP[key].label}'(으)로 투표를 변경했어요!`
      : `🎵 '${SONG_VOTE_MAP[key].label}'에 소중한 1표를 남겼어요!`,
    2400
  );
  try {
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(songVoteRowId())}`, {
      method: 'DELETE',
      headers: SB_HEADERS,
      keepalive: true,
    });
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify({
        id: songVoteRowId(), kind: 'song_vote', x: 0, z: 0, rot: 0, scarf: 0,
        nickname: key === 'other' ? cleanText : String(myNick || '밤비즈').slice(0, 12),
        species: key, owner_id: owner, created_at: new Date().toISOString(),
      }),
      keepalive: true,
    });
  } catch (err) {}
  loadSongVotesRemote();
}
async function deleteSongVote() {
  if (!songVoteMine) return;
  const owner = myVoteOwnerId();
  const local = readSongVoteLocal();
  delete local[owner];
  writeSongVoteLocal(local);
  delete songVoteServerMap[owner];
  songVoteMine = null;
  applySongVotes();
  broadcast('song_vote_del', { ownerId: owner });
  playUiClickSfx();
  toast('🗑️ 내 투표를 삭제했어요! 다시 고를 수 있어요', 2200);
  try {
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(songVoteRowId())}`, {
      method: 'DELETE',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      keepalive: true,
    });
  } catch (err) {}
  loadSongVotesRemote();
}
function buildSongVoteSheet() {
  const wrap = document.createElement('div');
  wrap.id = 'song-vote-sheet';
  wrap.style.cssText = 'position:fixed;inset:0;z-index:62;display:none;align-items:center;justify-content:center;background:rgba(8,12,24,.66);backdrop-filter:blur(3px);font-family:"Jua","Apple SD Gothic Neo","Malgun Gothic",sans-serif;';
  const panel = document.createElement('div');
  panel.style.cssText = 'width:min(450px,93vw);max-height:86vh;overflow:auto;background:linear-gradient(180deg,#2b1c12,#3c2618);border:2px solid rgba(255,210,150,.45);border-radius:20px;padding:18px 16px 14px;color:#ffe9c2;box-shadow:0 18px 50px rgba(0,0,0,.55);';
  panel.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">'
    + '<b style="font-size:19px;">🎵 한음이 최애곡 투표</b>'
    + '<button id="sv-close" style="background:none;border:none;color:#ffdca8;font-size:20px;cursor:pointer;">✕</button></div>'
    + '<div style="font-size:12.5px;line-height:1.5;opacity:.88;margin-bottom:12px;">재생바를 누르면 9초 하이라이트가 재생돼요 · <b>1인당 1표</b> (언제든 변경·삭제 가능)</div>'
    + '<div id="sv-opts" style="display:flex;flex-direction:column;gap:8px;"></div>'
    + '<div id="sv-foot" style="margin-top:12px;font-size:12px;opacity:.78;text-align:center;"></div>';
  wrap.appendChild(panel);
  document.body.appendChild(wrap);
  wrap.addEventListener('click', (e) => { if (e.target === wrap) closeSongVoteSheet(); });
  panel.querySelector('#sv-close').addEventListener('click', closeSongVoteSheet);
  return wrap;
}
function paintSongVoteSheet() {
  if (!songVoteSheetEl) return;
  const box = songVoteSheetEl.querySelector('#sv-opts');
  if (!box) return;
  const total = SONG_VOTE_KEYS.reduce((a, k) => a + (songVoteCounts[k] || 0), 0);
  const locked = !!songVoteMine;
  box.innerHTML = '';
  /* 득표수 내림차순(랭킹순) 정렬 — 동점이면 기본 최신곡순 유지 */
  const sortedOpts = [...SONG_VOTE_OPTS].sort((a, b) => (songVoteCounts[b.key] || 0) - (songVoteCounts[a.key] || 0));

  for (const op of sortedOpts) {
    const n = songVoteCounts[op.key] || 0;
    const pct = total ? Math.round((n / total) * 100) : 0;
    const picked = songVoteMine && songVoteMine.key === op.key;

    const card = document.createElement('div');
    card.style.cssText = 'display:flex;flex-direction:column;gap:6px;padding:9px 11px;border-radius:14px;'
      + `border:2px solid ${picked ? '#ffd98a' : 'rgba(255,220,170,.24)'};`
      + `background:${picked ? 'rgba(255,217,138,.17)' : 'rgba(255,255,255,.05)'};`;

    const top = document.createElement('div');
    top.style.cssText = 'display:flex;align-items:center;gap:8px;';
    top.innerHTML = `<span style="width:12px;height:12px;border-radius:50%;background:${op.color};flex:0 0 auto;"></span>`
      + `<b style="flex:1;font-size:15px;color:#fff6e2;">${escapeHtml(op.label)}</b>`
      + `<span style="font-size:12.5px;opacity:.9;">${n}표 (${pct}%)</span>`;

    const canEditOther = !!(picked && op.key === 'other');
    const voteBtn = document.createElement('button');
    voteBtn.type = 'button';
    voteBtn.disabled = false;
    voteBtn.textContent = canEditOther ? '✏️ 수정' : (picked ? '✓ 내 선택' : (locked ? '변경' : '투표'));
    voteBtn.style.cssText = 'flex:0 0 auto;padding:5px 11px;border-radius:10px;border:none;font-family:inherit;font-size:13px;font-weight:bold;cursor:pointer;'
      + (picked ? 'background:#ffd98a;color:#2b1c12;'
        : 'background:rgba(255,217,138,.25);color:#ffe9c2;border:1px solid rgba(255,217,138,.55);');

    if (op.key !== 'other') {
      voteBtn.addEventListener('click', () => {
        if (picked) { toast('이미 선택한 곡이에요! 다른 곡을 누르면 변경돼요 🎵', 1800); return; }
        castSongVote(op.key);
      });
      top.appendChild(voteBtn);
      if (picked) {
        const delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.textContent = '🗑️';
        delBtn.title = '투표 삭제';
        delBtn.style.cssText = 'flex:0 0 auto;padding:5px 8px;border-radius:10px;border:1px solid rgba(255,140,140,.55);background:rgba(220,70,70,.24);color:#ffd2d2;font-family:inherit;font-size:12px;cursor:pointer;';
        delBtn.addEventListener('click', () => deleteSongVote());
        top.appendChild(delBtn);
      }
      card.appendChild(top);

      // 하이라이트 재생바 (▶ + 진행바 + 0:09)
      const barRow = document.createElement('div');
      barRow.style.cssText = 'display:flex;align-items:center;gap:8px;';
      const playBtn = document.createElement('button');
      playBtn.type = 'button';
      playBtn.dataset.svPlay = op.key;
      playBtn.textContent = '▶';
      playBtn.style.cssText = 'width:26px;height:26px;border-radius:50%;border:1px solid rgba(255,220,170,.45);background:rgba(255,255,255,.12);color:#ffe9c2;font-size:11px;cursor:pointer;flex:0 0 auto;display:flex;align-items:center;justify-content:center;';
      playBtn.addEventListener('click', () => toggleSongPreview(op.key));

      const track = document.createElement('div');
      track.style.cssText = 'position:relative;flex:1;height:10px;border-radius:6px;background:rgba(255,255,255,.14);cursor:pointer;overflow:hidden;';
      const fill = document.createElement('div');
      fill.dataset.svBarFill = op.key;
      fill.style.cssText = `height:100%;width:0%;background:${op.color};border-radius:6px;pointer-events:none;`;
      track.appendChild(fill);
      track.addEventListener('click', (e) => {
        const rect = track.getBoundingClientRect();
        const frac = rect.width > 0 ? Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width)) : 0;
        toggleSongPreview(op.key, frac);
      });

      const tm = document.createElement('span');
      tm.dataset.svTime = op.key;
      tm.textContent = '0:09';
      tm.style.cssText = 'font-size:11px;opacity:.8;flex:0 0 56px;text-align:right;font-variant-numeric:tabular-nums;';

      barRow.appendChild(playBtn);
      barRow.appendChild(track);
      barRow.appendChild(tm);
      card.appendChild(barRow);
    } else {
      top.appendChild(voteBtn);
      card.appendChild(top);
      const inpRow = document.createElement('div');
      inpRow.style.cssText = 'display:flex;gap:6px;align-items:center;';
      const inp = document.createElement('input');
      inp.type = 'text';
      inp.maxLength = 30;
      inp.placeholder = '직접 곡 제목 입력 (최대 30자)';
      inp.disabled = false;
      if (picked && songVoteMine.text) inp.value = songVoteMine.text;
      inp.style.cssText = 'flex:1;min-width:0;padding:7px 10px;border-radius:10px;border:1px solid rgba(255,220,170,.35);background:rgba(0,0,0,.28);color:#fff6e2;font-family:inherit;font-size:13px;';
      voteBtn.addEventListener('click', () => castSongVote('other', inp.value));
      inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); castSongVote('other', inp.value); } });
      inpRow.appendChild(inp);
      if (canEditOther) {
        const delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.textContent = '🗑️ 삭제';
        delBtn.style.cssText = 'flex:0 0 auto;padding:7px 10px;border-radius:10px;border:1px solid rgba(255,140,140,.55);background:rgba(220,70,70,.24);color:#ffd2d2;font-family:inherit;font-size:12.5px;font-weight:bold;cursor:pointer;';
        delBtn.addEventListener('click', () => deleteSongVote());
        inpRow.appendChild(delBtn);
      }
      card.appendChild(inpRow);
      if (songVoteCustomList.length) {
        const sub = document.createElement('div');
        sub.style.cssText = 'font-size:11.5px;opacity:.78;line-height:1.4;';
        sub.textContent = '주관식 응답: ' + songVoteCustomList.slice(-6).join(' · ');
        card.appendChild(sub);
      }
    }
    box.appendChild(card);
  }

  updateSongPreviewBars();
  const foot = songVoteSheetEl.querySelector('#sv-foot');
  if (foot) {
    foot.textContent = songVoteMine
      ? `투표 완료! (총 ${total}명 참여 · 내 선택: ${SONG_VOTE_MAP[songVoteMine.key].label}${songVoteMine.text ? ' - ' + songVoteMine.text : ''})`
      : (total ? `지금까지 ${total}명이 투표했어요 · 1인당 1표!` : '아직 아무도 투표하지 않았어요 — 첫 1표를 남겨 보세요!');
  }
}
function openSongVoteSheet() {
  if (!songVoteSheetEl) songVoteSheetEl = buildSongVoteSheet();
  songVoteSheetEl.style.display = 'flex';
  paintSongVoteSheet();
  loadSongVotesRemote();
}
function closeSongVoteSheet() {
  stopSongPreview(true);
  if (songVoteSheetEl) songVoteSheetEl.style.display = 'none';
}

/* ---------------------------------------------- 장한음 TV 전광판 — MP4 직접 재생 (2026-12-11)
   유튜브 iframe 플로팅 창을 걷어 내고, 진짜 3D 전광판(world.tiktokBoard) 화면에 <video> 를
   THREE.VideoTexture 로 입혀 광장 안에서 그대로 재생한다.
   · 카메라를 어떻게 돌려도 3D 공간에 딱 붙어 있고, 폴라로이드(📸) 사진에도 화면이 그대로 찍힌다
   · 전광판 양옆 ◀ / ▶ 로 채널 전환 (지금 16개 · 채널이 늘면 TV_CHANNELS 에만 추가하면 된다)
   · tv_sync 방송 + winter_snow_creations(kind='tv_sync') 행에 { videoIdx, startedAt } 를 남겨
     들어온 사람 모두가 같은 채널·같은 장면을 본다
   · 전광판 13m 안에서 소리와 함께 재생되면 광장 캐롤 BGM 은 잠시 멈추고, 16m 밖으로 나가거나
     끄면 다시 이어진다. 아이폰 자동재생 정책 때문에 처음엔 무음 —
     [🔊 소리 켜기] 한 번으로 언뮤트된다. */
const TV_SYNC_ID = 'tv_sync_state';                // DB 에는 이 한 행만 최신 상태로 덮어쓴다
const TV_SYNC_FRESH_MS = 6 * 60 * 60 * 1000;       // 6시간 안에 고른 채널만 '지금 같이 보는 중'
const CONC_SYNC_ID = 'conc_tv_sync_state';          // 콘서트 무대 전광판 동기화 행

async function pushConcertTvSyncRemote(idx, startedAt) {
  try {
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(CONC_SYNC_ID)}`, {
      method: 'DELETE',
      headers: SB_HEADERS,
      keepalive: true,
    });
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify({
        id: CONC_SYNC_ID,
        kind: 'conc_sync',
        x: Number(idx) || 0,
        z: Number(startedAt) || Date.now(),
        rot: 0,
        scarf: 0,
        nickname: String(myNick || '').slice(0, 12),
        species: 'play',
        owner_id: String(myOwnerId || ''),
        created_at: new Date().toISOString(),
      }),
      keepalive: true,
    });
  } catch (err) {}
}

async function loadConcertTvSyncRemote() {
  /* 🕒 2026-12-23 — 무대 LED 는 UTC 시계 동기화(concertClockSync)가 기준. 수동 선택 화면만 DB 값을 따른다.
     이 함수는 모듈 초기(CONC 선언보다 먼저)에도 불리므로 TDZ 를 try 로 막아 자동 동기화 사용 중엔 바로 빠져나간다. */
  try { if (!CONC.screenManual) return; } catch (e) { return; }
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(CONC_SYNC_ID)}&select=id,kind,x,z,nickname,created_at`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (res.ok) {
      const rows = await res.json();
      const r = Array.isArray(rows) ? rows[0] : null;
      if (r && r.kind === 'conc_sync') {
        const idx = Number(r.x);
        const startedAt = Number(r.z);
        if (world.concertScreen && idx >= 0 && idx < CONCERT_SCREEN_PLAYLIST.length) {
          world.concertScreen.setIndex(idx, startedAt);
          paintConcertTvUI();
        }
      }
    }
  } catch (err) {}
}

const tv = {
  idx: null,                     // 지금 전광판에 올라간 채널 번호 (0부터)
  startedAt: 0,                  // 그 채널이 시작된 시각 (ms) — 같은 장면 맞추기 기준
  paused: false,                 // 사용자가 직접 일시정지했는지
  manual: false,                 // 2026-12-23 — 사용자가 수동으로 고른 채널(자동 UTC 시계 동기화를 잠시 보류)
  muted: true,                   // 기본 무음 — 무대 전광판 소리가 기본으로 나온다
  soundByUser: false,            // 사용자가 직접 🔇 을 눌렀으면 자동으로 켜지 않는다
  autoplayBlocked: false,        // 소리 자동재생이 막혀 음소거로 대체된 상태
  ready: false,                  // 첫 프레임이 실제로 올라왔는지
  lastPlayingAt: 0,              // 마지막으로 '재생 중'이던 시각 (BGM 끼어들기 방지)
  els: [],                       // 채널별 <video>
  part: [],                      // 채널별 지금 재생 중인 조각 번호 (parts 가 있는 채널만)
  textures: [],                  // 채널별 THREE.VideoTexture
  failed: [],                    // 채널별 로드 실패 표시
  driftTimer: 0,
};
let tvLatest = null;             // 서버에서 읽은 마지막 선택 { idx, startedAt }
let pendingEditSync = null;      // 부팅 때 TV_CHANNELS 확장 전에 도착한 에딧 채널 tv_sync (applyEditPublic 에서 이어 처리)
let tvSheetOpen = false;         // 채널 목록 창이 떠 있는지
let tvBooted = false;            // 입장 직후 첫 채널을 올렸는지
let tkModalEl = null, tkListEl = null, tkNowEl = null, tkSoundEl = null, tkRowsBuilt = false;
let tkSeekEl = null, tkTimeEl = null;      // 📺 전광판 보기 창 안 재생바 (2026-12-11)
let tkSeeking = false;                    // 사용자가 시크바를 드래그하는 중인지 (그동안은 시간을 덮어쓰지 않는다)
let tkSeekRaf = 0;

const tvPad = (i) => String((Number(i) || 0) + 1).padStart(2, '0');
function tvChannel(i) { return TV_CHANNELS[i] || null; }
/* 에딧(adminOnly) 채널 — '에딧 채널 일반 공개'(EDIT_PUB) ON 이면 일반 채널처럼 광장 전체 tv_sync(같이 보기) 방송·DB 저장을 한다.
   EDIT_PUB OFF 일 때만 관리자 전용(방송·저장 건너뜀)이다. */
function tvBroadcastSync(payload) {
  if (!payload) return;
  const ch = tvChannel(payload.videoIdx);
  if (ch && ch.adminOnly && !EDIT_PUB) return;
  broadcast('tv_sync', payload);
}
/* 🎬 에딧 채널 일반 공개 ON/OFF 를 지금 화면에 바로 반영한다 (관리자 토글 · 실시간 broadcast · cfgSync 공용).
   바뀐 게 없으면 아무 일도 하지 않는다. */
function applyEditPublic() {
  const want = !!(IS_ADMIN || EDIT_PUB);
  const has = TV_CHANNELS.length > TV_BASE_COUNT;
  let changed = false;
  if (want !== has) {
    changed = true;
    if (want) {
      TV_CHANNELS.push(...TV_EDIT_CHANNELS);
    } else {
      TV_CHANNELS.length = TV_BASE_COUNT;
      /* 일반 유저가 에딧 채널을 보고 있었다면 기본 채널(0)로 되돌린다 */
      if (tv.idx != null && tv.idx >= TV_BASE_COUNT) tvJoin(0, Date.now(), { paused: false });
    }
  }
  /* 부팅 때 cfgLoad 보다 먼저 읽힌 tv_sync_state(에딧 채널)를 보류해 뒀다면 — 공개 ON 으로 확장되는 순간 그 채널로 맞춘다 */
  /* 🕒 2026-12-23 — 팬콘 8편이 붙으면 UTC 시계 동기화로 모두 같은 장면(자동 동기화 모드 · 수동 선택 전) */
  if (want && TV_AUTO_SYNC.on && !tv.manual) {
    try { if (tvClockSync(false)) { pendingEditSync = null; changed = true; } } catch (e) {}
  }
  if (pendingEditSync) {
    const pe = pendingEditSync;
    if (want && pe.idx < TV_CHANNELS.length) {
      pendingEditSync = null;
      tvLatest = { idx: pe.idx, startedAt: pe.startedAt };
      tvJoin(pe.idx, pe.startedAt, { paused: !!pe.paused, at: pe.at });
      changed = true;
    } else if (!want) {
      /* 공개 OFF 확정 — 에딧 채널은 못 보므로 기본 채널(0)로 내린다 */
      pendingEditSync = null;
      if (!tvBooted) { tvLatest = null; tvJoin(0, Date.now()); }
      changed = true;
    }
  }
  if (!changed) return;
  /* 채널 시트가 이미 만들어졌으면 목록·탭 개수 라벨을 다시 그린다 (보던 탭 유지) */
  if (tkListEl && tkListEl._setTab) {
    const onBtn = document.querySelector('#tk-tabs .tk-tab.on');
    const curCh = (tv.idx != null && TV_CHANNELS[tv.idx]) ? TV_CHANNELS[tv.idx] : null;
    tkListEl._setTab(onBtn && onBtn.dataset.tvTab ? onBtn.dataset.tvTab : (curCh ? tvChannelCat(curCh) : 'music'));
  }
  try { tvPaintNow(); } catch (e) {}
}
function tvElOf(i) { return i == null ? null : (tv.els[i] || null); }
function tvCurEl() { return tvElOf(tv.idx); }

/* ---------------------------------------------- 조각으로 나뉜 채널 (2026-12-13)
   GitHub 은 파일 하나 100MB(이 환경 업로드 한도 40MB)까지만 받아서, 긴 영상은 조각 여러 개로
   나눠 두었다. 플레이어는 조각을 이어 붙인 '하나의 타임라인'으로 다룬다.
   parts / partDur 가 없는 채널은 예전과 똑같이 동작한다. */
function tvPartList(i) {
  const ch = tvChannel(i);
  return (ch && Array.isArray(ch.parts) && ch.parts.length) ? ch.parts : null;
}
function tvPartDurList(i) {
  const ch = tvChannel(i);
  return (ch && Array.isArray(ch.partDur) && ch.partDur.length) ? ch.partDur : null;
}
function tvPartStart(i, k) {
  const d = tvPartDurList(i);
  if (!d) return 0;
  let s = 0;
  for (let j = 0; j < k && j < d.length; j++) s += (Number(d[j]) || 0);
  return s;
}
function tvVirtualDur(i) {
  const d = tvPartDurList(i);
  if (!d) return 0;
  return d.reduce((a, b) => a + (Number(b) || 0), 0);
}
/* 이어 붙인 타임라인의 시각 t → { 몇 번째 조각, 그 조각의 몇 초 } */
function tvPartAt(i, t) {
  const d = tvPartDurList(i);
  if (!d) return { k: 0, off: t };
  const tt = Math.max(0, Number(t) || 0);
  let acc = 0;
  for (let k = 0; k < d.length; k++) {
    const len = Number(d[k]) || 0;
    if (tt < acc + len || k === d.length - 1) return { k, off: Math.max(0, tt - acc) };
    acc += len;
  }
  return { k: 0, off: tt };
}
/* 이어 붙인 타임라인에서 지금 재생 위치 */
function tvVirtualPos(i) {
  const idx = (i == null) ? tv.idx : i;
  const el = tvElOf(idx);
  if (!el) return 0;
  return tvPartStart(idx, tv.part[idx] || 0) + Math.max(0, Number(el.currentTime) || 0);
}
/* 조각 k 로 갈아 끼운다 (같은 조각이면 그대로). off 는 그 조각 안에서의 초. */
function tvUsePart(i, k, { autoplay = false, off = null } = {}) {
  const parts = tvPartList(i);
  const el = tvElOf(i);
  if (!parts || !el) return false;
  const kk = Math.max(0, Math.min(Number(k) || 0, parts.length - 1));
  const file = String(parts[kk]).split('/').pop();
  const changed = (tv.part[i] !== kk) || !el.src || !String(el.src).includes(file);
  if (changed) {
    tv.part[i] = kk;
    el.src = parts[kk];
    try { el.load(); } catch (err) {}
  }
  if (off != null) {
    const put = () => { try { el.currentTime = Math.max(0, Number(off) || 0); } catch (err) {} };
    if (changed && el.readyState < 1) el.addEventListener('loadedmetadata', put, { once: true });
    else put();
  }
  if (autoplay) { const p = el.play(); if (p && p.catch) p.catch(() => {}); }
  return changed;
}

function tvElapsedSec() {
  if (!tv.startedAt) return 0;
  return Math.max(0, (Date.now() - tv.startedAt) / 1000);
}
function tvDuration() {
  const vd = tvVirtualDur(tv.idx);          // 조각 채널 — 이어 붙인 전체 길이
  if (vd > 0) return vd;
  const el = tvCurEl();
  return (el && isFinite(el.duration) && el.duration > 0) ? el.duration : 0;
}
/* 지금쯤 보여야 하는 재생 시각 (영상은 loop 로 계속 돈다) */
function tvTargetTime() {
  const dur = tvDuration();
  if (!(dur > 0)) return 0;          // 아직 길이를 모르면 처음부터 (metadata 뒤 맞춘다)
  return tvElapsedSec() % dur;
}

/* ---------------------------------------------- <video> · VideoTexture
   iOS Safari 는 playsinline + muted 로 시작해야 WebGL 텍스처가 검게 뜨지 않는다. */
function tvMakeVideo(i) {
  const ch = tvChannel(i);
  if (!ch) return null;
  if (tv.els[i]) return tv.els[i];
  const el = document.createElement('video');
  el.id = `tv-src-${tvPad(i)}`;
  el.className = 'tv-src';
  el.setAttribute('playsinline', '');
  el.setAttribute('webkit-playsinline', '');
  el.setAttribute('crossorigin', 'anonymous');
  el.setAttribute('preload', 'metadata');
  el.setAttribute('aria-hidden', 'true');
  el.setAttribute('disablepictureinpicture', '');
  el.crossOrigin = 'anonymous';
  el.playsInline = true;
  el.volume = 0.60;
  el.loop = false;
  el.muted = true;
  el.volume = 1;
  el.poster = ch.poster || '';
  /* 🎚️ 2026-12-19 — 피치 고정: 전광판 영상은 항상 1배속·피치 보존으로 (배속·varispeed 로 피치가 튀지 않게) */
  lockVideoPitch(el);
  el.addEventListener('ratechange', () => lockVideoPitch(el));
  tv.part[i] = 0;
  el.src = ch.src;
  /* iOS 사파리는 opacity:0 또는 z-index:-1 이면 프레임 디코딩을 아예 멈추거나 끊기게 렌더링한다 — 0.001로 둔다 */
  el.style.cssText = 'position:fixed;left:-9999px;top:0;width:16px;height:9px;opacity:0.001;pointer-events:none;';
  el.addEventListener('playing', () => { tv.ready = true; });
  /* 첫 프레임이 실제로 준비되면 그때 전광판 화면을 영상으로 갈아 끼운다 (검은 화면 방지) */
  el.addEventListener('loadeddata', () => {
    if (tv.idx !== i) return;
    tv.ready = true;
    tvApplyBoard();
  });
  el.addEventListener('canplay', () => {
    if (tv.idx !== i || tv.paused) return;
    if (el.paused) el.play().catch(() => {});
  });
  /* 길이(metadata)가 늦게 오면 그때 '지금쯤 장면'으로 한 번 맞춰 준다 */
  el.addEventListener('loadedmetadata', () => {
    if (tv.idx !== i || tv.paused) return;
    const t = tvTargetTime();
    if (Number.isFinite(t) && t > 0.2) {
      if (tvPartList(i)) {
        const { k, off } = tvPartAt(i, t);
        if ((tv.part[i] || 0) !== k) { tvUsePart(i, k, { off, autoplay: true }); return; }
        try { el.currentTime = off; } catch (err) {}
      } else {
        try { el.currentTime = t; } catch (err) {}
      }
    }
    if (el.paused) el.play().catch(() => {});
  });
  el.addEventListener('error', () => {
    tv.failed[i] = true;
    if (tv.idx === i) toast('전광판 영상을 불러오지 못했어요 📺', 2600);
  });
  el.addEventListener('ended', () => {
    if (tv.idx !== i || tv.paused || !TV_PUBLIC) return;
    /* 조각이 남아 있으면 채널을 넘기지 않고 다음 조각을 이어 튼다 */
    const parts = tvPartList(i);
    if (parts) {
      /* 이미 다음 조각으로 갈아 끼운 뒤 늦게 도착한 ended 는 무시한다 (그대로 두면 채널이 넘어간다) */
      const file = String(parts[tv.part[i] || 0] || '').split('/').pop();
      if (file && !String(el.currentSrc || el.src || '').includes(file)) return;
      const k = (tv.part[i] || 0) + 1;
      if (k < parts.length) {
        tvUsePart(i, k, { off: 0, autoplay: true });
        return;
      }
    }
    tvAutoNext();
  });
  document.body.appendChild(el);
  tv.els[i] = el;
  return el;
}

function tvTextureOf(i) {
  const el = tvMakeVideo(i);
  if (!el) return null;
  if (!tv.textures[i]) {
    const t = new THREE.VideoTexture(el);
    const maxAniso = (renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy) ? renderer.capabilities.getMaxAnisotropy() : 8;
    t.colorSpace = THREE.SRGBColorSpace;
    t.minFilter = THREE.LinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = false;
    t.anisotropy = Math.min(8, maxAniso);
    t.needsUpdate = true;
    tv.textures[i] = t;
  }
  return tv.textures[i];
}

/* 지금 채널의 영상 프레임을 3D 전광판 화면에 입힌다 */
function tvApplyBoard() {
  const tb = world.tiktokBoard;
  if (!tb) return;
  const ch = tvChannel(tv.idx);
  if (!ch) { if (tb.useIdleScreen) tb.useIdleScreen(0); return; }
  const el = tvElOf(tv.idx);
  /* 아직 첫 프레임이 안 왔으면 채널 카드를 그대로 — 검은 화면·이전 채널 잔상 대신 포스터가 보인다 */
  if (!el || el.readyState < 2) {
    if (tb.useIdleScreen) tb.useIdleScreen(tv.idx);
    return;
  }
  const tex = tvTextureOf(tv.idx);
  if (!tex) return;
  tb.active = tv.idx;
  if (tb.setVideoTexture) tb.setVideoTexture(tex, ch);
  if (tb.setChannelPlate) tb.setChannelPlate(ch);
}

/* 재생 시작 — seek=true 면 '지금쯤 보여야 하는 장면'으로 맞춘 뒤 튼다 */
function tvPlayEl({ seek = false } = {}) {
  const el = tvCurEl();
  if (!el) return;
  tvApplyMute();
  /* 소리가 들리는 상태로 재생을 거는 순간부터 '방금 재생 중'으로 본다 — 
     play() 가 붙는 사이에 광장 BGM 이 끼어들지 않게 */
  if (!el.muted) tv.lastPlayingAt = Date.now();
  if (seek) {
    const t = tvTargetTime();
    if (tvPartList(tv.idx)) {
      const { k, off } = tvPartAt(tv.idx, t);
      if ((tv.part[tv.idx] || 0) !== k) tvUsePart(tv.idx, k, { off });
      else if (Number.isFinite(off) && Math.abs((el.currentTime || 0) - off) > 0.6) {
        try { el.currentTime = off; } catch (err) {}
      }
    } else if (Number.isFinite(t) && Math.abs((el.currentTime || 0) - t) > 0.6) {
      try { el.currentTime = t; } catch (err) {}
    }
  }
  const p = el.play();
  if (p && p.catch) {
    p.catch(() => {
      /* 소리 때문에 막혔으면 음소거로 한 번 더 — 화면이라도 나오게 */
      if (!tv.muted) {
        el.muted = true;
        tv.muted = true;
        tv.autoplayBlocked = true;
        tvPaintSound();
        bgmDuckTick();               // 소리가 안 나게 됐으니 광장 BGM 을 되살린다
        el.play().catch(() => {});
      }
    });
  }
  bgmDuckTick();
}

/* 전광판 화면을 '눌러서 채널을 고르는' 상호작용 반경 (소리 가청 거리와는 별개) */
const TV_AUDIBLE_RANGE = 22;
/* 2026-12-23 pm5 — 오두막에서 막 나온 직후에는 거리가 멀어도(오두막 입구 ≈58m) 잠시 전광판 소리를 가깝게 본다 */
let cabinExitSoundUntil = 0;
/* 2026-12-23 pm6 윤승 님 — "그 콘서트장이 아닌 바깥에서도 콘서트장에서 나오는 오디오 그대로 들리게 해 줘":
   야외 광장(오두막 밖)에서는 거리(22m) 제한 없이 전광판/무대 LED 소리가 그대로 들린다.
   소리를 끄는 곳은 오두막 안(state.inCabin)과 콘서트장 안(CONC.inHall) 뿐이다. */
function tvIsFar() {
  const tb = world.tiktokBoard;
  if (!tb) return true;
  return !!state.inCabin || !!CONC.inHall;
}

/* 실제 <video> 의 음소거 — 사용자가 켠 소리라도 오두막 안·콘서트장 안에서는 조용히 끈다.
   지금 채널이 아닌 영상(채널을 바꾸며 남은 것)은 언제나 음소거 — 뒤에서 소리가 겹치지 않게 */
function tvApplyMute() {
  const cur = tvCurEl();
  const m = !!tv.muted || tvIsFar() || haneumSiActive || audiblyPreferStage();
  (tv.els || []).forEach((e) => { if (e && e !== cur) { e.muted = true; e.volume = 0; } if (e) lockVideoPitch(e); });
  if (cur) {
    cur.muted = m;
    cur.volume = m ? 0 : 0.60;
    lockVideoPitch(cur);
  }
}

/* 2026-12-23 pm4 윤승 님 — "소리가 겹친다 밖네점광판끼리": 야외에서도 한 순간에 소리 나는 전광판은 하나만.
   · 2026-12-23 pm6 — 거리(32m) 제한을 없앴다: 콘서트 모드(CONC.applied)면 오두막 밖 '야외 광장 어디서나'
     무대 LED(콘서트장) 소리가 그대로 들린다.
   · 단, 사용자가 메인 전광판 소리를 직접 켠 경우(!tv.muted && !tv.soundByUser)에는 메인 전광판이 우선(무대 LED 음소거).
   · 콘서트장 안(CONC.inHall) → 무대 LED만. */
function boardSoundChosenByUser() {
  return !state.inCabin && !tv.muted && !tv.soundByUser;
}
function audiblyPreferStage() {
  if (state.inCabin) return false;
  const sp = world.concertStagePos || world.concertHallPos;
  if (!sp) return false;
  if (CONC.inHall) return true;
  if (!CONC.applied) return false;
  if (boardSoundChosenByUser()) return false;    // 사용자가 직접 메인 전광판 소리를 켠 경우
  return true;                                   // 야외 광장 어디서나 콘서트장(무대 LED) 소리
}
function enforceSingleAudibleSource() {
  if (!state.started || state.intro || state.inCabin) return;
  let changed = false;
  const scr = world.concertScreen;
  if (audiblyPreferStage()) {
    /* 무대 LED 만 소리 — 메인 전광판 강제 무음 */
    try { (tv.els || []).forEach((e) => { if (e && !e.muted) { e.muted = true; e.volume = 0; } }); } catch (e) {}
    if (CONC.applied && scr && scr.muted && !concSoundByUser && !haneumSiActive) { try { scr.setMuted(false); paintConcertTvUI(); changed = true; } catch (e) {} }
  } else {
    /* 그 외 야외 — 메인 전광판만, 무대 LED 강제 음소거 */
    if (scr && !scr.muted) { try { scr.setMuted(true); paintConcertTvUI(); changed = true; } catch (e) {} }
    try { if (CONC_AUDIO.gain) CONC_AUDIO.gain.gain.value = 0; } catch (e) {}
  }
  if (changed) { try { bgmDuckTick(); } catch (e) {} }
}

/* 지금 전광판이 실제로 소리를 내고 있는가 — 음소거·일시정지·오두막 안·한음시·무대 LED 차례면 아니다. */
function tvAudibleNow() {
  const el = tvCurEl();
  if (!el || tv.idx == null) return false;
  if (el.muted || haneumSiActive) return false;
  if (tv.paused) return false;                        // 직접 일시정지 — 바로 조용해진다
  if (CONC.inHall) return false;
  if (audiblyPreferStage()) return false;             // 2026-12-23 pm4 — 무대 LED 차례엔 메인 전광판은 조용히
  if (tvIsFar()) return false;
  if (!el.paused && !el.ended) return true;
  /* 버퍼링처럼 잠깐 멈칫하는 사이에 BGM 이 끼어들지 않게 1.5초 여유 */
  return !!(tv.lastPlayingAt && Date.now() - tv.lastPlayingAt < 1500);
}

/* 무대 전광판(콘서트장 LED)이 소리를 내고 있는가 — muted=false 면 야외 광장 어디서든 들린다(거리 볼륨) */
function stageScreenSounding() {
  if (!(CONC.applied && world.concertScreen && !world.concertScreen.muted)) return false;
  if (!audiblyPreferStage()) return false;            // 2026-12-23 pm6 — 메인 전광판을 직접 켠 경우·오두막 안이면 아님
  /* 2026-12-23 — 자동재생 차단으로 멈춰 있는 무대 전광판 영상 때문에 광장 BGM 이 막히지 않게,
     실제로 소리가 나고 있을 때(재생 중)만 '소리 남'으로 본다. */
  const v = world.concertScreen.video;
  if (!v || v.paused || v.ended || v.readyState < 2) return false;
  return true;
}
/* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — 광장 BGM 이 비켜 줘야 하는 순간.
   광장 전광판 또는 무대 전광판이 소리를 내고 있으면 광장 BGM 은 절대 겹쳐 재생되지 않는다. */
function bgmMustYield() {
  return tvAudibleNow() || stageScreenSounding();
}
/* 2026-12-23 pm6 — 야외 단일 소스로 '무대 LED'가 정해져 있는 상태(아직 첫 프레임이 안 왔거나
   iOS 자동재생 정책으로 play 가 막혀 소리가 나기 전이라도). 이때는 광장 BGM 이 끼어들지 않고,
   스스로 양보해 둔다. 무대 영상이 아예 오류가 났으면 BGM 이 대신 나도록 오류일 때만 빠진다. */
function stageIsDesignatedSource() {
  if (state.inCabin || haneumSiActive) return false;
  if (!(CONC.applied && world.concertScreen && !concSoundByUser)) return false;
  if (!audiblyPreferStage()) return false;
  const v = world.concertScreen.video;
  if (v && v.error) return false;
  return true;
}
/* 첫 사용자 제스처(터치·클릭)에서 무대 LED 소리를 깨운다 — iOS 자동재생 정책은 제스처 안에서
   muted=false + play() 를 걸어야 소리가 난다. 깨웠으면 true. */
function unlockStageAudioOnGesture() {
  if (!stageIsDesignatedSource()) return false;
  const scr = world.concertScreen;
  try { if (scr.muted) { scr.setMuted(false); paintConcertTvUI(); } } catch (e) {}
  try { if (scr.video && scr.video.paused) scr.video.play().catch(() => {}); } catch (e) {}
  try { if (CONC_AUDIO.gain) CONC_AUDIO.gain.gain.value = CONC_AUDIO.vol || 0; } catch (e) {}
  pendingAutoMusic = false;
  /* 무대 LED 가 소리를 맡고 있는 동안은 BGM 을 '양보해 둔 상태'(musicOn · tvBgmPaused)로 맞춰 둔다
     — 나중에 무대 LED 가 조용해지면(음소거·종료) bgmDuckTick 이 정상적으로 BGM 을 이어 받는다. */
  if (!musicOn) { musicOn = true; tvBgmPaused = true; try { paintSound(); } catch (e) {} }
  return true;
}
/* 2026-12-23 윤승 님 — "오두막안에들어오면 밖에 비지엠안들리고":
   오두막(실내)에서는 야외 BGM 을 잠시 정지·음소거하고, 나가면 원래 BGM ON 이었을 때만 다시 재생한다. */
let cabinBgmPaused = false;
let cabinBgmWasOn = false;
function pausePlazaBgmInCabin() {
  if (cabinBgmPaused) return;
  cabinBgmPaused = true;
  cabinBgmWasOn = !!(musicOn || pendingAutoMusic);
  if (audio) {
    audio.muted = true;
    try { audio.pause(); } catch (e) {}
  }
}
function restorePlazaBgmAfterCabin() {
  if (!cabinBgmPaused) return;
  cabinBgmPaused = false;
  const wasOn = cabinBgmWasOn;
  cabinBgmWasOn = false;
  if (!wasOn) return;
  try { setMusic(true, true); } catch (e) {}
}

/* 2026-12-23 pm5 윤승 님 — "오두막에서 나오니까 카툰나오는데 공연장소리들리게해야지":
   오두막을 나가면 ① 세로형 TV 는 즉시 정지·음소거 ② 밖의 메인 전광판(또는 무대 LED) 영상이 멈춰 있으면
   바로 play()·음소거 해제해 '나오자마자' 전광판/공연장 소리가 이어지게 하고,
   ③ 그동안(=20초 + 오두막 입구 근처)은 광장 BGM 이 양보한다. 전광판이 조용해지면 BGM 이 원래대로 이어 붙는다. */
function resumeOutdoorAudioAfterCabin() {
  try { if (world.roomTV) { if (world.roomTV.pause) world.roomTV.pause(); world.roomTV.setMuted(true); } } catch (e) {}
  const wasOn = cabinBgmWasOn;
  cabinBgmPaused = false;
  cabinBgmWasOn = false;
  cabinExitSoundUntil = Date.now() + 20000;
  const scr = world.concertScreen;
  if (audiblyPreferStage()) {
    /* 공연장 무대 LED 우선 */
    if (CONC.applied && scr) {
      if (scr.muted && !concSoundByUser) { try { scr.setMuted(false); paintConcertTvUI(); } catch (e) {} }
      try { if (scr.video && scr.video.paused) scr.video.play().catch(() => {}); } catch (e) {}
      try { if (CONC_AUDIO.gain) CONC_AUDIO.gain.gain.value = CONC_AUDIO.vol || 0; } catch (e) {}
      try { if (scr.video && !scr.muted) scr.video.volume = concertScreenTargetVol(); } catch (e) {}
    }
  } else {
    /* 메인 전광판 소리 — 사용자가 직접 끄지 않았으면(tv.muted=false) 바로 재생·음소거 해제 */
    try { if (scr && !scr.muted) { scr.setMuted(true); paintConcertTvUI(); } } catch (e) {}
    try {
      const el = (typeof tvCurEl === 'function') ? tvCurEl() : null;
      /* 사용자가 직접 🔇 을 눌러 꺼 둔 경우(tv.soundByUser)만 존중 — 기본 무음이었으면 나오면서 소리를 켠다 */
      if (el && !tv.soundByUser) {
        tv.muted = false; tv.autoplayBlocked = false;
        el.muted = false;
        el.volume = 0.60;
        try { tvPaintSound(); } catch (e) {}
        if (el.paused) {
          try {
            const t0 = (typeof tvTargetTime === 'function') ? tvTargetTime() : NaN;
            if (Number.isFinite(t0) && Math.abs((el.currentTime || 0) - t0) > 0.6) el.currentTime = t0;
          } catch (e) {}
          el.play().catch(() => {});
        }
      }
    } catch (e) {}
    try { if (typeof tvApplyMute === 'function') tvApplyMute(); } catch (e) {}
  }
  try { if (wasOn) setMusic(true, true); } catch (e) {}   // bgmMustYield() 이면 BGM 은 양보(tvBgmPaused)만 걸고 멈춤
  try { if (typeof bgmDuckTick === 'function') bgmDuckTick(); } catch (e) {}
}

/* 2026-12-23 pm4 윤승 님 — "근데 오두막 안에 들어오면 밖의 소리는 안 들리고, 세로형만 소리만 들리게 해야지":
   오두막(실내)에서는 야외 소리(광장 BGM · 광장 메인 전광판 영상 · 무대 전광판 LED · 콘서트장 떼창 음원)를
   전부 끈다. 타이머·동기화 콜백(bgmDuckTick · concertTick · tvSetSound · tvClockSync …)이 다시 켜지 못하도록
   매 프레임 cabinAudioIsolationTick() 이 강제로 음소거를 유지한다 — 오직 오두막 세로형 TV 소리만 들린다.
   나갈 때는 들어오기 전 상태(무대 전광판 음소거 여부)를 그대로 돌려놓는다. */
let cabinAudioSaved = null;
function cabinAudioIsolationTick() {
  if (!state.inCabin) return;
  /* 1) 광장 메인 전광판 영상 — 전부 음소거 */
  try {
    if (tv.els) tv.els.forEach((e) => { if (e && !e.muted) e.muted = true; });
    const el = (typeof tvCurEl === 'function') ? tvCurEl() : null;
    if (el && !el.muted) el.muted = true;
  } catch (e) {}
  /* 2) 무대 전광판(콘서트장 LED) — 음소거 + 아이폰 Web Audio gain 0 */
  try {
    const scr = world && world.concertScreen;
    if (scr) {
      if (!scr.muted) { scr.setMuted(true); try { paintConcertTvUI(); } catch (e) {} }
      if (scr.video && !scr.video.muted) scr.video.muted = true;
    }
    if (CONC_AUDIO.gain) { try { CONC_AUDIO.gain.gain.value = 0; } catch (e) {} }
  } catch (e) {}
  /* 3) 콘서트장 떼창 음원 */
  try { if (CONC.audio && !CONC.audio.paused) CONC.audio.pause(); } catch (e) {}
  /* 4) 광장 BGM (한음시 별자리 BGM 포함 — 같은 audio 요소) */
  try {
    if (audio && (!audio.paused || !audio.muted)) { audio.muted = true; try { audio.pause(); } catch (e) {} }
  } catch (e) {}
}
function enterCabinAudioIsolation() {
  cabinAudioSaved = { concMuted: !!(world && world.concertScreen && world.concertScreen.muted) };
  pausePlazaBgmInCabin();
  cabinAudioIsolationTick();
}
function exitCabinAudioIsolation() {
  const saved = cabinAudioSaved;
  cabinAudioSaved = null;
  try { if (world && world.concertScreen) world.concertScreen.setMuted(saved ? !!saved.concMuted : !!concSoundByUser); } catch (e) {}
  try { if (CONC_AUDIO.gain) CONC_AUDIO.gain.gain.value = CONC_AUDIO.vol || 0; } catch (e) {}
  try { if (typeof tvApplyMute === 'function') tvApplyMute(); } catch (e) {}
  try { if (typeof paintConcertTvUI === 'function') paintConcertTvUI(); } catch (e) {}
  try { if (typeof bgmDuckTick === 'function') bgmDuckTick(); } catch (e) {}
}

/* ---------------------------------------------- 전광판 소리 ↔ 광장 BGM (절대 겹치지 않게)
   두 소리의 우선순위는 이 한 곳(bgmDuckTick)에서만 정한다. 켜고 끄는 모든 길
   (소리 버튼·전광판 터치·채널 전환·걸어서 멀어짐/가까워짐·오두막·일시정지)이 여기로 모인다.
   · 전광판이 소리를 내고 있으면        → 광장 BGM 을 잠시 멈춘다 (tvBgmPaused = '영상 때문에 멈춤')
   · 전광판이 조용해지면(음소거·일시정지·16m 밖·오두막·한음시)
       → 원래 BGM 을 켜 두었던 사람에게만, 지금 라디오 위치(Date.now()%총길이)로 이어서 튼다 */
/* ---------------------------------------------- 🎚️ 무대 전광판 거리 기반 볼륨 (2026-12-18)
   윤승 님 — "무대전광판 가까이갈수록 소리커지는 효과도 가능해?" → "엉"
   · 플레이어와 무대(전광판) 사이 거리로 볼륨을 정한다: 무대 바로 앞(~7m) 0.95,
     멀어질수록 부드럽게 줄어 광장 중앙(≈66m)쯤 0.18. 오두막 안(state.inCabin)은 기존대로 0.20.
   · iOS 사파리는 <video>.volume 이 읽기 전용(항상 시스템 볼륨)이라, AudioContext 가 실제로 돌고 있을 때만
     MediaElementSource + GainNode 로 같은 값을 건다. (생성 실패·정지 상태면 손대지 않고 video.volume 만)
   · 영상 재생 자체(muted/currentTime/play)는 건드리지 않는다 — 소리 크기만 바꾼다. */
/* 🎚️ 2026-12-19 — "가끔 전광판 소리가 피치가 이상해" 수정
   · 무대 전광판 <video> 는 iOS 에서 거리별 볼륨을 주려고 Web Audio(MediaElementSource + Gain)를
     거치는데, WebKit 의 MediaElementSource 는 playbackRate/preservesPitch 처리(WebKit bug 240405·
     311000)와 여러 AudioContext · sample rate(44.1k/48k) 차이에서 배속·피치가 튀는 문제가 있었다
     (iOS 에서는 volume 이 항상 1 로 고정돼 이 경로가 유일한 볼륨 조절이라 피할 수는 없다).
   · 그래서 (1) 전광판 영상의 playbackRate=1·preservesPitch=true 를 생성 시·변경 시·주기적으로
     강제하고, (2) 무대 전광판 소리도 효과음과 같은 AudioContext 하나(sfxCtx)로 보내며,
     (3) Web Audio 를 쓰는 기기는 볼륨이 잠긴 아이폰(iPhone/iPod)만 — iPad·안드로이드·데스크톱은
     video.volume 으로 직접 조절한다(굳이 MediaElementSource 를 안 거친다). */
const CONC_AUDIO = { ctx: null, gain: null, nodeEl: null, attached: new WeakSet(), vol: 0.6, wasMuted: true };
const IS_IPHONE_VOL_LOCKED = /iPhone|iPod/.test(navigator.userAgent || '');
/* 전광판 영상들의 피치 고정 — playbackRate 를 1 로, preservesPitch 를 켜 둔다 */
function lockVideoPitch(v) {
  if (!v) return;
  try {
    if (v.playbackRate !== 1) v.playbackRate = 1;
    if (v.defaultPlaybackRate !== 1) v.defaultPlaybackRate = 1;
    v.preservesPitch = true;
    if ('webkitPreservesPitch' in v) v.webkitPreservesPitch = true;
  } catch (e) {}
}
function concertScreenTargetVol() {
  if (state.inCabin) return 0.20;
  const sp = world.concertStagePos || world.concertHallPos;
  if (!sp) return 0.30;
  const d = Math.hypot(player.pos.x - sp.x, player.pos.z - sp.z);
  const near = 7, far = 58;
  const k = clamp((d - near) / (far - near), 0, 1);
  const s = k * k * (3 - 2 * k);
  /* 2026-12-23 pm6 — 야외 광장 어디서나 콘서트장 소리가 들리도록 먼 곳 최소 볼륨을 0.18 → 0.32 로 올렸다.
     (가까이 갈수록 커지는 거리 볼률은 그대로 — 바로 앞 0.95) */
  return 0.32 + (0.95 - 0.32) * (1 - s);
}
function concAudioUnlock() {
  if (!CONC.applied || !world.concertScreen) return;
  if (CONC_AUDIO.failed) return;
  if (!IS_IPHONE_VOL_LOCKED) return;                    // 볼륨을 video.volume 으로 조절할 수 있는 기기 — Web Audio 안 쓴다
  try {
    /* 이제 별도 AudioContext 를 만들지 않고, 효과음과 같은 하나(sfxCtx)를 함께 쓴다 */
    let ctx = sfxCtx;
    if (!ctx) ctx = ensureSfx();                        // 사용자 터치 안에서 만든다 (iOS 자동재생 정책)
    if (!ctx) { CONC_AUDIO.failed = true; return; }
    CONC_AUDIO.ctx = ctx;
    if (ctx.state !== 'running') ctx.resume().catch(() => {});   // 'suspended'·'interrupted' 모두 재개 시도
  } catch (e) { CONC_AUDIO.failed = true; }
}
['pointerdown', 'touchend', 'keydown'].forEach((ev) => window.addEventListener(ev, concAudioUnlock, { passive: true, capture: true }));
function concScreenAudioTick() {
  if (!CONC.applied) return;
  const scr = world.concertScreen;
  const v = scr && scr.video;
  if (!v) return;
  lockVideoPitch(v);                                   // 피치 고정 (배속·varispeed 방지)
  CONC_AUDIO.ctx = sfxCtx;
  const ctx = CONC_AUDIO.ctx;
  const tgt = concertScreenTargetVol();
  if (scr.muted) { CONC_AUDIO.wasMuted = true; CONC_AUDIO.vol = 0; return; }
  if (CONC_AUDIO.wasMuted) {
    CONC_AUDIO.wasMuted = false;
    CONC_AUDIO.vol = (v.volume > 0 && v.volume < 0.999) ? v.volume : tgt;
  }
  /* 부드럽게 목표 볼륨으로 */
  CONC_AUDIO.vol += (tgt - CONC_AUDIO.vol) * 0.35;
  if (Math.abs(CONC_AUDIO.vol - tgt) < 0.004) CONC_AUDIO.vol = tgt;
  /* 1) 아이폰(볼륨 잠김)에서만 — 공용 AudioContext(sfxCtx)가 running 이면 이 영상에 GainNode 를 한 번 걸어 둔다 */
  if (IS_IPHONE_VOL_LOCKED && ctx && ctx.state === 'running' && !CONC_AUDIO.attached.has(v)) {
    try {
      const node = ctx.createMediaElementSource(v);
      const g = ctx.createGain();
      g.gain.value = CONC_AUDIO.vol;
      node.connect(g);
      /* 효과음 리미터를 거치면 큰 음악이 압축돼(~10dB) 갑자기 작아지므로, 예전과 같은 크기로 들리도록
         공용 컨텍스트의 출력(destination)으로 바로 보낸다 */
      g.connect(ctx.destination);
      CONC_AUDIO.attached.add(v);
      CONC_AUDIO.gain = g;
      CONC_AUDIO.nodeEl = v;
      try { v.volume = 1; } catch (e) {}
    } catch (e) { CONC_AUDIO.gain = null; CONC_AUDIO.nodeEl = null; }
  }
  /* 2) Web Audio 가 지금 이 영상을 맡고 있으면 gain 으로, 아니면 video.volume 으로 */
  if (CONC_AUDIO.gain && CONC_AUDIO.nodeEl === v && ctx && ctx.state === 'running') {
    try { CONC_AUDIO.gain.gain.value = CONC_AUDIO.vol; } catch (e) {}
    /* 요소 자체 볼륨은 1(최대)로 — 다른 코드가 video.volume 을 건드렸어도 gain × volume 이 이중으로 줄지 않게 */
    if (v.volume !== 1) { try { v.volume = 1; } catch (e) {} }
    return;
  }
  if (CONC_AUDIO.gain && CONC_AUDIO.nodeEl === v) return;   // 이미 Web Audio 로 묶인 영상 — 요소 볼륨으로는 소리가 안 나므로 손대지 않는다 (다음 터치에 ctx.resume)
  if (Math.abs((v.volume || 0) - CONC_AUDIO.vol) > 0.005) {
    try { v.volume = Math.max(0, Math.min(1, CONC_AUDIO.vol)); } catch (e) {}
  }
}
/* 120ms 마다 — 거리 변화에 따라 볼륨을 따라가게 한다 */
setInterval(() => { try { concScreenAudioTick(); } catch (e) {} }, 120);

function bgmDuckTick() {
  if (!TV_PUBLIC || haneumSiActive) return;
  if (tvAudibleNow()) {
    if (world.concertScreen && !world.concertScreen.muted) {
      world.concertScreen.setMuted(true);
      paintConcertTvUI();
    }
    /* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — tvBgmPaused 가 이미 true 여도
       광장 BGM 이 조금이라도 살아 있으면(재생 중 또는 음소거 해제) 항상 다시 끊는다 */
    if (audio && (!audio.paused || !audio.muted)) {
      audio.muted = true;
      try { audio.pause(); } catch (e) {}
    }
    if (musicOn && !tvBgmPaused) {
      tvBgmPaused = true;
      paintSound();
    }
    return;
  }
  if (CONC.applied && world.concertScreen && world.concertScreen.muted && !concSoundByUser && !haneumSiActive && !state.inCabin && state.started && !state.intro && audiblyPreferStage()) {
    world.concertScreen.setMuted(false);
    paintConcertTvUI();
  }
  if (CONC.applied && world.concertScreen && world.concertScreen.video && !world.concertScreen.muted) {
    const targetVol = concertScreenTargetVol();
    CONC_AUDIO.vol = targetVol;
    const cv = world.concertScreen.video;
    /* Web Audio(GainNode)가 이 영상을 맡고 있으면 요소 볼륨은 1 로 두고 gain 으로만 조절한다 */
    const wa = !!(CONC_AUDIO.gain && CONC_AUDIO.nodeEl === cv && CONC_AUDIO.ctx && CONC_AUDIO.ctx.state === 'running');
    if (wa) { try { cv.volume = 1; } catch (e) {} }
    else if (Math.abs(cv.volume - targetVol) > 0.02) { cv.volume = targetVol; }
  }
  /* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — 무대 전광판(콘서트장 LED)이 소리를 내고 있으면
     거리와 상관없이 광장 BGM 은 항상 음소거·정지한다. (예전에는 콘서트장 28m 안에서만 막아서,
     광장에서 BGM 이 몇 초마다 다시 끼어들었다) 전광판이 조용해지면 아래 tvBgmPaused 복구가 이어 준다. */
  if (stageScreenSounding()) {
    CONC.resumeBgm = true;
    if (audio && (!audio.paused || !audio.muted)) {
      audio.muted = true;
      try { audio.pause(); } catch (e) {}
    }
    if (musicOn && !tvBgmPaused) {
      tvBgmPaused = true;
      paintSound();
    }
    return;
  }
  if (tvBgmPaused) {
    /* 2026-12-23 pm6 — 야외 단일 소스가 무대 LED 로 정해져 있는 동안에는 BGM 을 되살리지 않는다
       (영상이 버퍼링/첫 재생 대기 중에 BGM 이 끼어드는 것 방지). 무대 LED 가 실제로 안 나면 아래에서 마저 끈다. */
    if (stageIsDesignatedSource() && !stageScreenSounding()) return;
    tvBgmPaused = false;
    if (!state.inCabin) {
      if (audio) audio.muted = false;
      if (musicOn && audio) {
        if (bgmMode === 'haneum' && radioSync) radioApply(false, false);
        if (audio.paused) {
          tvBgmResumeAt = Date.now();
          audio.play().catch(() => {});
        }
      }
    }
    paintSound();
    return;
  }
  /* iOS 사파리·앱 전환 등으로 musicOn 상태인데 audio 가 잠깐 멈춰 있으면 자동으로 다시 이어 준다 */
  /* (2026-12-16 pm) 여기서 쓰는 concertAudioPlaying 이 다른 함수(resumeAllAudioAfterReturn)의
     지역 변수라 이 함수에서 늘 ReferenceError 가 났다 — 콘서트 음원이 재생 중이면 BGM 을 되살리지
     않는다는 뜻 그대로 이 자리에서 같은 식으로 계산한다. */
  const nearConcNow = !!(CONC.applied && world.concertHallPos && dist2(player.pos, world.concertHallPos) < 28);
  const concertAudioPlaying = !!((CONC.inHall || nearConcNow) && world.concertScreen && !world.concertScreen.muted && world.concertScreen.video && !world.concertScreen.video.paused);
  if (musicOn && !haneumSiActive && state.started && !document.hidden && !state.inCabin && audio && audio.paused && !audio.ended && !concertAudioPlaying && !stageIsDesignatedSource()) {
    const now = Date.now();
    if (now - tvBgmResumeAt > 1500) {
      tvBgmResumeAt = now;
      audio.muted = false;
      if (bgmMode === 'haneum' && radioSync) radioApply(false, false);
      audio.play().catch(() => {});
    }
  }
}

/* 사람이 직접 광장 노래를 켤 때 — 전광판이 소리를 내고 있으면 전광판을 음소거하고 안내한다.
   (전광판이 이미 조용하면 사용자의 소리 설정은 건드리지 않는다) */
function plazaMusicTakesOverTv() {
  if (!TV_PUBLIC) return false;
  if (tvAudibleNow()) {
    tv.muted = true;
    tv.soundByUser = true;
    tv.autoplayBlocked = false;
    tvApplyMute();
    tvPaintSound();
    toast('🔇 전광판 소리를 끄고 광장 노래를 켰어요', 2400);
    return true;
  }
  /* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — 광장 노래를 직접 켜면 무대 전광판 소리도 비켜 준다 */
  if (stageScreenSounding() || stageIsDesignatedSource()) {
    concSoundByUser = true;
    world.concertScreen.setMuted(true);
    paintConcertTvUI();
    toast('🔇 무대 전광판 소리를 끄고 광장 노래를 켰어요', 2400);
    return true;
  }
  return false;
}

/* 같은 채널·같은 시작시각으로 전광판을 맞춘다 (방송 수신·새로 입장·직접 선택 모두 여기로) */
function tvJoin(idx, startedAt, opts = {}) {
  if (Date.now() < CONSTELLATION_ONLY_UNTIL) idx = 0;
  const ch = tvChannel(idx);
  if (!ch) return;
  tv.idx = idx;
  tv.startedAt = Number(startedAt) || Date.now();
  tv.paused = !!opts.paused;
  tvBooted = true;
  tvMakeVideo(idx);
  /* 채널을 바꾸면 이전 채널 영상은 멈추고 음소거한다 — 화면 뒤에서 소리가 계속 나거나
     두 채널 소리가 겹치지 않게 (지금 채널만 광장에 들린다) */
  (tv.els || []).forEach((e, i) => {
    if (!e || i === idx) return;
    e.muted = true;
    if (!e.paused) { try { e.pause(); } catch (err) {} }
  });
  /* 첫 프레임이 아직 안 왔더라도 간판의 CH 표시는 바로 새 채널로 — 잠깐 옛 채널 번호가 남지 않게 */
  if (world.tiktokBoard && world.tiktokBoard.setChannelPlate) world.tiktokBoard.setChannelPlate(ch);
  tvApplyBoard();
  if (tv.paused) {
    const el = tvCurEl();
    if (el) {
      try { el.pause(); } catch (err) {}
      if (opts.at != null) {
        const at = Number(opts.at) || 0;
        if (tvPartList(idx)) { const { k, off } = tvPartAt(idx, at); tvUsePart(idx, k, { off }); }
        else { try { el.currentTime = at; } catch (err) {} }
      }
    }
  } else {
    tvPlayEl({ seek: true });
  }
  tvPaintNow();
  tvPaintSheet();
  tvDriftStart();
}

/* 채널 목록 창에서도, ◀ ▶ 로도, 전광판을 눌러서도 모두 이 길로 들어온다 */
function tvSelect(idx) {
  const ch = tvChannel(idx);
  if (!ch || !TV_PUBLIC) return;
  /* 2026-12-23 — 사용자가 직접 고른 채널은 그 재생을 존중 (자동 UTC 시계 동기화 잠시 보류) */
  tv.manual = true;
  /* 내가 직접 누른 것 = 사용자 제스처 — 이때는 소리를 켜고 무대 전광판 소리는 끈다 */
  tv.muted = false;
  tv.soundByUser = false;
  tv.autoplayBlocked = false;
  if (world.concertScreen && !world.concertScreen.muted) {
    world.concertScreen.setMuted(true);
    paintConcertTvUI();
  }
  const same = tv.idx === idx && !tv.paused && tv.startedAt && (Date.now() - tv.startedAt) < TV_SYNC_FRESH_MS;
  const startedAt = same ? tv.startedAt : Date.now();
  tvJoin(idx, startedAt);
  tvPaintSound();
  if (same) return;                 // 같은 채널을 다시 눌렀으면 그 장면 그대로 이어 본다
  tvLatest = { idx, startedAt };
  tvBroadcastSync({ videoIdx: idx, startedAt, paused: false, nick: myNick });
  pushTvSyncRemote(idx, startedAt);
  toast(`📺 CH ${tvPad(idx)} · ${ch.title} — 다 같이 보는 중!`, 2200);
}

/* 전광판 화면에서 어느 영역을 눌렀는지 — 좌 20% = 이전 채널, 우 20% = 다음 채널, 가운데 60% = 재생/일시정지 */
const TV_ZONE_EDGE = 0.2;
function tvZoneAtUV(u) {
  if (!(typeof u === 'number' && isFinite(u))) return 'center';
  if (u <= TV_ZONE_EDGE) return 'prev';
  if (u >= 1 - TV_ZONE_EDGE) return 'next';
  return 'center';
}

/* 같은 묶음 안에서 다음(이전) 채널 index 를 돌려준다.
   · 에딧 채널(TV_EDIT_CHANNELS · cat 'edit')을 보는 중: 에딧 편(TV_EDIT_CHANNELS.length) 안에서만 순환 — 마지막 편이 끝나면 다시 첫 번째(에딧 idx 0 = CH 47)으로
   · 일반 채널을 보는 중: 일반 채널(TV_CHANNELS 앞쪽, vlog+music) 안에서만 순환 — 에딧으로 섞여 들어가지 않는다
   (2026-12-21 윤승 님 "그리고 에딧만 쭉 자동재생되개") */
function tvNextInGroup(cur, dir = 1) {
  const n = TV_CHANNELS.length;
  if (!n) return null;
  const s = dir < 0 ? -1 : 1;
  const isEdit = (i) => !!TV_CHANNELS[i] && tvChannelCat(TV_CHANNELS[i]) === 'edit';
  const group = [];
  const curIsEdit = cur != null && cur >= 0 && cur < n && isEdit(cur);
  for (let i = 0; i < n; i++) {
    if (isEdit(i) === curIsEdit) group.push(i);
  }
  if (!group.length) return null;
  let pos = group.indexOf(cur);
  if (pos < 0) pos = s > 0 ? -1 : 0;
  return group[((pos + s) % group.length + group.length) % group.length];
}

/* ◀ ▶ 로 채널을 넘긴다 (같은 묶음 안에서 마지막 → 처음으로 순환) */
function tvStep(dir) {
  const n = TV_CHANNELS.length;
  if (!TV_PUBLIC || !n || !dir) return;
  const next = tvNextInGroup(tv.idx == null ? (dir > 0 ? -1 : 0) : tv.idx, Math.sign(dir));
  if (next != null) tvSelect(next);
}
function tvNext() { tvStep(1); }
function tvPrev() { tvStep(-1); }

/* 영상이 끝까지 재생되면 현재 음소거 설정을 유지한 채 다음 채널로 자동 전환
   · 에딧 상영회 채널은 에딧끼리만 이어서 재생, 마지막 편 → 첫 번째 에딧(CH 47)으로 무한 루프
   · 일반 채널은 일반 채널끼리만 순환(에딧 채널로 넘어가지 않는다) */
function tvAutoNext() {
  const n = TV_CHANNELS.length;
  if (!TV_PUBLIC || !n) return;
  if (Date.now() < CONSTELLATION_ONLY_UNTIL) {
    tvJoin(0, Date.now(), { paused: false });
    return;
  }
  /* 🕒 2026-12-23 — 자동 시청 동기화(기본 ON): 팬콘 루프는 영상이 끝나면 UTC 시계 동기화로 다음 장면에 맞춘다 */
  if (TV_AUTO_SYNC.on && TV_CHANNELS.length >= TV_BASE_COUNT + TV_EDIT_CHANNELS.length) {
    const wasEdit = tv.idx != null && tv.idx >= TV_BASE_COUNT;
    if (wasEdit || tv.manual) {
      tv.manual = false;
      if (tvClockSync(true)) return;
    }
  }
  const next = tvNextInGroup(tv.idx == null ? null : tv.idx, 1);
  if (next == null) return;
  const ch = tvChannel(next);
  if (!ch) return;
  const startedAt = Date.now();
  tvJoin(next, startedAt);
  tvPaintSound();
  tvLatest = { idx: next, startedAt };
  tvBroadcastSync({ videoIdx: next, startedAt, paused: false, nick: myNick });
  pushTvSyncRemote(next, startedAt);
}

/* 전광판 화면을 톡 눌렀을 때 — 소리가 잠겨 있으면 켜고, 이미 재생 중이면 일시정지하지 않는다 */
function tvBoardTap() {
  if (!TV_PUBLIC || !world.tiktokBoard) return false;
  if (tv.idx == null) { tvSelect(tvLatest ? tvLatest.idx : 0); return true; }
  const el = tvCurEl();
  if (!el) return false;
  if (tv.muted) {
    tvSetSound(true);
    toast('🔊 전광판 소리를 켰어요', 1200);
    return true;
  }
  if (el.paused || tv.paused) {
    tv.paused = false;
    tv.startedAt = Date.now() - tvVirtualPos() * 1000;
    tvPlayEl();
    tvBroadcastSync({ videoIdx: tv.idx, startedAt: tv.startedAt, paused: false, nick: myNick });
    pushTvSyncRemote(tv.idx, tv.startedAt);
    toast('▶ 전광판 다시 재생', 1000);
    tvPaintNow();
  }
  return true;
}

/* 소리 켜기/음소거 — 켜면 광장 BGM 은 잠시 멈추고, 끄면 다시 이어진다 */
function tvSetSound(on) {
  tv.muted = !on;
  if (on) {
    tv.soundByUser = false;
    tv.autoplayBlocked = false;
    if (world.concertScreen && !world.concertScreen.muted) {
      world.concertScreen.setMuted(true);
      paintConcertTvUI();
    }
  } else {
    tv.soundByUser = true;
    if (CONC.applied && world.concertScreen && !concSoundByUser && !state.inCabin && audiblyPreferStage()) {
      world.concertScreen.setMuted(false);
      paintConcertTvUI();
    }
  }
  const el = tvCurEl();
  if (el) {
    tvApplyMute();
    if (on && el.paused && !tv.paused) tvPlayEl({ seek: true });
  }
  tvPaintSound();
  /* 켜면 즉시 광장 BGM 정지, 끄면 즉시 라디오 위치로 이어 재생 (판단은 bgmDuckTick 한 곳에서) */
  bgmDuckTick();
}

function tvPaintSound() {
  if (tkSoundEl) {
    tkSoundEl.textContent = tv.muted ? '🔊 소리 켜기' : '🔇 음소거';
    tkSoundEl.setAttribute('aria-label', tv.muted ? '전광판 소리 켜기' : '전광판 음소거');
    tkSoundEl.classList.toggle('on', !tv.muted);
    tkSoundEl.classList.toggle('prompt', !!(tv.muted && tv.autoplayBlocked));
  }
}

/* 지금 재생 중인 채널 정보를 목록 머리에 반영 */
function tvPaintNow() {
  const ch = tvChannel(tv.idx);
  if (tkNowEl) {
    tkNowEl.textContent = ch ? `CH ${tvPad(tv.idx)} · ${ch.title}${tv.paused ? ' (일시정지)' : ''}` : '—';
  }
  if (tkModalEl) tkModalEl.classList.toggle('paused', !!tv.paused);
}

function tvPaintSheet() {
  if (!tkListEl) return;
  Array.from(tkListEl.querySelectorAll('[data-tv-i]')).forEach((row) => {
    const i = Number(row.dataset.tvI);
    row.classList.toggle('on', i === tv.idx && !tv.paused);
    row.classList.toggle('paused', i === tv.idx && !!tv.paused);
    const badge = row.querySelector('.tk-play');
    if (badge) badge.textContent = i === tv.idx ? (tv.paused ? '⏸' : '▶') : '›';
  });
}

/* ---------------------------------------------- 재생바(시크바) — 📺 전광판 보기 창 안
   · 열려 있는 동안 requestAnimationFrame 으로 지금 재생 위치를 부드럽게 따라간다
   · 드래그/터치 중에는 덮어쓰지 않고, 놓는 순간(currentTime 이동)에 tv_sync 로 광장 전체를 맞춘다 */
function tvFmtTime(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const m = Math.floor(s / 60);
  return `${String(m).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

function tvPaintSeek() {
  if (!tkSeekEl || !tkTimeEl) return;
  const el = tvCurEl();
  const dur = tvDuration();
  const cur = el ? Math.max(0, Math.min(tvVirtualPos(), dur || 0)) : 0;
  if (tkSeeking) return;                    // 사용자가 잡고 있는 동안은 시간 표시를 방해하지 않는다
  const frac = dur > 0 ? cur / dur : 0;
  const v = String(Math.round(frac * 1000));
  if (tkSeekEl.value !== v) tkSeekEl.value = v;
  tkSeekEl.style.setProperty('--p', (frac * 100).toFixed(2) + '%');
  if (tkSeekEl.disabled !== !(dur > 0)) tkSeekEl.disabled = !(dur > 0);
  const txt = `${tvFmtTime(cur)} / ${dur > 0 ? tvFmtTime(dur) : '--:--'}`;
  if (tkTimeEl.textContent !== txt) tkTimeEl.textContent = txt;
}

function tvSeekStart() { tkSeekRaf && cancelAnimationFrame(tkSeekRaf); tkSeekRaf = 0; }
function tvSeekStep() {
  if (!tvSheetOpen) { tkSeekRaf = 0; return; }
  tvPaintSeek();
  tkSeekRaf = requestAnimationFrame(tvSeekStep);
}
function tvSeekLoop() {
  tvSeekStart();
  if (!tvSheetOpen) return;
  tkSeekRaf = requestAnimationFrame(tvSeekStep);
}

/* 시크바로 고른 지점으로 실제 영상을 옮기고, 시작 시각을 역산해 광장 전체(tv_sync)를 같이 맞춘다 */
function tvSeekTo(sec) {
  const el = tvCurEl();
  if (!el || tv.idx == null) return false;
  const dur = tvDuration();
  if (!(dur > 0)) return false;
  const t = Math.max(0, Math.min(Number(sec) || 0, dur - 0.15));
  if (tvPartList(tv.idx)) {
    const { k, off } = tvPartAt(tv.idx, t);
    tvUsePart(tv.idx, k, { off, autoplay: !tv.paused });
  } else {
    try { el.currentTime = t; } catch (err) {}
  }
  /* 흔들림 보정(tvDriftTick)이 같은 장면을 기준으로 삼도록 시작 시각도 같이 옮긴다 */
  tv.startedAt = Date.now() - t * 1000;
  tvLatest = { idx: tv.idx, startedAt: tv.startedAt };
  if (tv.paused) {
    tvBroadcastSync({ videoIdx: tv.idx, startedAt: tv.startedAt, paused: true, at: t, nick: myNick });
  } else {
    if (el.paused) tvPlayEl();
    tvBroadcastSync({ videoIdx: tv.idx, startedAt: tv.startedAt, paused: false, nick: myNick });
  }
  pushTvSyncRemote(tv.idx, tv.startedAt);
  tkSeeking = false;
  tvPaintSeek();
  return true;
}

/* ---------------------------------------------- 🎤 무대 전광판 창 재생바 (#ctv-seek) · 전광판 소스 판별 (2026-12-18 → 2026-12-19 미니 재생바 제거)
   2026-12-19 윤승 님: 광장·무대 전광판을 가까이서 볼 때 화면 위에 자동으로 뜨던 미니 재생바(#watch-bar)는 제거.
   · 재생바는 채널보기 창 안(#tk-seek, #ctv-seek)에서만 나온다 — 화면 위에 따로 붙는 바는 없다.
   · watchBarSource()/watchBarSeekTo()는 화면 표시 없이 소스 판별·이동용으로만 남긴다(검증 훅 등). */
let ctvSeekEl = null, ctvTimeEl = null, ctvSeeking = false;

function watchBarSource() {
  if (!state.started || state.intro) return null;
  /* 1) 콘서트장 무대 전광판 — 콘서트장 안이거나 마당 28m 안 */
  if (CONC.applied && world.concertScreen && (CONC.inHall || (world.concertHallPos && dist2(player.pos, world.concertHallPos) < 28))) {
    const scr = world.concertScreen;
    const v = scr.video;
    if (!v) return null;
    const idx = scr.plIdx >= 0 ? scr.plIdx : 0;
    const item = CONCERT_SCREEN_PLAYLIST[idx] || CONCERT_SCREEN_PLAYLIST[0];
    const title = item ? (typeof item === 'string' ? item : item.title) : '무대 전광판';
    const dur = (isFinite(v.duration) && v.duration > 0) ? v.duration : 0;
    return {
      kind: 'conc', ch: 'CH ' + String(idx + 1).padStart(2, '0'), title,
      cur: v.currentTime || 0, dur, paused: !!v.paused,
    };
  }
  /* 2) 광장 전광판 — 22m + 여유 4m 안에서 보고 있을 때 */
  if (TV_PUBLIC && world.tiktokBoard && world.tiktokBoard.pos && !CONC.inHall && tv.idx != null
    && dist2(player.pos, world.tiktokBoard.pos) < (TV_AUDIBLE_RANGE + 4)) {
    const ch = tvChannel(tv.idx);
    const dur = tvDuration();
    const el = tvCurEl();
    const cur = el ? Math.max(0, Math.min(tvVirtualPos(), dur || 0)) : 0;
    return {
      kind: 'tv', ch: 'CH ' + tvPad(tv.idx), title: ch ? ch.title : '전광판',
      cur, dur, paused: !!tv.paused,
    };
  }
  return null;
}

/* 콘서트장 무대 전광판을 t초 지점으로 — 시작 시각도 같이 옮겨 다른 기기와 같은 장면을 이어 본다 */
function concertSeekTo(sec) {
  const scr = world.concertScreen;
  const v = scr && scr.video;
  if (!v) return false;
  const dur = (isFinite(v.duration) && v.duration > 0) ? v.duration : 0;
  if (!(dur > 0)) return false;
  const t = Math.max(0, Math.min(Number(sec) || 0, dur - 0.15));
  try { v.currentTime = t; } catch (e) {}
  scr.startedAt = Date.now() - t * 1000;
  /* 2026-12-23 — 직접 시크한 화면은 그 재생을 존중 (자동 시계 동기화 보류) */
  CONC.screenManual = true;
  if (v.paused) { try { v.play().catch(() => {}); } catch (e) {} }
  try { broadcast('conc_sync', { idx: scr.plIdx, startedAt: scr.startedAt, nick: myNick }); } catch (e) {}
  try { pushConcertTvSyncRemote(scr.plIdx, scr.startedAt); } catch (e) {}
  paintConcertTvUI();
  return true;
}

function watchBarSeekTo(frac) {
  const f = Math.max(0, Math.min(1, Number(frac) || 0));
  const src = watchBarSource();
  if (!src || !(src.dur > 0)) return false;
  if (src.kind === 'tv') return tvSeekTo(f * src.dur);
  if (src.kind === 'conc') return concertSeekTo(f * src.dur);
  return false;
}

/* 콘서트장 무대 전광판 채널 창 안 재생바 바인딩 (화면 위 미니 재생바는 2026-12-19 제거) */
function ctvSeekInit() {
  ctvSeekEl = document.getElementById('ctv-seek');
  ctvTimeEl = document.getElementById('ctv-time');
  if (ctvSeekEl && !ctvSeekEl._bound) {
    ctvSeekEl._bound = true;
    ctvSeekEl.addEventListener('input', () => {
      ctvSeeking = true;
      const f = Math.max(0, Math.min(1, (Number(ctvSeekEl.value) || 0) / 1000));
      ctvSeekEl.style.setProperty('--p', (f * 100).toFixed(2) + '%');
      const v = world.concertScreen && world.concertScreen.video;
      const dur = v && isFinite(v.duration) && v.duration > 0 ? v.duration : 0;
      if (ctvTimeEl) ctvTimeEl.textContent = `${tvFmtTime(f * dur)} / ${dur > 0 ? tvFmtTime(dur) : '--:--'}`;
    });
    const endC = () => {
      if (!ctvSeeking) return;
      ctvSeeking = false;
      const v = world.concertScreen && world.concertScreen.video;
      const dur = v && isFinite(v.duration) && v.duration > 0 ? v.duration : 0;
      const f = Math.max(0, Math.min(1, (Number(ctvSeekEl.value) || 0) / 1000));
      if (dur > 0) concertSeekTo(f * dur);
    };
    ctvSeekEl.addEventListener('change', endC);
    ctvSeekEl.addEventListener('pointerup', endC);
    ctvSeekEl.addEventListener('pointercancel', endC);
    ctvSeekEl.addEventListener('touchend', endC);
    ctvSeekEl.addEventListener('keyup', endC);
    ['pointerdown', 'touchstart', 'click'].forEach((ev) => ctvSeekEl.addEventListener(ev, (e) => e.stopPropagation()));
  }
}

function paintConcertSeek() {
  const sheet = document.getElementById('concert-tv-sheet');
  if (!sheet || !sheet.classList.contains('open') || !ctvSeekEl) return;
  if (ctvSeeking) return;
  const v = world.concertScreen && world.concertScreen.video;
  const dur = v && isFinite(v.duration) && v.duration > 0 ? v.duration : 0;
  const cur = v ? Math.max(0, Math.min(v.currentTime || 0, dur || 0)) : 0;
  const frac = dur > 0 ? cur / dur : 0;
  const val = String(Math.round(frac * 1000));
  if (ctvSeekEl.value !== val) ctvSeekEl.value = val;
  ctvSeekEl.style.setProperty('--p', (frac * 100).toFixed(2) + '%');
  if (ctvSeekEl.disabled !== !(dur > 0)) ctvSeekEl.disabled = !(dur > 0);
  if (ctvTimeEl) {
    const txt = `${tvFmtTime(cur)} / ${dur > 0 ? tvFmtTime(dur) : '--:--'}`;
    if (ctvTimeEl.textContent !== txt) ctvTimeEl.textContent = txt;
  }
}

/* 매 프레임 — 채널보기 창 안 재생바만 갱신한다 (화면 위 미니 재생바 #watch-bar 는 2026-12-19 제거) */
function watchBarTick(dt) {
  if (!ctvSeekEl) ctvSeekInit();
  paintConcertSeek();
}

/* 🕒 2026-12-23 윤승 님 — "그리고 전광판 영상들은 모두 동기화되기"
   자동 동시 시청 동기화 모드(기본 ON) — 광장 메인 전광판의 팬콘 8편(TV_EDIT_CHANNELS)을
   UTC 시계(clockLoopAt)로 맞춘다. 사용자가 수동으로 채널을 고르면(tv.manual) 그 재생을 존중하고,
   영상이 끝나거나 탭으로 돌아올 때 다시 자동 동기화로 합류한다. */
const TV_AUTO_SYNC = { on: true };
function tvClockSync(force = false) {
  if (!TV_PUBLIC || !TV_AUTO_SYNC.on || tv.manual) return false;
  if (Date.now() < CONSTELLATION_ONLY_UNTIL) return false;
  if (TV_CHANNELS.length < TV_BASE_COUNT + TV_EDIT_CHANNELS.length) return false;
  const c = clockLoopAt(TV_EDIT_CHANNELS);
  if (!c) return false;
  const targetIdx = TV_BASE_COUNT + c.idx;
  const startedAt = Date.now() - c.off * 1000;
  if (!tvBooted || tv.idx !== targetIdx) {
    tvJoin(targetIdx, startedAt, { paused: false });
    tvLatest = { idx: targetIdx, startedAt };
    try { tvPaintSound(); tvPaintSheet(); } catch (e) {}
    return true;
  }
  if (tv.paused) return false;
  const el = tvCurEl();
  if (!el) return false;
  if (el.readyState >= 1) {
    const cur = Number(el.currentTime) || 0;
    const diff = Math.abs(cur - c.off);
    const dur = Number(el.duration) || 0;
    if ((diff > 2.5 || (force && diff > 1.2)) && c.off < (dur || 1e9)) {
      try { el.currentTime = c.off; } catch (e) {}
    }
  }
  if (el.paused && !el.ended) { try { el.play().catch(() => {}); } catch (e) {} }
  return true;
}
/* 1.5초마다 '지금쯤 이 장면이어야 한다'와 비교해 0.8초 이상 벌어지면 다시 맞춘다 */
function tvDriftStart() {
  clearInterval(tv.driftTimer);
  tv.driftTimer = setInterval(tvDriftTick, 1500);
  tvDriftTick();
}
function tvDriftTick() {
  if (tv.idx == null || tv.paused) return;
  const el = tvCurEl();
  if (!el || el.paused) return;
  const dur = tvDuration();
  if (!dur) return;
  const exp = tvElapsedSec() % dur;
  if (tvPartList(tv.idx)) {
    const { k, off } = tvPartAt(tv.idx, exp);
    if ((tv.part[tv.idx] || 0) !== k) { tvUsePart(tv.idx, k, { off }); return; }
    if (Math.abs((el.currentTime || 0) - off) > 0.8 && el.readyState >= 1) {
      try { el.currentTime = off; } catch (err) {}
    }
    return;
  }
  const cur = el.currentTime || 0;
  let diff = Math.abs(cur - exp);
  if (diff > dur / 2) diff = dur - diff;      // 반 바퀴 넘게 차이 나면 반대쪽이 가깝다
  if (diff > 0.8) { try { el.currentTime = exp; } catch (err) {} }
}

/* 콘서트 무대 전광판: 영상이 멈춰 있으면 이어서 play()만 해 준다 (재생 중에는 절대 강제 seek를 걸지 않아 끊김 방지) */
setInterval(() => {
  /* 🕒 2026-12-23 — 2초마다 세 화면(팬콘 8편 · 무대 LED · 세로형 TV) UTC 시계 동기화 점검 (2.5초 이상 벌어지면 재시크) */
  try { tvClockSync(false); } catch (e) {}
  try { concertClockSync(false); } catch (e) {}
  try { verticalTvClockSync(false); } catch (e) {}
  const scr = world.concertScreen;
  if (CONC.applied && scr && scr.video) {
    const v = scr.video;
    if (v.paused && !v.ended && (!scr.muted || CONC.inHall)) {
      try { v.play().catch(() => {}); } catch (e) {}
    }
  }
  /* 메인 전광판 디코더 절전 — 무대 LED 가 단일 소스인 야외에서는 멀어지면(28m 밖) 메인 전광판 영상 디코더를 쉬게 해
     무대 전광판 영상이 끊기지 않게 한다. 2026-12-23 pm6 — 사용자가 메인 전광판 소리를 직접 켠 경우
     (audiblyPreferStage() false)에는 거리와 상관없이 디코더를 살려 둔다(전광판 소리가 광장 어디서나 들리게). */
  const tb = world.tiktokBoard;
  const tvEl = tvCurEl();
  if (CONC.applied && tb && tvEl && !tv.paused) {
    const dTv = Math.hypot(player.pos.x - tb.pos.x, player.pos.z - tb.pos.z);
    const stagePreferred = audiblyPreferStage();
    if ((CONC.inHall || (stagePreferred && dTv > 28)) && !tvEl.paused && Date.now() >= cabinExitSoundUntil) {
      try { tvEl.pause(); } catch (e) {}
    } else if (!CONC.inHall && tvEl.paused && tv.idx != null && (!stagePreferred || dTv <= 26)) {
      try { tvEl.play().catch(() => {}); } catch (e) {}
    }
  }
}, 2000);

/* ---------------------------------------------- 채널 목록 창 (📺 전광판 보기) */
function buildTvSheet() {
  if (tkModalEl) return true;
  tkModalEl = document.getElementById('tiktok-modal');
  if (!tkModalEl) return false;
  tkListEl = document.getElementById('tk-list');
  tkNowEl = document.getElementById('tk-now');
  tkSoundEl = document.getElementById('tk-sound');
  tkSeekEl = document.getElementById('tk-seek');
  tkTimeEl = document.getElementById('tk-time');
  if (tkSeekEl && !tkSeekEl._bound) {
    tkSeekEl._bound = true;
    /* 드래그하는 동안에는 내가 고른 위치를 그대로 보여 준다 */
    tkSeekEl.addEventListener('input', () => {
      tkSeeking = true;
      const dur = tvDuration();
      const frac = Math.min(1, Math.max(0, (Number(tkSeekEl.value) || 0) / 1000));
      tkSeekEl.style.setProperty('--p', (frac * 100).toFixed(2) + '%');
      if (tkTimeEl) tkTimeEl.textContent = `${tvFmtTime(frac * dur)} / ${dur > 0 ? tvFmtTime(dur) : '--:--'}`;
    });
    /* 놓은 순간(change · 포인터 해제)에 한 번만 이동 — 여러 이벤트가 겹쳐도 tkSeeking 검사로 한 번만 돈다 */
    const endSeek = () => {
      if (!tkSeeking) return;
      const dur = tvDuration();
      const frac = Math.min(1, Math.max(0, (Number(tkSeekEl.value) || 0) / 1000));
      if (!(dur > 0)) { tkSeeking = false; return; }
      tvSeekTo(frac * dur);
    };
    tkSeekEl.addEventListener('change', endSeek);
    tkSeekEl.addEventListener('pointerup', endSeek);
    tkSeekEl.addEventListener('pointercancel', endSeek);
    tkSeekEl.addEventListener('touchend', endSeek);
    tkSeekEl.addEventListener('keyup', endSeek);
    /* 시크바에서 시작한 터치가 전광판 화면 탭·모달 닫기로 새지 않게 */
    ['pointerdown', 'touchstart', 'click'].forEach((ev) => tkSeekEl.addEventListener(ev, (e) => e.stopPropagation()));
  }
  document.getElementById('tk-close')?.addEventListener('click', (e) => { e.stopPropagation(); closeTvSheet(); });
  tkSoundEl?.addEventListener('click', (e) => { e.stopPropagation(); tvSetSound(tv.muted); });
  tkModalEl.addEventListener('click', (e) => { if (e.target === tkModalEl) closeTvSheet(); });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || !tkModalEl || tkModalEl.style.display !== 'flex') return;
    closeTvSheet();
  });
  if (tkListEl && !tkRowsBuilt) {
    tkRowsBuilt = true;
    let tvTab = 'music';
    const tkTabsEl = document.getElementById('tk-tabs');
    const syncTkBar = () => {
      const bar = document.getElementById('tk-scrollbar');
      const thumb = document.getElementById('tk-scrollthumb');
      if (!bar || !thumb || !tkListEl) return;
      const sh = tkListEl.scrollHeight, ch = tkListEl.clientHeight;
      if (sh <= ch + 2) { bar.style.display = 'none'; return; }
      bar.style.display = 'block';
      const th = Math.max(28, Math.round((ch / sh) * bar.clientHeight));
      const maxTop = Math.max(1, bar.clientHeight - th);
      const top = Math.round((tkListEl.scrollTop / Math.max(1, sh - ch)) * maxTop);
      thumb.style.height = th + 'px';
      thumb.style.transform = `translateY(${top}px)`;
    };
    const renderTkTabs = () => {
      if (!tkTabsEl) return;
      const musicCnt = TV_CHANNELS.filter((c) => tvChannelCat(c) === 'music').length;
      const vlogCnt = TV_CHANNELS.filter((c) => tvChannelCat(c) === 'vlog').length;
      const editCnt = TV_CHANNELS.filter((c) => tvChannelCat(c) === 'edit').length;
      const showEdit = editTabAllowed() && editCnt > 0;
      /* 일반 유저가 '🎤 팬콘' 탭을 보고 있다가 공개가 꺼지면 첫 번째 탭(자컨 브이로그)으로 안전 전환 */
      if (tvTab === 'edit' && !showEdit) tvTab = 'vlog';
      tkTabsEl.querySelectorAll('[data-tv-tab]').forEach((btn) => {
        const key = btn.dataset.tvTab;
        const active = key === tvTab;
        if (key === 'edit') {
          btn.hidden = !showEdit;
          btn.style.display = showEdit ? '' : 'none';
          btn.setAttribute('aria-hidden', showEdit ? 'false' : 'true');
        }
        btn.classList.toggle('on', active);
        btn.setAttribute('aria-selected', active ? 'true' : 'false');
        const label = key === 'music' ? `🎵 음악방송 <span class="tk-cnt">(${musicCnt})</span>`
          : key === 'edit' ? `🎤 팬콘 <span class="tk-cnt">(${editCnt})</span>`
          : `🎬 자컨 브이로그 <span class="tk-cnt">(${vlogCnt})</span>`;
        btn.innerHTML = label;
      });
    };
    const renderTkList = (keepScroll = false) => {
      tkListEl.innerHTML = '';
      const items = TV_CHANNELS.map((ch, i) => ({ ch, i })).filter((x) => tvChannelCat(x.ch) === tvTab);
      /* 🎤 팬콘 탭은 첫 번째 팬콘(CH 47)부터 TV_EDIT_CHANNELS 전편이 순서 그대로 깔린다 */
      if (tvTab === 'vlog') {
        const units = [];
        const byBundle = new Map();
        for (const item of items) {
          if (item.ch.bundle) {
            let arr = byBundle.get(item.ch.bundle);
            if (!arr) { arr = []; byBundle.set(item.ch.bundle, arr); units.push(arr); }
            arr.push(item);
          } else {
            units.push([item]);
          }
        }
        items.length = 0;
        for (const u of units.reverse()) items.push(...u);
      }
      items.forEach(({ ch, i }) => {
        const row = document.createElement('button');
        row.type = 'button';
        row.className = 'tk-row';
        row.dataset.tvI = String(i);
        const num = document.createElement('span');
        num.className = 'tk-num';
        num.textContent = `CH ${tvPad(i)}`;
        const thumb = document.createElement('img');
        thumb.className = 'tk-thumb';
        thumb.src = ch.poster || '';
        thumb.alt = '';
        thumb.loading = 'lazy';
        const info = document.createElement('span');
        info.className = 'tk-info';
        const name = document.createElement('b');
        name.className = 'tk-name';
        name.textContent = ch.title || '';
        const sub = document.createElement('small');
        sub.className = 'tk-sub2';
        sub.textContent = ch.sub || '';
        info.append(name, sub);
        const play = document.createElement('span');
        play.className = 'tk-play';
        play.textContent = '›';
        row.append(num, thumb, info, play);
        tkListEl.appendChild(row);
      });
      if (!keepScroll) tkListEl.scrollTop = 0;
      tvPaintSheet();
      requestAnimationFrame(syncTkBar);
    };
    tkListEl._syncBar = syncTkBar;
    tkListEl._setTab = (tab) => {
      if (tab === 'edit' && !editTabAllowed()) tab = 'vlog';
      tvTab = (tab === 'vlog' || tab === 'edit') ? tab : 'music';
      renderTkTabs();
      renderTkList(false);
    };
    tkListEl.addEventListener('scroll', syncTkBar, { passive: true });
    tkTabsEl?.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-tv-tab]');
      if (!btn) return;
      e.stopPropagation();
      tkListEl._setTab(btn.dataset.tvTab);
    });
    tkListEl.addEventListener('click', (e) => {
      const row = e.target.closest('[data-tv-i]');
      if (!row) return;
      const i = Number(row.dataset.tvI);
      if (Number.isInteger(i)) { tvSelect(i); tvPaintSheet(); }
    });
    renderTkTabs();
    renderTkList(false);
  }
  tvPaintSound();
  tvPaintNow();
  tvPaintSheet();
  return true;
}

function openTvSheet() {
  if (!TV_PUBLIC) return;
  if (!buildTvSheet()) return;
  try { window.__trackClick('tv'); } catch (_) {}
  if (tkListEl && tkListEl._setTab && tv.idx >= 0 && TV_CHANNELS[tv.idx]) {
    tkListEl._setTab(tvChannelCat(TV_CHANNELS[tv.idx]));
  }
  tvSheetOpen = true;
  tkModalEl.style.display = 'flex';
  hideContext(ctxTiktok);
  tvPaintNow();
  tvPaintSheet();
  tvPaintSound();
  tvPaintSeek();
  tvSeekLoop();          // 창이 열려 있는 동안 재생 위치를 부드럽게 따라간다
  requestAnimationFrame(() => { if (tkListEl && tkListEl._syncBar) tkListEl._syncBar(); });
}
function closeTvSheet() {
  tvSheetOpen = false;
  tkSeeking = false;      // 드래그 중에 닫혀도 다음에 열 때 이어지지 않게
  tvSeekStart();         // 재생바 갱신 루프 정지
  if (tkModalEl) tkModalEl.style.display = 'none';
  updateContextUI();
}
/* 예전 이름 — 다른 코드·검증 스크립트가 그대로 부를 수 있게 남겨 둔다 */
function openTiktok() { openTvSheet(); }
function closeTiktok() { closeTvSheet(); }

/* ---------------------------------------------- 전광판 양옆 ◀ ▶ 버튼 · 🔊 소리 버튼
   전광판 화면 네 꼭짓점을 카메라로 투영해, 그 양옆에 버튼을 붙인다.
   전광판이 등 뒤로 가면 조용히 사라진다. */
/* 3D 전광판 화면이 화면(뷰포트) 어디에 그려지는지 — 네 꼭짓점을 투영한 사각형 */
function tkBoardScreenRect() {
  const tb = world.tiktokBoard;
  if (!tb || typeof tb.screenQuadWorld !== 'function') return null;
  const quad = tb.screenQuadWorld();
  if (!quad || quad.length !== 4) return null;
  const pts = quad.map((p) => p.clone().project(camera));
  if (pts.some((p) => !isFinite(p.x) || !isFinite(p.y) || p.z > 1)) return null;
  const xs = pts.map((p) => (p.x * 0.5 + 0.5) * innerWidth);
  const ys = pts.map((p) => (-p.y * 0.5 + 0.5) * innerHeight);
  const left = Math.min(...xs), right = Math.max(...xs);
  const top = Math.min(...ys), bottom = Math.max(...ys);
  const w = right - left, h = bottom - top;
  if (!(w > 24 && h > 14)) return null;
  return { left, top, right, bottom, w, h, cx: (left + right) / 2, cy: (top + bottom) / 2 };
}
/* 매 프레임 — 전광판 주변 소리 처리 (플로팅 화면 버튼 없음: 채널 전환은 전광판을 직접 터치) */
let tvAudioAt = 0;
function tvFrameTick(dt, nowMs) {
  if (!TV_PUBLIC) return;
  if (nowMs - tvAudioAt > 350) {
    tvAudioAt = nowMs;
    tvAudioTick();
    /* 화면이 영상으로 안 바뀌어 있으면(첫 로딩 경합) 여기서 한 번 더 올린다 */
    const tb = world.tiktokBoard;
    const el = tvCurEl();
    if (tb && tv.idx != null && !tb.videoOn && el && el.readyState >= 2) tvApplyBoard();
  }
}

/* 전광판 주변에서 영상이 돌면: 캐롤 BGM 일시정지 · 멀어지면 다시 이어 준다 */
function tvAudioTick() {
  const tb = world.tiktokBoard;
  if (!tb || tv.idx == null) { bgmDuckTick(); return; }   // 전광판이 없거나 꺼져 있으면 BGM 을 되살린다
  const el = tvCurEl();
  if (!el) { bgmDuckTick(); return; }
  tvApplyMute();                       // 오두막 안·16m 밖·한음시에는 영상 소리는 조용히
  /* 실제로 소리가 나고 있는 시각을 적어 둔 뒤, 겹침 방지 판단은 bgmDuckTick 에 맡긴다.
     (한음시 1분 동안은 bgmDuckTick 이 스스로 비켜 준다 — 별자리 BGM 이 우선) */
  if (!el.muted && !el.paused && !el.ended) tv.lastPlayingAt = Date.now();
  bgmDuckTick();
}

/* 서버(winter_snow_creations)에 마지막 선택을 한 행으로 남긴다 — 새로 들어온 사람이 이걸로 맞춘다 */
async function pushTvSyncRemote(videoIdx, startedAt) {
  const syncCh = tvChannel(videoIdx);
  if (syncCh && syncCh.adminOnly && !EDIT_PUB) return;      // 에딧 채널은 '에딧 채널 일반 공개' ON 일 때만 DB 동기화(tv_sync_state)에 남긴다
  try {
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(TV_SYNC_ID)}`, {
      method: 'DELETE',
      headers: SB_HEADERS,
      keepalive: true,
    });
    await fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify({
        id: TV_SYNC_ID,
        kind: 'tv_sync',
        x: Number(videoIdx) || 0,                 // 채널 번호 (0부터)
        z: Number(startedAt) || Date.now(),       // 시작 시각(ms) — double precision 이라 정확히 들어간다
        rot: 0,
        scarf: 0,
        nickname: String(myNick || '').slice(0, 12),
        species: 'play',
        owner_id: String(myOwnerId || ''),
        created_at: new Date().toISOString(),
      }),
      keepalive: true,
    });
  } catch (err) { /* 서버가 없어도 방송으로는 동기화된다 */ }
}

/* 입장 직후 서버에서 마지막 선택을 읽어 전광판을 켠다 (없거나 오래됐으면 1번 채널 새로 시작) */
async function loadTvSyncRemote() {
  if (!TV_PUBLIC) return null;
  if (tvBooted) return tvLatest;
  let latest = null;
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(TV_SYNC_ID)}&select=id,kind,x,z,nickname,created_at`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (res.ok) {
      const rows = await res.json();
      const r = Array.isArray(rows) ? rows[0] : null;
      if (r && r.kind === 'tv_sync') {
        const idx = Number(r.x);
        const startedAt = Number(r.z);
        const age = Date.now() - startedAt;
        if (idx >= 0 && startedAt > 0 && age <= TV_SYNC_FRESH_MS && age > -60000) {
          if (idx < TV_CHANNELS.length) {
            latest = { idx, startedAt };
          } else if (idx >= TV_BASE_COUNT && idx < TV_BASE_COUNT + TV_EDIT_CHANNELS.length) {
            /* 일반 유저 부팅: cfgLoad 보다 먼저 읽혀 TV_CHANNELS 에 에딧 채널이 아직 없다 —
               EDIT_PUB=on 이 적용(applyEditPublic)되는 순간 이 에딧 채널로 맞추도록 보류한다 */
            pendingEditSync = { idx, startedAt, paused: false };
            setTimeout(() => { if (pendingEditSync && !tvBooted) applyEditPublic(); }, 3000);
          }
        }
      }
    }
  } catch (err) { latest = null; }
  if (tvBooted) return latest;            // 읽는 사이에 누가 골랐다
  if (pendingEditSync) return null;       // 공개 여부(cfgLoad)를 기다렸다가 applyEditPublic 이 이어서 맞춘다
  tvLatest = latest;
  tvJoin(latest ? latest.idx : 0, latest ? latest.startedAt : Date.now());
  /* 🕒 2026-12-23 — 자동 동시 시청 동기화: 팬콘 8편이 이미 붙어 있으면 UTC 시계 장면으로 맞춘다 */
  try { tvClockSync(false); } catch (e) {}
  return latest;
}

/* 🎬 2026-12-21 22:05:00 오프닝 리스타트 — 22:05:00~22:05:10 KST 사이에 화면당 1회 CH 47(오프닝, index 46)으로 자동 전환.
   이미 들어와 있던 사람·새로 들어온 사람 모두 오프닝부터 딱 같이 시작한다(로컬 전환만 · DB 쓰기 없음). */
const EDIT_RESTART_AT = Date.parse('2026-12-21T22:05:00+09:00');
let editRestartDone = false;
function editRestartTick() {
  if (editRestartDone) return;
  if (!TV_PUBLIC || state.intro) return;
  if (!(IS_ADMIN || EDIT_PUB)) return;
  const now = Date.now();
  if (now < EDIT_RESTART_AT) return;
  if (now > EDIT_RESTART_AT + 10000) { editRestartDone = true; return; }
  if (TV_CHANNELS.length <= TV_BASE_COUNT) return;   // 에딧 채널 확장 전 (cfgLoad 뒤 applyEditPublic 이 붙인다)
  editRestartDone = true;
  tvLatest = { idx: TV_BASE_COUNT, startedAt: EDIT_RESTART_AT };
  tvJoin(TV_BASE_COUNT, EDIT_RESTART_AT, { paused: false });
  /* 이미 열려 있는 다른 밤비 화면도 같은 오프닝으로 — 방송만(DB 쓰기 없음) */
  try { tvBroadcastSync({ videoIdx: TV_BASE_COUNT, startedAt: EDIT_RESTART_AT, paused: false, nick: myNick }); } catch (e) {}
  try { tvPaintSound(); tvPaintNow(); tvPaintSheet(); } catch (e) {}
}
setInterval(editRestartTick, 250);
setTimeout(editRestartTick, 0);

/* 탭으로 들어오는 소리 잠금 안내 · 탭 전환 뒤 잠시 멈춤 처리만 연결 (플로팅 버튼 없음) */
(function bindTvUi() {
  /* 다른 탭으로 가면 잠시 멈추고, 돌아오면 같은 장면으로 이어서 */
  document.addEventListener('visibilitychange', () => {
    if (!TV_PUBLIC || tv.idx == null) return;
    const el = tvCurEl();
    if (!el) return;
    if (document.hidden) { try { el.pause(); } catch (err) {} }
    else if (!tv.paused) tvPlayEl({ seek: true });
    if (!document.hidden) {
      /* 🕒 2026-12-23 — 탭 복귀 시 세 화면 모두 UTC 시계 동기화로 다시 맞춘다 */
      try { tvClockSync(false); } catch (e) {}
      try { concertClockSync(false); } catch (e) {}
      try { verticalTvClockSync(false); } catch (e) {}
    }
  });
  tvPaintSound();
})();

/* ---------------------------------------------- 캠프파이어 통나무 스툴 앉기 */
function nearestCampStool(maxD = 2.6) {
  if (!world.campStools || !world.campStools.length) return -1;
  let best = -1, bd = maxD;
  for (let i = 0; i < world.campStools.length; i++) {
    const st = world.campStools[i];
    const d = Math.hypot(player.pos.x - st.pos.x, player.pos.z - st.pos.z);
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}
function sitOnCampStool(i) {
  const st = world.campStools && world.campStools[i];
  if (!st) return;
  if (roast.active) finishRoast(false);
  state.outSeat = i;
  player.pos.set(st.pos.x, st.pos.y + 0.5, st.pos.z);
  player.baseY = st.pos.y + 0.5;
  player.jumpY = 0; player.vy = 0;
  player.yaw = st.yaw; player.targetYaw = st.yaw;
  player.moving = false; player.speed = 0;
  deer.root.position.copy(player.pos);
  deer.root.rotation.y = player.yaw;
  view.yaw = st.yaw + Math.PI;
  view.pitch = 0.26;
  snapCamera();
  playSitSfx(false);
  toast('🔥 모닥불 옆 통나무에 앉았어요');
  updateContextUI();
}
function standFromCampStool() {
  if (state.outSeat == null) return;
  const st = world.campStools && world.campStools[state.outSeat];
  state.outSeat = null;
  if (st) {
    const fx = world.campFirePos || { x: 13, z: 32 };
    let dx = st.pos.x - fx.x, dz = st.pos.z - fx.z;
    const d = Math.hypot(dx, dz) || 1;
    dx /= d; dz /= d;
    const nx = st.pos.x + dx * 1.15;
    const nz = st.pos.z + dz * 1.15;
    player.pos.set(nx, groundHeight(nx, nz), nz);
    player.baseY = player.pos.y;
    deer.root.position.copy(player.pos);
  }
  playSitSfx(true);
  toast('일어났어요!');
  updateContextUI();
}

/* ---------------------------------------------- 전광판 앞 관람용 소파 앉기 (2026-12-10)
   world.sofaSeats(긴 소파 3줄 = 35자리, 1열 9인 + 2열 12인 + 3열 14인)의 좌표·방향을 그대로 쓴다.
   통나무 스툴과 똑같이 앉기/일어서기 효과음 + 자세(pos·act=sit) 방송으로 같이 본다. */
function isSittingOutside() {
  return state.outSeat != null || state.outSofa != null;
}
function sofaSeatFree(i) {
  const s = world.sofaSeats && world.sofaSeats[i];
  if (!s) return false;
  for (const o of others.values()) {
    if (Math.hypot((o.x || 0) - s.pos.x, (o.z || 0) - s.pos.z) < 0.7) return false;
  }
  return true;
}
function nearestSofaSeat(maxD = 3.0, sofaIdx = -1) {
  const list = world.sofaSeats || [];
  let best = -1, bd = maxD;
  for (let i = 0; i < list.length; i++) {
    const s = list[i];
    if (sofaIdx >= 0 && s.sofa !== sofaIdx) continue;
    if (!sofaSeatFree(i)) continue;
    const d = dist2(player.pos, s.pos);
    if (d < bd) { bd = d; best = i; }
  }
  if (best < 0 && sofaIdx >= 0) {           // 자리가 다 찾다면 그 소파의 가장 가까운 자리라도
    for (let i = 0; i < list.length; i++) {
      const s = list[i];
      if (s.sofa !== sofaIdx) continue;
      const d = dist2(player.pos, s.pos);
      if (d < bd) { bd = d; best = i; }
    }
  }
  return best;
}
function sitOnSofa(i) {
  const s = world.sofaSeats && world.sofaSeats[i];
  if (!s) return;
  if (roast.active) finishRoast(false);
  if (state.outSeat != null) { state.outSeat = null; }
  state.outSofa = i;
  const sitY = s.sitY != null ? s.sitY : s.pos.y + 0.56;
  player.pos.set(s.pos.x, sitY, s.pos.z);
  player.baseY = sitY;
  player.jumpY = 0; player.vy = 0;
  player.yaw = s.yaw; player.targetYaw = s.yaw;
  player.moving = false; player.speed = 0;
  deer.root.position.copy(player.pos);
  deer.root.rotation.y = player.yaw;
  /* 앉은 자리에서 전광판 화면이 한눈에 들어오게 — 처음 앉을 때만 시점을 잡고,
     그 뒤로는 사용자가 핀치·휠로 조절한 줌을 그대로 둔다(2026-12-11).
     (예전엔 9 였는데, 그 거리에서는 화면 위아래가 잘리고 캐릭터가 화면 밖으로 나갔다) */
  view.yaw = s.yaw + Math.PI;
  const isMobilePortrait = (window.innerWidth / Math.max(1, window.innerHeight)) < 0.72;
  view.pitch = isMobilePortrait ? 0.04 : -0.04;
  const seatDist = isMobilePortrait ? 14.5 : 12.8;
  if (view.dist < seatDist) view.dist = seatDist;
  view.target.copy(player.pos).add(new THREE.Vector3(0, isMobilePortrait ? 2.7 : 3.1, 0));
  snapCamera();
  playSitSfx(false);
  toast(s.concert ? '💺 콘서트장 객석 의자에 앉았어요 🎤 두 손가락으로 줌' : '🛋️ 전광판 앞 소파에 포근하게 앉았어요 📺 두 손가락으로 줌');
  refreshAllSitLabels();
  updateContextUI();
  broadcastPos();          // 다른 밤비 화면에도 곧바로 앉은 자세
}
function standFromSofa() {
  if (state.outSofa == null) return;
  const s = world.sofaSeats && world.sofaSeats[state.outSofa];
  state.outSofa = null;
  if (s) {
    /* 전광판 쪽(소파 앞)으로 한 걸음 비켜 선다 */
    const fx = Math.sin(s.yaw), fz = Math.cos(s.yaw);
    const nx = s.pos.x + fx * 1.2;
    const nz = s.pos.z + fz * 1.2;
    const ny = groundHeight(nx, nz) + (s.concert ? (world.concertDeckH || 0) : 0);
    player.pos.set(nx, ny, nz);
    player.baseY = player.pos.y;
    deer.root.position.copy(player.pos);
  }
  playSitSfx(true);
  toast('일어났어요!');
  refreshAllSitLabels();
  updateContextUI();
  broadcastPos();
}
function standUpOutside() {
  if (state.outSeat != null) { standFromCampStool(); return; }
  if (state.outSofa != null) { standFromSofa(); return; }
}

function updateContextUI() {
  refreshSnowmanBtn();
  /* 🍰 케이크 먹기 버튼 — 2026-12-19 윤승 님 "케이크먹기 버튼은 케이크근처에서만 활성화":
     생일 모드 야외 광장에서 케이크 근처(nearBirthdayCake)일 때만 보여 준다.
     (🎆 폭죽 버튼은 지금처럼 생일 모드 야외 광장 어디서나 항상 표시) */
  if (cakeEatBtn) {
    const showCakeEat = cakeEatBtnVisible();
    if (cakeEatBtn._lastShow !== showCakeEat) {
      cakeEatBtn._lastShow = showCakeEat;
      cakeEatBtn.classList.toggle('show', showCakeEat);
    }
  }
  if (state.intro) { hideContexts(); return; }
  const nearFire = !state.inCabin && dist2(player.pos, nearestFirePos()) < 7.0;
  const nearSled = !state.inCabin && !!nearestSled(4.2);
  const rudTgt = (!state.inCabin && !state.riding) ? rudMountTarget() : null;
  const nearSign = dist2(player.pos, world.interactives.sign.pos) < 4.2;
  const nearMusic = dist2(player.pos, world.gramophone.pos) < 3.4;
  const free = !state.riding && !roast.active;
  const nearGiant = world.giantSnowman && Math.hypot(player.pos.x - world.giantSnowman.pos.x, player.pos.z - world.giantSnowman.pos.z) < 6.8;
  /* 🎄 트리 꾸미기 버튼은 트리 울타리 근처에서만 — 평소엔 숨겨 화면 버튼을 덜어 낸다 (2026-12-11)
     광장 울타리는 트리 중심에서 반지름 13.5m, 바깥에서 걸어와도 편하게 눌리도록 여유를 둬 17.5m 까지 보여 준다.
     멀리 있을 땐 상단 바의 🎄 트리로 를 눌러 트리 앞으로 날아오면 다시 나타난다. */
  const TREE_DECO_R = 17.5;
  const nearMainTree = !!world.tree && Math.hypot(player.pos.x - world.tree.pos.x, player.pos.z - world.tree.pos.z) < TREE_DECO_R;
  const showDecoBtn = !state.intro && (nearMainTree || nearGiant);
  if (btnTree && btnTree._lastShown !== showDecoBtn) {
    btnTree._lastShown = showDecoBtn;
    btnTree.classList.toggle('away', !showDecoBtn);
  }
  if (btnTree && btnTree._lastGiant !== nearGiant) {
    btnTree._lastGiant = nearGiant;
    const btTxt = btnTree.querySelector('.txt');
    const btEmo = btnTree.querySelector('.emo');
    if (btTxt && btEmo) {
      btEmo.textContent = nearGiant ? '⛄' : '🎄';
      btTxt.textContent = nearGiant ? '왕눈사람 꾸미기' : '트리 꾸미기';
    }
  }

  const nextFire = roast.active ? (roast.ready ? 'ready' : 'stop') : ((nearFire && free) ? 'idle' : 'none');
  if (ctxFire._lastMode !== nextFire) {
    ctxFire._lastMode = nextFire;
    if (nextFire === 'none') hideContext(ctxFire);
    else {
      ctxFire.classList.add('show');
      ctxFire.querySelector('.lbl').textContent = nextFire === 'ready' ? '냠냠 먹기' : (nextFire === 'stop' ? '그만 굽기' : '마시멜로 굽기');
      ctxFire.classList.toggle('ready', nextFire === 'ready');
    }
  }

  const nextSled = !!(nearSled && free);
  if (ctxSled._lastShow !== nextSled) {
    ctxSled._lastShow = nextSled;
    if (nextSled) ctxSled.classList.add('show'); else hideContext(ctxSled);
  }
  /* 🦌 루돌프 근처 — 탑승/동승 창 (만석이면 그렇다고 알려 준다) */
  if (ctxRudolph) {
    const nextRud = !!rudTgt;
    if (ctxRudolph._lastShow !== nextRud) {
      ctxRudolph._lastShow = nextRud;
      if (nextRud) ctxRudolph.classList.add('show'); else hideContext(ctxRudolph);
    }
    if (nextRud) {
      const lbl = ctxRudolph.querySelector('.lbl');
      const emo = ctxRudolph.querySelector('.emo');
      const txt = !rudTgt.seat ? '이미 2명이 타고 있어요'
        : (rudTgt.seat === 2 ? '뒤에 동승하기' : '루돌프 타기');
      if (lbl && lbl.textContent !== txt) lbl.textContent = txt;
      if (emo) emo.textContent = rudTgt.seat === 2 ? '🛷' : '🦌';
      ctxRudolph.classList.toggle('full', !rudTgt.seat);
    }
  }
  /* 2026-12-16 — 관리자 스케이트장이 켜져 있는 동안은 북쪽 눈싸움 대회장 자리가 빙판이므로 안내 창을 띄우지 않는다 */
  const nearArena = world.arena && !world.arenaHiddenBySkate && dist2(player.pos, world.arena.pos) < 12.5;
  /* 2026-12-11 로딩 최적화 — 오두막·투표판 사진은 가까워질 때 미리 받아 둔다(첫 화면에는 안 받음) */
  if (!cabinPhotoWarm && world.cabinDoorPos && !state.inCabin && dist2(player.pos, world.cabinDoorPos) < 22) warmCabinFrames();
  if (world.voteBoard && world.loadVotePhotos && !world._votePhotosAsked && !state.inCabin && dist2(player.pos, world.voteBoard.pos) < 30) {
    world._votePhotosAsked = true;
    try { world.loadVotePhotos(); } catch (_) {}
  }
  {
    /* 🕯️ 케이크 촛불 & 🍰 케이크 먹기 — 케이크(파티 모드)가 켜져 있고 가까이 갔을 때만 */
    const nextCake = !!(free && nearBirthdayCake());
    if (ctxCake && ctxCake._lastShow !== nextCake) {
      ctxCake._lastShow = nextCake;
      if (nextCake) { ctxCake.classList.add('show'); paintCakeBtn(); } else hideContext(ctxCake);
    }
    /* 2026-12-18 윤승 님 — "하나로 만들어 / 왼쪽만 두는게 낫겟지":
       오른쪽 컨텍스트 🍰 케이크 먹기 버튼은 없앴다(왼쪽 고정 #cake-eat-btn 하나만 쓴다)
       같은 날 "생일케이크 후 불기더없애줘"로 #ctx-cake-blow 도 제거했다. */
    const nextPhotoSpot = !!(free && world.nearCakePhotoSpot && world.nearCakePhotoSpot(player.pos.x, player.pos.z, player.pos.y));
    if (ctxCakePhoto && ctxCakePhoto._lastShow !== nextPhotoSpot) {
      ctxCakePhoto._lastShow = nextPhotoSpot;
      if (nextPhotoSpot) ctxCakePhoto.classList.add('show'); else hideContext(ctxCakePhoto);
    }
  }
  if (btnFw) {
    const inHall = !!window.__concInHall;
    const showFw = fireworkAvailable() && !state.intro && !inHall;
    if (btnFw._lastShow !== showFw) { btnFw._lastShow = showFw; btnFw.classList.toggle('show', showFw); }
    /* 자정이 지나 날짜(KST)가 바뀌면 켜 둔 화면에서도 남은 폭죽 표시를 10개로 갱신 */
    if (btnFw._fwDate !== fwTodayKst()) paintFireworkBtn();
  }
  if (ctxArena) {
    const nextArena = !!(nearArena && free);
    if (ctxArena._lastShow !== nextArena) {
      ctxArena._lastShow = nextArena;
      if (nextArena) ctxArena.classList.add('show'); else hideContext(ctxArena);
    }
  }
  if (ctxVote) {
    const nextVote = !!(free && !state.inCabin && world.voteBoard && dist2(player.pos, world.voteBoard.pos) < 9.5);
    if (ctxVote._lastShow !== nextVote) {
      ctxVote._lastShow = nextVote;
      if (nextVote) {
        ctxVote.classList.add('show');
        const lbl = ctxVote.querySelector('.lbl');
        if (lbl) lbl.textContent = voteMine ? `머리색 투표 · ${VOTE_LABEL[voteMine]}` : '머리색 투표';
      } else hideContext(ctxVote);
    }
  }
  if (ctxSongVote) {
    const nextSV = !!(free && !state.inCabin && world.songVoteBoard && dist2(player.pos, world.songVoteBoard.pos) < 10.5);
    if (ctxSongVote._lastShow !== nextSV) {
      ctxSongVote._lastShow = nextSV;
      if (nextSV) {
        ctxSongVote.classList.add('show');
        const lbl = ctxSongVote.querySelector('.lbl');
        if (lbl) lbl.textContent = songVoteMine ? `최애곡 · ${SONG_VOTE_MAP[songVoteMine.key].label}` : '최애곡 투표';
      } else hideContext(ctxSongVote);
    }
  }
  if (ctxSign._lastShow !== free) {
    ctxSign._lastShow = free;
    if (free) ctxSign.classList.add('show'); else hideContext(ctxSign);
  }
  if (ctxTiktok) {
    /* 전광판은 본섭 공개 — 가까이 가면 누구나 📺 전광판 보기(채널 목록) 버튼이 뜬다.
       채널 목록이 떠 있는 동안은 버튼을 숨기고, 닫으면 다시 뜬다. */
    const tkOpen = !!(tkModalEl && tkModalEl.style.display === 'flex');
    const nextTk = !!(TV_PUBLIC && free && !tkOpen && !state.inCabin && world.tiktokBoard && dist2(player.pos, world.tiktokBoard.pos) < TV_AUDIBLE_RANGE);
    if (ctxTiktok._lastShow !== nextTk) {
      ctxTiktok._lastShow = nextTk;
      if (nextTk) ctxTiktok.classList.add('show'); else hideContext(ctxTiktok);
    }
    if (nextTk) {
      const lbl = ctxTiktok.querySelector('.lbl');
      const emo = ctxTiktok.querySelector('.emo');
      if (lbl) lbl.textContent = tv.muted ? '소리 켜기' : '채널 보기';
      if (emo) emo.textContent = tv.muted ? '🔊' : '📺';
    }
  }
  if (ctxRoomFire && !state.inCabin && ctxRoomFire._lastMode !== 'none') {
    hideContext(ctxRoomFire); ctxRoomFire._lastMode = 'none';
  }
  /* 2026-12-23 pm4 윤승 님 "노래선택 탭은 아예없애고" — 축음기 근처의 '노래 선택 🎶' 버튼(ctx-music)은 보여 주지 않는다.
     광장 BGM 자동 재생·라디오 동기화·축음기 3D 터치 시트는 그대로 유지. */
  if (ctxMusic) hideContext(ctxMusic);


  function nearestRoomChair(maxDist = 1.9) {
    if (!world.roomChairs) return null;
    let best = null, bd = maxDist;
    for (const ch of world.roomChairs) {
      const d = dist2(player.pos, ch.pos);
      if (d < bd) { bd = d; best = ch; }
    }
    return best;
  }
  if (ctxRoomFire && !ctxRoomFire._bound) {
    ctxRoomFire._bound = true;
    ctxRoomFire.addEventListener('click', (e) => {
      e.stopPropagation();
      if (!state.inCabin) return;
      world.roomFireOn = !world.roomFireOn;
      if (world.roomFlame) world.roomFlame.visible = world.roomFireOn;
      saveRoomStateRemote('room_fire', 'room_fire', world.roomFireOn ? 1 : 0);
      broadcast('room_fire', { on: world.roomFireOn });
      toast(world.roomFireOn ? '🔥 벽난로에 따뜻한 불이 켜졌어요!' : '벽난로 불을 껐어요');
      updateContextUI();
    });
  }

  /* 침대·소파·피아노는 벽에 붙어 있어 그대로 두면 카메라가 벽과 액자를 정면으로 잡는다.
     방 안쪽에서 캐릭터를 바라보는 시점으로 맞춰 준다. */
  function frameRoomPose(kind) {
    const portrait = (window.innerWidth / Math.max(1, window.innerHeight)) < 0.72;
    if (kind === 'bed') view.yaw = Math.PI / 2;
    else if (kind === 'sofa') view.yaw = -Math.PI / 2;
    /* 2026-12-23 pm5 윤승 님 — "소파앉으면 뷰 이렇게 가장 처음으로 보이게" (IMG_6395):
       남쪽 소파(tvsofa)는 180° 반전 — 방 안쪽(북쪽 · z<19.45)에서 남쪽 벽 세로형 TV + 빨간 소파 + 앉은 내 앞모습을 정면으로.
       북쪽 소파(nsofa)는 반대로 방 안쪽(남쪽)에서 북쪽 벽난로·세로형 TV + 소파를 정면으로 바라본다. */
    else if (kind === 'tvsofa' || kind === 'nsofa') {
      view.yaw = (kind === 'tvsofa') ? Math.PI : 0;
      view.pitch = 0.08;
      view.dist = portrait ? 14.5 : 12.6;
      snapCamera();
      return;
    }
    else if (kind === 'piano') view.yaw = Math.PI / 2;
    else return;
    view.pitch = 0.34;
    const minDist = portrait ? 15.5 : 13.5;
    if (view.dist < minDist) view.dist = minDist;
    snapCamera();
  }

  if (ctxPose && !ctxPose._bound) {
    ctxPose._bound = true;
    let _lastPtrDown = 0;
    

function handlePoseTap(e) {
      e.stopPropagation();
      const nowMs = performance.now();
      if (e.cancelable) e.preventDefault();
      if (nowMs - _lastPtrDown < 550) return;
      _lastPtrDown = nowMs;
      if (!state.inCabin) {
        if (isSittingOutside()) { standUpOutside(); return; }
        const si = nearestCampStool(2.8);
        if (si >= 0) { sitOnCampStool(si); return; }
        const fi = nearestSofaSeat(3.1);
        if (fi >= 0) { sitOnSofa(fi); return; }
        return;
      }
      if (state.roomPose) {
        const wasPiano = state.roomPose === 'piano';
        state.roomPose = null;
        if (state._prePosePos) {
          player.pos.set(state._prePosePos.x, world.roomOriginY + 0.04, state._prePosePos.z);
          state._prePosePos = null;
        }
        player.baseY = world.roomOriginY + 0.04;
        player.pos.y = player.baseY;
        deer.root.position.copy(player.pos);
        deer.root.rotation.x = 0;
        deer.root.rotation.z = 0;
        deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
        if (wasPiano) {
          if (state._pianoTimer) { clearTimeout(state._pianoTimer); state._pianoTimer = null; }
          stopPianoRoomEffect();
          broadcast('piano_play', { id: myId, nick: myNick, active: false });
        }
        toast('일어났어요!');
        playSitSfx(true);
        updateContextUI();
        return;
      }
      state._prePosePos = { x: player.pos.x, z: player.pos.z };
      if (world.roomBedPos && dist2(player.pos, world.roomBedPos) < 5.2) {
        state.roomPose = 'bed';
        player.pos.set(world.roomBedPos.x, world.roomOriginY + 0.85, world.roomBedPos.z + 0.15);
        player.baseY = world.roomOriginY + 0.85;
        player.yaw = 0; player.targetYaw = 0;
        frameRoomPose('bed');
        toast('🛏️ 포근한 침대에 누웠어요');
        playSitSfx(true);
      } else if (world.roomSofaSeats ? world.roomSofaSeats.some((s) => dist2(player.pos, s) < 4.2) : (world.roomSofaPos && dist2(player.pos, world.roomSofaPos) < 4.5)) {
        state.roomPose = 'sofa';
        let pickSeat = world.roomSofaPos;
        if (world.roomSofaSeats && world.roomSofaSeats.length) {
          const free = world.roomSofaSeats.filter((s) => {
            for (const o of others.values()) {
              if (Math.hypot((o.x || 0) - s.x, (o.z || 0) - s.z) < 0.75) return false;
            }
            return true;
          });
          const pool = free.length ? free : world.roomSofaSeats;
          pickSeat = pool.reduce((best, s) => dist2(player.pos, s) < dist2(player.pos, best) ? s : best, pool[0]);
        }
        player.pos.set(pickSeat.x - 0.1, world.roomOriginY + 0.56, pickSeat.z);
        player.baseY = world.roomOriginY + 0.56;
        player.yaw = -Math.PI / 2; player.targetYaw = -Math.PI / 2;
        frameRoomPose('sofa');
        toast('🛋️ 소파에 편하게 앉았어요');
        playSitSfx(true);
      } else if (world.roomTVSofaSeats && world.roomTVSofaSeats.some((s) => dist2(player.pos, s) < 4.2)) {
        /* 2026-12-23 pm4 — 남쪽 벽 세로형 TV 아래 4인용 소파 (방 안쪽을 바라보고 앉는다) */
        state.roomPose = 'tvsofa';
        const tvFree = world.roomTVSofaSeats.filter((s) => {
          for (const o of others.values()) {
            if (Math.hypot((o.x || 0) - s.x, (o.z || 0) - s.z) < 0.75) return false;
          }
          return true;
        });
        const tvPool = tvFree.length ? tvFree : world.roomTVSofaSeats;
        const pickTv = tvPool.reduce((best, s) => dist2(player.pos, s) < dist2(player.pos, best) ? s : best, tvPool[0]);
        player.pos.set(pickTv.x, world.roomOriginY + 0.56, pickTv.z);
        player.baseY = world.roomOriginY + 0.56;
        player.yaw = Math.PI; player.targetYaw = Math.PI;
        frameRoomPose('tvsofa');
        toast('🛋️ TV 소파에 편하게 앉았어요 · 4명까지 나란히 앉아요');
        playSitSfx(true);
      } else if (world.roomNSofaSeats && world.roomNSofaSeats.some((s) => dist2(player.pos, s) < 4.2)) {
        /* 2026-12-23 pm5 — 북쪽 벽난로 앞 4인용 소파 (방 안쪽(+z)을 바라보고 앉는다) */
        state.roomPose = 'nsofa';
        const nFree = world.roomNSofaSeats.filter((s) => {
          for (const o of others.values()) {
            if (Math.hypot((o.x || 0) - s.x, (o.z || 0) - s.z) < 0.75) return false;
          }
          return true;
        });
        const nPool = nFree.length ? nFree : world.roomNSofaSeats;
        const pickN = nPool.reduce((best, s) => dist2(player.pos, s) < dist2(player.pos, best) ? s : best, nPool[0]);
        player.pos.set(pickN.x, world.roomOriginY + 0.56, pickN.z);
        player.baseY = world.roomOriginY + 0.56;
        player.yaw = 0; player.targetYaw = 0;
        frameRoomPose('nsofa');
        toast('🛋️ 벽난로 앞 소파에 편하게 앉았어요 · 4명까지 나란히 앉아요');
        playSitSfx(true);
      } else if (world.roomPianoPos && dist2(player.pos, world.roomPianoPos) < 3.8) {
        state.roomPose = 'piano';
        state._poseSatAt = performance.now();
        player.pos.set(world.roomPianoPos.x, world.roomOriginY + 0.54, world.roomPianoPos.z);
        player.baseY = world.roomOriginY + 0.54;
        player.yaw = world.roomPianoYaw || 0;
        player.targetYaw = player.yaw;
        if (state._pianoTimer) { clearTimeout(state._pianoTimer); state._pianoTimer = null; }
        frameRoomPose('piano');
        if (typeof ensureSfx === 'function') ensureSfx();
        state._pianoMine = true;
        startPianoRoomEffect(myNick);
        broadcast('piano_play', { id: myId, nick: myNick, active: true });
        toast('🎹 피아노 의자에 앉았어요! 오두막에 오르골이 울려요 🎶');
        playSitSfx(false);
      } else {
        const ch = nearestRoomChair(4.0);
        if (ch) {
          state.roomPose = 'chair';
          const fwdX = Math.sin(ch.yaw), fwdZ = Math.cos(ch.yaw);
          player.pos.set(ch.pos.x + fwdX * 0.18, world.roomOriginY + 0.54, ch.pos.z + fwdZ * 0.18);
          player.baseY = world.roomOriginY + 0.54;
          player.yaw = ch.yaw; player.targetYaw = ch.yaw;
          toast('🪑 테이블 의자에 앉았어요! 다 같이 채팅해 보세요');
          playSitSfx(false);
        } else {
          state._prePosePos = null;
        }
      }
      deer.root.position.copy(player.pos);
      deer.root.rotation.y = player.yaw;
      if (state.roomPose === 'bed') deer.root.rotation.x = -Math.PI / 2;
      else if (state.roomPose) { deer.root.rotation.x = 0; deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82); }
      updateContextUI();
    }
    ctxPose.addEventListener('touchend', handlePoseTap, { passive: false });
    ctxPose.addEventListener('click', handlePoseTap);
  }


  window.addEventListener('keydown', (e) => {
    if (state.intro) return;
    const ae = document.activeElement;
    if (ae && (ae.tagName === 'INPUT' || ae.tagName === 'TEXTAREA')) return;
    if (e.key === 'e' || e.key === 'E') {
      if (state.inCabin) exitCabin();
      else if ((world.cabinDoorPos && dist2(player.pos, world.cabinDoorPos) < 12.5) || Math.hypot(player.pos.x - (-16.5), player.pos.z - (-17)) < 13.5) enterCabin();
    }
  });

  if (ctxCabin) {
    const nearDoor = !!(world.cabinDoorPos && dist2(player.pos, world.cabinDoorPos) < 12.5);
    const nearCabinBody = Math.hypot(player.pos.x - (-16.5), player.pos.z - (-17)) < 13.5;
    const nextCab = state.inCabin ? 'exit' : ((free && (nearDoor || nearCabinBody)) ? 'enter' : 'none');
    if (ctxCabin._lastMode !== nextCab || (nextCab !== 'none' && !ctxCabin.classList.contains('show'))) {
      ctxCabin._lastMode = nextCab;
      if (nextCab === 'none') hideContext(ctxCabin);
      else {
        ctxCabin.classList.add('show');
        ctxCabin.querySelector('.emo').textContent = nextCab === 'exit' ? '🌲' : '🚪';
        ctxCabin.querySelector('.lbl').textContent = nextCab === 'exit' ? '나가기' : '들어가기';
      }
    }
  }
  if (ctxPose) {
    let nextMode = 'none';
    if (!state.inCabin && isSittingOutside()) nextMode = 'stand';
    else if (!state.inCabin && nearestCampStool(2.8) >= 0) nextMode = 'stool';
    else if (!state.inCabin && nearestSofaSeat(3.1) >= 0) nextMode = 'outsofa';
    else if (state.inCabin && state.roomPose) {
      /* 2026-12-23 pm4 윤승 님 — "소파앉아있을 때 일어나기 버튼은 없어도 될듯": 소파에 앉았을 때는 버튼 숨김(조이스틱 이동·점프로 일어남) */
      nextMode = (state.roomPose === 'sofa' || state.roomPose === 'tvsofa' || state.roomPose === 'nsofa') ? 'none' : 'stand';
    }
    else if (state.inCabin && world.roomBedPos && dist2(player.pos, world.roomBedPos) < 5.2) nextMode = 'bed';
    else if (state.inCabin && (world.roomSofaSeats ? world.roomSofaSeats.some((s) => dist2(player.pos, s) < 4.2) : (world.roomSofaPos && dist2(player.pos, world.roomSofaPos) < 4.5))) nextMode = 'sofa';
    else if (state.inCabin && world.roomTVSofaSeats && world.roomTVSofaSeats.some((s) => dist2(player.pos, s) < 4.2)) nextMode = 'sofa';
    else if (state.inCabin && world.roomNSofaSeats && world.roomNSofaSeats.some((s) => dist2(player.pos, s) < 4.2)) nextMode = 'sofa';
    else if (state.inCabin && world.roomPianoPos && dist2(player.pos, world.roomPianoPos) < 3.8) nextMode = 'piano';
    else if (state.inCabin && nearestRoomChair(4.0)) nextMode = 'chair';
    if (ctxPose._lastMode !== nextMode) {
      ctxPose._lastMode = nextMode;
      if (nextMode === 'none') {
        hideContext(ctxPose);
      } else {
        ctxPose.classList.add('show');
        const emoEl = ctxPose._emoEl || (ctxPose._emoEl = ctxPose.querySelector('.emo'));
        const lblEl = ctxPose._lblEl || (ctxPose._lblEl = ctxPose.querySelector('.lbl'));
        if (nextMode === 'stand') { emoEl.textContent = '🧍'; lblEl.textContent = '일어나기'; }
        else if (nextMode === 'bed') { emoEl.textContent = '🛏️'; lblEl.textContent = '눕기'; }
        else if (nextMode === 'sofa') { emoEl.textContent = '🛋️'; lblEl.textContent = '앉기'; }
        else if (nextMode === 'piano') { emoEl.textContent = '🎹'; lblEl.textContent = '피아노 치기'; }
        else if (nextMode === 'outsofa') { emoEl.textContent = '🛋️'; lblEl.textContent = '소파에 앉기'; }
        else if (nextMode === 'chair' || nextMode === 'stool') { emoEl.textContent = '🪑'; lblEl.textContent = '앉기'; }
      }
    }
  }
  if (ctxRoomFire) {
    const nextRf = (state.inCabin && world.roomFireplacePos && dist2(player.pos, world.roomFireplacePos) < 4.5) ? (world.roomFireOn ? 'off' : 'on') : 'none';
    if (ctxRoomFire._lastMode !== nextRf) {
      ctxRoomFire._lastMode = nextRf;
      if (nextRf === 'none') hideContext(ctxRoomFire);
      else {
        ctxRoomFire.classList.add('show');
        ctxRoomFire.querySelector('.lbl').textContent = nextRf === 'off' ? '불 끄기' : '불 켜기';
      }
    }
  }
}

ctxFire.addEventListener('click', (e) => {
  e.stopPropagation();
  if (eat.active) return;
  if (roast.active) {
    if (roast.ready) eatMarshmallow();
    else finishRoast(false);
  } else startRoast();
});
roastEl.addEventListener('click', (e) => {
  e.stopPropagation();
  if (roast.active && roast.ready) eatMarshmallow();
});
ctxSled.addEventListener('click', (e) => { e.stopPropagation(); startSled(); });
if (ctxRudolph) ctxRudolph.addEventListener('click', (e) => { e.stopPropagation(); mountRudolph(); });
if (ctxVote) ctxVote.addEventListener('click', (e) => { e.stopPropagation(); openVoteSheet(); });
if (ctxSongVote) ctxSongVote.addEventListener('click', (e) => { e.stopPropagation(); openSongVoteSheet(); });
if (ctxTiktok) ctxTiktok.addEventListener('click', (e) => {
  e.stopPropagation();
  if (tv.muted) {
    tvSetSound(true);
    toast('🔊 전광판 소리를 켰어요', 1200);
    return;
  }
  openTvSheet();
});
ctxSign.addEventListener('click', (e) => { e.stopPropagation(); openList('all'); });
if (ctxGift) {
  ctxGift.addEventListener('click', (e) => {
    e.stopPropagation();
    const b = nearestGiftBox(GIFT_NEAR);
    if (b) collectGiftBox(b.idx);
  });
}
btnSnow.addEventListener('click', (e) => { e.stopPropagation(); throwSnowball(); });
if (btnSnowman) {
  btnSnowman.addEventListener('click', (e) => { e.stopPropagation(); if (!state.inCabin) buildMySnowman(); });
}
function doJump() {
  if (state.intro || roast.active || eat.active) return;
  if (ride.active) {
    if ((ride.flyT || 0) > 0) return;
    ride.flyT = 3.0;
    ride.flyMax = 3.0;
    ride.boostT = 1.6;
    ride.speed = Math.max(ride.speed, 11.5);
    playJumpSfx();
    playStepSfx(1.2);
    burst(player.pos.clone(), 16, 2.4, 2.8);
    if (!ride.shownFlyBubble) {
      ride.shownFlyBubble = true;
      showBubble(deer.root, '히든 비행! 🛷✨', 2.2);
    }
    broadcast('jump', {});
    return;
  }
  if (state.riding) return;
  /* ⛸️ 빙판 위 점프는 피겨 점프 — 한 번 누르면 싱글(1.5바퀴).
     공중이거나 착지 직후(0.35초) 한 번 더 누르면 더블 악셀(2.5바퀴) → 트리플 악셀(3.5바퀴),
     그 이상은 없음(무한 상승 방지). 착지 후 0.35초가 지나면 콤보는 싱글부터 다시. */
  const inAirAxel = !!SKATE.on && SKATE.jumpLv > 0 && (player.jumpY || 0) > 0.02;
  if (skateOnIce() || inAirAxel) {
    const chaining = inAirAxel || (SKATE.jumpLv > 0 && SKATE.landT <= 0.35);
    let lv = 1;
    if (chaining) lv = SKATE.jumpLv >= 3 ? (inAirAxel ? 0 : 1) : SKATE.jumpLv + 1;
    if (lv > 0) doAxel(lv);
    return;
  }
  if ((player.jumpY || 0) > 0.02) return;
  /* 2026-12-23 pm4 — 소파 앉은 자리에서 일어나기 버튼을 숨겼으니 점프로도 일어난다 */
  if (state.inCabin && (state.roomPose === 'sofa' || state.roomPose === 'tvsofa' || state.roomPose === 'nsofa')) {
    state.roomPose = null;
    if (state._prePosePos) {
      player.pos.set(state._prePosePos.x, world.roomOriginY + 0.04, state._prePosePos.z);
      state._prePosePos = null;
    }
    player.baseY = world.roomOriginY + 0.04;
    deer.root.rotation.x = 0; deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
    updateContextUI();
  }
  player.vy = 7.6;
  player.jumpY = 0.01;
  playJumpSfx();
  broadcast('jump', {});
}

if (btnWave) {
  btnWave.addEventListener('click', (e) => { e.stopPropagation(); e.preventDefault(); doWave(); });
}
if (btnDance) {
  btnDance.addEventListener('click', (e) => { e.stopPropagation(); e.preventDefault(); doDance(); });
}
if (btnJump) {
  btnJump.style.touchAction = 'none';
  btnJump.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); doJump(); });
}
if (btnDismount) {
  btnDismount.addEventListener('click', (e) => {
    e.stopPropagation();
    e.preventDefault();
    if (ride.active) endSled();
    else if (rudRide.active) unmountRudolph();
  });
}

/* 2026-12-11 윤승 님 지시 "[#82080] 점프해서 의자뛰어넘을수잇게" — 낮은 가구(소파·통나무 스툴)는
   몸통 충돌에 clear 높이를 두고, 점프해 발이 그 위로 올라가면 이번 프레임은 충돌을 건너뛴다.
   lift 는 플레이어의 점프 높이(player.jumpY) — 걸어 다닐 때(0)는 예전처럼 막힌다. */
function resolveWorldCollision(pos, pr = 0.48, lift = 0) {
  const cols = world.colliders;
  if (!cols || !cols.length) return;
  for (let i = 0; i < cols.length; i++) {
    const c = cols[i];
    if (c.cake && world.inCakeStairZone && world.inCakeStairZone(pos.x, pos.z)) continue;
    if (c.clear != null && lift > c.clear) continue;
    if (c.type === 'circle') {
      const dx = pos.x - c.x;
      const dz = pos.z - c.z;
      const minR = c.r + pr;
      const d = Math.hypot(dx, dz);
      if (d < minR) {
        if (d > 1e-5) {
          const push = (minR - d) / d;
          pos.x += dx * push;
          pos.z += dz * push;
        } else {
          pos.z += minR;
        }
      }
    } else if (c.type === 'box') {
      const cosR = Math.cos(c.rot), sinR = Math.sin(c.rot);
      const dx = pos.x - c.x, dz = pos.z - c.z;
      const lx = dx * cosR - dz * sinR;
      const lz = dx * sinR + dz * cosR;
      const cx = clamp(lx, -c.hw, c.hw);
      const cz = clamp(lz, -c.hd, c.hd);
      const dlx = lx - cx, dlz = lz - cz;
      const d = Math.hypot(dlx, dlz);
      if (d < pr) {
        let nx = 0, nz = 0;
        if (d > 1e-5) {
          const push = (pr - d) / d;
          nx = dlx * push;
          nz = dlz * push;
        } else {
          const ox = c.hw - Math.abs(lx);
          const oz = c.hd - Math.abs(lz);
          if (ox < oz) nx = (lx >= 0 ? 1 : -1) * (ox + pr);
          else nz = (lz >= 0 ? 1 : -1) * (oz + pr);
        }
        pos.x += nx * cosR + nz * sinR;
        pos.z += -nx * sinR + nz * cosR;
      }
    }
  }
}

/* ------------------------------------------------------------------ 이동 */
/* ============================================================ ⛸️ 관리자 스케이트 모드 (2026-12-16)
   2026-12-16 윤승 님 — "스케이트장 이렇게 원래 눈오리장 대심에 크게 만들어주고 쭉 길게 복도도 만들어줘 /
   버튼으로 켜고끄기?"
   · 빙판(관리자 스케이트장 + 얼음 복도) 위에서는 걷기 대신 관성 글라이딩 물리(가속·감속·커브)로 움직인다.
   · 켜면 발에 스케이트 날이 붙고, 지나간 자리에 흰 궤적이 남았다 사라지며, 점프하면 피겨 스핀.
   · 2026-12-16 본섭 공개 — 위쪽 SKATE_PUBLIC = true 한 줄로 world.js 가 스케이트장을 만들고
     (opts.skatePublic), 일반 모드에서도 ⛸️ 버튼·빙판·얼음길이 그대로 나온다. */
const SKATE_AVAILABLE = !!(world.skate && (SKATE_PUBLIC || IS_ADMIN));
const SKATE = {
  on: false, vx: 0, vz: 0, heading: 0, turn: 0,
  trailT: 0, trail: [], ti: 0, blades: [], trailMesh: null, trailAlpha: null,
  spinT: 0, spinAng: 0, btnShown: null,
  /* 2026-12-16 — ✨ 반짝이는 피겨복 + 더블/트리플 악셀 콤보 */
  dress: null, dressParts: null,
  jumpLv: 0, landT: 0, spinRev: 0, spinRate: 2.1,
  settleT: 0, settleDur: 0.16, settleFrom: 0, settleTo: 0, glitT: 0,
};

function skateActive() { return SKATE_AVAILABLE && SKATE.on && !state.inCabin; }
function skateOnIce() {
  return skateActive() && !state.intro && !!world.skate && world.skate.iceAt(player.pos.x, player.pos.z);
}

/* 스케이트 날 — 발밑에 얇은 은빛 날을 붙인다 (스케이트 모드일 때만 보인다)
   pet/store 를 받아 내 캐릭터는 물론 다른 접속자 아바타에도 같은 날을 붙일 수 있다 */
function buildSkateBlades(petIn, storeIn) {
  const pet = petIn || deer;
  const store = storeIn || SKATE;
  if (!store.blades) store.blades = [];
  if (store.blades.length || !pet || !pet.legs) return;
  const matSteel = new THREE.MeshStandardMaterial({
    color: 0xeaf7ff, metalness: 0.9, roughness: 0.16, emissive: 0x9bd9f7, emissiveIntensity: 0.5,
  });
  const matBoot = new THREE.MeshStandardMaterial({ color: 0x9fd8f2, roughness: 0.42, emissive: 0x2f6a8a, emissiveIntensity: 0.28 });
  for (const k of ['L', 'R']) {
    const leg = pet.legs[k];
    if (!leg) continue;
    const g = new THREE.Group();
    const boot = new THREE.Mesh(new THREE.BoxGeometry(0.205, 0.1, 0.3), matBoot);
    boot.position.set(0, -0.252, 0.04);
    g.add(boot);
    const blade = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.03, 0.46), matSteel);
    blade.position.set(0, -0.313, 0.05);
    g.add(blade);
    const heel = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.055, 0.05), matSteel);
    heel.position.set(0, -0.288, -0.16);
    g.add(heel);
    g.visible = false;
    g.traverse((o) => { o.frustumCulled = false; });
    leg.add(g);
    store.blades.push(g);
  }
}

/* ============================================================ ✨ 반짝이는 피겨 스케이팅 의상 (2026-12-16)
   윤승 님 — "스케이트 켜면 반짝이는 피겨복 입고 더블·트리플 악셀도 뛰게 해줘"
   · SKATE.on 이면 공통 아바타(밤비·고양이·강아지·쥐양이·아기돼지)의 스웨터 위에
     아이스블루·실버 보디스 + 출렁이는 스커트 + 크리스털 스팽글 + 비단 망토를 덧입는다.
   · 스웨터·슬리브·목도리·모자는 재질을 건드리지 않고, 그 위에 겹쳐 입기만 하므로
     SKATE.on 을 끄면 그룹을 통째로 숨겨 원래 의상으로 깔끔하게 돌아온다. */
const glitterTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 96;
  const g = c.getContext('2d');
  g.translate(48, 48);
  const gr = g.createRadialGradient(0, 0, 0, 0, 0, 46);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.2, 'rgba(219,242,255,.78)');
  gr.addColorStop(1, 'rgba(190,230,255,0)');
  g.fillStyle = gr;
  g.beginPath(); g.arc(0, 0, 46, 0, 7); g.fill();
  g.strokeStyle = 'rgba(255,255,255,.96)';
  g.lineCap = 'round';
  for (let i = 0; i < 2; i++) {
    g.save();
    g.rotate((i * Math.PI) / 2);
    g.lineWidth = i ? 2.6 : 3.4;
    g.beginPath(); g.moveTo(0, -42); g.lineTo(0, 42); g.stroke();
    g.restore();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

/* 피겨복·파티클 공용 지오메트리 — 캐릭터마다 새로 만들지 않고 한 벌만 만들어 나눠 쓴다 */
let _dressGeos = null;
function dressGeos() {
  if (_dressGeos) return _dressGeos;
  const bodicePts = [
    [0.44, 0.30], [0.475, 0.365], [0.498, 0.44], [0.505, 0.56], [0.483, 0.66],
    [0.45, 0.745], [0.398, 0.825], [0.30, 0.90], [0.215, 0.955],
  ].map(([r, y]) => new THREE.Vector2(r, y));
  const bodice = new THREE.LatheGeometry(bodicePts, 30);

  const skirtPts = [
    [0.452, 0.605], [0.50, 0.548], [0.552, 0.475], [0.60, 0.405], [0.648, 0.345], [0.70, 0.285],
  ].map(([r, y]) => new THREE.Vector2(r, y));
  const skirt = new THREE.LatheGeometry(skirtPts, 48);
  {
    const p = skirt.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const r = Math.hypot(x, z);
      if (r < 1e-4) continue;
      const th = Math.atan2(z, x);
      const hem = clamp((0.605 - y) / 0.32, 0, 1);
      const wave = Math.sin(th * 7 + 0.6) * hem * hem;
      const k = 1 + wave * 0.06;
      p.setX(i, x * k);
      p.setZ(i, z * k);
      p.setY(i, y - wave * 0.022);
    }
    skirt.computeVertexNormals();
  }

  const veil = new THREE.PlaneGeometry(0.66, 0.66, 10, 8);
  {
    const p = veil.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const w = 1 - Math.min(1, Math.abs(x) / 0.33);
      p.setZ(i, 0.09 * w);
    }
    veil.translate(0, -0.33, 0);
    veil.computeVertexNormals();
  }

  _dressGeos = {
    bodice, skirt, veil,
    neck: new THREE.TorusGeometry(0.218, 0.017, 8, 26),
    brooch: new THREE.OctahedronGeometry(0.046, 0),
    sash: new THREE.TorusGeometry(0.462, 0.026, 8, 34),
    loop: new THREE.TorusGeometry(0.068, 0.024, 8, 16),
    tail: new THREE.BoxGeometry(0.042, 0.19, 0.01),
    knot: new THREE.SphereGeometry(0.034, 12, 10),
    seq: new THREE.OctahedronGeometry(0.025, 0),
    sleeve: new THREE.CapsuleGeometry(0.127, 0.17, 6, 14),
    cuff: new THREE.TorusGeometry(0.099, 0.021, 8, 16),
    fxQuad: new THREE.PlaneGeometry(1, 1),
  };
  return _dressGeos;
}
const _dressSampleV = new THREE.Vector3();

/* 색 팔레트(선형 RGB) — 스프라이트 머티리얼 대신 인스턴스 색으로 같은 색을 낸다 */
const _fxLin = (hex) => { const c = new THREE.Color(hex); return [c.r, c.g, c.b]; };
const FX_PAL = {
  spark: [0xffffff, 0xffe9d2, 0xffc9c9, 0xffffff].map(_fxLin),
  flake: [0xfff3ea, 0xffffff, 0xffffff, 0xffffff].map(_fxLin),
  glit: [0xffffff, 0xffe2c4, 0xffc4c4].map(_fxLin),
  flash: _fxLin(0xfff1e6),
  glide: [0xffd9d9, 0xffffff].map(_fxLin),
};
const _fxWhite = new THREE.Color(1, 1, 1);

let _dressMats = null;
function dressMats() {
  if (_dressMats) return _dressMats;
  /* 2026-12-23 pm4 윤승 님 — "피겨옷색상도 붉은색으로 맞춰줘":
     아이스블루 피겨복 → 크리스마스 레드(산타모자·산타망토와 어울리는 붉은색).
     트리밍(목선·새시·리본·커프트의 실버)과 크리스털·흰 안감(veil)은 흰 포인트로 유지. */
  _dressMats = {
    ice: new THREE.MeshStandardMaterial({ color: 0xc82333, metalness: 0.42, roughness: 0.32, emissive: 0x7a0f1c, emissiveIntensity: 0.26 }),
    skirt: new THREE.MeshStandardMaterial({ color: 0xb91c1c, metalness: 0.3, roughness: 0.32, emissive: 0x6e0c14, emissiveIntensity: 0.28, side: THREE.DoubleSide }),
    silver: new THREE.MeshStandardMaterial({ color: 0xf7fcff, metalness: 0.92, roughness: 0.16, emissive: 0xc3e7ff, emissiveIntensity: 0.36 }),
    crystal: new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.22, roughness: 0.06, emissive: 0xfff0e0, emissiveIntensity: 0.95 }),
    veil: new THREE.MeshStandardMaterial({ color: 0xfff7f2, metalness: 0.08, roughness: 0.42, transparent: true, opacity: 0.42, side: THREE.DoubleSide, emissive: 0xffe4d6, emissiveIntensity: 0.22, depthWrite: false }),
  };
  return _dressMats;
}

/* 의상 떼기 — 캐릭터 외형이 바뀌어 rig 가 새로 만들어졌을 때도 안전하게 */
function detachSkateDress() {
  const P = SKATE.dressParts;
  if (P && P.sleeves) for (const s of P.sleeves) { if (s.parent) s.parent.remove(s); }
  if (SKATE.dress && SKATE.dress.parent) SKATE.dress.parent.remove(SKATE.dress);
  SKATE.dress = null;
  SKATE.dressParts = null;
}

function buildSkateDress() {
  if (SKATE.dress) return SKATE.dress;
  const parts = makeDressFor(deer);
  if (!parts) return null;
  SKATE.dress = parts.group;
  SKATE.dressParts = parts;
  return SKATE.dress;
}

let _dressGlitMat = null;
function dressGlitMat() {
  if (_dressGlitMat) return _dressGlitMat;
  _dressGlitMat = new THREE.MeshBasicMaterial({
    map: glitterTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  });
  return _dressGlitMat;
}

/* 어떤 캐릭터(pet)에도 입힐 수 있는 피겨복 한 벌을 만든다 — 내 캐릭터·다른 접속자 공통 */
function makeDressFor(pet) {
  if (!pet || !pet.rig) return null;
  const rig = pet.rig;
  const M = dressMats();
  const G = dressGeos();
  const g = new THREE.Group();
  g.name = 'figure-dress';

  /* ① 보디스 — 스웨터 실루엣을 6% 키워 그대로 덮는 아이스 블루 몸통 */
  const bodice = new THREE.Mesh(G.bodice, M.ice);
  g.add(bodice);
  /* 목선 실버 트림 + 가슴 크리스털 브로치 */
  const neck = new THREE.Mesh(G.neck, M.silver);
  neck.position.set(0, 0.952, 0);
  neck.rotation.x = Math.PI / 2;
  g.add(neck);
  const brooch = new THREE.Mesh(G.brooch, M.crystal);
  brooch.position.set(0, 0.845, 0.405);
  g.add(brooch);

  /* ② 스커트 — 허리에서 밑단으로 출렁이며 퍼지는 짧은 피겨 스커트 */
  const skirt = new THREE.Mesh(G.skirt, M.skirt);
  g.add(skirt);
  /* 허리 실버 새시 */
  const sash = new THREE.Mesh(G.sash, M.silver);
  sash.position.set(0, 0.605, 0);
  sash.rotation.x = Math.PI / 2;
  g.add(sash);

  /* ③ 등 뒤 비단 날개(짧은 망토) — 위쪽을 축으로 뒤로 살랑이며 흐른다 */
  const veil = new THREE.Mesh(G.veil, M.veil);
  veil.position.set(0, 0.95, -0.40);
  veil.rotation.x = 0.08;
  g.add(veil);

  /* 허리 뒤 리본 */
  const bow = new THREE.Group();
  bow.position.set(0, 0.60, -0.455);
  for (const sx of [-1, 1]) {
    const l = new THREE.Mesh(G.loop, M.silver);
    l.position.set(sx * 0.072, 0.008, 0);
    l.rotation.z = sx * 0.42;
    l.scale.set(1, 0.82, 1);
    bow.add(l);
    const tail = new THREE.Mesh(G.tail, M.veil);
    tail.position.set(sx * 0.048, -0.115, 0.004);
    tail.rotation.z = sx * 0.14;
    bow.add(tail);
  }
  const knot = new THREE.Mesh(G.knot, M.crystal);
  bow.add(knot);
  g.add(bow);

  /* ④ 크리스털 스팽글 — 보디스·스커트 표면 여기저기 박아 반짝인다
     개별 Mesh 92개 대신 InstancedMesh 하나로 그려 드로우콜을 92 → 1로 줄인다. */
  const sequins = [];
  const sprinkle = (mesh, count) => {
    const pos = mesh.geometry.attributes.position;
    for (let i = 0; i < count; i++) {
      const idx = Math.floor(Math.random() * pos.count);
      _dressSampleV.fromBufferAttribute(pos, idx);
      if (Math.hypot(_dressSampleV.x, _dressSampleV.z) < 0.09) continue;
      sequins.push({
        x: _dressSampleV.x * 1.006, y: _dressSampleV.y, z: _dressSampleV.z * 1.006,
        ph: Math.random() * Math.PI * 2, rot: 0,
      });
    }
  };
  sprinkle(bodice, 34);
  sprinkle(skirt, 58);
  const sequinMesh = new THREE.InstancedMesh(G.seq, M.crystal, Math.max(1, sequins.length));
  sequinMesh.name = 'figure-sequins';
  sequinMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  sequinMesh.frustumCulled = false;
  g.add(sequinMesh);

  /* ⑤ 몸 둘레에 은은히 떠다니는 별빛 글리터 — 스프라이트 14개(재질 14개) 대신 인스턴스 메시 하나 */
  const glits = [];
  const glitMesh = new THREE.InstancedMesh(G.fxQuad, dressGlitMat(), 14);
  glitMesh.name = 'figure-glits';
  glitMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  glitMesh.frustumCulled = false;
  glitMesh.setColorAt(0, _fxWhite);
  glitMesh.count = 0;
  for (let i = 0; i < 14; i++) {
    const a = (i / 14) * Math.PI * 2 + Math.random() * 0.35;
    const rad = 0.52 + Math.random() * 0.2;
    const col = FX_PAL.glit[i % 3];
    glits.push({
      a, rad, y0: 0.34 + Math.random() * 0.78,
      sp: 0.55 + Math.random() * 0.9, ph: Math.random() * Math.PI * 2,
      s0: 0.09 + Math.random() * 0.075,
      cr: col[0], cg: col[1], cb: col[2],
    });
  }
  g.add(glitMesh);

  /* ⑥ 소매 — 스웨터 슬리브 위에 얇게 덧씌우는 아이스 블루 커버(팔을 따라간다) */
  const sleeves = [];
  if (pet.arms) {
    for (const k of ['L', 'R']) {
      const arm = pet.arms[k];
      if (!arm) continue;
      const sg = new THREE.Group();
      const cover = new THREE.Mesh(G.sleeve, M.ice);
      cover.position.set(0, -0.12, 0);
      sg.add(cover);
      const cuff = new THREE.Mesh(G.cuff, M.silver);
      cuff.position.set(0, -0.242, 0.012);
      cuff.rotation.x = Math.PI / 2;
      sg.add(cuff);
      sg.visible = false;
      arm.add(sg);
      sleeves.push(sg);
    }
  }

  g.traverse((o) => { o.frustumCulled = false; });
  g.visible = false;
  rig.add(g);
  return { group: g, bodice, skirt, sash, veil, bow, brooch, sequinMesh, glitMesh, sequins, glits, sleeves };
}

function ensureSkateDress() {
  if (!deer.rig) return null;
  if (SKATE.dress && SKATE.dress.parent === deer.rig) return SKATE.dress;
  detachSkateDress();
  return buildSkateDress();
}

/* 피겨복 보이기/숨기기 — 내 캐릭터와 다른 접속자 아바타 공통 */
function setDressVisibleFor(P, v) {
  if (!P) return;
  const on = !!v;
  if (P._vis === on) return;
  P._vis = on;
  if (P.group) P.group.visible = on;
  if (P.sleeves) for (const s of P.sleeves) s.visible = on;
}

function setDressVisible(v) {
  setDressVisibleFor(SKATE.dressParts, v);
}

/* 공용 임시값 — 파티클·의상 업데이트에서 매 프레임 새 객체를 만들지 않는다 */
const _fxCamQ = new THREE.Quaternion();
const _fxQ = new THREE.Quaternion();
const _fxRollQ = new THREE.Quaternion();
const _fxDressQ = new THREE.Quaternion();
const _fxDressInvQ = new THREE.Quaternion();
const _fxBaseQ = new THREE.Quaternion();
const _fxPos = new THREE.Vector3();
const _fxScale = new THREE.Vector3();
const _fxMat4 = new THREE.Matrix4();
const _fxCol = new THREE.Color();
const _fxZAxis = new THREE.Vector3(0, 0, 1);
const _fxSeqDummy = new THREE.Object3D();

/* 프레임마다 — 스팽글 반짝임·글리터 궤도·스커트 펄럭임 (look: 누구의 상태인지)
   스팽글·글리터는 InstancedMesh 인스턴스 행렬만 갱신한다. */
function updateDressFxFor(P, dt, t, look) {
  if (!P || !P.group || !P.group.visible) return;
  const spinning = look.spinning ? 1 : 0;
  const air = clamp(look.air || 0, 0, 1);
  const spd = look.speed || 0;
  const flare = Math.max(spinning * 0.72, air);
  if (P.skirt) {
    const k = 1 + flare * 0.13;
    P.skirt.scale.set(k, 1 + flare * 0.05, k);
  }
  if (P.sequinMesh) {
    const dummy = _fxSeqDummy;
    const list = P.sequins;
    for (let i = 0; i < list.length; i++) {
      const s = list[i];
      s.rot += dt * 0.9;
      const k = 0.5 + 0.95 * Math.max(0, Math.sin(t * 3.1 + s.ph));
      dummy.position.set(s.x, s.y, s.z);
      dummy.rotation.set(0, s.rot, 0);
      dummy.scale.set(k, k, k);
      dummy.updateMatrix();
      P.sequinMesh.setMatrixAt(i, dummy.matrix);
    }
    P.sequinMesh.instanceMatrix.needsUpdate = true;
  }
  if (P.glitMesh && P.glits.length) {
    camera.getWorldQuaternion(_fxCamQ);
    P.group.getWorldQuaternion(_fxDressQ);
    _fxDressInvQ.copy(_fxDressQ).invert();
    _fxBaseQ.copy(_fxDressInvQ).multiply(_fxCamQ);
    const list = P.glits;
    for (let i = 0; i < list.length; i++) {
      const u = list[i];
      u.a += dt * u.sp * 0.5;
      const rad = u.rad * (1 + 0.07 * Math.sin(t * 2.1 + u.ph));
      _fxPos.set(Math.cos(u.a) * rad, u.y0 + Math.sin(t * 1.7 + u.ph) * 0.11, Math.sin(u.a) * rad);
      const tw = 0.5 + 0.5 * Math.sin(t * 4.2 + u.ph);
      const fade = (0.14 + 0.7 * tw) * (0.62 + 0.38 * Math.max(spinning, flare));
      const s = u.s0 * (0.55 + 0.75 * tw);
      _fxScale.set(s, s, 1);
      _fxMat4.compose(_fxPos, _fxBaseQ, _fxScale);
      P.glitMesh.setMatrixAt(i, _fxMat4);
      _fxCol.setRGB(u.cr * fade, u.cg * fade, u.cb * fade);
      P.glitMesh.setColorAt(i, _fxCol);
    }
    P.glitMesh.count = list.length;
    P.glitMesh.instanceMatrix.needsUpdate = true;
    if (P.glitMesh.instanceColor) P.glitMesh.instanceColor.needsUpdate = true;
  }
  if (P.veil) {
    const sp = clamp(spd / 12, 0, 1);
    P.veil.rotation.x = 0.08 + Math.sin(t * 1.5) * 0.05 + sp * 0.62 + flare * 0.32;
    P.veil.rotation.z = Math.sin(t * 1.9) * 0.05;
  }
  if (P.brooch) {
    const k = 0.85 + 0.28 * Math.sin(t * 5.0);
    P.brooch.scale.set(k, k, k);
    P.brooch.rotation.y += dt * 0.9;
  }
}

function updateDressFx(dt, t) {
  updateDressFxFor(SKATE.dressParts, dt, t, {
    spinning: SKATE.spinT > 0 || SKATE.settleT > 0,
    air: (player.jumpY || 0) / 1.6,
    speed: player.speed || 0,
  });
}

/* ------------------------------------------------------------ ✨ 글리터/별빛 버스트 (풀링·인스턴싱)
   더블·트리플 악셀은 별빛 42개 + 눈꽃 18개 + 플래시를 한 번에 띄운다.
   예전에는 파티클마다 Sprite + SpriteMaterial 을 새로 만들고 scene 에 넣고,
   수명이 끝나면 material.dispose() 로 지워서 드로우콜과 GC 스파이크가 났다.
   이제 미리 만들어 둔 InstancedMesh 두 개(반짝이 / 눈꽃)의 인스턴스만 돌려 쓴다.
   · blending Additive + 인스턴스 색을 opacity 배율로 곱해 같은 페이드/반짝임을 낸다. */
const SFX_G_MAX = 192, SFX_F_MAX = 96;
function _fxNewParticle() {
  return {
    alive: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0,
    t: 0, life: 1, s0: 0.1, s1: 0, spin: 0, rot: 0, flash: false,
    cr: 1, cg: 1, cb: 1,
  };
}
const SKATE_FX = {
  g: Array.from({ length: SFX_G_MAX }, _fxNewParticle),
  f: Array.from({ length: SFX_F_MAX }, _fxNewParticle),
  gCur: 0, fCur: 0, gMesh: null, fMesh: null,
};
function _fxTake(arr, curKey) {
  let idx = SKATE_FX[curKey];
  for (let n = 0; n < arr.length; n++) {
    const i = (idx + n) % arr.length;
    if (!arr[i].alive) { SKATE_FX[curKey] = (i + 1) % arr.length; return arr[i]; }
  }
  /* 전부 살아 있으면 가장 오래된 자리를 덮어쓴다 */
  const p = arr[idx];
  SKATE_FX[curKey] = (idx + 1) % arr.length;
  return p;
}
function _fxMakeMesh(tex, max, name) {
  const G = dressGeos();
  const mat = new THREE.MeshBasicMaterial({
    map: tex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  });
  const m = new THREE.InstancedMesh(G.fxQuad, mat, max);
  m.name = name;
  m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  m.frustumCulled = false;
  m.renderOrder = 4;
  m.count = 0;
  m.visible = false;
  m.setColorAt(0, _fxWhite);
  m.instanceColor.setUsage(THREE.DynamicDrawUsage);
  scene.add(m);
  return m;
}
function ensureSkateFxMeshes() {
  if (SKATE_FX.gMesh) return;
  SKATE_FX.gMesh = _fxMakeMesh(glitterTex, SFX_G_MAX, 'skateFxGlitter');
  SKATE_FX.fMesh = _fxMakeMesh(snowflakeTex, SFX_F_MAX, 'skateFxFlake');
}
function _fxWrite(mesh, slot, x, y, z, sx, sy, rot, r, g, b) {
  _fxRollQ.setFromAxisAngle(_fxZAxis, rot);
  _fxQ.copy(_fxCamQ).multiply(_fxRollQ);
  _fxPos.set(x, y, z);
  _fxScale.set(sx, sy, 1);
  _fxMat4.compose(_fxPos, _fxQ, _fxScale);
  mesh.setMatrixAt(slot, _fxMat4);
  _fxCol.setRGB(r, g, b);
  mesh.setColorAt(slot, _fxCol);
}
function _fxUpdatePool(arr, mesh, dt) {
  let slot = 0;
  const drag = Math.exp(-1.6 * dt);
  for (let i = 0; i < arr.length; i++) {
    const p = arr[i];
    if (!p.alive) continue;
    p.t += dt;
    const k = p.t / p.life;
    if (k >= 1) { p.alive = false; continue; }
    p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
    p.vx *= drag; p.vy *= drag; p.vz *= drag;
    p.rot += p.spin * dt;
    let s, fade;
    if (p.flash) {
      s = p.s0 + (p.s1 - p.s0) * Math.min(1, k * 1.35);
      fade = Math.max(0, 0.9 * (1 - k));
    } else {
      s = p.s0 * (1 - k * 0.55);
      fade = Math.max(0, Math.sin(Math.min(1, k * 1.08) * Math.PI) * 0.95);
    }
    _fxWrite(mesh, slot, p.x, p.y, p.z, s, s, p.rot, p.cr * fade, p.cg * fade, p.cb * fade);
    slot++;
  }
  mesh.count = slot;
  mesh.visible = slot > 0;
  if (slot > 0) {
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }
}
function updateSkateFx(dt) {
  if (!SKATE_FX.gMesh) return;
  camera.getWorldQuaternion(_fxCamQ);
  _fxUpdatePool(SKATE_FX.g, SKATE_FX.gMesh, dt);
  _fxUpdatePool(SKATE_FX.f, SKATE_FX.fMesh, dt);
}
function skateFxAliveCount() {
  let n = 0;
  for (const p of SKATE_FX.g) if (p.alive) n++;
  for (const p of SKATE_FX.f) if (p.alive) n++;
  return n;
}

/* ------------------------------------------------------------ ✨ 글리터/별빛 버스트 */
function spawnSparkleFx(pos, n = 16, k = 1) {
  ensureSkateFxMeshes();
  for (let i = 0; i < n; i++) {
    const p = _fxTake(SKATE_FX.g, 'gCur');
    const col = FX_PAL.spark[i % 4];
    const a = Math.random() * Math.PI * 2;
    const ph = Math.random() * Math.PI;
    const sp = (2.1 + Math.random() * 2.7) * k;
    p.alive = true; p.flash = false;
    p.x = pos.x; p.y = pos.y; p.z = pos.z;
    p.s0 = (0.15 + Math.random() * 0.19) * k; p.s1 = 0;
    p.spin = (Math.random() - 0.5) * 5; p.rot = 0;
    p.vx = Math.cos(a) * Math.sin(ph) * sp;
    p.vy = Math.abs(Math.cos(ph)) * sp * 0.6 + 1.2 * k;
    p.vz = Math.sin(a) * Math.sin(ph) * sp;
    p.life = 0.75 + Math.random() * 0.55; p.t = 0;
    p.cr = col[0]; p.cg = col[1]; p.cb = col[2];
  }
  const f = _fxTake(SKATE_FX.g, 'gCur');
  const fc = FX_PAL.flash;
  f.alive = true; f.flash = true;
  f.x = pos.x; f.y = pos.y; f.z = pos.z;
  f.s0 = 0.5 * k; f.s1 = 3.4 * k; f.spin = 0; f.rot = 0;
  f.vx = 0; f.vy = 0.3; f.vz = 0;
  f.life = 0.45; f.t = 0;
  f.cr = fc[0]; f.cg = fc[1]; f.cb = fc[2];
}

/* 트리플 악셀 — 눈꽃이 함께 흩날린다 */
function spawnFlakeFx(pos, n = 16) {
  ensureSkateFxMeshes();
  for (let i = 0; i < n; i++) {
    const p = _fxTake(SKATE_FX.f, 'fCur');
    const col = FX_PAL.flake[i % 4];
    const a = Math.random() * Math.PI * 2;
    const sp = 1.7 + Math.random() * 2.2;
    p.alive = true; p.flash = false;
    p.x = pos.x; p.y = pos.y; p.z = pos.z;
    p.s0 = 0.17 + Math.random() * 0.16; p.s1 = 0;
    p.spin = (Math.random() - 0.5) * 2.6; p.rot = Math.random() * Math.PI;
    p.vx = Math.cos(a) * sp;
    p.vy = 0.7 + Math.random() * 1.1;
    p.vz = Math.sin(a) * sp;
    p.life = 0.95 + Math.random() * 0.6; p.t = 0;
    p.cr = col[0]; p.cg = col[1]; p.cb = col[2];
  }
}

/* 스케이트 타며 발밑·몸 둘레에 흩날리는 별빛 */
function spawnSkateGlitter(n = 1, k = 1) {
  ensureSkateFxMeshes();
  for (let i = 0; i < n; i++) {
    const p = _fxTake(SKATE_FX.g, 'gCur');
    const col = FX_PAL.glide[i % 2];
    const a = Math.random() * Math.PI * 2;
    const rad = 0.32 + Math.random() * 0.34;
    p.alive = true; p.flash = false;
    p.x = player.pos.x + Math.cos(a) * rad;
    p.y = player.pos.y + 0.25 + Math.random() * 0.85;
    p.z = player.pos.z + Math.sin(a) * rad;
    p.s0 = (0.09 + Math.random() * 0.08) * k; p.s1 = 0;
    p.spin = (Math.random() - 0.5) * 3.2; p.rot = 0;
    p.vx = Math.cos(a) * 0.32;
    p.vy = 0.4 + Math.random() * 0.5;
    p.vz = Math.sin(a) * 0.32;
    p.life = 0.55 + Math.random() * 0.5; p.t = 0;
    p.cr = col[0]; p.cg = col[1]; p.cb = col[2];
  }
}

/* ------------------------------------------------------------ ⛸️ 악셀 점프 (싱글 → 더블 → 트리플) */
const AXEL_G = 22;                    // 기존 점프 중력과 같은 값
const AXEL = {
  1: { rev: 1.5, vy: 8.2, fx: 0, bubble: '' },                       // 싱글 — 기존 피겨 스핀
  2: { rev: 2.5, vy: 11.8, fx: 1, bubble: '더블 악셀! ⛸️✨' },
  3: { rev: 3.5, vy: 16.0, fx: 2, bubble: '트리플 악셀!! 🌟✨' },
};

const _axelCenterV = new THREE.Vector3();
function axelCenter() {
  return _axelCenterV.set(player.pos.x, player.pos.y + 0.9, player.pos.z);
}

function doAxel(lv) {
  const a = AXEL[lv] || AXEL[1];
  const fromY = Math.max(0, player.jumpY || 0);
  player.vy = a.vy;
  player.jumpY = Math.max(0.01, fromY);
  /* 남은 비행 시간 동안 정확히 rev 바퀴 — 착지 직전 settle 이 반 바퀴를 마저 돌려 정면 착지 */
  const flight = (a.vy + Math.sqrt(a.vy * a.vy + 2 * AXEL_G * fromY)) / AXEL_G;
  SKATE.spinRev = a.rev;
  SKATE.spinRate = a.rev / Math.max(0.3, flight);
  SKATE.spinT = flight;
  SKATE.settleT = 0;
  SKATE.jumpLv = lv;
  SKATE.landT = 0;
  if (a.fx === 0) {
    if (deer.root) burst(player.pos.clone(), 8, 1.1, 1.6);
  } else if (a.fx === 1) {
    spawnSparkleFx(axelCenter(), 22, 1.0);
    playOrnChime();
    showBubble(deer.root, a.bubble, 1.9);
  } else {
    spawnSparkleFx(axelCenter(), 42, 1.3);
    spawnFlakeFx(axelCenter(), 18);
    playOrnChime();
    showBubble(deer.root, a.bubble, 2.4);
  }
  playJumpSfx();
  /* 2026-12-16 — 다른 화면에서도 같은 높이·같은 바퀴 수로 보이게 회전 수를 함께 보낸다 */
  broadcast('jump', { skate: true, axel: lv });
}

/* ------------------------------------------------------------ ⛸️ 다른 접속자의 스케이트 모습 재현
   내 화면에서 남이 스케이트를 타면 그 아바타에도 날·피겨복이 보이고,
   더블·트리플 악셀을 뛰면 이 화면에서도 같은 높이로 날아올라 같은 바퀴 수로 돈다. */
function avatarSkateStore(a) {
  if (!a.skate) {
    a.skate = {
      on: false, parts: null, blades: [],
      jumpY: 0, vy: 0, lv: 0, spinAng: 0, spinRate: 2.1, spinT: 0, spinRev: 0,
      settleT: 0, settleDur: 0.16, settleFrom: 0, settleTo: 0,
    };
  }
  return a.skate;
}

function applyAvatarSkate(a, on) {
  if (!a || !a.deer) return;
  const sk = avatarSkateStore(a);
  const v = !!on;
  if (!v) {
    if (!sk.on) return;
    sk.on = false;
    for (const b of sk.blades) b.visible = false;
    setDressVisibleFor(sk.parts, false);
    sk.jumpY = 0; sk.vy = 0; sk.lv = 0; sk.spinAng = 0; sk.spinT = 0; sk.settleT = 0;
    try { syncSantaCapeFor(a.deer); } catch (e) {}
    return;
  }
  const rigChanged = !!(sk.parts && sk.parts.group.parent !== a.deer.rig);
  if (sk.on && !rigChanged) return;          // 이미 입고 있음
  sk.on = true;
  try { syncSantaCapeFor(a.deer); } catch (e) {}
  /* 캐릭터 외형이 바뀌어 rig 가 새로 만들어졌으면 날·의상도 새 몸에 다시 붙인다 */
  if (rigChanged || !sk.blades.length || sk.blades.some((b) => !b.parent)) {
    sk.blades.length = 0;
    buildSkateBlades(a.deer, sk);
  }
  for (const b of sk.blades) b.visible = true;
  if (rigChanged || !sk.parts) sk.parts = makeDressFor(a.deer);
  setDressVisibleFor(sk.parts, true);
}

/* 남의 악셀 — 내 점프와 같은 중력·회전 속도로 굴린다 */
function remoteAxel(a, lv) {
  const sk = avatarSkateStore(a);
  if (!sk.on) return;
  const conf = AXEL[lv] || AXEL[1];
  const fromY = Math.max(0, sk.jumpY || 0);
  sk.vy = conf.vy;
  sk.jumpY = Math.max(0.01, fromY);
  const flight = (conf.vy + Math.sqrt(conf.vy * conf.vy + 2 * AXEL_G * fromY)) / AXEL_G;
  sk.spinRev = conf.rev;
  sk.spinRate = conf.rev / Math.max(0.3, flight);
  sk.spinT = flight;
  sk.settleT = 0;
  sk.lv = lv;
  if (conf.fx > 0 && a.root) {
    _axelCenterV.set(a.root.position.x, a.root.position.y + 0.9 + sk.jumpY, a.root.position.z);
    spawnSparkleFx(_axelCenterV, conf.fx === 1 ? 16 : 30, conf.fx === 1 ? 0.9 : 1.15);
    if (conf.fx === 2) spawnFlakeFx(_axelCenterV, 14);
  }
}

/* 남의 스케이트 프레임 처리 — 악셀 높이·회전·의상 반짝임 */
function updateAvatarSkate(a, dt, t, isDisco) {
  const sk = a.skate;
  if (!sk || !sk.on) return;
  if (sk.jumpY > 0 || sk.vy !== 0) {
    sk.vy -= AXEL_G * dt;
    sk.jumpY += sk.vy * dt;
    if (sk.jumpY <= 0) { sk.jumpY = 0; sk.vy = 0; }
  }
  if (sk.spinT > 0) {
    sk.spinAng += dt * Math.PI * 2 * sk.spinRate;
    sk.spinT = Math.max(0, sk.spinT - dt);
    if (sk.spinT <= 0) {
      sk.settleFrom = sk.spinAng;
      sk.settleTo = Math.PI * 2 * Math.max(1, Math.round(sk.spinRev || 1));
      sk.settleT = sk.settleDur;
    }
  } else if (sk.settleT > 0) {
    sk.settleT = Math.max(0, sk.settleT - dt);
    const k = 1 - sk.settleT / sk.settleDur;
    const e = k * k * (3 - 2 * k);
    sk.spinAng = sk.settleFrom + (sk.settleTo - sk.settleFrom) * e;
    if (sk.settleT <= 0) { sk.spinAng = 0; sk.spinRev = 0; }
  } else if (sk.spinAng) {
    sk.spinAng = 0;
  }
  if (a.root) {
    /* 높이는 지면(a.target.y) + 점프 높이로 매 프레임 정확히 잡는다
       (lerp 에 계속 더하면 높이가 쌓이거나 반대로 깎여 없어진다) */
    const baseY = Number.isFinite(a.target && a.target.y) ? a.target.y : 0;
    a.root.position.y = baseY + sk.jumpY;
    if (!isDisco) a.root.rotation.y = a.yaw + sk.spinAng;
  }
  updateDressFxFor(sk.parts, dt, t, {
    spinning: sk.spinT > 0 || sk.settleT > 0,
    air: sk.jumpY / 1.6,
    speed: a.speed || 0,
  });
}

/* 남의 아바타가 공중 악셀 중이면 팔을 머리 위로 들고 다리를 모은다 */
function poseAvatarAxel(a) {
  const sk = a.skate;
  if (!sk || !sk.on || sk.jumpY <= 0.03 || !a.deer) return;
  if (a.deer.arms) {
    a.deer.arms.L.rotation.z = -1.62; a.deer.arms.R.rotation.z = 1.62;
    a.deer.arms.L.rotation.x = 0; a.deer.arms.R.rotation.x = 0;
  }
  if (a.deer.legs) {
    a.deer.legs.L.rotation.x = -0.14; a.deer.legs.R.rotation.x = -0.14;
    a.deer.legs.L.rotation.z = 0.06; a.deer.legs.R.rotation.z = -0.06;
  }
}

/* 지나간 자리에 남는 흰 궤적 — 정해진 개수를 돌려 쓰고 4초에 걸쳐 사라진다
   궤적마다 Mesh + MeshBasicMaterial(96개)을 만들던 것을 InstancedMesh 하나로 합쳤다(드로우콜 96 → 1).
   인스턴스별 투명도는 aAlpha 인스턴스 속성으로 넣어 기존 페이드 곡선 그대로 유지한다. */
const _fxTrailDummy = new THREE.Object3D();
function ensureSkateTrailMesh() {
  if (SKATE.trailMesh) return;
  const geo = new THREE.PlaneGeometry(0.13, 1.3);
  geo.rotateX(-Math.PI / 2);
  const alpha = new THREE.InstancedBufferAttribute(new Float32Array(96), 1);
  alpha.setUsage(THREE.DynamicDrawUsage);
  geo.setAttribute('aAlpha', alpha);
  const mat = new THREE.MeshBasicMaterial({ color: 0xf2fdff, transparent: true, depthWrite: false });
  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = 'attribute float aAlpha;\nvarying float vAlpha;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\n  vAlpha = aAlpha;'
    );
    shader.fragmentShader = 'varying float vAlpha;\n' + shader.fragmentShader.replace(
      '#include <opaque_fragment>', '#include <opaque_fragment>\n  gl_FragColor.a *= vAlpha;'
    );
  };
  const m = new THREE.InstancedMesh(geo, mat, 96);
  m.name = 'skateTrail';
  m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  m.renderOrder = 3;
  m.frustumCulled = false;
  m.count = 0;
  m.visible = false;
  scene.add(m);
  SKATE.trailMesh = m;
  SKATE.trailAlpha = alpha;
}
function initSkateTrail() {
  ensureSkateTrailMesh();
  if (SKATE.trail.length) return;
  for (let i = 0; i < 96; i++) {
    SKATE.trail.push({ x: 0, y: 0, z: 0, yaw: 0, wide: false, born: 0, on: false });
  }
}
function spawnSkateTrail(x, z, yaw, wide) {
  const e = SKATE.trail[SKATE.ti];
  if (!e) return;
  SKATE.ti = (SKATE.ti + 1) % SKATE.trail.length;
  e.x = x; e.y = groundHeight(x, z) + 0.062; e.z = z;
  e.yaw = yaw; e.wide = !!wide;
  e.on = true;
  e.born = performance.now();
}
function updateSkateTrail() {
  if (!SKATE.trail.length || !SKATE.trailMesh) return;
  const now = performance.now();
  const mesh = SKATE.trailMesh;
  const alpha = SKATE.trailAlpha;
  let n = 0;
  for (let i = 0; i < SKATE.trail.length; i++) {
    const e = SKATE.trail[i];
    if (!e.on) continue;
    const age = (now - e.born) / 1000;
    if (age >= 4.2) { e.on = false; continue; }
    const k = age / 4.2;
    _fxTrailDummy.position.set(e.x, e.y, e.z);
    _fxTrailDummy.rotation.set(0, e.yaw, 0);
    _fxTrailDummy.scale.set(e.wide ? 1.7 : 1, 1, 1);
    _fxTrailDummy.updateMatrix();
    mesh.setMatrixAt(n, _fxTrailDummy.matrix);
    alpha.array[n] = 0.78 * (1 - k) * (1 - k);
    n++;
  }
  mesh.count = n;
  mesh.visible = n > 0;
  if (n > 0) { mesh.instanceMatrix.needsUpdate = true; alpha.needsUpdate = true; }
}

/* ⛸️ 버튼 · 스케이트 모드 켜고 끄기 */
function skateToggle(force) {
  if (!SKATE_AVAILABLE) return;
  const v = force === undefined ? !SKATE.on : !!force;
  SKATE.on = v;
  /* 2026-12-23 윤승 님 — "스케이트모드에서는 망또안보이게": 스케이트 중에는 산타망토 숨김 */
  try { syncSantaCapeFor(deer); } catch (e) {}
  if (v) {
    try { window.__trackClick('skate'); } catch (_) {}
    SKATE.vx = 0; SKATE.vz = 0;
    SKATE.heading = player.yaw;
    SKATE.prevHeading = player.yaw;
    SKATE.spinT = 0; SKATE.spinAng = 0;
    SKATE.jumpLv = 0; SKATE.landT = 0; SKATE.settleT = 0;
    initSkateTrail();
    buildSkateBlades();
    ensureSkateDress();          // ✨ 반짝이는 피겨복
    setDressVisible(true);
  } else {
    for (const e of SKATE.trail) e.on = false;
    if (SKATE.trailMesh) { SKATE.trailMesh.count = 0; SKATE.trailMesh.visible = false; }
    SKATE.spinT = 0; SKATE.spinAng = 0;
    SKATE.jumpLv = 0; SKATE.landT = 0; SKATE.settleT = 0;
    setDressVisible(false);      // 원래 스웨터 의상으로 복원
  }
  const btn = $('skate-btn');
  if (btn) {
    btn.classList.toggle('on', v);
    btn.textContent = v ? '⛸️ 스케이트 끄기' : '⛸️ 스케이트';
  }
  /* 다른 화면에서도 곁발 날·피겨복이 바로 보이도록 알린다 */
  broadcast('skate', { on: v });
  toast(v ? (skateOnIce() ? '⛸️ 스케이트 모드 켜짐 — 미끄러져 보세요!' : '⛸️ 스케이트 모드 켜짐 — 얼음 스케이트장으로 가 보세요!') : '⛸️ 스케이트 모드 꺼짐', 2200);
}

/* ⛸️ 버튼 연결 */
(function wireSkateBtn() {
  const btn = $('skate-btn');
  if (!btn || !SKATE_AVAILABLE) return;
  btn.addEventListener('pointerdown', (e) => e.stopPropagation());
  btn.addEventListener('click', (e) => { e.stopPropagation(); skateToggle(); });
})();

/* 빙판 위 이동 — 관성 글라이딩(가속·감속·커브 기울기) */
function skatePhysics(dt, mx, mz, ml, mag) {
  const ACC = 10.5, MAX = 13.5, INERTIA = 0.24;
  const hasInput = ml > 0.06;
  let sp = Math.hypot(SKATE.vx, SKATE.vz);
  let ang = sp > 0.25 ? Math.atan2(SKATE.vx, SKATE.vz) : SKATE.heading;
  if (hasInput) {
    const want = Math.atan2(mx / ml, mz / ml);
    const diff = angDiff(ang, want);
    /* 빠를수록 큰 호를 그린다 — 커브에서 몸이 기우는 느낌 */
    const turnRate = 3.6 * (1 - clamp(sp / MAX, 0, 1) * 0.55);
    ang += clamp(diff, -turnRate * dt, turnRate * dt);
    sp += ACC * Math.min(1, mag) * dt * Math.max(0.15, Math.cos(diff));
  }
  /* 커브 기울기 — 진행 방향이 얼마나 빨리 도는지로 몸을 기운다 */
  const dYawNow = clamp(angDiff(SKATE.prevHeading === undefined ? ang : SKATE.prevHeading, ang) / Math.max(dt, 1e-3), -6, 6);
  SKATE.prevHeading = ang;
  const leanWant = hasInput ? clamp(dYawNow / 2.2, -1, 1) : 0;
  SKATE.turn = lerp(SKATE.turn, leanWant, 1 - Math.exp(-(hasInput ? 9 : 3.2) * dt));
  sp = Math.min(sp, MAX);
  sp *= Math.exp(-INERTIA * dt);            // 얼음 마찰은 아주 작다 — 관성으로 죽죽
  if (sp < 0.06) sp = 0;
  SKATE.heading = ang;
  SKATE.vx = Math.sin(ang) * sp;
  SKATE.vz = Math.cos(ang) * sp;
  player.pos.x += SKATE.vx * dt;
  player.pos.z += SKATE.vz * dt;
  player.targetYaw = ang;
  player.speed = sp;
  player.moving = sp > 0.45;

  /* 광장 경계 밖으로 미끄러져 나가지 않는다 — 콘서트장 바깥 일주 순환 얼음길은 경계(92) 밖으로
     나가므로 그 둘레(콘서트장 원)까지는 지나갈 수 있게 하고, 그 밖으로만 되민다. (2026-12-16 pm6) */
  if (clampWalkBoundary(player.pos)) {
    SKATE.vx *= 0.5; SKATE.vz *= 0.5; sp *= 0.5;
  }
  _skateBefore.copy(player.pos);
  resolveWorldCollision(player.pos, 0.48, player.jumpY || 0);
  if (player.pos.distanceToSquared(_skateBefore) > 1e-4) { SKATE.vx *= 0.35; SKATE.vz *= 0.35; player.speed *= 0.35; }

  /* 지나간 자리 궤적 — 날이 얼음에 닿아 있을 때만 남는다.
     점프·더블/트리플 악셀로 공중에 떠 있는 동안에는 바닥에 자국을 찍지 않는다.
     (2026-12-16 "점프하는동안에는 바닥에 스케이트자국안남게") */
  const groundedForTrail = (player.jumpY || 0) <= 0.05;
  SKATE.trailT += dt;
  if (groundedForTrail && sp > 1.1 && SKATE.trailT > 0.07) {
    SKATE.trailT = 0;
    const nx = Math.cos(ang), nz = -Math.sin(ang);
    for (const s of [-0.11, 0.11]) {
      spawnSkateTrail(player.pos.x + nx * s, player.pos.z + nz * s, ang);
    }
  }
}

const _skateBefore = new THREE.Vector3();
/* 프레임마다 — 궤적 감쇠·날 표시·빙판 자세·피겨 스핀 */
function updateSkate(dt, t) {
  /* 궤적 서서히 사라짐 */
  updateSkateTrail();
  if (!SKATE_AVAILABLE) return;

  /* 버튼 노출 — 관리자 모드 + 광장 입장 뒤, 오두막 실내(inCabin)에서는 숨긴다.
     실내는 빙판이 아니라 스케이트가 의미 없으므로 버튼을 감추고, 밖으로 나오면 그대로 다시 나온다.
     (SKATE.on 상태는 건드리지 않는다 — 타던 중이었다면 광장으로 나왔을 때 이어서 탄다) */
  const wantBtn = !!SKATE_AVAILABLE && !!state.started && !state.intro && !state.inCabin;
  if (wantBtn !== SKATE.btnShown) {
    SKATE.btnShown = wantBtn;
    const btn = $('skate-btn');
    if (btn) btn.classList.toggle('show', wantBtn);
  }
  const showBlades = SKATE.on && !state.inCabin && !state.intro;
  if (showBlades && !SKATE.blades.length) buildSkateBlades();
  for (const b of SKATE.blades) b.visible = showBlades;

  /* ✨ 피겨복 — 스케이트 모드일 때만 보이고, 캐릭터 외형이 바뀌면 새 몸에 다시 붙인다 */
  if (SKATE.on) ensureSkateDress();
  setDressVisible(SKATE.on && !state.inCabin && !state.intro);
  try { syncSantaCapeFor(deer); } catch (e) {}
  updateDressFx(dt, t);

  /* 피겨 스핀 진행 — 남은 비행 시간 동안 spinRev 바퀴.
     착지 직전엔 settle 로 남은 반 바퀴를 마저 돌려 정면으로 내려온다(회전이 툭 끊기지 않게) */
  if (SKATE.spinT > 0) {
    SKATE.spinAng += dt * Math.PI * 2 * SKATE.spinRate;
    SKATE.spinT = Math.max(0, SKATE.spinT - dt);
    if (SKATE.spinT <= 0) {
      SKATE.settleFrom = SKATE.spinAng;
      SKATE.settleTo = Math.PI * 2 * Math.max(1, Math.round(SKATE.spinRev || 1));
      SKATE.settleT = SKATE.settleDur;
    }
  } else if (SKATE.settleT > 0) {
    SKATE.settleT = Math.max(0, SKATE.settleT - dt);
    const sk = 1 - SKATE.settleT / SKATE.settleDur;
    const se = sk * sk * (3 - 2 * sk);
    SKATE.spinAng = SKATE.settleFrom + (SKATE.settleTo - SKATE.settleFrom) * se;
    if (SKATE.settleT <= 0) { SKATE.spinAng = 0; SKATE.spinRev = 0; }
  } else if (SKATE.spinAng !== 0) {
    SKATE.spinAng = 0;
  }
  if (SKATE.spinAng !== 0 && deer.root) deer.root.rotation.y = player.yaw + SKATE.spinAng;

  /* 악셀 콤보 — 착지하고 0.35초가 지나면 다음 점프는 다시 싱글부터 */
  if (SKATE.jumpLv > 0) {
    if ((player.jumpY || 0) > 0.02) SKATE.landT = 0;
    else {
      SKATE.landT += dt;
      if (SKATE.landT > 0.35) { SKATE.jumpLv = 0; SKATE.landT = 0; }
    }
  }

  if (!skateOnIce()) {
    SKATE.vx = 0; SKATE.vz = 0;
    return;
  }
  const sp = player.speed || 0;
  const glide = clamp(sp / 9, 0, 1);
  const airborne = (player.jumpY || 0) > 0.03;

  /* 지나가며·돌며 흩날리는 별빛 글리터 */
  SKATE.glitT += dt;
  const spinNow = SKATE.spinT > 0 || SKATE.settleT > 0 || (airborne && SKATE.jumpLv > 0);
  if (spinNow && SKATE.glitT > 0.055) {
    SKATE.glitT = 0;
    spawnSkateGlitter(2, 1.05);
  } else if (sp > 3.4 && SKATE.glitT > 0.13) {
    SKATE.glitT = 0;
    spawnSkateGlitter(1, 0.55);
  }

  /* 빙판 위 자세 — 무릎 살짝 굽히고 팔은 옆으로, 커브에서는 몸을 기운다 */
  if (deer.legs && state.mode !== 'ride') {
    deer.legs.L.rotation.x = -0.16 - 0.1 * glide;
    deer.legs.R.rotation.x = 0.08 + 0.1 * glide;
    deer.legs.L.rotation.z = 0.15;
    deer.legs.R.rotation.z = -0.15;
  }
  if (deer.arms && !isSittingOutside() && !roast.active) {
    deer.arms.L.rotation.z = -0.58 - 0.3 * glide;
    deer.arms.R.rotation.z = 0.58 + 0.3 * glide;
  }
  /* 공중 악셀 자세 — 팔은 머리 위로, 다리는 모아 뻗는다 */
  if (airborne && SKATE.jumpLv > 0) {
    if (deer.arms) {
      deer.arms.L.rotation.z = -1.62; deer.arms.R.rotation.z = 1.62;
      deer.arms.L.rotation.x = 0; deer.arms.R.rotation.x = 0;
    }
    if (deer.legs) {
      deer.legs.L.rotation.x = -0.14; deer.legs.R.rotation.x = -0.14;
      deer.legs.L.rotation.z = 0.06; deer.legs.R.rotation.z = -0.06;
    }
  }
  deer.root.rotation.z = -SKATE.turn * 0.34 * (0.4 + 0.6 * glide);
}

/* --------------------------------------------------------------- 광장 걸을 수 있는 범위
   2026-12-16 pm6 — 광장 이동 경계 63m → 92m(중심 0,-4). 콘서트장(마당 중심 61,27 · 원판 24.2m)과
   그 바깥 일주 순환 얼음길(반경 31~33m · 둑까지 37m)을 돌 수 있도록, 광장 원과 콘서트장 원의
   합집합을 걸을 수 있는 자리로 본다(두 원은 서로 겹쳐 길이 끊기지 않는다).
   평상시 콘서트장 원은 38m(얼음길 둘레), 공연이 켜지면 52m(예전 HALL_WALK_R 그대로).
   밖으로 나가면 더 가까운 쪽 경계로 되민다. */
const PLAZA_WALK_R = 92;
const HALL_WALK_R = 52;
const HALL_RING_WALK_R = 38;
function clampWalkBoundary(pos) {
  const rad = Math.hypot(pos.x, pos.z + 4);
  const overP = rad - PLAZA_WALK_R;
  const hc = world.concertHallPos || world.birthdayCakePos;
  if (!hc) {
    if (overP <= 0) return false;
    const k = PLAZA_WALK_R / rad;
    pos.x *= k; pos.z = (pos.z + 4) * k - 4;
    return true;
  }
  const hd = Math.hypot(pos.x - hc.x, pos.z - hc.z);
  const hallR = (world.concertOn || world.birthdayCakeOn) ? HALL_WALK_R : HALL_RING_WALK_R;
  const overH = hd - hallR;
  if (overP <= 0 || overH <= 0) return false;
  if (overP <= overH) {
    const k = PLAZA_WALK_R / rad;
    pos.x *= k; pos.z = (pos.z + 4) * k - 4;
  } else {
    const k = hallR / Math.max(1e-4, hd);
    pos.x = hc.x + (pos.x - hc.x) * k;
    pos.z = hc.z + (pos.z - hc.z) * k;
  }
  return true;
}

/* ============================================================ 🎢 생일 케이크 계단 미끄럼틀 (2026-12-18)
   윤승 님 — 새벽 채팅 "올라올 때는 계단이고 내려갈 때는 미끄럼틀 안 대나?" → "될거같음!!!!"
   · 올라갈 때는 기존 그대로 계단을 한 칸씩 걸어 올라간다(아무 변화 없음).
   · 계단 위에서 바깥(아래) 방향으로 내려가기 시작하면 미끄럼틀 모드로 들어가
     계단 축을 따라 가속하며 매끄러운 경사로를 스르르 미끄러져 내려간다.
     좌우 입력으로 살짝 방향을 틀 수 있고, 바닥에 닿으면 눈가루와 함께 마무리된다.
   · 점프·춤·스케이트·오두막 진입 등 다른 동작을 하면 즉시 풀린다. */
const CAKE_SLIDE = { on: false, spd: 0, t: 0, lean: 0, fxT: 0 };
const _cakeSlideVec = new THREE.Vector3();
function cakeSlideStop(burstOut) {
  if (!CAKE_SLIDE.on) return;
  CAKE_SLIDE.on = false;
  CAKE_SLIDE.spd = 0;
  CAKE_SLIDE.t = 0;
  CAKE_SLIDE.lean = 0;
  if (burstOut) {
    const p = player.pos.clone(); p.y += 0.12;
    burst(p, 10, 1.7, 1.2);
  }
}
function cakeSlideStart(spd0, info) {
  if (!info || !info.inZone) return false;
  CAKE_SLIDE.on = true;
  CAKE_SLIDE.spd = Math.max(3.4, spd0 || 0);
  CAKE_SLIDE.t = 0;
  CAKE_SLIDE.lean = 0;
  CAKE_SLIDE.fxT = 0;
  player.targetYaw = Math.atan2(info.ux, info.uz);
  try { playStepSfx(0.8); } catch (e) {}
  return true;
}

function updatePlayer(dt, t) {
  if (state.intro) {
    deer.root.position.copy(player.pos);
    if (world.updateShootingStars) world.updateShootingStars(dt);
  animateDeer(deer, dt, t, { moving: false, speed: 0 });
    return;
  }
  if (state.mode === 'ride') {
    /* 🦌 루돌프 등(1번 자리)에 탔을 때는 말타기 자세, 뒤쪽 좌석(2번)은 썰매 앉은 자세 */
    animateDeer(deer, dt, t, {
      moving: false, speed: 0, riding: true,
      straddle: !!(rudRide.active && rudRide.seat === 1),
      waving: waveAmountOf(wave.t), dancing: danceAmount(),
    });
    return;
  }

  let ix = 0, iy = 0;
  if (stick.id !== null || Math.abs(stick.x) + Math.abs(stick.y) > 0.01) { ix = stick.x; iy = stick.y; }
  if (keys.left) ix -= 1;
  if (keys.right) ix += 1;
  if (keys.up) iy -= 1;
  if (keys.down) iy += 1;

  let mag = Math.hypot(ix, iy);
  if (mag > 1) { ix /= mag; iy /= mag; mag = 1; }
  if (state.mode === 'roast' || eat.active || (GD.on && !state.inCabin)) { ix = 0; iy = 0; mag = 0; }   // 💃 전원 군무 중에는 제자리에서 춤만

  /* 같은 방향으로 꾹 누르고 걸으면 약 1.8초 뒤부터 최대 1.7배로 빨라진다 */
  if (mag > 0.25) {
    const inAng = Math.atan2(ix, iy);
    if (player.holdDir == null || Math.abs(angDiff(player.holdDir, inAng)) > 0.9) {
      player.holdDir = inAng;
      player.holdT = 0;
    } else if (player.holdT < 4) {
      player.holdT += dt;
    }
  } else {
    player.holdT = 0;
    player.holdDir = null;
  }
  const boost = 1 + 0.75 * clamp((player.holdT - 1.5) / 0.55, 0, 1);

  const fx = -Math.sin(view.yaw), fz = -Math.cos(view.yaw);
  const rx = Math.cos(view.yaw), rz = -Math.sin(view.yaw);

  let mx = fx * (-iy) + rx * ix;
  let mz = fz * (-iy) + rz * ix;
  const ml = Math.hypot(mx, mz);
  player.moving = ml > 0.06;
  if (isSittingOutside()) {
    /* 실제로 밀었을 때만 일어선다 — 앉아서 핀치하려고 엄지를 조이스틱에 얹기만 해도
       캐릭터가 툭 일어나던 문제(2026-12-11 윤승 님 "전광판 앞에 앉았더니 줌아웃이 안 돼"). */
    if (mag > 0.3) standUpOutside();
    player.moving = false;
    player.speed = 0;
    mx = 0; mz = 0;
  }
  if (state.roomPose === 'piano' && (!state._poseSatAt || performance.now() - state._poseSatAt > 600) && world.roomPianoPos && dist2(player.pos, world.roomPianoPos) > 1.8) {
    state.roomPose = null;
    if (state._pianoTimer) { clearTimeout(state._pianoTimer); state._pianoTimer = null; }
    stopPianoRoomEffect();
    broadcast('piano_play', { id: myId, nick: myNick, active: false });
    updateContextUI();
  }
  if (player.moving && state.roomPose && (!state._poseSatAt || performance.now() - state._poseSatAt > 400)) {
    const wasPiano = state.roomPose === 'piano';
    state.roomPose = null;
    if (state._prePosePos) {
      player.pos.set(state._prePosePos.x, world.roomOriginY + 0.04, state._prePosePos.z);
      state._prePosePos = null;
    }
    player.baseY = world.roomOriginY + 0.04;
    deer.root.rotation.x = 0; deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
    if (wasPiano) {
      if (state._pianoTimer) { clearTimeout(state._pianoTimer); state._pianoTimer = null; }
      stopPianoRoomEffect();
      broadcast('piano_play', { id: myId, nick: myNick, active: false });
    }
    updateContextUI();
  }
  /* 안전장치 — 피아노에서 일어났는데 오르골·배너가 남아 있으면 즉시 정리한다 */
  if (state._pianoMine && (!state.inCabin || state.roomPose !== 'piano')) {
    state._pianoMine = false;
    stopPianoRoomEffect();
    broadcast('piano_play', { id: myId, nick: myNick, active: false });
    updateContextUI();
  }
  /* 🎢 케이크 계단 미끄럼틀 — 내려가는 중이면 걷기 대신 미끄러져 내려간다 */
  const cakeStairInfoNow = (!state.inCabin && world.birthdayCakeOn && world.cakeStairInfo)
    ? world.cakeStairInfo(player.pos.x, player.pos.z) : null;
  if (CAKE_SLIDE.on) {
    if (state.inCabin || !world.birthdayCakeOn || !cakeStairInfoNow || !cakeStairInfoNow.inZone
      || (player.jumpY || 0) > 0.05 || state.mode === 'roast' || eat.active || skateOnIce()) {
      cakeSlideStop(false);
    }
  }
  const _preMoveX = player.pos.x, _preMoveZ = player.pos.z;
  if (CAKE_SLIDE.on) {
    const st = cakeStairInfoNow;
    CAKE_SLIDE.t += dt;
    /* 아래로 갈수록 점점 빨라진다 — 스르르륵 */
    CAKE_SLIDE.spd = Math.min(19, CAKE_SLIDE.spd + (9.5 + CAKE_SLIDE.spd * 0.32) * dt);
    /* 좌우 입력 — 계단 축의 옆 방향(perp +)으로 살짝 틀어 탄다 */
    const latIn = clamp(mx * (-st.uz) + mz * st.ux, -1, 1);
    const latV = latIn * 2.8;
    player.pos.x += (st.ux * CAKE_SLIDE.spd + (-st.uz) * latV) * dt;
    player.pos.z += (st.uz * CAKE_SLIDE.spd + st.ux * latV) * dt;
    /* 계단 폭 밖으로 미끄러져 나가지 않게 옆 거리만 되민다 */
    const st2 = world.cakeStairInfo(player.pos.x, player.pos.z);
    const maxPerp = Math.max(0.4, st.halfW - 0.5);
    if (Math.abs(st2.perp) > maxPerp) {
      const over = st2.perp - Math.sign(st2.perp) * maxPerp;
      player.pos.x -= (-st2.uz) * over;
      player.pos.z -= st2.ux * over;
    }
    clampWalkBoundary(player.pos);
    const slideLift = world.cakeSlideHeightAt ? world.cakeSlideHeightAt(player.pos.x, player.pos.z) : 0;
    _cakeSlideVec.copy(player.pos);
    resolveWorldCollision(player.pos, 0.48, slideLift);
    if (player.pos.distanceToSquared(_cakeSlideVec) > 0.01) CAKE_SLIDE.spd *= 0.72;
    player.targetYaw = Math.atan2(st.ux, st.uz);
    player.speed = CAKE_SLIDE.spd;
    player.moving = true;
    CAKE_SLIDE.lean = lerp(CAKE_SLIDE.lean, latIn, 1 - Math.exp(-9 * dt));
    /* 미끄러지는 동안 발밑 눈가루·반짝이 */
    CAKE_SLIDE.fxT -= dt;
    if (CAKE_SLIDE.fxT <= 0 && CAKE_SLIDE.spd > 3.5) {
      CAKE_SLIDE.fxT = 0.055;
      const bp = player.pos.clone(); bp.y += 0.08;
      burst(bp, 1, 1.1, 0.6);
      if (Math.random() < 0.3) { try { spawnGoldFx(bp, 1); } catch (e) {} }
    }
    const stBottom = world.cakeStairInfo(player.pos.x, player.pos.z);
    const atBottom = stBottom.along >= st.rOut - 0.6 || slideLift <= 0.05;
    if (atBottom || CAKE_SLIDE.t > 6) {
      const keep = CAKE_SLIDE.spd;
      cakeSlideStop(true);
      /* 바닥에 닿을 때 살짝 폴짝 — 스르륵 내려와 톡 */
      if (atBottom && keep > 5) { player.vy = 2.6; }
    }
  } else if (skateOnIce()) {
    /* ⛸️ 빙판 위 — 걷기 대신 관성 글라이딩 물리 */
    skatePhysics(dt, mx, mz, ml, mag);
  } else if (player.moving) {
    mx /= ml; mz /= ml;
    player.targetYaw = Math.atan2(mx, mz);
    player.speed = lerp(player.speed, (state.inCabin ? 5.3 : 4.7) * mag * boost, 1 - Math.exp(-10 * dt));
    player.pos.x += mx * player.speed * dt;
    player.pos.z += mz * player.speed * dt;
    // 발걸음 소리 — 걷는 속도에 맞춰 사각사각
    player.stepAcc = (player.stepAcc || 0) + dt * player.speed * 0.62;
    if (player.stepAcc >= 1) {
      player.stepAcc = 0;
      playStepSfx(clamp(player.speed / 4.3, 0.55, 1.5));
    }
    // 걸은 거리만큼 눈송이가 하나씩 모인다
    player.walkDist += player.speed * dt;
    if (player.walkDist > 20) {
      player.walkDist = 0;
      addSnow(1, player.pos.clone().add(new THREE.Vector3(0, 0.35, 0)));
    }
    if (state.inCabin) {
      player.pos.x = clamp(player.pos.x, -24.0, 24.0);
      player.pos.z = clamp(player.pos.z, -18.0, 18.0);
      const pdx = player.pos.x - (-18.5), pdz = player.pos.z - 12.5;
      const pdist = Math.hypot(pdx, pdz);
      if (pdist > 0.001 && pdist < 2.25) {
        player.pos.x = -18.5 + (pdx / pdist) * 2.25;
        player.pos.z = 12.5 + (pdz / pdist) * 2.25;
      }
      // 4개 테이블 + 침대 충돌 방지
      const roomObs = [
        [-1.9, 0.2, 3.3],
        [1.9, 0.2, 3.3],
        [-13.0, 8.0, 2.25],
        [13.0, 8.0, 2.25],
        [-14.0, -9.5, 2.25],
        [-22.5, -16.5, 2.3],
        [22.5, -16.5, 2.3],
        [-22.5, 16.5, 2.3],
        [22.5, 16.5, 2.3],
      ];
      if (world.roomBedPos && state.roomPose !== 'bed') {
        roomObs.push([world.roomBedPos.x, world.roomBedPos.z, 2.35]);
      }
      if (world.roomSofaPos && state.roomPose !== 'sofa') {
        roomObs.push([world.roomSofaPos.x + 0.55, world.roomSofaPos.z - 0.9, 0.95], [world.roomSofaPos.x + 0.55, world.roomSofaPos.z + 0.9, 0.95]);
      }
      /* 2026-12-23 pm4 — 남쪽 벽 TV 소파도 통과하지 못하게 (앉아 있을 뗜 제외) */
      if (world.roomTVSofaPos && state.roomPose !== 'tvsofa') {
        roomObs.push([world.roomTVSofaPos.x - 1.55, world.roomTVSofaPos.z, 1.0], [world.roomTVSofaPos.x, world.roomTVSofaPos.z, 1.0], [world.roomTVSofaPos.x + 1.55, world.roomTVSofaPos.z, 1.0]);
      }
      /* 2026-12-23 pm5 — 북쪽 벽난로 앞 소파 충돌 (앉아 있을 때는 제외) */
      if (world.roomNSofaPos && state.roomPose !== 'nsofa') {
        roomObs.push([world.roomNSofaPos.x - 1.55, world.roomNSofaPos.z, 1.0], [world.roomNSofaPos.x, world.roomNSofaPos.z, 1.0], [world.roomNSofaPos.x + 1.55, world.roomNSofaPos.z, 1.0]);
      }
      for (const [ox, oz, orad] of roomObs) {
        const dx = player.pos.x - ox, dz = player.pos.z - oz;
        const d = Math.hypot(dx, dz);
        if (d > 0.001 && d < orad) {
          player.pos.x = ox + (dx / d) * orad;
          player.pos.z = oz + (dz / d) * orad;
        }
      }
    } else {
      /* 12/14 — 콘서트장(58,30)은 광장 반경(63) 밖에 있어서 걸어서는 갈 수 없었다(걸어가면
         경계로 되밀림). 콘서트장이 열려 있으면 그 자리 둘레도 걸을 수 있게 두 원의 합집합으로
         판정한다.
         2026-12-16 pm6 — 광장 경계 63 → 92m, 콘서트장 바깥 일주 순환길(마당 중심 61,27 · 바깥 37m)을
         따라 걷고 스케이트를 탈 수 있게 콘서트장 원(평상시 38m / 공연 중 52m)과의 합집합으로 판정한다. */
      clampWalkBoundary(player.pos);
      const curCakeLift = (!state.inCabin && world.birthdayCakeOn && world.cakeHeightAt)
        ? world.cakeHeightAt(player.pos.x, player.pos.z) : 0;
      resolveWorldCollision(player.pos, 0.48, Math.max(player.jumpY || 0, curCakeLift));
      /* 🎢 계단 위에서 바깥(아래)로 내려가기 시작하면 미끄럼틀 진입 — 올라갈 때(along 감소)는 그대로 계단 */
      if (!state.inCabin && world.birthdayCakeOn && world.cakeStairInfo && (player.jumpY || 0) <= 0.05) {
        const stNow = world.cakeStairInfo(player.pos.x, player.pos.z);
        if (stNow && stNow.inZone && stNow.along > stNow.rIn + 0.4) {
          const hPrev = world.cakeSlideHeightAt ? world.cakeSlideHeightAt(_preMoveX, _preMoveZ) : 0;
          const hNow = world.cakeSlideHeightAt ? world.cakeSlideHeightAt(player.pos.x, player.pos.z) : 0;
          const outMoved = (player.pos.x - _preMoveX) * stNow.ux + (player.pos.z - _preMoveZ) * stNow.uz;
          if (outMoved > 0.01 && hNow < hPrev - 0.005 && hPrev > 0.35) {
            cakeSlideStart(player.speed, stNow);
          }
        }
      }
    }
  } else {
    player.speed = lerp(player.speed, 0, 1 - Math.exp(-12 * dt));
    player.stepAcc = 0;
  }

  player.yaw = angleLerp(player.yaw, player.targetYaw, 1 - Math.exp(-12 * dt));

  if (snowAngelDecals.length) {
    const nowMs = Date.now();
    for (let i = snowAngelDecals.length - 1; i >= 0; i--) {
      const sd = snowAngelDecals[i];
      const age = (nowMs - sd.born) / 1000;
      if (age >= 60.0) {
        scene.remove(sd.mesh);
        sd.mat.dispose();
        snowAngelDecals.splice(i, 1);
      } else if (age > 55.0) {
        sd.mat.opacity = 0.92 * (1 - (age - 55.0) / 5.0);
      }
    }
  }
  if (snowAngel.active) {
    if (player.jumpY > 0.12 || (snowAngel.t > 0.35 && player.moving) || state.inCabin || state.riding) {
      snowAngel.active = false;
      deer.root.rotation.order = 'XYZ';
      deer.root.rotation.x = 0;
    } else {
      snowAngel.t += dt;
      if (!snowAngel.stamped && snowAngel.t >= 0.25) {
        snowAngel.stamped = true;
        spawnSnowAngelDecal(snowAngel.x, snowAngel.z, snowAngel.yaw);
        broadcast('snow_angel', { x: snowAngel.x, z: snowAngel.z, yaw: snowAngel.yaw });
      }
      if (snowAngel.t >= snowAngel.dur) {
        snowAngel.active = false;
        deer.root.rotation.order = 'XYZ';
        deer.root.rotation.x = 0;
      }
    }
  }
  if (state.inCabin && state.roomPose === 'bed') {
    player.baseY = world.roomOriginY + 0.85;
    deer.root.rotation.x = -Math.PI / 2;
  } else if (state.outSeat != null && world.campStools && world.campStools[state.outSeat]) {
    player.baseY = world.campStools[state.outSeat].pos.y + 0.5;
    deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
    deer.root.rotation.x = 0;
  } else if (state.outSofa != null && world.sofaSeats && world.sofaSeats[state.outSofa]) {
    const _ss = world.sofaSeats[state.outSofa];
    player.baseY = _ss.sitY != null ? _ss.sitY : _ss.pos.y + 0.56;
    deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
    deer.root.rotation.x = 0;
  } else if (state.inCabin && (state.roomPose === 'sofa' || state.roomPose === 'tvsofa' || state.roomPose === 'nsofa' || state.roomPose === 'chair' || state.roomPose === 'piano')) {
    player.baseY = world.roomOriginY + (state.roomPose === 'piano' ? 0.56 : (state.roomPose === 'sofa' || state.roomPose === 'tvsofa' || state.roomPose === 'nsofa') ? 0.54 : 0.48);
    deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
    deer.root.rotation.x = 0;
  } else {
    const onStage = state.inCabin && world.danceStagePos && dist2(player.pos, world.danceStagePos) < 4.5;
    /* 12/14 — 콘서트장 마당 원판(0.48m) 위로 걸어 올라간다. 원판 끝에서 부드럽게 오르내림 */
    let deckLift = 0;
    if (!state.inCabin && world.concertOn && world.concertHallPos && world.concertDeckR) {
      const dh = dist2(player.pos, world.concertHallPos);
      deckLift = (world.concertDeckH || 0) * clamp((world.concertDeckR + 0.45 - dh) / 0.9, 0, 1);
    }
    /* 12/15 — 4배 케이크 + 넓은 계단 높이 계산 */
    let cakeLift = 0;
    if (!state.inCabin && world.birthdayCakeOn && world.cakeHeightAt) {
      /* 2026-12-18 — 미끄럼틀을 타는 동안에는 계단 단을 무시한 매끄러운 경사 높이로 */
      cakeLift = (CAKE_SLIDE.on && world.cakeSlideHeightAt)
        ? world.cakeSlideHeightAt(player.pos.x, player.pos.z)
        : world.cakeHeightAt(player.pos.x, player.pos.z);
    } else if (!state.inCabin && world.birthdayCakeOn && world.birthdayCakePos && world.cakeTiers) {
      const cd = dist2(player.pos, world.birthdayCakePos);
      const tiers = world.cakeTiers;
      if (cd <= tiers[2].r) cakeLift = tiers[2].topY;
      else if (cd <= tiers[1].r) cakeLift = tiers[1].topY;
      else if (cd <= tiers[0].r) cakeLift = tiers[0].topY;
      else if (cd <= (3.95 * (world.cakeScale || 2.5))) cakeLift = 0.34 * (world.cakeScale || 2.5);
    }
    const gY = groundHeight(player.pos.x, player.pos.z) + deckLift + cakeLift;
    player.baseY = state.inCabin ? (world.roomOriginY + (onStage ? 0.26 : 0.04)) : (snowAngel.active ? gY + 0.44 : gY);
    if (snowAngel.active) {
      deer.root.rotation.order = 'YXZ';
      deer.root.rotation.y = snowAngel.yaw;
      deer.root.rotation.x = -Math.PI / 2;
      deer.root.rotation.z = 0;
    } else if (deer.root.rotation.x !== 0) {
      deer.root.rotation.order = 'XYZ';
      deer.root.rotation.x = 0;
    }
    const _bs = deer.root.userData.baseScale || 0.82; if (Math.abs(deer.root.scale.y - _bs) > 0.005) deer.root.scale.setScalar(_bs);
    if (onStage && dance.t >= 0) {
      if (!dance.stageAuto) {
        dance.stageAuto = true;
        state._discoUntil = Date.now() + 5000;
        if (!state._discoAudio) {
          state._discoAudio = new Audio('https://audio-ssl.itunes.apple.com/itunes-assets/AudioPreview211/v4/49/2d/44/492d441e-f0ce-5c3a-dcc6-3a892d2600f2/mzaf_2765278844043228646.plus.aac.p.m4a');
          state._discoAudio.volume = 0.55;
        }
        const wasPlaying = musicOn;
        if (wasPlaying && audio) audio.pause();
        state._discoWasPlaying = wasPlaying;
        state._discoAudio.currentTime = 0;
        state._discoAudio.play().catch(() => {});
        if (state._discoTimer) clearTimeout(state._discoTimer);
        state._discoTimer = setTimeout(() => {
          state._discoTimer = null;
          dance.stageAuto = false;
          dance.t = -1;
          if (state._discoAudio) state._discoAudio.pause();
          if (state._discoWasPlaying && musicOn && audio) audio.play().catch(() => {});
        }, 5000);
      }
      /* 타이머가 늦게 돌아도 5초가 지나면 확실히 멈추게 (게임 시간이 느려져도 디스코가 계속되지 않도록) */
      if (!dance.stageAuto && dance.t >= 0) {
        const dStyle = dance.style || 0;
        if (dStyle === 0) {
          player.targetYaw += dt * 3.4;
          if (player.jumpY <= 0.01 && Math.random() < 0.07) player.vy = 4.8;
        } else if (dStyle === 1) {
          player.targetYaw += Math.sin(dance.t * 8.0) * dt * 5.2;
          deer.root.rotation.z = Math.sin(dance.t * 9.0) * 0.22;
          if (player.jumpY <= 0.01 && Math.random() < 0.08) player.vy = 3.8;
        } else {
          player.targetYaw += dt * 2.2;
          deer.root.rotation.x = Math.sin(dance.t * 10.0) * 0.16;
          if (player.jumpY <= 0.01 && (dance.t > 1.8 ? Math.random() < 0.14 : Math.random() < 0.05)) player.vy = dance.t > 1.8 ? 5.8 : 3.5;
        }
      }
      if (dance.stageAuto && state._discoUntil && Date.now() > state._discoUntil) stopDance();
      player.targetYaw += dt * 4.5;
      if (player.jumpY <= 0.01 && Math.random() < 0.075) {
        player.vy = 5.4;
      }
      if (Math.random() < 0.14) {
        spawnDanceNotes(player.pos.clone(), 1);
        spawnGoldFx(new THREE.Vector3(player.pos.x + (Math.random() - 0.5) * 1.4, player.pos.y + 1.2 + Math.random(), player.pos.z + (Math.random() - 0.5) * 1.4), 1);
      }
    } else if (!onStage && dance.stageAuto) {
      dance.stageAuto = false;
      dance.t = -1;
      if (state._discoTimer) { clearTimeout(state._discoTimer); state._discoTimer = null; }
      if (state._discoAudio) state._discoAudio.pause();
      if (state._discoWasPlaying && musicOn && audio) audio.play().catch(() => {});
    }
  }
  if (player.jumpY > 0 || player.vy !== 0) {
    player.vy -= 22 * dt;
    player.jumpY += player.vy * dt;
    if (player.jumpY <= 0) {
      const impact = Math.abs(player.vy);        // 착지 충격 — 높이 뛴 만큼 조금 더 묵직하게
      player.jumpY = 0;
      player.vy = 0;
      const lp = player.pos.clone(); lp.y = player.baseY + 0.06;
      burst(lp, 6, 1.3, 0.9);
      playLandSfx(clamp(impact / 7.6, 0.45, 1.15));
    }
  }
  player.pos.y = player.baseY + (player.jumpY || 0);
  deer.root.position.copy(player.pos);
  deer.root.rotation.y = player.yaw;
  deer.root.rotation.z = 0;
  if (dance.t >= 0 && !dance.stageAuto) {
    const dStyle = dance.style || 0;
    if (dStyle === 0) {
      deer.root.rotation.y = player.yaw + dance.t * 5.2;
      deer.root.rotation.z = Math.sin(dance.t * 10) * 0.14;
    } else if (dStyle === 1) {
      deer.root.rotation.z = Math.sin(dance.t * 9.5) * 0.36;
      deer.root.position.y += Math.abs(Math.sin(dance.t * 9.5)) * 0.28;
    } else {
      deer.root.rotation.x = Math.sin(dance.t * 11.0) * 0.28;
      deer.root.rotation.y = player.yaw + Math.sin(dance.t * 5.5) * 0.45;
    }
  }
  animateDeer(deer, dt, t, {
    sitting: isSittingOutside() || !!(state.inCabin && (state.roomPose === 'chair' || state.roomPose === 'sofa' || state.roomPose === 'tvsofa' || state.roomPose === 'nsofa' || state.roomPose === 'piano')),
    angel: !!snowAngel.active,
    moving: player.moving, speed: player.speed,
    roasting: roast.active, throwing: state.throwT,
    roastT: roast.active ? roast.t / roast.limit : 0,
    golden: roast.active && roast.ready,
    eating: eat.active ? eat.t / eat.dur : (CAKE_EAT.t > 0 ? 1 - Math.min(1, CAKE_EAT.t / CAKE_EAT_DUR) : (POP.nibbleT > 0 ? 1 - Math.min(1, POP.nibbleT / POP_NIBBLE_DUR) : 0)),
    eatKind: eat.active ? '' : ((CAKE_EAT.t > 0 || POP.nibbleT > 0) ? 'popcorn' : ''),
    /* 케이크 조각을 왼손(응원봉 반대편)에 들었으면 왼팔로 먹는 모션 */
    eatSide: (deer.cakeSlice && deer.cakeSlice.visible && deer.cakeSlice.userData.side === 'L') ? 'L' : 'R',
    waving: waveAmountOf(wave.t),
    dancing: (GD.on && !state.inCabin) ? 1 : danceAmount(),
    danceAmt: (GD.on && !state.inCabin) ? 1 : undefined,
    danceT: (GD.on && !state.inCabin) ? gdBeatSec() : undefined,
    stickShake: lightShakeAmount(),
    stickSide: deer._stickSide || 'R',
    firework: state.fireworkT > 0 ? 1 - Math.min(1, state.fireworkT / FIREWORK_DUR) : 0,
    hit: state.hitT > 0 ? state.hitT / HIT_DUR : 0,
    jumping: (player.jumpY || 0) > 0.04,
    sliding: CAKE_SLIDE.on,
    slideLean: CAKE_SLIDE.lean,
  });
  if (state.fireworkT > 0) state.fireworkT = Math.max(0, state.fireworkT - dt);
  if (POP.nibbleT > 0) POP.nibbleT = Math.max(0, POP.nibbleT - dt);
  if (LIGHT.shakeT > 0) LIGHT.shakeT = Math.max(0, LIGHT.shakeT - dt);
  /* 🍿 팝콘 컵은 손에 쥐어진 채 늘 세워 둔다 — 먹을 땐 입 쪽으로 살짝 기울인다 */
  if (deer.popcorn) {
    const nibK = POP.nibbleT > 0 ? Math.sin((1 - POP.nibbleT / POP_NIBBLE_DUR) * Math.PI) : 0;
    deer.popcorn.rotation.z = -deer.arms.R.rotation.z * 0.85;
    deer.popcorn.rotation.x = 0.08 - deer.arms.R.rotation.x * 0.72 + nibK * 0.22;
  }
  /* 🍰 케이크 조각 접시 — 팝콘처럼 손에서 늘 세워 두고, 먹을 땐 입 쪽으로 살짝 기울인다
     (응원봉 반대편 왼손에 들었을 수도 있으니, 실제로 든 쪽 팔 각도에 맞춰 보정한다) */
  if (deer.cakeSlice && deer.cakeSlice.visible) {
    const cakeK = CAKE_EAT.t > 0 ? Math.sin((1 - CAKE_EAT.t / CAKE_EAT_DUR) * Math.PI) : 0;
    const cakeArm = deer.cakeSlice.userData.side === 'L' ? deer.arms.L : deer.arms.R;
    deer.cakeSlice.rotation.z = -cakeArm.rotation.z * 0.85;
    deer.cakeSlice.rotation.x = 0.08 - cakeArm.rotation.x * 0.72 + cakeK * 0.26;
  }

  if (player.moving && Math.random() < dt * 5) {
    const p = player.pos.clone();
    p.y += 0.05;
    burst(p, 1, 0.7, 0.5);
  }
  if (state.throwT > 0) state.throwT = Math.max(0, state.throwT - dt);
  if (state.throwCooldown > 0) state.throwCooldown -= dt;
  if (state.hitT > 0) state.hitT = Math.max(0, state.hitT - dt);
  if (state.hitCooldown > 0) state.hitCooldown = Math.max(0, state.hitCooldown - dt);
}

/* ------------------------------------------------------------------ 눈덩이 업데이트 */
function updateSnowballs(dt) {
  for (let i = snowballs.length - 1; i >= 0; i--) {
    const b = snowballs[i];
    b.life -= dt;
    b.vel.y -= 15 * dt;
    b.mesh.position.addScaledVector(b.vel, dt);
    b.mesh.rotation.x += dt * 6;
    b.mesh.rotation.z += dt * 4;
    if (b.gold) {
      /* 금빛 궤적 — 날아가는 동안 작은 반짝이를 흘린다 */
      b.trail = (b.trail || 0) + dt;
      if (b.trail >= 0.045) { b.trail = 0; spawnGoldTrail(b.mesh.position); }
    }

    const pos = b.mesh.position;
    let hitSomething = false;

    if (!b.remote && sf.active && world.arena && world.arena.bots) {
      for (const bot of world.arena.bots) {
        const bp = bot.root.position;
        if (Math.hypot(pos.x - bp.x, pos.z - bp.z) < 0.72 && pos.y >= bp.y - 0.1 && pos.y <= bp.y + 1.95) {
          bot.hitShake = 1.0;
          burst(pos.clone(), 16, 2.2, 2.6);
          playSnowHitSfx();
          sfOnHit(myId, myNick, '__bot__', '눈사람 봇');
          hitSomething = true;
          break;
        }
      }
    }
    if (!hitSomething && !b.remote && sf.active && sf.oppId && sf.oppId !== '__bot__') {
      const oa = others.get(sf.oppId);
      if (oa) {
        const op = oa.root.position;
        if (Math.hypot(pos.x - op.x, pos.z - op.z) < 0.72 && pos.y >= op.y && pos.y <= op.y + 1.8) {
          burst(pos.clone(), 16, 2.2, 2.6);
          playSnowHitSfx();
          sfOnHit(myId, myNick, sf.oppId, sf.oppNick);
          hitSomething = true;
        }
      }
    }
    for (const s of world.snowmen) {
      if (hitSomething || b.remote) break;
      if (s.cooldown > 0) continue;
      const headHit = pos.distanceTo(s.head) < 0.55 * s.scale;
      const bodyHit = pos.distanceTo(s.center) < 1.0 * s.scale;
      if (headHit || bodyHit) {
        s.hitT = 0.7;
        s.cooldown = 0.45;
        const pts = headHit ? 15 : 10;
        state.score += pts;
        floatText(`+${pts}`, headHit ? s.head : s.center);
        burst(pos.clone(), headHit ? 26 : 18, 3.6, 2.6);
        playSnowHitSfx(headHit);      // 눈사람 명중 — 통통 튀는 타격음
        if (!state.firstHit) {
          state.firstHit = true;
          toast('명중! 눈사람이 휘청했어요 ❄️', 2200);
        } else if (headHit) {
          toast('정통으로 맞았어요! +15', 1400);
        }
        hitSomething = true;
        break;
      }
    }

    if (!hitSomething && !b.remote) {
      /* 장한음 NPC 맞히기 — 맞히면 받아친다 */
      if (npc.root) {
        const np = npc.root.position;
        const ncx = pos.x - np.x;
        const ncy = pos.y - (np.y + 0.95 * NPC_SCALE);
        const ncz = pos.z - np.z;
        const nR = 0.85 * NPC_SCALE;
        if (ncx * ncx + ncy * ncy + ncz * ncz < nR * nR) {
          burst(pos.clone(), 22, 3.2, 2.4);
          floatText('❄️ 퍽!', pos.clone());
          if (npcSfOpponent()) sfOnHit(myId, myNick, NPC_ID, NPC_NAME);   // 장한음과의 1:1 눈싸움 점수
          npcOnHit();
          hitSomething = true;
        }
      }
    }
    if (!hitSomething && !b.remote) {
      for (const a of others.values()) {
        if ((a.hitCooldown || 0) > 0) continue;
        const dx = pos.x - a.root.position.x;
        const dy = pos.y - (a.root.position.y + 0.72);
        const dz = pos.z - a.root.position.z;
        if (dx * dx + dy * dy + dz * dz < 0.78 * 0.78) {
          a.hitT = HIT_DUR;
          a.hitCooldown = 0.5;
          burst(pos.clone(), 22, 3.2, 2.4);
          showBubble(a.root, '앗 차거! ❄️');
          floatText('❄️ 퍽!', pos.clone());
          toast(`${a.nick || '친구'} 명중! ❄️`, 1600);
          broadcast('snowball-hit', { targetId: a.id, from: myNick });
          playSnowHitSfx(true);
          hitSomething = true;
          break;
        }
      }
    }

    if (!hitSomething && b.remote && state.hitCooldown <= 0) {
      const dx = pos.x - player.pos.x;
      const dy = pos.y - (player.pos.y + 0.72);
      const dz = pos.z - player.pos.z;
      if (dx * dx + dy * dy + dz * dz < 0.78 * 0.78) {
        state.hitT = HIT_DUR;
        state.hitCooldown = 0.5;
        if (npcSfOpponent()) sfOnHit(NPC_ID, NPC_NAME, myId, myNick);   // 장한음이 맞혔을 때 상대 점수
        burst(pos.clone(), 20, 3.2, 2.4);
        showBubble(deer.root, '앗 차거! ❄️');
        playSnowHitSfx(true);
        hitSomething = true;
      }
    }

    if (!hitSomething && pos.y <= groundHeight(pos.x, pos.z) + 0.12) {
      burst(pos.clone(), 10, 1.8, 1.6);
      playSnowHitSfx(false);
      hitSomething = true;
    }
    if (hitSomething || b.life <= 0) {
      if (b.gold && hitSomething) spawnGoldFx(b.mesh.position.clone(), 8);
      scene.remove(b.mesh);
      snowballs.splice(i, 1);
    }
  }
}

/* ------------------------------------------------------------------ 다른 밤비 업데이트 */
const _otherBefore = new THREE.Vector3();
function updateOthers(dt, t) {
  const now = performance.now();
  others.forEach((a) => {
    /* 🦌 하늘을 나는 루돌프 썰매 — 탄 밤비는 썰매의 안장(1번)·뒤 좌석(2번)에 함께 앉아 날아간다 */
    if (a.rud && a.rud.i != null) {
      const rs = (world.sleds || [])[a.rud.i];
      const rf = rudFlights[a.rud.i];
      if (rs && rf && rf.active) {
        sledSeatWorld(rs, a.rud.s, a.target);
        a.targetYaw = rs.group.rotation.y;
        a.rudTilt = { x: rs.group.rotation.x, z: rs.group.rotation.z };
      } else {
        a.rud = null;
      }
    }
    if (!Number.isFinite(a.root.position.x) || !Number.isFinite(a.root.position.y) || !Number.isFinite(a.root.position.z)) a.root.position.copy(a.target);
    const before = _otherBefore.copy(a.root.position);
    /* 썰매에 탄 밤비는 썰매 자세에 정확히 붙어야 해서 보간 없이 맞춘다 */
    /* 2026-12-23 pm7 — pos 전송 간격이 220→450ms 로 길어져 보간 계수를 9→4.5 로 완화.
       간격이 두 배가 되어도 속도 변화율이 예전(220ms·9)과 비슷해 끊김 없이 이어진다(정지 직전 속도가
       0.25m/s 밑으로 떨어져 걷기 애니가 깜빡이던 문제도 없어진다). */
    if (a.rud) a.root.position.copy(a.target);
    else a.root.position.lerp(a.target, 1 - Math.exp(-4.5 * dt));
    const moved = before.distanceTo(a.root.position) / Math.max(dt, 1e-4);
    a.yaw = a.rud ? (typeof a.targetYaw === 'number' ? a.targetYaw : a.yaw)
      : angleLerp(a.yaw, typeof a.targetYaw === 'number' ? a.targetYaw : a.yaw, 1 - Math.exp(-4.5 * dt));
    const onOtherDiscoStage = !!(a.inCabin && world.danceStagePos && dist2(a.root.position, world.danceStagePos) < 4.8);
    const isDisco = onOtherDiscoStage || !!(a.discoUntil && Date.now() < a.discoUntil);
    /* 💃 전원 군무 — 광장에 있는 모든 밤비가 같은 박자·같은 춤으로 계속 */
    const gdOn = GD.on && !a.inCabin;
    if (gdOn) { a.danceT = gdBeatSec(); a.danceStyle = gdStyleNow(); }
    if (isDisco) {
      const sDt = Math.min(dt, 0.05);
      if (!Number.isFinite(a.discoSpin)) a.discoSpin = 0;
      if (!Number.isFinite(a.discoJumpVy)) a.discoJumpVy = 5.4;
      if (!Number.isFinite(a.discoJumpY)) a.discoJumpY = 0;
      a.discoSpin += sDt * 7.5;
      a.root.rotation.order = 'XYZ';
      a.root.rotation.x = 0;
      a.root.rotation.z = 0;
      a.root.rotation.y = (Number.isFinite(a.yaw) ? a.yaw : 0) + a.discoSpin;
      a.discoJumpVy -= 18.0 * sDt;
      a.discoJumpY = Math.max(0, Math.min(2.2, a.discoJumpY + a.discoJumpVy * sDt));
      if (a.discoJumpY <= 0.001) { a.discoJumpY = 0; a.discoJumpVy = 5.4; }
      if (a.deer.root) { a.deer.root.position.y = a.discoJumpY; a.deer.root.visible = true; }
      else { a.deer.position.y = a.discoJumpY; a.deer.visible = true; }
      a.root.visible = true;
      if (!a._noCull) { a._noCull = true; a.root.traverse((o) => { o.frustumCulled = false; }); }
    } else {
      if (a.discoUntil) {
        a.discoUntil = 0;
        a.discoJumpY = 0;
        a.discoJumpVy = 0;
        a.discoSpin = 0;
        if (a.deer.root) a.deer.root.position.y = 0;
        else a.deer.position.y = 0;
      }
      a.root.rotation.order = (a.act === 'bed' || a.act === 'angel') ? 'YXZ' : 'XYZ';
      a.root.rotation.y = a.yaw;
      a.root.rotation.x = (a.act === 'bed' || a.act === 'angel') ? -Math.PI / 2 : 0;
      /* 썰매에 탄 밤비는 썰매가 기우는 만큼 함께 기운다 */
      if (a.rud && a.rudTilt) {
        a.root.rotation.order = 'YXZ';
        a.root.rotation.set(a.rudTilt.x * 0.7, a.yaw, a.rudTilt.z * 0.8);
      }
      if (a.act === 'angel') {
        a.root.position.y = Math.max(a.root.position.y, groundHeight(a.root.position.x, a.root.position.z) + 0.44);
      }
    }
    /* ⛸️ 남의 스케이트 — 악셀 점프 높이·회전과 피겨복 반짝임을 이 화면에서도 재현 */
    updateAvatarSkate(a, dt, t, isDisco);
    a.moving = moved > 0.25;
    a.speed = lerp(a.speed, a.moving ? Math.min(moved, 5) : 0, 1 - Math.exp(-8 * dt));
    if (a.hgState && (!a._hgBubAt || now - a._hgBubAt > 3200)) {
      a._hgBubAt = now;
      showBubble(a.root, a.hgState === 'play' ? '🔔 게임 중...' : '🔔 대기 중...', 3.8);
    }
    if (a.waveT != null) {
      a.waveT += dt;
      if (a.waveT >= WAVE_DUR) a.waveT = null;
    }
    if (a.danceT != null || isDisco) {
      a.last = now;
      a.root.visible = true;
      a.danceT = gdOn ? gdBeatSec() : (a.danceT || 0) + dt;
      if (gdOn) a.danceStyle = gdStyleNow();
      a.noteAcc = (a.noteAcc || 0) + dt;
      if (a.noteAcc > (isDisco ? 0.35 : 0.3)) { a.noteAcc = 0; spawnDanceNotes(a.root.position.clone(), 1); }
      if (!isDisco && !gdOn && a.danceT >= DANCE_DUR) a.danceT = null;
    }
    if (a.hitT > 0) a.hitT = Math.max(0, a.hitT - dt);
    if (a.hitCooldown > 0) a.hitCooldown = Math.max(0, a.hitCooldown - dt);
    const otherRoasting = a.act === 'roast';
    const otherSitting = a.act === 'sit' || !!(a.inCabin && a.act === 'sit');
    if (a.deer) {
      /* 남이 마시멜로를 굽고 있으면 꼬치·마시멜로가 실제로 손에 보이게 한다 */
      if (a.deer.skewer) a.deer.skewer.visible = otherRoasting;
      if (a.deer.snowInHand) a.deer.snowInHand.visible = !otherRoasting;
    }
    animateDeer(a.deer, dt, t, {
      moving: a.moving && !otherSitting, speed: otherSitting ? 0 : a.speed,
      riding: a.act === 'ride', roasting: otherRoasting, roastT: a.roastT || 0,
      straddle: !!(a.rud && a.rud.s === 1),
      sitting: otherSitting,
      eating: a.nibbleT > 0 ? 1 - Math.min(1, a.nibbleT / POP_NIBBLE_DUR) : 0,
      eatKind: a.nibbleT > 0 ? 'popcorn' : '',
      eatSide: (a.deer.cakeSlice && a.deer.cakeSlice.visible && a.deer.cakeSlice.userData.side === 'L') ? 'L' : 'R',
      waving: waveAmountOf(a.waveT),
      dancing: a.danceT != null ? (gdOn ? 1 : Math.min(1, a.danceT / DANCE_DUR)) : 0,
      danceAmt: gdOn ? 1 : undefined,
      danceT: gdOn ? gdBeatSec() : undefined,
      stickShake: a.stickT > 0 ? 1 - Math.min(1, a.stickT / LIGHT_SHAKE_DUR) : 0,
      stickSide: (a.deer && a.deer._stickSide) || 'R',
      firework: a.fireworkT > 0 ? 1 - Math.min(1, a.fireworkT / FIREWORK_DUR) : 0,
      hit: a.hitT > 0 ? a.hitT / HIT_DUR : 0,
      jumping: !!(a.skate && a.skate.on && a.skate.jumpY > 0.04),
    });
    poseAvatarAxel(a);
    /* 💃 전원 군무 — 내 화면·장한음 NPC 와 같은 스타일(dstyle) 0·1·2 몸통 회전을 그 아바타에도 그대로 */
    if (gdOn && a.danceT != null) {
      const bt = gdBeatSec(), gs = gdStyleNow();
      a.root.rotation.order = 'XYZ';
      if (gs === 0) {
        a.root.rotation.y = a.yaw + bt * 5.2;
        a.root.rotation.z = Math.sin(bt * 10) * 0.14;
      } else if (gs === 1) {
        a.root.rotation.z = Math.sin(bt * 9.5) * 0.36;
        a.root.position.y = (Number.isFinite(a.target && a.target.y) ? a.target.y : a.root.position.y) + Math.abs(Math.sin(bt * 9.5)) * 0.28;
      } else {
        a.root.rotation.x = Math.sin(bt * 11.0) * 0.28;
        a.root.rotation.y = a.yaw + Math.sin(bt * 5.5) * 0.45;
      }
    }
    if (a.fireworkT > 0) a.fireworkT = Math.max(0, a.fireworkT - dt);
    if (a.stickT > 0) a.stickT = Math.max(0, a.stickT - dt);
    if (a.deer && a.deer.popcorn) {
      const nibK = a.nibbleT > 0 ? Math.sin((1 - a.nibbleT / POP_NIBBLE_DUR) * Math.PI) : 0;
      a.deer.popcorn.rotation.z = -a.deer.arms.R.rotation.z * 0.85;
      a.deer.popcorn.rotation.x = 0.08 - a.deer.arms.R.rotation.x * 0.72 + nibK * 0.22;
    }
    if (a.deer && a.deer.cakeSlice && a.deer.cakeSlice.visible) {
      const cakeK = a.nibbleT > 0 ? Math.sin((1 - a.nibbleT / POP_NIBBLE_DUR) * Math.PI) : 0;
      const cakeArm = a.deer.cakeSlice.userData.side === 'L' ? a.deer.arms.L : a.deer.arms.R;
      a.deer.cakeSlice.rotation.z = -cakeArm.rotation.z * 0.85;
      a.deer.cakeSlice.rotation.x = 0.08 - cakeArm.rotation.x * 0.72 + cakeK * 0.26;
    }
    if (a.nibbleT > 0) a.nibbleT = Math.max(0, a.nibbleT - dt);
    if (a.nibbleT <= 0 && a.cakeNibble) {
      a.cakeNibble = false;
      try { if (a.deer) setPetCakeSlice(a.deer, false); } catch (e) {}
    }
  });
}

/* ------------------------------------------------------------------ 오너먼트 스포트라이트 */
/* 방금 단 오너먼트(또는 목록에서 고른 메모)가 트리 어디에 달렸는지 카메라로 비춰 준다 */
const goldTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.28, 'rgba(255,238,190,.8)');
  gr.addColorStop(1, 'rgba(255,214,130,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  g.strokeStyle = 'rgba(255,250,228,.92)';
  g.lineWidth = 2.6;
  g.beginPath();
  g.moveTo(32, 5); g.lineTo(32, 59); g.moveTo(5, 32); g.lineTo(59, 32);
  g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

const goldFx = [];
function spawnGoldFx(pos, n = 14) {
  for (let i = 0; i < n; i++) {
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({
      map: goldTex, color: i % 3 === 0 ? 0xfff3cf : 0xffd479,
      transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    spr.position.set(
      pos.x + (Math.random() - 0.5) * 0.5,
      pos.y + (Math.random() - 0.5) * 0.5,
      pos.z + (Math.random() - 0.5) * 0.5
    );
    const a = Math.random() * Math.PI * 2;
    const sp = 0.8 + Math.random() * 1.7;
    const s0 = 0.2 + Math.random() * 0.26;
    spr.scale.set(s0, s0, 1);
    scene.add(spr);
    goldFx.push({
      spr, t: 0, s0, spin: (Math.random() - 0.5) * 6,
      vel: new THREE.Vector3(Math.cos(a) * sp, 0.5 + Math.random() * 1.7, Math.sin(a) * sp),
      life: 0.9 + Math.random() * 0.7,
    });
  }
  // 가운데 금빛 플래시
  const flash = new THREE.Sprite(new THREE.SpriteMaterial({
    map: goldTex, color: 0xfff0c6, transparent: true, opacity: 0.9,
    blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  flash.position.copy(pos);
  flash.scale.set(0.6, 0.6, 1);
  scene.add(flash);
  goldFx.push({ spr: flash, t: 0, life: 0.5, s0: 0.6, s1: 3.6, spin: 0, flash: true, vel: new THREE.Vector3(0, 0.2, 0) });
}

/* 황금 눈덩이 궤적용 — 플래시 없이 작은 반짝이 하나만 남긴다
   2026-12-23 pm6 — 썰매 비행 중 0.1초마다 새 Sprite + SpriteMaterial 을 만들던 것을 풀(pool)로 바꿔
   재사용한다 (한 번 비행에 250의 머티리얼 생성·GC 가 멈춤). */
const _goldTrailPool = [];
function spawnGoldTrail(pos) {
  let spr = _goldTrailPool.pop();
  if (!spr) {
    spr = new THREE.Sprite(new THREE.SpriteMaterial({
      map: goldTex, color: 0xffe9a8,
      transparent: true, opacity: 0.95, blending: THREE.AdditiveBlending, depthWrite: false,
    }));
  } else {
    spr.material.color.setHex(Math.random() < 0.5 ? 0xffe9a8 : 0xffcf5e);
    spr.material.opacity = 0.95;
    spr.material.rotation = 0;
  }
  const s0 = 0.14 + Math.random() * 0.1;
  spr.position.set(pos.x, pos.y, pos.z);
  spr.scale.set(s0, s0, 1);
  if (!spr.parent) scene.add(spr);
  goldFx.push({
    spr, t: 0, s0, spin: (Math.random() - 0.5) * 5, pooled: true,
    vel: new THREE.Vector3((Math.random() - 0.5) * 0.5, 0.25 + Math.random() * 0.3, (Math.random() - 0.5) * 0.5),
    life: 0.4 + Math.random() * 0.25,
  });
}

function updateGoldFx(dt) {
  for (let i = goldFx.length - 1; i >= 0; i--) {
    const f = goldFx[i];
    f.t += dt;
    const k = f.t / f.life;
    f.spr.position.addScaledVector(f.vel, dt);
    f.vel.multiplyScalar(Math.exp(-1.6 * dt));
    f.spr.material.rotation += f.spin * dt;
    if (f.flash) {
      const s = f.s0 + (f.s1 - f.s0) * Math.min(1, k * 1.35);
      f.spr.scale.set(s, s, 1);
      f.spr.material.opacity = Math.max(0, 0.9 * (1 - k));
    } else {
      const s = f.s0 * (1 - k * 0.55);
      f.spr.scale.set(s, s, 1);
      f.spr.material.opacity = Math.max(0, Math.sin(Math.min(1, k * 1.08) * Math.PI) * 0.95);
    }
    if (k >= 1) {
      scene.remove(f.spr);
      if (f.pooled && _goldTrailPool.length < 28) _goldTrailPool.push(f.spr);
      else f.spr.material.dispose();
      goldFx.splice(i, 1);
    }
  }
}

/* 하트 파티클 — 마시멜로 냠냠 */
const heartTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  g.translate(32, 34);
  g.fillStyle = '#ffffff';
  g.beginPath();
  g.moveTo(0, 19);
  g.bezierCurveTo(-27, 1, -23, -24, -9, -24);
  g.bezierCurveTo(-3.5, -24, 0, -17, 0, -12);
  g.bezierCurveTo(0, -17, 3.5, -24, 9, -24);
  g.bezierCurveTo(23, -24, 27, 1, 0, 19);
  g.closePath();
  g.fill();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

function spawnHearts(pos, n = 10) {
  for (let i = 0; i < n; i++) {
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({
      map: heartTex,
      color: i % 3 === 0 ? 0xffd7e6 : i % 3 === 1 ? 0xff9ec4 : 0xfff0d2,
      transparent: true, opacity: 0, depthWrite: false,
    }));
    spr.position.set(
      pos.x + (Math.random() - 0.5) * 0.42,
      pos.y + (Math.random() - 0.5) * 0.3,
      pos.z + (Math.random() - 0.5) * 0.42
    );
    const a = Math.random() * Math.PI * 2;
    const sp = 0.5 + Math.random() * 1.1;
    const s0 = 0.16 + Math.random() * 0.14;
    spr.scale.set(s0, s0, 1);
    scene.add(spr);
    goldFx.push({
      spr, t: 0, s0, spin: (Math.random() - 0.5) * 4,
      vel: new THREE.Vector3(Math.cos(a) * sp, 1.1 + Math.random() * 1.5, Math.sin(a) * sp),
      life: 1.0 + Math.random() * 0.7,
    });
  }
}

const focus = {
  active: false, t: 0, w: 0,
  inT: 0.55, hold: 1.0, outT: 0.75, total: 2.3,
  cam: new THREE.Vector3(), look: new THREE.Vector3(), rec: null,
};

function ornamentWorldPos(rec) {
  return new THREE.Vector3(rec.slotX, rec.slotY, rec.slotZ).add(rec.treePos || world.tree.pos);
}

/**
 * 오너먼트 쪽으로 카메라를 비추고 금빛으로 강조한다.
 * opts = { hold, inT, outT, delay, lift, rings, sparks }
 */
function focusOrnament(rec, opts = {}) {
  if (!rec) return null;
  const p = ornamentWorldPos(rec);
  const out = new THREE.Vector3(rec.slotX, 0, rec.slotZ);
  if (out.lengthSq() < 1e-4) out.set(0, 0, 1);
  out.normalize();
  const dist = clamp(9.5 + rec.slotY * 0.16, 9.5, 11.5);
  const cam = p.clone().addScaledVector(out, dist);
  cam.y = p.y + 1.4;
  /* 카메라가 트리 원뿔 안으로 파고들지 않게 — 트리 중심에서 충분히 바깥 */
  const ax = cam.x - world.tree.pos.x;
  const az = cam.z - world.tree.pos.z;
  const hr = Math.hypot(ax, az);
  const minOut = 10.5;
  if (hr < minOut) {
    const k = minOut / (hr || 1);
    cam.x = world.tree.pos.x + ax * k;
    cam.z = world.tree.pos.z + az * k;
  }
  const gy = (state.inCabin ? world.roomOriginY : groundHeight(cam.x, cam.z)) + 1.1;
  if (cam.y < gy) cam.y = gy;

  focus.active = true;
  focus.t = 0;
  focus.inT = opts.inT != null ? opts.inT : 0.55;
  focus.hold = opts.hold != null ? opts.hold : 1.0;
  focus.outT = opts.outT != null ? opts.outT : 0.75;
  focus.total = focus.inT + focus.hold + focus.outT;
  focus.cam.copy(cam);
  focus.look.copy(p);
  if (opts.lift) focus.look.y -= opts.lift;
  focus.rec = rec;

  const delay = opts.delay || 0;
  world.highlightOrnament(rec.data.id, {
    dur: focus.total + 0.4, delay, rings: opts.rings, sparks: opts.sparks,
  });
  spawnGoldFx(ornamentWorldPos(rec), opts.lift ? 10 : 16);
  playOrnChime();
  return rec;
}

function cancelFocus() {
  if (!focus.active) return;
  focus.active = false;
  focus.rec = null;
}

function updateFocus(dt) {
  if (!focus.active) {
    if (focus.w > 0) focus.w = Math.max(0, focus.w - dt * 3.6);
    return;
  }
  focus.t += dt;
  const t = focus.t;
  let w;
  if (t < focus.inT) w = t / focus.inT;
  else if (t < focus.inT + focus.hold) w = 1;
  else w = 1 - (t - focus.inT - focus.hold) / focus.outT;
  w = clamp(w, 0, 1);
  focus.w = w * w * (3 - 2 * w);
  if (t >= focus.total) { focus.active = false; focus.rec = null; }
}

/* --------------------------------------------------- 투표판 시야 가림 방지
   광장 뒤편 (18, 52)의 투표판은 폭 11.8m·높이 5.8m로 크다. 스툴에 앉아
   카메라를 판 쪽으로 돌리고 줌아웃하면 판이 카메라와 캐릭터 사이에 끼어
   갈색 나무판 뒷면이 화면을 덮는다. 두 겹으로 막는다.
   ① 카메라가 판 뒤로 넘어가려 하면 판 앞쪽에서 멈춘다 (카메라 클리핑 방지)
   ② 그래도 카메라→캐릭터 시야선이 판을 지나면 그때만 판을 숨긴다
   판의 위치·회전·크기는 world.js가 넘겨 준 world.voteBoard.obb를 그대로 쓴다. */
const _vbCamL = new THREE.Vector3();
const _vbTgtL = new THREE.Vector3();
const _vbSegL = new THREE.Vector3();
const _vbHit = { t0: 0, t1: 0 };
let voteBoardHideT = 0;
let voteBoardClamped = false;   // 이번 프레임에 카메라를 판 앞까지 당겼는가

/* 월드 좌표 → 판 로컬 좌표 (판의 yaw를 되돌린다) */
function voteBoardLocal(p, b, out) {
  const dx = p.x - b.cx, dz = p.z - b.cz;
  const c = Math.cos(b.yaw), s = Math.sin(b.yaw);
  out.set(dx * c - dz * s, p.y - b.cy, dx * s + dz * c);
  return out;
}

/* 판 로컬 좌표에서 선분(o → o+d)이 판 상자(±hx·±hy·±hz)를 지나는지 (slab 판정).
   지나면 true와 함께 _vbHit.t0(들어간 지점)·t1(나온 지점)을 남긴다. */
function voteBoardSegBox(o, d, b) {
  let t0 = 0, t1 = 1;
  for (let i = 0; i < 3; i++) {
    const oo = i === 0 ? o.x : i === 1 ? o.y : o.z;
    const dd = i === 0 ? d.x : i === 1 ? d.y : d.z;
    const hh = i === 0 ? b.hx : i === 1 ? b.hy : b.hz;
    if (Math.abs(dd) < 1e-6) {
      if (Math.abs(oo) > hh) return false;
      continue;
    }
    let ta = (-hh - oo) / dd, tb = (hh - oo) / dd;
    if (ta > tb) { const sw = ta; ta = tb; tb = sw; }
    if (ta > t0) t0 = ta;
    if (tb < t1) t1 = tb;
    if (t0 > t1) return false;
  }
  _vbHit.t0 = t0; _vbHit.t1 = t1;
  return true;
}

/* ① 카메라가 판 '두께'를 파고들 때만 아주 조금 밀어낸다.
   2026-12-10 윤승 님 제보 — 판 앞에서 시선만 왔다 갔다 해도 당겨져 줌이 튀었다.
   · 판 뒤로 멀찍이 돌아간 경우는 카메라를 잡아끌지 않는다 (②의 판 숨김에 맡긴다)
   · 캐릭터가 판 앞 0.8m 밖에 서 있을 때만 (판에 바싹 붙어 투표할 땐 그대로)
   · 조건이 잠깐 풀려도 0.28초 유지하고, 보정량은 0~1 가중치로 서서히 올렸다 내린다 */
let voteBoardClampW = 0;        // 보정 강도 0~1
let voteBoardClampS = 0;        // 마지막으로 계산한 당김 비율
let voteBoardClampHold = 0;     // 조건이 풀린 뒤 유지 시간(초)
function clampCameraOffVoteBoard(pos, dt = 0.016) {
  voteBoardClamped = false;
  const vb = world.voteBoard;
  const b = vb && vb.obb;
  if (!b || state.intro) { voteBoardClampW = 0; voteBoardClampHold = 0; return pos; }
  voteBoardLocal(pos, b, _vbCamL);
  voteBoardLocal(view.target, b, _vbTgtL);
  let s = -1;
  /* 카메라가 판 '두께'를 파고들었을 때만 살짝 밀어낸다.
     판 뒤로 멀찍이 돌아간 경우는 카메라를 잡아끌지 않고 판을 잠깐 숨긴다
     (잡아끌면 캐릭터 바로 앞까지 확 당겨져 줌이 튄다 — 2026-12-10 수정). */
  if (_vbCamL.z < b.hz + 0.05 && _vbCamL.z > -0.75 && _vbTgtL.z > b.hz + 0.8) {
    _vbSegL.subVectors(_vbTgtL, _vbCamL);
    if (voteBoardSegBox(_vbCamL, _vbSegL, b) && _vbHit.t0 > 1e-3) {
      const wantZ = b.hz + 0.25;               // 판 앞면 바로 앞
      const k = (wantZ - _vbCamL.z) / _vbSegL.z;
      if (k > 0 && k < 1) s = k;
    }
  }
  if (s >= 0) {
    voteBoardClampS = s;
    voteBoardClampHold = 0.28;
  } else if (voteBoardClampHold > 0) {
    voteBoardClampHold = Math.max(0, voteBoardClampHold - dt);
    s = voteBoardClampS;
  }
  const rate = s >= 0 ? 10 : 5.5;                       // 풀릴 때는 조금 더 천천히
  voteBoardClampW += ((s >= 0 ? 1 : 0) - voteBoardClampW) * (1 - Math.exp(-Math.max(0.001, dt) * rate));
  if (voteBoardClampW < 0.02) { voteBoardClampW = 0; return pos; }
  voteBoardClamped = voteBoardClampW > 0.5;
  return pos.lerp(view.target, voteBoardClampS * voteBoardClampW);
}

/* ② 카메라→캐릭터 시야선이 판을 지나면 그 프레임만 판을 숨긴다.
   다시 보일 때는 0.25초 늦춰 깜빡임을 막는다. */
function updateVoteBoardCover(dt) {
  const vb = world.voteBoard;
  const b = vb && vb.obb;
  if (!b) return;
  if (state.intro) {
    if (!vb.visible) vb.visible = true;
    voteBoardHideT = 0;
    return;
  }
  voteBoardLocal(camera.position, b, _vbCamL);
  voteBoardLocal(view.target, b, _vbTgtL);
  _vbSegL.subVectors(_vbTgtL, _vbCamL);
  /* 카메라를 판 앞까지 당긴 프레임도 판을 숨긴다 — 판 끝에 카메라가 붙어
     판 모서리가 화면 한쪽을 채우는 것을 막는다. */
  if (voteBoardClamped || voteBoardSegBox(_vbCamL, _vbSegL, b)) {
    if (vb.visible) vb.visible = false;
    voteBoardHideT = 0.25;
  } else if (voteBoardHideT > 0) {
    voteBoardHideT = Math.max(0, voteBoardHideT - dt);
  } else if (!vb.visible) {
    vb.visible = true;
  }
}

/* ------------------------------------------------------------------ 카메라 */
const lookTmp = new THREE.Vector3();
const _camTargetPos = new THREE.Vector3();
const _camDesired = new THREE.Vector3();

function updateCamera(dt) {
  updateFocus(dt);
  if (manualCamT > 0) manualCamT = Math.max(0, manualCamT - dt);

  /* 마시멜로를 구울 때는 옆에서 — 손에 든 꼬치와 모닥불이 함께 보이게 */
  if ((roast.active || eat.active) && !state.intro && manualCamT <= 0) {
    /* 얼굴과 손에 든 꼬치가 보이도록 캐릭터 앞 3/4 옆에서 */
    const a1 = player.yaw + 1.3;
    const a2 = player.yaw - 1.3;
    const goal = Math.abs(angDiff(view.yaw, a1)) <= Math.abs(angDiff(view.yaw, a2)) ? a1 : a2;
    view.yaw = angleLerp(view.yaw, goal, 1 - Math.exp(-2.2 * dt));
    view.pitch = lerp(view.pitch, 0.14, 1 - Math.exp(-2.2 * dt));
    view.dist = lerp(view.dist, 5.6, 1 - Math.exp(-2.2 * dt));
  }

  const isMobilePortraitCam = (window.innerWidth / Math.max(1, window.innerHeight)) < 0.72;
  const inConcertZone = !!(CONC.applied && world.concertHallPos && dist2(player.pos, world.concertHallPos) < 28);
  const inCakeZone = !!(!state.inCabin && world.birthdayCakeOn && world.birthdayCakePos && dist2(player.pos, world.birthdayCakePos) < 28 && (player.pos.y || 0) < 2.0);
  const targetPos = _camTargetPos;
  if (state.intro) {
    targetPos.set(0, 5.0, -4);
  } else if (roast.active || eat.active) {
    targetPos.copy(player.pos).lerp(nearestFirePos(), 0.34);
    targetPos.y += 1.0;
  } else if (state.inCabin && (state.roomPose === 'tvsofa' || state.roomPose === 'nsofa')) {
    /* 2026-12-23 pm5 포토존 프레임 — 벽 세로형 TV(위) + 소파(아래) + 앉은 캐릭터가 한 화면에 들어오도록
       시선을 벽 TV 아래~소파 위 중간 높이에 고정한다 (사용자가 드래그하면 view.yaw/pitch 가 자유롭게 돈다). */
    const py = world.roomOriginY + (isMobilePortraitCam ? 4.9 : 4.4);
    if (state.roomPose === 'tvsofa') targetPos.set(0.2, py, 19.0);
    else targetPos.set(0.0, py, -17.7);
  } else if (state.outSofa != null) {
    targetPos.copy(player.pos);
    targetPos.y += isMobilePortraitCam ? 2.7 : 3.1;
  } else {
    targetPos.copy(player.pos);
    targetPos.y += inCakeZone ? (isMobilePortraitCam ? 5.2 : 4.2) : ((CONC.inHall || inConcertZone) ? (isMobilePortraitCam ? 2.65 : 2.35) : 1.15);
  }

  if (state.intro) {
    view.target.lerp(targetPos, 1 - Math.exp(-2.2 * dt));
    view.yaw += dt * 0.06;
    view.pitch = lerp(view.pitch, 0.26, 1 - Math.exp(-2 * dt));
    view.dist = lerp(view.dist, 27, 1 - Math.exp(-2 * dt));
  } else if (!state.riding) {
    view.target.lerp(targetPos, 1 - Math.exp(-9 * dt));
  } else {
    view.target.lerp(targetPos, 1 - Math.exp(-10 * dt));
  }

  /* 2026-12-14 윤승 님 — camPitch/skyLift 로 나누던 실험은 원래 구도와 달라 어색하다는 피드백(#105997)으로
     완전히 되돌린다. 원래대로 view.pitch 하나로 카메라 위치·시선을 함께 움직인다. */
  const cp = Math.cos(view.pitch);
  const desired = _camDesired.set(
    view.target.x + Math.sin(view.yaw) * cp * view.dist,
    view.target.y + Math.sin(view.pitch) * view.dist,
    view.target.z + Math.cos(view.yaw) * cp * view.dist
  );

  if (state.inCabin) {
    /* 단면 벽이라 바깥 시점에서도 투명하므로 카메라 거리를 유지한다 */
    desired.x = clamp(desired.x, -38.0, 38.0);
    desired.z = clamp(desired.z, -32.0, 32.0);
    desired.y = clamp(desired.y, world.roomOriginY + 1.0, world.roomOriginY + 10.5);
  } else {
    const gy = groundHeight(desired.x, desired.z) + 0.7;
    if (desired.y < gy) desired.y = gy;
  }
  /* 판 뒤로 넘어가 가리는 위치라면 판 앞까지 당긴다 */
  clampCameraOffVoteBoard(desired, dt);

  const k = state.started ? 1 - Math.exp(-6.5 * dt) : 1 - Math.exp(-2.4 * dt);
  camera.position.lerp(desired, k);
  camera.lookAt(view.target);

  // 오너먼트 스포트라이트 — 이번 프레임에만 카메라를 겹쳐 비춘다
  if (focus.w > 0.003) {
    camera.position.lerp(focus.cam, focus.w);
    lookTmp.copy(view.target).lerp(focus.look, focus.w);
    camera.lookAt(lookTmp);
  }
  /* 최종 카메라 위치 기준으로 판이 시야를 가리는지 판정 */
  updateVoteBoardCover(dt);
}

function snapCamera() {
  const cp = Math.cos(view.pitch);
  camera.position.set(
    view.target.x + Math.sin(view.yaw) * cp * view.dist,
    view.target.y + Math.sin(view.pitch) * view.dist,
    view.target.z + Math.cos(view.yaw) * cp * view.dist
  );
  clampCameraOffVoteBoard(camera.position, 1);
  camera.lookAt(view.target);
}

/* ------------------------------------------------------------------ 리사이즈 */
/* 2026-12-23 pm6 — 썰매 비행(동승) 중에는 렌더 해상도를 1.0 으로 낮춘다 (아래 updateFlightPerf 참고).
   변수는 onResize 보다 먼저 선언해야 TDZ 없이 onResize() 초기 호출에서 쓸 수 있다. */
let flightDprLow = false;
function applyRendererPixelRatio() {
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, flightDprLow ? 1.0 : 1.35));
}
function onResize() {
  const w = window.innerWidth, h = window.innerHeight;
  camera.aspect = w / h;
  camera.fov = w / h < 0.72 ? 60 : 52;
  camera.updateProjectionMatrix();
  /* 오너먼트 후광 점 크기를 fov 에 맞춘다(점 스프라이트는 fov 보정이 필요) */
  if (world && world.setOrnHaloFov) world.setOrnHaloFov(camera.fov);
  renderer.setSize(w, h);
  applyRendererPixelRatio();
  document.documentElement.toggleAttribute('data-wide', w >= 760);
}
window.addEventListener('resize', onResize);
window.addEventListener('orientationchange', () => { setTimeout(onResize, 220); setTimeout(onResize, 460); });
onResize();

/* ------------------------------------------------------------------ 시작 */
function startTree() {
  if (state.started) return;
  state.started = true;
  state.intro = false;
  setTimeout(() => {
    showUpdateNotice();
  }, 500);
  window.__wcPendingEnter = false;
  /* 2026-12-21 — 인트로 화면(?intro=1)을 거쳐 입장하면 모듈 시작 시점의 applyPopcorn 은
     아직 state.intro=true 라 버튼을 숨겨 둔 채 지나간다. 입장 직후 🍿 팝콘 먹기 버튼을 다시 채운다. */
  setTimeout(() => { try { paintConcertBtn(); applyPopcorn(POP.applied); } catch (e) {} }, 0);
  const n = (introNick && introNick.value ? introNick.value : '').trim().replace(/\s+/g, ' ').slice(0, 12);
  if (anonLocked) {
    if (!BDAY.anonNick) BDAY.anonNick = pickAnonNick();
    myNick = BDAY.anonNick;
    if (!BDAY.styleSaved) BDAY.styleSaved = normalizeStyle(introStyle);
    myStyleState = { ...ANON_MOUSE_STYLE };
    applyMyStyle({ skipSave: true });
    try { localStorage.setItem('wt_joined', '1'); } catch (e) {}
  } else {
    if (n) myNick = n;
    myStyleState = normalizeStyle(introStyle);
    applyMyStyle();
    try {
      localStorage.setItem('wt_nick', myNick);
      localStorage.setItem('wt_joined', '1');
    } catch (e) {}
  }
  introEl.classList.add('hide');
  hud.classList.add('on');
  onResize();
  view.yaw = 0;
  view.pitch = 0.24;
  view.dist = (window.innerWidth / Math.max(1, window.innerHeight) < 0.72) ? 16.5 : 13.0;
  view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));
  snapCamera();
  try {
    /* 2026-12-23 pm6 — 입장 클릭(첫 제스처) 안에서 야외 오디오를 바로 깨운다:
       콘서트 모드면 무대 LED 소리를 켜고(아니면 BGM), setMusic 은 양보 상태만 잡는다. */
    unlockStageAudioOnGesture();
    setMusic(true, true);
  } catch (_) {}
  setTimeout(() => hintEl.classList.add('show'), 700);
  setTimeout(() => hintEl.classList.remove('show'), 11000);
  setTimeout(() => toast('가운데 트리를 눌러 오너먼트를 달아 보세요 🎄', 3200), 1500);
  setTimeout(() => toast('눈밭의 ❄️ 를 밟아 모으면 눈사람을 만들 수 있어요 ⛄', 3400), 5200);
  rtConnect();
  pushVisitRemote();   // 한 세션에 한 번만 — 광장 입장 기록
  setTimeout(() => { try { loadCakeCandlesRemote(); } catch (e) {} }, 0);   // 오늘 켜 둔 촛불 수 서버에서 (모듈 평가 뒤 실행)
  if (GIFT_EVENT) setTimeout(() => setupGiftRound(), 900);   // 정각 선물찾기 (관리자 테스트 모드)
}
window.__wcEnter = startTree;
if (window.__wcPendingEnter) startTree();

/* ------------------------------------------------------------------ 눈오리 땅따먹기 (1:1 / 2:2 / 혼자 봇전) */
const DK_LS_KEY = 'haneum_duckwar_records_v1';
let dkRecords = [];
let dkLobby = null;
const dkActiveArenas = { 1: 0 };
/* 경기장은 1번(오른쪽 앞 설원) 하나만 쓴다 */
function pickFreeDuckArena() {
  return 1;
}
const dk = {
  active: false, matchId: null, mode: '1:1', myTeam: 'pink', teams: {}, names: {},
  isHost: false, isBot: false, endsAt: 0, lastSec: -1, botTick: 0,
};

/* ------------------------------------------------------------------ 루프 */
stopAt(5);
const clock = new THREE.Clock();
let elapsed = 0;
let uiTick = 0;
window.__wcLoopErr = null;   // 프레임 루프에서 던진 에러 기록용 (없으면 null)


renderer.setAnimationLoop(() => {
  try {
  const dt = Math.min(0.05, clock.getDelta());
  if (MAX_FRAMES && ++frameCount > MAX_FRAMES) return;
  elapsed += dt;

  updatePlayer(dt, elapsed);
  updateSkate(dt, elapsed);
  updateRide(dt);
  updateRudRide(dt, elapsed);
  updateSledFlights(dt);
  updateFlightPerf();          // 2026-12-23 pm6 — 썰매 비행 중 오너먼트 LOD·해상도 절감
  updateRoast(dt);
  updateEat(dt);
  updateWave(dt);
  updateBubbles(dt);
  updateDance(dt);
  updateDanceNotes(dt);
  updateFireworks(dt);
  updateBdayGifts(dt);
  updateCakeEat(dt);
  watchBarTick(dt);
  updateSnowballs(dt);
  if (sf.active) {
    const remMs = sf.endsAt - Date.now();
    const sec = Math.max(0, Math.ceil(remMs / 1000));
    if (sec !== sf.lastSec) { sf.lastSec = sec; paintSfHud(); }
    if (sf.oppId === '__bot__') {
      sf.botTick += dt;
      if (sf.botTick > 5.2) {
        sf.botTick = 0;
        if (Math.random() < 0.55) { sf.oppScore += 1; paintSfHud(); }
      }
    }
    if (remMs <= 0) finishSnowfight();
  }
if (dk.active) {
    const remMs = Math.max(0, dk.endsAt - Date.now());
    const sec = Math.ceil(remMs / 1000);
    if (sec !== dk.lastSec) { dk.lastSec = sec; paintDkHud(); }
    if (dk.isBot && (!dk.prepUntil || Date.now() >= dk.prepUntil)) {
      dk.botTick += dt;
      if (dk.botTick > 1.35) {
        dk.botTick = 0;
        const oppTeam = dk.myTeam === 'pink' ? 'sky' : 'pink';
        const base = world.duckArenaPos || { x: 34, z: 24 };
        const rx = base.x + (Math.random() - 0.5) * 14;
        const rz = base.z + (Math.random() - 0.5) * 14;
        const bid = `bot_${Date.now()}_${Math.random().toString(36).slice(2, 5)}`;
        world.spawnGameDuck(bid, rx, rz, oppTeam, Math.random() * Math.PI * 2, dk.matchId);
        if (Math.random() < 0.35 && world.gameDucks) {
          const mine = world.gameDucks.filter((d) => d.team === dk.myTeam);
          if (mine.length) world.removeGameDuck(mine[Math.floor(Math.random() * mine.length)].id);
        }
        paintDkHud();
      }
    }
    if (remMs <= 0) finishDuckWar();
  }
  updateFlakes(dt);
  updateParticles(dt);
  updateGoldFx(dt);
  updatePopFly(dt);
  updateOthers(dt, elapsed);
  updateNpc(dt, elapsed);
  concertTick(dt, elapsed);
  updateContextUI();
  updateCamera(dt);
  /* 2026-12-23 pm4 — 오두막 입장 검정 시야 수정:
     남쪽(문 쪽) 벽 세로형 TV 는 벽처럼 실내 쪽에서만 보이게 한다.
     모바일 세로 화면은 카메라가 남쪽 벽 바깥(z≈22.3)에서 실내를 들여다보는데(벽은 단면이라 뒤에서 투명),
     TV 는 상자(Box)라 뒤통수가 실내를 통째로 가려 화면이 검정으로 덮였다. → 카메라가 화면면(z=19.59) 앞에 있을 때만 표시 */
  if (world.roomTVGroupS) {
    const showS = !!state.inCabin && camera.position.z < 19.45;
    if (world.roomTVGroupS.visible !== showS) world.roomTVGroupS.visible = showS;
  }
  updateSkateFx(dt);
  /* 2026-12-23 pm4 — 오두막 안에서는 야외 소리 전부 끔(세로형 TV 소리만 들리게) */
  cabinAudioIsolationTick();
  /* 2026-12-23 pm4 — 야외에서도 메인 전광판 ↔ 무대 LED 소리가 동시에 나지 않게(한 번에 하나만) */
  enforceSingleAudibleSource();
  tvFrameTick(dt, performance.now());   // 전광판 ◀ ▶ 자리 잡기 + 주변 BGM 처리
  updateGiftBubble();
  world.update(dt, elapsed, player.pos, camera.position);
  if (decoSheet.classList.contains('open')) updatePreview(dt);

  uiTick += dt;
  if (uiTick > 0.3) {
    uiTick = 0;
    btnSnow.classList.toggle('cool', state.throwCooldown > 0.02);
    paintGoldSnowBtn();      // 황금 버프가 끝나면 하늘색으로 돌아온다
  }

  if (!window._myLabelWPos) window._myLabelWPos = new THREE.Vector3();
  const scaleSitLabel = (sp) => {
    if (!sp || !sp.visible || !sp.userData.baseH) return;
    /* 2026-12-17 윤승 님 — 장한음이 루돌프 썰매 뒤 자리에서 비행할 때는 카메라가 멀어
       이름표가 작아지므로, 공연장 앉은 자리 라벨처럼 거리에 맞춰 키워 읽히게 한다 */
    const flyingNpc = !!(npc && sp === npc.label && npcRide.on);
    if (state.outSofa != null || !!window.__concInHall || flyingNpc) {
      sp.getWorldPosition(window._myLabelWPos);
      const ld = camera.position.distanceTo(window._myLabelWPos);
      const k = Math.max(0.22, Math.min(1.5, ld / 9.0));
      sp.scale.set(sp.userData.baseW * k, sp.userData.baseH * k, 1);
    } else {
      sp.scale.set(sp.userData.baseW, sp.userData.baseH, 1);
    }
  };
  scaleSitLabel(myLabel);
  others.forEach((a) => { if (a && a.label) scaleSitLabel(a.label); });
  if (npc && npc.label) scaleSitLabel(npc.label);

  if (world.tiktokBoard && world.tiktokBoard.group) {
    const tb = world.tiktokBoard;
    const grp = tb.group;
    const ny = grp.rotation.y;
    const nx = Math.sin(ny), nz = Math.cos(ny);
    const vx = camera.position.x - tb.pos.x, vz = camera.position.z - tb.pos.z;
    const dist = Math.hypot(vx, vz);
    const dot = vx * nx + vz * nz;
    const fadeBehind = (dot < 0.35 && dist < 17.5);
    if (grp.userData._fadeState !== fadeBehind) {
      grp.userData._fadeState = fadeBehind;
      grp.traverse((o) => {
        if (!o.isMesh || !o.material) return;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (m.userData._origOp == null) {
            m.userData._origOp = m.opacity != null ? m.opacity : 1;
            m.userData._origTr = !!m.transparent;
            m.userData._origDw = m.depthWrite !== false;
          }
          if (fadeBehind) {
            m.transparent = true;
            m.opacity = Math.min(m.userData._origOp, 0.14);
            m.depthWrite = false;
          } else {
            m.transparent = m.userData._origTr;
            m.opacity = m.userData._origOp;
            m.depthWrite = m.userData._origDw;
          }
          m.needsUpdate = true;
        }
      });
    }
  }

  const zc = world.tvNoSnowZone;
  if (zc) {
    const seated = state.outSofa != null;
    const hideCheck = (rec) => {
      if (!rec || !rec.group) return;
      if (!seated || !rec.center) { rec.group.visible = true; return; }
      const dx = rec.center.x - zc.tkx, dz = rec.center.z - zc.tkz;
      const lx = dx * zc.rx + dz * zc.rz;
      const lz = dx * zc.nx + dz * zc.nz;
      const d = Math.hypot(lx, lz);
      const ang = Math.atan2(lx, lz);
      const inViewCorridor = d >= 1.5 && d <= 36.0 && Math.abs(ang - zc.centerAng) <= zc.halfAngle * 1.45;
      rec.group.visible = !inViewCorridor;
    };
    if (world.snowmen) for (const s of world.snowmen) hideCheck(s);
    if (world.ducks) for (const d of world.ducks) hideCheck(d);
  }

  if (!hgModal || !hgModal.classList.contains('on')) renderer.render(scene, camera);
  } catch (loopErr) {
    window.__wcLoopErr = (loopErr && loopErr.stack) || String(loopErr);
    try { renderer.render(scene, camera); } catch {}
  }
});

/* ------ 화면 복귀 / 네트워크 복구: 끊긴 소켓은 바로 다시 잇고, 살아 있으면 존재를 다시 알린다 */
function wakeRealtime() {
  if (rtStopped || !state.started) return;
  if (document.hidden) return;
  const open = !!rtWs && rtWs.readyState === 1;
  if (!open) {
    rtJoined = false;
    rtAttempts = 0;
    clearTimeout(rtRetryTimer);
    try { if (rtWs) rtWs.close(); } catch (e) {}
    rtConnect();
    return;
  }
  if (!rtJoined) return;
  rtTrackPresence();
  rtHelloReply();          // 내가 여기 있다고 한 번 알림
  broadcastPos();
  paintOnline();
}


function resumeAllAudioAfterReturn() {
  if (document.hidden) return;
  if (sfxCtx && sfxCtx.state !== 'running') {
    sfxCtx.resume().catch(() => {});
  }
  if (CONC.applied && world.concertScreen && world.concertScreen.video) {
    const cv = world.concertScreen.video;
    if (cv.paused && !cv.ended) {
      try { cv.play().catch(() => {}); } catch (e) {}
    }
    if (world.concertScreen.videoTex) {
      world.concertScreen.videoTex.needsUpdate = true;
    }
  }
  /* 2026-12-23 pm6 — 이 함수는 포인터·터치·키 이벤트(사용자 제스처)에서도 불린다.
     야외 단일 소스가 무대 LED 로 정해져 있는데 아직 소리가 안 나고 있으면 이 제스처에서 깨운다. */
  if (stageIsDesignatedSource() && !stageScreenSounding()) {
    try { unlockStageAudioOnGesture(); } catch (e) {}
  }
  const nearConcert = !!(CONC.applied && world.concertHallPos && dist2(player.pos, world.concertHallPos) < 28);
  const concertAudioPlaying = !!((CONC.inHall || nearConcert) && world.concertScreen && !world.concertScreen.muted && world.concertScreen.video && !world.concertScreen.video.paused);
  if (CONC.inHall || nearConcert || concertAudioPlaying || tvAudibleNow() || stageScreenSounding() || stageIsDesignatedSource()) {
    if (audio && !audio.paused) {
      try { audio.pause(); } catch (e) {}
    }
    return;
  }
  if (TV_PUBLIC && tv.idx != null && !tv.paused) {
    const el = tvCurEl();
    if (el && el.paused) tvPlayEl({ seek: true });
  }
}

document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    broadcast('bye', {});
  } else {
    clock.getDelta();
    wakeRealtime();
    resumeAllAudioAfterReturn();
  }
});
window.addEventListener('pagehide', () => { broadcast('bye', {}); });
window.addEventListener('beforeunload', () => { broadcast('bye', {}); });
window.addEventListener('pageshow', () => { if (!document.hidden) { wakeRealtime(); resumeAllAudioAfterReturn(); } });
window.addEventListener('focus', () => { if (!document.hidden) resumeAllAudioAfterReturn(); });
window.addEventListener('pointerdown', () => { resumeAllAudioAfterReturn(); }, { passive: true });
window.addEventListener('touchend', () => { resumeAllAudioAfterReturn(); }, { passive: true });
window.addEventListener('keydown', () => { resumeAllAudioAfterReturn(); }, { passive: true });
window.addEventListener('online', wakeRealtime);

/* ------------------------------------------------------------------ 시작 시 데이터 */
let introStyle = { ...myStyle };
let sfxCtx = null;
let sfxOut = null;          // 모든 효과음이 지나가는 마스터 게인 → 컴프레서

const IS_IOS_AUDIO = /iPad|iPhone|iPod/.test(navigator.userAgent || '')
  || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

function makeSfxCtx() {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return null;
  try { return new AC(); } catch (e) { return null; }
}

/* 효과음 연결 지점 — 마스터 버스를 거치게 해 녹화·동시 재생에서도 안 찢어진다 */
function sfxBusOf(ctx) {
  return (ctx && ctx === sfxCtx && sfxOut) ? sfxOut : ctx.destination;
}
/* 2026-12-18 윤승 님 — "게임 사파리에서 화면녹화하면 소리 이상하지 / 지지직소리":
   보내준 iOS 화면 녹화를 재보니 max_volume -0.1 dB 로 0 dB 를 넘는 클리핑이 났다.
   Web Audio 마스터 출력에 리미터(DynamicsCompressor)와 마스터 게인 0.65 을 넣어
   효과음·캐롤·무대 전광판 소리가 겹쳐도 0 dB 를 넘지 않게 한다. */
let sfxLimiterNode = null;
let sfxMasterNode = null;
function buildSfxBus(ctx) {
  const out = ctx.createGain();
  out.gain.value = 0.72;               // 효과음 합산 버스
  const limiter = ctx.createDynamicsCompressor();
  limiter.threshold.value = -8;        // -8 dB 위는 누름
  limiter.knee.value = 6;
  limiter.ratio.value = 14;            // 사실상 리미터
  limiter.attack.value = 0.003;
  limiter.release.value = 0.22;
  const master = ctx.createGain();
  master.gain.value = 0.65;            // 마스터 헤드룸(약 -3.7 dB)
  out.connect(limiter);
  limiter.connect(master);
  master.connect(ctx.destination);
  sfxLimiterNode = limiter;
  sfxMasterNode = master;
  return out;
}
/* 다른 소리원(무대 전광판 GainNode 등)이 같은 리미터로 들어가는 입구 */
function sfxLimitBus(ctx) {
  if (ctx && ctx === sfxCtx && sfxLimiterNode) return sfxLimiterNode;
  return ctx ? ctx.destination : null;
}

function ensureSfx() {
  if (!sfxCtx) {
    sfxCtx = makeSfxCtx();
    if (!sfxCtx) return null;
    sfxOut = buildSfxBus(sfxCtx);
  }
  if (sfxCtx.state !== 'running') sfxCtx.resume().catch(() => {});
  return sfxCtx;
}

function playCharPickSfx(species) {
  try {
    const ctx = ensureSfx();
    if (!ctx) return;
    const now = ctx.currentTime;
    const base = { deer: 587.33, cat: 659.25, dog: 523.25, mouse: 739.99, pig: 622.25 }[species] || 620;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(base, now);
    osc.frequency.exponentialRampToValueAtTime(base * 1.48, now + 0.085);
    g.gain.setValueAtTime(0.001, now);
    g.gain.linearRampToValueAtTime(0.16, now + 0.014);
    g.gain.exponentialRampToValueAtTime(0.0008, now + 0.15);
    osc.connect(g);
    g.connect(sfxBusOf(ctx));
    osc.start(now);
    osc.stop(now + 0.16);
  } catch {}
}

function sfxReady() {
  try {
    return ensureSfx();
  } catch (e) { return null; }
}

let _noiseBuf = null;
function noiseBuffer(ctx) {
  if (_noiseBuf) return _noiseBuf;
  const len = Math.floor(ctx.sampleRate * 0.2);
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const data = buf.getChannelData(0);
  for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;
  _noiseBuf = buf;
  return buf;
}

/* 짧은 노이즈 한 방 — 눈·바람·타격음의 뼈대. 필터 주파수를 위/아래로 쓸어 소리의 결을 만든다 */
function sfxNoiseBurst(ctx, at, opts) {
  const o = opts || {};
  const src = ctx.createBufferSource();
  src.buffer = noiseBuffer(ctx);
  const dur = o.dur || 0.12;
  src.loop = dur > 0.18;
  if (o.rate) src.playbackRate.value = o.rate;
  const f = ctx.createBiquadFilter();
  f.type = o.type || 'bandpass';
  f.frequency.setValueAtTime(Math.max(40, o.freq || 1200), at);
  if (o.endFreq) f.frequency.exponentialRampToValueAtTime(Math.max(40, o.endFreq), at + dur);
  f.Q.value = o.Q == null ? 0.9 : o.Q;
  const g = ctx.createGain();
  const vol = o.gain == null ? 0.1 : o.gain;
  g.gain.setValueAtTime(0.0001, at);
  g.gain.linearRampToValueAtTime(vol, at + (o.attack || 0.006));
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  src.connect(f);
  f.connect(g);
  g.connect(sfxBusOf(ctx));
  src.start(at);
  src.stop(at + dur + 0.03);
  return src;
}

/* 눈밭 발걸음 — 사각사각.
   예전에는 iOS 화면 녹화에서 노이즈 연타가 지지직거려 iOS를 통째로 꺼 뒀는데,
   소리 설정이 켜져 있고 AudioContext 가 사용자 터치로 열린 뒤에는 훨씬 조용하고
   낮은 결의 소리로만(연타 최소 간격 0.14초) 내서 그 문제 없이 들리게 한다 */
let _lastStepAt = -1;
function playStepSfx(k = 1) {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  if (IS_IOS_AUDIO) {
    if (now - _lastStepAt < 0.14) return;
    _lastStepAt = now;
  }
  const src = ctx.createBufferSource();
  src.buffer = noiseBuffer(ctx);
  const bp = ctx.createBiquadFilter();
  bp.type = 'bandpass';
  bp.frequency.value = IS_IOS_AUDIO ? (900 + Math.random() * 700) : (1400 + Math.random() * 1100);
  bp.Q.value = IS_IOS_AUDIO ? 0.7 : 0.85;
  const hp = ctx.createBiquadFilter();
  hp.type = 'highpass';
  hp.frequency.value = IS_IOS_AUDIO ? 480 : 720;
  const g = ctx.createGain();
  const vol = (IS_IOS_AUDIO ? 0.026 : 0.042) * k * (0.8 + Math.random() * 0.4);
  const dur = 0.07 + Math.random() * 0.03;
  g.gain.setValueAtTime(0.0001, now);
  g.gain.linearRampToValueAtTime(vol, now + 0.008);
  g.gain.exponentialRampToValueAtTime(0.0004, now + dur);
  src.connect(bp);
  bp.connect(hp);
  hp.connect(g);
  g.connect(sfxBusOf(ctx));
  src.start(now);
  src.stop(now + dur + 0.03);
}

/* 영롱한 오너먼트 차임 — 도-미-솔-높은도 */

/* 눈덩이 던지기 — 손에서 휙 날아가는 바람 + 피치가 떨어지는 무게감 */
function playThrowSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    /* ① 휙 — 높은 바람이 앞으로 쓸려 나간다 */
    sfxNoiseBurst(ctx, t, { dur: 0.15, freq: 3200, endFreq: 700, Q: 0.75, gain: 0.15, attack: 0.008 });
    /* ② 무게 — 손에서 떠나는 낮은 피치 하강 */
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(660, t);
    osc.frequency.exponentialRampToValueAtTime(180, t + 0.11);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(0.15, t + 0.010);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.12);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t); osc.stop(t + 0.13);
  } catch {}
}

/* 눈덩이가 맞았을 때 — 퍽! 하는 타격감 (사람/눈사람은 더 또렷하게, 바닥은 낮게) */
function playSnowHitSfx(isPerson = false) {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    /* ① 퍽 — 뭉친 눈이 터지는 노이즈 */
    sfxNoiseBurst(ctx, t, {
      dur: isPerson ? 0.10 : 0.09,
      type: 'lowpass', freq: isPerson ? 2000 : 1300, endFreq: isPerson ? 300 : 240,
      Q: 0.8, gain: isPerson ? 0.17 : 0.13, attack: 0.004,
    });
    /* ② 몸통 — 짧게 떨어지는 '둥' */
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = isPerson ? 'triangle' : 'sine';
    osc.frequency.setValueAtTime(isPerson ? 480 : 230, t);
    osc.frequency.exponentialRampToValueAtTime(isPerson ? 150 : 78, t + 0.085);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(isPerson ? 0.15 : 0.11, t + 0.006);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.10);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t); osc.stop(t + 0.11);
    /* ③ 사람이 맞았으면 살짝 튀는 '칙' */
    if (isPerson) sfxNoiseBurst(ctx, t + 0.02, { dur: 0.06, freq: 4200, endFreq: 2600, Q: 2.2, gain: 0.07, attack: 0.003 });
  } catch {}
}

/* 점프 — 가볍고 경쾌한 2단 뿅 + 발밑에서 올라오는 바람 */
function playJumpSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    /* ① 뿅 — 낮은 음에서 위로 두 번 튄다 */
    [[300, 640, 0], [520, 960, 0.052]].forEach(([f0, f1, off], i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = i ? 'triangle' : 'sine';
      osc.frequency.setValueAtTime(f0, t + off);
      osc.frequency.exponentialRampToValueAtTime(f1, t + off + 0.085);
      gain.gain.setValueAtTime(0.0001, t + off);
      gain.gain.linearRampToValueAtTime(i ? 0.10 : 0.17, t + off + 0.010);
      gain.gain.exponentialRampToValueAtTime(0.0006, t + off + 0.13);
      osc.connect(gain); gain.connect(sfxBusOf(ctx));
      osc.start(t + off); osc.stop(t + off + 0.15);
    });
    /* ② 휙 — 발밑 눈이 밀리며 올라가는 바람 */
    sfxNoiseBurst(ctx, t + 0.01, { dur: 0.18, freq: 900, endFreq: 3200, Q: 0.7, gain: 0.09, attack: 0.03 });
  } catch {}
}

/* 착지 — 눈을 밟으며 톡, 충격이 셀수록 조금 더 묵직하게 */
function playLandSfx(k = 1) {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    const s = clamp(k, 0.4, 1.2);
    /* ① 톡 — 눈이 눌리는 짧은 노이즈 */
    sfxNoiseBurst(ctx, t, { dur: 0.11, type: 'lowpass', freq: 1500, endFreq: 420, Q: 0.7, gain: 0.12 * s, attack: 0.004 });
    /* ② 둥 — 몸이 내려앉는 낮은 소리 */
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(160, t);
    osc.frequency.exponentialRampToValueAtTime(70, t + 0.10);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(0.13 * s, t + 0.006);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.12);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t); osc.stop(t + 0.13);
  } catch {}
}

/* 오두막 문 — 삐걱 + 쿵 (열 때는 살짝 높게, 닫을 때는 낮게) */
function playDoorSfx(closing = false) {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    const base = closing ? 0.86 : 1;
    /* ① 삐걱 — 목재가 돌아가는 좁은 밴드 노이즈 */
    sfxNoiseBurst(ctx, t, {
      dur: 0.19, freq: 760 * base, endFreq: 1180 * base, Q: 3.4, gain: 0.085, attack: 0.02,
    });
    /* ② 쿵 — 문이 걸리는 낮은 두드림 */
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(190 * base, t + 0.12);
    osc.frequency.exponentialRampToValueAtTime(96 * base, t + 0.22);
    gain.gain.setValueAtTime(0.0001, t + 0.12);
    gain.gain.linearRampToValueAtTime(0.13, t + 0.128);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.24);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t + 0.12); osc.stop(t + 0.25);
    sfxNoiseBurst(ctx, t + 0.12, { dur: 0.07, type: 'lowpass', freq: 900, endFreq: 300, Q: 0.7, gain: 0.07, attack: 0.004 });
  } catch {}
}

/* 앉기·일어서기 — 옷자락과 목재가 살짝 사각 (소파·침대는 더 부드럽게) */
function playSitSfx(soft = false) {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    sfxNoiseBurst(ctx, t, {
      dur: soft ? 0.22 : 0.14,
      freq: soft ? 620 : 900, endFreq: soft ? 300 : 520, Q: 1.6,
      gain: soft ? 0.075 : 0.095, attack: soft ? 0.03 : 0.012,
    });
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(soft ? 132 : 180, t + 0.02);
    osc.frequency.exponentialRampToValueAtTime(soft ? 86 : 108, t + 0.16);
    gain.gain.setValueAtTime(0.0001, t + 0.02);
    gain.gain.linearRampToValueAtTime(soft ? 0.07 : 0.09, t + 0.03);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.18);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t + 0.02); osc.stop(t + 0.19);
  } catch {}
}

/* 마시멜로 꼬치를 불 앞에 대는 순간 — 지글, 하고 불이 확 붙는 소리 */
function playRoastStartSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    sfxNoiseBurst(ctx, t, { dur: 0.32, type: 'lowpass', freq: 360, endFreq: 1500, Q: 0.9, gain: 0.11, attack: 0.06 });
    [0, 0.09, 0.21].forEach((off, i) => {
      sfxNoiseBurst(ctx, t + off, { dur: 0.045, freq: 2600 + Math.random() * 900, Q: 2.6, gain: 0.05 - i * 0.008, attack: 0.003 });
    });
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(300, t);
    osc.frequency.exponentialRampToValueAtTime(520, t + 0.16);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(0.06, t + 0.04);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.2);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t); osc.stop(t + 0.21);
  } catch {}
}

/* 오두막 액자 사진이 바뀔 때 — 찰칵 */
function playPhotoSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    sfxNoiseBurst(ctx, t, { dur: 0.05, freq: 3400, endFreq: 1800, Q: 2.0, gain: 0.1, attack: 0.002 });
    sfxNoiseBurst(ctx, t + 0.055, { dur: 0.06, freq: 1400, endFreq: 700, Q: 1.2, gain: 0.075, attack: 0.003 });
  } catch {}
}

function playFlySfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    [523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(freq, t + i * 0.055);
      gain.gain.setValueAtTime(0.0001, t + i * 0.055);
      gain.gain.linearRampToValueAtTime(0.12, t + i * 0.055 + 0.01);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + i * 0.055 + 0.18);
      osc.connect(gain); gain.connect(sfxBusOf(ctx));
      osc.start(t + i * 0.055); osc.stop(t + i * 0.055 + 0.20);
    });
  } catch {}
}

function playSleighBellSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    [0, 0.09].forEach((d, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(idx ? 1760 : 1318.5, t + d);
      gain.gain.setValueAtTime(0.0001, t + d);
      gain.gain.linearRampToValueAtTime(0.115, t + d + 0.008);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + d + 0.16);
      osc.connect(gain); gain.connect(sfxBusOf(ctx));
      osc.start(t + d); osc.stop(t + d + 0.18);
    });
  } catch {}
}

/* ---------------------------------------------------------- 🦌 루돌프 썰매 비행 캐롤·징글벨 (2026-12-18)
   윤승 님 — "썰매타고 날때 캐롤효과음도"
   · 루돌프를 타고 하늘 한 바퀴를 도는 동안 경쾌한 '징글벨' 풍 캐롤을 Web Audio 로 합성해 반복 재생한다.
   · 상단 소리(🔇, musicOn)가 꺼져 있으면 울리지 않고, BGM·전광판 소리와 겹쳐도 작게(멜로디 0.085) 둔다.
   · 착지·하차(unmountRudolph)하면 즉시 페이드아웃하고 타이머를 정리한다. */
const RUD_CAROL = { on: false, timer: 0, gain: null, ctx: null };
const RUD_CAROL_BEAT = 0.155;      // 1박 길이(초)
const RUD_CAROL_LEN = 32;          // 한 루프(박)
const RUD_CAROL_MELODY = [
  /* [주파수(Hz), 시작박, 길이박] — 징글벨 후렴 한 구절 */
  [659.25, 0, 1], [659.25, 1, 1], [659.25, 2, 2],
  [659.25, 4, 1], [659.25, 5, 1], [659.25, 6, 2],
  [659.25, 8, 1], [783.99, 9, 1], [523.25, 10, 1.5], [587.33, 11.5, 0.5], [659.25, 12, 4],
  [698.46, 16, 1], [698.46, 17, 1], [698.46, 18, 2],
  [698.46, 20, 1], [659.25, 21, 1], [659.25, 22, 2],
  [659.25, 24, 1], [587.33, 25, 1], [587.33, 26, 1], [659.25, 27, 1], [587.33, 28, 2], [783.99, 30, 2],
];
function rudCarolTone(ctx, bus, freq, at, dur, vol, type) {
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = type || 'triangle';
  osc.frequency.setValueAtTime(freq, at);
  g.gain.setValueAtTime(0.0001, at);
  g.gain.linearRampToValueAtTime(vol, at + 0.012);
  g.gain.exponentialRampToValueAtTime(0.0001, at + Math.max(0.09, dur));
  osc.connect(g); g.connect(bus);
  osc.start(at); osc.stop(at + Math.max(0.1, dur) + 0.02);
}
function rudCarolBell(ctx, bus, at, vol) {
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(2637, at);
  g.gain.setValueAtTime(0.0001, at);
  g.gain.linearRampToValueAtTime(vol, at + 0.004);
  g.gain.exponentialRampToValueAtTime(0.0001, at + 0.075);
  osc.connect(g); g.connect(bus);
  osc.start(at); osc.stop(at + 0.09);
}
function rudCarolScheduleLoop(ctx, bus, baseAt) {
  const b = RUD_CAROL_BEAT;
  for (const [f, st, len] of RUD_CAROL_MELODY) {
    rudCarolTone(ctx, bus, f, baseAt + st * b, len * b * 0.92, 0.085, 'triangle');
    rudCarolTone(ctx, bus, f * 2, baseAt + st * b, len * b * 0.5, 0.016, 'sine');   // 은은한 종소리 배음
  }
  /* 베이스 — 두 박마다 */
  const bass = [130.81, 196.0, 261.63, 196.0];
  for (let i = 0; i < 16; i++) {
    rudCarolTone(ctx, bus, bass[Math.floor(i / 4) % 4], baseAt + i * 2 * b, b * 1.3, 0.05, 'sine');
  }
  /* 썰매 방울 — 매 박마다 짧게 */
  for (let i = 0; i < RUD_CAROL_LEN; i++) {
    rudCarolBell(ctx, bus, baseAt + i * b + (i % 2 ? 0.02 : 0), 0.03);
    if (i % 2 === 0) rudCarolBell(ctx, bus, baseAt + i * b + b * 0.5, 0.014);
  }
}
function rudCarolStart() {
  if (RUD_CAROL.on) return;
  if (!musicOn) return;               // 상단 소리 끔(🔇)이면 조용히
  const ctx = sfxReady();
  if (!ctx) return;
  try {
    RUD_CAROL.on = true;
    RUD_CAROL.ctx = ctx;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, ctx.currentTime);
    g.gain.linearRampToValueAtTime(1.0, ctx.currentTime + 0.25);
    g.connect(sfxBusOf(ctx));
    RUD_CAROL.gain = g;
    const loopSec = RUD_CAROL_LEN * RUD_CAROL_BEAT;
    let nextAt = ctx.currentTime + 0.05;
    const tick = () => {
      if (!RUD_CAROL.on) return;
      if (!musicOn) { rudCarolStop(); return; }
      if (document.hidden) return;
      try {
        rudCarolScheduleLoop(ctx, g, nextAt);
        nextAt += loopSec;
        if (nextAt < ctx.currentTime) nextAt = ctx.currentTime + 0.05;
      } catch (e) {}
    };
    tick();
    RUD_CAROL.timer = setInterval(tick, loopSec * 1000);
  } catch (e) { RUD_CAROL.on = false; }
}
function rudCarolStop() {
  if (RUD_CAROL.timer) { clearInterval(RUD_CAROL.timer); RUD_CAROL.timer = 0; }
  if (!RUD_CAROL.on) return;
  RUD_CAROL.on = false;
  try {
    const ctx = RUD_CAROL.ctx, g = RUD_CAROL.gain;
    if (ctx && g) {
      g.gain.cancelScheduledValues(ctx.currentTime);
      g.gain.setValueAtTime(Math.max(0.0001, g.gain.value), ctx.currentTime);
      g.gain.linearRampToValueAtTime(0.0001, ctx.currentTime + 0.18);
      setTimeout(() => { try { g.disconnect(); } catch (e) {} }, 420);
    }
  } catch (e) {}
  RUD_CAROL.gain = null;
}

function playChatSfx(isMine = true) {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(isMine ? 740 : 620, t);
    osc.frequency.exponentialRampToValueAtTime(isMine ? 980 : 780, t + 0.06);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(0.10, t + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.08);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t); osc.stop(t + 0.09);
  } catch {}
}

/* 정각 알림 호루라기 — BGM 저역과 겹치지 않게 2.8kHz 대역을 크게, 살짝 떨리는 트릴로 시원하게 */
function playWhistleSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const now = ctx.currentTime;
    const bus = sfxBusOf(ctx);
    /* ① 본음 — 높게 불며 살짝 흔들리는 호루라기 */
    const osc = ctx.createOscillator();
    const lfo = ctx.createOscillator();
    const lfoGain = ctx.createGain();
    const g = ctx.createGain();
    const hp = ctx.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = 1700;          // BGM 베이스·저역과 분리해 또렷하게
    osc.type = 'sine';
    osc.frequency.setValueAtTime(2760, now);
    osc.frequency.exponentialRampToValueAtTime(3020, now + 0.08);
    osc.frequency.setValueAtTime(2980, now + 0.30);
    osc.frequency.exponentialRampToValueAtTime(3080, now + 0.52);  // 끝에 살짝 올려 '삐익' 올리는 느낌
    lfo.type = 'sine';
    lfo.frequency.setValueAtTime(34, now);
    lfoGain.gain.setValueAtTime(120, now);
    lfo.connect(lfoGain).connect(osc.frequency);
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(0.42, now + 0.022);
    g.gain.setValueAtTime(0.40, now + 0.46);
    g.gain.exponentialRampToValueAtTime(0.0008, now + 0.62);
    osc.connect(g); g.connect(hp); hp.connect(bus);
    osc.start(now); lfo.start(now);
    osc.stop(now + 0.64); lfo.stop(now + 0.64);
    /* ② 배음 — 살짝 각진 2배음으로 '시원한' 금속감 */
    const osc2 = ctx.createOscillator();
    const g2 = ctx.createGain();
    osc2.type = 'triangle';
    osc2.frequency.setValueAtTime(5520, now);
    osc2.frequency.exponentialRampToValueAtTime(6040, now + 0.5);
    g2.gain.setValueAtTime(0.0001, now);
    g2.gain.linearRampToValueAtTime(0.075, now + 0.03);
    g2.gain.exponentialRampToValueAtTime(0.0004, now + 0.52);
    osc2.connect(g2); g2.connect(bus);
    osc2.start(now); osc2.stop(now + 0.54);
    /* ③ 숨결 — 호루라기 입김(짧은 밴드 노이즈)으로 찰진 어택 */
    sfxNoiseBurst(ctx, now, { dur: 0.5, freq: 2900, endFreq: 3100, Q: 4.0, gain: 0.075, attack: 0.02 });
  } catch {}
}
function playUiClickSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(660, t);
    osc.frequency.exponentialRampToValueAtTime(480, t + 0.045);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(0.085, t + 0.006);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);
    osc.connect(gain); gain.connect(sfxBusOf(ctx));
    osc.start(t); osc.stop(t + 0.055);
  } catch {}
}

function playOrnChime() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime + 0.02;
  [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => {
    const t0 = now + i * 0.075;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = i === 3 ? 'sine' : 'triangle';
    osc.frequency.setValueAtTime(f, t0);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.linearRampToValueAtTime(i === 3 ? 0.11 : 0.08, t0 + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0004, t0 + 0.62);
    osc.connect(g);
    g.connect(sfxBusOf(ctx));
    osc.start(t0);
    osc.stop(t0 + 0.66);
  });
}

/* 눈송이 톡! */
function playPickSfx() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(1568, now);
  osc.frequency.exponentialRampToValueAtTime(2350, now + 0.07);
  g.gain.setValueAtTime(0.0001, now);
  g.gain.linearRampToValueAtTime(0.095, now + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0004, now + 0.16);
  osc.connect(g);
  g.connect(sfxBusOf(ctx));
  osc.start(now);
  osc.stop(now + 0.18);
}

/* 뿅! — 눈사람을 세울 때 */
function playPopSfx() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = 'triangle';
  osc.frequency.setValueAtTime(420, now);
  osc.frequency.exponentialRampToValueAtTime(1180, now + 0.12);
  g.gain.setValueAtTime(0.0001, now);
  g.gain.linearRampToValueAtTime(0.17, now + 0.014);
  g.gain.exponentialRampToValueAtTime(0.0005, now + 0.26);
  osc.connect(g);
  g.connect(sfxBusOf(ctx));
  osc.start(now);
  osc.stop(now + 0.28);
}

/* 삑삑! — 눈오리를 톡 놓았을 때 */
function playQuackSfx() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  [0, 0.095].forEach((off, i) => {
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'square';
    const f = 640 - i * 110;
    osc.frequency.setValueAtTime(f, now + off);
    osc.frequency.exponentialRampToValueAtTime(f * 0.7, now + off + 0.075);
    g.gain.setValueAtTime(0.0001, now + off);
    g.gain.linearRampToValueAtTime(0.08, now + off + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0004, now + off + 0.1);
    osc.connect(g);
    g.connect(sfxBusOf(ctx));
    osc.start(now + off);
    osc.stop(now + off + 0.11);
  });
}

/* 냠냠 — 짧고 귀여운 세 번 오물오물 */
function playEatSfx() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  [0, 0.17, 0.34].forEach((off, i) => {
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'triangle';
    const f = 340 - i * 46;
    osc.frequency.setValueAtTime(f, now + off);
    osc.frequency.exponentialRampToValueAtTime(f * 0.52, now + off + 0.13);
    g.gain.setValueAtTime(0.0001, now + off);
    g.gain.linearRampToValueAtTime(0.13, now + off + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0008, now + off + 0.15);
    osc.connect(g);
    g.connect(sfxBusOf(ctx));
    osc.start(now + off);
    osc.stop(now + off + 0.17);
  });
  const spark = ctx.createOscillator();
  const sg = ctx.createGain();
  spark.type = 'sine';
  spark.frequency.setValueAtTime(1318.5, now + 0.42);
  spark.frequency.exponentialRampToValueAtTime(1975.5, now + 0.55);
  sg.gain.setValueAtTime(0.0001, now + 0.42);
  sg.gain.linearRampToValueAtTime(0.08, now + 0.45);
  sg.gain.exponentialRampToValueAtTime(0.0008, now + 0.68);
  spark.connect(sg);
  sg.connect(sfxBusOf(ctx));
  spark.start(now + 0.42);
  spark.stop(now + 0.7);
}

/* 노릇노릇 다 구워졌을 때 — 반짝 두 음 */
function playGoldenSfx() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  [0, 0.11].forEach((off, i) => {
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sine';
    const f = i === 0 ? 1046.5 : 1568;
    osc.frequency.setValueAtTime(f, now + off);
    g.gain.setValueAtTime(0.0001, now + off);
    g.gain.linearRampToValueAtTime(0.15, now + off + 0.014);
    g.gain.exponentialRampToValueAtTime(0.0006, now + off + 0.32);
    osc.connect(g);
    g.connect(sfxBusOf(ctx));
    osc.start(now + off);
    osc.stop(now + off + 0.34);
  });
}

function paintCharRow() {
  if (!charRow) return;
  charRow.innerHTML = '';
  const cards = PRESETS.slice();
  for (const p of cards) {
    const st = normalizeStyle(p);
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'char-card' + (styleKey(st) === styleKey(introStyle) ? ' on' : '');
    b.innerHTML = `<img class="char-thumb" src="assets/thumb_${p.species}.png" alt="${p.label}" width="60" height="60" draggable="false">`;
    b.addEventListener('click', () => { playCharPickSfx(p.species); introStyle = st; paintCharRow(); });
    charRow.appendChild(b);
  }
}

stopAt(3);
buildPickers();
paintPicks();
paintCounts();
paintSnow();
buildFlakes();
paintCharRow();
loadRemoteSnow();          // 다른 밤비가 만든 눈사람·눈오리까지 서버에서 (실패하면 기기 저장으로)
loadVotesRemote();         // 머리색 투표판 스티커 (서버 + 이 기기)
loadSongVotesRemote();   // 최애곡 투표판 전체 공개
setInterval(() => {
  try { loadVotesRemote(); } catch (_) {}
  try { loadSongVotesRemote(); } catch (_) {}
}, 20000);
/* 모든 방문자 체류·화면 규격 기록 (2026-12-16 윤승 님 지시 — 기존 2명 화이트리스트 해제).
   - 승이(테스트)·관리자(?admin=seung|1) 세션은 DB 적재를 막기 위해 기록하지 않는다.
   - 입장 즉시(0초) → 5초 → 15초 → 이후 30초마다 갱신, pagehide/숨김 순간에는 keepalive POST 1회. */
(function initWatchStay() {
  const watchId = myOwnerId;
  if (!watchId) return;
  const sid = 'stay_' + watchId + '_' + Date.now().toString(36);
  const startedAt = new Date().toISOString();
  let totalSec = 0, tvSec = 0, cabinSec = 0, lastTick = Date.now();
  let firstSaved = false, endSeq = 0;
  const letters = [];
  /* 2026-12-22 윤승 님 승인 — 버튼·기능별 클릭 수(clicks)를 stay_log species JSON 에 조용히 함께 저장.
     새 테이블·행 없이 기존 stay_log payload 를 그대로 쓰고, 모르는 키는 무시되므로 기존 파서와 100% 호환. */
  const clicks = {};
  window.__trackClick = (key) => {
    try {
      const k = String(key || '').slice(0, 24);
      if (!k) return;
      clicks[k] = (clicks[k] || 0) + 1;
    } catch (_) {}
  };
  window.__watchAct = (act, detail) => {
    if (act === 'memo') {
      if (detail && letters.length < 30) letters.push(detail);
      try { window.__trackClick('memo'); } catch (_) {}
    }
  };
  const isSkipped = () => IS_ADMIN || String(myNick || '').includes('테스트');
  const flush = (useBeacon) => {
    try {
      if (isSkipped()) return;
      const now = Date.now();
      if (document.visibilityState === 'visible') {
        const dt = Math.min(60, Math.max(0, (now - lastTick) / 1000));
        totalSec += dt;
        if (state && state.inCabin) cabinSec += dt;
        if (typeof tvAudibleNow === 'function' && tvAudibleNow()) tvSec += dt;
      }
      lastTick = now;
      /* 숨겨진 탭에서는 주기 갱신을 건너뛴다 — 숨김 순간에 이미 keepalive로 1회 저장됨 */
      if (!useBeacon && document.visibilityState !== 'visible') return;
      const rowId = useBeacon ? (sid + '_end' + (++endSeq)) : sid;
      const payload = JSON.stringify({
        id: rowId, kind: 'stay_log', x: 0, z: 0, rot: 0, scarf: Math.round(totalSec),
        nickname: myNick || watchId,
        species: JSON.stringify({ totalSec: Math.round(totalSec), tvSec: Math.round(tvSec), cabinSec: Math.round(cabinSec), style: (typeof myStyleState !== 'undefined' ? myStyleState : null), lettersCount: letters.length, letters: letters.slice(0, 15), clicks, scr: `${window.innerWidth}x${window.innerHeight}`, phy: `${(screen && screen.width) || 0}x${(screen && screen.height) || 0}`, dpr: window.devicePixelRatio || 1, ua: (navigator.userAgent || '').slice(0, 160), startedAt, lastAt: new Date().toISOString() }),
        owner_id: watchId,
      });
      const delUrl = `${SB_URL}/rest/v1/${SNOW_TABLE}?id=eq.${encodeURIComponent(sid)}`;
      const postUrl = `${SB_URL}/rest/v1/${SNOW_TABLE}`;
      const hdr = { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}`, 'Content-Type': 'application/json' };
      if (useBeacon) {
        /* pagehide·백그라운드 전환: 끝 행(_endN)을 keepalive POST 로 단일 전송 (DELETE 없음) */
        fetch(postUrl, { method: 'POST', headers: hdr, body: payload, keepalive: true }).catch(() => {});
      } else if (!firstSaved) {
        firstSaved = true;
        fetch(postUrl, { method: 'POST', headers: hdr, body: payload }).catch(() => {});
      } else {
        fetch(delUrl, { method: 'DELETE', headers: hdr })
          .then(() => fetch(postUrl, { method: 'POST', headers: hdr, body: payload }))
          .catch(() => {});
      }
    } catch (e) {}
  };
  /* 입장 즉시(0초) → 5초 → 15초 → 이후 30초마다 */
  flush(false);
  setTimeout(() => flush(false), 5000);
  setTimeout(() => flush(false), 15000);
  setInterval(() => flush(false), 30000);
  window.addEventListener('pagehide', () => flush(true));
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') flush(true); else lastTick = Date.now(); });
})();

if (TV_PUBLIC) loadTvSyncRemote();   // 전광판에서 마지막으로 튼 영상(같이 보기) 복원
loadConcertTvSyncRemote();           // 콘서트 무대 전광판 같이 보기 복원
if (!SKIP.has('orn')) loadOrnaments();
stopAt(4);
if (introNick) {
  let savedNick = '';
  try { savedNick = localStorage.getItem('wt_nick') || ''; } catch (e) {}
  introNick.value = savedNick;
  introNick.addEventListener('input', () => {
    if (anonLocked) return;
    const v = introNick.value.trim().slice(0, 12);
    if (v) myNick = v;
  });
}
/* 2026-12-23 pm6 — 기존에는 여기(모듈 중간)에서 바로 startTree() 를 불렀는데,
   이 자리는 아직 `const CONC`(아래 줄) 등 모듈 상수들이 초기화되기 전(TDZ)이라
   re-visit(wt_joined=1) 자동 입장 시 startTree → setMusic → `CONC.inHall` 참조에서
   ReferenceError 가 나고 try/catch 에 삼켜져 BGM 이 아예 재생되지 않았다.
   자동 입장 호출은 모듈 맨 끝(모든 상수 초기화 뒤)으로 옮겼다. */

/* ================================================================================
   12/21 생일 파티 모드 + 12/19 팬콘 떼창 연습 콘서트장 + 관리자 모드 (2026-12-14)
   윤승 님 지시 —
     · "관리자 모드에서만(관리자 링크에서만) 광장 한가운데에 초대형 생일 케이크 배치한 게 보이게끔 하고,
        실제로 온(ON) 하면 오픈 링크에서 볼 수 있게"
     · "20일 밤 12시 마감 · 모두 익명으로 해주고, 랜덤 번호 붙여줘"
     · "19일부터 떼창 연습할 수 있는 콘서트장 · 그 안에 NPC가 춤추면서 노래 부르고, 실제로 그 노래들이 나오게"
   · 기본값은 둘 다 OFF. ?admin=1(또는 ?admin=seung)에서만 패널이 열린다.
   · 미리보기 = 내 화면에만 / 전체 공개 = Supabase config 행으로 모든 밤비즈에게
   ================================================================================ */
const BDAY = { on: false, preview: false, applied: false, anonNick: null, nickSaved: null };
const XMAS = { preview: false, applied: false };
function isChristmasDate() {
  /* 2026-12-23 윤승 님 지시 — 루돌프 썰매 ON: 오늘(12/23)부터 크리스마스 시즌 내내 켜 둔다 */
  const kst = new Date(Date.now() + 9 * 3600 * 1000);
  return kst.getUTCMonth() === 11 && kst.getUTCDate() >= 23;
}
const CONC = { on: false, preview: false, applied: false, inHall: false, audio: null, idx: 0, playing: false, perf: null, label: null, aud: [], fans: [], band: [], bandBuilt: false, noteAcc: 0, resumeBgm: false, built: false, screenManual: false };
const CONC_TRACKS = REELS_BGM_TRACKS;      // 광장 BGM 과 같은 '진짜 한음이 노래' 30곡

function BDAY_NICK() {
  if (!BDAY.anonNick) BDAY.anonNick = pickAnonNick();
  return BDAY.anonNick;
}

/* ---------------------------------------------------------- Supabase config (스위치 저장) */
const CFG_KEY = {
  bday: 'birthday_2026', conc: 'concert_2026', pop: 'popcorn_2026',
  /* 2026-12-21 — 관리자 패널 실시간 토글 3종 */
  anon: 'anon_ball_2026', gdance: 'group_dance_2026', editpub: 'edit_public_2026',
};
const SB_HDR = () => ({ apikey: SB_KEY, Authorization: 'Bearer ' + SB_KEY });

async function cfgLoad() {
  const res = await fetch(`${SB_URL}/rest/v1/winter_snow_creations?kind=eq.config&select=id,nickname,species,created_at&order=created_at.desc&limit=40`, { headers: SB_HDR() });
  if (!res.ok) throw new Error('config read ' + res.status);
  const rows = await res.json();
  const pick = (key) => {
    const row = (rows || []).find((r) => r.nickname === key);
    return !!(row && String(row.species).trim() === 'on');
  };
  const raw = (key) => {
    const row = (rows || []).find((r) => r.nickname === key);
    return row ? String(row.species == null ? '' : row.species).trim() : '';
  };
  /* 🎭 익명 가면무도회 — 'on@YYYY-MM-DD' / 'off@YYYY-MM-DD' (오늘(KST) 날짜 것만 유효한 관리자 override) */
  let anonOv = null;
  const ar = raw(CFG_KEY.anon);
  if (ar) {
    const [av, ad] = ar.split('@');
    if (!ad || ad === kstTodayStr()) anonOv = (av === 'on');
  }
  /* 💃 전원 군무 — 'on:baseStyle:startedAtMs' / 'off' */
  let gdance = { on: false, baseStyle: 0, startedAt: 0 };
  const gr = raw(CFG_KEY.gdance);
  if (gr.startsWith('on')) {
    const gp = gr.split(':');
    gdance = { on: true, baseStyle: Math.max(0, Math.min(2, Number(gp[1]) || 0)), startedAt: Number(gp[2]) || Date.now() };
  }
  /* 🎬 에딧 채널 일반 공개 — 'on' / 'off' */
  const editpub = raw(CFG_KEY.editpub) === 'on';
  return { bday: pick(CFG_KEY.bday), conc: pick(CFG_KEY.conc), pop: pick(CFG_KEY.pop), anonOv, gdance, editpub };
}
async function cfgSave(key, on) {
  /* 이 테이블은 UPDATE 권한이 없어서(PATCH 401) 지웠다가 새로 넣는다 — winter-daydream 기록의 기존 방식 */
  await fetch(`${SB_URL}/rest/v1/winter_snow_creations?kind=eq.config&nickname=eq.${encodeURIComponent(key)}`, {
    method: 'DELETE', headers: SB_HDR(),
  }).catch(() => {});
  const res = await fetch(`${SB_URL}/rest/v1/winter_snow_creations`, {
    method: 'POST',
    headers: { ...SB_HDR(), 'Content-Type': 'application/json', Prefer: 'return=minimal' },
    body: JSON.stringify({
      id: `config_${key}_${Date.now()}`,
      kind: 'config', x: 0, z: 0, rot: 0, scarf: 0,
      nickname: key, species: (typeof on === 'string') ? on : (on ? 'on' : 'off'), owner_id: 'admin',
    }),
  });
  if (!res.ok) throw new Error('config write ' + res.status);
}

/* ---------------------------------------------------------- 익명 모드 (밤비즈 #0000 · 닉변 잠금 · 가면 착용 · 전원 쥐양이 변신) */
const ANON_MOUSE_STYLE = { species: 'mouse', fur: 3, scarf: 4, hat: 2 };
function anonMaskNick(id, nick) {
  const s = String(nick || '').trim();
  if (!anonLocked) return s;
  if (/^밤비즈 #\d{4}$/.test(s)) return s;
  let h = 2166136261;
  const src = String(id || s || 'bambi');
  for (let i = 0; i < src.length; i++) {
    h ^= src.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return '밤비즈 #' + (1000 + (Math.abs(h) % 9000));
}
function anonSlotKey() {
  const kst = new Date(Date.now() + 9 * 3600 * 1000);
  const y = kst.getUTCFullYear();
  const m = String(kst.getUTCMonth() + 1).padStart(2, '0');
  const d = String(kst.getUTCDate()).padStart(2, '0');
  const h = kst.getUTCHours();
  return `${y}-${m}-${d}-${h}`;
}
function pickAnonNick() {
  const slot = anonSlotKey();
  if (slot === '2026-12-14-23' && (myOwnerId === 'omxdw1bhwqkcvsr26' || IS_ADMIN)) {
    const fixed = '밤비즈 #8450';
    try { localStorage.setItem('wt_anon_slot', JSON.stringify({ slot, nick: fixed })); } catch (e) {}
    return fixed;
  }
  try {
    const saved = JSON.parse(localStorage.getItem('wt_anon_slot') || 'null');
    if (saved && saved.slot === slot && /^밤비즈 #\d{4}$/.test(saved.nick)) return saved.nick;
  } catch (e) {}
  const fresh = '밤비즈 #' + (1000 + Math.floor(Math.random() * 9000));
  try { localStorage.setItem('wt_anon_slot', JSON.stringify({ slot, nick: fresh })); } catch (e) {}
  return fresh;
}
function isNightAnonTime() {
  /* 2026-12-23 사용자 요청으로 매일 밤 23:00~23:30 자동 익명 가면무도회 제거 (관리자 수동 토글 전용) */
  return false;
}
/* 🎭 익명 가면무도회 관리자 실시간 토글 (2026-12-21 윤승 님 "관리자모드에서 끄고키게해줘")
   · 2026-12-23 사용자 요청으로 매일 밤 23:00~23:30 자동 익명 가면무도회 제거 (관리자 수동 토글 전용)
   · 관리자 패널의 🎭 익명 가면무도회 버튼을 켤 때만 켜진다(자동 ON 없음).
   · 관리자 override 는 'on@YYYY-MM-DD'/'off@YYYY-MM-DD' 로 그날(KST) 동안만 유효 → 다음 날 자동 OFF. */
const ANON_OV = { set: false, on: false };
function kstTodayStr() { return new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10); }
function autoAnonNow() {
  /* 2026-12-23 사용자 요청으로 매일 밤 23:00~23:30 자동 익명 가면무도회 제거 (관리자 수동 토글 전용) */
  return false;
}
function anonEffectiveNow() { return ANON_OV.set ? !!ANON_OV.on : autoAnonNow(); }
function applyAnon(on) {
  const lock = !!on;
  if (lock === anonLocked) return;
  if (lock) {
    if (!BDAY.nickSaved) { try { BDAY.nickSaved = localStorage.getItem('wt_nick') || ''; } catch (e) {} }
    if (!BDAY.styleSaved) BDAY.styleSaved = { ...myStyleState };
    anonLocked = true;
    if (!BDAY.anonNick) {
      BDAY.anonNick = pickAnonNick();
    }
    myNick = BDAY.anonNick;
    myStyleState = { ...ANON_MOUSE_STYLE };
    applyMyStyle({ skipSave: true });
    others.forEach((a, id) => { try { ensureAvatar(id, a.nick, ANON_MOUSE_STYLE); } catch (e) {} });
  } else if (anonLocked) {
    anonLocked = false;
    const back = String(BDAY.nickSaved || '').trim();
    myNick = back || ('밤비즈 #' + (1000 + Math.floor(Math.random() * 9000)));
    BDAY.anonNick = null;
    if (BDAY.styleSaved) {
      myStyleState = normalizeStyle(BDAY.styleSaved);
      BDAY.styleSaved = null;
    } else {
      try {
        const s = JSON.parse(localStorage.getItem('wt_style') || 'null');
        if (s) myStyleState = normalizeStyle(s);
      } catch (e) {}
    }
    applyMyStyle({ skipSave: true });
    others.forEach((a, id) => {
      try {
        const r = roster.get(id);
        ensureAvatar(id, (r && r.nick) || a.nick, (r && r.style) || a.style);
      } catch (e) {}
    });
  }
  if (whoNick) {
    whoNick.disabled = anonLocked;
    whoNick.readOnly = anonLocked;
    whoNick.value = myNick;
    whoNick.title = anonLocked ? '오늘은 모두 익명이에요' : '';
  }
  if (whoSave) {
    whoSave.disabled = anonLocked;
    whoSave.style.opacity = anonLocked ? '0.45' : '';
  }
  if (introNick) {
    introNick.disabled = anonLocked;
    introNick.readOnly = anonLocked;
    introNick.placeholder = anonLocked ? BDAY_NICK() : '예: 밤비즈';
  }
  const whoTitle = document.querySelector('#who .who-nick-row .pick-label');
  if (whoTitle) whoTitle.style.opacity = anonLocked ? '0.55' : '';
  setMyNickLabel();
  rtHello();
  paintWhoList();
  if (typeof paintWho === 'function' && whoSheet && whoSheet.classList.contains('open')) paintWho();
}

/* ---------------------------------------------------------- 🍿 팝콘 아이템 (2026-12-14 윤승 님 "팝콘아이템도 있음 좋겟어" · 1순위)
   손에 드는 빨강·하양 줄무뉘 컵 + 노랑/하양 팝콘 알값이. 관리자 모드에서 바로 켜 보고
   🌍 전체 공개로 오픈 링큰에도 내려간다(기본 OFF). 다른 밤비즈에게도 같이 보인다(pos 동기화). */
const POP = { on: false, preview: false, applied: false, nibbleT: 0, fly: [] };
const POP_NIBBLE_DUR = 1.15;     // 냠냠 한 번 길이(초) — 팔을 올렸다 내리는 한 사이클
const popcornTex = (() => {
  const c = document.createElement('canvas');
  c.width = 64; c.height = 64;
  const g = c.getContext('2d');
  for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#fbf6ea' : '#d93a45'; g.fillRect(i * 8, 0, 8, 64); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();
const matPopStripe = new THREE.MeshStandardMaterial({ map: popcornTex, roughness: 0.62 });
const matPopKernel = new THREE.MeshStandardMaterial({ color: 0xfff0c2, roughness: 0.55, emissive: 0x6a5218, emissiveIntensity: 0.18 });
const matPopKernel2 = new THREE.MeshStandardMaterial({ color: 0xffd75e, roughness: 0.5, emissive: 0x7a5a10, emissiveIntensity: 0.22 });

/* 손에 드는 팝콘 컵 한 벌 */
function makePopcornBucket() {
  const g = new THREE.Group();
  const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.086, 0.28, 18, 1, true), matPopStripe);
  cup.position.y = 0.14;
  cup.material.side = THREE.DoubleSide;
  g.add(cup);
  const bottom = new THREE.Mesh(new THREE.CylinderGeometry(0.086, 0.086, 0.014, 18), matPopStripe);
  bottom.position.y = 0.007;
  g.add(bottom);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.135, 0.009, 6, 20), matPopKernel2);
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.28;
  g.add(rim);
  /* 팝콘 알값이 — 컵 위에 옹기종기 */
  const R = mulberry32(777);
  for (let i = 0; i < 11; i++) {
    const a = R() * Math.PI * 2;
    const rr = Math.pow(R(), 0.6) * 0.112;
    const k = new THREE.Mesh(new THREE.SphereGeometry(0.030 + R() * 0.018, 8, 6), i % 3 ? matPopKernel : matPopKernel2);
    k.position.set(Math.cos(a) * rr, 0.285 + R() * 0.05, Math.sin(a) * rr);
    k.scale.set(1, 0.85 + R() * 0.4, 1);
    g.add(k);
  }
  g.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  return g;
}

/* 반려동물(밤비) 손에 팝콘을 쥐여 준다 — 이미 있으면 보이기만 */
function setPetPopcorn(pet, on) {
  if (!pet || !pet.hand) return;
  /* 2026-12-21 — 캐릭터 스타일 변경(applyMyStyle)은 손(hand)을 새로 만들어서,
     이미 만들어 둔 팝콘 그룹이 예전 손에 떨어진 채 남는다(인트로 입장 때 팝콘이 안 보이던 원인).
     지금 손에 붙어 있지 않으면 새 손에 다시 붙여 준다. */
  if (pet.popcorn && pet.popcorn.parent !== pet.hand) {
    if (pet.popcorn.parent) pet.popcorn.parent.remove(pet.popcorn);
    pet.hand.add(pet.popcorn);
  }
  if (!pet.popcorn) {
    const b = makePopcornBucket();
    /* 2026-12-14 윤승 님 — "팝콘 손이랑 좀더 가까이"
       손(pet.hand)에 착 붙어 쥐고 있는 느낌이 나도록 오프셋을 최소화한다. */
    const hold = new THREE.Group();
    hold.rotation.z = -0.22;
    hold.rotation.x = 0.10;
    b.position.set(0.015, -0.02, 0.02);
    hold.add(b);
    hold.position.set(0.045, -0.025, 0.065);
    pet.hand.add(hold);
    pet.popcorn = hold;
  }
  pet.popcorn.visible = !!on;
}

/* 내 화면의 팝콘 상태를 맞춘다 */
function applyPopcorn(on) {
  const v = !!on;
  setPetPopcorn(deer, v);
  /* 팝콘 컵은 오른손, 응원봉은 왼손 — 둘이 겹치지 않게 손을 바꿔 쥔다 */
  if (deer && deer.lightstick && deer.lightstick.visible) placeLightstick(deer, v ? 'L' : 'R');
  if (typeof syncPartyLooks === 'function') syncPartyLooks();
  const inHall = !!window.__concInHall;
  const btn = $('popcorn-btn');
  if (btn) btn.classList.toggle('show', v && !state.intro && !inHall);
  const row = $('popcorn-nibble');
  if (row) row.classList.toggle('show', v && !state.intro && !inHall);
}

/* 냠냠 — 팔을 살짝 들어 입으로, 알값이 톡톡 */
function popcornNibble() {
  if (!POP.applied) return;
  POP.nibbleT = POP_NIBBLE_DUR;
  broadcast('popcorn', { nibble: 1 });
  spawnPopKernels(deer, 6);
}

/* ---------------------------------------------------------- 🪄 팬콘 응원봉 (2026-12-14)
   윤승 님 — "팬콘모드에서는 응원봉을 들고잇어야대"
   공식 응원봉(attachments/2026-12-14/IMG_5277) 디자인 그대로 3D 로 깎은 응원봉을
   팬콘 모드(CONC.applied)가 켜지면 모두 손에 들고 다닌다.
   · 오른손은 팝콘 컵·마시멜로 꼬치 몫이라 응원봉은 왼손에 쥔다(팝콘은 오른손에 그대로).
   · 🪄 응원봉 흔들기 — 팔을 번쩍 들어 신나게 흔들고, 흔들 때마다 발광 색이
     화이트 → 파스텔 핑크 → 하늘색 → 연보라 → 민트 → 골드 로 바뀐다.
   · 다른 밤비 화면에서도 같이 흔들고 색이 바뀐다(broadcast 'lightstick'). */
const LS_COLORS = [
  { hex: 0xffffff, name: '화이트' },
  { hex: 0xffb6d5, name: '파스텔 핑크' },
  { hex: 0x9fd9ff, name: '하늘색' },
  { hex: 0xcbb4ff, name: '연보라' },
  { hex: 0x9ff0d3, name: '민트' },
  { hex: 0xffd36e, name: '골드' },
];
const LIGHT = { on: false, idx: 0, shakeT: 0 };
const LIGHT_SHAKE_DUR = 9.0;          // 한 번 흔드는 길이(초 — 기존 2배, 약 9초간 길게)
const LIGHT_HOLD = {                  // 손아귀 기준 위치·기울기 (손에 들고 바깥으로 살짝 기울게)
  R: { pos: [0.10, -0.02, 0.13], rot: [-0.10, 0, -0.66] },
  L: { pos: [-0.10, -0.02, 0.13], rot: [-0.10, 0, 0.66] },
};

/* 반려동물(밤비) 손에 응원봉을 쥐여 준다 — 이미 있으면 보이기만 */
function setPetLightstick(pet, on) {
  if (!pet || !pet.hand) return;
  const v = !!on;
  if (v && !pet.lightstick) {
    try { pet.lightstick = buildLightstick(); } catch (e) { return; }
  }
  if (!pet.lightstick) return;
  /* 보이기 상태를 먼저 맞춰야 응원봉을 든 손의 반대편으로 케이크 접시를 옮길 수 있다 */
  pet.lightstick.visible = v;
  if (v) placeLightstick(pet, pet.popcorn && pet.popcorn.visible ? 'L' : 'R');
  /* 응원봉을 내려놓으면 케이크 접시는 원래대로 오른손으로 돌아간다 */
  else if (pet.cakeSlice && pet.cakeSlice.visible) { try { setPetCakeSlice(pet, true); } catch (e) {} }
}

/* 어느 손에 쥘지 — 팝콘이 보이면 왼손, 아니면 오른손 */
function placeLightstick(pet, side) {
  const ls = pet && pet.lightstick;
  if (!ls) return;
  const want = side === 'L' ? 'L' : 'R';
  const hand = (want === 'L' ? (pet.handL || pet.hand) : pet.hand);
  if (!hand) return;
  const holding = ls.parent;
  if (pet._stickSide === want && holding === hand) {
    /* 응원봉을 옮길 필요가 없어도, 케이크 접시는 응원봉 반대 손으로 맞춰 둔다 */
    if (pet.cakeSlice && pet.cakeSlice.visible) { try { setPetCakeSlice(pet, true); } catch (e) {} }
    return;
  }
  if (holding) holding.remove(ls);
  const h = LIGHT_HOLD[want];
  ls.position.set(h.pos[0], h.pos[1], h.pos[2]);
  ls.rotation.set(h.rot[0], h.rot[1], h.rot[2]);
  ls.userData.homeRot = h.rot.slice();     // 평소 자세로 되돌릴 때 쓴다(animateDeer)
  hand.add(ls);
  pet._stickSide = want;
  /* 응원봉이 손을 바꾸면 케이크 접시도 반대 손으로 따라 옮긴다 */
  if (pet.cakeSlice && pet.cakeSlice.visible) { try { setPetCakeSlice(pet, true); } catch (e) {} }
}

/* 들어 올린 팔에서 응원봉이 옆으로 눕지 않게 — 손목에서 위로 세운다 */
function setStickUpright(pet, armZ, armX, extra = 0) {
  const ls = pet && pet.lightstick;
  if (!ls || !ls.visible) return;
  const dir = pet._stickSide === 'L' ? -1 : 1;
  ls.rotation.z = -dir * 0.40 - armZ + extra;
  ls.rotation.x = -armX * 0.85;
}
function lightstickSetIdx(pet, idx) {
  const ls = pet && pet.lightstick;
  if (!ls || !ls.userData.setColor) return;
  const n = LS_COLORS.length;
  const i = ((idx % n) + n) % n;
  pet._stickIdx = i;
  ls.userData.setColor(LS_COLORS[i].hex, 0);
}

/* 화면에 보이는 모든 응원봉을 같은 색으로 — 흔들 때마다 다음 색 */
function paintLightsticks() {
  const list = [deer];
  others.forEach((a) => list.push(a.deer));
  for (const a of (CONC.aud || [])) list.push(a.pet);
  for (const p of list) { if (p && p.lightstick) lightstickSetIdx(p, LIGHT.idx); }
}

/* 팬콘 모드 ON/OFF — 내 화면·다른 밤비·객석 밤비즈 모두 응원봉을 든다 */
function applyLightstick(on) {
  const v = !!on;
  LIGHT.on = v;
  try { setPetLightstick(deer, v); } catch (e) {}
  others.forEach((a) => { try { setPetLightstick(a.deer, v); } catch (e) {} });
  if (CONC.built) for (const a of (CONC.aud || [])) { try { setPetLightstick(a.pet, v); } catch (e) {} }
  /* 🐾 동물 관객 3명도 응원봉 — 각자 순환 색으로 되돌린다 */
  for (const f of (CONC.fans || [])) {
    try { setPetLightstick(f.pet, v); if (v) lightstickSetIdx(f.pet, f.colorIdx); } catch (e) {}
  }
  if (v) paintLightsticks();
  if (typeof syncPartyLooks === 'function') syncPartyLooks();
  const btn = $('lightstick-btn');
  if (btn) btn.classList.toggle('show', v && !state.intro);
}

/* 🪄 응원봉 흔들기 — 오른팔(응원봉 든 팔)을 번쩍 들어 위아래로 흔들고 다음 색으로 */
function lightstickShake() {
  if (!LIGHT.on) return;
  LIGHT.shakeT = LIGHT_SHAKE_DUR;
  LIGHT.idx = (LIGHT.idx + 1) % LS_COLORS.length;
  paintLightsticks();
  playLightstickSfx();
  broadcast('lightstick', { c: LIGHT.idx, shake: 1 });
  if (deer && deer.root) {
    spawnDanceNotes(deer.root.position.clone().add(new THREE.Vector3(0, 2.05, 0)), 2);
  }
}

/* 이번 프레임의 흔들기 진행도(0~1) — 팬콘 응원봉이 손에 없으면 0 */
function lightShakeAmount() {
  if (LIGHT.shakeT <= 0) return 0;
  return 1 - Math.min(1, LIGHT.shakeT / LIGHT_SHAKE_DUR);
}

/* 🍿 팝콘 알갱이가 컵에서 입으로 톡 — 컵 위치에서 입 앞까지 포물선으로 날아가 사라짐.
   로컬·다른 밤비 화면 모두 같은 방식(버터색 노란·크림 알갱이 6개 통통!)으로 보여 준다. */
const popFlyGeo = new THREE.SphereGeometry(0.052, 8, 6);
const popFlyMatA = new THREE.MeshStandardMaterial({ color: 0xfff1c8, roughness: 0.5, emissive: 0x6a5218, emissiveIntensity: 0.3 });
const popFlyMatB = new THREE.MeshStandardMaterial({ color: 0xffd75e, roughness: 0.45, emissive: 0x7a5a10, emissiveIntensity: 0.34 });
function spawnPopKernels(pet, n = 3) {
  if (!pet || !pet.rig) return;
  const from = new THREE.Vector3();
  try {
    if (pet.popcorn && pet.popcorn.visible) pet.popcorn.getWorldPosition(from);
    else pet.rig.getWorldPosition(from);
  } catch (e) { return; }
  pet.rig.worldToLocal(from);
  from.y += 0.30;                                   // 컵 위 알값이 높이
  const to = new THREE.Vector3(0, 1.17, 0.50);      // 입 앞 (rig 로컬)
  for (let i = 0; i < n; i++) {
    const m = new THREE.Mesh(popFlyGeo, i % 2 ? popFlyMatB : popFlyMatA);
    m.position.copy(from);
    m.position.x += (Math.random() - 0.5) * 0.09;
    m.position.z += (Math.random() - 0.5) * 0.09;
    m.position.y += Math.random() * 0.03;
    m.scale.setScalar(0.85);
    pet.rig.add(m);
    POP.fly.push({ m, pet, t: -i * 0.10, dur: 0.52, from: m.position.clone(), to });
  }
}
function updatePopFly(dt) {
  if (!POP.fly.length) return;
  for (let i = POP.fly.length - 1; i >= 0; i--) {
    const f = POP.fly[i];
    f.t += dt;
    if (f.t < 0) continue;
    const k = Math.min(1, f.t / f.dur);
    const e = k * k * (3 - 2 * k);
    f.m.position.lerpVectors(f.from, f.to, e);
    f.m.position.y += Math.sin(k * Math.PI) * 0.15;      // 위로 살짝 떴다가 입으로
    f.m.scale.setScalar(0.9 - 0.45 * Math.max(0, (k - 0.7) / 0.3));
    if (k >= 1) {
      try { if (f.pet && f.pet.rig) f.pet.rig.remove(f.m); } catch (err) {}
      POP.fly.splice(i, 1);
    }
  }
}

/* ---------------------------------------------------------- 콘서트장 — 무대 위 장한음 · 관객 밤비즈 */
/* ---------------------------------------------------------- 콘서트장 밴드 세션 (2026-12-14)
   윤승 님 — "무대는 조금 키우고 대신 덜 비어보이게 밴드세션" · "한음이 뒤쪽(무대 안쪽)에".
   무대 위 로컬 좌표(world.concertStageLocal)에 드럼·건반·기타·베이스와 귀여운 세션 밤비를 깔아
   한음이 혼자 서 있어도 무대가 비어 보이지 않게 한다. 모두 world.concertHall 그룹의 자식이라
   콘서트장 회전·숨김을 함께 따라간다. */
function buildConcertBand() {
  if (CONC.bandBuilt) return;
  const hall = world.concertHall;
  const ST = world.concertStageLocal;
  if (!hall || !ST) return;
  CONC.bandBuilt = true;
  const SY = ST.y, Z0 = ST.z;
  CONC.band = [];

  const matMetal = new THREE.MeshStandardMaterial({ color: 0xc9cedb, metalness: 0.85, roughness: 0.28 });
  const matSkin = new THREE.MeshStandardMaterial({ color: 0xf7f1e6, roughness: 0.6 });
  const matGold = new THREE.MeshStandardMaterial({ color: 0xf1cf87, metalness: 0.9, roughness: 0.26, emissive: 0x7a5410, emissiveIntensity: 0.3 });
  const matDrum = new THREE.MeshStandardMaterial({ color: 0x8e2338, roughness: 0.8 });
  const matKey = new THREE.MeshStandardMaterial({ color: 0xf4f6fb, roughness: 0.45 });
  const matBlack = new THREE.MeshStandardMaterial({ color: 0x14161f, roughness: 0.5 });
  const matAmp = new THREE.MeshStandardMaterial({ color: 0x1b1f2a, roughness: 0.7 });

  const cyl = (r1, r2, h, mat, seg = 18) => new THREE.Mesh(new THREE.CylinderGeometry(r1, r2, h, seg), mat);
  const bxs = (w, h, d, mat) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  const put = (o, x, z, ry = 0) => { o.position.set(x, SY, z); o.rotation.y = ry; hall.add(o); return o; };

  /* ---------------- 드럼 세트 (무대 안쪽 가운데) ---------------- */
  const DX = 0.2, DZ = Z0 - 3.1;
  {
    const g = new THREE.Group();
    const bd = cyl(0.76, 0.76, 0.6, matDrum, 26);
    bd.rotation.x = Math.PI / 2; bd.position.set(0, 0.76, 0); g.add(bd);
    const bdHead = new THREE.Mesh(new THREE.CircleGeometry(0.7, 26), matSkin);
    bdHead.position.set(0, 0.76, 0.31); g.add(bdHead);
    const bdRim = new THREE.Mesh(new THREE.TorusGeometry(0.76, 0.05, 8, 30), matMetal);
    bdRim.position.set(0, 0.76, 0.31); g.add(bdRim);
    const bdBadge = new THREE.Mesh(new THREE.CircleGeometry(0.19, 20), matGold);
    bdBadge.position.set(0, 0.76, 0.325); g.add(bdBadge);
    const snare = cyl(0.29, 0.29, 0.19, matSkin, 20); snare.position.set(-0.66, 0.62, 0.4); g.add(snare);
    const tom1 = cyl(0.26, 0.28, 0.32, matDrum, 20); tom1.position.set(-0.22, 1.06, -0.12); g.add(tom1);
    const tom2 = cyl(0.3, 0.32, 0.34, matDrum, 20); tom2.position.set(0.3, 1.1, -0.1); g.add(tom2);
    const floorTom = cyl(0.34, 0.36, 0.42, matDrum, 20); floorTom.position.set(0.78, 0.48, 0.06); g.add(floorTom);
    const cymbal = (x, z, h, r) => {
      const st2 = cyl(0.022, 0.026, h, matMetal, 8); st2.position.set(x, h / 2, z); g.add(st2);
      const c2 = cyl(r, r, 0.035, matGold, 26); c2.position.set(x, h, z); c2.rotation.z = 0.13; g.add(c2);
    };
    cymbal(-0.98, 0.12, 1.0, 0.3);
    cymbal(0.98, 0.02, 1.12, 0.34);
    cymbal(-0.72, -0.4, 0.94, 0.22);
    const stool = cyl(0.16, 0.18, 0.06, matBlack, 14); stool.position.set(0, 0.5, -0.95); g.add(stool);
    const stoolLeg = cyl(0.04, 0.045, 0.5, matMetal, 8); stoolLeg.position.set(0, 0.25, -0.95); g.add(stoolLeg);
    put(g, DX, DZ);
  }

  /* ---------------- 건반 (무대 안쪽 왼쪽) ---------------- */
  const KX = -6.0, KZ = Z0 - 2.3;
  {
    const g = new THREE.Group();
    for (const s of [-1, 1]) {
      const leg = bxs(0.05, 0.86, 0.05, matMetal);
      leg.position.set(s * 0.42, 0.43, 0.02); leg.rotation.z = s * 0.34; g.add(leg);
      const leg2 = leg.clone(); leg2.rotation.z = -s * 0.34; leg2.position.z = 0.26; g.add(leg2);
    }
    const body = bxs(1.5, 0.1, 0.42, matKey); body.position.set(0, 0.88, 0); g.add(body);
    for (let i = 0; i < 15; i++) {
      if ([2, 6, 9, 13].includes(i % 7)) continue;
      const kb = bxs(0.055, 0.028, 0.19, matBlack);
      kb.position.set(-0.64 + i * 0.0915, 0.945, -0.09); g.add(kb);
    }
    const lip = bxs(1.52, 0.028, 0.05, matGold); lip.position.set(0, 0.9, 0.215); g.add(lip);
    const panel = bxs(0.3, 0.12, 0.12, matBlack); panel.position.set(-0.62, 0.96, -0.06); g.add(panel);
    put(g, KX, KZ, 0.18);
  }

  /* ---------------- 기타 · 베이스 (세션 밤비가 들고 선다) ---------------- */
  const guitar = (color, len, scale = 1) => {
    const g = new THREE.Group();
    const bodyMat = new THREE.MeshStandardMaterial({ color, roughness: 0.32, metalness: 0.25 });
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.24, 20, 14), bodyMat);
    body.scale.set(1.0, 0.26, 1.25); g.add(body);
    const neck = bxs(0.075, 0.05, len, matBlack); neck.position.set(0, 0.02, 0.12 + len / 2); g.add(neck);
    const fret = bxs(0.09, 0.012, len * 0.92, matMetal); fret.position.set(0, 0.05, 0.12 + len / 2); g.add(fret);
    const head = bxs(0.13, 0.04, 0.2, bodyMat); head.position.set(0, 0.03, 0.12 + len + 0.08); g.add(head);
    g.scale.setScalar(scale);
    return g;
  };

  /* ---------------- 앰프 두 대 (무대 뒤쪽 양옆) ---------------- */
  const amp = (x, z, ry) => {
    const g = new THREE.Group();
    const cab = bxs(0.8, 0.9, 0.5, matAmp); cab.position.set(0, 0.45, 0); g.add(cab);
    const face = bxs(0.7, 0.6, 0.03, matBlack); face.position.set(0, 0.5, 0.26); g.add(face);
    const trim = bxs(0.82, 0.04, 0.52, matGold); trim.position.set(0, 0.92, 0); g.add(trim);
    put(g, x, z, ry);
  };
  amp(-7.3, Z0 - 3.4, 0.35);
  amp(7.3, Z0 - 3.2, -0.35);

  /* ---------------- 세션 밤비 4명 ---------------- */
  const mkMember = (lx, lz, ry, presetIdx, kind) => {
    const base = PRESETS[presetIdx % PRESETS.length] || PRESETS[0];
    const pet = buildPet(normalizeStyle(base));
    const r = pet.root;
    r.scale.setScalar(0.8);
    r.userData.baseScale = 0.8;
    r.position.set(lx, SY + 0.02, lz);
    r.rotation.y = ry;
    r.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
    hall.add(r);
    /* 악기 연주 자세 — 양팔을 앞으로 내린다 */
    if (pet.arms) {
      const aL = pet.arms.L, aR = pet.arms.R;
      if (aL) { aL.rotation.x = kind === 'drum' ? -0.85 : -1.05; aL.rotation.z = 0.5; }
      if (aR) { aR.rotation.x = kind === 'drum' ? -0.85 : -1.05; aR.rotation.z = -0.5; }
    }
    /* 기타·베이스는 몸 앞에 비스듬히 */
    if (kind === 'guitar' || kind === 'bass') {
      const gtr = guitar(kind === 'bass' ? 0x2b3350 : 0xd8515f, kind === 'bass' ? 0.86 : 0.62, kind === 'bass' ? 1.05 : 0.95);
      gtr.position.set(0.02, 0.52, 0.34);
      gtr.rotation.set(-0.42, 0.22, 0.62);
      r.add(gtr);
    }
    CONC.band.push({ pet, ph: CONC.band.length * 1.7, kind, baseX: lx, baseY: r.position.y, baseZ: lz, baseRy: ry });
    return pet;
  };
  /* 한음이 바로 뒤 — 드럼(가운데) · 건반(왼쪽) · 기타(왼앞) · 베이스(오른쪽) */
  mkMember(DX + 0.05, DZ - 1.15, 0, 7, 'drum');
  mkMember(KX, KZ - 1.0, 0.18, 3, 'key');
  mkMember(-3.7, Z0 - 0.5, 0.12, 5, 'guitar');
  mkMember(4.0, Z0 - 0.9, -0.14, 9, 'bass');
}

function concertScreenListNow() {
  const base = (Date.now() < CONSTELLATION_ONLY_UNTIL)
    ? [{ src: TV_MEDIA + 'tv_constellation_lyric.mp4', title: '별자리 (Constellation) Lyric Video' }]
    : CONCERT_SCREEN_PLAYLIST;
  return base.map((item) => {
    const f = typeof item === 'string' ? item : item.src;
    return (/^https?:/i.test(f) || f.startsWith('./') || f.startsWith('assets/')) ? f : TV_MEDIA + f;
  });
}
/* 🕒 2026-12-23 윤승 님 — "전광판 영상들은 모두 동기화되기"
   무대 LED(CONCERT_SCREEN_PLAYLIST · 팬콘 8편 루프)를 UTC 시계(clockLoopAt)로 맞춘다.
   2.5초 이상 벌어지면 재시크, 사용자가 직접 골랐을 때(CONC.screenManual)는 그 재생을 존중. */
function concertClockSync(force = false) {
  const scr = world.concertScreen;
  if (!scr || !scr.playlist || !scr.playlist.length) return false;
  if (Date.now() < CONSTELLATION_ONLY_UNTIL) return false;
  if (CONC.screenManual) return false;
  const c = clockLoopAt(CONCERT_SCREEN_PLAYLIST);
  if (!c) return false;
  const startedAt = Date.now() - c.off * 1000;
  if (scr.plIdx !== c.idx) {
    scr.setIndex(c.idx, startedAt);
    try { paintConcertTvUI(); } catch (e) {}
    return true;
  }
  const v = scr.video;
  if (!v) return false;
  if (v.readyState >= 1) {
    const cur = Number(v.currentTime) || 0;
    const diff = Math.abs(cur - c.off);
    const dur = Number(v.duration) || 0;
    if ((diff > 2.5 || (force && diff > 1.2)) && c.off < (dur || 1e9)) {
      try { v.currentTime = c.off; } catch (e) {}
    }
  }
  if (v.paused && !v.ended && (!scr.muted || CONC.inHall)) { try { v.play().catch(() => {}); } catch (e) {} }
  return true;
}
function buildConcertPerformers() {
  if (CONC.built) return;
  CONC.built = true;
  /* 무대 뒤 LED — 00:22까지는 별자리 Lyric Video, 이후 원래 라이브 클립 */
  CONC._constOnly = (Date.now() < CONSTELLATION_ONLY_UNTIL);
  if (world.setConcertScreenPlaylist && CONCERT_SCREEN_PLAYLIST.length) {
    const list = concertScreenListNow();
    try { world.setConcertScreenPlaylist(list, { loop: CONC._constOnly, muted: true }); } catch (e) {}
    if (world.concertScreen) world.concertScreen.onChange = () => { try { paintConcertTvUI(); } catch (e) {} };
    if (world.concertScreen) world.concertScreen.onEnded = () => { try { concertClockSync(true); } catch (e) {} };
    try { paintConcertTvUI(); } catch (e) {}
    /* 🕒 2026-12-23 — 무대 LED 도 UTC 시계 동기화로 모두 같은 장면부터 */
    try { concertClockSync(true); } catch (e) {}
  } else if (CONCERT_SCREEN_SRC && world.setConcertScreenSource) {
    const src = /^https?:/i.test(CONCERT_SCREEN_SRC) ? CONCERT_SCREEN_SRC : TV_MEDIA + CONCERT_SCREEN_SRC;
    try { world.setConcertScreenSource(src, { loop: true, muted: true }); } catch (e) {}
  }
  const stage = world.concertStagePos || new THREE.Vector3(58, 0, 22.5);
  /* 콘서트장을 돌린 만큼(HALL.yaw) 무대 위 장한음·객석 좌표도 같이 돌린다 */
  const HC = world.concertHallPos || new THREE.Vector3(58, 0, 30);
  const HY = world.concertYaw || 0;
  const hC = Math.cos(HY), hS = Math.sin(HY);
  const hallPt = (lx, lz) => ({ x: HC.x + lx * hC + lz * hS, z: HC.z - lx * hS + lz * hC });
  const stLocalZ = (stage.x - HC.x) * hS + (stage.z - HC.z) * hC;   // 무대의 로컬 z (보통 -7.5)
  CONC.hallYaw = HY;
  CONC.hallPt = hallPt;
  CONC.stLocalZ = stLocalZ;
  CONC.deckH = world.concertDeckH || 0;
  CONC.walk = {
    lx: 0, lz: stLocalZ + 4.2,
    tx: 0, tz: stLocalZ + 4.2,
    yaw: HY, wait: 1.8, idx: 0,
    spots: [
      [-4.8, 4.4], [0, 5.4], [4.8, 4.4], [2.4, 3.3], [-2.6, 3.4], [0, 4.3],
    ],
  };
  /* 무대 위 장한음 — 2026-12-14 윤승 님 "세션들 크기는 그냥 원래대로 해 주고 바닥에 안 붙게만" */
  const perf = buildPet(NPC_STYLE);
  const root = perf.root;
  const perfPt = hallPt(0, stLocalZ + 4.0);
  root.position.set(perfPt.x, stage.y + 0.05, perfPt.z);
  root.rotation.y = HY;                    // 관객(로컬 +z) 쪽을 바라본다
  root.scale.setScalar(NPC_SCALE);
  root.userData.baseScale = NPC_SCALE;
  root.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  scene.add(root);
  /* 손에 쥔 마이크 */
  {
    const mic = new THREE.Group();
    const grip = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 0.42, 10), new THREE.MeshStandardMaterial({ color: 0x2a2e3d, roughness: 0.5, metalness: 0.5 }));
    mic.add(grip);
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 10), new THREE.MeshStandardMaterial({ color: 0xdfe4f0, metalness: 0.8, roughness: 0.3 }));
    ball.position.y = 0.26;
    mic.add(ball);
    mic.position.set(0, -0.1, 0.06);
    mic.rotation.x = -0.5;
    perf.hand.add(mic);
  }
  const label = makeNpcLabel(NPC_NAME);
  label.position.y = 3.05;
  root.add(label);
  CONC.perf = perf;
  CONC.label = label;

  /* 밴드 세션 — 한음이 뒤쪽(무대 안쪽)에 드럼·건반·기타·베이스 */
  buildConcertBand();

  /* 객석의 밤비즈들 — 가운데 시야 통로를 완전히 열고 좌우 3명씩 부채꼴 배치 (총 6명) */
  const aud = [];
  const audPositions = [
    /* 왼쪽 열 3명 (각도 -0.72, -0.58, -0.42 rad) */
    { r: 13.8, a: -0.48 },
    { r: 17.2, a: -0.62 },
    { r: 20.6, a: -0.75 },
    /* 오른쪽 열 3명 (각도 +0.42, +0.58, +0.72 rad) */
    { r: 13.8, a: 0.48 },
    { r: 17.2, a: 0.62 },
    { r: 20.6, a: 0.75 },
  ];
  let k = 0;
  for (const pos of audPositions) {
    const pt = hallPt(Math.sin(pos.a) * pos.r, stLocalZ + Math.cos(pos.a) * pos.r + 1.2);
    const x = pt.x, z = pt.z;
    const gy = groundHeight(x, z) + CONC.deckH;
    const pet = buildPet(randomStyle());
    if (CONC.applied) applyAllWhite(pet, true);
    pet.root.position.set(x, gy + 0.62, z);
    pet.root.rotation.y = Math.atan2(stage.x - x, (stage.z + 3.4) - z);
    pet.root.scale.setScalar(0.82);
    pet.root.userData.baseScale = 0.82;
    pet.root.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
    pet.root.visible = false;
    scene.add(pet.root);
    aud.push({ pet, ph: k * 0.9, row: pos.r });
    k += 1;
  }
  CONC.aud = aud;
  if (CONC.applied && CONC.perf) applyAllWhite(CONC.perf, true);

  /* 🐾 2026-12-23 pm7 — 윤승 님 "콘서트장에 캐릭터 세개더 ㄱㄱ" → 응원봉 흔드는 동물 관객 3명
     객석 1열(기존 밤비즈와 같은 원호, r 13.8)의 좌·중·우에 고양이·강아지·쥐양이를 세운다.
     · 종이 서로 다른 3종 · 산타모자 + 빨간 산타망토(setSantaHat/setSantaCape 재사용) · 컬러 니트
     · 응원봉은 setPetLightstick(buildLightstick) 재사용, 색은 animateDeer 의 stickShake 와 함께 순환
     · 콘서트장 안(CONC.inHall)일 때만 보이고 갱신한다 — 밖에서는 숨겨 드로우콜이 늘지 않는다 */
  const fanDefs = [
    { species: 'cat',   fur: 2, scarf: 3, a: -0.24, r: 13.8, ph: 0.0, color: 1 },   // 왼쪽 — 크림 고양이
    { species: 'dog',   fur: 0, scarf: 1, a:  0.00, r: 13.8, ph: 2.1, color: 3 },   // 가운데 — 연갈색 강아지
    { species: 'mouse', fur: 3, scarf: 2, a:  0.24, r: 13.8, ph: 4.2, color: 2 },   // 오른쪽 — 회색 쥐양이
  ];
  const fans = [];
  for (const f of fanDefs) {
    const pt = hallPt(Math.sin(f.a) * f.r, stLocalZ + Math.cos(f.a) * f.r + 1.2);
    const x = pt.x, z = pt.z;
    const gy = groundHeight(x, z) + CONC.deckH;
    const pet = buildPet({ species: f.species, fur: f.fur, scarf: f.scarf, hat: 0 });
    pet.root.position.set(x, gy + 0.62, z);
    pet.root.rotation.y = Math.atan2(stage.x - x, (stage.z + 3.4) - z);
    pet.root.scale.setScalar(0.9);
    pet.root.userData.baseScale = 0.9;
    pet.root.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
    pet.root.visible = false;
    try { setSantaHat(pet, true); setSantaCape(pet, true); } catch (e) {}
    try { setPetLightstick(pet, true); lightstickSetIdx(pet, f.color); } catch (e) {}
    scene.add(pet.root);
    fans.push({ pet, ph: f.ph, a: f.a, r: f.r, species: f.species, stickSide: 'R', colorIdx: f.color });
  }
  CONC.fans = fans;
}

function concertSetVisible(on) {
  if (on && !CONC.built) buildConcertPerformers();
  if (CONC.perf && CONC.perf.root) CONC.perf.root.visible = !!on;
  for (const a of CONC.aud) a.pet.root.visible = !!on;
  for (const f of (CONC.fans || [])) f.pet.root.visible = !!(on && CONC.inHall);
}

function liteSrc(tr) { return String(tr.title || '').replace(/^장한음\s*-\s*/, ''); }

function concertPaintNow() {
  const nowEl = $('cs-now');
  const tr = CONC_TRACKS[CONC.idx];
  if (!nowEl) return;
  nowEl.innerHTML = tr
    ? `${CONC.playing ? '🎶 재생 중' : '⏸ 멈춤'} · <b>${escapeHtml(liteSrc(tr))}</b>`
    : '아직 노래를 고르지 않았어요';
  const list = $('cs-list');
  if (list) {
    Array.from(list.children).forEach((el, i) => el.classList.toggle('playing', i === CONC.idx));
  }
  const playBtn = $('cs-play');
  if (playBtn) playBtn.textContent = CONC.playing ? '⏸ 멈춤' : '▶ 재생';
}

function concertBuildList() {
  const list = $('cs-list');
  if (!list || list.childElementCount) return;
  CONC_TRACKS.forEach((tr, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'cs-item';
    b.innerHTML = `<i>${String(i + 1).padStart(2, '0')}</i> ${escapeHtml(liteSrc(tr))}`;
    b.addEventListener('click', () => { concertPlay(i); });
    list.appendChild(b);
  });
}

function concertAudioEl() {
  if (CONC.audio) return CONC.audio;
  const a = new Audio();
  a.preload = 'auto';
  a.volume = 0.55;
  a.addEventListener('ended', () => concertPlay((CONC.idx + 1) % CONC_TRACKS.length, true, true));
  a.addEventListener('play', () => { CONC.playing = true; concertPaintNow(); paintConcertBtn(); });
  a.addEventListener('pause', () => { CONC.playing = false; concertPaintNow(); paintConcertBtn(); });
  CONC.audio = a;
  return a;
}

function concertPlay(i, autoplay = true, auto = false) {
  const n = CONC_TRACKS.length;
  if (!n) return;
  CONC.idx = ((i % n) + n) % n;
  const tr = CONC_TRACKS[CONC.idx];
  const a = concertAudioEl();
  const local = tr.src.replace(/^\.\//, '');
  if (!a.src || a.src.indexOf(local) < 0) { a.src = tr.src; try { a.load(); } catch (e) {} }
  world.setConcertSong(liteSrc(tr), '12.19 ~ 팬콘 떼창 연습');
  if (autoplay) {
    /* 콘서트장에서는 광장 라디오가 비켜 준다 */
    if (musicOn && audio && !audio.paused) { CONC.resumeBgm = true; try { audio.pause(); } catch (e) {} }
    a.play().then(() => { CONC.playing = true; concertPaintNow(); })
      .catch(() => { CONC.playing = false; concertPaintNow(); if (!auto) toast('노래를 재생하려면 한 번 더 눌러 주세요 🎵', 2000); });
  } else {
    try { a.pause(); } catch (e) {}
  }
  concertPaintNow();
}

function concertTogglePlay() {
  const a = concertAudioEl();
  if (CONC.playing) { try { a.pause(); } catch (e) {} }
  else concertPlay(CONC.idx, true);
}

function paintConcertBtn() {
  const btn = $('concert-btn');
  if (btn) {
    /* 콘서트장 안에 있을 때는 광장으로 버튼을 숨겨 시야를 가리지 않는다 */
    btn.classList.toggle('show', !!(CONC.applied && !CONC.inHall && state.started && !state.intro));
    btn.textContent = '🎤 콘서트장';
  }
  const song = $('concert-song-btn');
  if (song) song.classList.remove('show');
  const tvBtn = $('concert-tv-btn');
  if (tvBtn) tvBtn.classList.toggle('show', !!CONC.inHall && !state.intro && !!state.started);
  const stick = $('lightstick-btn');
  if (stick) stick.classList.toggle('show', !!LIGHT.on && !!state.started && !state.intro);
}

function paintConcertTvUI() {
  const scr = world.concertScreen;
  const idx = scr && scr.plIdx >= 0 ? scr.plIdx : 0;
  const item = CONCERT_SCREEN_PLAYLIST[idx] || CONCERT_SCREEN_PLAYLIST[0];
  const title = item ? (typeof item === 'string' ? item : item.title) : '무대 전광판';
  const chNum = 'CH ' + String(idx + 1).padStart(2, '0');
  const muted = scr ? !!scr.muted : true;
  if (world.setConcertBanner) world.setConcertBanner(title, chNum);
  const tvBtn = $('concert-tv-btn');
  if (tvBtn) tvBtn.textContent = `📺 ${chNum} · 전광판 채널`;
  const nowEl = $('ctv-now');
  if (nowEl) nowEl.textContent = `${chNum} · ${title}`;
  const soundBtn = $('ctv-sound');
  if (soundBtn) {
    soundBtn.textContent = muted ? '🔊 소리 켜기' : '🔇 소리 끄기';
    soundBtn.classList.toggle('on', !muted);
  }
  const list = $('ctv-list');
  if (list) {
    Array.from(list.children).forEach((el, i) => {
      const on = i === idx;
      el.classList.toggle('on', on);
      const pl = el.querySelector('.tk-play');
      if (pl) pl.textContent = on ? '▶' : '';
    });
  }
}

function buildConcertTvList() {
  const list = $('ctv-list');
  if (!list || list.childElementCount) return;
  const syncCtvBar = () => {
    const bar = $('ctv-scrollbar');
    const thumb = $('ctv-scrollthumb');
    if (!bar || !thumb || !list) return;
    const sh = list.scrollHeight, ch = list.clientHeight;
    if (sh <= ch + 2) { bar.style.display = 'none'; return; }
    bar.style.display = 'block';
    const th = Math.max(28, Math.round((ch / sh) * bar.clientHeight));
    const maxTop = Math.max(1, bar.clientHeight - th);
    const top = Math.round((list.scrollTop / Math.max(1, sh - ch)) * maxTop);
    thumb.style.height = th + 'px';
    thumb.style.transform = `translateY(${top}px)`;
  };
  list.addEventListener('scroll', syncCtvBar, { passive: true });
  setTimeout(syncCtvBar, 40);
  CONCERT_SCREEN_PLAYLIST.forEach((item, i) => {
    const title = typeof item === 'string' ? item : item.title;
    const poster = (typeof item === 'object' && item.poster) ? item.poster : 'assets/tv_ch02_poster.jpg';
    const chNum = 'CH ' + String(i + 1).padStart(2, '0');
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'tk-row';
    b.innerHTML = `<span class="tk-num">${chNum}</span>`
      + `<img class="tk-thumb" src="${escapeHtml(poster)}" alt="" loading="lazy"/>`
      + `<span class="tk-info"><span class="tk-name">${escapeHtml(title)}</span>`
      + `<span class="tk-sub2">무대 뒤 LED 전광판</span></span>`
      + `<span class="tk-play"></span>`;
    b.addEventListener('click', () => {
      if (world.concertScreen) {
        /* 2026-12-23 — 사용자가 직접 고른 영상은 그 재생을 존중 (자동 UTC 시계 동기화 보류) */
        CONC.screenManual = true;
        const startedAt = Date.now();
        world.concertScreen.setIndex(i, startedAt);
        if (world.concertScreen.muted) {
          world.concertScreen.setMuted(false);
          try { if (CONC.audio) CONC.audio.pause(); } catch (e) {}
          if (audio) { audio.muted = true; try { audio.pause(); } catch (e) {} }
          if (musicOn) CONC.resumeBgm = true;
        }
        paintConcertTvUI();
        broadcast('conc_sync', { idx: i, startedAt, nick: myNick });
        pushConcertTvSyncRemote(i, startedAt);
      }
    });
    list.appendChild(b);
  });
}

function openConcertTvSheet() {
  const sheet = $('concert-tv-sheet');
  if (!sheet) return;
  buildConcertTvList();
  paintConcertTvUI();
  sheet.classList.add('open');
  const list = $('ctv-list');
  const bar = $('ctv-scrollbar');
  const thumb = $('ctv-scrollthumb');
  if (list && bar && thumb) {
    requestAnimationFrame(() => {
      const sh = list.scrollHeight, ch = list.clientHeight;
      if (sh <= ch + 2) { bar.style.display = 'none'; return; }
      bar.style.display = 'block';
      const th = Math.max(28, Math.round((ch / sh) * bar.clientHeight));
      const maxTop = Math.max(1, bar.clientHeight - th);
      const top = Math.round((list.scrollTop / Math.max(1, sh - ch)) * maxTop);
      thumb.style.height = th + 'px';
      thumb.style.transform = `translateY(${top}px)`;
    });
  }
}
function closeConcertTvSheet() {
  const sheet = $('concert-tv-sheet');
  if (sheet) sheet.classList.remove('open');
}

function enterConcertHall() {
  if (!world.concertHallPos) { toast('콘서트장을 아직 준비 중이에요 🎤', 2200); return; }
  if (state.riding) exitAnyRide();
  if (state.inCabin) { try { if (typeof window.__exitCabinForGame === 'function') window.__exitCabinForGame(); } catch (e) {} }
  if (state.outSofa != null || state.outSeat != null) standUpOutside();
  buildConcertPerformers();
  concertSetVisible(true);
  const p = world.concertEntryPos;
  player.pos.set(p.x, groundHeight(p.x, p.z), p.z);
  player.baseY = groundHeight(p.x, p.z);
  /* 입구에서 무대 쪽을 바라본다 — 콘서트장을 돌린 만큼 방향도 같이 돌린다 */
  const face = world.concertFacingYaw != null ? world.concertFacingYaw : Math.PI;
  player.yaw = face; player.targetYaw = face;
  deer.root.position.copy(player.pos);
  deer.root.rotation.y = face;
  /* 2026-12-14 윤승 님 — "좀 시야가 무대가 중앙에 가게안되나"
     콘서트장 입장 시 무대와 LED 전광판, 간판이 화면 정중앙에 시원하게 담기도록 구도 세팅 */
  view.yaw = face + Math.PI;
  view.pitch = 0.12;
  const isMob = window.innerWidth / Math.max(1, window.innerHeight) < 0.72;
  view.dist = isMob ? 23.5 : 17.5;
  view.target.set(p.x, p.y + (isMob ? 2.65 : 2.35), p.z);
  snapCamera();
  CONC.inHall = true;
  window.__concInHall = true;
  /* 🕒 2026-12-23 — 콘서트장 입장 시 무대 LED 를 UTC 시계 동기화로 맞춘다 */
  CONC.screenManual = false;
  try { concertClockSync(true); } catch (e) {}
  if (tv && tv.video && !tv.video.paused) { try { tv.video.pause(); } catch (e) {} }
  closeConcertSheet();
  closeConcertTvSheet();
  refreshAllSitLabels();
  applyPopcorn(POP.applied);
  paintConcertBtn();
  /* 2026-12-14 윤승 님: "전광판 소리 들리게" — 콘서트장 입장 시 무대 전광판 소리를 켜고 떼창/라디오 BGM과 겹치지 않게 비켜 준다 */
  if (musicOn && audio) {
    CONC.resumeBgm = true;
    audio.muted = true;
    if (!audio.paused) { try { audio.pause(); } catch (e) {} }
  }
  try { if (CONC.audio) CONC.audio.pause(); } catch (e) {}
  if (musicOn && audio) { CONC.resumeBgm = true; audio.muted = true; try { audio.pause(); } catch (e) {} }
  if (!tv.muted) tvSetSound(false);
  if (world.concertScreen) world.concertScreen.setMuted(false);
  paintConcertTvUI();
  toast('🎤 콘서트장 입장! 📺 무대 전광판 소리가 켜졌어요', 2800);
}

function leaveConcertHall() {
  CONC.inHall = false;
  window.__concInHall = false;
  if (tv && tv.video && tv.video.paused && tv.idx >= 0) { try { tv.video.play().catch(() => {}); } catch (e) {} }
  closeConcertTvSheet();
  refreshAllSitLabels();
  applyPopcorn(POP.applied);
  paintConcertBtn();
  /* 2026-12-20 윤승 님 "비지엠 또 섞여 들려" — 나갈 때도 무대 전광판 소리 상태를 bgmDuckTick 의
     자동 해제 규칙과 맞춘다: 사용자가 직접 꺼 둔 경우(concSoundByUser)에만 음소거 유지,
     아니면 광장에서도 거리 볼륨으로 들린다. 그동안 광장 BGM 은 비켜 있다. */
  if (world.concertScreen) world.concertScreen.setMuted(!!concSoundByUser);
  paintConcertTvUI();
  if ((CONC.resumeBgm || musicOn) && !tvAudibleNow() && !stageScreenSounding()) {
    CONC.resumeBgm = false;
    setMusic(true, true);
  }
  const p = world.concertExitPos || new THREE.Vector3(58, 0, 47.6);
  player.pos.set(p.x, groundHeight(p.x, p.z), p.z);
  player.baseY = groundHeight(p.x, p.z);
  player.yaw = 0; player.targetYaw = 0;
  deer.root.position.copy(player.pos);
  view.yaw = 0; view.pitch = 0.24;
  view.dist = 13;
  view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));
  snapCamera();
  try { if (CONC.audio) CONC.audio.pause(); } catch (e) {}
  CONC.resumeBgm = false;
  paintConcertBtn();
  toast('🌌 광장으로 돌아왔어요', 2000);
}

function openConcertSheet() {
  const sheet = $('concert-sheet');
  if (!sheet) return;
  concertBuildList();
  concertPaintNow();
  sheet.classList.add('open');
}
function closeConcertSheet() {
  const sheet = $('concert-sheet');
  if (sheet) sheet.classList.remove('open');
}

/* 매 프레임 — 무대 위 장한음(무대 좌우·앞뒤로 걸어 다니며 노래)과 객석 밤비즈 */
function concertTick(dt, t) {
  if (!CONC.applied && !CONC.inHall) return;
  if (CONC.applied && world.concertHallPos && !state.inCabin && !state.intro && state.started) {
    const dHall = dist2(player.pos, world.concertHallPos);
    if (!CONC.inHall && dHall < 25) {
      CONC.inHall = true;
      window.__concInHall = true;
      if (tv && tv.video && !tv.video.paused) { try { tv.video.pause(); } catch (e) {} }
      if (musicOn && audio && (!audio.paused || !audio.muted)) { CONC.resumeBgm = true; audio.muted = true; try { audio.pause(); } catch (e) {} }
      try { if (CONC.audio) CONC.audio.pause(); } catch (e) {}
      if (world.concertScreen) world.concertScreen.setMuted(false);
      refreshAllSitLabels();
      applyPopcorn(POP.applied);
      paintConcertBtn();
      paintConcertTvUI();
    } else if (CONC.inHall && dHall > 29) {
      CONC.inHall = false;
      window.__concInHall = false;
      if (tv && tv.video && tv.video.paused && tv.idx >= 0) { try { tv.video.play().catch(() => {}); } catch (e) {} }
      closeConcertTvSheet();
      closeConcertSheet();
      refreshAllSitLabels();
      applyPopcorn(POP.applied);
      paintConcertBtn();
      if (world.concertScreen && world.concertScreen.muted && !concSoundByUser && !state.inCabin && audiblyPreferStage()) world.concertScreen.setMuted(false);
      CONC.resumeBgm = false;
      paintConcertBtn();
    }
  }
  if (!CONC.built) return;
  const dancing = (t * 0.42) % 1;                       // 계속 이어지는 춤 사이클
  if (CONC.perf && CONC.perf.root.visible) {
    const p = CONC.perf;
    const w = CONC.walk;
    const baseY = (world.concertStagePos ? world.concertStagePos.y : 0) + 0.02;
    let isWalking = false;
    if (w && CONC.hallPt) {
      const dx = w.tx - w.lx, dz = w.tz - w.lz;
      const dist = Math.hypot(dx, dz);
      if (dist > 0.14) {
        isWalking = true;
        const spd = 2.05;
        const step = Math.min(dist, spd * dt);
        w.lx += (dx / dist) * step;
        w.lz += (dz / dist) * step;
        const pt = CONC.hallPt(w.lx, w.lz);
        p.root.position.x = pt.x;
        p.root.position.z = pt.z;
        const moveYaw = (CONC.hallYaw || 0) + Math.atan2(dx, dz);
        let dYaw = moveYaw - w.yaw;
        while (dYaw > Math.PI) dYaw -= Math.PI * 2;
        while (dYaw < -Math.PI) dYaw += Math.PI * 2;
        w.yaw += dYaw * Math.min(1, dt * 6.5);
      } else {
        w.wait -= dt;
        const fanYaw = (CONC.hallYaw || 0) + Math.sin(t * 1.1) * 0.24;
        let dYaw = fanYaw - w.yaw;
        while (dYaw > Math.PI) dYaw -= Math.PI * 2;
        while (dYaw < -Math.PI) dYaw += Math.PI * 2;
        w.yaw += dYaw * Math.min(1, dt * 4.5);
        if (w.wait <= 0) {
          w.idx = (w.idx + 1) % w.spots.length;
          const [sx, szOff] = w.spots[w.idx];
          w.tx = sx;
          w.tz = (CONC.stLocalZ || -7.5) + szOff;
          w.wait = 2.2 + Math.random() * 1.8;
        }
      }
      p.root.rotation.y = w.yaw;
    } else {
      p.root.rotation.y = (CONC.hallYaw || 0) + Math.sin(t * 1.1) * 0.22;
    }

    animateDeer(p, dt, t, {
      moving: isWalking,
      speed: isWalking ? 0.78 : 0,
      dancing: isWalking ? 0 : (CONC.playing ? dancing : (t * 0.18) % 1),
    });
    const beat = Math.sin(t * 5.2);
    p.root.position.y = baseY + (isWalking ? 0 : Math.abs(beat) * 0.04);
    p.root.rotation.z = isWalking ? 0 : Math.sin(t * 2.6) * 0.04;
    /* 마이크 든 손은 늘 입 쪽으로 */
    if (p.arms && p.arms.R) {
      p.arms.R.rotation.z = 0.22 + 1.15;
      p.arms.R.rotation.x = -0.95 + Math.sin(t * 3.1) * 0.06;
    }
    if (CONC.playing) {
      CONC.noteAcc += dt;
      if (CONC.noteAcc > 0.75) {
        CONC.noteAcc = 0;
        spawnDanceNotes(p.root.position.clone().add(new THREE.Vector3(0, 2.2, 0.4)), 2);
      }
    }
  }
  for (const a of CONC.aud) {
    if (!a.pet.root.visible) continue;
    /* 가끔씩 신나게 춤추는 구간(약 10초마다 3초간) + 기본 리듬 타기 */
    const danceWave = Math.sin(t * 0.55 + a.ph * 1.7);
    const isDancing = (CONC.playing || CONC.inHall) && danceWave > 0.35;
    animateDeer(a.pet, dt, t, { moving: false, dancing: isDancing ? ((t * 0.65 + a.ph) % 1) : 0 });
    /* 🪄 객석 밤비즈도 응원봉을 들고 리듬 타며 흔든다 */
    if (a.pet.lightstick && a.pet.lightstick.visible) {
      const side = a.pet._stickSide === 'L' ? 'L' : 'R';
      const arm = a.pet.arms[side];
      if (arm) {
        const dir = side === 'L' ? -1 : 1;
        const speed = isDancing ? 5.2 : 3.05;
        const amp = isDancing ? 0.48 : 0.34;
        const wave = Math.sin(t * speed + a.ph);
        arm.rotation.z = dir * (0.22 + 1.38 + wave * amp);
        arm.rotation.x = -0.26 + Math.sin(t * speed + a.ph + 0.8) * 0.12;
        setStickUpright(a.pet, arm.rotation.z, arm.rotation.x, wave * 0.14);
      }
    }
    const bounce = isDancing ? Math.abs(Math.sin(t * 6.5 + a.ph)) * 0.14 : (CONC.playing ? Math.abs(Math.sin(t * 5 + a.ph)) * 0.05 : 0);
    a.pet.root.position.y = groundHeight(a.pet.root.position.x, a.pet.root.position.z) + 0.62 + (CONC.deckH || 0) + bounce;
  }
  /* 🐾 2026-12-23 pm7 — 응원봉 흔드는 동물 관객 3명
     · 콘서트장 안(CONC.inHall)일 때만 보이고, 밖에서는 숨겨 두고 갱신도 건너뛴다
     · animateDeer 의 stickShake(0~1)를 천천히 오르내리게 넘겨 팔을 살랑살랑 흔들며 리듬 타게
     · 1.4초마다 응원봉 색이 다음 파스텔 색으로 순환한다 */
  const fansOn = !!CONC.inHall;
  for (const a of (CONC.fans || [])) {
    if (a.pet.root.visible !== fansOn) a.pet.root.visible = fansOn;
    if (!fansOn) continue;
    const tt = t + a.ph;
    const k = 0.5 + 0.45 * Math.sin(tt * 1.9);
    animateDeer(a.pet, dt, tt, { moving: false, stickShake: k, stickSide: a.stickSide });
    const ci = ((Math.floor(tt / 1.4) % LS_COLORS.length) + LS_COLORS.length) % LS_COLORS.length;
    if (ci !== a.colorIdx) { a.colorIdx = ci; lightstickSetIdx(a.pet, ci); }
  }
  /* 밴드 세션 — 리듬에 맞춰 통통 뛰고 좌우로 흔들며 춤·연주 */
  for (const b of (CONC.band || [])) {
    const r = b.pet.root;
    const isDrum = b.kind === 'drum';
    if (typeof b.baseY === 'number') {
      r.position.y = b.baseY + Math.abs(Math.sin(t * 5.2 + b.ph)) * (isDrum ? 0.05 : 0.09);
      r.position.x = b.baseX + Math.sin(t * 2.6 + b.ph) * (isDrum ? 0.04 : 0.14);
    }
    r.rotation.z = Math.sin(t * 2.6 + b.ph) * 0.11;
    if (typeof b.baseRy === 'number') {
      r.rotation.y = b.baseRy + Math.sin(t * 1.8 + b.ph) * 0.18;
    }
    if (b.pet.head) {
      b.pet.head.rotation.x = Math.sin(t * 5.2 + b.ph) * 0.14;
      b.pet.head.rotation.z = Math.sin(t * 2.6 + b.ph) * 0.10;
    }
    if (b.pet.arms) {
      const fast = isDrum ? 8.0 : 4.2;
      const k = Math.sin(t * fast + b.ph);
      const base = isDrum ? -0.85 : -1.05;
      if (b.pet.arms.L) b.pet.arms.L.rotation.x = base + k * (isDrum ? 0.34 : 0.24);
      if (b.pet.arms.R) b.pet.arms.R.rotation.x = base - k * (isDrum ? 0.34 : 0.24);
    }
  }
}

/* ---------------------------------------------------------- 관리자 패널 */
function paintAdmin() {
  if (!IS_ADMIN) return;
  const setBtn = (id, on, labelOn, labelOff) => {
    const el = $(id);
    if (!el) return;
    el.classList.toggle('on', !!on);
    el.textContent = on ? labelOn : labelOff;
  };
  /* 2026-12-19 윤승 님 — 생일 모드는 일반 라이브에 반영됐으므로 관리자 패널의 생일 모드 탭/버튼은 정리했다 */
  setBtn('ap-con-preview', CONC.preview, '👁 미리보기 ON', '👁 미리보기 OFF');
  setBtn('ap-con-public', CONC.on, '🌍 전체 공개 ON', '🌍 전체 공개 OFF');
  setBtn('ap-pop-preview', POP.preview, '👁 미리보기 ON', '👁 미리보기 OFF');
  setBtn('ap-pop-public', POP.on, '🌍 전체 공개 ON', '🌍 전체 공개 OFF');
  setBtn('ap-xmas-preview', XMAS.preview, '👁 미리보기 ON', '👁 미리보기 OFF');
  /* 🎛️ 2026-12-21 실시간 토글 3종 */
  setBtn('ap-anon-toggle', anonEffectiveNow(), '🎭 익명 가면무도회 ON', '🎭 익명 가면무도회 OFF');
  setBtn('ap-gdance-toggle', GD.on, '💃 전원 군무 ON', '💃 전원 군무 OFF');
  setBtn('ap-editpub-toggle', EDIT_PUB, '🎤 팬콘 채널 일반 공개 ON', '🎤 팬콘 채널 일반 공개 OFF');
  const togSub = $('ap-tog-sub');
  if (togSub) togSub.textContent = `익명 ${anonEffectiveNow() ? 'ON' : 'OFF'} · 군무 ${GD.on ? 'ON' : 'OFF'} · 팬콘 공개 ${EDIT_PUB ? 'ON' : 'OFF'} — 누르면 모든 접속자에게 즉시 반영돼요`;
  const subPop = $('ap-pop-sub');
  if (subPop) subPop.textContent = (POP.on ? '🔴 지금 오픈 링크 전체 적용 중 · ' : '') + '손에 드는 팝콘 컵 · 다른 밤비즈에게도 보임';
  const sub2 = $('ap-con-sub');
  if (sub2) sub2.textContent = (CONC.on ? '🔴 지금 오픈 링크 전체 적용 중 · ' : '') + '떼창 연습 무대 · 장한음 NPC 노래·춤';
}

/* ⛄ 2026-12-19 윤승 님 "눈사람에도 고깔모자씌우ㅜ줘" — 생일 모드(BDAY.applied)일 때 광장의 눈사람들
   머리 위에 생일 고깔모자(characters.js buildSnowmanPartyHat)를 얹는다.
   · buildSnowman 결과(out) → 안쪽 몸통 그룹 g(배율 s) → 머리 중심은 로컬 y = SNOWMAN_HEAD_Y
   · 이미 있는 눈사람(플레이어가 만든 눈사람 · 왕눈사람)과 새로 만드는 눈사람 모두 같은 함수로 붙인다 */
function snowmanPartyHatOf(grp) {
  if (!grp) return null;
  const inner = (grp.children && grp.children[0] && grp.children[0].isGroup) ? grp.children[0] : grp;
  if (!inner.userData.snowPartyHat) {
    const hat = buildSnowmanPartyHat();
    hat.position.set(0, SNOWMAN_HEAD_Y, 0);
    inner.add(hat);
    inner.userData.snowPartyHat = hat;
  }
  return inner.userData.snowPartyHat;
}
function applySnowmanPartyHats(on) {
  const v = !!on;
  (world.snowmen || []).forEach((rec) => {
    if (!rec || !rec.group || rec.melting != null) return;
    const hat = snowmanPartyHatOf(rec.group);
    if (hat) hat.visible = v;
  });
  const gs = world.giantSnowman;
  if (gs && gs.group) {
    const hat = snowmanPartyHatOf(gs.group);
    if (hat) hat.visible = v;
    /* 왕눈사람 고깔모자 끝(지면 위 약 10m)이 이름표를 가리지 않게 이름표를 조금 올린다 */
    if (gs.label) gs.label.position.y = gs.pos.y + (v ? 10.9 : 9.2);
  }
}

/* ⛄ 2026-12-23 pm6 윤승 님 — "눈사람들도 싼타모자쓰게해줘": 광장 눈사람들(유저가 만든 + 고정 + 왕눈사람)
   머리 위에 산타모자(characters.js buildSnowmanSantaHat — 공용 Geometry/Material)를 얹는다.
   · 눈사람마다 그룹 하나에 메시 3개(원뿔·털 테두리·폼폼)만 붙이고 Geometries/Materials 는 공유
   · 생일 고깔모자와 같은 자리(inner 그룹, 로컬 y = SNOWMAN_HEAD_Y)에 달고, 기본 켜짐은 ALL_SANTA_DEFAULT */
function snowmanSantaHatOf(grp) {
  if (!grp) return null;
  const inner = (grp.children && grp.children[0] && grp.children[0].isGroup) ? grp.children[0] : grp;
  if (!inner.userData.snowSantaHat) {
    const hat = buildSnowmanSantaHat();
    hat.position.set(0, SNOWMAN_HEAD_Y, 0);
    inner.add(hat);
    inner.userData.snowSantaHat = hat;
  }
  return inner.userData.snowSantaHat;
}
function applySnowmanSantaHats(on) {
  const v = !!on;
  (world.snowmen || []).forEach((rec) => {
    if (!rec || !rec.group || rec.melting != null) return;
    const hat = snowmanSantaHatOf(rec.group);
    if (hat) hat.visible = v;
  });
  const gs = world.giantSnowman;
  if (gs && gs.group) {
    const hat = snowmanSantaHatOf(gs.group);
    if (hat) hat.visible = v;
    /* 왕눈사람 산타모자 꼭대기(지면 위 약 9.8m)가 이름표를 가리지 않게 이름표를 살짝 올린다 */
    if (v && gs.label) gs.label.position.y = gs.pos.y + 11.5;
  }
}

/* 2026-12-14 윤승 님:
   "응원봉모드할땐 가면 빼는게좋겟어 / 팝콘이랑 가면이 세트"
   · 🍿 팝콘 컵과 🎭 가면무도회 가면이 세트 (팝콘 모드가 켜져 있을 때 가면 착용)
   · 🪄 응원봉 모드(팬콘 콘서트장)일 때는 무조건 가면 벗기 (응원봉에 집중)
   · 🎂 생일 파티 모드일 때는 고깔모자 착용 */
function syncPartyLooks() {
  const bday = !!(BDAY.on || (IS_ADMIN && BDAY.preview));
  /* 2026-12-18 윤승 님 — "콘서트장이랑 동시에보여도되게": 생일 모드와 콘서트장을 함께 켜도 된다 */
  const conc = !!(CONC.on || (IS_ADMIN && CONC.preview));
  /* 🍿 2026-12-21 윤승 님 — 생일 모드(bday)·팬콘 모드(conc)가 함께 켜져 있어도
     팝콘 & 가면 모드(pop)를 켜면 손에 팝콘 컵이 들리고 가면을 쓴다(예전의 !bday · !conc 차단 제거) */
  const pop = !!(POP.on || (IS_ADMIN && POP.preview) || anonLocked);

  const mask = anonLocked || pop;
  /* 2026-12-23 윤승 님 — "산타 모자는 꼴깔 대신에 쓰는 거야. 그래서 꼴깔은 없애 줘." → 산타모자 전원 착용(ALL_SANTA_DEFAULT) 중에는 생일 고깔모자(cone)를 끈다 */
  const cone = bday && !ALL_SANTA_DEFAULT;

  setPartyMode({ mask, cone });
  try { applySnowmanPartyHats(cone); } catch (e) {}
  /* 2026-12-23 pm6 — 눈사람들도 산타모자(전원 산타 착용 ALL_SANTA_DEFAULT 중 ON). 고깔모자 뒤에 불러야 왕눈사람 이름표 높이가 산타모자 기준으로 잡힌다 */
  try { applySnowmanSantaHats(ALL_SANTA_DEFAULT); } catch (e) {}

  const pets = [deer, npc.deer];
  others.forEach((a) => pets.push(a.deer));
  if (CONC.perf) pets.push(CONC.perf);
  CONC.aud.forEach((a) => pets.push(a.pet));
  for (const p of pets) {
    try { applyPartyLook(p, { mask, cone }); } catch (e) {}
    try { applyAllWhite(p, conc); } catch (e) {}
    try { applyAllSanta(p); } catch (e) {}
  }
  /* 🐾 동물 관객 3명 — 가면/고깔과 산타모자·망토는 맞춰 주되, 올화이트는 입히지 않는다(컬러 니트 유지) */
  for (const f of (CONC.fans || [])) {
    try { applyPartyLook(f.pet, { mask, cone }); } catch (e) {}
    try { applyAllSanta(f.pet); } catch (e) {}
  }
  try { setPetBirthdayCrown(deer, !!(bday && isGoldBuff())); } catch (e) {}
  others.forEach((a) => {
    try { setPetBirthdayCrown(a.deer, !!(bday && a.gold)); } catch (e) {}
  });
}

function refreshParty() {
  const bday = !!(BDAY.on || (IS_ADMIN && BDAY.preview));
  /* 2026-12-18 윤승 님 — "콘서트장이랑 동시에보여도되게": 케이크를 콘서트장 밖으로 옮겼으므로
     생일 모드에서도 콘서트장(무대·전광판)을 함께 보여 줄 수 있다(예전에는 bday 면 conc 를 꺼 버렸다). */
  const conc = !!(CONC.on || (IS_ADMIN && CONC.preview));

  if (bday !== BDAY.applied) {
    BDAY.applied = bday;
    if (world.setBirthdayCake) world.setBirthdayCake(bday);
    if (world.setBirthdaySkySnow) world.setBirthdaySkySnow(bday);
    /* 🎂 2026-12-20 윤승 님 — 생일 모드가 켜지면 한음이는 케이크 곁에서 시작한다
       (광장에서 70m 밖을 매번 달려오지 않고 바로 케이크 곁에 있게 — 한음이가 멀리 떠나지 않게) */
    if (bday && npc && npc.root && !npcB.onCake && !npcInCakeZone(npc.root.position.x, npc.root.position.z)) {
      const cs = npcCakeSpots();
      if (cs.length) {
        const s = cs[Math.floor(Math.random() * cs.length)];
        npc.root.position.set(s.x, groundHeight(s.x, s.z) + 0.01, s.z);
        npcB.phase = 'think'; npcB.act = ''; npcB.t = 0; npcB.dur = 0;
        npcB.tx = s.x; npcB.tz = s.z; npcB.path = null; npcB.pathI = 0; npcB.pathLen = 0;
        npcB.hasBuddy = false; npc.stuckT = 0; npc.moving = false; npc.speed = 0;
      }
    }
    if (bday) toast('🎂 12/21 생일 파티 모드' + (IS_ADMIN && BDAY.preview && !BDAY.on ? ' (미리보기)' : '') + ' — 보랏빛 하늘·폭설·케이크·고깔모자 ON', 3000);
  }
  /* 🎭 익명 가면무도회 — 관리자 override(오늘 날짜)가 있으면 그 값, 없으면 OFF
     (2026-12-23 사용자 요청으로 매일 밤 23:00~23:30 자동 익명 가면무도회 제거 · 관리자 수동 토글 전용). 생일 모드(bday)와 무관하게 켜진다. */
  const anonNow = anonEffectiveNow();
  if (anonNow !== anonLocked) {
    applyAnon(anonNow);
    syncPartyLooks();
    if (anonNow) {
      toast('🎭 익명 가면무도회 ON! 가면을 쓰고 익명으로 참여해요', 3000);
    } else {
      toast('🎭 익명 가면무도회 종료 — 원래 닉네임으로 돌아왔어요', 2400);
    }
  }
  /* 🎬 에딧 채널 일반 공개 토글 반영 */
  applyEditPublic();

  if (conc !== CONC.applied) {
    CONC.applied = conc;
    if (world.setConcertMode) world.setConcertMode(conc);
    if (conc) buildConcertPerformers();
    concertSetVisible(!!(conc || CONC.inHall));
    if (!conc && CONC.inHall) leaveConcertHall();
    paintConcertBtn();
    /* 🪄 팬콘 모드면 모두 손에 응원봉 — 꺼지면 같이 내린다 */
    applyLightstick(conc);
    if (conc) toast('🎤 팬콘 모드가 켜졌어요' + (IS_ADMIN && concPreviewOnly() ? ' (미리보기)' : '') + ' — 손에 있는 응원봉을 흔들어 보세요!', 2800);
  }
  if (CONC.built && world.setConcertScreenPlaylist) {
    const wantConst = (Date.now() < CONSTELLATION_ONLY_UNTIL);
    if (wantConst !== CONC._constOnly) {
      CONC._constOnly = wantConst;
      try {
        world.setConcertScreenPlaylist(concertScreenListNow(), { loop: wantConst, muted: !CONC.inHall });
        paintConcertTvUI();
      } catch (e) {}
    }
  }
  if (Date.now() < CONSTELLATION_ONLY_UNTIL && TV_PUBLIC && tvBooted && tv.idx !== 0) {
    try { tvJoin(0, Date.now(), { paused: false }); } catch (e) {}
  }

  /* 🍿 팝콘 — 🎭 가면무도회(익명 타임) 세트 · 2026-12-21 생일·팬콘 모드와 함께 켜져도 팝콘을 들고 가면을 쓴다 */
  const pop = !!(POP.on || (IS_ADMIN && POP.preview) || anonLocked);
  if (pop !== POP.applied) {
    POP.applied = pop;
    applyPopcorn(pop);
    if (pop) toast('🍿 팝콘 & 🎭 가면무도회 세트가 켜졌어요' + (IS_ADMIN && POP.preview && !POP.on ? ' (미리보기)' : ''), 2800);
  }
  /* 🍰 케이크 먹기 버튼은 케이크 근처에서만 — 발표 시점의 거리도 함께 반영한다 */
  if (cakeEatBtn) cakeEatBtn.classList.toggle('show', cakeEatBtnVisible());
  if (cakeEatBtn) cakeEatBtn._lastShow = cakeEatBtnVisible();

  /* 🦌 12/24~25 크리스마스 산타·루돌프 모드 + 산타 한음 */
  const xmas = !!(isChristmasDate() || (IS_ADMIN && XMAS.preview));
  if (xmas !== XMAS.applied) {
    XMAS.applied = xmas;
    if (world.setChristmasMode) world.setChristmasMode(xmas);
    try { setSantaHat(npc && npc.deer, xmas); } catch (e) {}
    if (xmas) toast('🎅🦌 크리스마스 산타 한음 & 루돌프가 광장에 찾아왔어요!', 3000);
  }
  syncPartyLooks();
  /* 💃 전원 군무 시작/종료 안내 — 모두에게 한 번씩 */
  if (GD.on !== GD._wasOn) {
    GD._wasOn = GD.on;
    if (GD.on) toast('💃 다 같이 칼군무 타임!', 3000);
    else toast('💃 전원 군무가 끝났어요', 2200);
  }
  paintAdmin();
}
function concPreviewOnly() { return !CONC.on && CONC.preview; }

/* ================================================================ 🕯️ 케이크 촛불 · 🎆 폭죽 불꽃놀이 (2026-12-14)
   윤승 님 — "촛불 붙이기 폭죽 터뜨리기잇으면 좋겟어 / 폭죽터뜨리면 불꽃놀이"
            "케이크가서 누르는거야 보툰" / "인당 1번씩만 터뜨릴수있게 미리알려줘 / 1/1 이렇게"
   · 케이크 가까이 걸어가면 컨텍스트 버튼 🕯️ 촛불 붙이기(켜져 있으면 촛불 끄기)가 뜬다.
   · 폭죽은 화면 버튼 🎆 폭죽 1/1 — 한 사람당 한 번(localStorage). 누르면 하늘에 불꽃놀이가
     터지고, 접속해 있는 모든 밤비 화면에도 같이 터진다(broadcast 'firework'). */
const CAKE_FX = { lit: false, count: 0, max: 72 };
/* 2026-12-20 윤승 님 — "케이크 촛불 개수도 새로고침·재접속 시 유지되게(자정에만 0 리셋)"
   · 켜진 촛불 수를 서버 winter_snow_creations 에 kind='cake_candle', nickname=오늘(KST 'YYYY-MM-DD') 로
     1개 켜질 때마다 1행씩 INSERT 해 둔다(동시 클릭 덮어쓰기 경쟁 없음).
   · 페이지 진입·KST 자정 날짜 변경 때 오늘 날짜 행 수를 읽어 CAKE_FX.count 에 반영한다.
   · 1인당 하루 5개 제한(myLitCandles)은 localStorage wc_my_candles_v1 에 날짜와 함께 저장해 유지. */
const CAKE_CANDLE_KIND = 'cake_candle';
const CAKE_MY_MAX = 5;
const LS_MY_CANDLES = 'wc_my_candles_v1';
const FIREWORK_DUR = 2.4;
const FW = { queue: [], rockets: [], sparks: [], shells: [], playing: false, t: 0 };
/* 2026-12-18 윤승 님 — "폭죽 5개까지, 쓸때마다 하나씩차감" (예전 1인 3회 → 1인 5개)
   2026-12-19 윤승 님 — "매일 5개, 매일 자정에 리셋" — 누적 5개가 아니라 매일(KST 자정 기준)
   2026-12-20 윤승 님 — "폭죽 초기화 + 하루 10개 지급" · "9개 이하로 떨어지면 1시간마다 1개씩
   자동 리필돼서 최대 10개까지 차오르게" · "10개가 되면 타이머 정지"
   · 저장 키를 wc_firework_daily_v3 으로 올려 새 규칙으로 첫 접속 시 바로 10개부터 시작한다.
   · { date: 'YYYY-MM-DD'(KST), left: 남은 개수, lastTs: 마지막 사용/리필 시각(ms) } 형태로 저장.
     - 날짜가 바뀌면(매일 KST 자정) left = 10 으로 가득 채운다.
     - left < 10 이면 경과 시간 Math.floor((now - lastTs) / 3600000) 만큼 +1씩 채운다(최대 10).
       10개가 되면 타이머 정지(lastTs = now). */
const FW_MAX = 10;
const FW_LS_DAILY = 'wc_firework_daily_v3';
const FW_REGEN_MS = 3600 * 1000;
function fwTodayKst() {
  return new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
}
/* 2026-12-18 윤승 님 "폭죽 디자인도 빨간색안ㅌ게" — 붉은기 도는 0xff2d6f·주황빛 0xff7a3d 를 빼고,
   생일 광장·파스텔 보라 하늘에 어울리는 골드·라벤더·스카이블루·민트·소프트핑크·화이트로. */
const FW_PALETTE = [0xffd66e, 0xc4a6ff, 0x8fd4ff, 0x9beee0, 0xffc0dc, 0xffffff, 0xffe9a8, 0xa9b8ff];

function cakeCandlesLit() { return (CAKE_FX.count || 0) > 0; }
function paintCakeBtn() {
  if (!ctxCake) return;
  const lbl = ctxCake.querySelector('.lbl');
  const cnt = CAKE_FX.count || 0;
  if (lbl) {
    if (cnt >= CAKE_FX.max) lbl.textContent = `🕯️ 촛불 끄기 (${cnt}/${CAKE_FX.max})`;
    else lbl.textContent = `🕯️ 촛불 켜기 (${cnt}/${CAKE_FX.max})`;
  }
  ctxCake.classList.toggle('lit', cnt > 0);
}
function setCakeCandles(val, opts) {
  const o = opts || {};
  let nextCnt = 0;
  if (typeof val === 'number') nextCnt = Math.max(0, Math.min(CAKE_FX.max, val));
  else if (typeof val === 'boolean') nextCnt = val ? CAKE_FX.max : 0;
  else nextCnt = (CAKE_FX.count >= CAKE_FX.max) ? 0 : ((CAKE_FX.count || 0) + 1);

  CAKE_FX.count = nextCnt;
  CAKE_FX.lit = nextCnt > 0;
  if (world.setCakeCandles) world.setCakeCandles(nextCnt);
  paintCakeBtn();
  if (o.toast !== false) {
    if (nextCnt === 0) toast('🕯️ 케이크 촛불을 모두 껐어요', 2000);
    else if (nextCnt >= CAKE_FX.max) toast(`🕯️ ${CAKE_FX.max}개 촛불이 모두 켜졌어요! 생일 축하해요! 🎂✨`, 2600);
    else toast(`🕯️ 촛불을 켰어요! (${nextCnt}/${CAKE_FX.max})`, 1600);
  }
  if (nextCnt > 0 && o.toast !== false) {
    try { playPickSfx(); } catch (e) {}
    const c = world.birthdayCakePos;
    if (c) spawnGoldFx(new THREE.Vector3(c.x, c.y + (world.cakeScale || 2.5) * 4.2, c.z), 8);
  }
}

/* ---------- 🕯️ 케이크 촛불 서버 저장·불러오기 (2026-12-20) ---------- */
function myCandlesLoad() {
  try {
    const o = JSON.parse(localStorage.getItem(LS_MY_CANDLES) || 'null');
    if (o && o.date === fwTodayKst()) return Math.max(0, Math.min(CAKE_MY_MAX, Number(o.count) | 0));
  } catch (e) {}
  return 0;
}
function myCandlesSave(day) {
  try { localStorage.setItem(LS_MY_CANDLES, JSON.stringify({ date: day || fwTodayKst(), count: myLitCandles })); } catch (e) {}
}
/* 촛불 1개 켤 때 서버에 1행 INSERT — kind='cake_candle', nickname=오늘(KST 날짜) */
function pushCakeCandleRemote() {
  const row = {
    id: 'cc_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
    kind: CAKE_CANDLE_KIND,
    x: 0, z: 0, rot: 0, scarf: 0,
    nickname: fwTodayKst(),
    species: 'candle',
    owner_id: myOwnerId,
  };
  try {
    return fetch(`${SB_URL}/rest/v1/${SNOW_TABLE}`, {
      method: 'POST',
      headers: { ...SB_HEADERS, Prefer: 'return=minimal' },
      body: JSON.stringify(row),
      keepalive: true,
    }).catch(() => {});
  } catch (err) { return Promise.resolve(); }
}
/* 오늘(KST) 서버에 쌓인 촛불 행 수를 읽어 화면에 반영 */
let cakeServerLoading = false;
let cakeServerDay = '';
let cakeServerCount = 0;
let cakeServerLoaded = false;
async function loadCakeCandlesRemote() {
  if (cakeServerLoading) return false;
  const day = fwTodayKst();
  cakeServerLoading = true;
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${SNOW_TABLE}?kind=eq.${CAKE_CANDLE_KIND}&nickname=eq.${encodeURIComponent(day)}&select=id&limit=${CAKE_FX.max + 16}`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (!res.ok) throw new Error('status ' + res.status);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('bad payload');
    cakeServerLoading = false;
    const serverCount = Math.max(0, Math.min(CAKE_FX.max, data.length));
    cakeServerDay = day;
    cakeServerCount = serverCount;
    cakeServerLoaded = true;
    applyCakeServerCount(serverCount, day);
    return true;
  } catch (err) {
    cakeServerLoading = false;
    return false;       // 서버를 못 읽어도 화면의 촛불·실시간 동기화는 그대로 동작
  }
}
/* 서버에서 읽은 오늘 촛불 수를 CAKE_FX.count / bday21PreCount 에 반영.
   :21 이벤트 중(mm === 21)에 들어왔다면 화면에는 72개를 켜고, :22 소등 때 돌아갈 수를 서버 수로 저장한다. */
function applyCakeServerCount(serverCount, day) {
  if (day !== fwTodayKst()) return;                    // 날짜가 바뀐 늦은 응답은 버린다
  const c = Math.max(0, Math.min(CAKE_FX.max, serverCount | 0));
  const kst = new Date(Date.now() + 9 * 3600 * 1000);
  const hh = kst.getUTCHours(), mm = kst.getUTCMinutes();
  const key = `${kst.getUTCFullYear()}-${kst.getUTCMonth() + 1}-${kst.getUTCDate()}-${hh}`;
  if (mm === 21 && BDAY.applied) {
    bday21SaveRestore(key, c);
    bday21PreCount = c;
    lastBday21Key = key;
    if ((CAKE_FX.count || 0) !== CAKE_FX.max) setCakeCandles(CAKE_FX.max, { toast: false });
    else paintCakeBtn();
    return;
  }
  bday21PreCount = c;
  /* 불러오는 동안 사용자가 이미 켠 촛불이 있으면 그 수 아래로 줄이지 않는다 */
  const target = Math.max(c, cakeDayKey === day ? (CAKE_FX.count || 0) : 0);
  if ((CAKE_FX.count || 0) !== target) setCakeCandles(target, { toast: false });
  else paintCakeBtn();
}

function fwReadDaily() {
  try {
    const raw = localStorage.getItem(FW_LS_DAILY);
    if (raw == null) return null;
    const o = JSON.parse(raw);
    return (o && typeof o === 'object') ? o : null;
  } catch (e) { return null; }
}
function fwWriteDaily(left, lastTs, date) {
  try { localStorage.setItem(FW_LS_DAILY, JSON.stringify({ date: date || fwTodayKst(), left, lastTs })); } catch (e) {}
}
/* 저장된 폭죽 상태를 지금 시각 기준으로 정산(매일 KST 자정 10개 리셋 + 1시간마다 1개 리필)하고 남은 개수를 돌려준다 */
function fireworkSyncRegen() {
  const now = Date.now();
  const today = fwTodayKst();
  const o = fwReadDaily();
  if (!o || o.date !== today || typeof o.left !== 'number') {
    /* 처음 접속(v3 키 없음) 또는 KST 자정 날짜 변경 — 10개로 가득 채운다.
       2026-12-20 윤승 님 — 예전 wc_firework_daily_v2 의 소모 기록은 이어받지 않는다 (이미 다 쓴 사람도 10개로 초기화).
       (리필·자정 리셋 경로에서는 예전 키를 지우지 않도록 새 키가 없을 때만 정리한다) */
    if (!o) { try { localStorage.removeItem('wc_firework_daily_v2'); } catch (e) {} }
    fwWriteDaily(FW_MAX, now, today);
    return FW_MAX;
  }
  let left = Math.max(0, Math.min(FW_MAX, Math.floor(o.left)));
  let lastTs = Number(o.lastTs) || now;
  if (left >= FW_MAX) {
    /* 가득 참 — 리필 타이머 정지(기준 시각만 지금으로) */
    if (lastTs !== now) fwWriteDaily(FW_MAX, now, today);
    return FW_MAX;
  }
  const hours = Math.floor((now - lastTs) / FW_REGEN_MS);
  if (hours >= 1) {
    const add = Math.min(hours, FW_MAX - left);
    left += add;
    if (left >= FW_MAX) { left = FW_MAX; lastTs = now; }
    else lastTs = lastTs + add * FW_REGEN_MS;
    fwWriteDaily(left, lastTs, today);
  }
  return left;
}
function fireworkRemaining() {
  return fireworkSyncRegen();
}
function fireworkUsedCount() {
  return Math.max(0, FW_MAX - fireworkRemaining());
}
function markFireworkUsed() {
  const now = Date.now();
  const left = Math.max(0, fireworkSyncRegen() - 1);
  /* 사용 시각을 마지막 시각으로 적어 두고 다음 리필 타이머를 다시 흐르게 한다 */
  fwWriteDaily(left, now, fwTodayKst());
  return left;
}
function paintFireworkBtn() {
  if (!btnFw) return;
  const rem = fireworkRemaining();
  btnFw._fwRem = rem;
  const used = rem <= 0;
  btnFw.textContent = `🎆 폭죽 (${rem})`;
  btnFw.classList.toggle('used', used);
  btnFw.setAttribute('aria-disabled', used ? 'true' : 'false');
  btnFw.title = used ? `오늘 폭죽 ${FW_MAX}개를 다 썼어요 (매일 자정에 다시 충전돼요)` : `누르면 하늘에 불꽃놀이가 펑펑! (오늘 남은 폭죽 ${rem}/${FW_MAX}개)`;
  btnFw._fwDate = fwTodayKst();
}
function fireworkAvailable() {
  return !!(!state.inCabin && BDAY.applied);
}

/* 폭죽 불꽃 알갱이용 — 가운데가 밝고 가장자리로 사라지는 작은 점 */
const fwTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 32;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(16, 16, 0, 16, 16, 15);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.42, 'rgba(255,255,255,0.92)');
  gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 32, 32);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

/* 폭죽 한 발 — 하늘의 한 점에서 사방으로 퍼지는 크고 화려한 불꽃 */
function fwShell(sh) {
  const R = mulberry32(Math.max(1, Math.floor(sh.seed || 1)));
  const n = sh.n || 96;
  /* 2026-12-20 — 자정 피날레용 대형 불꽃: scale 이 1 보다 크면 퍼짐·입자 크기·번쩍임이
     한 단계 더 커지고, altColor 가 있으면 두 색이 섞여 더 화려하게 터진다. */
  const scale = Math.max(0.6, Math.min(2, Number(sh.scale) || 1));
  /* 대형 불꽃은 130~165개 입자를 스프라이트로 하나씩 만들면 드로우콜이 폭증해 모바일에서
     WebGL 컨텍스트가 날아간다. scale > 1 인 피날레 불꽃은 입자 전체를 Points(1 드로우콜)로 그린다. */
  if (scale > 1.01) { fwShellBig(sh, scale); return; }
  for (let i = 0; i < n; i++) {
    const white = sh.altColor ? (i % 7 === 0) : (i % 5 === 0);
    const col = (sh.altColor && i % 3 === 0) ? sh.altColor : sh.color;
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({
      map: fwTex, color: white ? 0xfff8d6 : col, transparent: true, opacity: 1,
      blending: THREE.NormalBlending, depthWrite: false,
    }));
    const a = R() * Math.PI * 2;
    const b = Math.acos(2 * R() - 1);
    const sp = (5.4 + R() * 8.2) * scale;
    const dir = new THREE.Vector3(Math.sin(b) * Math.cos(a), Math.cos(b) * 0.94, Math.sin(b) * Math.sin(a));
    spr.position.set(sh.x + dir.x * 0.4, sh.y + dir.y * 0.4, sh.z + dir.z * 0.4);
    const vel = dir.multiplyScalar(sp);
    const s0 = (0.95 + R() * 0.72) * scale;
    spr.scale.set(s0, s0, 1);
    scene.add(spr);
    FW.sparks.push({ spr, vel, t: 0, life: (1.45 + R() * 1.05) * (0.9 + 0.1 * scale), s0 });
  }
  const fl = new THREE.Sprite(new THREE.SpriteMaterial({
    map: fwTex, color: 0xfffdf4, transparent: true, opacity: 0.95,
    blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  fl.position.set(sh.x, sh.y, sh.z);
  fl.scale.set(3.4 * scale, 3.4 * scale, 1);
  scene.add(fl);
  FW.sparks.push({ spr: fl, vel: new THREE.Vector3(0, 0, 0), t: 0, life: 0.48, s0: 3.4 * scale, flash: true });
  try { playFireworkSfx(scale); } catch (e) {}
}

/* 2026-12-20 — 자정 피날레용 대형 불꽃 한 발을 Points 입자 하나로 그린다.
   스프라이트 150개(드로우콜 150개) 대신 1개 드로우콜로 130~165개를 퍼뜨려
   휴대폰에서도 32발 피날레가 끊기지 않게 한다. */
function fwShellBig(sh, scale) {
  const R = mulberry32(Math.max(1, Math.floor(sh.seed || 1)));
  const n = sh.n || 150;
  const pos = new Float32Array(n * 3);
  const vel = new Float32Array(n * 3);
  const col = new Float32Array(n * 3);
  const c1 = new THREE.Color(sh.color);
  const c2 = new THREE.Color(sh.altColor != null ? sh.altColor : sh.color);
  const cw = new THREE.Color(0xfff8d6);
  for (let i = 0; i < n; i++) {
    const a = R() * Math.PI * 2;
    const b = Math.acos(2 * R() - 1);
    const sp = (5.4 + R() * 8.2) * scale;
    const dx = Math.sin(b) * Math.cos(a);
    const dy = Math.cos(b) * 0.94;
    const dz = Math.sin(b) * Math.sin(a);
    const o = i * 3;
    pos[o] = sh.x + dx * 0.4; pos[o + 1] = sh.y + dy * 0.4; pos[o + 2] = sh.z + dz * 0.4;
    vel[o] = dx * sp; vel[o + 1] = dy * sp; vel[o + 2] = dz * sp;
    const white = i % 7 === 0;
    const alt = sh.altColor != null && i % 3 === 0;
    const c = white ? cw : (alt ? c2 : c1);
    col[o] = c.r; col[o + 1] = c.g; col[o + 2] = c.b;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const s0 = 1.75 * scale;
  const mat = new THREE.PointsMaterial({
    map: fwTex, size: s0, sizeAttenuation: true, vertexColors: true,
    transparent: true, opacity: 1, blending: THREE.NormalBlending, depthWrite: false,
  });
  const pts = new THREE.Points(geo, mat);
  pts.frustumCulled = false;
  scene.add(pts);
  FW.shells.push({
    pts, geo, mat, pos, vel,
    attr: geo.getAttribute('position'),
    t: 0, life: (1.75 + R() * 0.55) * (0.9 + 0.1 * scale), s0,
  });
  const fl = new THREE.Sprite(new THREE.SpriteMaterial({
    map: fwTex, color: 0xfffdf4, transparent: true, opacity: 0.95,
    blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  fl.position.set(sh.x, sh.y, sh.z);
  fl.scale.set(3.4 * scale, 3.4 * scale, 1);
  scene.add(fl);
  FW.sparks.push({ spr: fl, vel: new THREE.Vector3(0, 0, 0), t: 0, life: 0.48, s0: 3.4 * scale, flash: true });
  try { playFireworkSfx(scale); } catch (e) {}
}

/* 불꽃놀이 시작 — 로켓이 하늘 높이 솟구쳐 오르며 다섯 발이 펑펑 터진다 */
function launchFireworks(cx, cz, seed, mine, yaw0) {
  const R = mulberry32(Math.max(1, Math.floor(seed || 1)));
  const baseY = groundHeight(cx, cz);
  /* 여러 발이 겹쳐 터지는 중이면 지금까지 흐른 시간(t0) 위에 이어 붙인다 — 진행 중인 로켓을
     되감지 않도록. 처음 시작할 때만 FW.t 를 0으로 맞춘다. */
  const wasPlaying = FW.playing;
  const t0 = wasPlaying ? FW.t : 0;
  if (!wasPlaying) FW.t = 0;
  FW.playing = true;
  /* 부른 사람이 바라보는 앞쪽 밤하늘 높이에서 크게 터져 한눈에 들어오게 한다.
     2026-12-14 윤승 님 — "폭죽이 안보이는데"
     폭죽 터지는 거리를 24m 앞 대신 12~18m 앞, 고도 14~20m(트리 상단 부근)로 시야 한가운데에 오게 하여
     살짝만 올려다보아도 폭죽 다섯 발의 로켓 궤적과 거대한 불꽃 폭발이 화면 가득 터지게 한다. */
  const vy = (yaw0 != null ? yaw0 : view.yaw);
  const baseAng = Math.atan2(-Math.sin(vy), -Math.cos(vy)); // 카메라가 바라보는 전방
  const distBase = 14.5;
  const skyBase = baseY + 14.5;
  for (let i = 0; i < 5; i++) {
    const a = baseAng + (i - 2) * 0.22 + (R() - 0.5) * 0.12;
    const d = distBase + (R() - 0.3) * 6;
    const tx = cx + Math.sin(a) * d;
    const tz = cz + Math.cos(a) * d;
    const ty = skyBase + R() * 6.5;
    const color = FW_PALETTE[Math.floor(R() * FW_PALETTE.length)];
    const startAt = t0 + i * 0.32;
    const riseDur = 0.42;
    FW.rockets.push({
      startAt,
      dur: riseDur,
      sx: cx + (R() - 0.5) * 1.6,
      sy: baseY + 1.2,
      sz: cz + (R() - 0.5) * 1.6,
      tx, ty, tz,
      color,
      n: 86 + Math.floor(R() * 28),
      seed: Math.floor(R() * 1e6) + i * 7919,
    });
  }
  if (mine) toast('🎆 폭죽이 하늘로! 위를 올려다봐요!', 2600);
}

/* 2026-12-20 윤승 님 — "정각에 생일폭죽 크게 ㄱㄱ" → "자정한번만"
   12/21 00:00 생일 자정 정각에 딱 한 번, 32발을 약 8초간 다단 웨이브로 터뜨리는 피날레.
   케이크·트리·광장 중앙 상공을 넓게 감싸도록 세 구역에 나눠 쏘고, 일반 폭죽보다
   입자 수(130~165개)·크기·퍼짐·두 가지 색을 키워 밤하늘을 가득 채운다.
   개인 폭죽 잔여 개수(wc_firework_daily_v3)는 건드리지 않는다. */
function launchBirthdayGrandFireworks(opts) {
  const seed = Math.floor(Math.random() * 900000) + 1;
  const R = mulberry32(seed);
  const wasPlaying = FW.playing;
  const t0 = wasPlaying ? FW.t : 0;
  if (!wasPlaying) FW.t = 0;
  FW.playing = true;

  const ppos = player && player.pos ? player.pos : { x: 0, y: 0, z: 0 };
  const cake = world.birthdayCakePos;
  const tree = world.tree && world.tree.pos ? world.tree.pos : null;
  const anchors = [];
  if (cake) anchors.push({ x: cake.x, z: cake.z, rMin: 6, rMax: 17 });
  if (tree) anchors.push({ x: tree.x, z: tree.z, rMin: 9, rMax: 20 });
  if (!anchors.length) anchors.push({ x: ppos.x, z: ppos.z, rMin: 6, rMax: 18 });

  /* 카메라가 지금 바라보는 방향을 기준으로 넓은 부채꼴 밤하늘을 채운다(폰 세로 화면에서도
     폭죽이 화면 안에 들어오도록). 웨이브마다 1발(총 8발)은 케이크·트리 상공에 직접 쏜다. */
  const fwdX = -Math.sin(view.yaw), fwdZ = -Math.cos(view.yaw);
  const rightX = Math.cos(view.yaw), rightZ = -Math.sin(view.yaw);
  const WAVE_TIMES = [0, 1.05, 2.15, 3.25, 4.35, 5.5, 6.45, 7.35];
  const FAN_OFFS = [0, -0.34, 0.34, -0.17, 0.17, -0.5, 0.5, -0.06, 0.06];
  let shot = 0, fanShot = 0, anchorShot = 0;
  const pushRocket = (tx, tz, startAt) => {
    const gy = groundHeight(tx, tz);
    const alt = Math.min(28, 15.5 + (shot / 31) * 8.0 + R() * 3.0);
    const ty = gy + alt;
    const ci = Math.floor(R() * FW_PALETTE.length);
    const color = FW_PALETTE[ci];
    const altColor = FW_PALETTE[(ci + 2 + Math.floor(R() * (FW_PALETTE.length - 2))) % FW_PALETTE.length];
    const sx = tx + (R() - 0.5) * 3.0;
    const sz = tz + (R() - 0.5) * 3.0;
    FW.rockets.push({
      startAt, dur: 0.56 + R() * 0.12,
      sx, sy: groundHeight(sx, sz) + 1.2, sz,
      tx, ty, tz, alt, color, altColor,
      n: 132 + Math.floor(R() * 32),
      scale: 1.32 + R() * 0.12,
      seed: Math.floor(R() * 1e6) + shot * 7919,
    });
    shot++;
  };
  for (let wi = 0; wi < WAVE_TIMES.length; wi++) {
    /* 웨이브마다 3발은 보이는 앞쪽 밤하늘 부채꼴, 1발은 케이크·트리 상공에 번갈아 쏜다 */
    for (let j = 0; j < 3; j++) {
      const off = FAN_OFFS[fanShot % FAN_OFFS.length] + (R() - 0.5) * 0.10;
      const c = Math.cos(off), s = Math.sin(off);
      const dx = fwdX * c + rightX * s, dz = fwdZ * c + rightZ * s;
      const d = 30 + (fanShot % 3) * 7 + R() * 10;      // 카메라 앞 30~54m
      pushRocket(ppos.x + dx * d, ppos.z + dz * d, t0 + WAVE_TIMES[wi] + j * 0.09);
      fanShot++;
    }
    const an = anchors[anchorShot % anchors.length];
    const ang = R() * Math.PI * 2;
    const rad = an.rMin + R() * (an.rMax - an.rMin);
    pushRocket(an.x + Math.cos(ang) * rad, an.z + Math.sin(ang) * rad, t0 + WAVE_TIMES[wi] + 3 * 0.09);
    anchorShot++;
  }
  if (!(opts && opts.quiet)) {
    toast((opts && opts.toastText) || '🎂 12/21 한음이 생일! 00:00 생일 축하 대형 불꽃놀이가 터졌어요! 🎆', 4500);
  }
  return { total: shot, waves: WAVE_TIMES.length, seed };
}

function updateFireworks(dt) {
  if (!FW.playing && !FW.sparks.length && !FW.rockets.length && !FW.shells.length) return;
  FW.t += dt;
  for (let i = FW.rockets.length - 1; i >= 0; i--) {
    const rk = FW.rockets[i];
    if (FW.t < rk.startAt) continue;
    const p = (FW.t - rk.startAt) / rk.dur;
    if (p >= 1) {
      fwShell({ x: rk.tx, y: rk.ty, z: rk.tz, color: rk.color, altColor: rk.altColor, n: rk.n, seed: rk.seed, scale: rk.scale });
      FW.rockets.splice(i, 1);
      continue;
    }
    const e = 1 - Math.pow(1 - p, 2);
    const rx = rk.sx + (rk.tx - rk.sx) * e;
    const ry = rk.sy + (rk.ty - rk.sy) * e;
    const rz = rk.sz + (rk.tz - rk.sz) * e;
    if (Math.random() < dt * 45 + 0.35) {
      const spr = new THREE.Sprite(new THREE.SpriteMaterial({
        map: fwTex, color: 0xffe49e, transparent: true, opacity: 0.9,
        blending: THREE.NormalBlending, depthWrite: false,
      }));
      spr.position.set(rx + (Math.random() - 0.5) * 0.25, ry, rz + (Math.random() - 0.5) * 0.25);
      spr.scale.set(0.55, 0.55, 1);
      scene.add(spr);
      FW.sparks.push({ spr, vel: new THREE.Vector3((Math.random() - 0.5) * 0.8, -1.2, (Math.random() - 0.5) * 0.8), t: 0, life: 0.38, s0: 0.55 });
    }
  }
  for (let i = FW.queue.length - 1; i >= 0; i--) {
    const sh = FW.queue[i];
    if (FW.t >= sh.at) { fwShell(sh); FW.queue.splice(i, 1); }
  }
  /* 대형 불꽃(Points) — 한 발에 한 드로우콜로 130~165개 입자를 함께 움직인다 */
  for (let i = FW.shells.length - 1; i >= 0; i--) {
    const sh = FW.shells[i];
    sh.t += dt;
    const k = sh.t / sh.life;
    if (k >= 1) {
      try { scene.remove(sh.pts); sh.geo.dispose(); sh.mat.dispose(); } catch (e) {}
      FW.shells.splice(i, 1);
      continue;
    }
    const damp = Math.max(0, 1 - 1.15 * dt);
    const pos = sh.pos, vel = sh.vel;
    for (let j = 0; j < vel.length; j += 3) {
      vel[j] *= damp;
      vel[j + 1] = (vel[j + 1] - 3.4 * dt) * damp;
      vel[j + 2] *= damp;
      pos[j] += vel[j] * dt; pos[j + 1] += vel[j + 1] * dt; pos[j + 2] += vel[j + 2] * dt;
    }
    sh.attr.needsUpdate = true;
    sh.mat.opacity = Math.pow(1 - k, 1.5);
    sh.mat.size = sh.s0 * (1 - 0.5 * k) * (1 + Math.sin(sh.t * 22) * 0.08);
  }
  for (let i = FW.sparks.length - 1; i >= 0; i--) {
    const p = FW.sparks[i];
    p.t += dt;
    const k = p.t / p.life;
    if (k >= 1) {
      try { scene.remove(p.spr); if (p.spr.material) p.spr.material.dispose(); } catch (e) {}
      FW.sparks.splice(i, 1);
      continue;
    }
    if (!p.flash) {
      p.vel.y -= 3.4 * dt;
      p.vel.multiplyScalar(Math.max(0, 1 - 1.15 * dt));
      p.spr.position.addScaledVector(p.vel, dt);
      const s = p.s0 * (1 - 0.5 * k) * (1 + Math.sin(p.t * 22) * 0.08);
      p.spr.scale.set(s, s, 1);
      p.spr.material.opacity = Math.pow(1 - k, 1.5);
    } else {
      const s = p.s0 * (1 + 2.6 * k);
      p.spr.scale.set(s, s, 1);
      p.spr.material.opacity = 0.95 * (1 - k);
    }
  }
  if (!FW.queue.length && !FW.rockets.length && !FW.shells.length && !FW.sparks.length) FW.playing = false;
}

let fwSfxLastAt = -10;
function playFireworkSfx(scale = 1) {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  /* 피날레처럼 여러 발이 연달아 터질 때 소리가 겹쳐 과부하되지 않도록 130ms 최소 간격 */
  if (now - fwSfxLastAt < 0.13) return;
  fwSfxLastAt = now;
  const vol = scale > 1 ? 0.9 : 1;
  sfxNoiseBurst(ctx, now, { dur: 0.34, freq: 420, endFreq: 90, type: 'lowpass', Q: 0.7, gain: 0.16 * vol, attack: 0.004 });
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(120, now);
  osc.frequency.exponentialRampToValueAtTime(46, now + 0.30);
  g.gain.setValueAtTime(0.0001, now);
  g.gain.linearRampToValueAtTime(0.13 * vol, now + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, now + 0.34);
  osc.connect(g); g.connect(sfxBusOf(ctx));
  osc.start(now); osc.stop(now + 0.36);
}

/* 화면 버튼 — 매일 10개(쓸 때마다 1개씩 차감, 1시간마다 1개씩 최대 10개까지 리필, KST 자정에 10개로 리셋) + 캐릭터 환호 모션 + 하늘 불꽃놀이 */
if (btnFw) {
  btnFw.addEventListener('click', (e) => {
    e.stopPropagation();
    if (fireworkRemaining() <= 0) {
      toast(`🎆 폭죽을 다 썼어요 — 1시간마다 1개씩 다시 채워지고, 밤 12시에 ${FW_MAX}개로 가득 채워져요!`, 2400);
      return;
    }
    if (state.intro) return;
    markFireworkUsed();
    paintFireworkBtn();
    const remAfter = fireworkRemaining();
    toast(remAfter > 0 ? `🎆 폭죽 펑! 남은 폭죽 ${remAfter}개` : `🎆 마지막 폭죽 펑! (0/${FW_MAX})`, 1800);
    state.fireworkT = FIREWORK_DUR;
    try { spawnGoldFx(new THREE.Vector3(player.pos.x, player.pos.y + 1.4, player.pos.z), 10); } catch (e) {}
    const c = player.pos;
    const seed = Math.floor(Math.random() * 900000) + 1;
    launchFireworks(c.x, c.z, seed, true, view.yaw);
    broadcast('firework', { id: myId, x: +c.x.toFixed(2), z: +c.z.toFixed(2), seed, yaw: +view.yaw.toFixed(3) });
  });
}
paintFireworkBtn();
paintCakeBtn();
/* 1시간 리필·자정 10개 리셋을 켜 둔 화면 버튼에도 반영 (10초마다) */
setInterval(() => { if (btnFw) { try { if (fireworkRemaining() !== btnFw._fwRem) paintFireworkBtn(); } catch (e) {} } }, 10000);

/* 🍰 케이크 먹기 모션 (2026-12-15 윤승 님 → 2026-12-18 "케이크먹을때 케이크가 보엿음좋겟아 팝콘처럼")
   팝콘(setPetPopcorn)처럼 오른손(pet.hand)에 작은 생일 케이크 조각 접시를 쥐여 주고,
   먹는 동안 팔을 입 쪽으로 들어 올리며 조각이 살짝 기울어 입으로 가게 한다.
   다른 밤비 화면에도 같은 조각이 보인다(broadcast 'cake_eat'). */
const CAKE_EAT_DUR = 1.8;
const CAKE_EAT = { t: 0 };
const cakeSliceMats = {
  plate: new THREE.MeshStandardMaterial({ color: 0xfffaf2, roughness: 0.32, metalness: 0.04 }),
  gold: new THREE.MeshStandardMaterial({ color: 0xf1cf87, metalness: 0.9, roughness: 0.25, emissive: 0x6e4a10, emissiveIntensity: 0.3 }),
  sponge: new THREE.MeshStandardMaterial({ color: 0xffe7c0, roughness: 0.82 }),
  cream: new THREE.MeshStandardMaterial({ color: 0xfff8ee, roughness: 0.7 }),
  pink: new THREE.MeshStandardMaterial({ color: 0xffbfd2, roughness: 0.62 }),
  berry: new THREE.MeshStandardMaterial({ color: 0xd93a4a, roughness: 0.42, metalness: 0.05 }),
  leaf: new THREE.MeshStandardMaterial({ color: 0x3f8a58, roughness: 0.7 }),
  wax: new THREE.MeshStandardMaterial({ color: 0xfff1d6, roughness: 0.5, emissive: 0xffc98a, emissiveIntensity: 0.25 }),
  flame: new THREE.MeshBasicMaterial({ color: 0xffc35a }),
};
/* 작은 생일 케이크 조각 접시 — 3D 모델 한 벌 */
function buildCakeSliceModel() {
  const g = new THREE.Group();
  const add = (mesh, x, y, z) => { mesh.position.set(x || 0, y || 0, z || 0); g.add(mesh); return mesh; };
  /* 작은 흰 접시 + 금빛 테두리 */
  add(new THREE.Mesh(new THREE.CylinderGeometry(0.165, 0.125, 0.022, 22), cakeSliceMats.plate), 0, 0.011, 0);
  const rim = add(new THREE.Mesh(new THREE.TorusGeometry(0.165, 0.009, 6, 26), cakeSliceMats.gold), 0, 0.024, 0);
  rim.rotation.x = Math.PI / 2;
  /* 케이크 조각 — 부채꼴 웨지(원통의 일부)로 잘린 모양 */
  const WEDGE = Math.PI * 0.42;
  const wedge = (mesh, y) => { mesh.rotation.y = -WEDGE / 2; mesh.position.set(0, y, 0); g.add(mesh); return mesh; };
  wedge(new THREE.Mesh(new THREE.CylinderGeometry(0.112, 0.112, 0.07, 14, 1, false, 0, WEDGE), cakeSliceMats.sponge), 0.057);
  wedge(new THREE.Mesh(new THREE.CylinderGeometry(0.116, 0.116, 0.024, 14, 1, false, 0, WEDGE), cakeSliceMats.cream), 0.104);
  wedge(new THREE.Mesh(new THREE.CylinderGeometry(0.109, 0.109, 0.05, 14, 1, false, 0, WEDGE), cakeSliceMats.sponge), 0.141);
  wedge(new THREE.Mesh(new THREE.CylinderGeometry(0.111, 0.111, 0.016, 14, 1, false, 0, WEDGE), cakeSliceMats.cream), 0.174);
  wedge(new THREE.Mesh(new THREE.CylinderGeometry(0.113, 0.113, 0.012, 14, 1, false, 0, WEDGE * 0.8), cakeSliceMats.pink), 0.188);
  /* 딸기 + 잎 */
  const berry = add(new THREE.Mesh(new THREE.ConeGeometry(0.036, 0.075, 10), cakeSliceMats.berry), 0.045, 0.228, 0.07);
  berry.rotation.x = Math.PI;
  add(new THREE.Mesh(new THREE.ConeGeometry(0.03, 0.028, 7), cakeSliceMats.leaf), 0.045, 0.268, 0.07);
  /* 작은 생일 초 하나 — 따뜻한 크림 톤 */
  add(new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.013, 0.085, 8), cakeSliceMats.wax), -0.035, 0.228, 0.07);
  add(new THREE.Mesh(new THREE.SphereGeometry(0.018, 8, 6), cakeSliceMats.flame), -0.035, 0.29, 0.07);
  g.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  return g;
}
/* 🍰 케이크 조각 접시를 어느 손에 들지 — 2026-12-19 윤승 님 "케이크는 응원봉 반대편으로 들게해줘"
   · 응원봉을 들고 있으면 그 반대 손(응원봉이 오른손이면 왼손 handL, 왼손이면 오른손).
   · 응원봉이 없으면 기존대로 오른손(pet.hand) — 팝콘과 같은 손 위치·기울기.
   (팝콘 컵은 늘 오른손이라 응원봉이 왼손으로 간 경우엔 기존처럼 오른손이다) */
function cakeSliceSideOf(pet) {
  const ls = pet && pet.lightstick;
  if (ls && ls.visible) return (pet._stickSide === 'L') ? 'R' : 'L';
  return 'R';
}
/* 반려동물(밤비) 손에 케이크 조각 접시를 쥐여 준다 — 왼손이면 좌우를 거울처럼 뒤집는다 */
function setPetCakeSlice(pet, on) {
  if (!pet || !pet.hand) return;
  if (on) {
    const side = cakeSliceSideOf(pet);
    const hand = (side === 'L' ? (pet.handL || pet.hand) : pet.hand);
    const s = side === 'L' ? -1 : 1;      // 왼손이면 x·rotation.y 를 거울 반전
    if (!pet.cakeSlice) {
      const hold = new THREE.Group();
      hold.add(buildCakeSliceModel());
      pet.cakeSlice = hold;
    }
    const hold = pet.cakeSlice;
    const sl = hold.children[0];
    hold.rotation.set(0.10, 0, -0.22 * s);
    hold.position.set(0.045 * s, -0.025, 0.065);
    if (sl) { sl.position.set(0.015 * s, -0.02, 0.02); sl.rotation.set(0, -0.35 * s, 0); }
    if (hold.parent !== hand) hand.add(hold);
    hold.userData.side = side;
    pet._cakeSide = side;
  }
  if (pet.cakeSlice) pet.cakeSlice.visible = !!on;
}
function eatBirthdayCake() {
  if (CAKE_EAT.t > 0 || eat.active || roast.active) return;
  try { window.__trackClick('cake'); } catch (_) {}
  CAKE_EAT.t = CAKE_EAT_DUR;
  setPetCakeSlice(deer, true);
  playEatSfx();
  const msgs = ['🍰 맛있다!', '생크림 최고 🍰', '달달해 🎂'];
  showBubble(deer.root, msgs[Math.floor(Math.random() * msgs.length)], 2.4);
  toast('🍰 생일 케이크를 한 입 냠냠!', 2000);
  broadcast('cake_eat', {});
}
function updateCakeEat(dt) {
  if (CAKE_EAT.t <= 0) return;
  CAKE_EAT.t = Math.max(0, CAKE_EAT.t - dt);
  if (CAKE_EAT.t <= 0) setPetCakeSlice(deer, false);
}
/* 케이크 촛불 버튼 — 인당 최대 5개까지 켜기 + 서버 저장 + 다른 밤비 화면에도 동기화 */
let myLitCandles = myCandlesLoad();
if (ctxCake) {
  ctxCake.addEventListener('click', (e) => {
    e.stopPropagation();
    if (!nearBirthdayCake()) return;
    /* 자정이 지나 날짜가 바뀌었으면 1인 촛불 수만 새 날 0부터 (서버 행이 0개여도 리셋하지 않는다 — 날짜 기준) */
    if (fwTodayKst() !== cakeDayKey) myLitCandles = 0;
    /* 2026-12-18 윤승 님 — "촛불수는 인당 5개까지" (예전 3개 → 5개) */
    if (myLitCandles >= CAKE_MY_MAX) {
      toast('🕯️ 오늘 촛불은 최대 5개까지만 꽂을 수 있어요 🕯️', 2400);
      return;
    }
    const before = CAKE_FX.count || 0;
    const nextCnt = (before >= CAKE_FX.max) ? CAKE_FX.max : (before + 1);
    if (nextCnt <= before) {
      /* 이미 72개 다 켜져 있으면 새로 켜지지 않고 기존 안내만 */
      setCakeCandles(nextCnt);
      return;
    }
    myLitCandles += 1;
    myCandlesSave();
    setCakeCandles(nextCnt);
    pushCakeCandleRemote();
    broadcast('cake-candles', { count: nextCnt });
    try { window.__trackClick('candle'); } catch (_) {}
  });
}
if (ctxCakePhoto) {
  ctxCakePhoto.addEventListener('click', (e) => {
    e.stopPropagation();
    openPhoto();
  });
}
/* 매시 21분(:21) 촛불 72개 자동 점등 (생일 모드) → 21분이 끝나면(:22) 자동 소등
   2026-12-19 윤승 님 — "촛불은 21분끝날때 자동으로 꺼지게" · "촛불도 자동으로 하루마다 0개로 리셋"
   2026-12-20 윤승 님 — ":21 되면 촛불 다 켜지고 꺼지잖아. 아예 다 0이 되는 게 아니라, 그 직전에
     있었던 사람들이 다들 켠 촛불 수만큼은 유지되게 해 줘."
   · bday21PreCount: 평소(mm !== 21)에 켜져 있던 촛불 수 = 사람들이 실제로 켠 촛불 수.
     :21 이벤트가 끝나는 순간(mm !== 21)에는 이 수만큼만 남기고, 이벤트로 임시로 채웠던
     나머지(72 - preCount) 촛불만 끈다(다른 밤비에게 broadcast 하지 않음 — 각자 자기 화면에서
     같은 시각에 처리).
   · :21 도중 새로고침이 되어도 유지 수가 사라지지 않도록 이번 시간대(key)와 함께
     sessionStorage 에도 적어 둔다.
   · KST 자정이 지나 날짜가 바뀌면 1인 촛불 카운트(myLitCandles)와 켜져 있는 촛불을 0으로 리셋. */
let lastBday21Key = '';
let lastBday21OffKey = '';
/* 2026-12-21 00:00 생일 자정 대형 불꽃놀이 1회 가드 — 새로고침으로 같은 25초 안에 다시 터지지 않게 세션에도 기록 */
const BDAY_MIDNIGHT_FW_KEY = '2026-12-21';
const BDAY_MIDNIGHT_FW_SS = 'wc_bday_midnight_fw_v1';
let lastBdayMidnightFwKey = '';
try { lastBdayMidnightFwKey = sessionStorage.getItem(BDAY_MIDNIGHT_FW_SS) || ''; } catch (e) {}
/* 2026-12-21 22:00~22:02:59 KST 에딧 상영회 3분간 대형 불꽃놀이 — 8초마다 1웨이브 */
let lastScreeningFwSlot = -1;
let cakeDayKey = fwTodayKst();
let bday21PreCount = 0;
let bday21Restore = null;
const BDAY21_SS_KEY = 'wc_bday21_restore_v1';
function bday21SaveRestore(key, count) {
  const c = Math.max(0, Math.min(CAKE_FX.max, count | 0));
  bday21Restore = { key, count: c };
  try { sessionStorage.setItem(BDAY21_SS_KEY, JSON.stringify(bday21Restore)); } catch (e) {}
}
function bday21GetSaved(key) {
  if (bday21Restore && bday21Restore.key === key) return bday21Restore.count;
  try {
    const o = JSON.parse(sessionStorage.getItem(BDAY21_SS_KEY) || 'null');
    if (o && o.key === key) {
      bday21Restore = { key, count: Math.max(0, Math.min(CAKE_FX.max, o.count | 0)) };
      return bday21Restore.count;
    }
  } catch (e) {}
  return null;
}
setInterval(() => {
  if (!state.started || state.intro) return;
  /* 매일 KST 자정 — 촛불·1인 촛불 카운트 0으로 리셋 */
  const today = fwTodayKst();
  if (today !== cakeDayKey) {
    cakeDayKey = today;
    myLitCandles = 0;
    myCandlesSave(today);
    bday21PreCount = 0;
    bday21Restore = null;
    try { sessionStorage.removeItem(BDAY21_SS_KEY); } catch (e) {}
    if ((CAKE_FX.count || 0) > 0) setCakeCandles(0, { toast: false });
    paintCakeBtn();
    loadCakeCandlesRemote();      // 새 날짜(KST)의 서버 촛불 수 불러오기 (보통 0개)
  }
  if (!BDAY.applied) return;
  const kst = new Date(Date.now() + 9 * 3600 * 1000);
  const hh = kst.getUTCHours();
  const mm = kst.getUTCMinutes();
  const key = `${kst.getUTCFullYear()}-${kst.getUTCMonth() + 1}-${kst.getUTCDate()}-${hh}`;
  /* 2026-12-21 22:00~22:02:59 KST — 에딧 상영회 오픈 3분간 대형 불꽃놀이 연속 발사 */
  if (!state.inCabin && !state.intro) {
    const sY = kst.getUTCFullYear(), sM = kst.getUTCMonth() + 1, sD = kst.getUTCDate(), sS = kst.getUTCSeconds();
    if (sY === 2026 && sM === 12 && sD === 21 && hh === 22 && mm < 3) {
      const slot = Math.floor((mm * 60 + sS) / 8);
      if (lastScreeningFwSlot !== slot) {
        const firstScreening = lastScreeningFwSlot < 0;
        lastScreeningFwSlot = slot;
        window.__screeningFwSlot = slot;
        launchBirthdayGrandFireworks(firstScreening
          ? { toastText: '🎬 22:00 밤비즈 에딧 상영회 오픈! 3분간 축하 불꽃놀이가 터져요! 🎆' }
          : { quiet: true });
      }
    }
  }
  /* 2026-12-20 윤승 님 — "자정한번만": 매시 정각이 아니라 12/21 00:00(00:00:00~00:00:25)에 딱 1회 */
  if (!state.inCabin && lastBdayMidnightFwKey !== BDAY_MIDNIGHT_FW_KEY) {
    const year = kst.getUTCFullYear();
    const month = kst.getUTCMonth() + 1;
    const date = kst.getUTCDate();
    const ss = kst.getUTCSeconds();
    if (year === 2026 && month === 12 && date === 21 && hh === 0 && mm === 0 && ss <= 25) {
      lastBdayMidnightFwKey = BDAY_MIDNIGHT_FW_KEY;
      try { sessionStorage.setItem(BDAY_MIDNIGHT_FW_SS, BDAY_MIDNIGHT_FW_KEY); } catch (e) {}
      launchBirthdayGrandFireworks();
    }
  }
  if (mm === 21 && lastBday21Key !== key) {
    lastBday21Key = key;
    /* :21 직전(평소)에 사람들이 켜 둔 촛불 수를 기억한다 (:22 에 이 수만큼 남긴다) */
    if (bday21GetSaved(key) == null) bday21SaveRestore(key, bday21PreCount);
    setCakeCandles(CAKE_FX.max, { toast: false });
    paintCakeBtn();
    toast(`🕯️ ${String(hh).padStart(2, '0')}:21! 케이크 촛불 ${CAKE_FX.max}개가 한꺼번에 켜졌어요! 다 같이 후— 불어 볼까요? 🎂`, 4000);
  } else if (mm === 21) {
    /* :21 이벤트 중 — 임시로 채운 72개를 '사람들이 켠 촛불 수'로 덮어쓰지 않는다 */
  } else if (lastBday21Key && lastBday21OffKey !== lastBday21Key) {
    /* 21분이 끝나는 순간(:22 등) 한 번만 — 이벤트 직전에 사람들이 켜 둔 촛불 수만큼 남기고
       이벤트로 임시 점등된 나머지 촛불만 끈다 (0으로 돌아가지 않는다 — 2026-12-20 윤승 님)
       "2026-12-19 윤승 님 '촛불꺼질때는 멘트없이'" — 소등 순간의 토스트 없이 조용히. */
    lastBday21OffKey = lastBday21Key;
    const keep = bday21GetSaved(lastBday21Key) ?? 0;
    if ((CAKE_FX.count || 0) !== keep) setCakeCandles(keep, { toast: false });
    bday21PreCount = keep;
    paintCakeBtn();
  } else {
    /* 평소 — 지금 켜져 있는 촛불 수가 '사람들이 켠 촛불 수' */
    bday21PreCount = CAKE_FX.count || 0;
  }
}, 1000);


function adminBusy(id, busy) {
  const el = $(id);
  if (el) el.classList.toggle('ap-busy', !!busy);
}

async function togglePublic(which) {
  const id = which === 'bday' ? 'ap-bday-public' : which === 'pop' ? 'ap-pop-public' : 'ap-con-public';
  const cur = which === 'bday' ? BDAY.on : which === 'pop' ? POP.on : CONC.on;
  const next = !cur;
  adminBusy(id, true);
  try {
    await cfgSave(which === 'bday' ? CFG_KEY.bday : which === 'pop' ? CFG_KEY.pop : CFG_KEY.conc, next);
    if (which === 'bday') BDAY.on = next; else if (which === 'pop') POP.on = next; else CONC.on = next;
    refreshParty();
    toast(next ? '🌍 전체 공개 ON — 오픈 링크에도 적용됐어요' : '전체 공개 OFF — 관리자 화면에만 보여요', 2600);
  } catch (e) {
    toast('저장에 실패했어요 — 잠시 뒤 다시 시도해 주세요', 2600);
  } finally {
    adminBusy(id, false);
  }
}

/* 🎛️ 관리자 실시간 토글 3종 (2026-12-21) — config 행 저장 + broadcast('admin_toggle')
   → 접속 중인 모든 밤비에게 즉시 반영, 새로 입장한 밤비는 cfgSync(초기 1회 + 20초)로 같은 상태를 받는다. */
function toggleAdminSwitch(which) {
  if (!IS_ADMIN) return;
  const btnId = which === 'anon' ? 'ap-anon-toggle' : which === 'gdance' ? 'ap-gdance-toggle' : 'ap-editpub-toggle';
  adminBusy(btnId, true);
  return (async () => {
    try {
      if (which === 'anon') {
        const next = !anonEffectiveNow();
        const date = kstTodayStr();
        await cfgSave(CFG_KEY.anon, `${next ? 'on' : 'off'}@${date}`);
        ANON_OV.set = true; ANON_OV.on = next;
        refreshParty();
        broadcast('admin_toggle', { k: 'anon', on: next, date });
      } else if (which === 'gdance') {
        const next = !GD.on;
        const startedAt = next ? Date.now() : 0;
        const baseStyle = next ? Math.floor(Math.random() * 3) : 0;
        await cfgSave(CFG_KEY.gdance, next ? `on:${baseStyle}:${startedAt}` : 'off');
        GD.on = next; GD.startedAt = startedAt; GD.baseStyle = baseStyle;
        refreshParty();
        broadcast('admin_toggle', { k: 'gdance', on: next, startedAt, baseStyle });
      } else if (which === 'editpub') {
        const next = !EDIT_PUB;
        await cfgSave(CFG_KEY.editpub, next ? 'on' : 'off');
        EDIT_PUB = next;
        applyEditPublic();
        refreshParty();
        broadcast('admin_toggle', { k: 'editpub', on: next });
        toast(next ? `🎤 팬콘 채널 일반 공개 ON — 일반 링크에서도 팬콘 ${TV_EDIT_CHANNELS.length}편이 보여요` : '🎤 팬콘 채널 일반 공개 OFF — 관리자에게만 보여요', 2600);
      }
    } catch (e) {
      toast('저장에 실패했어요 — 잠시 뒤 다시 시도해 주세요', 2600);
    } finally {
      adminBusy(btnId, false);
    }
  })();
}

/* 다른 접속자(관리자)가 누른 실시간 토글을 받는다 */
function handleAdminToggleBroadcast(p) {
  if (!p || !p.k) return;
  if (p.k === 'anon') {
    if (p.date && p.date !== kstTodayStr()) return;      // 오늘(KST) 날짜 토글만
    ANON_OV.set = true; ANON_OV.on = !!p.on;
    refreshParty();
  } else if (p.k === 'gdance') {
    GD.on = !!p.on;
    GD.startedAt = Number(p.startedAt) || (GD.on ? Date.now() : 0);
    GD.baseStyle = ((Number(p.baseStyle) || 0) % 3 + 3) % 3;
    refreshParty();
  } else if (p.k === 'editpub') {
    const was = EDIT_PUB;
    EDIT_PUB = !!p.on;
    applyEditPublic();
    if (was !== EDIT_PUB) toast(EDIT_PUB ? '🎤 팬콘 채널이 공개됐어요 — 🎤 팬콘 탭에서 볼 수 있어요' : '🎤 팬콘 채널이 닫혔어요', 2600);
    refreshParty();
  }
}

function wireAdmin() {
  if (!IS_ADMIN) return;
  document.body.classList.add('is-admin');
  const panel = $('admin-panel');
  const fab = $('admin-fab');
  const openPanel = (on) => {
    if (!panel) return;
    panel.classList.toggle('open', on);
    if (fab) fab.classList.toggle('on', on);
  };
  const closeBtn = $('ap-close');
  if (closeBtn) closeBtn.addEventListener('click', () => openPanel(false));
  if (fab) fab.addEventListener('click', () => openPanel(!panel.classList.contains('open')));
  const b = (id) => $(id);
  if (b('ap-con-preview')) b('ap-con-preview').addEventListener('click', () => { CONC.preview = !CONC.preview; refreshParty(); });
  if (b('ap-con-public')) b('ap-con-public').addEventListener('click', () => togglePublic('conc'));
  if (b('ap-pop-preview')) b('ap-pop-preview').addEventListener('click', () => { POP.preview = !POP.preview; refreshParty(); });
  if (b('ap-pop-public')) b('ap-pop-public').addEventListener('click', () => togglePublic('pop'));
  if (b('ap-xmas-preview')) b('ap-xmas-preview').addEventListener('click', () => { XMAS.preview = !XMAS.preview; refreshParty(); });
  if (b('ap-anon-toggle')) b('ap-anon-toggle').addEventListener('click', () => toggleAdminSwitch('anon'));
  if (b('ap-gdance-toggle')) b('ap-gdance-toggle').addEventListener('click', () => toggleAdminSwitch('gdance'));
  if (b('ap-editpub-toggle')) b('ap-editpub-toggle').addEventListener('click', () => toggleAdminSwitch('editpub'));
  const popBtn = b('popcorn-btn');
  if (popBtn) popBtn.addEventListener('click', (e) => { e.stopPropagation(); popcornNibble(); });
  const stickBtn = b('lightstick-btn');
  if (stickBtn) stickBtn.addEventListener('click', (e) => { e.stopPropagation(); lightstickShake(); });
  if (b('ap-concert-go')) b('ap-concert-go').addEventListener('click', () => { if (!CONC.applied) { CONC.preview = true; refreshParty(); } enterConcertHall(); });
  openPanel(true);
  paintAdmin();
}
setInterval(() => { try { refreshParty(); } catch (e) {} }, 15000);

/* 콘서트장 버튼 · 곡 시트 · 응원봉 */
(function wireConcertUI() {
  const stickBtn = $('lightstick-btn');
  if (stickBtn) {
    stickBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); });
    stickBtn.addEventListener('click', (e) => { e.stopPropagation(); lightstickShake(); });
  }
  const popBtn = $('popcorn-btn');
  if (popBtn) {
    popBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); });
    popBtn.addEventListener('click', (e) => { e.stopPropagation(); popcornNibble(); });
  }
  const cakeBtn = $('cake-eat-btn');
  if (cakeBtn) {
    cakeBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); });
    cakeBtn.addEventListener('click', (e) => { e.stopPropagation(); eatBirthdayCake(); });
  }
  const btn = $('concert-btn');
  if (btn) btn.addEventListener('click', () => { if (CONC.inHall) leaveConcertHall(); else enterConcertHall(); });
  const songBtn = $('concert-song-btn');
  if (songBtn) songBtn.addEventListener('click', openConcertSheet);
  const csClose = $('cs-close');
  if (csClose) csClose.addEventListener('click', closeConcertSheet);
  const sheet = $('concert-sheet');
  if (sheet) sheet.addEventListener('click', (e) => { if (e.target === sheet) closeConcertSheet(); });
  const prev = $('cs-prev');
  if (prev) prev.addEventListener('click', () => concertPlay(CONC.idx - 1));
  const next = $('cs-next');
  if (next) next.addEventListener('click', () => concertPlay(CONC.idx + 1));
  const play = $('cs-play');
  if (play) play.addEventListener('click', concertTogglePlay);

  /* 무대 전광판 채널 조종 UI */
  const tvBtn = $('concert-tv-btn');
  if (tvBtn) tvBtn.addEventListener('click', openConcertTvSheet);
  const ctvClose = $('ctv-close');
  if (ctvClose) ctvClose.addEventListener('click', closeConcertTvSheet);
  const tvSheet = $('concert-tv-sheet');
  if (tvSheet) tvSheet.addEventListener('click', (e) => { if (e.target === tvSheet) closeConcertTvSheet(); });
  const ctvPrev = $('ctv-prev');
  if (ctvPrev) ctvPrev.addEventListener('click', () => {
    if (world.concertScreen) { world.concertScreen.step(-1); paintConcertTvUI(); }
  });
  const ctvNext = $('ctv-next');
  if (ctvNext) ctvNext.addEventListener('click', () => {
    if (world.concertScreen) { world.concertScreen.step(1); paintConcertTvUI(); }
  });
  const ctvSound = $('ctv-sound');
  if (ctvSound) ctvSound.addEventListener('click', () => {
    if (!world.concertScreen) return;
    const nextMuted = !world.concertScreen.muted;
    concSoundByUser = nextMuted;
    world.concertScreen.setMuted(nextMuted);
    if (!nextMuted) {
      try { if (CONC.audio) CONC.audio.pause(); } catch (e) {}
      if (audio) { audio.muted = true; try { audio.pause(); } catch (e) {} }
      if (musicOn) CONC.resumeBgm = true;
    }
    paintConcertTvUI();
  });
})();

/* 처음 한 번 + 20초마다 공개 스위치 확인 (관리자 미리보기 중에는 덮어쓰지 않는다) */
let cfgTimer = null;
async function cfgSync(initial) {
  try {
    const c = await cfgLoad();
    let changed = false;
    if (c.bday !== BDAY.on) { BDAY.on = c.bday; changed = true; }
    if (c.conc !== CONC.on) { CONC.on = c.conc; changed = true; }
    if (c.pop !== undefined && c.pop !== POP.on) { POP.on = c.pop; changed = true; }
    /* 🎭 익명 가면무도회 override (오늘 날짜만) */
    const ovSet = c.anonOv !== null;
    const ovOn = ovSet ? !!c.anonOv : false;
    if (ovSet !== ANON_OV.set || (ovSet && ovOn !== ANON_OV.on)) { ANON_OV.set = ovSet; ANON_OV.on = ovOn; changed = true; }
    /* 💃 전원 군무 상태 */
    const g = c.gdance || { on: false, baseStyle: 0, startedAt: 0 };
    if (g.on !== GD.on || (g.on && (g.startedAt !== GD.startedAt || g.baseStyle !== GD.baseStyle))) {
      GD.on = g.on; GD.startedAt = g.startedAt; GD.baseStyle = g.baseStyle; changed = true;
    }
    /* 🎬 에딧 채널 일반 공개 */
    if (!!c.editpub !== !!EDIT_PUB) { EDIT_PUB = !!c.editpub; changed = true; }
    if (changed || initial) refreshParty();
    else applyEditPublic();       // 보류해 둔 에딧 채널 tv_sync(pendingEditSync)가 있으면 이어서 처리
  } catch (e) {
    if (initial) refreshParty();
  }
}
function cfgStart() {
  cfgSync(true);
  if (cfgTimer) clearInterval(cfgTimer);
  cfgTimer = setInterval(() => { if (!document.hidden) cfgSync(false); }, 20000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) cfgSync(false); });
}

/* 검증용 훅 */
window.__party = {
  BDAY, CONC, POP, refreshParty, enterConcertHall, leaveConcertHall, concertPlay,
  /* 2026-12-21 — 관리자 실시간 토글 3종 검증용 */
  GD, ANON_OV, toggleAdminSwitch, handleAdminToggleBroadcast, applyEditPublic, anonEffectiveNow,
  editPubOn: () => !!EDIT_PUB, autoAnonNow,
  editRestartAt: EDIT_RESTART_AT, editRestartDone: () => editRestartDone, pendingEditSync: () => pendingEditSync,
  concertTogglePlay, openConcertSheet, closeConcertSheet, cfgSync, togglePublic,
  popcornNibble, applyPopcorn,
  LIGHT, lightstickShake, applyLightstick, setPetLightstick, paintLightsticks,
  isAdmin: () => IS_ADMIN,
  /* 2026-12-14 검증용 — 촛불·폭죽·눈하트 */
  setCakeCandles, cakeCandlesLit, launchFireworks, launchBirthdayGrandFireworks, FIREWORK: FW, CAKE_FX,
  /* 2026-12-20 — 12/21 00:00 생일 자정 피날레 검증용 */
  triggerMidnightFireworks: () => launchBirthdayGrandFireworks(),
  triggerHourFireworks: () => launchBirthdayGrandFireworks(),
  bdayMidnightFwKey: () => lastBdayMidnightFwKey,
  npcCakeState: () => (window.__WT && window.__WT.npcCakeState ? window.__WT.npcCakeState() : null),
  cakeState: () => ({ count: CAKE_FX.count, lit: CAKE_FX.lit, myLit: myLitCandles, dayKey: cakeDayKey, last21: lastBday21Key, last21Off: lastBday21OffKey, pre21: bday21PreCount, restore21: bday21Restore ? bday21Restore.count : null, serverDay: cakeServerDay, serverCount: cakeServerCount, serverLoaded: cakeServerLoaded }),
  loadCakeCandlesRemote,
  heartSnowActive, pickHeartSpecies, tapSnowDuckGround, spawnSnowDuck,
};

wireAdmin();
cfgStart();

/* 케이크 앞/무대 위에서 안내 (탭하면 콘서트장으로) */
function nearBirthdayCake() {
  if (!(world.birthdayCakeOn && world.birthdayCakePos)) return false;
  return dist2(player.pos, world.birthdayCakePos) < (world.cakeNearR || 7.5);
}

/* 🍰 케이크 먹기 버튼(#cake-eat-btn) 표시 조건 — 2026-12-19 윤승 님 "케이크먹기 버튼은 케이크근처에서만 활성화"
   생일 모드가 켜진 야외 광장에서, 케이크 근처(nearBirthdayCake)에 있을 때만 보여 준다.
   (콘서트장 안·오두막 안·인트로에서는 숨김, 🎆 폭죽 버튼은 이 조건과 달리 항상 표시) */
function cakeEatBtnVisible() {
  return !!(BDAY.applied && !state.intro && !state.inCabin && !window.__concInHall && nearBirthdayCake());
}

/* ------------------------------------------------------------------ 테스트용 훅 */
window.__WT = {
  player, state, world, view, camera, scene, renderer, deer, roast, ride, rudRide,
  danceState: dance,
  mountRudolph, unmountRudolph, nearestRudolphSled, exitAnyRide,
  /* 🦌 2026-12-17 루돌프 등 말타기 · 2인 동승 비행 검증용 */
  rudMountTarget, rudFlightFor, rudFlightPose, rudPathSample, updateSledFlights,
  npcRide, npcRideMount, npcRideDismount,
  npcRideState: () => ({
    on: npcRide.on, sled: npcRide.sled ? npcRide.sled.idx : -1,
    seat: npcRide.on ? (() => { const v = new THREE.Vector3(); sledSeatWorld(npcRide.sled, 2, v);
      return { x: +v.x.toFixed(2), y: +v.y.toFixed(2), z: +v.z.toFixed(2) }; })() : null,
    npc: npc.root ? { x: +npc.root.position.x.toFixed(2), y: +npc.root.position.y.toFixed(2), z: +npc.root.position.z.toFixed(2),
      kind: npc.kind, mode: npc.mode, bubbles: bubbles.filter((b) => b.host === npc.root).length,
      label: !!(npc.label && npc.label.visible) } : null,
    ground: npc.root ? +groundHeight(npc.root.position.x, npc.root.position.z).toFixed(2) : null,
  }),
  setRudSeat: (seat, x, y, z) => { RUD_SEAT_LOCAL[(seat === 2 ? 1 : 0)].set(x, y, z); },
  rudState: () => ({
    active: rudRide.active, seat: rudRide.seat,
    sled: rudRide.sled ? rudRide.sled.idx : -1,
    t: +(rudRide.t || 0).toFixed(2), total: RUD_TOTAL,
    pos: { x: +player.pos.x.toFixed(2), y: +player.pos.y.toFixed(2), z: +player.pos.z.toFixed(2) },
    ground: +groundHeight(player.pos.x, player.pos.z).toFixed(2),
    pathLen: rudPathBuild().len,
    sleds: (world.sleds || []).map((s, i) => ({
      i, riding: !!s.riding,
      fly: rudFlights[i] ? { on: rudFlights[i].active, t: +rudFlights[i].t.toFixed(2) } : null,
      pos: { x: +s.group.position.x.toFixed(2), y: +s.group.position.y.toFixed(2), z: +s.group.position.z.toFixed(2) },
      seats: rudSeats[i] ? { 1: !!rudSeatOwner(i, 1), 2: !!rudSeatOwner(i, 2) } : null,
    })),
    riders: [...others.values()].filter((a) => a.rud).map((a) => ({
      id: String(a.id), nick: a.nick, sled: a.rud.i, seat: a.rud.s,
      pos: { x: +a.root.position.x.toFixed(2), y: +a.root.position.y.toFixed(2), z: +a.root.position.z.toFixed(2) },
    })),
  }),
  others, roster, ornamentList,
  /* 2026-12-12 — 장한음 NPC 검증용 (위치·반응 상태·직접 반응 요청) */
  npc,
  npcB,
  npcPose,
  npcDanceVis,
  npcState: () => (npc.root ? {
    x: +npc.root.position.x.toFixed(2), y: +npc.root.position.y.toFixed(2), z: +npc.root.position.z.toFixed(2),
    scale: +npc.root.scale.x.toFixed(3), yaw: +npc.yaw.toFixed(3), homeYaw: +npc.homeYaw.toFixed(3),
    waveT: +npc.waveT.toFixed(2), danceT: +npc.danceT.toFixed(2),
    waveCd: +npc.waveCd.toFixed(2), danceCd: +npc.danceCd.toFixed(2),
    pending: npc.reactKind || '', labelY: npc.label ? +npc.label.position.y.toFixed(2) : null,
    bubbles: bubbles.filter((b) => b.host === npc.root).length,
    kind: npc.kind, sitting: !!npc.sitting, mode: npc.mode,
    lastThrow: npc.lastThrow || null, snowInHand: !!(npc.deer && npc.deer.snowInHand && npc.deer.snowInHand.visible),
  } : null),
  npcBrain: () => ({
    phase: npcB.phase, act: npcB.act, t: +npcB.t.toFixed(2), dur: +npcB.dur.toFixed(2),
    travel: npcB.travelKind, buddy: npcB.hasBuddy ? String(npcB.buddyId) : null,
    socialCd: +(npcB.socialCd / 1000).toFixed(1), seat: !!npcB.seat, jump: !!npcB.jump,
    duel: npcSfOpponent(), duckwar: npcDkOpponent(),
    onCake: !!npcB.onCake, cakeUp: !!npcB.cakeUp, cakeT: +(npcB.cakeT || 0).toFixed(2), cakeDur: +(npcB.cakeDur || 0).toFixed(2), cakeTopCd: +(npcB.cakeTopCd || 0).toFixed(1),
  }),
  /* 🎂 2026-12-20 — 장한음 케이크 연출 검증용 */
  npcCakeMode: () => npcCakeMode(),
  npcCakeInfo: () => npcCakeInfo(),
  npcCakeSpots: () => npcCakeSpots().map((s) => ({ x: +s.x.toFixed(2), z: +s.z.toFixed(2), d: world.birthdayCakePos ? +Math.hypot(s.x - world.birthdayCakePos.x, s.z - world.birthdayCakePos.z).toFixed(2) : null })),
  npcCakeFoot: () => { const f = npcCakeFoot(); return f ? { x: +f.x.toFixed(2), z: +f.z.toFixed(2) } : null; },
  npcCakeBeginClimb: () => npcCakeBeginClimb(),
  npcCakeBeginDescend: () => npcCakeBeginDescend(),
  npcCakeState: () => ({
    mode: npcCakeMode(), onCake: !!npcB.onCake, phase: npcB.phase, act: npcB.act,
    cakeUp: !!npcB.cakeUp, cakeT: +(npcB.cakeT || 0).toFixed(2), cakeDur: +(npcB.cakeDur || 0).toFixed(2), topCd: +(npcB.cakeTopCd || 0).toFixed(1),
    stayRemain: npcB.cakeStayUntil ? +Math.max(0, (npcB.cakeStayUntil - performance.now()) / 1000).toFixed(1) : 0,
    stayUntil: npcB.cakeStayUntil || 0, yaw: +(npc.yaw || 0).toFixed(3), faceT: +(npc.faceT || 0).toFixed(2), targetYaw: +(npc.targetYaw || 0).toFixed(3),
    topSafeR: +npcCakeTopSafeR().toFixed(2),
    crowd: (() => { const c = npcCakeCrowd(35); return c ? { n: c.cnt, x: +c.x.toFixed(2), z: +c.z.toFixed(2) } : null; })(),
    p: npc.root ? { x: +npc.root.position.x.toFixed(2), y: +npc.root.position.y.toFixed(2), z: +npc.root.position.z.toFixed(2) } : null,
    dist: npc.root && world.birthdayCakePos ? +Math.hypot(npc.root.position.x - world.birthdayCakePos.x, npc.root.position.z - world.birthdayCakePos.z).toFixed(2) : null,
    zone: npc.root ? npcInCakeZone(npc.root.position.x, npc.root.position.z) : null,
    cakePos: world.birthdayCakePos ? { x: +world.birthdayCakePos.x.toFixed(1), y: +world.birthdayCakePos.y.toFixed(2), z: +world.birthdayCakePos.z.toFixed(1) } : null,
    cakeOn: !!world.birthdayCakeOn, colliderR: world.cakeColliderR ? +world.cakeColliderR.toFixed(2) : null, nearR: world.cakeNearR ? +world.cakeNearR.toFixed(2) : null,
    lift: npc.root && npcB.onCake ? +npcCakeLift(npc.root.position.x, npc.root.position.z).toFixed(2) : 0,
  }),
  /* QA: 화면 좌표에 톡하면 무엇이 먼저 잡히는지 */
  tapHit: (x, y) => {
    ndc.set((x / window.innerWidth) * 2 - 1, -(y / window.innerHeight) * 2 + 1);
    raycaster.setFromCamera(ndc, camera);
    return raycaster.intersectObjects(scene.children, true).slice(0, 4).map((h) => {
      const names = [];
      let o = h.object;
      while (o) { names.push(o.name || o.type); if (o === npc.root) { names.push('NPC-ROOT'); break; } o = o.parent; }
      return { d: +h.distance.toFixed(2), path: names.join('<') };
    });
  },
  npcStep: (dt) => { elapsed += Math.max(0.001, Math.min(0.1, dt)); updateNpc(Math.max(0.001, Math.min(0.1, dt)), elapsed); },
  npcWalkTo, npcStartHop, npcPointFree,
  npcNavPath, npcNavGrid, npcNavLineClear,
  /* 2026-12-16 — 춤 따라추기 검증용 */
  npcDanceSys: () => ({
    on: npcDance.on, src: npcDance.srcId == null ? 'me' : String(npcDance.srcId),
    style: npcDance.style, phase: npcDance.phase,
    act: npcB.act, dur: +npcB.dur.toFixed(2), t: +npcB.t.toFixed(2),
    danceStyle: npcB.danceStyle, poseKind: npcPose.kind,
    poseDance: +((npcPose.dance) || 0).toFixed(3), danceUp: +((npcPose.danceUp) || 0).toFixed(3),
    visUp: +npcDanceVis.up.toFixed(3), visCyc: +npcDanceVis.cyc.toFixed(2), visSpin: +npcDanceVis.spin.toFixed(3), visStyle: npcDanceVis.style,
    jumping: !!npcPose.jumping,
    rigZ: +(npc.deer && npc.deer.rig ? npc.deer.rig.rotation.z : 0).toFixed(3),
    rigY: +(npc.deer && npc.deer.rig ? npc.deer.rig.rotation.y : 0).toFixed(3),
    rigX: +(npc.deer && npc.deer.rig ? npc.deer.rig.rotation.x : 0).toFixed(3),
    dist: npc.root ? +Math.hypot(npc.root.position.x - player.pos.x, npc.root.position.z - player.pos.z).toFixed(2) : null,
    phaseB: npcB.phase, travel: npcB.travelKind,
  }),
  npcDanceNotice, npcDanceEnd,
  /* 2026-12-18 — ⛸️ 장한음 스케이트 · 🎢 케이크 미끄럼틀 · 🍰 케이크 먹기 · 📺 미니 재생바 검증용 */
  npcSkate, npcSkateStart, npcSkateStop, npcSkatePaths,
  npcSkateState: () => ({
    on: npcSkate.on, i: npcSkate.i, total: npcSkate.total,
    spd: +npcSkate.spd.toFixed(2), lean: +npcSkate.lean.toFixed(2),
    path: npcSkate.path ? npcSkate.path.length : 0,
    pathName: (() => { const pt = npcSkate.path && npcSkate.path[0]; if (!pt) return ''; const s = world.skate;
      return (s && Math.abs(Math.hypot((pt[0] - s.cx) / s.rx, (pt[1] - s.cz) / s.rz) - 0.74) < 0.05) ? 'oval' : 'outer'; })(),
    blades: npcSkate.store.blades.map((b) => b.visible),
    iceAt: !!(npc.root && world.skate && world.skate.iceAt(npc.root.position.x, npc.root.position.z)),
    poseKind: npcPose.kind, cool: Math.round(npcSkate.cool), phase: npcB.phase,
    rigZ: +(npc.deer && npc.deer.rig ? npc.deer.rig.rotation.z : 0).toFixed(3),
    pos: npc.root ? { x: +npc.root.position.x.toFixed(2), y: +npc.root.position.y.toFixed(2), z: +npc.root.position.z.toFixed(2) } : null,
  }),
  CAKE_SLIDE, cakeSlideStart, cakeSlideStop, CAKE_EAT, eatBirthdayCake, setPetCakeSlice,
  cakeSlideState: () => ({
    on: CAKE_SLIDE.on, spd: +CAKE_SLIDE.spd.toFixed(2), t: +CAKE_SLIDE.t.toFixed(2), lean: +CAKE_SLIDE.lean.toFixed(2),
    stair: world.cakeStairInfo ? (() => { const s = world.cakeStairInfo(player.pos.x, player.pos.z); return { inZone: s.inZone, along: +s.along.toFixed(2), perp: +s.perp.toFixed(2), rIn: s.rIn, rOut: s.rOut }; })() : null,
    h: world.cakeSlideHeightAt ? +world.cakeSlideHeightAt(player.pos.x, player.pos.z).toFixed(2) : 0,
    pos: { x: +player.pos.x.toFixed(2), y: +player.pos.y.toFixed(2), z: +player.pos.z.toFixed(2) },
    poseKind: deer && deer.legs ? +deer.legs.L.rotation.x.toFixed(2) : 0,
  }),
  cakeEatState: () => ({
    t: +CAKE_EAT.t.toFixed(2), dur: CAKE_EAT_DUR,
    slice: !!(deer && deer.cakeSlice && deer.cakeSlice.visible),
    sliceSide: (deer && deer.cakeSlice && deer.cakeSlice.userData.side) || null,
    stickSide: (deer && deer.lightstick && deer.lightstick.visible) ? (deer._stickSide || 'R') : null,
    sliceParentHand: !!(deer && deer.cakeSlice && deer.cakeSlice.parent === deer.hand),
    sliceParentHandL: !!(deer && deer.cakeSlice && deer.cakeSlice.parent === deer.handL),
    sliceKids: deer && deer.cakeSlice ? deer.cakeSlice.children.length : 0,
    armX: deer && deer.arms && deer.arms.R ? +deer.arms.R.rotation.x.toFixed(2) : 0,
  }),
  watchBarState: () => {
    const s = watchBarSource();
    return {
      /* 2026-12-19 — 미니 재생바(#watch-bar) 제거: 화면 위 재생바는 항상 없음 */
      show: false, visible: false, watchBarEl: !!document.getElementById('watch-bar'),
      source: s ? { kind: s.kind, ch: s.ch, title: s.title, cur: +s.cur.toFixed(2), dur: +s.dur.toFixed(2), paused: s.paused } : null,
      ctvSeek: (() => { const e = document.getElementById('ctv-seek'); const t = document.getElementById('ctv-time'); return e ? { value: e.value, time: t ? t.textContent : '', open: document.getElementById('concert-tv-sheet').classList.contains('open') } : null; })(),
      tkSeek: (() => { const e = document.getElementById('tk-seek'); const t = document.getElementById('tk-time'); return e ? { value: e.value, time: t ? t.textContent : '', open: !!(tkModalEl && tkModalEl.style.display === 'flex') } : null; })(),
    };
  },
  watchBarSeekTo, concertSeekTo,
  /* 2026-12-18 — 🎚️ 무대 전광판 거리 기반 볼륨 · 🦌 비행 캐롤 · 🤸 미끼롬틀 · ⛸️ NPC 스케이트 상태 */
  concAudioState: () => {
    const scr = world.concertScreen, v = scr && scr.video;
    return {
      target: +concertScreenTargetVol().toFixed(3), vol: +CONC_AUDIO.vol.toFixed(3),
      ctx: CONC_AUDIO.ctx ? CONC_AUDIO.ctx.state : null,
      sharedCtx: !!(CONC_AUDIO.ctx && CONC_AUDIO.ctx === sfxCtx),
      iphoneWebAudio: IS_IPHONE_VOL_LOCKED,
      gain: CONC_AUDIO.gain ? +CONC_AUDIO.gain.gain.value.toFixed(3) : null,
      attached: !!(scr && scr.video && CONC_AUDIO.attached.has(scr.video)),
      playbackRate: v ? +Number(v.playbackRate || 0).toFixed(3) : null,
      preservesPitch: v ? !!v.preservesPitch : null,
      webkitPreservesPitch: v ? ('webkitPreservesPitch' in v ? !!v.webkitPreservesPitch : null) : null,
      videoVol: v ? +Number(v.volume).toFixed(3) : null, paused: v ? v.paused : null, cur: v ? +Number(v.currentTime || 0).toFixed(2) : null,
      muted: scr ? scr.muted : null, inCabin: state.inCabin,
      dist: (() => { const sp = world.concertStagePos || world.concertHallPos; return sp ? +Math.hypot(player.pos.x - sp.x, player.pos.z - sp.z).toFixed(1) : null; })(),
    };
  },
  rudCarolState: () => ({ on: RUD_CAROL.on, timer: !!RUD_CAROL.timer, gain: RUD_CAROL.gain ? 1 : 0, musicOn }),
  fireworkState: () => { const left = fireworkSyncRegen(); const o = fwReadDaily() || {}; const lastTs = Number(o.lastTs) || null;
    return { max: FW_MAX, today: fwTodayKst(), used: FW_MAX - left, rem: left, left, lastTs,
      nextRefillMin: (left < FW_MAX && lastTs) ? Math.max(1, Math.ceil((FW_REGEN_MS - ((Date.now() - lastTs) % FW_REGEN_MS)) / 60000)) : null,
      label: btnFw ? btnFw.textContent : null, title: btnFw ? btnFw.title : null, usedClass: btnFw ? btnFw.classList.contains('used') : null }; },
  midnightFwState: () => ({ key: lastBdayMidnightFwKey, target: BDAY_MIDNIGHT_FW_KEY, rockets: FW.rockets.length, shells: FW.shells.length, sparks: FW.sparks.length, playing: FW.playing }),
  npcActStart, npcAcceptSnowfight, npcAcceptDuckWar, askChallengePlayer,
  npcDuckPropVisible: () => !!(npcDuckProp && npcDuckProp.visible),
  npcReact,
  npcThrowSnowball,
  npcOnHit,
  npcMimic: (kind) => npcStartMimic(kind, player.pos),
  hgRef: () => hg, enterHalliRoom, toggleHalliReady, leaveHalliQueue, joinHalliQueue, doHgFlip, doHgBell, getHgFiveMatch,
  /* 2026-12-11 — 걷기/점프 입력 홀드 검증용 (점프로 소파 넘기 QA가 방향키를 계속 누른 상태를 만든다) */
  keys, stick,
  /* 2026-12-16 — ⛸️ 관리자 스케이트 모드 검증용 */
  SKATE, skateToggle, skateOnIce, doJump, doAxel,
  skateIceAt: (x, z) => (world.skate ? world.skate.iceAt(x, z) : false),
  skateInfo: () => ({
    available: SKATE_AVAILABLE, on: SKATE.on, onIce: skateOnIce(),
    speed: +(player.speed || 0).toFixed(2), turn: +SKATE.turn.toFixed(3),
    trailOn: SKATE.trail.filter((e) => e.on).length,
    blades: SKATE.blades.map((b) => b.visible),
    rootZ: +(deer.root.rotation.z || 0).toFixed(3),
    /* ✨ 피겨복 + 악셀 */
    dress: SKATE.dress ? {
      visible: SKATE.dress.visible, parent: SKATE.dress.parent === deer.rig,
      sequins: SKATE.dressParts ? SKATE.dressParts.sequins.length : 0,
      glits: SKATE.dressParts ? SKATE.dressParts.glits.length : 0,
      sleeves: SKATE.dressParts ? SKATE.dressParts.sleeves.map((s) => s.visible) : [],
      skirtY: SKATE.dressParts ? +SKATE.dressParts.skirt.scale.x.toFixed(3) : 0,
      veilX: SKATE.dressParts ? +SKATE.dressParts.veil.rotation.x.toFixed(3) : 0,
    } : null,
    jumpLv: SKATE.jumpLv, landT: +SKATE.landT.toFixed(3),
    spinT: +SKATE.spinT.toFixed(3), spinRev: SKATE.spinRev, spinRate: +SKATE.spinRate.toFixed(2),
    spinAng: +SKATE.spinAng.toFixed(2), spinDeg: Math.round((SKATE.spinAng * 180) / Math.PI),
    settleT: +SKATE.settleT.toFixed(3), jumpY: +(player.jumpY || 0).toFixed(2), vy: +(player.vy || 0).toFixed(2),
    rootY: +(deer.root.rotation.y || 0).toFixed(2),
    glitFx: goldFx.length + skateFxAliveCount(),
    rinkVisible: world.skate ? world.skate.visible() : false,
    duckHidden: !!world.duckArenaHidden,
    btn: (() => { const b = document.getElementById('skate-btn'); return b ? { show: b.classList.contains('show'), on: b.classList.contains('on'), text: b.textContent } : null; })(),
  }),
  myId,
  teleport(x, z) {
    player.pos.set(x, groundHeight(x, z), z);
    player.baseY = groundHeight(x, z);
    deer.root.position.copy(player.pos);
    view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));
    hideContexts();
    snapCamera();
  },
  throwSnowball, startRoast, finishRoast, startSled, endSled, openDeco, closeDeco, openList, openMemo, openWho, openBuddies, openProfile,
  openTiktok, closeTiktok,
  /* 전광판 앞 소파 검증용 */
  sofaSeats: () => (world.sofaSeats || []).map((s, i) => ({ i, sofa: s.sofa, seat: s.seat, x: +s.pos.x.toFixed(2), y: +s.pos.y.toFixed(2), z: +s.pos.z.toFixed(2), yaw: +s.yaw.toFixed(3) })),
  sofaState: () => ({ outSofa: state.outSofa, outSeat: state.outSeat, sitting: isSittingOutside(), pos: { x: +player.pos.x.toFixed(2), y: +player.pos.y.toFixed(2), z: +player.pos.z.toFixed(2) }, yaw: +player.yaw.toFixed(3) }),
  sitOnSofa: (i) => sitOnSofa(i == null ? nearestSofaSeat(9) : i),
  tapAt: (x, y) => handleTap(x, y),
  nearestSofaSeat: (d) => nearestSofaSeat(d == null ? 3 : d),
  standUp: () => standUpOutside(),
  /* 전광판 검증용 — 채널 선택·화살표·현재 동기화 상태 */
  tvSelect, tvJoin, tvSetSound, loadTvSyncRemote, tvNext, tvPrev, tvBoardTap,
  /* 2026-12-23 pm4 — 오두막 세로형 TV 채널 시트 검증용 */
  verticalTvNow, verticalTvSelect, verticalTvReturnAuto, openVerticalTvSheet, closeVerticalTvSheet,
  framePhotoInfo: () => (world.roomFrames || []).map((f) => ({
    idx: f.userData.frameIdx, cur: f.userData.curPhotoIdx,
    pool: isFanFrameIdx(f.userData.frameIdx) ? 'fan' : 'haneum',
    src: (framePhotoList(f.userData.frameIdx)[f.userData.curPhotoIdx] || {}).src || null,
  })),
  /* 2026-12-23 pm8 — 침대 쪽 액자 2·3 영상 액자 상태(검증용) */
  cabinFrameVideos: () => window.__cabinFrameVideos(),
  cycleCabinFrameVideoPhoto,
  randomizeFramePhoto,
  tvAutoNext, tvNextInGroup, tvStep,
  openTvSheet, closeTvSheet, tvSeekTo,
  tvTileAtUV: (u, v) => (world.tiktokBoard && world.tiktokBoard.tileAtUV ? world.tiktokBoard.tileAtUV(u, v) : -1),
  tvTilePoint() {
    const tb = world.tiktokBoard;
    if (!tb || typeof tb.tileCenterWorld !== 'function') return null;
    const p = tb.tileCenterWorld();
    if (!p) return null;
    const sp = p.clone().project(camera);
    return { x: (sp.x * 0.5 + 0.5) * window.innerWidth, y: (-sp.y * 0.5 + 0.5) * window.innerHeight, z: sp.z };
  },
  /* 전광판 화면이 화면(뷰포트) 어디에 그려지는지 — 검증용 */
  tvScreenRect: () => tkBoardScreenRect(),
  /* 화면 UV 로 어느 영역을 눌렀는지 (좌 20% = 이전 채널, 우 20% = 다음 채널, 가운데 = 재생/일시정지) */
  tvZoneAtUV: (u) => tvZoneAtUV(u),
  tvState: () => ({
    idx: tv.idx, startedAt: tv.startedAt, muted: tv.muted, ready: tv.ready, paused: tv.paused,
    soundByUser: tv.soundByUser, autoplayBlocked: tv.autoplayBlocked,
    bgmPausedByTv: tvBgmPaused, musicOn,
    elapsed: +tvElapsedSec().toFixed(2),
    duration: +tvDuration().toFixed(2),
    currentTime: tvCurEl() ? +Number(tvCurEl().currentTime || 0).toFixed(2) : null,
    playbackRate: tvCurEl() ? +Number(tvCurEl().playbackRate || 0).toFixed(3) : null,
    preservesPitch: tvCurEl() ? !!tvCurEl().preservesPitch : null,
    audibleEls: (tv.els || []).filter((e) => e && !e.muted && !e.paused && Number(e.volume) > 0.01).length,
    videoWidth: tvCurEl() ? tvCurEl().videoWidth : null,
    videoHeight: tvCurEl() ? tvCurEl().videoHeight : null,
    readyState: tvCurEl() ? tvCurEl().readyState : null,
    elPaused: tvCurEl() ? tvCurEl().paused : null,
    textureReady: !!(tv.idx != null && tv.textures[tv.idx] && tv.textures[tv.idx].image === tvCurEl()),
    boardShowsVideo: !!(world.tiktokBoard && world.tiktokBoard.videoOn),
    open: !!(tkModalEl && tkModalEl.style.display === 'flex'),
    seekLabel: tkTimeEl ? tkTimeEl.textContent : null,
    seekValue: tkSeekEl ? Number(tkSeekEl.value) : null,
    seekDragging: tkSeeking,
    screenToneMapped: !!(world.tiktokBoard && world.tiktokBoard.screenMesh && world.tiktokBoard.screenMesh.material && world.tiktokBoard.screenMesh.material.toneMapped),
    decoBtnShown: !!(btnTree && !btnTree.classList.contains('away')),
    channels: TV_CHANNELS.map((c) => ({ n: c.n, cat: tvChannelCat(c), title: c.title, src: c.src, poster: c.poster })),
  }),
  giftNoticeState: () => ({ open: giftNoticeOpen, dismissed: giftNoticeDismissed(), event: GIFT_EVENT }),
  eatMarshmallow, eat, pickOrnamentAt,
  screenOf(obj) {
    const v = new THREE.Vector3();
    obj.getWorldPosition(v);
    v.project(camera);
    return { x: (v.x * 0.5 + 0.5) * window.innerWidth, y: (-v.y * 0.5 + 0.5) * window.innerHeight, z: v.z };
  },
  toggleMusic, snapCamera, focusOrnament, cancelFocus, ornamentWorldPos,
  setNick(n) { if (anonLocked) return; myNick = String(n).slice(0, 12); if (whoNick) whoNick.value = myNick; setMyNickLabel(); rtHello(); },
  getNick: () => myNick,
  getStyle: () => ({ ...myStyleState }),
  setStyle(s) { if (anonLocked) return; myStyleState = normalizeStyle(s); applyMyStyle(); paintCharRow(); },
  getSnow: () => snowCount,
  setSnow(n) { snowCount = clamp(Number(n) || 0, 0, SNOW_MAX); saveSnowCount(); paintSnow(); },
  buildSnowman: buildMySnowman,
  makePlayerSnowman,
  meltMySnowman, pickSnowmanAt,
  spawnSnowDuck, tapSnowDuckGround, trimDucks,
  wave: doWave,
  waveState: wave,
  bubbles,
  showBubble,
  dance: doDance,
  stopDance,
  danceState: dance,
  danceNotes,
  getDanceNotes: () => danceNotes.length,
  savedSnowmen: () => lsLoad(LS_SNOWMEN),
  savedDucks: () => lsLoad(LS_DUCKS),
  restoreMySnow,
  loadRemoteSnow,
  sweepOldSnow,
  pushSnowRemote,
  deleteSnowRemote,
  getOwnerId: () => myOwnerId,
  getKnownSnowIds: () => [...knownSnowIds],
  isSnowRemote: () => snowRemoteOK === true,
  getSnowOwner: (id) => {
    const s = (world.snowmen || []).find((x) => x.snowId === id);
    const d = (world.ducks || []).find((x) => x.duckId === id);
    const r = s || d;
    return r ? { mine: !!r.mine, createdAt: r.createdAt || 0, ownerId: r.ownerId || '' } : null;
  },
  audioDebug: () => ({
    ctx: !!sfxCtx, state: sfxCtx ? sfxCtx.state : null, bus: !!sfxOut,
    latency: sfxCtx ? sfxCtx.baseLatency : null,
    musicOn, musicVol: audio ? audio.volume : null,
    ios: IS_IOS_AUDIO, busGain: sfxOut ? sfxOut.gain.value : null,
  }),
  /* 2026-12-23 pm6 검증용 — 야외 단일 오디오 소스 상태·썰매 비행 LOD·눈사람 산타모자·선물 멘트 */
  outdoorAudioState: () => {
    const scr = world.concertScreen; const v = scr && scr.video;
    return {
      inCabin: !!state.inCabin, inHall: !!CONC.inHall, applied: !!CONC.applied,
      audiblyPreferStage: audiblyPreferStage(), boardChosenByUser: boardSoundChosenByUser(),
      tvAudibleNow: tvAudibleNow(), stageScreenSounding: stageScreenSounding(), stageIsDesignatedSource: stageIsDesignatedSource(),
      bgmMustYield: bgmMustYield(), tvBgmPaused, musicOn, pendingAutoMusic, concSoundByUser, tvMuted: tv.muted, tvSoundByUser: tv.soundByUser,
      concMuted: scr ? !!scr.muted : null, concVideoMuted: v ? !!v.muted : null, concVideoPaused: v ? !!v.paused : null,
      concVol: v ? +(Number(v.volume) || 0).toFixed(2) : null, targetVol: +concertScreenTargetVol().toFixed(2),
      bgm: audio ? { paused: audio.paused, muted: audio.muted } : null,
    };
  },
  flightPerfState: () => ({ ornLodHidden, flightDprLow, ornLayerVisible: !!(world.tree && world.tree.layer && world.tree.layer.visible), pixelRatio: renderer.getPixelRatio() }),
  snowmanHatState: () => {
    const list = (world.snowmen || []).filter((r) => r && r.group).map((r) => {
      const inner = (r.group.children && r.group.children[0] && r.group.children[0].isGroup) ? r.group.children[0] : r.group;
      const h = inner.userData.snowSantaHat;
      return { has: !!h, visible: !!(h && h.visible), meshes: h ? h.children.length : 0, melting: r.melting != null };
    });
    const gs = world.giantSnowman;
    const gi = gs && gs.group ? ((gs.group.children && gs.group.children[0] && gs.group.children[0].isGroup) ? gs.group.children[0] : gs.group) : null;
    const gh = gi && gi.userData.snowSantaHat;
    return { count: list.length, withHat: list.filter((x) => x.has).length, visible: list.filter((x) => x.visible).length, sample: list.slice(0, 4),
      giant: { has: !!gh, visible: !!(gh && gh.visible) }, giantLabelY: gs && gs.label ? +gs.label.position.y.toFixed(2) : null, giantPosY: gs ? +gs.pos.y.toFixed(2) : null };
  },
  xmasGiftMsg: (nick) => xmasGiftMsg(nick),
  /* 🐾 2026-12-23 pm7 검증용 — 콘서트장 동물 관객 3명 상태 */
  concertFansState: () => (CONC.fans || []).map((f) => ({
    species: f.species, visible: !!f.pet.root.visible, colorIdx: f.colorIdx,
    pos: { x: +f.pet.root.position.x.toFixed(2), y: +f.pet.root.position.y.toFixed(2), z: +f.pet.root.position.z.toFixed(2) },
    scale: +f.pet.root.scale.x.toFixed(2),
    santaHat: !!(f.pet._santaHat && f.pet._santaHat.visible),
    santaCape: !!(f.pet._santaCape && f.pet._santaCape.visible),
    white: !!(f.pet._origMats && f.pet._origMats.body && f.pet.body && f.pet.body.material === _whiteKnitMat),
    stick: !!(f.pet.lightstick && f.pet.lightstick.visible),
    stickSide: f.pet._stickSide || null,
    stickRotZ: f.pet.lightstick ? +f.pet.lightstick.rotation.z.toFixed(3) : null,
    armZ: f.pet.arms && f.pet.arms.R ? +f.pet.arms.R.rotation.z.toFixed(3) : null,
    armX: f.pet.arms && f.pet.arms.R ? +f.pet.arms.R.rotation.x.toFixed(3) : null,
    colorHex: (f.pet.lightstick && f.pet.lightstick.userData && f.pet.lightstick.userData.headMat)
      ? '#' + f.pet.lightstick.userData.headMat.emissive.getHexString() : null,
    rigY: f.pet.rig ? +f.pet.rig.position.y.toFixed(3) : null,
  })),
  giveGiftToHaneum: () => giveBirthdayGiftToHaneum(),
  /* 효과음 검증용 — 각 함수를 직접 불러 에러 없이 끝나는지 본다 */
  sfxPlay(name) {
    const fn = {
      jump: playJumpSfx, land: playLandSfx, throw: playThrowSfx, hit: () => playSnowHitSfx(false),
      hitPerson: () => playSnowHitSfx(true), step: () => playStepSfx(1), pop: playPopSfx,
      quack: playQuackSfx, golden: playGoldenSfx, chat: () => playChatSfx(true),
      ui: playUiClickSfx, bell: playSleighBellSfx, door: () => playDoorSfx(false),
      doorClose: () => playDoorSfx(true), sit: () => playSitSfx(false), sitSoft: () => playSitSfx(true),
      roast: playRoastStartSfx, photo: playPhotoSfx, whistle: playWhistleSfx, fly: playFlySfx, eat: playEatSfx,
    }[name];
    if (!fn) return 'unknown:' + name;
    try { fn(); return 'ok'; } catch (e) { return 'err:' + (e && e.message); }
  },
  giftWhistleState: () => ({
    key: gift.key, whistleKey: gift.whistleKey, closed: gift.closed,
    graceMs: GIFT_WHISTLE_GRACE_MS, started: !!state.started, intro: !!state.intro,
    rang: gift.whistleKey === gift.key && !!gift.key,
  }),
  getMySnowmen: () => (world.snowmen || []).filter((s) => s.mine && s.melting == null).length,
  getDucks: () => (world.ducks || []).filter((d) => d.melting == null).length,
  spawnRemoteSnowball,
  snowballs,
  flakes,
  focus: () => ({ active: focus.active, w: focus.w }),
  // 검증용: 렌더 없이 고정 dt 로 게임 로직만 여러 프레임 돌린다
  debugStep(n = 1, dt = 1 / 60) {
    for (let i = 0; i < n; i++) {
      elapsed += dt;
      updatePlayer(dt, elapsed);
      updateSkate(dt, elapsed);
      updateRide(dt);
      updateRudRide(dt, elapsed);
      updateSledFlights(dt);
      updateRoast(dt);
      updateEat(dt);
      updateWave(dt);
      updateBubbles(dt);
      updateDance(dt);
      updateDanceNotes(dt);
      updateSnowballs(dt);
      updateFlakes(dt);
      updateParticles(dt);
      updateGoldFx(dt);
      updateOthers(dt, elapsed);
      updateNpc(dt, elapsed);
      updateContextUI();
      updateCamera(dt);
      updateSkateFx(dt);
      updateGiftBubble();
      world.update(dt, elapsed, player.pos, camera.position);
    }
  },
  ready: true,
  coverApi: () => ({ scene, camera, world, renderer, buildPet, groundHeight, player, others, showHaneumSiPopup }),
  isRealtime: () => rtJoined,
  rt: () => ({ joined: rtJoined, others: others.size, roster: roster.size }),
  /* 2026-12-23 pm7 — pos 대역폭 통계(보낸 횟수·건너뜀·keepalive·보낸 바이트) */
  rtPosStats: () => ({ ...rtPosStat, lastAt: rtPosLast.at, keepaliveMs: RT_POS_KEEPALIVE_MS, posMs: RT_POS_MS }),
  /* 검증용: 실시간 수신 경로에 가짜 브로드캐스트 메시지를 넣는다 */
  feedRt: (event, payload, id) => handleRt({
    event: 'broadcast',
    payload: { event, payload: { id: id || 'wtTESTBUDDY', ...payload } },
  }),
  addTestOrnament(item) {
    const it = parseRow({ ...item, id: item.id || 'test-' + Date.now(), created_at: new Date().toISOString() });
    addToTree(it, true);
    return it;
  },
  /* 정각 선물찾기 검증용 */
  giftState: () => ({
    event: GIFT_EVENT,
    key: gift.key,
    found: [...gift.found],
    boxes: (world.giftBoxes || []).length,
    boxList: (world.giftBoxes || []).map((b) => ({
      idx: b.idx,
      taken: !!b.taken,
      hidden: !!b.hidden,
      visible: !!(b.group && b.group.visible),
      glowVisible: !!(b.glow && b.glow.visible),
    })),
    boxesHidden: !!world.giftBoxesHidden,
    winners: gift.winners.length,
    closed: gift.closed,
    claimed: gift.claimed,
    whistleKey: gift.whistleKey,
    whistleRang: gift.whistleKey === gift.key && !!gift.key,
    goldLeft: Math.max(0, gift.goldUntil - Date.now()),
    spots: GIFT_SPOTS,
    hud: gift.hudEl ? gift.hudEl.textContent : '',
    hudHidden: !!gift.hudHidden,
    hudRect: gift.hudEl ? (() => {
      const r = gift.hudEl.getBoundingClientRect();
      return { x: r.x, y: r.y, w: r.width, h: r.height, visible: r.width > 0 && r.height > 0 };
    })() : null,
  }),
  giftSpots: () => GIFT_SPOTS,
  /* 황금 눈사람·황금 눈오리 검증용 */
  goldState: () => ({
    goldBuff: isGoldBuff(),
    goldRound: goldBuffRoundKey(),
    goldRoundUsed: goldRoundUsed(goldBuffRoundKey()),
    goldRounds: goldRoundUsedRounds(),
    live: (world.snowmen || []).filter((s) => s.melting == null && s.mine).length,
    goldSnowmen: (world.snowmen || []).filter((s) => s.melting == null && s.mine && s.gold).length,
    ducks: (world.ducks || []).filter((d) => d.melting == null && d.mine).length,
    goldDucks: (world.ducks || []).filter((d) => d.melting == null && d.mine && d.gold).length,
    goldDucksAll: (world.ducks || []).filter((d) => d.melting == null && d.gold).length,
    ducksAll: (world.ducks || []).filter((d) => d.melting == null).length,
    caps: { snowman: GOLD_SNOWMAN_MAX, duck: DUCK_CAP },
    stats: { ...profileStats },
  }),
  giftBubbleState: () => {
    const el = ctxGift;
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return {
      shown: !!el._shown, on: el.classList.contains('show'), idx: el._lastIdx,
      left: el.style.left, top: el.style.top, x: r.x, y: r.y, w: r.width, h: r.height,
      display: getComputedStyle(el).display,
    };
  },
  giftCollect: (idx) => collectGiftBox(idx),
  giftNearest: () => { const b = nearestGiftBox(999); return b ? b.idx : -1; },
  giftResetLocal: () => { gift.found = new Set(); gift.claimed = false; gift.lastHud = ''; saveGiftFound(); buildGiftBoxes(); paintGiftHud(); },
  giftSetup: (force) => setupGiftRound(!!force),
  giftClaim: () => claimGiftWin(),
  giftFetchWinners: () => fetchGiftWinners(),
  giftGrantTest: (sec = 60) => {
    gift.goldUntil = Date.now() + Math.min(GIFT_GOLD_MS, sec * 1000);
    try { localStorage.setItem(LS_GIFT_GOLD, String(gift.goldUntil)); } catch (e) {}
    gift.lastHud = '';
    paintGiftHud();
    paintGoldSnowBtn();
    return gift.goldUntil;
  },
};

/* ------------------------------------------------------------------ 📸 사진 찍기 */
/* 3D 캔버스만 찍어 폴라로이드 한 장으로 — HUD 는 하나도 담기지 않는다.
   preserveDrawingBuffer 없이 쓰려면 renderer.render 직후 같은 작업에서 바로 toDataURL 을 불러야 한다. */
const PHOTO_CFG = {
  wordmark: 'WINTER DAYDREAM',
  filenameBase: 'winter-daydream',
  shareTitle: 'Winter Daydream',
};
const PHOTO_FONT = "'Galmuri11', 'Apple SD Gothic Neo', 'AppleSDGothicNeo-Regular', system-ui, sans-serif";

const photoSheetEl = document.getElementById('photo');
const photoImgEl = document.getElementById('photo-img');
const photoMemoEl = document.getElementById('photo-memo');
const photoMemoCountEl = document.getElementById('photo-memo-count');
const photoSaveEl = document.getElementById('photo-save');
const photoShareEl = document.getElementById('photo-share');
const photoCloseEl = document.getElementById('photo-close');
const photoFlashEl = document.getElementById('photo-flash');
const photoBtn = document.getElementById('btn-photo');
const photoBoxEl = document.querySelector('.photo-box');

const photoComp = document.createElement('canvas');   // 저장용 합성 캔버스 (사진 + 폴라로이드 여백 + 메모)
let photoSrcImg = null;      // 방금 찍은 장면 이미지
let photoStamp = '';         // 2026.12.08
let photoFileName = 'winter-daydream.png';
let photoComposeTimer = 0;
let photoSavingNow = false;
/* 한음시(00:21/12:21)에 찍은 사진인지 — openPhoto() 시점의 haneumSiActive 스냅샷.
   메모를 치는 사이 한음시가 끝나도 배너가 사라지지 않게 photoCompose 는 이 값만 본다. */
let photoHaneumSi = null;    // null 아니면 { hour: '00' | '12' }

function photoPad2(n) { return n < 10 ? '0' + n : '' + n; }

function photoSheetOpen() {
  const el = document.getElementById('photo');
  return !!el && el.classList.contains('open');
}

/* 아이폰 키보드가 올라오면 미리보기·버튼이 가려지지 않게 카드를 살짝 올린다 */
function photoFitForKeyboard() {
  if (!photoBoxEl || !photoSheetOpen()) return;
  let up = 0;
  const vv = window.visualViewport;
  if (vv) {
    const covered = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
    up = covered > 40 ? Math.min(covered * 0.75, 240) : 0;
  }
  photoBoxEl.style.transform = up ? `translateY(-${Math.round(up)}px)` : '';
}
if (window.visualViewport) {
  window.visualViewport.addEventListener('resize', photoFitForKeyboard);
  window.visualViewport.addEventListener('scroll', photoFitForKeyboard);
}

/* 현재 프레임을 PNG dataURL 로 — render 직후 동기 호출.
   2026-12-19 윤승 님 — "폴라로이드도 왜 여기서만 잘안돼" · "지금 있는배경그대로 해야지" → 배경·카메라 구도 강제 변경 제거.
   2026-12-23 윤승 님 지시 — "폴라찍을때 화면그댜러찍혀야지" / "얼굴방향이달라짐":
   · 캐릭터(deer.root.rotation.y)를 카메라 쪽으로 강제 회전시켰다가 되돌리던 freeStand 분기를 없앴다.
   · 2026-12-23 윤승 님 지시 — 캐릭터 얼굴 방향까지 화면 그대로 캡처 (지금 보고 있는 그대로 render). */
function captureSceneFrame() {
  try {
    renderer.render(scene, camera);
    return renderer.domElement.toDataURL('image/png');
  } catch (e) {
    return '';
  }
}


function flashCamera() {
  if (!photoFlashEl) return;
  photoFlashEl.classList.remove('go');
  void photoFlashEl.offsetWidth;   // 애니메이션 재시작
  photoFlashEl.classList.add('go');
}

/* 카메라 셔터 — 찰칵 두 번 + 짧은 여운 */
function playShutterSfx() {
  const ctx = sfxReady();
  if (!ctx) return;
  const now = ctx.currentTime;
  [0, 0.052].forEach((off, i) => {
    const src = ctx.createBufferSource();
    src.buffer = noiseBuffer(ctx);
    const bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = i === 0 ? 3200 : 2050;
    bp.Q.value = 1.15;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, now + off);
    g.gain.linearRampToValueAtTime(i === 0 ? 0.15 : 0.1, now + off + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0004, now + off + 0.055);
    src.connect(bp);
    bp.connect(g);
    g.connect(sfxBusOf(ctx));
    src.start(now + off);
    src.stop(now + off + 0.07);
  });
  const osc = ctx.createOscillator();
  const g2 = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(1320, now + 0.06);
  osc.frequency.exponentialRampToValueAtTime(1960, now + 0.13);
  g2.gain.setValueAtTime(0.0001, now + 0.06);
  g2.gain.linearRampToValueAtTime(0.032, now + 0.075);
  g2.gain.exponentialRampToValueAtTime(0.0004, now + 0.28);
  osc.connect(g2);
  g2.connect(sfxBusOf(ctx));
  osc.start(now + 0.06);
  osc.stop(now + 0.3);
}

/* 메모를 폭에 맞춰 최대 두 줄로 접는다 (넘치면 …) */
function photoWrapLines(text, maxW, size) {
  const g = photoComp.getContext('2d');
  g.font = `${size}px ${PHOTO_FONT}`;
  const out = [];
  let rest = text;
  while (rest.length && out.length < 2) {
    let cut = 0;
    for (let i = 1; i <= rest.length; i++) {
      if (g.measureText(rest.slice(0, i)).width <= maxW) cut = i;
      else break;
    }
    if (cut <= 0) cut = 1;
    if (out.length === 1) {
      // 두 번째 줄에서 더 넘치면 말줄임
      let s = rest.slice(0, cut);
      while (s.length && g.measureText(s + '…').width > maxW) s = s.slice(0, -1);
      out.push(s + (cut < rest.length ? '…' : ''));
      rest = '';
      break;
    }
    if (cut >= rest.length) { out.push(rest); rest = ''; break; }
    let brk = rest.lastIndexOf(' ', cut);
    if (brk < cut * 0.55) brk = cut;
    out.push(rest.slice(0, brk).trim());
    rest = rest.slice(brk).trim();
  }
  return out;
}

/* 둥근 모서리 사각형 경로 — roundRect 가 없는 브라우저도 쓴다 */
function photoRoundRect(g, x, y, w, h, r) {
  const rr = Math.max(0, Math.min(r, w / 2, h / 2));
  g.beginPath();
  g.moveTo(x + rr, y);
  g.arcTo(x + w, y, x + w, y + h, rr);
  g.arcTo(x + w, y + h, x, y + h, rr);
  g.arcTo(x, y + h, x, y, rr);
  g.arcTo(x, y, x + w, y, rr);
  g.closePath();
}

/* 한음시♡ 폴라로이드 배너 (1안 · 사진 상단 중앙) — 화면 팝업 #haneum-si-banner 와 같은 디자인.
   2026-12-20 윤승 님 선택 1안 미리보기(work/_haneumsi_si/polaroid_1.png) 기준:
   900×1125 사진에서 360×154 배너를 상단 중앙에 — 가로·세로 사진 모두 같은 비율로 줄여 그린다. */
function drawPhotoHaneumSiBanner(g, cw, pad, w, h, hour) {
  const DESIGN_W = 360, DESIGN_H = 154;      // 기준(900×1125 사진) 배너 크기
  const s = Math.min((w * 0.40) / DESIGN_W, (h * 0.137) / DESIGN_H);
  const bw = Math.round(DESIGN_W * s);
  const bh = Math.round(DESIGN_H * s);
  if (bw < 60 || bh < 26) return;
  const cx = cw / 2;
  const cy = Math.round(pad + h * 0.10);     // 1안 미리보기와 같은 상단 중앙 위치
  const x0 = Math.round(cx - bw / 2);
  const y0 = Math.round(cy - bh / 2);
  const rad = Math.max(6, Math.round(22 * s));
  const font = (weight, size) => `${weight} ${Math.max(8, Math.round(size * s))}px ${PHOTO_FONT}`;

  g.save();
  /* 1) 진한 밤보라 카드 + 은은한 핑크 글로우 그림자 */
  g.shadowColor = 'rgba(255,158,201,0.55)';
  g.shadowBlur = Math.max(10, 24 * s);
  g.shadowOffsetY = Math.max(2, 4 * s);
  g.fillStyle = 'rgba(24,20,42,0.92)';
  photoRoundRect(g, x0, y0, bw, bh, rad);
  g.fill();
  /* 2) 핑크 테두리 #ff9ec9 (그림자 없이) */
  g.shadowColor = 'transparent';
  g.shadowBlur = 0;
  g.shadowOffsetY = 0;
  g.lineWidth = Math.max(2, Math.round(3 * s));
  g.strokeStyle = '#ff9ec9';
  photoRoundRect(g, x0 + g.lineWidth / 2, y0 + g.lineWidth / 2, bw - g.lineWidth, bh - g.lineWidth, Math.max(4, rad - g.lineWidth / 2));
  g.stroke();
  /* 3) 상단 알약 — ✨ 12 : 21 (00시 한음시면 ✨ 00 : 21) */
  const pillW = Math.round(128 * s);
  const pillH = Math.round(30 * s);
  const pillX = Math.round(cx - pillW / 2);
  const pillY = Math.round(y0 + 18 * s);
  photoRoundRect(g, pillX, pillY, pillW, pillH, pillH / 2);
  g.fillStyle = 'rgba(255,158,201,0.18)';
  g.fill();
  g.lineWidth = Math.max(1, 1.5 * s);
  g.strokeStyle = 'rgba(255,215,130,0.68)';
  g.stroke();
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillStyle = '#ffd782';
  g.font = font(700, 15);
  g.fillText(`✨ ${hour || '12'} : 21`, cx, pillY + pillH / 2 + Math.max(1, Math.round(s)));
  /* 4) 메인 타이틀 — 한음시♡ (#fff2f8 · 핑크 텍스트 글로우) */
  const titleY = pillY + pillH + Math.round(34 * s);
  g.font = font(700, 36);
  g.shadowColor = 'rgba(255,158,201,0.85)';
  g.shadowBlur = Math.max(5, 11 * s);
  g.fillStyle = '#fff2f8';
  g.fillText('한음시♡', cx, titleY);
  g.shadowColor = 'transparent';
  g.shadowBlur = 0;
  /* 5) 부제 — 별똥별을 보며 소원을 빌어요! (#f1ddff) */
  g.font = font(400, 14);
  g.fillStyle = 'rgba(241,221,255,0.92)';
  g.fillText('별똥별을 보며 소원을 빌어요!', cx, titleY + Math.round(34 * s));
  g.restore();
}

/* 사진 + 아래 여백(날짜·메모)을 한 장으로 합성 */
function composePhoto() {
  const img = photoSrcImg;
  if (!img || !photoImgEl) return;
  const iw = img.naturalWidth || img.width;
  const ih = img.naturalHeight || img.height;
  if (!iw || !ih) return;

  const srcH = ih > Math.round(iw * 4 / 3) ? Math.round(iw * 4 / 3) : ih;
  const OUT = Math.min(iw, 1280);            // 저장·공유가 무겁지 않게 고해상도 상한
  const k = OUT / iw;
  const w = Math.round(iw * k);
  const h = Math.round(srcH * k);
  const pad = Math.max(12, Math.round(w * 0.05));
  const labelH = Math.max(Math.round(w * 0.235), Math.round(h * 0.16));
  const cw = w + pad * 2;
  const ch = h + pad + labelH;

  photoComp.width = cw;
  photoComp.height = ch;
  const g = photoComp.getContext('2d');
  g.clearRect(0, 0, cw, ch);

  /* 폴라로이드 종이 — 생일 모드면 12/21 한정 라벤더-골드 생일 프레임, 평소엔 따뜻한 흰색
     (2026-12-22 윤승 님 요청으로 생일 프레임 비활성화 — 생일 모드 자체는 유지) */
  const bdayFrame = false;
  const paper = g.createLinearGradient(0, 0, cw * 0.35, ch);
  if (bdayFrame) {
    paper.addColorStop(0, '#fdf8ff');
    paper.addColorStop(0.55, '#f4e8ff');
    paper.addColorStop(1, '#ead6ff');
  } else {
    paper.addColorStop(0, '#fffefa');
    paper.addColorStop(0.55, '#fdf9ef');
    paper.addColorStop(1, '#f6eedd');
  }
  g.fillStyle = paper;
  g.fillRect(0, 0, cw, ch);

  g.imageSmoothingEnabled = true;
  g.imageSmoothingQuality = 'high';
  g.drawImage(img, 0, 0, iw, srcH, pad, pad, w, h);

  g.strokeStyle = bdayFrame ? 'rgba(138,85,205,.38)' : 'rgba(70,50,30,.16)';
  g.lineWidth = Math.max(1, cw / 900);
  g.strokeRect(pad + 0.5, pad + 0.5, w - 1, h - 1);

  /* 한음시(00:21/12:21)에 찍은 폴라로이드 — 사진 상단 중앙에 한음시♡ 배너 (openPhoto 시점 스냅샷) */
  if (photoHaneumSi) drawPhotoHaneumSiBanner(g, cw, pad, w, h, photoHaneumSi.hour);

  const dateSize = Math.max(11, Math.round(w * 0.0245));
  const baseY = ch - Math.round(labelH * 0.19);

  /* 날짜 — 왼쪽 아래 */
  g.textAlign = 'left';
  g.textBaseline = 'alphabetic';
  g.fillStyle = bdayFrame ? 'rgba(107,63,160,.92)' : 'rgba(122,102,74,.9)';
  g.font = `${dateSize}px ${PHOTO_FONT}`;
  const stampOut = bdayFrame ? '🎂 HAPPY HANEUM DAY · 2004.12.21' : photoStamp;
  if (stampOut) g.fillText(stampOut, pad, baseY);

  /* 워드마크 — 오른쪽 아래, 아주 옅게 */
  g.textAlign = 'right';
  g.fillStyle = bdayFrame ? 'rgba(128,86,185,.58)' : 'rgba(150,128,96,.45)';
  g.font = `${Math.max(8, Math.round(dateSize * 0.78))}px ${PHOTO_FONT}`;
  g.fillText(bdayFrame ? 'WINTER DAYDREAM · 1221' : PHOTO_CFG.wordmark, cw - pad, baseY);

  /* 메모 — 여백 가운데, 최대 두 줄 */
  const memo = (photoMemoEl ? photoMemoEl.value : '').replace(/\s+/g, ' ').trim();
  if (memo) {
    const maxW = Math.round(w * 0.9);
    let size = Math.round(w * 0.052);
    let lines = photoWrapLines(memo, maxW, size);
    while (lines.length > 1 && size > Math.round(w * 0.03)) {
      const widest = Math.max.apply(null, lines.map((ln) => {
        g.font = `${size}px ${PHOTO_FONT}`;
        return g.measureText(ln).width;
      }));
      if (widest <= maxW) break;
      size = Math.round(size * 0.9);
      lines = photoWrapLines(memo, maxW, size);
    }
    const lineH = Math.round(size * 1.45);
    const areaTop = h + pad + Math.round(labelH * 0.1);
    const areaBottom = baseY - Math.round(dateSize * 1.9);
    const blockH = lineH * lines.length;
    let y = areaTop + Math.max(0, (areaBottom - areaTop - blockH) / 2) + Math.round(size * 0.82);
    g.textAlign = 'center';
    g.fillStyle = '#3a2a18';
    g.font = `${size}px ${PHOTO_FONT}`;
    for (const ln of lines) {
      g.fillText(ln, Math.round(cw / 2), Math.round(y));
      y += lineH;
    }
  }

  try { photoImgEl.src = photoComp.toDataURL('image/png'); } catch (e) {}
}

function openPhoto() {
  if (photoSheetOpen()) return;
  const data = captureSceneFrame();
  if (!data) {
    toast('사진을 찍지 못했어요. 잠시 뒤 다시 시도해 주세요.', 2600);
    return;
  }
  try { window.__trackClick('polaroid'); } catch (_) {}
  playShutterSfx();
  flashCamera();

  const d = new Date();
  photoStamp = `${d.getFullYear()}.${photoPad2(d.getMonth() + 1)}.${photoPad2(d.getDate())}`;
  photoFileName = `${PHOTO_CFG.filenameBase}-${d.getFullYear()}${photoPad2(d.getMonth() + 1)}${photoPad2(d.getDate())}-${photoPad2(d.getHours())}${photoPad2(d.getMinutes())}.png`;
  /* 한음시 진행 중이면 배너를 넣는다 — 지금 상태를 스냅샷으로 저장 (메모 입력으로 다시 그릴 때도 유지) */
  photoHaneumSi = haneumSiActive ? { hour: (haneumSiHour === '00' ? '00' : '12') } : null;

  if (photoMemoEl) photoMemoEl.value = '';
  if (photoMemoCountEl) photoMemoCountEl.textContent = '0/28';
  photoSrcImg = null;

  /* 찍은 화면을 먼저 바로 보여 주고, 로드되면 폴라로이드로 합성해 갈아 끼운다 */
  photoImgEl.src = data;
  photoSheetEl.classList.add('open');
  photoBoxEl.style.transform = '';
  setTimeout(photoFitForKeyboard, 120);

  const im = new Image();
  im.onload = () => { photoSrcImg = im; composePhoto(); };
  im.onerror = () => { toast('사진을 불러오지 못했어요. 다시 찍어 주세요.', 2600); };
  im.src = data;
}

function closePhoto() {
  if (!photoSheetOpen()) return;
  photoSheetEl.classList.remove('open');
  if (photoBoxEl) photoBoxEl.style.transform = '';
  photoSrcImg = null;
  photoHaneumSi = null;
  if (photoComposeTimer) { clearTimeout(photoComposeTimer); photoComposeTimer = 0; }
  try { if (photoMemoEl) photoMemoEl.blur(); } catch (e) {}
}

function photoBlobAsync() {
  return new Promise((resolve) => {
    try {
      if (photoComp.toBlob) {
        photoComp.toBlob((b) => resolve(b), 'image/png');
        return;
      }
    } catch (e) {}
    try { resolve(dataUrlToBlob(photoComp.toDataURL('image/png'))); } catch (e) { resolve(null); }
  });
}

function dataUrlToBlob(dataUrl) {
  const parts = String(dataUrl).split(',');
  const mime = (parts[0].match(/:(.*?);/) || [])[1] || 'image/png';
  const bin = atob(parts[1] || '');
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  return new Blob([arr], { type: mime });
}

function downloadPhoto(blob) {
  try {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = photoFileName;
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      try { URL.revokeObjectURL(url); } catch (e) {}
      if (a.parentNode) a.parentNode.removeChild(a);
    }, 6000);
    return true;
  } catch (e) {
    return false;
  }
}

async function savePhoto(mode) {
  if (!photoSrcImg || photoSavingNow) return;
  photoSavingNow = true;
  try {
    composePhoto();                                  // 지금 적힌 메모까지 반영
    const blob = await photoBlobAsync();
    if (!blob) { toast('사진을 저장하지 못했어요', 2200); return; }
    let file = null;
    try { file = new File([blob], photoFileName, { type: 'image/png' }); } catch (e) { file = null; }
    const files = file ? [file] : null;
    const canShareFile = !!(files && navigator.share && navigator.canShare && navigator.canShare({ files }));

    if (mode === 'share' && !canShareFile) {
      toast('이 브라우저에서는 공유가 안 돼요. 사진 저장으로 내려받아 주세요.', 2600);
      return;
    }
    const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent || '')
      || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    if (canShareFile && (mode === 'share' || isIOS)) {
      try {
        await navigator.share({ files, title: PHOTO_CFG.shareTitle });
        return;                                      // 공유 시트에서 저장/전송 완료
      } catch (e) {
        if (e && e.name === 'AbortError') {          // 취소하면 그대로 조용히 끝낸다
          return;
        }
      }
    }
    if (downloadPhoto(blob)) {
      if (mode === 'save') toast('사진을 저장했어요!', 2000);
    } else {
      toast('사진을 저장하지 못했어요', 2200);
    }
  } finally {
    photoSavingNow = false;
  }
}

if (photoBtn) photoBtn.addEventListener('click', (e) => { e.stopPropagation(); openPhoto(); });
if (photoCloseEl) photoCloseEl.addEventListener('click', (e) => { e.stopPropagation(); closePhoto(); });
if (photoSheetEl) photoSheetEl.addEventListener('click', (e) => { if (e.target === photoSheetEl) closePhoto(); });
if (photoSaveEl) photoSaveEl.addEventListener('click', (e) => { e.stopPropagation(); savePhoto('save'); });
if (photoShareEl) photoShareEl.addEventListener('click', (e) => { e.stopPropagation(); savePhoto('share'); });
if (photoMemoEl) {
  photoMemoEl.addEventListener('input', () => {
    const v = photoMemoEl.value;
    if (photoMemoCountEl) photoMemoCountEl.textContent = `${v.length}/28`;
    if (photoComposeTimer) clearTimeout(photoComposeTimer);
    photoComposeTimer = setTimeout(() => { photoComposeTimer = 0; composePhoto(); }, 170);
  });
  photoMemoEl.addEventListener('focus', () => { setTimeout(photoFitForKeyboard, 260); });
  photoMemoEl.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); photoMemoEl.blur(); }
  });
}


/* ------------------------------------------------------------------ 30초 1:1 눈싸움 대회장 & 기록판 */
const btnArena = document.getElementById('btn-arena');
const ctxArena = document.getElementById('ctx-arena');
const sfHud = document.getElementById('sf-hud');
const sfTimerEl = document.getElementById('sf-timer');
const sfScoreEl = document.getElementById('sf-score');
const sfSheet = document.getElementById('sf-sheet');
const sfClose = document.getElementById('sf-close');
const sfBody = document.getElementById('sf-body');
const sfStartBtn = document.getElementById('sf-start-btn');
const sfMoveBtn = document.getElementById('sf-move-btn');
const sfPickEl = document.getElementById('sf-pick');
const sfInviteEl = document.getElementById('sf-invite');
const sfInvMsg = document.getElementById('sf-inv-msg');
const sfInvOk = document.getElementById('sf-inv-ok');

  // 매일 오전/오후 12:21 (KST) 한음시♡ 팝업
  let lastHaneumSiKey = '';
  let haneumSiTimer = null;
  let haneumSiEndTimer = null;
  let meteorRaf = 0;
  function stopMeteorShower() {
    if (meteorRaf) { cancelAnimationFrame(meteorRaf); meteorRaf = 0; }
    const cv = document.getElementById('haneum-meteor-cv');
    if (cv) cv.remove();
  }
  function startMeteorShower() {
    stopMeteorShower();
    const cv = document.createElement('canvas');
    cv.id = 'haneum-meteor-cv';
    cv.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:25;';
    document.body.appendChild(cv);
    const resize = () => { cv.width = window.innerWidth; cv.height = window.innerHeight; };
    resize();
    const cols = ['#ffd6f6', '#ffffff', '#fff1b8', '#e6ccff'];
    const spawn = (delay) => ({
      x: Math.random() * 1.15 - 0.05,
      y: Math.random() * 0.22 - 0.06,
      vx: 0.24 + Math.random() * 0.14,
      vy: 0.15 + Math.random() * 0.09,
      len: 120 + Math.random() * 110,
      w: 2.2 + Math.random() * 1.5,
      col: cols[Math.floor(Math.random() * cols.length)],
      life: -delay,
      maxLife: 1.05 + Math.random() * 0.75,
    });
    const list = Array.from({ length: 10 }, (_, i) => spawn(i * 0.22));
    let last = performance.now();
    const ctx = cv.getContext('2d');
    const step = (now) => {
      if (!document.getElementById('haneum-meteor-cv')) return;
      if (cv.width !== window.innerWidth || cv.height !== window.innerHeight) resize();
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      ctx.clearRect(0, 0, cv.width, cv.height);
      for (let i = 0; i < list.length; i++) {
        const m = list[i];
        m.life += dt;
        if (m.life < 0) continue;
        if (m.life >= m.maxLife) { list[i] = spawn(Math.random() * 0.35); continue; }
        m.x += m.vx * dt;
        m.y += m.vy * dt;
        const p = m.life / m.maxLife;
        const alpha = p < 0.18 ? p / 0.18 : (p > 0.7 ? (1 - p) / 0.3 : 1);
        const x1 = m.x * cv.width, y1 = m.y * cv.height;
        const ang = Math.atan2(m.vy * cv.height, m.vx * cv.width);
        const x0 = x1 - Math.cos(ang) * m.len, y0 = y1 - Math.sin(ang) * m.len;
        ctx.save();
        ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
        const g = ctx.createLinearGradient(x0, y0, x1, y1);
        g.addColorStop(0, 'rgba(255,255,255,0)');
        g.addColorStop(0.55, m.col + 'bb');
        g.addColorStop(1, '#ffffff');
        ctx.strokeStyle = g;
        ctx.lineWidth = m.w;
        ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
        const r = m.w * 3.6;
        ctx.fillStyle = '#ffffff';
        ctx.beginPath();
        ctx.moveTo(x1, y1 - r); ctx.lineTo(x1 + r * 0.22, y1 - r * 0.22);
        ctx.lineTo(x1 + r, y1); ctx.lineTo(x1 + r * 0.22, y1 + r * 0.22);
        ctx.lineTo(x1, y1 + r); ctx.lineTo(x1 - r * 0.22, y1 + r * 0.22);
        ctx.lineTo(x1 - r, y1); ctx.lineTo(x1 - r * 0.22, y1 - r * 0.22);
        ctx.closePath(); ctx.fill();
        const rg = ctx.createRadialGradient(x1, y1, 0, x1, y1, m.w * 5.5);
        rg.addColorStop(0, '#ffffff');
        rg.addColorStop(0.3, m.col + 'cc');
        rg.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = rg;
        ctx.beginPath(); ctx.arc(x1, y1, m.w * 5.5, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
      }
      meteorRaf = requestAnimationFrame(step);
    };
    meteorRaf = requestAnimationFrame(step);
  }
  /* 한음시 별자리 BGM — 배너의 [🎵 별자리 듣기] 는 iOS 자동재생이 막혔을 때의 한 번짜리 탭.
     2026-12-20 윤승 님 — 한음시 음원을 새 하이라이트(54초)로 교체하고 페이드인·페이드아웃을 넣었다:
     · 파일: assets/bgm_haneumsi_constellation.mp3 (54.02초, 장한음 - 별자리 하이라이트.
       파일 자체에도 2.5초 페이드인 · 3.5초 페이드아웃이 들어 있다)
     · 0초부터 하이라이트라 HANEUM_SI_OFFSET = 0 — 예전 풀버전 46.10초 지점으로 옮기지 않는다
     · 시작 전 광장 BGM 은 0.9초 페이드아웃 → 새 음원은 0 → 목표 볼륨으로 1.1초 페이드인
     · 끝나면(54초 또는 ended 중 먼저 오는 쪽) 1.2초 페이드아웃 → 광장 BGM 이 0 → 원래 볼륨으로 1.2초 페이드인
     · iOS 사파리는 audio.volume 이 읽기 전용(항상 1)이라 대입이 무시되거나 예외가 날 수 있어,
       페이드는 볼륨을 바꿀 수 있는 기기에서만 하고 못 바꾸면 예외 없이 시간만 흘려보낸다. */
  const HANEUM_SI_FULL_SRC = './assets/bgm_haneumsi_constellation.mp3';
  const HANEUM_SI_OFFSET = 0;           // 0초부터 하이라이트가 시작한다
  /* 광장 BGM(0.27~0.28)보다 조금 앞으로 끌어올리고 끝나면 원래 볼륨으로 되돌린다 */
  const HANEUM_SI_VOLUME = 0.5;         // 피크 -3.2 dB → 0.5 에서 -9 dB, 클리핑 없음
  const HANEUM_SI_DURATION_MS = 54000;  // 클립 길이 (54.02초) — 끝나면 바로 광장 BGM 으로
  const HANEUM_SI_BGM_FADE_OUT_MS = 900;   // 한음시 시작 전 광장 BGM 페이드아웃
  const HANEUM_SI_FADE_IN_MS = 1100;       // 한음시 음원 페이드인 (MP3 자체 페이드인과 겹쳐도 자연스럽게)
  const HANEUM_SI_FADE_OUT_MS = 1200;      // 한음시 음원 페이드아웃 (MP3 자체 페이드아웃과 겹쳐도 자연스럽게)
  const HANEUM_SI_BGM_FADE_IN_MS = 1200;   // 한음시가 끝난 뒤 광장 BGM 페이드인
  let haneumSiVolumeBack = null;        // 한음시 직전의 볼륨 (끝나면 되돌린다)
  let haneumSiSeekPending = false;      // (HANEUM_SI_OFFSET > 0 일 때만) 그 지점으로 아직 옮기는 중인가
  let haneumSiSeekBound = false;
  let haneumSiMuteTimer = null;         // 옮겨지기 전 도입부를 가리는 무음의 안전 해제
  let haneumSiStartSeq = 0;             // 시작 시퀀스 토큰 — 새 시작·종료가 이전 콜백을 무효화한다
  let haneumSiEnding = false;           // 종료(페이드아웃 → 광장 BGM 복귀)가 진행 중인가
  let haneumSiFinishNow = null;         // 종료 페이드아웃 중 ended 가 먼저 오면 곧바로 마무리
  let haneumSiLastEnd = null;           // 마지막 종료 사유 ('timer' | 'ended') — 검증용
  let haneumSiHour = '12';              // 폴라로이드 배너 알약의 시각 (00 : 21 / 12 : 21)
  let haneumSiCtx = null;               // 팝업 직전 상태 — 끝날 때 되돌릴 값 (이전 모드·재생 여부 등)
  const HANEUM_SI_TOL = 0.75;           // 이 정도 안이면 옮겨진 것으로 본다 (초)

  /* 볼륨 페이드 — audio.volume 을 못 바꾸는 기기(iOS)에서는 예외 없이 시간만 보내고 다음 단계로 */
  let siFadeRaf = 0;
  let siFadeSeq = 0;
  function siAudioVolumeWritable() {
    if (!audio) return false;
    try {
      const before = Number(audio.volume);
      const probe = before > 0.5 ? before - 0.02 : before + 0.02;
      audio.volume = probe;
      const ok = Math.abs(Number(audio.volume) - probe) < 0.005;
      audio.volume = before;
      return ok;
    } catch (_) { return false; }
  }
  function siSetVolume(v) {
    if (!audio) return;
    try { audio.volume = Math.max(0, Math.min(1, v)); } catch (_) {}
  }
  function siCancelFade() {
    siFadeSeq++;
    if (siFadeRaf) { cancelAnimationFrame(siFadeRaf); siFadeRaf = 0; }
  }
  function siFadeVolume(to, ms) {
    return new Promise((resolve) => {
      if (!audio) { resolve(false); return; }
      const seq = ++siFadeSeq;
      if (siFadeRaf) { cancelAnimationFrame(siFadeRaf); siFadeRaf = 0; }
      const target = Math.max(0, Math.min(1, Number(to) || 0));
      const dur = Math.max(0, Number(ms) || 0);
      if (!siAudioVolumeWritable()) {
        if (dur > 0) setTimeout(() => { if (seq === siFadeSeq) resolve(false); }, dur);
        else resolve(false);
        return;
      }
      const from = Number(audio.volume) || 0;
      if (dur <= 0) { siSetVolume(target); resolve(true); return; }
      const t0 = performance.now();
      const step = (now) => {
        if (seq !== siFadeSeq) { resolve(false); return; }
        const p = Math.min(1, (now - t0) / dur);
        const e = p * p * (3 - 2 * p);          // smoothstep — 부드럽게 가속·감속
        siSetVolume(from + (target - from) * e);
        if (p < 1) { siFadeRaf = requestAnimationFrame(step); }
        else { siFadeRaf = 0; siSetVolume(target); resolve(true); }
      };
      siFadeRaf = requestAnimationFrame(step);
    });
  }
  function haneumSiSeekOk() {
    if (!(HANEUM_SI_OFFSET > 0.01)) return true;   // 0초 클립 — 옮길 지점이 없다
    return !!(audio && Math.abs(Number(audio.currentTime || 0) - HANEUM_SI_OFFSET) <= HANEUM_SI_TOL);
  }
  function haneumSiUnmute() {
    if (haneumSiMuteTimer) { clearTimeout(haneumSiMuteTimer); haneumSiMuteTimer = null; }
    if (!audio || !haneumSiActive) return;
    audio.muted = false;
    /* 기기·브라우저가 무음 재생을 풀어 주지 않으면(소리가 안 남) 한 번짜리 탭 버튼을 띄운다 */
    if (audio.muted) paintHaneumSiBtn(true);
  }
  function haneumSiSeekApply() {
    if (!audio || !haneumSiSeekPending) return haneumSiSeekOk();
    if (audio.readyState < 1) return false;   // 메타데이터가 아직 — 다음 이벤트에 다시
    try { audio.currentTime = HANEUM_SI_OFFSET; } catch (_) {}
    if (haneumSiSeekOk()) { haneumSiSeekPending = false; haneumSiUnmute(); return true; }
    return false;
  }
  /* iOS 사파리는 새 소스의 loadedmetadata 직후 seek 를 흘리기도 해서, 준비되는 이벤트마다
     다시 건다 (라디오 위치 맞추기와 같은 방식. 단 라디오 쪽 pending 과는 섞이지 않는다). */
  function haneumSiBindSeek() {
    if (haneumSiSeekBound || !audio) return;
    haneumSiSeekBound = true;
    ['loadedmetadata', 'loadeddata', 'canplay', 'canplaythrough', 'playing', 'timeupdate'].forEach((ev) => {
      audio.addEventListener(ev, () => { if (haneumSiActive && haneumSiSeekPending) haneumSiSeekApply(); });
    });
  }
  function haneumSiTrack() {
    return { src: HANEUM_SI_FULL_SRC, title: '장한음 - 별자리', match: 'constellation', loop: false, lockSrc: true, startOffset: HANEUM_SI_OFFSET };
  }
  function paintHaneumSiBtn(show) {
    const b = document.getElementById('haneum-si-play');
    if (!b) return;
    b.style.display = show ? 'inline-block' : 'none';
    b.style.pointerEvents = 'auto';
  }
  /* 한음시 음원 재생 시작.
     광장 BGM 이 나오고 있으면 0.9초 동안 부드럽게 내린 뒤 새 곡을 걸고, 0 → HANEUM_SI_VOLUME 으로
     페이드인한다. iOS 자동재생 정책은 예전처럼 '무음으로 play() → 재생 시작 뒤 소리 켜기(무음 해제 + 페이드인)'로 통과한다. */
  function startHaneumSiTrack() {
    const tr = haneumSiTrack();
    if (!audio || !tr || !tr.src) return false;
    radioSeekPending = false;  // 라디오 위치로 옮기던 대기값은 한음시에는 쓰지 않는다
    try {
      if (world.concertScreen && !world.concertScreen.muted) world.concertScreen.setMuted(true);
      const tvEl = tvCurEl();
      if (tvEl && !tvEl.muted) { tvEl.muted = true; }
    } catch (_) {}
    const fileKey = String(tr.src).replace(/^\.\//, '');
    const same = !!audio.src && String(audio.src).includes(fileKey);
    if (haneumSiVolumeBack === null) haneumSiVolumeBack = Number(audio.volume) || 0.28;
    const seq = ++haneumSiStartSeq;
    haneumSiEnding = false;

    if (same && !audio.paused) {
      /* 이미 한음시 음원이 재생 중 (재시도 탭 등) — 볼륨만 목표치로 올린다 */
      audio.muted = false;
      siFadeVolume(HANEUM_SI_VOLUME, 600);
      paintHaneumSiBtn(false);
      return true;
    }

    const beginPlay = () => {
      if (seq !== haneumSiStartSeq || !haneumSiActive || !audio) return;
      audio.loop = false;
      if (audio.preload !== 'auto') audio.preload = 'auto';
      if (HANEUM_SI_OFFSET > 0.01) {
        haneumSiBindSeek();
        haneumSiSeekPending = true;
        /* 메타데이터가 없을 때도 브라우저가 '재생 시작 위치'로 기억하도록 먼저 걸어 둔다 */
        try { audio.currentTime = HANEUM_SI_OFFSET; } catch (_) {}
        haneumSiSeekApply();
        if (haneumSiSeekPending && !haneumSiMuteTimer) {
          /* 옮기지 못한 채 4초가 지나면 그래도 소리는 켠다 */
          haneumSiMuteTimer = setTimeout(() => { haneumSiMuteTimer = null; if (audio && haneumSiActive) { audio.muted = false; if (audio.muted) paintHaneumSiBtn(true); } }, 4000);
        }
      } else {
        haneumSiSeekPending = false;   // 0초부터 바로 재생 — 옮길 지점이 없다
      }
      const p = audio.play();
      const onStarted = () => {
        if (seq !== haneumSiStartSeq || !haneumSiActive || !audio) return;
        musicOn = true;
        world.setMusicPlaying(true);
        if (HANEUM_SI_OFFSET > 0.01 && haneumSiSeekPending) haneumSiSeekApply();  // 옮겨지면 여기서 소리를 켠다
        if (!haneumSiSeekPending) {
          /* 재생이 시작됐다 — 무음 해제 + 0 → 목표 볼륨으로 페이드인 */
          if (haneumSiMuteTimer) { clearTimeout(haneumSiMuteTimer); haneumSiMuteTimer = null; }
          audio.muted = false;
          siFadeVolume(HANEUM_SI_VOLUME, HANEUM_SI_FADE_IN_MS);
        }
        paintHaneumSiBtn(!!(audio && audio.muted));
        paintSound();
      };
      if (p && p.then) {
        p.then(onStarted).catch(() => {
          if (seq !== haneumSiStartSeq) return;
          /* iOS 자동재생 차단 — 배너의 [🎵 별자리 듣기] 또는 아무 화면 터치 시 즉시 재생 */
          paintHaneumSiBtn(true);
          paintSound();
          const retry = () => {
            window.removeEventListener('touchend', retry, true);
            window.removeEventListener('pointerdown', retry, true);
            if (haneumSiActive && audio && audio.paused) startHaneumSiTrack();
          };
          window.addEventListener('touchend', retry, { capture: true, once: true });
          window.addEventListener('pointerdown', retry, { capture: true, once: true });
        });
      } else {
        onStarted();
      }
    };

    const switchSource = () => {
      if (seq !== haneumSiStartSeq || !haneumSiActive || !audio) return;
      audio.muted = true;                  // 무음으로 시작 → 재생이 시작되면 onStarted 가 소리를 켠다
      try { audio.src = tr.src; audio.load(); } catch (_) {}
      siSetVolume(0);                      // 0 → HANEUM_SI_VOLUME 페이드인 준비
      beginPlay();
    };

    const hadPlazaPlaying = !same && !audio.paused && !audio.ended && !audio.muted && musicOn;
    if (hadPlazaPlaying && siAudioVolumeWritable()) {
      /* 광장 BGM 이 뚝 끊기지 않게 0.9초 동안 부드럽게 내린 뒤 새 곡으로 (iOS 는 volume 고정이라 바로 넘어간다) */
      siFadeVolume(0, HANEUM_SI_BGM_FADE_OUT_MS).then(() => {
        if (seq !== haneumSiStartSeq || !haneumSiActive) return;
        switchSource();
      });
      return true;
    }
    switchSource();
    return true;
  }
  function showHaneumSiPopup() {
    const el = document.getElementById('haneum-si-banner');
    if (el) {
      el.style.display = 'block';
      clearTimeout(haneumSiTimer);
      haneumSiTimer = setTimeout(() => { el.style.display = 'none'; }, 12000);
    }
    if (typeof world.setHaneumSiSky === 'function') world.setHaneumSiSky(true);
    startMeteorShower();
    /* 폴라로이드 배너 알약 — 00:21 한음시는 '00 : 21', 그 외(12:21·수동 실행)는 화면 배너처럼 '12 : 21' */
    try {
      const kst = new Date(Date.now() + 9 * 3600 * 1000);
      haneumSiHour = kst.getUTCHours() === 0 ? '00' : '12';
    } catch (_) { haneumSiHour = '12'; }
    const prevMode = bgmMode;
    const prevConcUnmuted = !!(CONC.inHall && world.concertScreen && !world.concertScreen.muted);
    /* 전광판 소리 때문에 잠시 멈춰 둔 사람(tvBgmPaused)도 '음악을 켜 둔 사람'으로 본다 —
       한음시가 끝난 뒤 전광판 소리를 끄면 광장 노래가 다시 이어지도록 */
    const prevWasPlaying = musicOn || tvBgmPaused;
    haneumSiCtx = { prevMode, prevConcUnmuted, prevWasPlaying };
    /* 이 54초는 별자리 BGM 이 우선 — 전광판 덕킹(tvBgmPaused)도 여기서 풀어 둔다 */
    haneumSiActive = true;
    haneumSiEnding = false;
    haneumSiFinishNow = null;
    tvBgmPaused = false;
    paintHaneumSiBtn(false);
    /* 배너의 [🎵 별자리 듣기] — iOS 가 자동재생을 막았을 때 이 한 번의 탭으로 재생 */
    const playBtn = document.getElementById('haneum-si-play');
    if (playBtn && !playBtn._siBound) {
      playBtn._siBound = true;
      playBtn.addEventListener('click', (e) => {
        e.preventDefault(); e.stopPropagation();
        haneumSiActive = true;
        tvBgmPaused = false;
        startHaneumSiTrack();
      });
    }
    startHaneumSiTrack();
    toast('🌠 한음시♡ · 🎵 장한음 - 별자리', 4000);
    clearTimeout(haneumSiEndTimer);
    /* 클립 길이(54초)에 맞춰 종료 — 예전 60초 타이머처럼 음악이 끝난 뒤 무음이 남지 않는다.
       ended 이벤트가 먼저 오면 그쪽이 먼저 끝낸다. */
    haneumSiEndTimer = setTimeout(() => { finishHaneumSi('timer'); }, HANEUM_SI_DURATION_MS);
  }
  /* 한음시 종료 — 54초 타이머 또는 ended 중 먼저 오는 쪽.
     소리가 아직 나고 있으면 1.2초 페이드아웃한 뒤, 광장 BGM 을 0 → 원래 볼륨으로 페이드인하며 되돌린다. */
  function finishHaneumSi(reason) {
    if (!haneumSiActive) return;
    if (haneumSiEnding) {
      /* 이미 종료(페이드아웃) 중인데 ended 가 먼저 왔다 — 남은 페이드를 접고 바로 마무리 */
      if (reason === 'ended' && typeof haneumSiFinishNow === 'function') {
        const fn = haneumSiFinishNow;
        haneumSiFinishNow = null;
        siCancelFade();
        fn();
      }
      return;
    }
    haneumSiEnding = true;
    haneumSiLastEnd = reason;
    clearTimeout(haneumSiEndTimer); haneumSiEndTimer = null;
    if (haneumSiMuteTimer) { clearTimeout(haneumSiMuteTimer); haneumSiMuteTimer = null; }
    paintHaneumSiBtn(false);
    const seq = ++haneumSiStartSeq;        // 진행 중이던 시작 시퀀스 취소
    if (typeof world.setHaneumSiSky === 'function') world.setHaneumSiSky(false);
    stopMeteorShower();
    const ctx = haneumSiCtx || { prevMode: bgmMode, prevConcUnmuted: false, prevWasPlaying: !!musicOn };
    const back = haneumSiVolumeBack != null ? haneumSiVolumeBack : 0.28;
    const stillSounding = !!(audio && !audio.paused && !audio.ended && !audio.muted);
    let finished = false;
    const done = () => {
      if (finished || seq !== haneumSiStartSeq) return;   // 그 사이 새 한음시가 시작됐으면 복귀는 버린다
      finished = true;
      haneumSiFinishNow = null;
      haneumSiActive = false;
      haneumSiSeekPending = false;
      haneumSiEnding = false;
      if (audio) { audio.loop = false; audio.muted = false; }
      haneumSiVolumeBack = null;
      if (ctx.prevConcUnmuted && CONC.inHall && world.concertScreen && !concSoundByUser) {
        world.concertScreen.setMuted(false);
        paintConcertTvUI();
        siSetVolume(back);
      } else if (ctx.prevWasPlaying) {
        /* 광장 BGM 복귀 — 볼륨 0 에서 시작해(setMusic 쪽 가드) 0 → 원래 볼륨으로 페이드인한다 */
        siCancelFade();
        siSetVolume(0);
        haneumSiFadeGuard = true;
        try { setBgmMode(ctx.prevMode, true); } finally { haneumSiFadeGuard = false; }
        siFadeVolume(back, HANEUM_SI_BGM_FADE_IN_MS);
      } else if (audio) {
        audio.pause();
        musicOn = false;
        world.setMusicPlaying(false);
        siSetVolume(back);
      }
      paintSound();
      /* 한음시가 끝난 뒤 전광판에 소리가 남아 있으면 다시 BGM 을 비켜 준다 (겹침 방지 한 곳) */
      tvApplyMute();
      bgmDuckTick();
    };
    if (stillSounding && reason !== 'ended') {
      haneumSiFinishNow = done;
      siFadeVolume(0, HANEUM_SI_FADE_OUT_MS).then(() => {
        if (haneumSiFinishNow === done) { haneumSiFinishNow = null; done(); }
      });
    } else {
      siCancelFade();
      done();
    }
  }
  /* 한음시 1분 전 예열 — 클립(약 1.1MB)을 미리 받아 두면 00:21 / 12:21 팝업에서 바로 재생된다.
     (소리 없이 받아만 두는 별도 요소 — 지금 재생 중인 광장 BGM 은 건드리지 않는다) */
  let siWarmEl = null;
  let siWarmKey = '';
  function warmHaneumSiTrack(key) {
    if (siWarmKey === key) return;
    siWarmKey = key;
    try {
      siWarmEl = new Audio();
      siWarmEl.preload = 'auto';
      siWarmEl.muted = true;
      siWarmEl.src = HANEUM_SI_FULL_SRC;
      siWarmEl.load();
    } catch (_) { siWarmEl = null; }
  }
  function checkHaneumSiTime() {
    const kst = new Date(Date.now() + 9 * 3600 * 1000);
    const hh = kst.getUTCHours();
    const mm = kst.getUTCMinutes();
    if (hh === 0 || hh === 12) {
      const key = kst.getUTCFullYear() + '-' + (kst.getUTCMonth() + 1) + '-' + kst.getUTCDate() + '-' + hh;
      if (mm === 20) warmHaneumSiTrack(key);   // 1분 전 예열
      if (mm === 21 && lastHaneumSiKey !== key) {
        lastHaneumSiKey = key;
        showHaneumSiPopup();
      }
    }
  }
  checkHaneumSiTime();
  setInterval(checkHaneumSiTime, 5000);
  /* 검증용 — 한음시 BGM 상태 확인/수동 실행 (콘솔·자동 테스트에서만 쓴다) */
  window.__wcSi = {
    popup: () => showHaneumSiPopup(),
    end: (reason) => { finishHaneumSi(reason === 'ended' ? 'ended' : 'timer'); return true; },
    warm: (key) => { warmHaneumSiTrack(key || 'manual'); return true; },
    photoOpen: () => { openPhoto(); return photoHaneumSi ? { hour: photoHaneumSi.hour } : null; },
    photoBanner: () => (photoHaneumSi ? { hour: photoHaneumSi.hour } : null),
    state: () => ({
      active: haneumSiActive, ending: haneumSiEnding, lastEnd: haneumSiLastEnd, bgmPausedByTv: tvBgmPaused, musicOn,
      src: audio ? String(audio.src).split('/').pop() : null,
      local: !!(audio && audio.src && audio.src.indexOf('assets/bgm_constellation.m4a') >= 0),
      full: !!(audio && audio.src && audio.src.indexOf('assets/bgm_haneumsi_constellation.mp3') >= 0),
      highlight: !!(audio && audio.src && audio.src.indexOf('assets/song_vote/star.mp3') >= 0),
      loop: !!(audio && audio.loop),
      muted: !!(audio && audio.muted),
      volume: audio ? +Number(audio.volume || 0).toFixed(2) : null,
      volTarget: HANEUM_SI_VOLUME,
      offset: HANEUM_SI_OFFSET,
      seekPending: haneumSiSeekPending,
      /* (offset > 0 인 곡에서만) 그 지점으로 옮겨졌고 지금 그 구간을 지나고 있는가 */
      seeked: !haneumSiSeekPending && !!(audio && Number(audio.currentTime || 0) >= HANEUM_SI_OFFSET - HANEUM_SI_TOL),
      paused: audio ? audio.paused : null,
      currentTime: audio ? +Number(audio.currentTime || 0).toFixed(2) : null,
      duration: audio && isFinite(audio.duration) ? +Number(audio.duration).toFixed(2) : null,
      btnShown: (() => { const b = document.getElementById('haneum-si-play'); return !!(b && b.style.display !== 'none'); })(),
      hour: haneumSiHour,
    }),
  };

  
  // 오두막 한음이 방 들어가기 / 나가기 & 액자 슬라이드 뷰어
  /* ------------------------------------------- 오두막 액자 사진 — 한음이 / 팬 후기 분리 (261220 팬콘 · 2026-12-23 pm4)
     2026-12-23 윤승 님 지시("오두막안 액자들 모두 팬콘때사진으로 일단넣구싶어" · "제보함 끼끼 14장 + 아야 10장 다 넣어 줘")
     → 같은 날 추가 지시 "팬들 후기사진이랑 한음이사진 분리해서 액자 더 따로 해야겠다" · "후기사진은 침대쪽 두개에만".
     제보함 사진 24장(assets/fancon_frames/)을 실제 내용으로 분류:
       · CABIN_PHOTOS — 한음이 본인·무대 사진 14장(kkikki_01~14) → 침대 쪽 액자 2개를 뺀 나머지 액자 6개(0·1·4·5·6·7)
       · CABIN_FAN_PHOTOS — 팬들 후기·인증 사진 10장(aya_01~10: 티켓·LUCKY DRAW·포토카드·생일카페·굿즈 테이블)
         → 침대 쪽(서쪽 벽) 액자 2개(FRAME_FAN_IDXS = [2, 3])에만
     1번 액자(INSTA_FRAME_IDX = 1)도 이제 같은 한음이 사진 목록을 쓴다(자동 회전 OFF · 2026-12-23 pm4).
     기존 사진 목록(CABIN_PHOTOS_LEGACY · INSTA_PHOTOS_LEGACY)과 assets 파일(top_* · solo_* · insta_latest/*)은
     지우지 않고 그대로 보존했다 — 되돌릴 때는 아래 두 LEGACY 목록을 그대로 쓰면 된다.
     백업 파일: assets/cabin_photos_backup_20261223.json (교체 전 목록 JSON) */
  const CABIN_PHOTOS = [
    { src: './assets/fancon_frames/kkikki_01.jpg', title: '261220 팬콘 · 끼끼 #1' },
    { src: './assets/fancon_frames/kkikki_02.jpg', title: '261220 팬콘 · 끼끼 #2' },
    { src: './assets/fancon_frames/kkikki_03.jpg', title: '261220 팬콘 · 끼끼 #3' },
    { src: './assets/fancon_frames/kkikki_04.jpg', title: '261220 팬콘 · 끼끼 #4' },
    { src: './assets/fancon_frames/kkikki_05.jpg', title: '261220 팬콘 · 끼끼 #5' },
    { src: './assets/fancon_frames/kkikki_06.jpg', title: '261220 팬콘 · 끼끼 #6' },
    { src: './assets/fancon_frames/kkikki_07.jpg', title: '261220 팬콘 · 끼끼 #7' },
    { src: './assets/fancon_frames/kkikki_08.jpg', title: '261220 팬콘 · 끼끼 #8' },
    { src: './assets/fancon_frames/kkikki_09.jpg', title: '261220 팬콘 · 끼끼 #9' },
    { src: './assets/fancon_frames/kkikki_10.jpg', title: '261220 팬콘 · 끼끼 #10' },
    { src: './assets/fancon_frames/kkikki_11.jpg', title: '261220 팬콘 · 끼끼 #11' },
    { src: './assets/fancon_frames/kkikki_12.jpg', title: '261220 팬콘 · 끼끼 #12' },
    { src: './assets/fancon_frames/kkikki_13.jpg', title: '261220 팬콘 · 끼끼 #13' },
    { src: './assets/fancon_frames/kkikki_14.jpg', title: '261220 팬콘 · 끼끼 #14' },
  ];
  /* 팬들 후기·인증 사진 10장 — 침대 쪽 액자 2개(idx 2, 3) 전용 */
  const CABIN_FAN_PHOTOS = [
    { src: './assets/fancon_frames/aya_01.jpg', title: '261220 팬콘 · 아야 #1 (티켓 인증)' },
    { src: './assets/fancon_frames/aya_02.jpg', title: '261220 팬콘 · 아야 #2 (포토카드)' },
    { src: './assets/fancon_frames/aya_03.jpg', title: '261220 팬콘 · 아야 #3 (LUCKY DRAW)' },
    { src: './assets/fancon_frames/aya_04.jpg', title: '261220 팬콘 · 아야 #4 (티켓·슬로건)' },
    { src: './assets/fancon_frames/aya_05.jpg', title: '261220 팬콘 · 아야 #5 (현장)' },
    { src: './assets/fancon_frames/aya_06.jpg', title: '261220 팬콘 · 아야 #6 (사탕)' },
    { src: './assets/fancon_frames/aya_07.jpg', title: '261220 팬콘 · 아야 #7 (선물 언박싱)' },
    { src: './assets/fancon_frames/aya_08.jpg', title: '261220 팬콘 · 아야 #8 (생일카페 슬리브)' },
    { src: './assets/fancon_frames/aya_09.jpg', title: '261220 팬콘 · 아야 #9 (포토카드 인증)' },
    { src: './assets/fancon_frames/aya_10.jpg', title: '261220 팬콘 · 아야 #10 (굿즈 테이블)' },
  ];
  const FRAME_FAN_IDXS = [2, 3];        // 침대 쪽(서쪽 벽) 액자 2개 — world.js frameSpecs idx 2 · 3
  const FRAME_FAN_DEFAULT = { 2: 0, 3: 9 };   // 고정 기본 배치: 2번 = aya_01(티켓 인증) · 3번 = aya_10(굿즈 테이블)
  const isFanFrameIdx = (fi) => FRAME_FAN_IDXS.includes(fi);
  const framePhotoList = (fi) => (isFanFrameIdx(fi) ? CABIN_FAN_PHOTOS : CABIN_PHOTOS);
  const INSTA_FRAME_IDX = 1;
  /* 1번 액자도 같은 한음이 사진 목록을 그대로 쓴다 (예전 INSTA_PHOTOS 는 아래 LEGACY 에 보존) */
  const INSTA_PHOTOS = CABIN_PHOTOS;
  /* ------------------------------------------- (백업 · 2026-12-23 이전) 오두막 액자 사진 목록 — 되돌리기용, 지우지 않는다 */
  const CABIN_PHOTOS_LEGACY = [
    { src: './assets/top_01.jpg', title: '푸드코트 배경, 금발 + 블랙 재킷 옆모습(2컷 합' },
    { src: './assets/top_02.jpg', title: '차 안 셀카, 오렌지빛 조명, 블랙 셔츠' },
    { src: './assets/top_04.jpg', title: '보랏빛 무대 조명, 가죽 재킷(〈Midnight C' },
    { src: './assets/top_05.jpg', title: '화이트 티, 주근깨 메이크업 클로즈업(〈Y Maga' },
    { src: './assets/top_06.jpg', title: '책장 배경, 블랙 수트·보타이에 장미를 든 컷' },
    { src: './assets/top_07.jpg', title: '거울 셀카, 그레이 카디건 + 화이트 티' },
    { src: './assets/top_08.jpg', title: '실버 메탈 재킷, 어두운 배경 정면' },
    { src: './assets/top_10.jpg', title: '백스테이지 거울 앞, 네이비 밴드 재킷' },
    { src: './assets/top_11.jpg', title: '흰 천사 의상 + 날개, 회색 콘크리트 벽 앞' },
    { src: './assets/top_12.jpg', title: '검은 단발, 화이트 셔츠 + 리본 타이 거울 셀카' },
    { src: './assets/top_13.jpg', title: '핑크빛 금발 클로즈업, 브라운 스웨이드 재킷' },
    { src: './assets/top_14.jpg', title: '크리스마스트리 앞 거실, 크림 카디건에 과자를 든 ' },
    { src: './assets/top_15.jpg', title: '비니 + 스트라이프 티, 칠판 앞에 쪼그려 앉은 컷' },
    { src: './assets/top_16.jpg', title: '블랙 후드 + 그래픽 티, 눈 밑 별 스티커' },
    { src: './assets/top_17.jpg', title: '보라 배경 스튜디오, 블랙 블레이저' },
    { src: './assets/top_18.jpg', title: '오버사이즈 블랙 재킷 + 플리츠 팬츠, 스튜디오' },
    { src: './assets/top_19.jpg', title: '백스테이지, 네이비 밴드 재킷 + 타이' },
    { src: './assets/top_20.jpg', title: '거꾸로 누워 찍은 셀카, 데님 재킷, 검은 단발' },
    { src: './assets/top_21.jpg', title: '콘크리트 벽 기댄 컷, 체크 셔츠, 검은 머리' },
    { src: './assets/top_22.jpg', title: '야외 수풀 배경, 화이트 스트라이프 셔츠 + 블랙 ' },
    { src: './assets/top_23.jpg', title: '러그 위에 엎드린 컷, 화이트 니트 + 데님' },
    { src: './assets/top_24.jpg', title: '화이트 프린트 저지, 내려다보는 클로즈업' },
    { src: './assets/top_25.jpg', title: '차 안, 블랙 재킷, 금발 클로즈업' },
    { src: './assets/top_26.jpg', title: '한강 밤 산책, 그레이 니트에 음료를 든 컷' },
    { src: './assets/top_27.jpg', title: '백스테이지, 그래픽 프린트 긴팔 티' },
    { src: './assets/top_28.jpg', title: '거울 셀카, 블랙 블레이저 + 안경' },
    { src: './assets/top_29.jpg', title: '그레이 집업 후드, 옆모습' },
    { src: './assets/top_30.jpg', title: '거울 앞 복도, 블랙 트랙 재킷에 핸드폰을 든 컷' },
    { src: './assets/solo_001.jpg', title: '장한음 #1' },
    { src: './assets/solo_002.jpg', title: '장한음 #2' },
    { src: './assets/solo_003.jpg', title: '장한음 #3' },
    { src: './assets/solo_004.jpg', title: '장한음 #4' },
    { src: './assets/solo_005.jpg', title: '장한음 #5' },
    { src: './assets/solo_006.jpg', title: '장한음 #6' },
    { src: './assets/solo_007.jpg', title: '장한음 #7' },
    { src: './assets/solo_008.jpg', title: '장한음 #8' },
    { src: './assets/solo_009.jpg', title: '장한음 #9' },
    { src: './assets/solo_010.jpg', title: '장한음 #10' },
    { src: './assets/solo_011.jpg', title: '장한음 #11' },
    { src: './assets/solo_012.jpg', title: '장한음 #12' },
    { src: './assets/solo_013.jpg', title: '장한음 #13' },
    { src: './assets/solo_014.jpg', title: '장한음 #14' },
    { src: './assets/solo_015.jpg', title: '장한음 #15' },
    { src: './assets/solo_016.jpg', title: '장한음 #16' },
    { src: './assets/solo_017.jpg', title: '장한음 #17' },
    { src: './assets/solo_018.jpg', title: '장한음 #18' },
    { src: './assets/solo_019.jpg', title: '장한음 #19' },
    { src: './assets/solo_020.jpg', title: '장한음 #20' },
    { src: './assets/solo_021.jpg', title: '장한음 #21' },
    { src: './assets/solo_022.jpg', title: '장한음 #22' },
    { src: './assets/solo_023.jpg', title: '장한음 #23' },
    { src: './assets/solo_024.jpg', title: '장한음 #24' },
    { src: './assets/solo_025.jpg', title: '장한음 #25' },
    { src: './assets/solo_026.jpg', title: '장한음 #26' },
    { src: './assets/solo_027.jpg', title: '장한음 #27' },
    { src: './assets/solo_028.jpg', title: '장한음 #28' },
    { src: './assets/solo_029.jpg', title: '장한음 #29' },
    { src: './assets/solo_030.jpg', title: '장한음 #30' },
    { src: './assets/solo_031.jpg', title: '장한음 #31' },
    { src: './assets/solo_032.jpg', title: '장한음 #32' },
    { src: './assets/solo_033.jpg', title: '장한음 #33' },
    { src: './assets/solo_034.jpg', title: '장한음 #34' },
    { src: './assets/solo_035.jpg', title: '장한음 #35' },
    { src: './assets/solo_036.jpg', title: '장한음 #36' },
    { src: './assets/solo_037.jpg', title: '장한음 #37' },
    { src: './assets/solo_038.jpg', title: '장한음 #38' },
    { src: './assets/solo_039.jpg', title: '장한음 #39' },
    { src: './assets/solo_040.jpg', title: '장한음 #40' },
    { src: './assets/solo_041.jpg', title: '장한음 #41' },
    { src: './assets/solo_042.jpg', title: '장한음 #42' },
    { src: './assets/solo_043.jpg', title: '장한음 #43' },
    { src: './assets/solo_044.jpg', title: '장한음 #44' },
    { src: './assets/solo_045.jpg', title: '장한음 #45' },
    { src: './assets/solo_046.jpg', title: '장한음 #46' },
    { src: './assets/solo_047.jpg', title: '장한음 #47' },
    { src: './assets/solo_048.jpg', title: '장한음 #48' },
    { src: './assets/solo_049.jpg', title: '장한음 #49' },
    { src: './assets/solo_050.jpg', title: '장한음 #50' },
    { src: './assets/solo_051.jpg', title: '장한음 #51' },
    { src: './assets/solo_052.jpg', title: '장한음 #52' },
    { src: './assets/solo_053.jpg', title: '장한음 #53' },
    { src: './assets/solo_054.jpg', title: '장한음 #54' },
    { src: './assets/solo_055.jpg', title: '장한음 #55' },
    { src: './assets/solo_056.jpg', title: '장한음 #56' },
    { src: './assets/solo_057.jpg', title: '장한음 #57' },
    { src: './assets/solo_058.jpg', title: '장한음 #58' },
    { src: './assets/solo_059.jpg', title: '장한음 #59' },
    { src: './assets/solo_060.jpg', title: '장한음 #60' },
    { src: './assets/solo_061.jpg', title: '장한음 #61' },
    { src: './assets/solo_062.jpg', title: '장한음 #62' },
    { src: './assets/solo_063.jpg', title: '장한음 #63' },
    { src: './assets/solo_064.jpg', title: '장한음 #64' },
    { src: './assets/solo_065.jpg', title: '장한음 #65' },
    { src: './assets/solo_066.jpg', title: '장한음 #66' },
    { src: './assets/solo_067.jpg', title: '장한음 #67' },
    { src: './assets/solo_068.jpg', title: '장한음 #68' },
    { src: './assets/solo_069.jpg', title: '장한음 #69' },
    { src: './assets/solo_070.jpg', title: '장한음 #70' },
    { src: './assets/solo_071.jpg', title: '장한음 #71' },
    { src: './assets/solo_072.jpg', title: '장한음 #72' },
    { src: './assets/solo_073.jpg', title: '장한음 #73' },
    { src: './assets/solo_074.jpg', title: '장한음 #74' },
    { src: './assets/solo_075.jpg', title: '장한음 #75' },
    { src: './assets/solo_076.jpg', title: '장한음 #76' },
    { src: './assets/solo_077.jpg', title: '장한음 #77' },
    { src: './assets/solo_078.jpg', title: '장한음 #78' },
    { src: './assets/solo_079.jpg', title: '장한음 #79' },
    { src: './assets/solo_080.jpg', title: '장한음 #80' },
    { src: './assets/solo_081.jpg', title: '장한음 #81' },
    { src: './assets/solo_082.jpg', title: '장한음 #82' },
    { src: './assets/solo_083.jpg', title: '장한음 #83' },
    { src: './assets/solo_084.jpg', title: '장한음 #84' },
    { src: './assets/solo_085.jpg', title: '장한음 #85' },
    { src: './assets/solo_086.jpg', title: '장한음 #86' },
    { src: './assets/solo_087.jpg', title: '장한음 #87' },
    { src: './assets/solo_088.jpg', title: '장한음 #88' },
    { src: './assets/solo_089.jpg', title: '장한음 #89' },
    { src: './assets/solo_090.jpg', title: '장한음 #90' },
    { src: './assets/solo_091.jpg', title: '장한음 #91' },
    { src: './assets/solo_092.jpg', title: '장한음 #92' },
    { src: './assets/solo_093.jpg', title: '장한음 #93' },
    { src: './assets/solo_094.jpg', title: '장한음 #94' },
    { src: './assets/solo_095.jpg', title: '장한음 #95' },
    { src: './assets/solo_096.jpg', title: '장한음 #96' },
    { src: './assets/solo_097.jpg', title: '장한음 #97' },
    { src: './assets/solo_098.jpg', title: '장한음 #98' },
    { src: './assets/solo_099.jpg', title: '장한음 #99' },
    { src: './assets/solo_ex161.jpg?v=20261208na', title: '장한음 #99 (야구장)' },
    { src: './assets/solo_100.jpg', title: '장한음 #100' },
    { src: './assets/solo_101.jpg', title: '장한음 #101' },
    { src: './assets/solo_102.jpg', title: '장한음 #102' },
    { src: './assets/solo_103.jpg', title: '장한음 #103' },
    { src: './assets/solo_104.jpg', title: '장한음 #104' },
    { src: './assets/solo_105.jpg', title: '장한음 #105' },
    { src: './assets/solo_106.jpg', title: '장한음 #106' },
    { src: './assets/solo_107.jpg', title: '장한음 #107' },
    { src: './assets/solo_108.jpg', title: '장한음 #108' },
    { src: './assets/solo_109.jpg', title: '장한음 #109' },
    { src: './assets/solo_110.jpg', title: '장한음 #110' },
    { src: './assets/solo_111.jpg', title: '장한음 #111' },
    { src: './assets/solo_112.jpg', title: '장한음 #112' },
    { src: './assets/solo_113.jpg', title: '장한음 #113' },
    { src: './assets/solo_114.jpg', title: '장한음 #114' },
    { src: './assets/solo_115.jpg', title: '장한음 #115' },
    { src: './assets/solo_116.jpg', title: '장한음 #116' },
    { src: './assets/solo_117.jpg', title: '장한음 #117' },
    { src: './assets/solo_118.jpg', title: '장한음 #118' },
    { src: './assets/solo_119.jpg', title: '장한음 #119' },
    { src: './assets/solo_120.jpg', title: '장한음 #120' },
    { src: './assets/solo_121.jpg', title: '장한음 #121' },
    { src: './assets/solo_122.jpg', title: '장한음 #122' },
    { src: './assets/solo_123.jpg', title: '장한음 #123' },
    { src: './assets/solo_124.jpg', title: '장한음 #124' },
    { src: './assets/solo_125.jpg', title: '장한음 #125' },
    { src: './assets/solo_126.jpg', title: '장한음 #126' },
    { src: './assets/solo_127.jpg', title: '장한음 #127' },
    { src: './assets/solo_128.jpg', title: '장한음 #128' },
    { src: './assets/solo_129.jpg', title: '장한음 #129' },
    { src: './assets/solo_130.jpg', title: '장한음 #130' },
    { src: './assets/solo_131.jpg', title: '장한음 #131' },
    { src: './assets/solo_132.jpg', title: '장한음 #132' },
    { src: './assets/solo_133.jpg', title: '장한음 #133' },
    { src: './assets/solo_134.jpg', title: '장한음 #134' },
    { src: './assets/solo_135.jpg', title: '장한음 #135' },
    { src: './assets/solo_136.jpg', title: '장한음 #136' },
    { src: './assets/solo_137.jpg', title: '장한음 #137' },
    { src: './assets/solo_138.jpg', title: '장한음 #138' },
    { src: './assets/solo_139.jpg', title: '장한음 #139' },
    { src: './assets/solo_140.jpg', title: '장한음 #140' },
    { src: './assets/solo_141.jpg', title: '장한음 #141' },
    { src: './assets/solo_142.jpg', title: '장한음 #142' },
    { src: './assets/solo_143.jpg', title: '장한음 #143' },
    { src: './assets/solo_144.jpg', title: '장한음 #144' },
    { src: './assets/solo_145.jpg', title: '장한음 #145' }
  ];
  const INSTA_PHOTOS_LEGACY = [
    { src: './assets/insta_latest/insta_01.jpg', title: '안경 수트 클로즈업' },
    { src: './assets/insta_latest/insta_02.jpg', title: '안경 스트라이프 수트 셀카' },
    { src: './assets/insta_latest/insta_03.jpg', title: '안경 윙크 수트' },
    { src: './assets/insta_latest/insta_04.jpg', title: '안경 수트 각도 셀카' },
    { src: './assets/insta_latest/insta_05.jpg', title: '안경 수트 혀 빼꼼' },
    { src: './assets/insta_latest/insta_06.jpg', title: '그린 스크린 안경 수트' },
    { src: './assets/insta_latest/insta_07.jpg', title: '육교 위 야경 셀카' },
    { src: './assets/insta_latest/insta_08.jpg', title: '수트 코트 거울 셀카' },
    { src: './assets/insta_latest/insta_09.jpg', title: '화이트 셔츠 타이 셀카' },
    { src: './assets/insta_latest/insta_10.jpg', title: '스트라이프 셔츠 거울 셀카' },
    { src: './assets/insta_latest/insta_11.jpg', title: '차콜 티셔츠 셀카' },
    { src: './assets/insta_latest/insta_12.jpg', title: '안경 수트 로우 앵글' }
  ];

  const frameTexLoader = new THREE.TextureLoader();
  const FRAME_LS_KEY = 'wc_room_frames_v1';
  /* ------------------------------------------- (2026-12-23 pm8) 침대 쪽 팬 후기 액자 2개(2·3) — 움직이는 무음 루프 영상 액자
     윤승 님 — "아그럼 액자 그 두개에 추가할까" → "둘다" → "그 후기몰아넣엇던 액자러"
     · 2번 액자 = 늠곰팡(261220 한음포즈 · 540×960 세로 · 5.30초 · 647KB)
     · 3번 액자 = 🍚(IMG_7472 · 540×960 세로 · 1.87초 · 353KB — 원본 rice.mov 는 1920×1080 + 회전(-90°) 메타라 실제로 보이는 화면은 세로다)
     둘 다 H.264 yuv420p bt709 +faststart · 오디오 트랙 없는 완전 무음(muted) 장식용 영상 액자.
     세로형 TV·콘서트장 오디오와는 완전히 독립 — 소리를 내지 않는다.
     오두막 밖(!state.inCabin)에서는 pause() 로 디코더·CPU 를 아끼고, 오두막 안(state.inCabin)에서만 play().
     포스터(jpg)를 먼저 걸어 두고 readyState>=2 가 되면 VideoTexture 로 바꿔 검은 화면 깜빡임이 없다.
     클릭하면 영상 → 팬 후기 사진(aya_01~10) 슬라이드 → 한 바퀴 돌면 다시 영상 순으로 순환한다.
     기존 aya_01~10 사진 파일·목록은 지우지 않고 그대로 보존. */
  const CABIN_FRAME_VIDEOS = {
    2: { src: './assets/fancon_frames/video_neum.mp4', poster: './assets/fancon_frames/video_neum_poster.jpg', title: '늠곰팡 · 261220 한음포즈', w: 540, h: 960 },
    3: { src: './assets/fancon_frames/video_rice.mp4', poster: './assets/fancon_frames/video_rice_poster.jpg', title: '🍚 · 261220 팬콘', w: 540, h: 960 },
  };
  const CABIN_FRAME_VIDEO_IDXS = [2, 3];
  const cabinFrameVideo = {};   // fi → { video, tex, usingVideo, mode:'video'|'photo', posterTex, posterSrc }
  function isCabinFrameVideoIdx(fi) { return !!CABIN_FRAME_VIDEOS[fi]; }
  function cabinFramePic(frameGroup) {
    let pic = null;
    if (frameGroup) frameGroup.traverse((c) => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') pic = c; });
    return pic;
  }
  function cabinFrameGroup(fi) {
    return (world.roomFrames || []).find((f) => f.userData && f.userData.frameIdx === fi) || null;
  }
  function cabinFrameVideoIsMode(fi) {
    const st = cabinFrameVideo[fi];
    return (st ? st.mode : 'video') === 'video';
  }
  /* 포스터(jpg) — 영상 준비 전·실패 시에도 빈 검정 화면 대신 이 사진이 보인다 */
  function applyCabinFrameVideoPoster(fi) {
    const spec = CABIN_FRAME_VIDEOS[fi];
    const fg = cabinFrameGroup(fi);
    const pic = cabinFramePic(fg);
    if (!spec || !fg || !pic) return;
    const st = cabinFrameVideo[fi] || (cabinFrameVideo[fi] = { video: null, tex: null, usingVideo: false, mode: 'video', posterTex: null, posterSrc: '' });
    const applyTex = (tex) => {
      if (st.mode !== 'video') return;          // 그새 사진 모드로 바뀌었으면 무시
      if (st.usingVideo && st.tex && pic.material.map === st.tex) return;   // 이미 영상이 붙었으면 그대로
      pic.material.toneMapped = false;
      pic.material.fog = false;
      pic.material.color.setHex(0xffffff);
      pic.material.map = tex;
      pic.material.needsUpdate = true;
      pic.receiveShadow = false;
      pic.castShadow = false;
      try { fitCabinFrameToPhoto(fg, spec.w, spec.h); } catch (e) {}
    };
    if (st.posterTex && st.posterSrc === spec.poster) { applyTex(st.posterTex); return; }
    st.posterSrc = spec.poster;
    frameTexLoader.load(spec.poster, (pt) => {
      const maxAniso = (renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy) ? renderer.capabilities.getMaxAnisotropy() : 8;
      pt.colorSpace = THREE.SRGBColorSpace;
      pt.generateMipmaps = true;
      pt.minFilter = THREE.LinearMipmapLinearFilter;
      pt.magFilter = THREE.LinearFilter;
      pt.anisotropy = Math.min(8, maxAniso);
      pt.needsUpdate = true;
      st.posterTex = pt;
      applyTex(pt);
    }, undefined, () => {});
  }
  /* 영상 준비 완료(readyState>=2) → THREE.VideoTexture 로 교체 (원본 색감: SRGB · 톤매핑/안개 없음) */
  function attachCabinFrameVideoTexture(fi) {
    const spec = CABIN_FRAME_VIDEOS[fi];
    const st = cabinFrameVideo[fi];
    if (!spec || !st || !st.video) return;
    if (st.mode !== 'video') return;
    const v = st.video;
    if (v.readyState < 2) return;               // 아직 첫 프레임 전 — 포스터 유지
    const fg = cabinFrameGroup(fi);
    const pic = cabinFramePic(fg);
    if (!fg || !pic) return;
    if (!st.tex || st.tex.image !== v) {
      if (st.tex) { try { st.tex.dispose(); } catch (e) {} st.tex = null; }
      const maxAniso = (renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy) ? renderer.capabilities.getMaxAnisotropy() : 8;
      const t = new THREE.VideoTexture(v);
      t.colorSpace = THREE.SRGBColorSpace;
      t.minFilter = THREE.LinearFilter;
      t.magFilter = THREE.LinearFilter;
      t.generateMipmaps = false;
      t.anisotropy = Math.min(8, maxAniso);
      t.needsUpdate = true;
      st.tex = t;
    }
    if (pic.material.map !== st.tex) {
      pic.material.toneMapped = false;
      pic.material.fog = false;
      pic.material.color.setHex(0xffffff);
      pic.material.map = st.tex;
      pic.material.needsUpdate = true;
      pic.receiveShadow = false;
      pic.castShadow = false;
    }
    st.usingVideo = true;
    try { fitCabinFrameToPhoto(fg, spec.w, spec.h); } catch (e) {}
  }
  function cabinFrameVideoEl(fi) {
    const spec = CABIN_FRAME_VIDEOS[fi];
    if (!spec) return null;
    let st = cabinFrameVideo[fi];
    if (!st) st = cabinFrameVideo[fi] = { video: null, tex: null, usingVideo: false, mode: 'video', posterTex: null, posterSrc: '' };
    if (st.video) return st;
    const v = document.createElement('video');
    v.id = 'cabin-frame-video-' + fi;
    v.className = 'cabin-frame-video';
    v.setAttribute('playsinline', '');
    v.setAttribute('webkit-playsinline', '');
    v.setAttribute('aria-hidden', 'true');
    v.setAttribute('disablepictureinpicture', '');
    v.setAttribute('preload', 'auto');
    v.muted = true;
    v.defaultMuted = true;
    v.volume = 0;
    v.loop = true;
    v.playsInline = true;
    v.src = spec.src;
    if (spec.poster) v.poster = spec.poster;
    /* iOS 사파리는 opacity:0·z-index:-1 이면 프레임 디코딩을 멈추거나 검게 뜬다 — 0.001 로 둔다 (세로형 TV 영상과 같은 방식) */
    v.style.cssText = 'position:fixed;left:0;top:0;width:2px;height:2px;opacity:0.001;pointer-events:none;z-index:-1;';
    const swap = () => { if (st.video === v) attachCabinFrameVideoTexture(fi); };
    v.addEventListener('loadeddata', swap);
    v.addEventListener('canplay', swap);
    v.addEventListener('playing', swap);
    v.addEventListener('error', () => { if (st.video === v) st.failed = true; });
    document.body.appendChild(v);
    st.video = v;
    return st;
  }
  /* 오두막에 들어갈 때: 두 액자를 영상 모드로 되돌리고 무음 자동 루프 재생 */
  function startCabinFrameVideos() {
    if (!world || !world.roomFrames) return;
    for (const fi of CABIN_FRAME_VIDEO_IDXS) {
      const spec = CABIN_FRAME_VIDEOS[fi];
      if (!spec) continue;
      const st = cabinFrameVideoEl(fi);
      if (!st || !st.video) continue;
      const v = st.video;
      st.mode = 'video';
      st.usingVideo = false;
      v.muted = true; v.defaultMuted = true; v.volume = 0;
      v.loop = true; v.playsInline = true;
      applyCabinFrameVideoPoster(fi);           // 먼저 포스터 — 영상이 준비되면 VideoTexture 로 교체
      attachCabinFrameVideoTexture(fi);         // 이미 준비돼 있으면 바로 영상
      if (v.paused) { try { const p = v.play(); if (p && p.catch) p.catch(() => {}); } catch (e) {} }
    }
  }
  /* 오두막을 나가면: 두 영상 모두 pause() — CPU·디코더 절약 (사운드는 원래 내지 않는다) */
  function pauseCabinFrameVideos() {
    for (const fi of Object.keys(cabinFrameVideo)) {
      const st = cabinFrameVideo[fi];
      if (st && st.video) { try { st.video.pause(); } catch (e) {} }
    }
  }
  /* 액자 2·3 클릭: 영상 → 팬 후기 사진 슬라이드 → 한 바퀴 다 돌면 다시 영상 */
  function cycleCabinFrameVideoPhoto(frameGroup) {
    if (!frameGroup) return;
    const fi = frameGroup.userData ? frameGroup.userData.frameIdx : undefined;
    const spec = CABIN_FRAME_VIDEOS[fi];
    if (!spec) return;
    const list = framePhotoList(fi);
    const st = cabinFrameVideo[fi] || (cabinFrameVideo[fi] = { video: null, tex: null, usingVideo: false, mode: 'video', posterTex: null, posterSrc: '' });
    const def = (typeof FRAME_FAN_DEFAULT[fi] === 'number') ? FRAME_FAN_DEFAULT[fi] : 0;
    if (st.mode === 'video') {
      st.mode = 'photo';
      st.usingVideo = false;
      if (st.video) { try { st.video.pause(); } catch (e) {} }
      frameGroup.userData.curPhotoIdx = -1;     // 같은 인덱스라도 다시 걸리도록
      applyFramePhoto(frameGroup, def);
      saveFramePhotos();
      playPhotoSfx();
      toast('🖼️ 팬 후기 사진이에요 · 한 번 더 누르면 다음 사진', 1900);
      return;
    }
    const cur = typeof frameGroup.userData.curPhotoIdx === 'number' ? frameGroup.userData.curPhotoIdx : def;
    const next = ((cur + 1) % list.length + list.length) % list.length;
    if (next === def) {
      /* 후기 사진을 한 바퀴 다 돌았으면 다시 움직이는 영상 액자로 */
      st.mode = 'video';
      st.usingVideo = false;
      if (st.video) {
        st.video.muted = true; st.video.volume = 0; st.video.loop = true;
        if (st.video.paused) { try { const p = st.video.play(); if (p && p.catch) p.catch(() => {}); } catch (e) {} }
      }
      applyCabinFrameVideoPoster(fi);
      attachCabinFrameVideoTexture(fi);
      playPhotoSfx();
      toast('🎞️ 움직이는 영상 액자로 돌아왔어요', 1600);
      return;
    }
    applyFramePhoto(frameGroup, next);
    saveFramePhotos();
    playPhotoSfx();
  }
  window.__cabinFrameVideos = () => CABIN_FRAME_VIDEO_IDXS.map((fi) => {
    const st = cabinFrameVideo[fi] || {};
    const v = st.video || null;
    const fg = cabinFrameGroup(fi);
    const pic = cabinFramePic(fg);
    return {
      idx: fi, mode: st.mode || 'video', usingVideo: !!st.usingVideo,
      src: v ? (v.currentSrc || v.src || '') : null,
      paused: v ? v.paused : null, muted: v ? v.muted : null, loop: v ? v.loop : null,
      readyState: v ? v.readyState : 0,
      currentTime: v ? +Number(v.currentTime || 0).toFixed(2) : null,
      w: v ? v.videoWidth : 0, h: v ? v.videoHeight : 0,
      mapIsVideoTex: !!(pic && pic.material && st.tex && pic.material.map === st.tex),
      mapIsPoster: !!(pic && pic.material && st.posterTex && pic.material.map === st.posterTex),
      fog: pic ? pic.material.fog : null, toneMapped: pic ? pic.material.toneMapped : null,
      colorSpace: pic && pic.material.map ? (pic.material.map.colorSpace || null) : null,
      fit: fg ? fg.userData.fitScale || null : null,
    };
  });
  window.__cycleCabinFrameVideoPhoto = cycleCabinFrameVideoPhoto;
  /* 2026-12-11 로딩 최적화 — 액자 사진(28장 풀 · 기본 8장)은 광장 첫 화면에 보이지 않는다.
     저장된 선택만 기억해 두고, 오두막에 다가가거나 들어갈 때 실제 이미지를 받아 건다. */
  let cabinPhotoWarm = false;
  const pendingFramePhoto = new Map();
  function saveFramePhotos() {
    if (!world.roomFrames) return;
    const saved = {};
    for (const rf of world.roomFrames) {
      const fi = rf.userData.frameIdx;
      const pi = rf.userData.curPhotoIdx;
      if (typeof fi === 'number' && typeof pi === 'number') saved[fi] = pi;
    }
    try { localStorage.setItem(FRAME_LS_KEY, JSON.stringify(saved)); } catch (_) {}
  }
  /* 2026-12-23 윤승 님 — "액자는 사진비율에 맞게 늘려줘" · "ㅋㅡ기좀만 거 키워주고"
     사진 실제 비율(w/h)에 맞춰 액자 그룹을 x·y 로 늘리고, 원본(4.46×5.26)보다 약 1.22배 크게,
     세로형 TV·인접 액자·천장·벽난로와 겹치지 않게 상한(maxW 6.0 · maxH 6.6) 안에서 클램프한다. */
  const FRAME_BASE_W = 4.46, FRAME_BASE_H = 5.26, FRAME_PIC_W = 3.3, FRAME_PIC_H = 4.1;
  const FRAME_SIZE_BOOST = 1.22;        // 2026-12-23 — 기존 액자보다 약 1.22배(1.15~1.25배 범위)
  const FRAME_MAX_OUTER_W = 6.0, FRAME_MAX_OUTER_H = 6.6;
  function fitCabinFrameToPhoto(frameGroup, iw, ih) {
    if (!frameGroup || !(iw > 0) || !(ih > 0)) return;
    const a = iw / ih;
    let picW, picH;
    if (a > FRAME_PIC_W / FRAME_PIC_H) { picW = FRAME_PIC_W; picH = FRAME_PIC_W / a; }
    else { picH = FRAME_PIC_H; picW = FRAME_PIC_H * a; }
    picW *= FRAME_SIZE_BOOST; picH *= FRAME_SIZE_BOOST;
    let sx = picW / FRAME_PIC_W, sy = picH / FRAME_PIC_H;
    const k = Math.min(1, FRAME_MAX_OUTER_W / (FRAME_BASE_W * sx), FRAME_MAX_OUTER_H / (FRAME_BASE_H * sy));
    sx *= k; sy *= k;
    frameGroup.scale.set(sx, sy, 1);
    frameGroup.userData.fitScale = { sx, sy };
  }
  function applyFramePhoto(frameGroup, photoIdx) {
    if (!frameGroup) return;
    /* 2026-12-23 pm4 — 액자마다 사진 풀이 다르다: 침대 쪽 2개(2·3)는 팬 후기(aya_*), 나머지는 한음이 사진(kkikki_*) */
    const frameIdx = frameGroup.userData ? frameGroup.userData.frameIdx : undefined;
    const list = framePhotoList(frameIdx);
    const pIdx = ((photoIdx % list.length) + list.length) % list.length;
    if (!list[pIdx]) return;
    /* 2026-12-23 pm8 — 침대 쪽 액자 2·3 은 기본이 움직이는 영상 액자. 영상 모드일 때는 사진으로 덮지 않고 선택만 기억한다 */
    if (isCabinFrameVideoIdx(frameIdx) && cabinFrameVideoIsMode(frameIdx)) {
      frameGroup.userData.curPhotoIdx = pIdx;
      return;
    }
    if (!cabinPhotoWarm) {
      /* 아직 안 보이는 실내 액자 — 선택만 기억하고 이미지는 나중에 */
      if (typeof frameIdx === 'number') {
        frameGroup.userData.curPhotoIdx = pIdx;
        pendingFramePhoto.set(frameIdx, pIdx);
      }
      return;
    }
    if (frameGroup.userData.curPhotoIdx === pIdx) return;
    let pic = null;
    frameGroup.traverse((c) => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') pic = c; });
    if (!pic) return;
    frameGroup.userData.curPhotoIdx = pIdx;
    const targetIdx = pIdx;
    frameTexLoader.load(list[pIdx].src, (tex) => {
      if (frameGroup.userData.curPhotoIdx !== targetIdx) return;
      /* 2026-12-23 윤승 님 — "최대한 원본사진처럼 보이기" · "지금은 좀 어두운필더씌인거같아":
         원본 색감·선명도 그대로 (SRGB · 밉맵 · 최대 8x anisotropy · 톤매핑/안개 없음) */
      const maxAniso = (renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy) ? renderer.capabilities.getMaxAnisotropy() : 8;
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.generateMipmaps = true;
      tex.minFilter = THREE.LinearMipmapLinearFilter;
      tex.magFilter = THREE.LinearFilter;
      tex.anisotropy = Math.min(8, maxAniso);
      tex.needsUpdate = true;
      pic.material.toneMapped = false;
      pic.material.fog = false;
      pic.material.color.setHex(0xffffff);
      pic.material.map = tex;
      pic.material.needsUpdate = true;
      pic.receiveShadow = false;
      pic.castShadow = false;
      /* 사진 실제 비율에 맞게 액자(테두리·사진면) 크기 조정 + 기존보다 살짝 크게 (1번 자동 회전 액자도 매번 적용) */
      try {
        const img = tex.image || {};
        const iw = Number(img.naturalWidth || img.width) || 0;
        const ih = Number(img.naturalHeight || img.height) || 0;
        if (iw > 0 && ih > 0) fitCabinFrameToPhoto(frameGroup, iw, ih);
      } catch (e) {}
    });
  }
  /* 오두막에 다가가거나 들어갈 때 액자 사진을 한꺼번에 건다.
     저장된 선택(localStorage·서버)이 있으면 그 사진, 없으면 world.js 가 들고 있던 기본 사진.
     서버 상태는 이때 처음 읽는다(첫 화면에서는 실내용 요청을 보내지 않는다).
     immediate=true 면 서버 응답을 기다리지 않고 기본 사진부터 바로 건다(문으로 들어갈 때). */
  function warmCabinFrames(immediate) {
    if (cabinPhotoWarm || !world.roomFrames) return;
    cabinPhotoWarm = true;
    let saved = null;
    try {
      const raw = localStorage.getItem(FRAME_LS_KEY);
      if (raw) saved = JSON.parse(raw);
    } catch (_) {}
    const applyOne = (rf, idx) => {
      rf.userData.curPhotoIdx = -1;      // 한 번 더 걸리도록
      applyFramePhoto(rf, idx);
    };
    const defaultIdxFor = (rf) => {
      const fi = rf.userData.frameIdx;
      if (fi === 2 || fi === 3) return FRAME_FAN_DEFAULT[fi];   // 침대 쪽 2개: 대표 후기 사진 고정 (2→aya_01 · 3→aya_10)
      const list = framePhotoList(fi);
      const def = String(rf.userData.defaultPhotoSrc || '');
      const tail = def ? def.split('/').pop() : '';
      let idx = tail ? list.findIndex((p) => p && String(p.src || '').includes(tail)) : -1;
      if (idx < 0) idx = fi % list.length;
      return idx;
    };
    /* 1) 기기 저장값 먼저 */
    for (const rf of world.roomFrames) {
      const fi = rf.userData.frameIdx;
      const list = framePhotoList(fi);
      const savedIdx = pendingFramePhoto.has(fi) ? pendingFramePhoto.get(fi)
        : (saved && typeof saved[fi] === 'number' ? saved[fi] : null);
      /* 사진 풀이 24장 → 14장(한음이)/10장(팬 후기)으로 나뉘었어도 저장값은 그 풀 안의 인덱스로 접어서 유지 */
      if (savedIdx != null) applyOne(rf, ((savedIdx % list.length) + list.length) % list.length);
    }
    pendingFramePhoto.clear();
    /* 2) 서버 상태를 읽고 나서도 남은 액자는 기본 사진으로 */
    let filled = false;
    const fillDefaults = () => {
      if (filled) return;
      filled = true;
      for (const rf of world.roomFrames) {
        if (typeof rf.userData.curPhotoIdx === 'number' && rf.userData.curPhotoIdx >= 0) continue;
        applyOne(rf, defaultIdxFor(rf));
      }
    };
    if (immediate) fillDefaults();
    else {
      Promise.race([
        Promise.resolve().then(() => loadRoomStateRemote()).catch(() => {}),
        new Promise((r) => setTimeout(r, 1200)),
      ]).then(fillDefaults).catch(fillDefaults);
    }
    /* 2026-12-23 — 액자 사진 목록이 팬콘 24장으로 바뀌어, 예전에 저장된 photoIdx(100번대 등)가
       % 24 로 접히면서 서로 다른 액자에 같은 사진이 걸릴 수 있다 — 한 번 훑어 겹치면 안 쓴 사진으로 바꾼다. */
    setTimeout(() => { try { dedupeFanconFrames(); } catch (e) {} }, 250);
    setTimeout(() => { try { dedupeFanconFrames(); } catch (e) {} }, 1400);
  }
  /* 액자 사진 — 같은 풀(한음이 사진 / 팬 후기 사진) 안에서만 겹치지 않게 다시 고른다 (2026-12-23 pm4) */
  function dedupeFanconFrames() {
    if (!world.roomFrames || !cabinPhotoWarm) return;
    const usedByPool = { han: new Set(), fan: new Set() };
    for (const rf of world.roomFrames) {
      const fi = rf.userData.frameIdx;
      const list = framePhotoList(fi);
      const poolKey = isFanFrameIdx(fi) ? 'fan' : 'han';
      const used = usedByPool[poolKey];
      let cur = typeof rf.userData.curPhotoIdx === 'number' ? rf.userData.curPhotoIdx : -1;
      if (cur < 0) continue;
      cur = ((cur % list.length) + list.length) % list.length;
      if (used.has(cur)) {
        let pick = poolKey === 'han' ? pickFramePhotoIdx(new Set([...used, cur])) : -1;
        if (pick < 0) {
          for (let k = 1; k <= list.length; k++) { const c = (cur + k) % list.length; if (!used.has(c)) { pick = c; break; } }
        }
        const ni = pick >= 0 ? pick : (cur + 1) % list.length;
        applyFramePhoto(rf, ni);
        cur = ni;
      }
      used.add(cur);
    }
  }
  window.__dedupeFanconFrames = dedupeFanconFrames;
  window.__warmCabinFrames = warmCabinFrames;
  /* 첫 화면에서는 사진을 받지 않는다 — 저장값은 기억만 (실제 적용은 warmCabinFrames) */
  /* 액자 랜덤: 윤승 님이 찾는 쥐양이 사진(solo_ex161, '장한음 #99 (야구장)')은 다른 사진보다 20배 자주 나오게 한다.
     후보 풀에 20번 넣되, 이미 다른 액자에 걸린 사진은 빼서 같은 사진이 겹치지 않게 한다. */
  const FRAME_FEATURED_IDX = CABIN_PHOTOS.findIndex((p) => p && String(p.src || '').includes('solo_ex161'));
  const FRAME_FEATURED_WEIGHT = 20;
  function pickFromList(list, used) {
    const pool = [];
    const featured = list === CABIN_PHOTOS ? FRAME_FEATURED_IDX : -1;
    for (let i = 0; i < list.length; i++) {
      if (used.has(i)) continue;
      const weight = (i === featured && featured >= 0) ? FRAME_FEATURED_WEIGHT : 1;
      for (let k = 0; k < weight; k++) pool.push(i);
    }
    return pool.length ? pool[Math.floor(Math.random() * pool.length)] : -1;
  }
  function pickFramePhotoIdx(used) {
    return pickFromList(CABIN_PHOTOS, used);
  }
  function randomizeFramePhoto(frameGroup) {
    if (!frameGroup) return;
    /* 사진판 메시를 눌렀을 때도 선택이 프레임 그룹에 남도록 그룹으로 맞춘다 */
    if (frameGroup && !(world.roomFrames || []).includes(frameGroup)) {
      let o = frameGroup;
      while (o && !(world.roomFrames || []).includes(o)) o = o.parent;
      if (!o) return;
      frameGroup = o;
    }
    const fi = frameGroup.userData.frameIdx;
    /* 2026-12-23 pm4 — 수동으로 눌러 바꿀 때도 액자별 풀 안에서만(침대 쪽 2개는 팬 후기, 나머지는 한음이 사진) */
    const list = framePhotoList(fi);
    const curIdx = typeof frameGroup.userData.curPhotoIdx === 'number' ? frameGroup.userData.curPhotoIdx : (fi || 0);
    const curMod = ((curIdx % list.length) + list.length) % list.length;
    const used = new Set([curMod]);
    if (world.roomFrames) {
      for (const rf of world.roomFrames) {
        if (rf !== frameGroup && framePhotoList(rf.userData.frameIdx) === list) {
          const ri = typeof rf.userData.curPhotoIdx === 'number' ? rf.userData.curPhotoIdx : (rf.userData.frameIdx || 0);
          used.add(((ri % list.length) + list.length) % list.length);
        }
      }
    }
    const pickedIdx = pickFromList(list, used);
    const nextIdx = pickedIdx >= 0 ? pickedIdx : (curMod + 1) % list.length;
    applyFramePhoto(frameGroup, nextIdx);
    saveFramePhotos();
    if (typeof fi === 'number') {
      saveRoomStateRemote('room_frame_' + fi, 'room_frame', nextIdx);
      broadcast('room_frame', { frameIdx: fi, photoIdx: nextIdx });
    }
    playPhotoSfx();
  }
  window.__saveRoomFramesLocal = saveFramePhotos;
  window.__applyRoomFrameByIdx = (fi, photoIdx) => {
    if (!world.roomFrames) return false;
    const rf = world.roomFrames.find((f) => f.userData && f.userData.frameIdx === fi);
    if (!rf) return false;
    const list = framePhotoList(fi);
    const n = Number(photoIdx);
    if (!isFinite(n) || !list.length) return false;
    /* 예전 24장 기준 서버 저장값도 이 액자의 풀(14장/10장) 안 인덱스로 접어서 적용 */
    const idx = ((Math.trunc(n) % list.length) + list.length) % list.length;
    applyFramePhoto(rf, idx);
    return true;
  };
  let instaTimer = null;
  /* 2026-12-23 pm4 윤승 님 — "액자 자동으로 안바뀌게": 6초마다 1번 액자를 넘기던 자동 회전을 끈다(수동으로 눌러 바꾸는 건 유지) */
  const FRAME_AUTO_ROTATE = false;
  function startInstaRotation() {
    if (!FRAME_AUTO_ROTATE) return;
    if (instaTimer) return;
    instaTimer = setInterval(() => {
      if (!state.inCabin || !world.roomFrames) return;
      const rf = world.roomFrames.find((f) => f.userData && f.userData.frameIdx === INSTA_FRAME_IDX);
      if (!rf) return;
      const cur = typeof rf.userData.curPhotoIdx === 'number' ? rf.userData.curPhotoIdx : 0;
      const next = (cur + 1) % INSTA_PHOTOS.length;
      applyFramePhoto(rf, next);
    }, 6000);
  }
  function stopInstaRotation() {
    if (instaTimer) { clearInterval(instaTimer); instaTimer = null; }
  }
  /* 서버의 액자 상태는 오두막에 들어갈 때(enterCabin → loadRoomStateRemote) 읽는다 —
     첫 화면에서는 실내용 요청을 보내지 않는다 (2026-12-11 로딩 최적화) */
  let pmIdx = 0;
  function openPhotoModal(idx) {
    pmIdx = ((idx % CABIN_PHOTOS.length) + CABIN_PHOTOS.length) % CABIN_PHOTOS.length;
    const modal = document.getElementById('photo-modal');
    const img = document.getElementById('pm-img');
    const title = document.getElementById('pm-title');
    const cnt = document.getElementById('pm-count');
    if (!modal || !img) return;
    img.src = CABIN_PHOTOS[pmIdx].src;
    if (title) title.textContent = '🖼️ ' + CABIN_PHOTOS[pmIdx].title;
    if (cnt) cnt.textContent = (pmIdx + 1) + ' / ' + CABIN_PHOTOS.length;
    modal.style.display = 'flex';
  }
  const pmClose = document.getElementById('pm-close');
  const pmPrev = document.getElementById('pm-prev');
  const pmNext = document.getElementById('pm-next');
  const pmModal = document.getElementById('photo-modal');
  if (pmClose) pmClose.addEventListener('click', () => { if (pmModal) pmModal.style.display = 'none'; });
  if (pmModal) pmModal.addEventListener('click', (e) => { if (e.target === pmModal) pmModal.style.display = 'none'; });
  if (pmPrev) pmPrev.addEventListener('click', (e) => { e.stopPropagation(); openPhotoModal(pmIdx - 1); });
  if (pmNext) pmNext.addEventListener('click', (e) => { e.stopPropagation(); openPhotoModal(pmIdx + 1); });
  const pmStage = document.getElementById('pm-stage');
  if (pmStage) {
    let sx = 0;
    pmStage.addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; }, { passive: true });
    pmStage.addEventListener('touchend', (e) => {
      const dx = e.changedTouches[0].clientX - sx;
      if (Math.abs(dx) > 36) openPhotoModal(pmIdx + (dx < 0 ? 1 : -1));
    }, { passive: true });
  }

  if (world.cabinRoom) world.cabinRoom.visible = false;
  function enterCabin() {
    if (isSittingOutside()) standUpOutside();
    if (!world.roomOriginY) return;
    try { window.__trackClick('cabin'); } catch (_) {}
    state.inCabin = true;
    enterCabinAudioIsolation();      // 2026-12-23 pm4 — 오두막 안: 야외 소리(BGM·전광판·무대 LED) 전부 끄고 세로형 TV 소리만
    if (typeof warmCabinFrames === 'function') warmCabinFrames(true);
    /* 2026-12-23 pm4 윤승 님 "액자 자동으로 안바뀌게" — 자동 회전 OFF (startInstaRotation 은 FRAME_AUTO_ROTATE=false 라 동작하지 않음) */
    startInstaRotation();
    startVerticalTv();
    startCabinFrameVideos();         // 2026-12-23 pm8 — 침대 쪽 액자 2·3: 무음 루프 영상 액자 재생 시작
    if (world.cabinRoom) world.cabinRoom.visible = true;
    /* 실내에서는 그림자 맵을 새로 그리지 않는다 (enabled 를 끄면 모든 재질이 다시 컴파일되어 멈칫한다) */
    renderer.shadowMap.autoUpdate = false;
    player.pos.set(0, world.roomOriginY + 0.04, 7.5);
    player.baseY = world.roomOriginY + 0.04;
    player.yaw = Math.PI;
    player.targetYaw = Math.PI;
    view.yaw = 0;
    view.pitch = 0.30;
    view.dist = (window.innerWidth / Math.max(1, window.innerHeight) < 0.72) ? 15.5 : 12.2;
    view.target.set(0, world.roomOriginY + 1.2, 7.5);
    camera.position.set(0, world.roomOriginY + 5.8, 18.0);
    loadRoomStateRemote();
    others.forEach((a) => {
      if (a.target && a.target.y > 50) a.root.position.copy(a.target);
      a.root.visible = true;
    });
    if (world.concertScreen && world.concertScreen.video && !world.concertScreen.muted) {
      const cv = world.concertScreen.video;
      if (!(CONC_AUDIO.gain && CONC_AUDIO.nodeEl === cv && CONC_AUDIO.ctx && CONC_AUDIO.ctx.state === 'running')) {
        cv.volume = concertScreenTargetVol();
      }
      CONC_AUDIO.vol = concertScreenTargetVol();
    }
    broadcastPos();
    playDoorSfx(false);
    toast('🏠 집에 들어왔어요! 사물들을 눌러보세요');
    updateContextUI();
  }
  function exitCabin() {
    try {
      if (state.roomPose === 'piano') broadcast('piano_play', { id: myId, nick: myNick, active: false });
      stopPianoRoomEffect();
    } catch {}
    if (typeof getMyHgRoom === 'function' && getMyHgRoom()) leaveHalliQueue();
    stopInstaRotation();
    stopVerticalTv();
    try { if (world.roomTV) world.roomTV.setMuted(true); } catch (e) {}   // pm5 — 나가면 세로형 TV 즉시 정지·음소거
    pauseCabinFrameVideos();         // 2026-12-23 pm8 — 나가면 액자 영상 2개도 일시정지(디코더/CPU 절약)
    closeVerticalTvSheet();
    state.inCabin = false;
    state.roomPose = null;
    state._prePosePos = null;
    exitCabinAudioIsolation();       // 2026-12-23 pm4 — 나가면 야외 소리 원래 상태로 복원
    /* 2026-12-23 pm5 윤승 님 — "오두막에서 나오니까 카툰나오는데 공연장소리들리게해야지":
       BGM 을 무조건 되살리지 않고, 전광판/무대 LED 가 소리를 낼 상황이면 그쪽을 먼저 재생·음소거 해제한다.
       (플레이어 위치가 정해진 뒤 exitCabin 맨 끝에서 resumeOutdoorAudioAfterCabin() 호출) */
    if (world.cabinRoom) world.cabinRoom.visible = false;
    if (world.concertScreen && world.concertScreen.video && !world.concertScreen.muted) {
      const cv = world.concertScreen.video;
      if (!(CONC_AUDIO.gain && CONC_AUDIO.nodeEl === cv && CONC_AUDIO.ctx && CONC_AUDIO.ctx.state === 'running')) {
        cv.volume = concertScreenTargetVol();
      }
      CONC_AUDIO.vol = concertScreenTargetVol();
    }
    renderer.shadowMap.autoUpdate = true;
    deer.root.rotation.x = 0;
    deer.root.rotation.z = 0;
    deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
    const dp = world.cabinDoorPos || new THREE.Vector3(-14, groundHeight(-14, -13), -13);
    const dLen = Math.hypot(dp.x, dp.z) || 1;
    const ex = dp.x + (-dp.x / dLen) * 2.5;
    const ez = dp.z + (-dp.z / dLen) * 2.5;
    player.pos.set(ex, groundHeight(ex, ez), ez);
    player.baseY = player.pos.y;
    const facePlaza = Math.atan2(-ex, -ez);
    player.yaw = facePlaza;
    player.targetYaw = facePlaza;
    deer.root.position.copy(player.pos);
    deer.root.rotation.y = player.yaw;
    view.yaw = 0.0;
    view.pitch = 0.24;
    view.dist = (window.innerWidth / Math.max(1, window.innerHeight) < 0.72) ? 15.5 : 12.2;
    /* 카메라가 무대 정면을 바라보고 있을 때 조금 더 위쪽을 타겟팅해 무대와 전광판 전체를 담는다 */
    let extraTargetY = 0;
    if (CONC.inHall && world.concertStagePos) {
      const distToStage = dist2(player.pos, world.concertStagePos);
      if (distToStage < 32) extraTargetY = clamp((32 - distToStage) / 18, 0, 1) * 1.35;
    }
    view.target.set(player.pos.x, player.pos.y + 1.15 + extraTargetY, player.pos.z);
    snapCamera();
    try { resumeOutdoorAudioAfterCabin(); } catch (e) {}   // pm5 — 전광판/공연장 소리 우선 (BGM 은 양보)
    playDoorSfx(true);
    toast('🌲 광장으로 나왔어요');
    updateContextUI();
  }
  window.__enterCabinForGame = enterCabin;
  window.__exitCabinForGame = exitCabin;
  if (ctxCabin) {
    let _lastCabTap = 0;
    const onCabTap = (e) => {
      e.stopPropagation();
      if (e.cancelable) e.preventDefault();
      const now = performance.now();
      if (now - _lastCabTap < 400) return;
      _lastCabTap = now;
      if (state.inCabin) exitCabin();
      else enterCabin();
    };
    ctxCabin.addEventListener('touchend', onCabTap, { passive: false });
    ctxCabin.addEventListener('click', onCabTap);
  }

  const sfInvMid = document.getElementById('sf-inv-mid');
const sfInvNo = document.getElementById('sf-inv-no');

const SF_LS_KEY = 'haneum_snowfight_records_v1';
const sf = {
  active: false,
  endsAt: 0,
  lastSec: -1,
  botTick: 0,
  isHost: false,
  oppId: '',
  oppNick: '눈사람 봇',
  myScore: 0,
  oppScore: 0,
};
let sfRecords = [];
let pendingInvite = null;

function loadSfLocal() {
  try { return JSON.parse(localStorage.getItem(SF_LS_KEY) || '[]'); } catch { return []; }
}
function saveSfLocal(list) {
  try { localStorage.setItem(SF_LS_KEY, JSON.stringify(list.slice(0, 40))); } catch {}
}

async function fetchSfRecords() {
  let local = loadSfLocal();
  try {
    const res = await fetch(`${SB_URL}/rest/v1/${TABLE}?slot_index=eq.999&order=created_at.desc&limit=40`, {
      headers: { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}` },
    });
    if (res.ok) {
      const rows = await res.json();
      if (Array.isArray(rows)) {
        sfRecords = rows.map((r) => {
          try {
            const d = JSON.parse(r.message);
            return { ...d, created_at: r.created_at };
          } catch { return null; }
        }).filter(Boolean);
        saveSfLocal(sfRecords);
        paintSfBoard();
        return;
      }
    }
  } catch {}
  sfRecords = local;
  paintSfBoard();
}

async function saveSfRecord(rec) {
  const local = loadSfLocal();
  local.unshift(rec);
  saveSfLocal(local);
  sfRecords = local;
  paintSfBoard();
  try {
    await fetch(`${SB_URL}/rest/v1/${TABLE}`, {
      method: 'POST',
      headers: {
        apikey: SB_KEY,
        Authorization: `Bearer ${SB_KEY}`,
        'Content-Type': 'application/json',
        Prefer: 'return=minimal',
      },
      body: JSON.stringify({
        nickname: `${rec.player_a}vs${rec.player_b}`.slice(0, 12),
        message: JSON.stringify({
          player_a: rec.player_a,
          player_b: rec.player_b,
          score_a: rec.score_a,
          score_b: rec.score_b,
          winner: rec.winner,
        }),
        shape: 'star',
        color: 'gold',
        pattern: 'plain',
        slot_index: 999,
        pin: '9999',
      }),
    });
  } catch {}
}

function paintSfPick() {
  if (!sfPickEl) return;
  if (!others.size) {
    sfPickEl.innerHTML = '<span style="font-size:11.5px;color:#9ebbd0;">접속 중인 다른 밤비즈가 있으면 여기에 1:1 신청 버튼이 떠요!</span>';
    return;
  }
  sfPickEl.innerHTML = [...others.entries()].map(([oid, oa]) =>
    `<button type="button" class="sf-pick-btn" data-oid="${escapeHtml(oid)}" data-onick="${escapeHtml(oa.nick || '밤비즈')}">❄️ ${escapeHtml(oa.nick || '밤비즈')}에게 1:1 신청</button>`
  ).join('');
  sfPickEl.querySelectorAll('.sf-pick-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      sendSnowfightRequest(btn.dataset.oid, btn.dataset.onick);
      closeSfSheet();
    });
  });
}

function paintSfBoard() {
  if (!sfBody) return;
  if (!sfRecords.length) {
    sfBody.innerHTML = '<div class="list-empty">아직 30초 눈싸움 기록이 없어요!<br>친구 캐릭터를 누르거나 위에서 상대를 골라 대결해 보세요 ❄️</div>';
    return;
  }
  sfBody.innerHTML = sfRecords.map((r) => `
    <div class="sf-rec">
      <div class="sf-rec-main">
        <div>${escapeHtml(r.player_a)} <b>(${r.score_a})</b> vs ${escapeHtml(r.player_b)} <b>(${r.score_b})</b></div>
        <div class="sf-rec-win">🏆 ${escapeHtml(r.winner)}</div>
      </div>
      <div class="sf-rec-time">${fmtDate(r.created_at || new Date().toISOString())}</div>
    </div>
  `).join('');
}

function openSfSheet() {
  playUiClickSfx();
  if (sfSheet) sfSheet.classList.add('open');
  paintSfPick();
  fetchSfRecords();
}
function closeSfSheet() {
  if (sfSheet) sfSheet.classList.remove('open');
}

function moveToArena(side = 1) {
  closeSfSheet();
  if (!world.arena) return;
  const x = world.arena.pos.x + 4.2 * side;
  const z = world.arena.pos.z;
  player.pos.set(x, groundHeight(x, z), z);
  player.yaw = side > 0 ? -Math.PI * 0.5 : Math.PI * 0.5;
  player.targetYaw = player.yaw;
  toast('❄️ 눈싸움 대회장에 도착했어요!', 2000);
}

function showSfInvite(msg, okLbl, noLbl, onOk, onNo, midLbl, onMid) {
  if (!sfInviteEl) return;
  pendingInvite = { onOk, onNo, onMid };
  sfInvMsg.textContent = msg;
  sfInvOk.textContent = okLbl;
  if (sfInvMid) {
    if (midLbl && onMid) { sfInvMid.textContent = midLbl; sfInvMid.style.display = ''; }
    else { sfInvMid.style.display = 'none'; }
  }
  sfInvNo.textContent = noLbl;
  sfInviteEl.classList.add('on');
}
function hideSfInvite() {
  pendingInvite = null;
  if (sfInviteEl) sfInviteEl.classList.remove('on');
}
/* 🎁 장한음 NPC에게 선물 주기 모션 (2026-12-15 생일 → 2026-12-23 pm4 크리스마스 시즌에도 "메리 크리스마스 선물"로 복원)
   · 넣어 두었던 생일 모드(BDAY.applied)가 12/22 이후 꺼져서 선물 주기가 통째로 사라졌다.
   · 이제 생일 모드가 꺼져 있어도 크리스마스 시즌(isChristmasDate — 12/23~12/31)에는 선물을 건낼 수 있다. */
const BDAY_GIFTS = [];
const BDAY_GIFT_MSGS = [
  '너무 고마워어',
  '헐 진짜 고마워!!',
  '어, 맛있겠다아',
  '신기하다아 잘 받을게!!',
  '진짜 행복하다아',
  '생일이라니 실감난다아 고마워',
  '나랑 놀아줘서 고마워어',
  '오늘 진짜 행복하게 보낼게!!',
  '너무너무 고마워 사랑해!!',
  '감기 조심해애 고마워',
];
/* 2026-12-23 pm6 윤승 님 — "선물줄때멘트도 고마워어랑 메리크리스마스 @@이두 매리크리스마스 이렇게이름도되나":
   크리스마스 선물을 받은 한음이 답멘트에 선물 준 사람 닉네임을 넣는다.
   · 받침 있으면 '이도' (먕 → 먕이도 · 윤승 → 윤승이도), 없으면 '도' (승이 → 승이도 · 쩰리 → 쩰리도)
   · 이미 '이'로 끝나는 닉네임은 받침이 없으므로 그대로 '도' 를 붙여 '승이도' 가 된다. */
function koreanHasBatchim(ch) {
  const c = String(ch || '').charCodeAt(0);
  if (!(c >= 0xAC00 && c <= 0xD7A3)) return false;       // 한글 음절이 아니면(영문·숫자·이모지) 받침 없음으로 본다
  return ((c - 0xAC00) % 28) !== 0;
}
function nameWithDo(nick) {
  const n = String(nick || '').trim().slice(0, 12) || '밤비즈';
  const chars = Array.from(n);
  const last = chars[chars.length - 1] || '';
  return n + (koreanHasBatchim(last) ? '이도' : '도');
}
/* 2026-12-23 pm4 — 크리스마스 선물 받았을 때 한음이 대답 (pm6 — {name} 자리에 '승이도/먕이도' 처럼 닉네임이 들어간다)
   · 말풍선(bubbleArt)은 글자를 36자에서 자르므로, 닉네임 12자(성이도 14자)가 들어가도
     36자 안에 들어오도록 문장을 짧게 맞췄다. */
const XMAS_GIFT_MSGS = [
  '고마워어! {name} 메리 크리스마스 🎁',
  '{name} 메리 크리스마스! 고마워어 🎄',
  '메리 크리스마스! {name} 고마워어 🎁',
  '우와! {name} 메리 크리스마스 🎁 고마워어',
  '산타가 준 선물 같아! {name} 고마워어 🎄',
  '고마워어 {name} 메리 크리스마스 🎄',
  '{name} 메리 크리스마스!! 고마워어 🎁',
  '선물 고마워어! {name} 메리 크리스마스 ✨',
];
function xmasGiftMsg(nick) {
  const who = nameWithDo(nick);
  const tpl = XMAS_GIFT_MSGS[Math.floor(Math.random() * XMAS_GIFT_MSGS.length)] || '고마워어! {name} 메리 크리스마스 🎁';
  let out = tpl.replace(/\{name\}/g, who);
  if (out.length > 36) out = '고마워어! ' + who + ' 메리 크리스마스 🎁';   // 말풍선 36자 제한과 같은 기준
  return out;
}
function isHaneumGiftSeason() {
  try { return (typeof BDAY !== 'undefined' && BDAY.applied) || isChristmasDate(); } catch (e) { return false; }
}
let bdayGiftCd = 0;

function makeBdayGiftMesh() {
  const g = new THREE.Group();
  const box = new THREE.Mesh(
    new THREE.BoxGeometry(0.46, 0.40, 0.46),
    new THREE.MeshStandardMaterial({ color: 0xfff8f0, roughness: 0.42, metalness: 0.06 })
  );
  g.add(box);
  const lid = new THREE.Mesh(
    new THREE.BoxGeometry(0.50, 0.11, 0.50),
    new THREE.MeshStandardMaterial({ color: 0xffd1dc, roughness: 0.38, metalness: 0.12 })
  );
  lid.position.y = 0.21;
  g.add(lid);
  const ribMat = new THREE.MeshStandardMaterial({ color: 0xf7b733, roughness: 0.30, metalness: 0.35 });
  const r1 = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.43, 0.08), ribMat);
  const r2 = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.43, 0.52), ribMat);
  g.add(r1, r2);
  const bowL = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.03, 8, 14), ribMat);
  bowL.position.set(-0.07, 0.31, 0); bowL.rotation.y = Math.PI * 0.25;
  const bowR = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.03, 8, 14), ribMat);
  bowR.position.set(0.07, 0.31, 0); bowR.rotation.y = -Math.PI * 0.25;
  g.add(bowL, bowR);
  return g;
}

function playBdayGiftSfx() {
  try {
    const ctx = sfxReady();
    if (!ctx) return;
    const go = () => {
      const notes = [523.25, 659.25, 783.99, 1046.5];
      notes.forEach((hz, i) => {
        const t = ctx.currentTime + i * 0.075;
        const o = ctx.createOscillator();
        const g = ctx.createGain();
        o.type = 'triangle';
        o.frequency.setValueAtTime(hz, t);
        g.gain.setValueAtTime(0.001, t);
        g.gain.exponentialRampToValueAtTime(0.14, t + 0.02);
        g.gain.exponentialRampToValueAtTime(0.001, t + 0.28);
        o.connect(g); g.connect(sfxBusOf(ctx));
        o.start(t); o.stop(t + 0.30);
      });
    };
    if (ctx.state === 'suspended') ctx.resume().then(go).catch(() => {});
    else go();
  } catch (e) {}
}

function launchBdayGift(fromPos, mine, byNick) {
  if (!npc.root) return;
  const sx = Number(fromPos && fromPos.x) || player.pos.x;
  const sy = (Number(fromPos && fromPos.y) || player.pos.y) + 1.05;
  const sz = Number(fromPos && fromPos.z) || player.pos.z;
  const mesh = makeBdayGiftMesh();
  mesh.position.set(sx, sy, sz);
  scene.add(mesh);
  BDAY_GIFTS.push({
    mesh,
    sx, sy, sz,
    t: 0,
    dur: 0.72,
    mine: !!mine,
    by: String(byNick || (mine ? myNick : '') || '밤비즈').slice(0, 12),
    from: new THREE.Vector3(sx, 0, sz),
  });
  if (mine) {
    player.targetYaw = Math.atan2(npc.root.position.x - player.pos.x, npc.root.position.z - player.pos.z);
    if (typeof dance !== 'undefined') { dance.on = false; }
    showBubble(deer.root, '메리 크리스마스 🎄', 2.2);
    playBdayGiftSfx();
  }
}

function updateBdayGifts(dt) {
  for (let i = BDAY_GIFTS.length - 1; i >= 0; i--) {
    const g = BDAY_GIFTS[i];
    g.t += dt;
    const k = Math.min(1, g.t / g.dur);
    const tx = npc.root ? npc.root.position.x : g.sx;
    const ty = (npc.root ? npc.root.position.y : g.sy) + 1.15;
    const tz = npc.root ? npc.root.position.z : g.sz;
    g.mesh.position.x = g.sx + (tx - g.sx) * k;
    g.mesh.position.z = g.sz + (tz - g.sz) * k;
    g.mesh.position.y = g.sy + (ty - g.sy) * k + Math.sin(k * Math.PI) * 1.45;
    g.mesh.rotation.y += dt * 7.5;
    const sc = k < 0.85 ? 1 : Math.max(0.15, 1 - (k - 0.85) / 0.15);
    g.mesh.scale.setScalar(sc);
    if (k >= 1) {
      scene.remove(g.mesh);
      BDAY_GIFTS.splice(i, 1);
      if (npc.root) {
        npc.targetYaw = Math.atan2(g.from.x - npc.root.position.x, g.from.z - npc.root.position.z);
        npc.faceT = 4.6;
        npc.danceT = 0;
        npc.noteAcc = 0;
        /* 🦌 2026-12-19 — 선물을 받으면 걷던 길을 멈추고 그 자리에서 선물 준 사람을 보며 춤을 춘다
           (걷는 중에 몸이 360° 도는 것이 '걸어갈 때 빙글빙글'의 원인이었다) */
        npc.greetFrom = g.from.clone();
        npc.greetMe = !!g.mine;
        npc.greetOn = true;
        const sittingAct = npcB.phase === 'act' && npcB.act === 'sit';
        if (!sittingAct) npcStopForReact('reactdance', DANCE_DUR + 0.2);
        spawnDanceNotes(npc.root.position.clone(), 4);
        /* 2026-12-23 pm6 — 크리스마스 시즌에는 크리스마스 멘트(고마워어 + '{닉}도 메리 크리스마스')를 우선 사용 */
        let msg;
        if (typeof isChristmasDate === 'function' && isChristmasDate()) {
          msg = xmasGiftMsg(g.by || (g.mine ? myNick : '밤비즈'));
        } else {
          const giftPool = (typeof BDAY !== 'undefined' && BDAY.applied) ? BDAY_GIFT_MSGS : XMAS_GIFT_MSGS;
          msg = giftPool[Math.floor(Math.random() * giftPool.length)];
          msg = String(msg || '').replace(/\{name\}/g, nameWithDo(g.by || myNick));
        }
        showBubble(npc.root, msg, 3.4, NPC_BUBBLE_LIFT);
        if (g.mine) toast((typeof BDAY !== 'undefined' && BDAY.applied) ? '🎁 한음이에게 생일 선물을 전했어요!' : '🎁 한음이에게 메리 크리스마스 선물을 전했어요!', 2400);
      }
    }
  }
}

function giveBirthdayGiftToHaneum() {
  if (!npc.root) return;
  const now = Date.now();
  if (now - bdayGiftCd < 1600) return;
  bdayGiftCd = now;
  const d = Math.hypot(player.pos.x - npc.root.position.x, player.pos.z - npc.root.position.z);
  if (d > 14) {
    toast('🎁 한음이 조금 더 가까이 가서 선물을 건네 볼까요?', 2200);
    return;
  }
  launchBdayGift(player.pos, true, myNick);
  broadcast('bday_gift', { x: player.pos.x, y: player.pos.y, z: player.pos.z, nick: myNick });
}

if (sfInvOk) sfInvOk.addEventListener('click', () => { const fn = pendingInvite && pendingInvite.onOk; hideSfInvite(); if (fn) fn(); });
if (sfInvMid) sfInvMid.addEventListener('click', () => { const fn = pendingInvite && pendingInvite.onMid; hideSfInvite(); if (fn) fn(); });
if (sfInvNo) sfInvNo.addEventListener('click', () => { const fn = pendingInvite && pendingInvite.onNo; hideSfInvite(); if (fn) fn(); });

function askChallengePlayer(oid, onick) {
  if (sf.active || dk.active) { toast('지금은 대결 중이에요! 잠시 뒤 다시 걸어 주세요 ❄️', 1800); return; }
  /* 장한음 NPC — 생일 모드·크리스마스 시즌에는 대결 대신 선물 주기 모션! */
  const isNpc = oid === NPC_ID;
  if (isNpc && !npc.root) return;
  if (isNpc && isHaneumGiftSeason()) {
    giveBirthdayGiftToHaneum();
    return;
  }
  showSfInvite(
    `🎮 ${onick}님에게 대결을 신청할까요?`,
    '❄️ 눈싸움',
    '취소',
    () => { if (isNpc) npcAcceptSnowfight(); else sendSnowfightRequest(oid, onick); },
    null,
    isNpc ? '✌️ 가위바위보' : '🐥 눈오리',
    () => {
      if (isNpc) { openRpsGame(); return; }
      broadcast('dk_req', { toId: oid, fromId: myId, fromNick: myNick });
      toast(`🐥 ${onick} 님에게 눈오리 대결 신청을 보냈어요!`, 2200);
    }
  );
}

/* ✌️ 장한음 3판 가위바위보 포토카드 게임 (2026-12-14 윤승 님) */
const RPS_HANDS = ['✌️', '✊', '🖐️'];
const RPS_NAMES = ['가위', '바위', '보'];
const RPS_STATE = { round: 1, win: 0, draw: 0, lose: 0, results: [], done: false };

function paintRpsUI() {
  const s = RPS_STATE;
  const sc = $('rps-score');
  const cur = s.done ? 3 : Math.min(3, s.win + s.lose + 1);
  if (sc) sc.textContent = `${cur}/3 라운드 · ${s.win}승 ${s.draw}무 ${s.lose}패`;
}

function openRpsGame() {
  RPS_STATE.round = 1;
  RPS_STATE.win = 0;
  RPS_STATE.draw = 0;
  RPS_STATE.lose = 0;
  RPS_STATE.results = [];
  RPS_STATE.done = false;
  const myH = $('rps-my-hand'), npcH = $('rps-npc-hand');
  if (myH) myH.textContent = '❔';
  if (npcH) npcH.textContent = '😊';
  const msg = $('rps-msg');
  if (msg) msg.textContent = '1라운드! 무엇을 낼까요?';
  const btns = $('rps-btns');
  if (btns) btns.style.display = 'flex';
  const pw = $('rps-poca-wrap');
  if (pw) pw.classList.remove('show');
  paintRpsUI();
  const modal = $('rps-modal');
  if (modal) modal.classList.add('open');
}

function closeRpsGame() {
  const modal = $('rps-modal');
  if (modal) modal.classList.remove('open');
}

function playRpsRound(myPick) {
  const s = RPS_STATE;
  if (s.done) return;
  const npcPick = Math.floor(Math.random() * 3);
  const myH = $('rps-my-hand'), npcH = $('rps-npc-hand'), msg = $('rps-msg');
  if (myH) myH.textContent = RPS_HANDS[myPick];
  if (npcH) npcH.textContent = RPS_HANDS[npcPick];

  const diff = (myPick - npcPick + 3) % 3;
  let line = '';
  if (diff === 1) { s.win++; s.results.push('win'); line = `🎉 내가 ${RPS_NAMES[myPick]}로 이겼어요!`; }
  else if (diff === 2) { s.lose++; s.results.push('lose'); line = `😅 장한음이 ${RPS_NAMES[npcPick]}로 이겼어요!`; }
  else { s.draw++; line = `🤝 둘 다 ${RPS_NAMES[myPick]}! 무승부라 다시 대결`; }

  if (s.win + s.lose >= 3) {
    s.done = true;
    paintRpsUI();
    const majority = s.win > s.lose ? 'win' : 'lose';
    const ordered = [...s.results].sort((a, b) => (a === majority ? -1 : 1) - (b === majority ? -1 : 1));
    const deck = $('rps-poca-deck');
    if (deck) {
      deck.innerHTML = ordered.map((res, idx) => {
        const src = res === 'win' ? './assets/rps_poca_win.jpg' : './assets/rps_poca_lose.jpg';
        const tag = res === 'win' ? 'WIN 포카' : 'LOSE 포카';
        return `<div class="rps-poca-item"><img class="rps-poca-mini" src="${src}" alt="장한음 포토카드 ${idx + 1}" /><span class="rps-poca-tag ${res}">${tag}</span></div>`;
      }).join('');
    }
    const btns = $('rps-btns');
    if (btns) btns.style.display = 'none';
    const pw = $('rps-poca-wrap');
    if (pw) pw.classList.add('show');
    if (msg) {
      if (s.win > s.lose) msg.textContent = `🏆 ${s.win}승 ${s.draw}무 ${s.lose}패 최종 승리! 포토카드 3장 획득 🎁`;
      else msg.textContent = `🩵 ${s.win}승 ${s.draw}무 ${s.lose}패 아쉽지만 포토카드 3장 획득 🎁`;
    }
    try { playPickSfx(); } catch (e) {}
  } else {
    s.round = s.win + s.lose + 1;
    paintRpsUI();
    if (msg) {
      if (diff === 0) msg.textContent = `${line} (${s.round}/3 라운드 다시 골라요!)`;
      else msg.textContent = `${line} (${s.round}/3 라운드 골라요!)`;
    }
  }
}

(function wireRpsUI() {
  const modal = $('rps-modal');
  if (!modal) return;
  const close = $('rps-close');
  if (close) close.addEventListener('click', closeRpsGame);
  const done = $('rps-done');
  if (done) done.addEventListener('click', closeRpsGame);
  const again = $('rps-again');
  if (again) again.addEventListener('click', openRpsGame);
  modal.addEventListener('click', (e) => { if (e.target === modal) closeRpsGame(); });
  modal.querySelectorAll('.rps-pick').forEach((b) => {
    b.addEventListener('click', () => playRpsRound(Number(b.dataset.pick)));
  });
})();

function sendSnowfightRequest(oid, onick) {
  if (sf.active) { toast('이미 눈싸움 대결 중이에요!', 2000); return; }
  broadcast('sf_req', { toId: oid, fromId: myId, fromNick: myNick });
  toast(`❄️ ${onick}님에게 1:1 눈싸움을 신청했어요! 수락을 기다리는 중...`, 2800);
}

function paintSfHud() {
  if (!sfHud) return;
  sfHud.classList.toggle('on', sf.active);
  if (!sf.active) return;
  const rem = Math.max(0, Math.ceil((sf.endsAt - Date.now()) / 1000));
  if (sfTimerEl) sfTimerEl.textContent = `⏱ ${rem}초`;
  if (sfScoreEl) sfScoreEl.textContent = `${myNick} ${sf.myScore} : ${sf.oppScore} ${sf.oppNick}`;
}

function startDuel(oppId, oppNick, isHost, endsAt, arenaMode) {
  try { window.__trackClick('snowfight'); } catch (_) {}
  if (sfSheet && sfSheet.classList.contains('open')) closeSfSheet();
  hideSfInvite();
  const mode = arenaMode || (state.inCabin ? 'cabin' : 'outdoor');
  if (mode === 'outdoor') {
    if (state.inCabin && typeof window.__exitCabinForGame === 'function') window.__exitCabinForGame();
    moveToArena(isHost ? 1 : -1);
  } else {
    if (!state.inCabin && typeof window.__enterCabinForGame === 'function') window.__enterCabinForGame();
  }
  dk.active = false;
  sf.active = true;
  sf.isHost = isHost;
  sf.oppId = oppId;
  sf.oppNick = oppNick;
  sf.endsAt = endsAt || (Date.now() + 30000);
  sf.lastSec = 30;
  sf.botTick = 0;
  sf.myScore = 0;
  sf.oppScore = 0;
  paintSfHud();
  toast(`❄️ ${oppNick}님과 30초 1:1 눈싸움 시작!`, 2600);
}

function sfOnHit(fromId, fromNick, toId, toNick) {
  if (!sf.active) return;
  if (fromId === myId && toId === sf.oppId) {
    sf.myScore += 1;
    paintSfHud();
    if (sf.oppId !== '__bot__') {
      broadcast('sf_hit', { fromId: myId, toId: sf.oppId });
    }
  } else if (fromId === sf.oppId && toId === myId) {
    sf.oppScore += 1;
    paintSfHud();
  }
}

function finishSnowfight() {
  sf.active = false;
  paintSfHud();
  playWhistleSfx();
  const winner = sf.myScore === sf.oppScore
    ? '무승부 🤝'
    : (sf.myScore > sf.oppScore ? `${myNick} 승!` : `${sf.oppNick} 승!`);
  const rec = {
    player_a: myNick,
    player_b: sf.oppNick,
    score_a: sf.myScore,
    score_b: sf.oppScore,
    winner,
    created_at: new Date().toISOString(),
  };
  if (sf.myScore > sf.oppScore) bumpProfile('wins');   // 1:1 눈싸움 승리
  if (sf.isHost && sf.oppId !== '__bot__' && sf.oppId !== NPC_ID) {
    saveSfRecord(rec);
    broadcast('sf_result', rec);
  } else if (sf.oppId === '__bot__' || sf.oppId === NPC_ID) {
    saveSfRecord(rec);                                   // 장한음과의 대결도 기록에 남긴다
  } else {
    setTimeout(fetchSfRecords, 800);
  }
  const b = document.getElementById('dk-rule-banner');
  const title = document.getElementById('dk-rule-title');
  const team = document.getElementById('dk-rule-team');
  if (b && title && team) {
    const dEl = document.getElementById('dk-rule-desc'); if (dEl) dEl.style.display = 'none';
    title.textContent = '📣 삑—! 1:1 눈싸움 종료!';
    team.innerHTML = `<div style="font-size:17px;font-weight:800;color:#ffd782;margin:4px 0;">🏆 ${escapeHtml(winner)}</div><div style="font-size:14px;color:#fff;">❄️ ${escapeHtml(myNick)} ${sf.myScore}  :  ${sf.oppScore} ${escapeHtml(sf.oppNick)} ❄️</div>`;
    b.style.display = 'block';
    setTimeout(() => {
      b.style.display = 'none';
      title.textContent = '🐥 눈오리 땅따먹기 시작!';
    }, 4000);
  }
  toast(`🏆 종료! ${myNick} ${sf.myScore} : ${sf.oppScore} ${sf.oppNick} — ${winner}`, 4200);
}

if (btnArena) btnArena.addEventListener('click', (e) => { e.stopPropagation(); if (state.inCabin) joinHalliQueue(); else openSfSheet(); });
if (ctxArena) ctxArena.addEventListener('click', (e) => { e.stopPropagation(); openSfSheet(); });
if (sfClose) sfClose.addEventListener('click', closeSfSheet);
if (sfSheet) sfSheet.addEventListener('click', (e) => { if (e.target === sfSheet) closeSfSheet(); });
if (sfStartBtn) sfStartBtn.addEventListener('click', () => startDuel('__bot__', '눈사람 봇', true, Date.now() + 30000));
if (sfMoveBtn) sfMoveBtn.addEventListener('click', () => moveToArena(1));


/* ------------------------------------------------------------------ 눈오리 땅따먹기 (1:1 / 2:2 / 혼자 봇전) */
function loadDkLocal() {
  try { const a = JSON.parse(localStorage.getItem(DK_LS_KEY) || '[]'); return Array.isArray(a) ? a : []; } catch { return []; }
}
function saveDkLocal(list) {
  try { localStorage.setItem(DK_LS_KEY, JSON.stringify(list.slice(0, 40))); } catch {}
}
async function fetchDkRecords() {
  const local = loadDkLocal();
  try {
    const res = await fetch(`${SB_URL}/rest/v1/${TABLE}?slot_index=eq.998&order=created_at.desc&limit=40`, {
      headers: { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}` },
    });
    if (res.ok) {
      const rows = await res.json();
      if (Array.isArray(rows)) {
        dkRecords = rows.map((r) => {
          try { const d = JSON.parse(r.message); return { ...d, created_at: r.created_at }; } catch { return null; }
        }).filter(Boolean);
        saveDkLocal(dkRecords);
        paintDkBoard();
        return;
      }
    }
  } catch {}
  dkRecords = local;
  paintDkBoard();
}
async function saveDkRecord(rec) {
  const local = loadDkLocal();
  local.unshift(rec);
  saveDkLocal(local);
  dkRecords = local;
  paintDkBoard();
  try {
    await fetch(`${SB_URL}/rest/v1/${TABLE}`, {
      method: 'POST',
      headers: { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}`, 'Content-Type': 'application/json', Prefer: 'return=minimal' },
      body: JSON.stringify({
        nickname: `눈오리(${rec.mode})`.slice(0, 12),
        message: JSON.stringify(rec),
        shape: 'star', color: 'pink', pattern: 'plain', slot_index: 998, pin: '9980',
      }),
    });
  } catch {}
}
function getDkCounts() {
  let pink = 0, sky = 0;
  for (const d of (world.gameDucks || [])) {
    if (d.team === 'pink') pink++;
    else if (d.team === 'sky') sky++;
  }
  return { pink, sky };
}
function paintDkHud() {
  if (!sfHud) return;
  if (!dk.active) {
    if (!sf.active) sfHud.classList.remove('on');
    return;
  }
  sfHud.classList.add('on');
  const inPrep = dk.prepUntil && Date.now() < dk.prepUntil;
  const sec = inPrep ? '⏱ 준비!' : `⏱ ${Math.max(0, Math.ceil((dk.endsAt - Date.now()) / 1000))}초`;
  const { pink, sky } = getDkCounts();
  const mineTag = dk.myTeam === 'pink' ? '내팀:분홍' : '내팀:하늘';
  if (sfTimerEl) sfTimerEl.textContent = sec;
  if (sfScoreEl) sfScoreEl.textContent = `🌸 ${pink} : ${sky} 🩵 (${mineTag})`;
}
function showDkRuleBanner(team, teams = {}, names = {}) {
  const b = document.getElementById('dk-rule-banner');
  const t = document.getElementById('dk-rule-team');
  if (!b || !t) return;
  const dEl = document.getElementById('dk-rule-desc'); if (dEl) dEl.style.display = '';
  const pinkList = Object.keys(teams).filter((id) => teams[id] === 'pink').map((id) => escapeHtml(names[id] || '밤비')).join(', ') || '—';
  const skyList = Object.keys(teams).filter((id) => teams[id] === 'sky').map((id) => escapeHtml(names[id] || '밤비')).join(', ') || '—';
  const myTag = team === 'pink' ? '<span style="color:#ff9ec9;">🌸 분홍팀</span>' : '<span style="color:#8ad8ff;">🩵 하늘팀</span>';
  t.innerHTML = `
    <div style="margin-bottom:6px;">내 팀: ${myTag}</div>
    <div style="font-size:12.5px;line-height:1.5;background:rgba(255,255,255,.08);padding:6px 10px;border-radius:10px;">
      <span style="color:#ff9ec9;">🌸 분홍팀</span>: ${pinkList}<br>
      <span style="color:#8ad8ff;">🩵 하늘팀</span>: ${skyList}
    </div>`;
  b.style.display = 'block';
  setTimeout(() => { b.style.display = 'none'; }, 3800);
}
function startDuckWar({ matchId, mode, teams, names, isHost, isBot = false, arenaNo = 1 }) {
  if (state.inCabin && typeof window.__exitCabinForGame === 'function') window.__exitCabinForGame();
  if (world.clearGameDucks) world.clearGameDucks(dk.matchId);
  dk.active = true;
  dk.matchId = matchId;
  dk.mode = mode;
  dk.teams = teams;
  dk.names = names;
  dk.myTeam = teams[myId] || 'pink';
  dk.isHost = !!isHost;
  dk.isBot = !!isBot;
  dk.arenaNo = arenaNo;
  dkActiveArenas[arenaNo] = Date.now() + 33000;
  dk.prepUntil = Date.now() + 2000;
  dk.endsAt = Date.now() + 32000;
  dk.lastSec = 30;
  dk.botTick = 0;
  dkLobby = null;
  paintDkLobby();
  clearDuckLobbyBubbles(teams);
  document.getElementById('sf-sheet')?.classList.remove('open');
  const base = world.duckArenaPos || new THREE.Vector3(34, 0, 24);
  player.pos.set(base.x + (Math.random() - 0.5) * 4, base.y, base.z + (Math.random() - 0.5) * 4);
  broadcastPos();
  paintDkHud();
  showDkRuleBanner(dk.myTeam, teams, names);
  setTimeout(() => {
    if (!dk.active || dk.matchId !== matchId) return;
    playWhistleSfx();
    toast('📣 삑—! 눈오리 대결 시작!', 1800);
    paintDkHud();
  }, 2000);
}
function showDkResultBanner(winner, pink, sky) {
  const b = document.getElementById('dk-rule-banner');
  const title = document.getElementById('dk-rule-title');
  const team = document.getElementById('dk-rule-team');
  if (!b || !title || !team) return;
  title.textContent = '📣 삑—! 눈오리 대결 종료!';
  team.innerHTML = `<div style="font-size:17px;font-weight:800;color:#ffd782;margin:4px 0;">🏆 ${escapeHtml(winner)}</div><div style="font-size:14px;color:#fff;">🌸 ${pink}마리  vs  ${sky}마리 🩵</div>`;
  b.style.display = 'block';
  setTimeout(() => {
    b.style.display = 'none';
    title.textContent = '🐥 눈오리 땅따먹기 시작!';
  }, 4000);
}
function finishDuckWar() {
  if (!dk.active) return;
  const { pink, sky } = getDkCounts();
  dk.active = false;
  dkActiveArenas[dk.arenaNo || 1] = 0;
  if (world.clearGameDucks) world.clearGameDucks(dk.matchId);
  broadcast('dk_end', { matchId: dk.matchId, arenaNo: dk.arenaNo || 1 });
  paintDkHud();
  playWhistleSfx();
  const pinkNames = Object.keys(dk.teams).filter((id) => dk.teams[id] === 'pink').map((id) => dk.names[id] || '밤비').join(', ');
  const skyNames = Object.keys(dk.teams).filter((id) => dk.teams[id] === 'sky').map((id) => dk.names[id] || '밤비').join(', ');
  const winner = pink > sky ? `🌸 분홍팀(${pinkNames || '분홍'}) 승!` : sky > pink ? `🩵 하늘팀(${skyNames || '하늘'}) 승!` : '무승부!';
  const rec = {
    mode: dk.mode,
    player_a: pinkNames || '분홍팀',
    player_b: skyNames || '하늘팀',
    score_a: pink,
    score_b: sky,
    winner,
    created_at: new Date().toISOString(),
  };
  showDkResultBanner(winner, pink, sky);
  const myTeamDW = dk.teams[myId];
  if ((myTeamDW === 'pink' && pink > sky) || (myTeamDW === 'sky' && sky > pink)) bumpProfile('wins');   // 눈오리 대결 승리
  toast(`🐥 종료! 🌸 ${pink} : ${sky} 🩵 — ${winner} (눈오리 삭제 완료)`, 4000);
  if (dk.isHost) {
    saveDkRecord(rec);
    if (!dk.isBot) broadcast('dk_result', rec);
  }
}
function paintDkPlayers() {
  const el = document.getElementById('dk-pick');
  if (!el) return;
  const list = [...roster.values()].filter((r) => r.id !== myId);
  if (!list.length) {
    el.innerHTML = '<div style="font-size:12px;color:#a8c0d8;padding:4px 0;">지금 함께 접속 중인 밤비즈가 없어요. 혼자 봇전 연습으로 테스트해 보세요!</div>';
    return;
  }
  el.innerHTML = '<div style="font-size:12px;color:#dbe9ff;margin-bottom:6px;width:100%;">❄️ 1:1 눈오리 대결 신청하기</div>' +
    list.map((r) => `<button type="button" class="sf-pbtn" data-dk-id="${r.id}" data-dk-nick="${escapeHtml(r.nick)}">🐥 ${escapeHtml(r.nick)}에게 1:1</button>`).join('');
  el.querySelectorAll('[data-dk-id]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (dk.active) { toast('이미 눈오리 대결 중이에요!', 1800); return; }
      const toId = btn.getAttribute('data-dk-id');
      broadcast('dk_req', { toId, fromId: myId, fromNick: myNick });
      toast(`🐥 ${btn.getAttribute('data-dk-nick')} 님에게 눈오리 대결 신청을 보냈어요!`, 2200);
    });
  });
}
function paintDkLobby() {
  const st = document.getElementById('dk-lobby-status');
  const mem = document.getElementById('dk-lobby-members');
  const hostBtn = document.getElementById('dk-host2v2-btn');
  const joinBtn = document.getElementById('dk-join2v2-btn');
  const startBtn = document.getElementById('dk-start2v2-btn');
  if (!st || !mem || !hostBtn || !joinBtn || !startBtn) return;
  if (!dkLobby || !dkLobby.members || !dkLobby.members.length) {
    st.textContent = '🌸 vs 🩵 2:2 팀전 대기방';
    mem.textContent = '방을 열면 접속 중인 분들이 참가해 2:2 랜덤 팀전을 할 수 있어요.';
    hostBtn.style.display = 'inline-block';
    joinBtn.style.display = 'none';
    startBtn.style.display = 'none';
    return;
  }
  const names = dkLobby.members.map((m) => m.nick).join(' · ');
  st.textContent = `🌸 vs 🩵 2:2 눈오리 대기 중 (${dkLobby.members.length}/4명)`;
  mem.textContent = `참가자: ${names}`;
  hostBtn.style.display = 'none';
  const joined = dkLobby.members.some((m) => m.id === myId);
  const full = dkLobby.members.length >= 4;
  joinBtn.style.display = (joined || full) ? 'none' : 'inline-block';
  startBtn.style.display = (dkLobby.hostId === myId && dkLobby.members.length >= 2) ? 'inline-block' : 'none';
}
function clearDuckLobbyBubbles(teams = {}) {
  for (const id of Object.keys(teams)) {
    if (id === myId) removeBubblesOf(deer.group);
    else {
      const oa = others.get(id);
      if (oa && oa.root) removeBubblesOf(oa.root);
    }
  }
}
function showDkLobbyBubbles(lobby) {
  if (!lobby || !lobby.members) return;
  for (const m of lobby.members) {
    if (m.id === myId) showBubble(deer.group, '🐥 2:2 참가 대기 중...', 9);
    else {
      const oa = others.get(m.id);
      if (oa && oa.root) showBubble(oa.root, '🐥 2:2 참가 대기 중...', 9);
    }
  }
}
function launch2v2Match() {
  if (!dkLobby || !dkLobby.members || dkLobby.members.length < 2) return;
  const shuffled = dkLobby.members.slice(0, 4).sort(() => Math.random() - 0.5);
  const teams = {};
  const names = {};
  shuffled.forEach((m, idx) => {
    teams[m.id] = idx % 2 === 0 ? 'pink' : 'sky';
    names[m.id] = m.nick;
  });
  const matchId = `dk_${Date.now()}`;
  const arenaNo = (dkLobby && dkLobby.arenaNo) || pickFreeDuckArena();
  dkActiveArenas[arenaNo] = Date.now() + 33000;
  const mode = shuffled.length >= 4 ? '2:2' : `${Math.ceil(shuffled.length/2)}:${Math.floor(shuffled.length/2)}`;
  broadcast('dk_start', { matchId, mode, teams, names, hostId: myId, arenaNo });
  startDuckWar({ matchId, mode, teams, names, isHost: true, arenaNo });
}
function paintDkBoard() {
  const el = document.getElementById('dk-body');
  if (!el) return;
  if (!dkRecords.length) {
    el.innerHTML = '<div style="font-size:12.5px;color:#9eb5cc;text-align:center;padding:18px 0;">아직 눈오리 대결 기록이 없어요! 첫 승자가 되어 보세요 🐥</div>';
    return;
  }
  el.innerHTML = dkRecords.map((r) => `
    <div class="sf-rec">
      <div class="sf-rec-main">🌸 ${escapeHtml(r.player_a)} (${r.score_a}) vs (${r.score_b}) ${escapeHtml(r.player_b)} 🩵</div>
      <div class="sf-rec-win">${escapeHtml(r.winner)}</div>
    </div>
  `).join('');
}

document.getElementById('mg-tab-sf')?.addEventListener('click', () => {
  document.getElementById('mg-tab-sf')?.classList.add('on');
  document.getElementById('mg-tab-dk')?.classList.remove('on');
  document.getElementById('mg-panel-sf').style.display = 'flex';
  document.getElementById('mg-panel-dk').style.display = 'none';
});
document.getElementById('mg-tab-dk')?.addEventListener('click', () => {
  document.getElementById('mg-tab-dk')?.classList.add('on');
  document.getElementById('mg-tab-sf')?.classList.remove('on');
  document.getElementById('mg-panel-dk').style.display = 'flex';
  document.getElementById('mg-panel-sf').style.display = 'none';
  paintDkPlayers();
  paintDkLobby();
  fetchDkRecords();
});
document.getElementById('dk-move-btn')?.addEventListener('click', () => {
  document.getElementById('sf-sheet')?.classList.remove('open');
  const base = world.duckArenaPos || new THREE.Vector3(34, 0, 24);
  player.pos.set(base.x, base.y, base.z + 3.0);
  broadcastPos();
  toast('🐥 오른쪽 앞 눈오리 경기장으로 이동했어요!', 2000);
});
document.getElementById('dk-bot-btn')?.addEventListener('click', () => {
  if (dk.active) { toast('이미 눈오리 대결 중이에요!', 1800); return; }
  const myTeam = Math.random() < 0.5 ? 'pink' : 'sky';
  const oppTeam = myTeam === 'pink' ? 'sky' : 'pink';
  startDuckWar({
    matchId: `dk_bot_${Date.now()}`,
    mode: '1:1 봇전',
    teams: { [myId]: myTeam, '__dkbot__': oppTeam },
    names: { [myId]: myNick, '__dkbot__': '🤖 눈오리 봇' },
    isHost: true,
    isBot: true,
  });
});
document.getElementById('dk-host2v2-btn')?.addEventListener('click', () => {
  const nextArena = pickFreeDuckArena();
  dkLobby = { hostId: myId, arenaNo: nextArena, members: [{ id: myId, nick: myNick }] };
  paintDkLobby();
  showDkLobbyBubbles(dkLobby);
  broadcast('dk_lobby', { lobby: dkLobby });
  toast('🌸🩵 2:2 눈오리 대기방을 열었어요! 다른 분들도 참가할 수 있어요.', 2400);
});
document.getElementById('dk-join2v2-btn')?.addEventListener('click', () => {
  if (!dkLobby || !dkLobby.members) return;
  if (dkLobby.members.length >= 4) {
    toast('정원(4명)이 다 찼어요! 먼저 시작한 팀 경기 후 다시 열어 주세요.', 2400);
    paintDkLobby();
    return;
  }
  if (!dkLobby.members.some((m) => m.id === myId)) dkLobby.members.push({ id: myId, nick: myNick });
  paintDkLobby();
  showDkLobbyBubbles(dkLobby);
  broadcast('dk_lobby', { lobby: dkLobby });
  if (dkLobby.members.length >= 4 && dkLobby.hostId === myId) launch2v2Match();
});
document.getElementById('dk-start2v2-btn')?.addEventListener('click', () => {
  launch2v2Match();
});

setInterval(() => {
  if (!dk.active && world.gameDucks && world.gameDucks.length) {
    const cutoff = Date.now() - 35000;
    const stale = world.gameDucks.filter((d) => (d.createdAt || 0) < cutoff);
    if (stale.length) world.clearGameDucks();
  }
}, 5000);

/* ------------------------------------------------------------------ 실내 할리갈리 (방 2개 · 무결점 동기화 엔진) */
let hgAudioCtx = null;
function playHgSfx(kind) {
  try {
    const sharedCtx = (typeof ensureSfx === 'function') ? ensureSfx() : null;
    if (sharedCtx) {
      hgAudioCtx = sharedCtx;
    } else {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!hgAudioCtx) hgAudioCtx = new AC();
    }
    if (hgAudioCtx.state === 'suspended') hgAudioCtx.resume().catch(() => {});
    const now = hgAudioCtx.currentTime;
    const tone = (freq, dur, type = 'sine', vol = 0.28, delay = 0) => {
      const o = hgAudioCtx.createOscillator();
      const g = hgAudioCtx.createGain();
      o.type = type;
      o.frequency.setValueAtTime(freq, now + delay);
      g.gain.setValueAtTime(vol, now + delay);
      g.gain.exponentialRampToValueAtTime(0.001, now + delay + dur);
      o.connect(g); g.connect(typeof sfxBusOf === 'function' ? sfxBusOf(hgAudioCtx) : hgAudioCtx.destination);
      o.start(now + delay); o.stop(now + delay + dur);
    };
    if (kind === 'flip') {
      tone(520, 0.06, 'triangle', 0.11, 0);
      tone(680, 0.05, 'triangle', 0.08, 0.02);
    } else if (kind === 'bell_tap') {
      tone(1396.9, 0.24, 'sine', 0.30, 0);
      tone(2093.0, 0.28, 'triangle', 0.16, 0.01);
    } else if (kind === 'bell_ok') {
      tone(1318.5, 0.35, 'sine', 0.22, 0);
      tone(1975.5, 0.45, 'sine', 0.14, 0.01);
    } else if (kind === 'bell_bad') {
      tone(220, 0.18, 'sawtooth', 0.12, 0);
      tone(165, 0.24, 'sawtooth', 0.12, 0.12);
    } else if (kind === 'win') {
      tone(523.25, 0.14, 'triangle', 0.16, 0);
      tone(659.25, 0.14, 'triangle', 0.16, 0.11);
      tone(783.99, 0.14, 'triangle', 0.16, 0.22);
      tone(1046.5, 0.45, 'triangle', 0.2, 0.33);
    }
  } catch {}
}

let hgOrgelTimer = null;
let hgOrgelStep = 0;
let hgWasMusicPlaying = false;
let hgOrgelNodes = new Set();   // 지금 울리고 있는 오르골 음 — 일어날 때 바로 끊으려고 들고 있는다
const HG_ORGEL_NOTES = [
  523.25, 659.25, 783.99, 1046.5, 987.77, 783.99, 659.25, 587.33,
  523.25, 659.25, 783.99, 880.0,  783.99, 659.25, 587.33, 523.25,
];
function startHgOrgel() {
  if (hgOrgelTimer) { clearInterval(hgOrgelTimer); hgOrgelTimer = null; }
  try {
    if (typeof audio !== 'undefined' && audio && !audio.paused) {
      hgWasMusicPlaying = true;
      audio.pause();
    } else {
      hgWasMusicPlaying = !!(typeof musicOn !== 'undefined' && musicOn);
    }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    if (!hgAudioCtx) hgAudioCtx = new AC();
    if (hgAudioCtx.state === 'suspended') hgAudioCtx.resume();
    hgOrgelStep = 0;
    const playOne = () => {
      try {
        if (!hgAudioCtx) return;
        const f = HG_ORGEL_NOTES[hgOrgelStep % HG_ORGEL_NOTES.length];
        hgOrgelStep++;
        const now = hgAudioCtx.currentTime;
        const o = hgAudioCtx.createOscillator();
        const o2 = hgAudioCtx.createOscillator();
        const g = hgAudioCtx.createGain();
        o.type = 'sine'; o.frequency.setValueAtTime(f, now);
        o2.type = 'triangle'; o2.frequency.setValueAtTime(f * 2, now);
        g.gain.setValueAtTime(0.26, now);
        g.gain.exponentialRampToValueAtTime(0.0008, now + 0.55);
        o.connect(g); o2.connect(g); g.connect(typeof sfxBusOf === 'function' ? sfxBusOf(hgAudioCtx) : hgAudioCtx.destination);
        const node = { o, o2, g };
        hgOrgelNodes.add(node);
        const drop = () => {
          try { o.disconnect(); o2.disconnect(); g.disconnect(); } catch (err) {}
          hgOrgelNodes.delete(node);
        };
        o.onended = drop;
        o.start(now); o2.start(now); o.stop(now + 0.58); o2.stop(now + 0.58);
      } catch {}
    };
    playOne();
    hgOrgelTimer = setInterval(playOne, 430);
  } catch {}
}
function stopHgOrgel(immediate = false) {
  if (hgOrgelTimer) { clearInterval(hgOrgelTimer); hgOrgelTimer = null; }
  if (immediate && hgOrgelNodes.size) {
    /* 예약만 취소하면 최대 0.6초 꼬리가 남는다 — 울리는 음은 그 자리에서 끊는다 */
    const now = hgAudioCtx ? hgAudioCtx.currentTime : 0;
    for (const n of hgOrgelNodes) {
      try { n.g.gain.cancelScheduledValues(now); n.g.gain.setTargetAtTime(0.0001, now, 0.01); } catch (err) {}
      try { n.o.stop(now + 0.02); } catch (err) {}
      try { n.o2.stop(now + 0.02); } catch (err) {}
      try { n.g.disconnect(); } catch (err) {}
    }
    hgOrgelNodes.clear();
  }
  if (hgWasMusicPlaying && typeof musicOn !== 'undefined' && musicOn && typeof audio !== 'undefined' && audio) {
    audio.play().catch(() => {});
  }
  hgWasMusicPlaying = false;
}

const hgRoomModal = $('hg-room-modal');
const hgRoomClose = $('hg-room-close');
const hgRlist = $('hg-rlist');
const hgPill = $('hg-pill');
const hgPillTxt = $('hg-pill-txt');
const hgPillStart = $('hg-pill-start');
const hgPillLeave = $('hg-pill-leave');
const hgModal = $('hg-modal');
const hgTitle = $('hg-title');
const hgClose = $('hg-close');
const hgSeatsEl = $('hg-seats');
const hgBellBtn = $('hg-bell');
const hgMsgEl = $('hg-msg');
const hgMeEl = $('hg-me');
const hgMyCardEl = $('hg-my-card');
const hgMyNameEl = $('hg-my-name');
const hgMyCntEl = $('hg-my-cnt');
const hgFlipBtn = $('hg-flip');

const HG_FRUITS = [
  { key: 's', icon: '🍓', name: '딸기' },
  { key: 'b', icon: '🍌', name: '바나나' },
  { key: 'l', icon: '🍈', name: '멜론' },
  { key: 'p', icon: '🫐', name: '블루베리' },
];
const HG_FRUIT_MAP = { s: HG_FRUITS[0], b: HG_FRUITS[1], l: HG_FRUITS[2], p: HG_FRUITS[3] };

function parseCard(code) {
  if (!code) return null;
  if (typeof code === 'object') return code;
  const f = HG_FRUIT_MAP[code[0]];
  const c = Number(code.slice(1)) || 1;
  return f ? { f: f.key, icon: f.icon, name: f.name, c } : null;
}

function makeEmptyHgRoom() {
  return {
    queue: [],
    readyIds: [],
    active: false,
    finished: false,
    hostId: null,
    players: [],
    turnIdx: 0,
    turnEndsAt: 0,
    bellLock: false,
    msg: '같은 과일 딱 5개일 때 종을 치세요!',
    turnTimer: null,
    selfAutoSentAt: 0,
    seq: 0,
  };
}

const hg = {
  myRoom: null,
  rooms: { 1: makeEmptyHgRoom(), 2: makeEmptyHgRoom() },
};

function getMyHgRoom() {
  return hg.myRoom ? hg.rooms[hg.myRoom] : null;
}

function makeHgDeck() {
  const deck = [];
  const counts = [1,1,1,1,1, 2,2,2, 3,3,3, 4,4, 5];
  for (const f of HG_FRUITS) {
    for (const c of counts) deck.push(f.key + c);
  }
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }
  return deck;
}

function renderHgRoomList() {
  if (!hgRlist) return;
  hgRlist.innerHTML = [1, 2].map((rno) => {
    const rm = hg.rooms[rno];
    const cnt = rm.active ? rm.players.length : (rm.finished ? 0 : rm.queue.length);
    const status = rm.active ? '게임 중' : (cnt >= 4 ? '만원' : '대기 중');
    const disabled = rm.active || cnt >= 4;
    return `<div class="hg-rrow">
      <div>
        <div style="font-size:15px;font-weight:700;color:#fef3c7;">${rno}번 테이블</div>
        <div style="font-size:12px;color:#bae6fd;">${cnt}/4명 · ${status}</div>
      </div>
      <button class="hg-rjoin" data-room="${rno}" ${disabled ? 'disabled' : ''}>${rm.active ? '진행중' : '입장하기'}</button>
    </div>`;
  }).join('');
  hgRlist.querySelectorAll('.hg-rjoin').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const rno = Number(btn.getAttribute('data-room'));
      enterHalliRoom(rno);
    });
  });
}

function renderHgPill() {
  if (!hgPill) return;
  const rm = getMyHgRoom();
  const show = state.inCabin && !!rm && !rm.active && !rm.finished;
  hgPill.classList.toggle('on', show);
  if (!show) return;
  const n = rm.queue.length;
  if (hgPillTxt) hgPillTxt.textContent = `🔔 ${hg.myRoom}번 테이블 대기 중 (${n}/4명)`;
  if (hgPillStart) {
    hgPillStart.style.display = n >= 2 ? '' : 'none';
    hgPillStart.textContent = '🚀 시작하기';
    hgPillStart.style.background = '';
  }
}

function joinHalliQueue() {
  if (!state.inCabin) return;
  const rm = getMyHgRoom();
  if (rm && (rm.active || rm.finished)) { if (hgModal) hgModal.classList.add('on'); return; }
  if (rm) { leaveHalliQueue(); return; }
  renderHgRoomList();
  if (hgRoomModal) hgRoomModal.classList.add('on');
}

function enterHalliRoom(rno) {
  const rm = hg.rooms[rno];
  if (!rm || rm.active) return;
  if (rm.finished) {
    rm.finished = false;
    rm.players = [];
    rm.queue = [];
    rm.readyIds = [];
  }
  if (rm.queue.length >= 4) return;
  try { window.__trackClick('halligalli'); } catch (_) {}
  if (hgRoomModal) hgRoomModal.classList.remove('on');
  hg.myRoom = rno;
  rm.finished = false;
  if (!rm.queue.some((x) => x.id === myId)) {
    rm.queue.push({ id: myId, nick: myNick });
  }
  broadcast('hg_join', { room: rno, id: myId, nick: myNick });
  broadcast('hg_presence', { id: myId, hg: 'wait' });
  if (typeof npcHgJoinIfAlone === 'function') npcHgJoinIfAlone(rno);   // 혼자면 장한음이 상대로 앉는다
  if (deer && deer.root) { myHgBubAt = performance.now(); showBubble(deer.root, '🔔 대기 중...', 3.8); }
  renderHgPill();
  toast(`🔔 ${rno}번 테이블 대기 중! (${rm.queue.length}/4명 · 2명 이상 모이면 시작할 수 있어요)`, 2600);
}

function resetHgRoomIfEmpty(rno) {
  const rm = hg.rooms[rno];
  if (!rm) return;
  if (rm.queue.length === 0) {
    clearTimeout(rm.turnTimer);
    hg.rooms[rno] = makeEmptyHgRoom();
  }
}

function leaveHalliQueue() {
  if (hgModal) hgModal.classList.remove('on');
  if (hgRoomModal) hgRoomModal.classList.remove('on');
  if (hgPill) hgPill.classList.remove('on');
  stopHgOrgel();
  const rno = hg.myRoom;
  const rm = getMyHgRoom();
  if (typeof npcHgLeave === 'function') npcHgLeave(rno);   // 장한음 자리도 같이 빼 준다
  hg.myRoom = null;
  try {
  if (rm) {
    clearTimeout(rm.turnTimer);
    rm.queue = rm.queue.filter((x) => x.id !== myId);
    if (rm.active) {
      const me = rm.players.find((p) => p.id === myId);
      if (me) me.out = true;
      const alive = rm.players.filter((p) => !p.out);
      if (rm.hostId === myId && alive.length > 0) rm.hostId = alive[0].id;
      if (alive.length <= 1) {
        rm.active = false;
        rm.finished = false;
      }
      broadcast('hg_leave', { room: rno, id: myId, newHostId: rm.hostId });
    } else {
      rm.finished = false;
      if (rm.queue.length === 0) rm.players = [];
      broadcast('hg_leave', { room: rno, id: myId });
    }
    resetHgRoomIfEmpty(rno);
  }
  } finally {
    try { broadcast('hg_presence', { id: myId, hg: '' }); } catch {}
    renderHgPill();
    renderHgRoomList();
  }
}

function checkAndAutoStartHalli(rno) {
  const rm = hg.rooms[rno];
  if (!rm || rm.active || rm.queue.length < 2) return;
  const rids = rm.readyIds || [];
  const allReady = rm.queue.every((u) => rids.includes(u.id));
  if (allReady && rm.queue[0] && rm.queue[0].id === myId) {
    startHalliGame();
  }
}

function toggleHalliReady() {
  const rno = hg.myRoom;
  const rm = getMyHgRoom();
  if (!rm || rm.active || rm.queue.length < 2) return;
  if (!Array.isArray(rm.readyIds)) rm.readyIds = [];
  const idx = rm.readyIds.indexOf(myId);
  const nextReady = idx < 0;
  if (nextReady) rm.readyIds.push(myId);
  else rm.readyIds.splice(idx, 1);
  broadcast('hg_ready', { room: rno, id: myId, ready: nextReady });
  renderHgPill();
  checkAndAutoStartHalli(rno);
}

function startHalliGame() {
  const rno = hg.myRoom;
  const rm = getMyHgRoom();
  if (!rm || rm.active || rm.queue.length < 2) return;
  const deck = makeHgDeck();
  const list = rm.queue.slice(0, 4);
  const players = list.map((u) => ({ id: u.id, nick: u.nick, deck: [], open: [], out: false }));
  deck.forEach((card, i) => players[i % players.length].deck.push(card));
  rm.readyIds = [];
  rm.active = true;
  rm.finished = false;
  rm.hostId = myId;
  rm.players = players;
  rm.turnIdx = 0;
  rm.turnEndsAt = Date.now() + 6000;
  rm.bellLock = false;
  rm.selfAutoSentAt = 0;
  rm.seq = (rm.seq || 0) + 1;
  rm.msg = '게임 시작! 6초 안에 카드를 뒤집으세요.';
  if (hgTitle) hgTitle.textContent = `🔔 ${rno}번 테이블 · 할리갈리`;
  if (hgModal) hgModal.classList.add('on');
  startHgOrgel();
  renderHgPill();
  renderHgBoard();
  broadcast('hg_presence', { id: myId, hg: 'play' });
  if (deer && deer.root) { myHgBubAt = performance.now(); showBubble(deer.root, '🔔 게임 중...', 3.8); }
  broadcastHgState(rno);
  scheduleHgAutoFlip(rno);
}

function broadcastHgState(rno) {
  const rm = hg.rooms[rno];
  if (!rm || rm.hostId !== myId) return;
  rm.seq = (rm.seq || 0) + 1;
  broadcast('hg_state', {
    room: rno,
    seq: rm.seq,
    hostId: rm.hostId,
    players: rm.players,
    turnIdx: rm.turnIdx,
    turnEndsAt: rm.turnEndsAt,
    msg: rm.msg,
    active: rm.active,
    finished: rm.finished,
  });
}

function renderCardHtml(code) {
  const card = parseCard(code);
  if (!card) return '';
  return Array(card.c).fill(`<span>${card.icon}</span>`).join('');
}

function getHgFiveMatch(rm) {
  const sums = { s: 0, b: 0, l: 0, p: 0 };
  for (const pl of rm.players) {
    if (pl.out || !pl.open.length) continue;
    const top = parseCard(pl.open[pl.open.length - 1]);
    if (top) sums[top.f] = (sums[top.f] || 0) + top.c;
  }
  for (const f of HG_FRUITS) {
    if (sums[f.key] === 5) return f;
  }
  return null;
}

function renderHgBoard() {
  const rm = getMyHgRoom();
  if (!hgModal || !rm) return;
  if (hgTitle) hgTitle.textContent = `🔔 ${hg.myRoom}번 테이블 · 할리갈리`;
  if (hgMsgEl) hgMsgEl.textContent = rm.msg;
  const secLeft = rm.active && rm.turnEndsAt ? Math.max(0, Math.ceil((rm.turnEndsAt - Date.now()) / 1000)) : 0;
  const myIdx = rm.players.findIndex((p) => p.id === myId);
  const me = myIdx >= 0 ? rm.players[myIdx] : null;
  const othersSeat = rm.players.filter((p) => p.id !== myId);
  if (hgSeatsEl) {
    hgSeatsEl.innerHTML = othersSeat.map((p) => {
      const idx = rm.players.indexOf(p);
      const isTurn = rm.active && idx === rm.turnIdx && !p.out;
      const top = p.open.length ? p.open[p.open.length - 1] : null;
      return `<div class="hg-seat ${isTurn ? 'turn' : ''} ${p.out ? 'out' : ''}">
        <div class="hg-sname">${p.nick}${isTurn ? ` (${secLeft}s)` : ''}</div>
        <div class="hg-card ${top ? '' : 'empty'}">${top ? renderCardHtml(top) : '?'}</div>
        <div class="hg-scnt">${p.out ? '탈락' : `남은 ${p.deck.length}장 (바닥 ${p.open.length})`}</div>
      </div>`;
    }).join('');
  }
  if (me) {
    const isMyTurn = rm.active && myIdx === rm.turnIdx && !me.out;
    const top = me.open.length ? me.open[me.open.length - 1] : null;
    if (hgMeEl) hgMeEl.className = `hg-me ${isMyTurn ? 'turn' : ''} ${me.out ? 'out' : ''}`;
    if (hgMyNameEl) hgMyNameEl.textContent = isMyTurn ? `${me.nick} · 내 차례! (${secLeft}초)` : me.nick;
    if (hgMyCntEl) hgMyCntEl.textContent = me.out ? '탈락!' : `남은 ${me.deck.length}장 · 바닥 ${me.open.length}장`;
    if (hgMyCardEl) {
      hgMyCardEl.className = `hg-card ${top ? '' : 'empty'}`;
      hgMyCardEl.innerHTML = top ? renderCardHtml(top) : '?';
    }
    if (hgFlipBtn) {
      if (me.out) {
        hgFlipBtn.disabled = false;
        hgFlipBtn.textContent = '🚪 방 나가기';
        hgFlipBtn.style.background = 'linear-gradient(135deg,#ef4444,#b91c1c)';
      } else {
        hgFlipBtn.disabled = !isMyTurn;
        hgFlipBtn.textContent = '카드 뒤집기';
        hgFlipBtn.style.background = '';
      }
    }
  }
}

let hgLastSyncAt = 0;
setInterval(() => {
  const rno = hg.myRoom;
  const rm = getMyHgRoom();
  if (!rm || !rm.active) return;
  const now = Date.now();
  // 호스트 2초마다 상태 재동기화 (패킷 유실 시 '내 차례 안 뜸' 방지)
  if (rm.hostId === myId && now - hgLastSyncAt > 2000) {
    hgLastSyncAt = now;
    broadcastHgState(rno);
  }
  if (hgModal && hgModal.classList.contains('on')) {
    const secLeft = rm.turnEndsAt ? Math.max(0, Math.ceil((rm.turnEndsAt - now) / 1000)) : 0;
    const myIdx = rm.players.findIndex((p) => p.id === myId);
    const me = myIdx >= 0 ? rm.players[myIdx] : null;
    if (me && hgMyNameEl) {
      const isMyTurn = (myIdx === rm.turnIdx && !me.out);
      hgMyNameEl.textContent = isMyTurn ? `${me.nick} · 내 차례! (${secLeft}초)` : me.nick;
    }
  }
  const cur = rm.players[rm.turnIdx];
  /* 장한음의 종치기 — 5개가 모이면 잠시 고민하다가(1.1~2.0초) 종을 친다 */
  if (rm.active && rm.hostId === myId && !rm.bellLock) {
    const npcSeat = rm.players.find((pl) => pl.id === NPC_ID && !pl.out);
    if (npcSeat && getHgFiveMatch(rm)) {
      if (!npc.hgBellAt) npc.hgBellAt = now + 1100 + Math.random() * 900;
      else if (now >= npc.hgBellAt) {
        npc.hgBellAt = 0;
        if (getHgFiveMatch(rm)) doHgBell(rno, NPC_ID);
      }
    } else if (npc.hgBellAt) {
      npc.hgBellAt = 0;
    }
  }
  if (cur && cur.id === myId && !cur.out && rm.turnEndsAt && now > rm.turnEndsAt + 200) {
    if (now - (rm.selfAutoSentAt || 0) > 1200) {
      rm.selfAutoSentAt = now;
      if (rm.hostId === myId) doHgFlip(rno, myId, true);
      else broadcast('hg_flip', { room: rno, id: myId, isAuto: true });
    }
  }
  // 이중 안전장치 2: 호스트가 앱 전환 등으로 3초 이상 응답 없으면 생존자 1번이 호스트 승계
  if (rm.hostId !== myId && rm.turnEndsAt && now > rm.turnEndsAt + 3200) {
    const alive = rm.players.filter((p) => !p.out);
    if (alive.length > 0 && alive[0].id === myId) {
      rm.hostId = myId;
      if (cur && !cur.out) doHgFlip(rno, cur.id, true);
      else { advanceHgTurn(rm); broadcastHgState(rno); scheduleHgAutoFlip(rno); }
    }
  }
}, 350);

function advanceHgTurn(rm) {
  const n = rm.players.length;
  for (let step = 1; step <= n; step++) {
    const nxt = (rm.turnIdx + step) % n;
    const pl = rm.players[nxt];
    if (!pl.out && pl.deck.length > 0) {
      rm.turnIdx = nxt;
      rm.turnEndsAt = Date.now() + 6000;
      return true;
    }
  }
  let recovered = false;
  for (const pl of rm.players) {
    if (!pl.out && pl.deck.length === 0 && pl.open.length > 1) {
      const top = pl.open.pop();
      pl.deck = pl.open.splice(0).reverse();
      pl.open.push(top);
      recovered = true;
    }
  }
  if (recovered) {
    for (let step = 1; step <= n; step++) {
      const nxt = (rm.turnIdx + step) % n;
      if (!rm.players[nxt].out && rm.players[nxt].deck.length > 0) {
        rm.turnIdx = nxt;
        rm.turnEndsAt = Date.now() + 6000;
        return true;
      }
    }
  }
  if (getHgFiveMatch(rm)) {
    rm.msg = '🔔 바닥에 5개가 모였어요! 먼저 종을 치세요!';
    rm.turnEndsAt = Date.now() + 8000;
    return false;
  } else {
    const alive = rm.players.filter((p) => !p.out);
    if (alive.length > 1) {
      alive.sort((a, b) => (b.deck.length + b.open.length) - (a.deck.length + a.open.length));
      const topCnt = alive[0].deck.length + alive[0].open.length;
      for (const pl of alive) {
        if ((pl.deck.length + pl.open.length) < topCnt) { pl.deck = []; pl.open = []; pl.out = true; }
      }
      // 동률일 경우에도 무한 루프 방지: 1등 외 정리
      const stillAlive = rm.players.filter((p) => !p.out);
      if (stillAlive.length > 1) {
        for (let k = 1; k < stillAlive.length; k++) { stillAlive[k].deck = []; stillAlive[k].open = []; stillAlive[k].out = true; }
      }
    }
  }
  return false;
}

function checkHgEliminationAndWin(rno) {
  const rm = hg.rooms[rno];
  if (!rm || rm.players.length < 2) return false;
  for (const pl of rm.players) {
    if (!pl.out && pl.deck.length === 0 && pl.open.length === 0) {
      pl.out = true;
    }
  }
  const alive = rm.players.filter((p) => !p.out);
  if (alive.length <= 1) {
    rm.active = false;
    rm.finished = true;
    rm.queue = [];
    rm.readyIds = [];
    clearTimeout(rm.turnTimer);
    const winName = alive[0] ? alive[0].nick : '무승부';
    rm.msg = `🏆 ${winName}님 우승! (나가기 후 다시 시작할 수 있어요)`;
    toast(`🏆 [${rno}번 테이블] 할리갈리 우승! ${winName}님이 최종 우승했어요! 🎉`, 4800);
    playHgSfx('win');
    broadcast('hg_win', { room: rno, winner: winName });
    if (hg.myRoom === rno) renderHgBoard();
    broadcastHgState(rno);
    return true;
  }
  return false;
}

function scheduleHgAutoFlip(rno) {
  const rm = hg.rooms[rno];
  if (!rm) return;
  clearTimeout(rm.turnTimer);
  if (!rm.active || rm.hostId !== myId) return;
  if (typeof npcHgTuneTurn === 'function') npcHgTuneTurn(rm);   // 장한음 차례는 사람보다 빠르게
  const cur = rm.players[rm.turnIdx];
  if (!cur || cur.out || cur.deck.length === 0) {
    if (advanceHgTurn(rm)) {
      if (hg.myRoom === rno) renderHgBoard();
      broadcastHgState(rno);
      scheduleHgAutoFlip(rno);
    } else {
      if (!checkHgEliminationAndWin(rno) && getHgFiveMatch(rm)) {
        if (hg.myRoom === rno) renderHgBoard();
        broadcastHgState(rno);
        rm.turnTimer = setTimeout(() => {
          if (!rm.active || rm.hostId !== myId) return;
          for (const pl of rm.players) {
            if (!pl.out && pl.open.length > 0) {
              const top = pl.open.pop();
              pl.deck.push(...pl.open.splice(0).reverse(), top);
            }
          }
          if (advanceHgTurn(rm)) {
            rm.msg = '⏰ 종 치기 시간 초과! 카드를 다시 섞어 이어가요';
            if (hg.myRoom === rno) renderHgBoard();
            broadcastHgState(rno);
            scheduleHgAutoFlip(rno);
          } else {
            checkHgEliminationAndWin(rno);
          }
        }, 8000);
      }
    }
    return;
  }
  const wait = Math.max(200, (rm.turnEndsAt || (Date.now() + 6000)) - Date.now());
  rm.turnTimer = setTimeout(() => {
    if (!rm.active || rm.hostId !== myId) return;
    const nowCur = rm.players[rm.turnIdx];
    if (nowCur) doHgFlip(rno, nowCur.id, true);
  }, wait);
}

function doHgFlip(rno, actorId, isAuto = false) {
  const rm = hg.rooms[rno];
  if (!rm || !rm.active) return;
  const cur = rm.players[rm.turnIdx];
  if (!cur || cur.id !== actorId || cur.out) return;
  clearTimeout(rm.turnTimer);
  if (cur.deck.length === 0) {
    if (!advanceHgTurn(rm)) {
      checkHgEliminationAndWin(rno);
      return;
    }
    if (hg.myRoom === rno) renderHgBoard();
    broadcastHgState(rno);
    scheduleHgAutoFlip(rno);
    return;
  }
  const code = cur.deck.pop();
  cur.open.push(code);
  const card = parseCard(code);
  rm.msg = isAuto
    ? `⏱️ ${cur.nick}님 시간초과 자동 뒤집기! (${card ? card.icon + '×' + card.c : ''})`
    : `${cur.nick}님이 ${card ? card.icon + '×' + card.c : ''} 카드를 뒤집었어요!`;
  if (cur.id === NPC_ID) rm.msg = `🐭 장한음이 ${card ? card.icon + '×' + card.c : ''} 카드를 뒤집었어!`;
  if (hg.myRoom === rno) playHgSfx('flip');
  if (!checkHgEliminationAndWin(rno)) {
    if (!advanceHgTurn(rm)) {
      checkHgEliminationAndWin(rno);
      return;
    }
    if (hg.myRoom === rno) renderHgBoard();
    broadcastHgState(rno);
    scheduleHgAutoFlip(rno);
  }
}

function doHgBell(rno, ringerId) {
  const rm = hg.rooms[rno];
  if (!rm || !rm.active || rm.bellLock) return;
  const ringer = rm.players.find((p) => p.id === ringerId);
  if (!ringer || ringer.out) return;
  rm.bellLock = true;
  clearTimeout(rm.turnTimer);
  const match = getHgFiveMatch(rm);
  if (match) {
    let won = 0;
    for (const pl of rm.players) {
      if (pl.open.length) {
        won += pl.open.length;
        ringer.deck.unshift(...pl.open.splice(0));
      }
    }
    rm.msg = `🔔 ${ringer.nick}님이 [${match.name} 5개] 성공! 카드 ${won}장 획득!`;
    if (hg.myRoom === rno) playHgSfx('bell_ok');
    rm.turnIdx = rm.players.indexOf(ringer);
    rm.turnEndsAt = Date.now() + 6000;
  } else {
    const othersAlive = rm.players.filter((p) => !p.out && p.id !== ringer.id);
    let lost = 0;
    for (const o of othersAlive) {
      if (ringer.deck.length === 0 && ringer.open.length > 0) {
        ringer.deck = ringer.open.splice(0).reverse();
      }
      if (ringer.deck.length > 0) {
        o.deck.unshift(ringer.deck.pop());
        lost++;
      }
    }
    rm.msg = `❌ ${ringer.nick}님 땡! 5개가 아니어서 ${lost}장 패널티!`;
    if (hg.myRoom === rno) playHgSfx('bell_bad');
  }
  setTimeout(() => { rm.bellLock = false; }, 350);
  if (!checkHgEliminationAndWin(rno)) {
    if (rm.players[rm.turnIdx] && (rm.players[rm.turnIdx].out || rm.players[rm.turnIdx].deck.length === 0)) {
      if (!advanceHgTurn(rm)) { checkHgEliminationAndWin(rno); return; }
    } else {
      rm.turnEndsAt = Date.now() + 6000;
    }
    if (hg.myRoom === rno) renderHgBoard();
    broadcastHgState(rno);
    scheduleHgAutoFlip(rno);
  }
}

function handleHgBroadcast(ev, p) {
  if (!p) return;
  const rno = p.room === 2 ? 2 : 1;
  const rm = hg.rooms[rno];
  if (!rm) return;
  if (ev === 'hg_presence' && p.id && p.id !== myId) {
    const oa = others.get(p.id);
    if (oa) oa.hgState = p.hg || '';
    return;
  }
  if (ev === 'hg_join' && p.id !== myId) {
    if (!rm.queue.some((x) => x.id === p.id) && rm.queue.length < 4) {
      rm.queue.push({ id: p.id, nick: p.nick || '밤비즈' });
      renderHgPill();
      renderHgRoomList();
    }
    if (hg.myRoom === rno && !rm.active) {
      broadcast('hg_sync', { room: rno, queue: rm.queue, readyIds: rm.readyIds || [] });
    }
  } else if (ev === 'hg_sync') {
    if (!rm.active && Array.isArray(p.queue)) {
      for (const u of p.queue) {
        if (u && u.id && !rm.queue.some((x) => x.id === u.id) && rm.queue.length < 4) {
          rm.queue.push({ id: u.id, nick: u.nick || '밤비즈' });
        }
      }
      if (Array.isArray(p.readyIds)) {
        if (!Array.isArray(rm.readyIds)) rm.readyIds = [];
        for (const rid of p.readyIds) {
          if (!rm.readyIds.includes(rid)) rm.readyIds.push(rid);
        }
      }
      renderHgPill();
      renderHgRoomList();
      checkAndAutoStartHalli(rno);
    }
  } else if (ev === 'hg_ready' && p.id && p.id !== myId) {
    if (!rm.active) {
      if (!Array.isArray(rm.readyIds)) rm.readyIds = [];
      if (p.ready && !rm.readyIds.includes(p.id)) rm.readyIds.push(p.id);
      else if (!p.ready) rm.readyIds = rm.readyIds.filter((x) => x !== p.id);
      renderHgPill();
      checkAndAutoStartHalli(rno);
    }
  } else if (ev === 'hg_leave') {
    rm.queue = rm.queue.filter((x) => x.id !== p.id);
    if (Array.isArray(rm.readyIds)) rm.readyIds = rm.readyIds.filter((x) => x !== p.id);
    if (rm.active) {
      const leaver = rm.players.find((x) => x.id === p.id);
      if (leaver) leaver.out = true;
      if (p.newHostId) rm.hostId = p.newHostId;
      if (rm.hostId === myId) {
        if (!checkHgEliminationAndWin(rno)) {
          if (rm.players[rm.turnIdx] && (rm.players[rm.turnIdx].out || rm.players[rm.turnIdx].deck.length === 0)) {
            if (!advanceHgTurn(rm)) { checkHgEliminationAndWin(rno); return; }
          }
          broadcastHgState(rno);
          scheduleHgAutoFlip(rno);
        }
      }
    }
    resetHgRoomIfEmpty(rno);
    renderHgPill();
    renderHgRoomList();
  } else if (ev === 'hg_state' && p.hostId !== myId) {
    if (typeof p.seq === 'number' && p.seq < (rm.seq || 0) && rm.hostId === p.hostId) return;
    rm.seq = p.seq || 0;
    rm.hostId = p.hostId;
    rm.players = p.players || [];
    rm.turnIdx = p.turnIdx || 0;
    rm.turnEndsAt = p.turnEndsAt || (Date.now() + 6000);
    rm.msg = p.msg || '';
    rm.active = !!p.active;
    rm.finished = !!p.finished;
    const amInThisGame = rm.players.some((pl) => pl.id === myId);
    if (amInThisGame && hg.myRoom === rno) {
      if (hgModal) hgModal.classList.add('on');
      if (rm.active) startHgOrgel();
      else stopHgOrgel();
      renderHgBoard();
    }
    renderHgPill();
    renderHgRoomList();
  } else if (ev === 'hg_win') {
    toast(`🏆 [${rno}번 테이블] 할리갈리 우승! ${p.winner || '밤비즈'}님이 최종 우승했어요! 🎉`, 4800);
    playHgSfx('win');
  } else if (ev === 'hg_flip' && rm.hostId === myId) {
    doHgFlip(rno, p.id, !!p.isAuto);
  } else if (ev === 'hg_bell' && rm.hostId === myId) {
    doHgBell(rno, p.id);
  }
}

if (hgRoomClose) hgRoomClose.addEventListener('click', (e) => { e.stopPropagation(); if (hgRoomModal) hgRoomModal.classList.remove('on'); });
if (hgPillStart) hgPillStart.addEventListener('click', (e) => { e.stopPropagation(); startHalliGame(); });
const bindTapLeave = (el) => {
  if (!el) return;
  let lastTap = 0;
  const go = (e) => {
    e.stopPropagation();
    if (e.cancelable) e.preventDefault();
    const now = Date.now();
    if (now - lastTap < 300) return;
    lastTap = now;
    leaveHalliQueue();
  };
  el.addEventListener('touchend', go, { passive: false });
  el.addEventListener('click', go);
};
bindTapLeave(hgPillLeave);
bindTapLeave(hgClose);
const handleHgFlipTap = (e) => {
  e.stopPropagation();
  const rno = hg.myRoom;
  const rm = getMyHgRoom();
  if (!rm) return;
  const myIdx = rm.players.findIndex((p) => p.id === myId);
  if (myIdx >= 0 && rm.players[myIdx] && rm.players[myIdx].out) {
    leaveHalliQueue();
    return;
  }
  if (!rm.active) return;
  if (myIdx !== rm.turnIdx) return;
  hgFlipBtn.disabled = true;
  if (rm.hostId === myId) {
    doHgFlip(rno, myId, false);
  } else {
    broadcast('hg_flip', { room: rno, id: myId });
    setTimeout(() => {
      if (rm.active && rm.turnIdx === myIdx) broadcast('hg_flip', { room: rno, id: myId });
    }, 450);
  }
};
if (hgFlipBtn) {
  let _lastFlipTap = 0;
  const onFlip = (e) => {
    if (e.cancelable) e.preventDefault();
    const now = Date.now();
    if (now - _lastFlipTap < 260) return;
    _lastFlipTap = now;
    handleHgFlipTap(e);
  };
  hgFlipBtn.addEventListener('touchend', onFlip, { passive: false });
  hgFlipBtn.addEventListener('click', onFlip);
}
if (hgBellBtn) {
  let _lastBellTap = 0;
  const onBell = (e) => {
    e.stopPropagation();
    if (e.cancelable) e.preventDefault();
    const now = Date.now();
    if (now - _lastBellTap < 220) return;
    _lastBellTap = now;
    const rno = hg.myRoom;
    const rm = getMyHgRoom();
    if (!rm || !rm.active) return;
    playHgSfx('bell_tap');
    if (rm.hostId === myId) doHgBell(rno, myId);
    else broadcast('hg_bell', { room: rno, id: myId });
  };
  hgBellBtn.addEventListener('touchend', onBell, { passive: false });
  hgBellBtn.addEventListener('click', onBell);
}

// 내 머리 위 할리갈리 상태 말풍선 + 가만히 있어도 2초마다 타인에게 상태 브로드캐스트
let myHgBubAt = 0;
setInterval(() => {
  const rm = getMyHgRoom();
  const st = rm ? (rm.active ? 'play' : (rm.finished ? '' : 'wait')) : '';
  broadcast('hg_presence', { id: myId, hg: st });
  if (st && deer && deer.root) {
    const now = performance.now();
    if (now - myHgBubAt > 3200) {
      myHgBubAt = now;
      showBubble(deer.root, st === 'play' ? '🔔 게임 중...' : '🔔 대기 중...', 3.8);
    }
  }
}, 2000);

/* ---- 아이폰 Safari 채팅 키보드 화면 밀림 방지 ---- */
(function initMobileKeyboardFix() {
  const vv = window.visualViewport;
  const inp = document.getElementById('chat-input');
  const pin = () => { window.scrollTo(0, 0); document.documentElement.scrollTop = 0; document.body.scrollTop = 0; };
  if (vv) {
    vv.addEventListener('resize', pin);
    vv.addEventListener('scroll', pin);
  }
  if (inp) {
    inp.addEventListener('focus', () => { setTimeout(pin, 50); setTimeout(pin, 200); });
    inp.addEventListener('blur', pin);
  }
})();


/* ---- 채팅창 꾹 눌러서 위치 이동 + 자동 저장 ---- */
(function initDraggableChatBar() {
  const bar = document.getElementById('chat-bar');
  const inp = document.getElementById('chat-input');
  if (!bar) return;
  try {
    const saved = JSON.parse(localStorage.getItem('wc_chat_pos_v2') || 'null');
    if (saved && Number.isFinite(saved.x) && Number.isFinite(saved.y)) {
      bar.style.right = 'auto';
      bar.style.left = Math.max(8, Math.min(window.innerWidth - 180, saved.x)) + 'px';
      bar.style.top = Math.max(48, Math.min(window.innerHeight - 60, saved.y)) + 'px';
      bar.style.bottom = 'auto';
    }
  } catch {}

  let holdTimer = null, dragging = false, startX = 0, startY = 0, origL = 0, origT = 0;
  const startDragMode = (cx, cy) => {
    dragging = true;
    if (inp) inp.blur();
    const r = bar.getBoundingClientRect();
    origL = r.left; origT = r.top;
    startX = cx; startY = cy;
    bar.style.boxShadow = '0 0 16px rgba(253,224,71,0.85)';
    bar.style.transition = 'none';
  };
  const onDown = (cx, cy) => {
    clearTimeout(holdTimer);
    dragging = false;
    holdTimer = setTimeout(() => startDragMode(cx, cy), 350);
  };
  const onMove = (cx, cy, e) => {
    if (!dragging) {
      if (Math.hypot(cx - startX, cy - startY) > 12) clearTimeout(holdTimer);
      return;
    }
    if (e && e.cancelable) e.preventDefault();
    const nx = Math.max(8, Math.min(window.innerWidth - bar.offsetWidth - 8, origL + (cx - startX)));
    const ny = Math.max(46, Math.min(window.innerHeight - bar.offsetHeight - 10, origT + (cy - startY)));
    bar.style.right = 'auto';
    bar.style.left = nx + 'px';
    bar.style.top = ny + 'px';
    bar.style.bottom = 'auto';
  };
  const onUp = () => {
    clearTimeout(holdTimer);
    if (!dragging) return;
    dragging = false;
    bar.style.boxShadow = '';
    try {
      const r = bar.getBoundingClientRect();
      localStorage.setItem('wc_chat_pos_v2', JSON.stringify({ x: Math.round(r.left), y: Math.round(r.top) }));
    } catch {}
  };

  bar.addEventListener('touchstart', (e) => { if (e.touches[0]) { startX = e.touches[0].clientX; startY = e.touches[0].clientY; onDown(startX, startY); } }, { passive: true });
  window.addEventListener('touchmove', (e) => { if (e.touches[0]) onMove(e.touches[0].clientX, e.touches[0].clientY, e); }, { passive: false });
  window.addEventListener('touchend', onUp);

  bar.addEventListener('mousedown', (e) => { startX = e.clientX; startY = e.clientY; onDown(startX, startY); });
  window.addEventListener('mousemove', (e) => onMove(e.clientX, e.clientY, e));
  window.addEventListener('mouseup', onUp);
})();

/* ══════════════════════════════════════════════════════════════════════════
   정각 선물찾기 공지 이미지 팝업 (본섭 공개)
   ─ GIFT_EVENT 면 접속할 때 화면 가운데에 공지 이미지를 먼저 띄운다.
   ─ 배경을 눌러도 실수로 닫히지 않고, 우측 상단 ✕ 를 눌러야 닫힌다.
   ─ ✕ 로 한 번 닫은 브라우저는 localStorage(wc_gift_notice_v1_dismissed)에 남겨
     새로고침·재접속해도 다시 뜨지 않는다.
   ══════════════════════════════════════════════════════════════════════════ */
const GIFT_NOTICE_KEY = 'wc_gift_notice_v1_dismissed';
function giftNoticeDismissed() {
  try { return localStorage.getItem(GIFT_NOTICE_KEY) === '1'; } catch (e) { return false; }
}
function markGiftNoticeDismissed() {
  try { localStorage.setItem(GIFT_NOTICE_KEY, '1'); } catch (e) {}
}
let giftNoticeOpen = false;
function closeGiftNotice() {
  const el = document.getElementById('gift-notice');
  if (!el || !giftNoticeOpen) return;
  giftNoticeOpen = false;
  el.classList.remove('on');
  el.setAttribute('aria-hidden', 'true');
  markGiftNoticeDismissed();     // 한 번 닫은 공지는 다시 띄우지 않는다
}
function showAnonEventModal() {
  const el = document.getElementById('anon-event-modal');
  if (!el) return;
  el.classList.add('open');
  const close = () => { el.classList.remove('open'); };
  const ok = document.getElementById('ae-ok');
  const x = document.getElementById('ae-close');
  if (ok && !ok._b) { ok._b = true; ok.addEventListener('click', close); }
  if (x && !x._b) { x._b = true; x.addEventListener('click', close); }
  if (!el._b) { el._b = true; el.addEventListener('click', (e) => { if (e.target === el) close(); }); }
}

function showAnonBannerNotice() {
  /* 2026-12-23 사용자 요청으로 매일 밤 23:00~23:30 자동 익명 가면무도회 제거 (관리자 수동 토글 전용) — 안내 배너도 띄우지 않는다 */
  return;
}

function showUpdateNotice() {
  const KEY = 'wt_update_notice_1214_cnt';
  let cnt = 0;
  try { cnt = Number(localStorage.getItem(KEY) || 0) || 0; } catch (e) {}
  if (cnt >= 3) {
    showAnonBannerNotice();
    return;
  }
  try { localStorage.setItem(KEY, String(cnt + 1)); } catch (e) {}
  const el = document.getElementById('update-notice-modal');
  if (!el) { showAnonBannerNotice(); return; }
  el.classList.add('open');
  const close = () => {
    el.classList.remove('open');
    showAnonBannerNotice();
  };
  const ok = document.getElementById('un-ok');
  const x = document.getElementById('un-close');
  if (ok && !ok._b) { ok._b = true; ok.addEventListener('click', close); }
  if (x && !x._b) { x._b = true; x.addEventListener('click', close); }
  if (!el._b) { el._b = true; el.addEventListener('click', (e) => { if (e.target === el) close(); }); }
}
setTimeout(() => { if (state.started && !state.intro) showUpdateNotice(); }, 900);
function showGiftNotice() {
  /* 2026-12-13 윤승 님 요청으로 접속 시 공지 이미지 팝업 비활성화 */
  return;
}
(function initGiftNotice() {
  const el = document.getElementById('gift-notice');
  if (!el) return;
  const x = document.getElementById('gift-notice-x');
  if (x) x.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); closeGiftNotice(); });
  el.addEventListener('click', (e) => { e.stopPropagation(); });   // 배경 탭으로는 닫히지 않는다
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && giftNoticeOpen) closeGiftNotice(); });
  if (!GIFT_EVENT) return;
  const img = el.querySelector('img');
  if (img && !img.complete) {
    let shown = false;
    const go = () => { if (shown) return; shown = true; showGiftNotice(); };
    img.addEventListener('load', go, { once: true });
    img.addEventListener('error', go, { once: true });
    setTimeout(go, 1200);
  } else {
    showGiftNotice();
  }
})();

/* ════════════════════════════════════════════════════════════════════════
   2026-12-23 pm6 — 자동 입장(재방문) 호출은 여기, 모듈 맨 끝에서!
   · 여기까지 오면 CONC · BDAY · XMAS 등 모든 모듈 상수가 초기화돼 있다.
   · 예전에는 이 호출이 `const CONC` 선언보다 위에 있어, 재방문(wt_joined=1) 자동 입장 때
     startTree → setMusic → `CONC.inHall` 참조가 TDZ ReferenceError 로 실패했고
     try/catch 에 삼켜져 BGM·오디오가 아예 시작되지 않았다.
   · 첫 입장(인트로 화면 → '광장으로 들어가기' 클릭)은 이 호출과 별개로 startTree 가 직접 불린다. */
try {
  if (localStorage.getItem('wt_joined') === '1' && !new URLSearchParams(location.search).has('intro')) {
    startTree();
  }
} catch (e) {}
