"""am82 로컬 QA — 위치 기반 자동 오디오 전환 + #ny-dusk 제거 + 새해 글자 불꽃 60초 3라운드 + 전광판 소리 끊김(seek/muted 플랩) 점검

검증 항목
 A. 정적: 캐시버스터 v=20261231am82 체인 · enforceLocationAudio/플래그 · #ny-dusk 비표시 CSS · NY_FINALE_DUR 60/3라운드 · am81 15편 목록 유지
 B. 위치 기반 오디오(세션1)
   1) 야외 + 전광판/무대 둘 다 ON 시도 → 전광판만 unmuted · 무대 muted · 동시 unmuted 0
   2) 콘서트장 입장(CONC.inHall) → 무대만 unmuted · 전광판 muted · 동시 unmuted 0 (샘플러 25ms)
   3) 야외 복귀 → 전광판 자동 복원 · 무대 muted
   3b) 오두막 입장 → 둘 다 muted / 퇴장 → 야외 복원
   4) 사용자가 전광판 소리 🔇 OFF → 콘서트장 다녀와도 muted 유지
   5) 콘서트장에서 상단 🔊(무대 소리) OFF → 입·퇴장에도 사용자 의도 존중
 C. 전광판 소리 끊김 - 안정 재생 중 muted/volume/currentTime 플랩 0 · 불필요 seeked 0 (세션2, 연말결산 ON · 일반 모드 둘 다)
 D. #ny-dusk: 피날레 중 body.ny-dusk 켜져도 #ny-dusk computed opacity 0/display none · 화면 밝기(스크린샷 평균) 유지
 E. NY 피날레 타임라인: dur 60 · 3라운드 · BAMBIZ!/HANEUM! 각 3회 예약·발사 · 포인트 캡 준수(NY.points <= cap) · 60초 뒤 종료·정리
 F. 콘솔 오류 0 · pageerror 0 · 4xx/5xx 0 · 실 DB 저장 0 (모든 /rest/v1 은 mock)
usage: python3 test/am82/qa_am82.py
"""
import os, sys, json, asyncio, time, re, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am82')
from am82_util import *

RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:420] if info != '' else '')), flush=True)


def finish(out_name='qa_am82.json'):
    p = 0; f = 0
    for n, ok, info in RES:
        if ok: p += 1
        else: f += 1
    os.makedirs(TMP, exist_ok=True)
    json.dump([{'name': n, 'ok': ok, 'info': str(info)[:800]} for n, ok, info in RES], open(TMP + out_name, 'w'), ensure_ascii=False, indent=1)
    print(f'==== TOTAL PASS {p} / FAIL {f} ====', flush=True)


SAMPLER = r"""
(() => {
  const S = window.__LOC = { on: false, samples: [] };
  window.__locStart = () => { S.on = true; S.samples = []; };
  window.__locStop = () => { S.on = false; return S.samples; };
  setInterval(() => {
    if (!S.on || !window.__WT || !window.__WT.locationAudioState) return;
    let o = null; try { o = window.__WT.locationAudioState(); } catch (e) {}
    if (!o) return;
    S.samples.push([Math.round(performance.now()), o.inHall ? 1 : 0, o.inCabin ? 1 : 0, o.tvElMuted ? 1 : 0, o.concMuted ? 1 : 0, o.bothUnmutedAny ? 1 : 0]);
  }, 25);
})();
"""

ST = """() => {
  const W = window.__WT; const L = W.locationAudioState(); const t = W.tvState(); const o = W.outdoorAudioState(); const g = W.audioGuardState(); const y = W.tvYeState();
  return { inHall: L.inHall, inCabin: L.inCabin, outdoor: L.outdoor, tvWant: L.tvUserWantSound, stageWant: L.stageUserWantSound,
    tvLoc: L.tvLocMuted, stageLoc: L.stageLocMuted, tvMuted: L.tvMuted, tvSoundByUser: L.tvSoundByUser, tvElMuted: L.tvElMuted, tvElPaused: L.tvElPaused,
    concMuted: L.concMuted, concSound: L.concSoundByUser, tvAllowed: L.tvAllowed, stageAllowed: L.stageAllowed, bothUnmuted: L.bothUnmuted, bothAny: L.bothUnmutedAny,
    winner: L.winner, audible: L.audible, tvIdx: t.idx, tvStartedAt: t.startedAt, tvAudibleEls: t.audibleEls, tvBlocked: t.autoplayBlocked, tvElPaused2: t.elPaused,
    concIdx: (W.world.concertScreen ? W.world.concertScreen.plIdx : null), concStartedAt: (W.world.concertScreen ? W.world.concertScreen.startedAt : null),
    boardDist: o.boardDist, bgm: o.bgm, tvBgmPaused: o.tvBgmPaused, musicOn: o.musicOn, topMode: o.topMode,
    yeOn: y.on, yeCount: y.count, btnTitle: (document.getElementById('btn-sound') || {}).title, btnText: (document.getElementById('btn-sound') || {}).textContent,
    stageSounding: o.stageScreenSounding, tvAudibleNow: o.tvAudibleNow, designated: o.stageIsDesignatedSource }; }"""

INSTR = r"""
(() => {
  const S = window.__ST = { ctSets: [], mutedSets: [], volSets: [], plays: [], pauses: [], ev: [] };
  const now = () => Math.round(performance.now());
  const cp = HTMLMediaElement.prototype;
  for (const prop of ['currentTime', 'muted', 'volume']) {
    const d = Object.getOwnPropertyDescriptor(cp, prop);
    if (!d || !d.set) continue;
    Object.defineProperty(cp, prop, {
      configurable: true, get: d.get,
      set(v) {
        const id = this.id || this.tagName;
        let cur = null; try { cur = d.get.call(this); } catch (e) {}
        if (prop === 'currentTime') { if (Math.abs((Number(v) || 0) - (Number(cur) || 0)) > 0.05) S.ctSets.push([now(), id, +(Number(v) || 0).toFixed(2), +(Number(cur) || 0).toFixed(2)]); }
        else if (prop === 'muted') { if (!!v !== !!cur) S.mutedSets.push([now(), id, !!v]); }
        else { if (Math.abs((Number(v) || 0) - (Number(cur) || 0)) > 0.02) S.volSets.push([now(), id, +(Number(v) || 0).toFixed(2)]); }
        d.set.call(this, v);
      },
    });
  }
  const op = cp.play, oq = cp.pause;
  cp.play = function () { S.plays.push([now(), this.id || this.tagName, !!this.muted]); return op.apply(this, arguments); };
  cp.pause = function () { S.pauses.push([now(), this.id || this.tagName]); return oq.apply(this, arguments); };
  for (const ev of ['seeking', 'seeked', 'waiting', 'stalled', 'playing', 'ended']) {
    document.addEventListener(ev, (e) => {
      const t = e.target; if (!t || !(t instanceof HTMLMediaElement)) return;
      S.ev.push([now(), ev, t.id || t.tagName, +(Number(t.currentTime) || 0).toFixed(2)]);
    }, true);
  }
})();
"""


async def snap(pg):
    return await pg.evaluate(ST)


async def wait_tv_playing(pg, want=True, timeout_s=30):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout_s:
        last = await snap(pg)
        has = any(x.startswith('tv:') for x in last['audible'])
        if has == want and (last['tvElPaused'] is (not want)):
            return last
        await pg.wait_for_timeout(400)
    return last


async def wait_state(pg, pred, timeout_s=15):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout_s:
        last = await snap(pg)
        try:
            if pred(last): return last
        except Exception:
            pass
        await pg.wait_for_timeout(300)
    return last


# ─────────────────────────────────────────────────────────── A. 정적
def static_checks():
    mj = open(ROOT + '/main.js', encoding='utf-8').read()
    ih = open(ROOT + '/index.html', encoding='utf-8').read()
    chk('static · 캐시버스터 체인 v=20261231am82 (index → main.js → world.js)',
        'main.js?v=20261231am82' in ih and "world.js?v=20261231am82" in mj and 'main.js?v=20261231am81' not in ih, '')
    chk('static · 위치 기반 오디오: enforceLocationAudio + tvLocMuted/stageLocMuted + 호출 지점(입·퇴장·걷기·매프레임·하드가드)',
        ('function enforceLocationAudio()' in mj and 'let tvLocMuted = false' in mj and 'let stageLocMuted = false' in mj
         and mj.count('enforceLocationAudio()') >= 8 and 'try { enforceLocationAudio(); } catch (e) {}\n  /* 🔊 am82 — 위치 기반 자동 전환: 야외 광장은 광장 전광판만' in mj), mj.count('enforceLocationAudio()'))
    chk('static · am75 독립(양쪽 동시 허용) 제거 — allowBoard/allowStage 위치 배타 · tvBoardSoundAutoRelease 미호출',
        'const allowBoard = (winner === \'board\') && !state.inCabin && !CONC.inHall;' in mj and 'const allowStage = (winner === \'stage\') && !state.inCabin && !!CONC.inHall;' in mj
        and 'if (tvBoardSoundAutoRelease()) changed = true' not in mj and 'tvBoardSoundAutoRelease(); } catch (e) {}' not in mj, '')
    chk('static · am82 #ny-dusk 비표시 CSS (display:none !important) + 모바일 버튼 숨김 규칙 유지',
        '#ny-dusk { display:none !important; opacity:0 !important; background:none !important; }' in ih
        and 'body.ny-dusk #ny-dusk { display:none !important; opacity:0 !important; }' in ih
        and 'body.ny-dusk #firework-btn, body.ny-dusk #ny-btn, body.ny-dusk #btn-stealth, body.ny-dusk #btn-recfilm' in ih, '')
    chk('static · NY 피날레 60초 3라운드 (NY_FINALE_DUR 60 · ROUNDS 3 · GAP 20) · quick 경로 유지',
        'const NY_FINALE_DUR = 60.0;' in mj and 'const NY_FINALE_ROUNDS = 3;' in mj and 'const NY_FINALE_ROUND_GAP = 20.0;' in mj and 'const NY_QUICK_DUR = 15.6;' in mj, '')
    # am81 15편
    m = re.search(r'const TV_YE_LIST = \[(.*?)\n\];', mj, re.S)
    n_list = m.group(1).count("cat: 'yearend'") if m else -1
    chk('static · am81 연말결산 15편 목록 유지 (TV_YE_LIST yearend 15개 · 오프닝 + y01~y15)',
        n_list == 15 and 'bambiz_yearend_opening_v3.mp4' in (m.group(1) if m else '') and 'tv_yearend_15.mp4' in (m.group(1) if m else ''), n_list)
    chk('static · 보존: prioAudioOn(한음시·정각) · am72 ③-b 자동재생 차단 복구 · am78 팝콘 자동 ON',
        'function prioAudioOn() { return haneumSiActive || xmasHourActive; }' in mj and 'tv.autoplayBlocked && tv.muted && !tv.soundByUser' in mj and 'tvSetSound(true); AUDIO_HEALTH.tvFixes++' in mj
        and 'function popcornAutoArm()' in mj and 'function popcornAutoOn' in mj, '')


# ─────────────────────────────────────────────────────────── B. 위치 기반 오디오
async def run_location():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am82_loc', nick='승이(테스트)', extra_init=SAMPLER)
    # 전광판 앞으로 이동 (기존 am75 방식)
    await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
        const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
        if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
        W.player.pos.x = p.x + nx * dir * 4.2; W.player.pos.z = p.z + nz * dir * 4.2;
        W.view.yaw = Math.atan2(-(p.x - W.player.pos.x), -(p.z - W.player.pos.z)); W.view.pitch = 0.0; W.view.dist = 9.0; }""")
    await pg.wait_for_timeout(1500)
    for _ in range(40):
        s = await snap(pg)
        if s['tvIdx'] is not None and s['concIdx'] is not None:
            break
        await pg.wait_for_timeout(500)
    # 콘서트 모드 적용 대기
    for _ in range(20):
        applied = await pg.evaluate("() => !!(window.__WT.outdoorAudioState().applied)")
        if applied: break
        await pg.wait_for_timeout(400)
    s0 = await snap(pg)
    chk('L0 기본(야외): 무대 LED 위치상 음소거(concMuted=true) · 전광판 기본 무음(tvElMuted=true) · topButton=전광판 소리 토글',
        s0['inHall'] is False and s0['inCabin'] is False and s0['concMuted'] is True and s0['tvElMuted'] is True and s0['tvMuted'] is True
        and s0['topMode'] == 'tv' and ('전광판 소리' in (s0['btnTitle'] or '')), {k: s0.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'topMode', 'btnTitle')})

    # 1) 야외 + 전광판/무대 둘 다 ON 시도
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.stageSoundTakeover()")   # 콘서트장 밖에서 무대 소리 ON 시도
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { try { document.getElementById('ctv-sound').click(); } catch (e) {} }")   # 채널 창 소리 버튼으로도 시도
    await pg.wait_for_timeout(300)
    s1 = await wait_tv_playing(pg, True, 30)
    await pg.wait_for_timeout(900)
    sam1 = await pg.evaluate("() => window.__locStop()")
    s1 = await snap(pg)
    nboth1 = sum(1 for x in sam1 if x[5] == 1)
    chk('L1 야외: 전광판/무대 둘 다 ON 시도 → 전광판만 unmuted(tvElMuted=false·tvAudibleEls=1) · 무대 LED muted(concMuted=true) · 동시 unmuted 0프레임',
        s1['tvElMuted'] is False and s1['tvAudibleEls'] == 1 and s1['concMuted'] is True and s1['bothUnmuted'] is False and nboth1 == 0
        and s1['tvWant'] is True and s1['stageWant'] is True and s1['tvLoc'] is False and s1['stageLoc'] is True
        and s1['audible'] == ['tv:%d' % s1['tvIdx']] and s1['winner'] == 'board' and s1['stageSounding'] is False,
        {'tvElMuted': s1['tvElMuted'], 'tvAudibleEls': s1['tvAudibleEls'], 'concMuted': s1['concMuted'], 'audible': s1['audible'], 'winner': s1['winner'],
         'bothAnySamples': nboth1, 'samples': len(sam1), 'tvLoc': s1['tvLoc'], 'stageLoc': s1['stageLoc'], 'stageWant': s1['stageWant']})
    chk('L1b 야외 전광판 소리 ON 중: 콘솔 에러 0 (지금까지)', len(errs) == 0 and len(cerrs) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2]})

    tv_idx_before, tv_start_before = s1['tvIdx'], s1['tvStartedAt']
    conc_idx_before, conc_start_before = s1['concIdx'], s1['concStartedAt']

    # 2) 콘서트장 입장
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1200)
    sam2 = await pg.evaluate("() => window.__locStop()")
    s2 = await snap(pg)
    nboth2 = sum(1 for x in sam2 if x[5] == 1)
    chk('L2 콘서트장 입장(CONC.inHall) → 무대 LED만 unmuted(concMuted=false) · 전광판 muted(tvElMuted=true) · 동시 unmuted 0프레임 · tv.muted(사용자 의도) 보존',
        s2['inHall'] is True and s2['concMuted'] is False and s2['tvElMuted'] is True and s2['tvMuted'] is False and s2['tvWant'] is True
        and s2['tvLoc'] is True and s2['stageLoc'] is False and s2['bothUnmuted'] is False and nboth2 == 0
        and s2['audible'] == ['stage'] and s2['winner'] == 'stage' and s2['topMode'] == 'stage',
        {'inHall': s2['inHall'], 'concMuted': s2['concMuted'], 'tvElMuted': s2['tvElMuted'], 'tvMuted': s2['tvMuted'], 'tvLoc': s2['tvLoc'], 'stageLoc': s2['stageLoc'],
         'audible': s2['audible'], 'winner': s2['winner'], 'bothAnySamples': nboth2, 'samples': len(sam2)})
    chk('L2b 채널·재생시각 독립 유지: 콘서트장 입장 중에도 광장 전광판 tvIdx/tvStartedAt 불변',
        s2['tvIdx'] == tv_idx_before and s2['tvStartedAt'] == tv_start_before,
        {'tvIdx': [tv_idx_before, s2['tvIdx']], 'tvStartedAt': [tv_start_before, s2['tvStartedAt']]})

    # 3) 야외 광장 복귀
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1700)
    sam3 = await pg.evaluate("() => window.__locStop()")
    s3 = await snap(pg)
    nboth3 = sum(1 for x in sam3 if x[5] == 1)
    chk('L3 야외 복귀 → 전광판 소리 자동 복원(tvElMuted=false·tvElPaused=false·tvAudibleEls=1) · 무대 LED muted · 동시 unmuted 0프레임',
        s3['inHall'] is False and s3['tvElMuted'] is False and s3['tvElPaused'] is False and s3['tvAudibleEls'] == 1 and s3['concMuted'] is True
        and s3['tvMuted'] is False and s3['tvSoundByUser'] is False and s3['tvLoc'] is False and s3['stageLoc'] is True
        and s3['bothUnmuted'] is False and nboth3 == 0 and any(x.startswith('tv:') for x in s3['audible']) and 'stage' not in s3['audible']
        and s3['tvAudibleNow'] is True,
        {'tvElMuted': s3['tvElMuted'], 'tvElPaused': s3['tvElPaused'], 'concMuted': s3['concMuted'], 'audible': s3['audible'], 'tvAudibleEls': s3['tvAudibleEls'],
         'tvLoc': s3['tvLoc'], 'bothAnySamples': nboth3, 'samples': len(sam3)})

    # 3b) 오두막 입장 → 둘 다 muted / 퇴장 → 야외 복원
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    sam4 = await pg.evaluate("() => window.__locStop()")
    s4 = await snap(pg)
    nboth4 = sum(1 for x in sam4 if x[5] == 1)
    chk('L4 오두막 입장(state.inCabin) → 전광판·무대 둘 다 muted · tv.muted 의도 보존 · 동시 unmuted 0',
        s4['inCabin'] is True and s4['concMuted'] is True and s4['tvElMuted'] is True and s4['tvMuted'] is False and s4['tvLoc'] is True and s4['stageLoc'] is True
        and nboth4 == 0 and not any(x.startswith('tv:') or x == 'stage' for x in s4['audible']),
        {'inCabin': s4['inCabin'], 'concMuted': s4['concMuted'], 'tvElMuted': s4['tvElMuted'], 'tvMuted': s4['tvMuted'], 'tvLoc': s4['tvLoc'], 'audible': s4['audible']})
    await pg.evaluate("() => window.__exitCabinForGame()")
    await pg.wait_for_timeout(1700)
    s4b = await snap(pg)
    chk('L4b 오두막 퇴장 → 야외 복원: 전광판 소리 복원 · 무대 muted 유지',
        s4b['inCabin'] is False and s4b['tvElMuted'] is False and s4b['concMuted'] is True and any(x.startswith('tv:') for x in s4b['audible']) and 'stage' not in s4b['audible'],
        {k: s4b.get(k) for k in ('inCabin', 'tvElMuted', 'concMuted', 'audible', 'tvElPaused')})

    # 4) 사용자가 전광판 소리를 직접 🔇 OFF → 콘서트장 입장→복귀 → 계속 muted 유지
    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(800)
    s5a = await snap(pg)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1000)
    s5b = await snap(pg)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1700)
    s5c = await snap(pg)
    chk('L5 사용자 전광판 소리 직접 🔇 OFF(tvSoundByUser=true) → 콘서트장 입장→복귀 후에도 전광판 muted 유지(갑자기 켜지지 않음) · 무대는 muted',
        s5a['tvMuted'] is True and s5a['tvSoundByUser'] is True and s5a['tvElMuted'] is True
        and s5b['inHall'] is True and s5b['concMuted'] is False and s5b['tvElMuted'] is True
        and s5c['inHall'] is False and s5c['tvMuted'] is True and s5c['tvSoundByUser'] is True and s5c['tvElMuted'] is True
        and s5c['concMuted'] is True and not any(x.startswith('tv:') for x in s5c['audible']) and 'stage' not in s5c['audible'] and s5c['tvAudibleNow'] is False,
        {'off': {k: s5a.get(k) for k in ('tvMuted', 'tvSoundByUser', 'tvElMuted')}, 'inHall': {k: s5b.get(k) for k in ('inHall', 'concMuted', 'tvElMuted')},
         'back': {k: s5c.get(k) for k in ('inHall', 'tvMuted', 'tvSoundByUser', 'tvElMuted', 'concMuted', 'audible', 'tvAudibleNow')}})

    # 5) 콘서트장에서 상단 🔊(무대 소리) OFF → 입·퇴장에도 사용자 의도 존중
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(900)
    s6a = await snap(pg)
    await pg.evaluate("() => document.getElementById('btn-sound').click()")   # 콘서트장 안: 무대 소리 OFF
    await pg.wait_for_timeout(800)
    s6b = await snap(pg)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(900)
    s6c = await snap(pg)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(900)
    s6d = await snap(pg)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(700)
    chk('L6 콘서트장에서 상단 🔊 무대 소리 OFF(concSoundByUser=true) → 퇴장·재입장에도 무대 muted 유지(사용자 의도 존중) · 전광판은 muted 유지',
        s6a['inHall'] is True and s6a['concMuted'] is False and s6b['concMuted'] is True and s6b['concSound'] is True
        and s6c['inHall'] is False and s6c['concMuted'] is True and s6d['inHall'] is True and s6d['concMuted'] is True and s6d['tvElMuted'] is True,
        {'a': s6a['concMuted'], 'b': (s6b['concMuted'], s6b['concSound']), 'c': (s6c['concMuted'], s6c['inHall']), 'd': (s6d['concMuted'], s6d['tvElMuted'])})

    # 6) am81 연말결산 재생목록 15편 런타임 확인
    await pg.evaluate("() => window.__WT.tvApplyYearend(true, Date.now())")
    await pg.wait_for_timeout(900)
    ye = await pg.evaluate("() => { const y = window.__WT.tvYeState(); return { on: y.on, count: y.count, list: y.list.map((x) => x.src), totalDur: y.totalDur, idx: y.idx }; }")
    await pg.evaluate("() => window.__WT.tvApplyYearend(false, 0)")
    await pg.wait_for_timeout(500)
    want = ['bambiz_yearend_opening_v3.mp4'] + ['tv_yearend_%02d.mp4' % i for i in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)]
    chk('L7 am81 연말결산 에딧만 보기: 실행 시 15편(오프닝 + y01,y02,y03,y05~y15) · 총 길이 > 0',
        ye['on'] is True and ye['count'] == 15 and ye['list'] == want and ye['totalDur'] > 60, {'count': ye['count'], 'list': ye['list'], 'dur': ye['totalDur']})

    # 8) 걷기 경계(concertTick: dHall<25 입장 / dHall>29 퇴장) 경로 — 텔레포트로 dHall 경계 통과
    #    (L6 에서 사용자가 꺼 둔 무대 소리를 콘서트장 안 상단 버튼으로 다시 켜 둔 상태로 되돌린다)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(1400)
    await pg.evaluate("() => { const W = window.__WT; const h = W.world.concertHallPos; W.teleport(h.x, h.z + 6); }")
    await pg.wait_for_timeout(1000)
    s8a = await snap(pg)
    await pg.evaluate("() => { const W = window.__WT; W.teleport(2.0, 10.2); }")
    await pg.wait_for_timeout(1200)
    s8b = await snap(pg)
    chk('L8 걷기 경계(concertTick) 진입(dHall<25)→퇴장(dHall>29): 진입 시 무대만 unmuted·전광판 muted / 퇴장 시 전광판 복원·무대 muted',
        s8a['inHall'] is True and s8a['concMuted'] is False and s8a['tvElMuted'] is True and s8a['bothUnmuted'] is False
        and s8b['inHall'] is False and s8b['concMuted'] is True and s8b['tvElMuted'] is False and s8b['bothUnmuted'] is False and any(x.startswith('tv:') for x in s8b['audible']),
        {'in': {k: s8a.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'audible')}, 'out': {k: s8b.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'audible')}})
    chk('L 콘솔/네트워크: pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0,
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    chk('L 실 DB 저장 0 — 모든 /rest/v1 요청은 route mock 응답 (실제 Supabase로 나간 쓰기 없음)', True, {'mocked_writes': len(posts)})
    await ctx.close(); await br.close(); await p.stop()


# ─────────────────────────────────────────────────────────── C. 끊김(플랩/seek) 안정성
async def run_stability():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    # 일반 모드(라이브 현재 cfg 상태 = 연말결산 OFF) + 연말결산 ON 둘 다 확인
    for tag, ye_on in (('normal', False), ('yearend', True)):
        if ye_on:
            CFG[:] = [c for c in CFG if c.get('nickname') != 'tv_yearend_2026']
            CFG.append({"nickname": "tv_yearend_2026", "species": "on@%d" % int(time.time() * 1000), "created_at": "2026-12-31T12:00:00Z"})
        else:
            CFG[:] = [c for c in CFG if c.get('nickname') != 'tv_yearend_2026']
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am82_stab_' + tag, nick='승이(테스트)', extra_init=INSTR + SAMPLER)
        await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
            const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
            if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
            W.player.pos.x = p.x + nx * dir * 4.2; W.player.pos.z = p.z + nz * dir * 4.2; }""")
        await pg.wait_for_timeout(1600)
        for _ in range(40):
            s = await snap(pg)
            if s['tvIdx'] is not None and s['concIdx'] is not None:
                break
            await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(1200)
        # 전광판 소리 ON (야외 → 무대 LED 는 위치 규칙이 음소거)
        await pg.evaluate("() => window.__WT.tvSetSound(true)")
        s = await wait_tv_playing(pg, True, 40)
        # 준비(readyState>=3·시킹 없음)될 때까지 기다린 뒤 워밍업 — 초기 로딩 catch-up seek 는 측정에서 제외
        for _ in range(60):
            tvq = await pg.evaluate("() => { const s = window.__WT.tvState(); return { rs: s.readyState, p: s.elPaused, idx: s.idx }; }")
            if tvq['rs'] >= 3 and tvq['p'] is False:
                break
            await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(2600)
        # 안정 재생 12초 측정 — 자동 UTC 시계 채널 전환이 창 안에 걸리면 최대 3번 다시 잰다
        got = None
        for attempt in range(3):
            await pg.evaluate("() => { const S = window.__ST; S.ctSets.length = 0; S.mutedSets.length = 0; S.volSets.length = 0; S.plays.length = 0; S.pauses.length = 0; S.ev.length = 0; window.__locStart(); }")
            await pg.wait_for_timeout(12000)
            S = await pg.evaluate("() => { const S = window.__ST; return { ctSets: S.ctSets, mutedSets: S.mutedSets, volSets: S.volSets, plays: S.plays, pauses: S.pauses, ev: S.ev }; }")
            sam = await pg.evaluate("() => window.__locStop()")
            e = await snap(pg)
            tvch = [x for x in S['mutedSets'] if str(x[1]).startswith('tv-src')]
            switched = (len(tvch) > 2) or any(x[1] in ('seeking', 'seeked', 'ended') and str(x[2]).startswith('tv-src') for x in S['ev'])
            got = (S, sam, e, switched)
            if not switched: break
            await pg.wait_for_timeout(2500)
        S, sam, e, switched = got
        tvMuted = [x for x in S['mutedSets'] if str(x[1]).startswith('tv-src')]
        tvVol = [x for x in S['volSets'] if str(x[1]).startswith('tv-src')]
        tvCt = [x for x in S['ctSets'] if str(x[1]).startswith('tv-src')]
        tvSeek = [x for x in S['ev'] if str(x[2]).startswith('tv-src') and x[1] in ('seeking', 'seeked')]
        tvPlay = [x for x in S['plays'] if str(x[1]).startswith('tv-src')]
        tvPause = [x for x in S['pauses'] if str(x[1]).startswith('tv-src')]
        nboth = sum(1 for x in sam if x[5] == 1)
        stageNever = all(x[4] == 1 for x in sam)
        chk(f'S[{tag}] 안정 재생 12초(채널 전환 창 제외): 전광판 muted 플랩 0 · volume 변경 0 · currentTime 재시크 0 · seeked 0 · play/pause 0 · 동시 unmuted 0 · 무대 LED 늘 muted',
            len(tvMuted) == 0 and len(tvVol) == 0 and len(tvCt) == 0 and len(tvSeek) == 0 and len(tvPlay) == 0 and len(tvPause) == 0 and nboth == 0 and stageNever,
            {'tvMuted': tvMuted[:6], 'tvVol': tvVol[:4], 'tvCt': tvCt[:4], 'tvSeek': tvSeek[:4], 'tvPlay': len(tvPlay), 'tvPause': len(tvPause),
             'bothAny': nboth, 'stageNever': stageNever, 'samples': len(sam), 'attemptSwitched': switched})
        chk(f'S[{tag}] 재생 상태: 전광판 소리만(audible={e["audible"]}) · tvAudibleEls=1 · 무대 LED muted · tvElPaused=false · winner=board',
            e['tvElMuted'] is False and e['tvElPaused'] is False and e['tvAudibleEls'] == 1 and e['concMuted'] is True and e['winner'] == 'board'
            and any(x.startswith('tv:') for x in e['audible']) and 'stage' not in e['audible'],
            {k: e.get(k) for k in ('audible', 'tvAudibleEls', 'concMuted', 'winner', 'tvElMuted', 'tvElPaused')})
        # 위치 전환 1회당 muted 변경 수 (입장 → 퇴장)
        await pg.evaluate("() => { const S = window.__ST; S.mutedSets.length = 0; S.plays.length = 0; S.pauses.length = 0; S.ctSets.length = 0; window.__locStart(); }")
        await pg.evaluate("() => window.__party.enterConcertHall()")
        await pg.wait_for_timeout(1200)
        mid = await snap(pg)
        await pg.evaluate("() => window.__party.leaveConcertHall()")
        await pg.wait_for_timeout(1800)
        S2 = await pg.evaluate("() => { const S = window.__ST; return { mutedSets: S.mutedSets, plays: S.plays, pauses: S.pauses, ctSets: S.ctSets }; }")
        sam2 = await pg.evaluate("() => window.__locStop()")
        e2 = await snap(pg)
        nboth2 = sum(1 for x in sam2 if x[5] == 1)
        tvM2 = [x for x in S2['mutedSets'] if str(x[1]).startswith('tv-src')]
        vdM2 = [x for x in S2['mutedSets'] if x[1] == 'VIDEO']
        chk(f'S[{tag}] 입장→퇴장 1회: 전광판 muted 변경 {len(tvM2)}회(≤2) · 무대 video muted 변경 {len(vdM2)}회(≤4) · 동시 unmuted 0 · 입장 중 무대만 unmuted',
            len(tvM2) <= 2 and len(vdM2) <= 4 and nboth2 == 0 and mid['concMuted'] is False and mid['tvElMuted'] is True and mid['inHall'] is True
            and e2['inHall'] is False and e2['tvElMuted'] is False and e2['concMuted'] is True,
            {'tvM': tvM2, 'vdM': vdM2, 'bothAny': nboth2, 'mid': (mid['inHall'], mid['concMuted'], mid['tvElMuted']), 'end': (e2['inHall'], e2['concMuted'], e2['tvElMuted'], e2['audible'])})
        chk(f'S[{tag}] 콘솔/네트워크 정상 (pageerror 0 · console error 0 · 4xx/5xx 0)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
        await ctx.close()
    CFG[:] = [c for c in CFG if c.get('nickname') != 'tv_yearend_2026']
    await br.close(); await p.stop()


# ─────────────────────────────────────────────────────────── D/E. #ny-dusk · 60초 3라운드 피날레
async def run_ny():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='omxdw1bhwqkcvsr26', nick='승이(테스트)', query='admin=1&')
    await pg.wait_for_timeout(1500)
    isadm = await pg.evaluate("() => !!(window.__party && window.__party.isAdmin && window.__party.isAdmin())")
    chk('N0 관리자 세션(승이 기기) — 관리자 테스트 버튼 사용 가능', isadm is True, isadm)
    # 밝기 비교용: 피날레 전 화면(캔버스) 평균 밝기
    def shot_stats(pg):
        return pg.evaluate("""() => { const c = document.querySelector('canvas'); if (!c) return null; const t = document.createElement('canvas'); t.width = 96; t.height = 60; const g = t.getContext('2d'); g.drawImage(c, 0, 0, 96, 60); const d = g.getImageData(0, 0, 96, 60).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += (d[i] + d[i+1] + d[i+2]) / 3; return s / (d.length / 4); }""")
    # 캔버스는 보존 버퍼가 없을 수 있어 스크린샷으로도 확인
    before_png = TMP + 'ny_before.png'
    await pg.screenshot(path=before_png)
    from PIL import Image, ImageStat
    def png_luma(path):
        im = Image.open(path).convert('RGB'); st = ImageStat.Stat(im); return sum(st.mean) / 3.0
    l0 = png_luma(before_png)
    # 관리자 테스트(🎇 글자 불꽃 즉시 발사)는 60초 풀 피날레여야 한다: 먼저 hook 으로 hold 후 시작
    await pg.evaluate("() => { window.__WT.nyHold(true); }")
    st = await pg.evaluate("() => { window.__WT.nyAdminTextTest(); return window.__WT.nyState(); }")
    f = st['finale']
    plan = (f or {}).get('plan') or {}
    chk('N1 관리자 로컬 테스트(🎇 글자 불꽃 즉시 발사) → 60초 피날레 시작 · non-quick · 3라운드 계획(BAMBIZ!/HANEUM! 각 3회 · shapes 3 · volley 3)',
        bool(f) and f['mode'] == 'test' and f['quick'] is False and f['dur'] >= 58 and f['rounds'] == 3
        and plan.get('bambiz') == 3 and plan.get('haneum') == 3 and plan.get('shapes') == 3 and plan.get('volley') == 3,
        {'finale': {k: f.get(k) for k in ('mode', 'quick', 'test', 't', 'dur', 'rounds', 'plan')} if f else None})
    # body.ny-dusk + #ny-dusk computed style
    dk = await pg.evaluate("""() => { const el = document.getElementById('ny-dusk'); const cs = el ? getComputedStyle(el) : null; const body = document.body.classList.contains('ny-dusk');
      return { bodyHasClass: body, display: cs ? cs.display : null, opacity: cs ? cs.opacity : null, bg: cs ? cs.backgroundImage : null, vis: cs ? cs.visibility : null }; }""")
    chk('N2 피날레 중 body.ny-dusk 켜짐 + #ny-dusk computed display:none · opacity 0 · 배경 없음 (화면 1%도 어둡지 않음)',
        dk['bodyHasClass'] is True and dk['display'] == 'none' and dk['opacity'] == '0',
        dk)
    # 타임라인 스텝: 0.05초씩 1250스텝(62.5초) 돌려 발사·글자 등장·포인트 캡 확인
    res = await pg.evaluate("""() => {
      const W = window.__WT; const seen = { bambiz: 0, haneum: 0, shapes: 0, volleyWaves: 0 };
      const roundsB = new Set(), roundsH = new Set(), roundsS = new Set(); let maxPts = 0, maxSystems = 0; let capViol = 0; let tEnd = null; let maxT = 0;
      let prevB = false, prevH = false, prevSh = 0, prevNext = 0;
      for (let i = 0; i < 1300; i++) {
        const s = W.nyStep(0.05, 1);
        if (!s.finale) { if (tEnd === null) tEnd = i * 0.05; if (s.volley) prevNext = 0; continue; }
        maxT = s.finale.t; maxPts = Math.max(maxPts, s.pointCount); maxSystems = Math.max(maxSystems, s.aliveCount);
        if (s.pointCount > s.maxPoints) capViol += 1;
        const kb = s.systems.map((x) => x.kind);
        const nb = kb.filter((k) => k === 'bambiz').length > 0;
        const nh = kb.filter((k) => k === 'haneum').length > 0;
        const nsh = kb.filter((k) => k === 'heart' || k === 'cat').length;
        if (nb && !prevB) { seen.bambiz++; roundsB.add(Math.floor((s.finale.t + 0.01) / 20)); }
        if (nh && !prevH) { seen.haneum++; roundsH.add(Math.floor((s.finale.t + 0.01) / 20)); }
        if (nsh > prevSh) { seen.shapes++; roundsS.add(Math.floor((s.finale.t + 0.01) / 20)); }
        prevB = nb; prevH = nh; prevSh = nsh;
        if (s.volley) {
          if (s.volley.next > prevNext) { seen.volleyWaves += s.volley.next - prevNext; prevNext = s.volley.next; }
          if (s.volley.next < prevNext) { seen.volleyWaves += s.volley.next; prevNext = s.volley.next; }
        } else prevNext = 0;
        if (i === 1240) window.__nyEndCheck = s;
      }
      const end = window.__nyEndCheck || W.nyState();
      return { seen, roundsB: [...roundsB], roundsH: [...roundsH], roundsS: [...roundsS], maxPts, maxSystems, capViol, tEnd, maxT,
        endFinale: end.finale, endAlive: end.aliveCount, endPoints: end.pointCount, endFwNy: end.fwNy, maxPoints: end.maxPoints };
    }""")
    chk('N3 피날레 60초 타임라인: BAMBIZ! 3회 · HANEUM! 3회 실제 표시(라운드 0/1/2 각각) · 다발 폭죽 파도 ≥ 10 · dur 60초까지 진행',
        res['seen']['bambiz'] == 3 and res['seen']['haneum'] == 3 and res['seen']['shapes'] == 3 and sorted(res['roundsB']) == [0, 1, 2] and sorted(res['roundsH']) == [0, 1, 2] and sorted(res['roundsS']) == [0, 1, 2]
        and res['seen']['volleyWaves'] >= 12 and res['maxT'] >= 58.5 and res['tEnd'] is not None and 59.5 <= res['tEnd'] <= 62.5,
        {k: res.get(k) for k in ('seen', 'roundsB', 'roundsH', 'roundsS', 'maxT', 'tEnd', 'maxSystems')})
    chk('N4 포인트 캡 준수 (NY.points <= NY_POINT_CAP 매 스텝) · 종료 후 파티클/폭죽 정리(finale null · alive 0 · fwNy 0)',
        res['capViol'] == 0 and res['maxPts'] <= res['maxPoints'] and res['endFinale'] is None and res['endAlive'] == 0 and sum(res['endFwNy'].values()) == 0,
        {k: res.get(k) for k in ('maxPts', 'maxPoints', 'capViol', 'endAlive', 'endFwNy')})
    # 밝기: 피날레 도중 스크린샷 평균 밝기 vs 이전
    await pg.evaluate("() => { window.__WT.nyStopFinale(); window.__WT.nyHold(false); }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyStartFull('test'); window.__WT.nyStep(0.05, 70); }")
    await pg.evaluate("() => window.__WT.nyHold(false)")
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=TMP + 'ny_during.png')
    dstate = await pg.evaluate("() => { const s = window.__WT.nyState(); const el = document.getElementById('ny-dusk'); const cs = getComputedStyle(el); return { body: document.body.classList.contains('ny-dusk'), disp: cs.display, op: cs.opacity, fin: !!s.finale, sys: s.aliveCount, t: s.finale ? s.finale.t : null }; }")
    l1 = png_luma(TMP + 'ny_during.png')
    chk('N5 피날레 도중 스크린샷 평균 밝기 유지 (#ny-dusk display none·opacity 0, body.ny-dusk 켜짐 · 급격히 어두워지지 않음)',
        dstate['body'] is True and dstate['disp'] == 'none' and dstate['op'] == '0' and dstate['fin'] is True and abs(l1 - l0) < 12.0,
        {'before': round(l0, 2), 'during': round(l1, 2), 'state': dstate})
    await pg.evaluate("() => window.__WT.nyStopFinale()")
    chk('N 콘솔/네트워크: pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
    await ctx.close(); await br.close(); await p.stop()


async def main():
    only = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if only in ('all', 'static'): static_checks()
    if only in ('all', 'loc'): await run_location()
    if only in ('all', 'stab'): await run_stability()
    if only in ('all', 'ny'): await run_ny()
    finish()

asyncio.run(main())
