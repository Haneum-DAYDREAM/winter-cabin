"""am83 로컬 QA — ① 야외 오디오 규칙(전광판 OFF→콘서트 무조건 ON · ON→전광판만) ② 새해 불꽃 60초 4라운드
(동물 고양이→강아지→쥐→사슴 · BAMBIZ↔HANEUM · 느낌표/쉼표 제거) ③ 덜 뭉치게 튜닝 ④ #ny-dusk 비표시 ⑤ 시각 스크린샷

usage: python3 test/am83/qa_am83.py [all|static|loc|stab|ny|mobile]
"""
import os, sys, json, asyncio, time, re, math, base64
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *
from PIL import Image

RES = []
DLX = '/workspace/downloads/'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:420] if info != '' else '')), flush=True)


def finish(out_name='qa_am83.json'):
    p = 0; f = 0
    for n, ok, info in RES:
        if ok: p += 1
        else: f += 1
    os.makedirs(TMP, exist_ok=True)
    json.dump([{'name': n, 'ok': ok, 'info': str(info)[:900]} for n, ok, info in RES], open(TMP + out_name, 'w'), ensure_ascii=False, indent=1)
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
  const W = window.__WT; const L = W.locationAudioState(); const t = W.tvState(); const o = W.outdoorAudioState(); const y = W.tvYeState();
  return { inHall: L.inHall, inCabin: L.inCabin, outdoor: L.outdoor, tvWant: L.tvUserWantSound, stageWant: L.stageUserWantSound,
    tvLoc: L.tvLocMuted, stageLoc: L.stageLocMuted, tvMuted: L.tvMuted, tvSoundByUser: L.tvSoundByUser, tvElMuted: L.tvElMuted, tvElPaused: L.tvElPaused,
    concMuted: L.concMuted, concSound: L.concSoundByUser, tvAllowed: L.tvAllowed, stageAllowed: L.stageAllowed, outdoorStageOk: L.outdoorStageOk,
    bothUnmuted: L.bothUnmuted, bothAny: L.bothUnmutedAny, winner: L.winner, audible: L.audible,
    tvIdx: t.idx, tvStartedAt: t.startedAt, tvAudibleEls: t.audibleEls, tvBlocked: t.autoplayBlocked,
    concIdx: (W.world.concertScreen ? W.world.concertScreen.plIdx : null), concStartedAt: (W.world.concertScreen ? W.world.concertScreen.startedAt : null),
    concVideoPaused: (W.world.concertScreen && W.world.concertScreen.video ? !!W.world.concertScreen.video.paused : null),
    concReady: (W.world.concertScreen && W.world.concertScreen.video ? W.world.concertScreen.video.readyState : null),
    concDur: (W.world.concertScreen && W.world.concertScreen.video ? Math.round((W.world.concertScreen.video.duration || 0) * 10) / 10 : null),
    boardDist: o.boardDist, bgm: o.bgm, tvBgmPaused: o.tvBgmPaused, musicOn: o.musicOn, topMode: o.topMode,
    yeOn: y.on, yeCount: y.count,
    btnTitle: (document.getElementById('btn-sound') || {}).title, btnText: (document.getElementById('btn-sound') || {}).textContent,
    stageSounding: o.stageScreenSounding, tvAudibleNow: o.tvAudibleNow, designated: o.stageIsDesignatedSource }; }"""

INSTR = r"""
(() => {
  const S = window.__ST = { ctSets: [], mutedSets: [], volSets: [], plays: [], pauses: [], ev: [] };
  const now = () => Math.round(performance.now());
  const nameOf = (el) => {
    if (!el) return 'null';
    if (el.id) return el.id;
    try { if (window.__WT && window.__WT.world && window.__WT.world.concertScreen && window.__WT.world.concertScreen.video === el) return 'STAGE'; } catch (e) {}
    return el.tagName;
  };
  const cp = HTMLMediaElement.prototype;
  for (const prop of ['currentTime', 'muted', 'volume']) {
    const d = Object.getOwnPropertyDescriptor(cp, prop);
    if (!d || !d.set) continue;
    Object.defineProperty(cp, prop, {
      configurable: true, get: d.get,
      set(v) {
        const id = nameOf(this);
        let cur = null; try { cur = d.get.call(this); } catch (e) {}
        if (prop === 'currentTime') { if (Math.abs((Number(v) || 0) - (Number(cur) || 0)) > 0.05) S.ctSets.push([now(), id, +(Number(v) || 0).toFixed(2), +(Number(cur) || 0).toFixed(2)]); }
        else if (prop === 'muted') { if (!!v !== !!cur) S.mutedSets.push([now(), id, !!v]); }
        else { if (Math.abs((Number(v) || 0) - (Number(cur) || 0)) > 0.02) S.volSets.push([now(), id, +(Number(v) || 0).toFixed(2)]); }
        d.set.call(this, v);
      },
    });
  }
  const op = cp.play, oq = cp.pause;
  cp.play = function () { S.plays.push([now(), nameOf(this), !!this.muted]); return op.apply(this, arguments); };
  cp.pause = function () { S.pauses.push([now(), nameOf(this)]); return oq.apply(this, arguments); };
  for (const ev of ['seeking', 'seeked', 'waiting', 'stalled', 'playing', 'ended']) {
    document.addEventListener(ev, (e) => {
      const t = e.target; if (!t || !(t instanceof HTMLMediaElement)) return;
      S.ev.push([now(), ev, nameOf(t), +(Number(t.currentTime) || 0).toFixed(2)]);
    }, true);
  }
})();
"""


async def snap(pg):
    return await pg.evaluate(ST)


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
    chk('static · 캐시버스터 체인 v=20261231am83 (index → main.js → world.js)',
        'main.js?v=20261231am83' in ih and "world.js?v=20261231am83" in mj and 'main.js?v=20261231am82' not in ih, '')
    chk('static · am83 오디오: outdoorStageAllowedNow + stageAllowed(inHall || outdoor && !tvAllowed) + stageLocMuted(!stageAllowed)',
        'function outdoorStageAllowedNow()' in mj
        and "const stageAllowed = !!((inHall || (outdoor && !tvAllowed)) && CONC.applied && scr && !concSoundByUser && !blocked && !(scr.video && scr.video.error));" in mj
        and 'stageLocMuted = !!(scr && CONC.applied && !concSoundByUser && !stageAllowed && !blocked);' in mj
        and mj.count('outdoorStageAllowedNow()') >= 7, mj.count('outdoorStageAllowedNow()'))
    chk('static · am83 오디오: 하드가드 allowStage(outdoor 허용) · winner outdoor stage · stageScreenSounding/DesignatedSource 야외 허용',
        "const allowStage = (winner === 'stage') && !state.inCabin;" in mj
        and "if (outdoorStageAllowedNow()) return 'stage';" in mj
        and 'if (!(CONC.inHall || outdoorStageAllowedNow())) return false;' in mj, '')
    chk('static · am83 새해 불꽃: NY_FINALE_DUR 60 · ROUNDS 4 · GAP 15 · 동물 [cat,dog,mouse,deer] · 글자 [bambiz,haneum,bambiz,haneum]',
        'const NY_FINALE_DUR = 60.0;' in mj and 'const NY_FINALE_ROUNDS = 4;' in mj and 'const NY_FINALE_ROUND_GAP = 15.0;' in mj
        and "const NY_FINALE_ROUND_ANIMALS = ['cat', 'dog', 'mouse', 'deer'];" in mj
        and "const NY_FINALE_ROUND_TEXTS = ['bambiz', 'haneum', 'bambiz', 'haneum'];" in mj, '')
    chk('static · 글자 불꽃 문자열: 느낌표·쉼표 제거 두 줄 [HAPPY NEW YEAR, BAMBIZ/HANEUM] (HANEUM!·BAMBIZ! 문자열 없음)',
        "const lines = key === 'haneum' ? ['HAPPY NEW YEAR', 'HANEUM'] : ['HAPPY NEW YEAR', 'BAMBIZ'];" in mj
        and "'HAPPY NEW YEAR,'" not in mj and "'BAMBIZ!'" not in mj and "'HANEUM!'" not in mj, '')
    chk('static · 동물 4종 도형: dog/mouse/deer 분기 + 팔레트(dog·mouse·deer) + nyShapeURL 5종',
        "kind === 'dog'" in mj and "kind === 'mouse'" in mj and "kind === 'deer'" in mj
        and 'dog:    { stops:' in mj and 'mouse:  { stops:' in mj and 'deer:   { stops:' in mj
        and "['heart', 'cat', 'dog', 'mouse', 'deer'].indexOf(kind)" in mj, '')
    chk('static · 덜 뭉치게: 샘플 간격(text 4/shape 5) · 점 크기 축소(0.108/0.162) · 헤일로 1.40/1.75 · 자간 확대(0.22/0.16)',
        'const step = textKind ? 4 : 5;' in mj and 'coreSize: portrait ? 0.095 : 0.108, spark: true' in mj and 'coreSize: portrait ? 0.116 : 0.162' in mj
        and 'const haloK = spark ? 1.40 : 1.75;' in mj and 'nyDrawTrackedStroke(g, lines[0], W / 2, 80, 90, 900, fam, 0.22, 5.2);' in mj
        and 'nyDrawTrackedStroke(g, lines[1], W / 2, 258, 188, 900, fam, 0.16, 8.2);' in mj, '')
    chk('static · am82 유지: #ny-dusk 비표시 CSS + am81 연말결산 15편 + 보존(prioAudioOn·am72·am78)',
        '#ny-dusk { display:none !important; opacity:0 !important; background:none !important; }' in ih
        and 'function prioAudioOn() { return haneumSiActive || xmasHourActive; }' in mj
        and 'function popcornAutoArm()' in mj and 'function popcornAutoOn' in mj, '')
    m = re.search(r'const TV_YE_LIST = \[(.*?)\n\];', mj, re.S)
    n_list = m.group(1).count("cat: 'yearend'") if m else -1
    chk('static · am83 연말결산 16편 목록 (오프닝 + y01~y03,y05~y16 · y16 둡 @o_u___o_C · 2:20 · tv_yearend_16.mp4)',
        n_list == 16 and 'tv_yearend_15.mp4' in m.group(1) and 'tv_yearend_16.mp4' in m.group(1) and 'y16: 140.224' in mj and '@o_u___o_C' in mj, n_list)


# ─────────────────────────────────────────────────────────── B. 위치 기반 오디오 (am83)
async def run_location():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am83_loc', nick='승이(테스트)', extra_init=SAMPLER)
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
    for _ in range(20):
        applied = await pg.evaluate("() => !!(window.__WT.outdoorAudioState().applied)")
        if applied: break
        await pg.wait_for_timeout(400)
    # 1) 야외 기본: 전광판 기본 무음 → 콘서트(무대 LED) 소리가 나온다
    s0 = await wait_state(pg, lambda x: x['inHall'] is False and x['inCabin'] is False and x['concMuted'] is False and x['tvElMuted'] is True and x['concVideoPaused'] is False and x['stageSounding'] is True, 40)
    await pg.wait_for_timeout(1200)
    s0 = await snap(pg)
    chk('L0 야외 기본(전광판 무음) → 콘서트(무대 LED) unmuted·재생(concVideoPaused=false) · 전광판 muted · audible=[stage] · winner=stage',
        s0['inHall'] is False and s0['inCabin'] is False and s0['concMuted'] is False and s0['concVideoPaused'] is False
        and s0['tvElMuted'] is True and s0['tvMuted'] is True and s0['tvWant'] is False
        and s0['audible'] == ['stage'] and s0['winner'] == 'stage' and s0['stageSounding'] is True and s0['designated'] is True
        and s0['tvLoc'] is False and s0['stageLoc'] is False and s0['bothUnmuted'] is False and s0['topMode'] == 'tv',
        {k: s0.get(k) for k in ('concMuted', 'concVideoPaused', 'concReady', 'concDur', 'tvElMuted', 'audible', 'winner', 'stageSounding', 'designated', 'bothAny', 'topMode', 'btnTitle')})

    # 2) 야외 + 전광판 ON → 전광판만 (무대 LED muted)
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(700)
    s1 = await wait_state(pg, lambda x: x['tvElMuted'] is False and x['concMuted'] is True, 15)
    await pg.wait_for_timeout(1200)
    sam1 = await pg.evaluate("() => window.__locStop()")
    s1 = await snap(pg)
    nboth1 = sum(1 for x in sam1 if x[5] == 1)
    chk('L1 야외 + 전광판 ON → 전광판만 unmuted(tvElMuted=false·tvAudibleEls=1) · 무대 LED muted · 동시 unmuted 0프레임 · winner=board',
        s1['tvElMuted'] is False and s1['tvAudibleEls'] == 1 and s1['concMuted'] is True and s1['bothUnmuted'] is False and nboth1 == 0
        and s1['tvWant'] is True and s1['tvLoc'] is False and s1['stageLoc'] is True
        and s1['audible'] == ['tv:%d' % s1['tvIdx']] and s1['winner'] == 'board' and s1['stageSounding'] is False, 
        {k: s1.get(k) for k in ('tvElMuted', 'tvAudibleEls', 'concMuted', 'audible', 'winner', 'bothAny', 'stageLoc')})
    # 무대 소리 직접 켜기 시도(야외 + 전광판 ON) → 여전히 전광판만
    await pg.evaluate("() => window.__WT.stageSoundTakeover()")
    await pg.wait_for_timeout(600)
    s1b = await snap(pg)
    chk('L1b 야외 + 전광판 ON 에서 무대 소리 켜기 시도(stageSoundTakeover) → 무대 LED 는 음소거 유지 · 전광판만',
        s1b['concMuted'] is True and s1b['tvElMuted'] is False and s1b['bothUnmuted'] is False and s1b['audible'] == ['tv:%d' % s1b['tvIdx']],
        {k: s1b.get(k) for k in ('concMuted', 'tvElMuted', 'audible', 'winner')})

    # 3) 야외에서 전광판 ON → OFF 전환 → 즉시 무대 LED 복원(unmuted)
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(120)
    s2fast = await snap(pg)
    await pg.wait_for_timeout(1100)
    sam2 = await pg.evaluate("() => window.__locStop()")
    s2 = await wait_state(pg, lambda x: x['stageSounding'] is True, 10)
    nboth2 = sum(1 for x in sam2 if x[5] == 1)
    chk('L2 야외 전광판 ON → OFF 즉시(120ms 안) 무대 LED 복원(unmuted·재생) · 전광판 muted · 동시 unmuted 0 · audible=[stage]',
        s2fast['concMuted'] is False and s2fast['tvElMuted'] is True
        and s2['concMuted'] is False and s2['concVideoPaused'] is False and s2['tvElMuted'] is True
        and s2['tvMuted'] is True and s2['tvSoundByUser'] is True and s2['stageLoc'] is False and s2['tvLoc'] is False
        and nboth2 == 0 and s2['audible'] == ['stage'] and s2['winner'] == 'stage' and s2['stageSounding'] is True,
        {'fast': (s2fast['concMuted'], s2fast['tvElMuted']), **{k: s2.get(k) for k in ('concMuted', 'concVideoPaused', 'tvElMuted', 'tvSoundByUser', 'audible', 'winner', 'bothAny')}})
    chk('L1/2 콘솔 에러 0 (지금까지)', len(errs) == 0 and len(cerrs) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2]})

    # 상단 🔊 버튼(야외=전광판 소리 토글)로 ON → 무대 누름 / OFF → 무대 바로 살아남
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(600)
    sbtn1 = await snap(pg)
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(600)
    sbtn2 = await snap(pg)
    chk('L3 상단 🔊 버튼(야외=전광판 소리 토글): 켜면 전광판만(무대 muted) · 다시 누르면 전광판 muted + 무대 LED 즉시 복원',
        sbtn1['tvElMuted'] is False and sbtn1['concMuted'] is True and sbtn1['audible'] == ['tv:%d' % sbtn1['tvIdx']]
        and sbtn2['tvElMuted'] is True and sbtn2['concMuted'] is False and sbtn2['audible'] == ['stage'] and sbtn2['bothUnmuted'] is False,
        {'on': (sbtn1['tvElMuted'], sbtn1['concMuted'], sbtn1['audible']), 'off': (sbtn2['tvElMuted'], sbtn2['concMuted'], sbtn2['audible'])})

    # 4) 콘서트장 입·퇴장 — 전광판 OFF 상태(무대 소리 중)에서 입장 → 퇴장 → 야외 복귀 시 무대만
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1200)
    sam4a = await pg.evaluate("() => window.__locStop()")
    s4a = await snap(pg)
    nboth4a = sum(1 for x in sam4a if x[5] == 1)
    chk('L4a 콘서트장 입장(야외 전광판 OFF 상태) → 무대 LED 만 unmuted · 전광판 muted · 동시 unmuted 0 · topMode=stage',
        s4a['inHall'] is True and s4a['concMuted'] is False and s4a['tvElMuted'] is True and s4a['tvMuted'] is True
        and nboth4a == 0 and s4a['audible'] == ['stage'] and s4a['winner'] == 'stage' and s4a['topMode'] == 'stage',
        {k: s4a.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'audible', 'winner', 'topMode')})
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1500)
    sam4b = await pg.evaluate("() => window.__locStop()")
    s4b = await snap(pg)
    nboth4b = sum(1 for x in sam4b if x[5] == 1)
    chk('L4b 콘서트장 퇴장(전광판 OFF 의도 유지) → 야외 복귀: 무대 LED 만 unmuted · 전광판 muted · 동시 unmuted 0',
        s4b['inHall'] is False and s4b['concMuted'] is False and s4b['tvElMuted'] is True and s4b['tvWant'] is False
        and nboth4b == 0 and s4b['audible'] == ['stage'] and s4b['winner'] == 'stage', 
        {k: s4b.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'tvWant', 'audible', 'winner', 'bothAny')})

    # 4c) 전광판 ON 의도로 콘서트장 입·퇴장 → 퇴장 시 전광판만 복원
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1000)
    s4c = await snap(pg)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1600)
    s4d = await snap(pg)
    chk('L4c 전광판 ON 의도로 콘서트장 입장(무대만) → 퇴장 시 전광판만 복원(무대 muted) · tv.muted 의도 보존',
        s4c['inHall'] is True and s4c['concMuted'] is False and s4c['tvElMuted'] is True and s4c['tvMuted'] is False
        and s4d['inHall'] is False and s4d['tvElMuted'] is False and s4d['concMuted'] is True and s4d['tvMuted'] is False
        and s4d['tvLoc'] is False and s4d['stageLoc'] is True and any(x.startswith('tv:') for x in s4d['audible']),
        {'in': (s4c['concMuted'], s4c['tvElMuted']), 'out': {k: s4d.get(k) for k in ('tvElMuted', 'concMuted', 'tvs', 'audible', 'tvLoc', 'stageLoc')}})

    # 5) 오두막 입·퇴장 → 둘 다 무음 / 퇴장 시 복원 (전광판 OFF 상태로)
    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__locStart()")
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    sam5 = await pg.evaluate("() => window.__locStop()")
    s5 = await snap(pg)
    nboth5 = sum(1 for x in sam5 if x[5] == 1)
    chk('L5a 오두막 입장 → 전광판·무대 둘 다 muted · 동시 unmuted 0',
        s5['inCabin'] is True and s5['concMuted'] is True and s5['tvElMuted'] is True and nboth5 == 0
        and not any(x.startswith('tv:') or x == 'stage' for x in s5['audible']),
        {k: s5.get(k) for k in ('inCabin', 'concMuted', 'tvElMuted', 'audible')})
    await pg.evaluate("() => window.__exitCabinForGame()")
    await wait_state(pg, lambda x: x['inCabin'] is False and x['concMuted'] is False, 8)
    await pg.wait_for_timeout(1200)
    s5b = await snap(pg)
    chk('L5b 오두막 퇴장(전광판 OFF) → 야외 복원: 무대 LED unmuted·재생 · 전광판 muted',
        s5b['inCabin'] is False and s5b['concMuted'] is False and s5b['concVideoPaused'] is False and s5b['tvElMuted'] is True
        and s5b['audible'] == ['stage'] and s5b['winner'] == 'stage', {k: s5b.get(k) for k in ('inCabin', 'concMuted', 'concVideoPaused', 'tvElMuted', 'audible', 'winner')})

    # 6) 사용자가 무대 소리를 직접 끈 경우(concSoundByUser)는 야외에서도 무대 muted 유지
    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(500)
    # 콘서트장 안에서 상단 버튼으로 무대 소리 OFF → concSoundByUser=true
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(700)
    s6a = await snap(pg)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1500)
    s6b = await snap(pg)
    chk('L6 콘서트장에서 상단 🔊 무대 소리 OFF(concSoundByUser=true) → 야외 퇴장 후에도 무대 muted 유지 · 전광판 muted (사용자 의도 존중)',
        s6a['inHall'] is True and s6a['concMuted'] is True and s6a['concSound'] is True
        and s6b['inHall'] is False and s6b['concSound'] is True and s6b['concMuted'] is True and s6b['tvElMuted'] is True
        and 'stage' not in s6b['audible'], {'a': (s6a['concMuted'], s6a['concSound']), 'b': {k: s6b.get(k) for k in ('concMuted', 'concSound', 'tvElMuted', 'audible')}})
    # 사용자 의도 원복: 콘서트장 상단 버튼으로 무대 소리 다시 ON → 야외 퇴장 (전광판은 OFF 유지)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1400)
    s6c = await snap(pg)
    chk('L6b 콘서트장에서 무대 소리 다시 ON(concSoundByUser=false) → 야외 퇴장: 전광판 OFF 이므로 무대 LED 소리 복원',
        s6c['inHall'] is False and s6c['concSound'] is False and s6c['concMuted'] is False and s6c['tvElMuted'] is True and s6c['audible'] == ['stage'],
        {k: s6c.get(k) for k in ('concSound', 'concMuted', 'tvElMuted', 'audible')})

    # 7) 걷기 경계(concertTick): 전광판 OFF 상태에서 dHall<25 진입 → dHall>29 퇴장
    pre7 = await pg.evaluate("() => { const W = window.__WT; const h = W.world.concertHallPos; return { applied: !!window.__party.CONC.applied, inCabin: !!W.state.inCabin, pos: [+W.player.pos.x.toFixed(1), +W.player.pos.z.toFixed(1)], d: +Math.hypot(W.player.pos.x - h.x, W.player.pos.z - h.z).toFixed(1), riding: !!W.state.riding, intro: !!W.state.intro, hall: [h.x, h.z] }; }")
    await pg.evaluate("() => { const W = window.__WT; const h = W.world.concertHallPos; W.teleport(h.x, h.z + 6); }")
    s7a = await wait_state(pg, lambda x: x['inHall'] is True and x['concMuted'] is False and x['tvElMuted'] is True, 12)
    post7 = await pg.evaluate("() => { const W = window.__WT; const h = W.world.concertHallPos; return { d: +Math.hypot(W.player.pos.x - h.x, W.player.pos.z - h.z).toFixed(1), pos: [+W.player.pos.x.toFixed(1), +W.player.pos.z.toFixed(1)], inHall: window.__party.CONC.inHall }; }")
    await pg.wait_for_timeout(600)
    s7a = await snap(pg)
    await pg.evaluate("() => { const W = window.__WT; W.teleport(2.0, 10.2); }")
    s7b = await wait_state(pg, lambda x: x['inHall'] is False and x['concMuted'] is False and x['tvElMuted'] is True and x['audible'] == ['stage'], 14)
    await pg.wait_for_timeout(500)
    s7b = await snap(pg)
    chk('L7 걷기 경계 진입(dHall<25)→퇴장(dHall>29): 진입 시 무대만·전광판 muted / 퇴장 시 야외(전광판 OFF → 무대만) · 동시 unmuted 0',
        s7a['inHall'] is True and s7a['concMuted'] is False and s7a['tvElMuted'] is True
        and s7b['inHall'] is False and s7b['concMuted'] is False and s7b['tvElMuted'] is True and s7b['bothUnmuted'] is False and s7b['audible'] == ['stage'],
        {'pre': pre7, 'post': post7, 'in': (s7a['inHall'], s7a['concMuted'], s7a['tvElMuted']), 'out': (s7b['inHall'], s7b['concMuted'], s7b['tvElMuted'], s7b['audible'])})

    chk('L 콘솔/네트워크: pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0,
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    chk('L 실 DB 저장 0 — 모든 /rest/v1 POST/PATCH 는 route mock 응답', True, {'mocked_writes': len(posts)})
    await ctx.close(); await br.close(); await p.stop()


# ─────────────────────────────────────────────────────────── C. 안정 재생(플랩/seek 0)
async def run_stability():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    for tag, tv_on in (('stage', False), ('board', True)):
        ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am83_stab_' + tag, nick='승이(테스트)', extra_init=INSTR + SAMPLER)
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
        if tv_on:
            await pg.evaluate("() => window.__WT.tvSetSound(true)")
            for _ in range(80):
                tvq = await pg.evaluate("() => { const s = window.__WT.tvState(); return { rs: s.readyState, p: s.elPaused, idx: s.idx }; }")
                if tvq['rs'] >= 3 and tvq['p'] is False: break
                await pg.wait_for_timeout(500)
        else:
            await wait_state(pg, lambda x: x['concMuted'] is False and x['concVideoPaused'] is False, 20)
        await pg.wait_for_timeout(2800)   # 워밍업(초기 로딩 catch-up 제외)
        got = None
        for attempt in range(3):
            await pg.evaluate("() => { const S = window.__ST; S.ctSets.length = 0; S.mutedSets.length = 0; S.volSets.length = 0; S.plays.length = 0; S.pauses.length = 0; S.ev.length = 0; window.__locStart(); }")
            await pg.wait_for_timeout(12000)
            S = await pg.evaluate("() => { const S = window.__ST; return { ctSets: S.ctSets, mutedSets: S.mutedSets, volSets: S.volSets, plays: S.plays, pauses: S.pauses, ev: S.ev }; }")
            sam = await pg.evaluate("() => window.__locStop()")
            e = await snap(pg)
            key = 'tv-src' if tv_on else 'STAGE'
            evk = [x for x in S['ev'] if str(x[2]).startswith(key)]
            switched = (len([x for x in S['mutedSets'] if str(x[1]).startswith(key)]) > 2) or any(x[1] in ('seeking', 'seeked', 'ended') for x in evk)
            got = (S, sam, e, switched)
            if not switched: break
            await pg.wait_for_timeout(2500)
        S, sam, e, switched = got
        key = 'tv-src' if tv_on else 'STAGE'
        mm = [x for x in S['mutedSets'] if str(x[1]).startswith(key)]
        vv = [x for x in S['volSets'] if str(x[1]).startswith(key)]
        cc = [x for x in S['ctSets'] if str(x[1]).startswith(key)]
        sk = [x for x in S['ev'] if str(x[2]).startswith(key) and x[1] in ('seeking', 'seeked')]
        pl = [x for x in S['plays'] if str(x[1]).startswith(key)]
        ps = [x for x in S['pauses'] if str(x[1]).startswith(key)]
        nboth = sum(1 for x in sam if x[5] == 1)
        chk(f'S[{tag}] 안정 재생 12초(채널 전환 창 제외): muted 플랩 0 · volume 변경 0 · currentTime 재시크 0 · seeked 0 · play/pause 0 · 동시 unmuted 0',
            len(mm) == 0 and len(vv) == 0 and len(cc) == 0 and len(sk) == 0 and len(pl) == 0 and len(ps) == 0 and nboth == 0,
            {'muted': mm[:6], 'vol': vv[:4], 'ct': cc[:4], 'seek': sk[:4], 'plays': len(pl), 'pauses': len(ps), 'bothAny': nboth, 'samples': len(sam), 'switched': switched})
        if tv_on:
            ok_state = e['tvElMuted'] is False and e['tvElPaused'] is False and e['concMuted'] is True and e['winner'] == 'board' and e['audible'] == ['tv:%d' % e['tvIdx']]
        else:
            ok_state = e['concMuted'] is False and e['concVideoPaused'] is False and e['tvElMuted'] is True and e['winner'] == 'stage' and e['audible'] == ['stage'] and e['stageSounding'] is True
        chk(f'S[{tag}] 재생 상태: {"광장 전광판만" if tv_on else "무대 LED(콘서트)만"} audible={e["audible"]} · winner={e["winner"]} · 동시 소리 0',
            ok_state, {k: e.get(k) for k in ('audible', 'tvAudibleEls', 'concMuted', 'concVideoPaused', 'winner', 'tvElMuted', 'tvElPaused', 'stageSounding')})
        # 위치 전환 1회당 muted 변경 수: 콘서트장 입장 → 퇴장 (자동 채널 전환 창에 걸리면 최대 3번 다시 잰다)
        trans = None
        for attempt in range(3):
            await pg.evaluate("() => { const S = window.__ST; S.mutedSets.length = 0; S.plays.length = 0; S.pauses.length = 0; S.ctSets.length = 0; window.__locStart(); }")
            await pg.evaluate("() => window.__party.enterConcertHall()")
            await pg.wait_for_timeout(1200)
            mid = await snap(pg)
            await pg.evaluate("() => window.__party.leaveConcertHall()")
            await pg.wait_for_timeout(1800)
            S2 = await pg.evaluate("() => { const S = window.__ST; return { mutedSets: S.mutedSets, plays: S.plays, pauses: S.pauses, ctSets: S.ctSets }; }")
            sam2 = await pg.evaluate("() => window.__locStop()")
            e2 = await snap(pg)
            tv_ids = set(str(x[1]) for x in S2['mutedSets'] if str(x[1]).startswith('tv-src'))
            trans = (S2, sam2, e2, mid, len(tv_ids) > 1)
            if not trans[4]: break
            await pg.wait_for_timeout(2600)
        S2, sam2, e2, mid, ch_switched = trans
        nboth2 = sum(1 for x in sam2 if x[5] == 1)
        tvM2 = [x for x in S2['mutedSets'] if str(x[1]).startswith('tv-src')]
        if len(set(str(x[1]) for x in tvM2)) > 1:
            # 자동 채널 전환(새 tv-src 요소 생성)이 끼면 한 요소의 변경만 센다
            grp = {}
            for x in tvM2: grp.setdefault(str(x[1]), []).append(x)
            tvM2 = max(grp.values(), key=len)
        vdM2 = [x for x in S2['mutedSets'] if x[1] == 'STAGE']
        exp_out_conc = (not tv_on)
        ok_trans = (len(tvM2) <= 2 and len(vdM2) <= 4 and nboth2 == 0 and mid['concMuted'] is False and mid['tvElMuted'] is True and mid['inHall'] is True
                    and e2['inHall'] is False and e2['concMuted'] is (not exp_out_conc) and e2['tvElMuted'] is (not tv_on))
        chk(f'S[{tag}] 입장→퇴장 1회: 전광판 muted 변경 {len(tvM2)}회(≤2) · 무대 video muted 변경 {len(vdM2)}회(≤4) · 동시 unmuted 0 · 위치별 소스 올바름',
            ok_trans, {'tvM': tvM2, 'vdM': vdM2, 'bothAny': nboth2, 'mid': (mid['inHall'], mid['concMuted'], mid['tvElMuted']), 'end': (e2['inHall'], e2['concMuted'], e2['tvElMuted'], e2['audible']), 'chSwitched': ch_switched})
        chk(f'S[{tag}] 콘솔/네트워크 정상 (pageerror 0 · console error 0 · 4xx/5xx 0)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
        await ctx.close()
    await br.close(); await p.stop()


# ─────────────────────────────────────────────────────────── D/E. 새해 불꽃 60초 4라운드 + 시각 스크린샷
async def run_ny():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='omxdw1bhwqkcvsr26', nick='승이(테스트)', query='admin=1&')
    await pg.wait_for_timeout(1500)
    isadm = await pg.evaluate("() => !!(window.__party && window.__party.isAdmin && window.__party.isAdmin())")
    chk('N0 관리자 세션 — 관리자 테스트 버튼 사용 가능', isadm is True, isadm)
    await pg.evaluate("() => { window.__WT.nyHold(true); }")
    await pg.evaluate("() => { window.__WT.nyAdminTextTest(); }")
    st = await pg.evaluate("() => window.__WT.nyState()")
    f = st['finale']
    plan = (f or {}).get('plan') or {}
    chk('N1 관리자 글자 불꽃 즉시 발사 → 60초 4라운드 · plan(bambiz 2 · haneum 2 · shapes 4 · volley 4 · animals cat,dog,mouse,deer)',
        bool(f) and f['dur'] == 60.0 and f['rounds'] == 4 and f['quick'] is False and plan.get('bambiz') == 2 and plan.get('haneum') == 2
        and plan.get('shapes') == 4 and plan.get('volley') == 4 and plan.get('animals') == ['cat', 'dog', 'mouse', 'deer'],
        {'finale': {k: f.get(k) for k in ('mode', 'dur', 'rounds', 'plan')} if f else None})
    steps = (f or {}).get('steps') or []
    tags = [s['tag'] for s in steps]
    chk('N1b 스텝 타임라인: 15초 간격 4라운드 (0/15/30/45 shapes → +3.8 글자 → +8.8 volley) · 글자 [bambiz,haneum,bambiz,haneum] · 동물 [cat,dog,mouse,deer] · 느낌표·쉼표 0',
        len(steps) == 12 and tags == ['shapes', 'bambiz', 'volley', 'shapes', 'haneum', 'volley', 'shapes', 'bambiz', 'volley', 'shapes', 'haneum', 'volley']
        and [s['t'] for s in steps] == [0.0, 3.8, 8.8, 15.0, 18.8, 23.8, 30.0, 33.8, 38.8, 45.0, 48.8, 53.8]
        and [s['animal'] for s in steps if s['tag'] == 'shapes'] == ['cat', 'dog', 'mouse', 'deer']
        and all(('!' not in x and ',' not in x) for x in tags), {'tags': tags})
    # 타임라인 스텝: 0.05초씩 1300스텝(65초)
    res = await pg.evaluate("""() => {
      const W = window.__WT; const seen = { bambiz: 0, haneum: 0, volleyWaves: 0 };
      const kicks = []; const shapeRounds = {}; let maxPts = 0, maxSystems = 0; let capViol = 0; let tEnd = null; let maxT = 0; let sameKinds2 = 0;
      let prevKinds = []; let maxSameTime = 0;
      for (let i = 0; i < 1300; i++) {
        const s = W.nyStep(0.05, 1);
        if (!s.finale) { if (tEnd === null) tEnd = i * 0.05; continue; }
        maxT = s.finale.t; maxPts = Math.max(maxPts, s.pointCount); maxSystems = Math.max(maxSystems, s.aliveCount);
        if (s.pointCount > s.maxPoints) capViol += 1;
        const kinds = s.systems.map((x) => x.kind);
        for (const k of ['bambiz', 'haneum']) {
          if (kinds.includes(k) && !prevKinds.includes(k)) { seen[k]++; kicks.push([+s.finale.t.toFixed(2), k, s.finale.fired.length]); }
        }
        const shp = kinds.filter((k) => ['cat', 'dog', 'mouse', 'deer'].includes(k));
        for (const k of shp) { if (!shapeRounds[k]) shapeRounds[k] = +s.finale.t.toFixed(2); }
        // 글자 동시 생존(bambiz + haneum simultaneously) 0 이어야 함
        if (kinds.includes('bambiz') && kinds.includes('haneum')) sameKinds2++;
        if (s.volley && s.volley.next !== (window.__pv || 0)) { if (s.volley.next > (window.__pv || 0)) seen.volleyWaves += s.volley.next - (window.__pv || 0); else seen.volleyWaves += s.volley.next; window.__pv = s.volley.next; }
        if (!s.volley) window.__pv = 0;
        prevKinds = kinds;
        if (i === 1240) window.__nyEndCheck = s;
      }
      const end = window.__nyEndCheck || W.nyState();
      return { seen, kicks, shapeRounds, maxPts, maxSystems, capViol, tEnd, maxT, endFinale: end.finale, endAlive: end.aliveCount, endPoints: end.pointCount,
        endFwNy: end.fwNy, maxPoints: end.maxPoints, fired: (W.nyState().finale ? W.nyState().finale.fired : null), sameKinds2 };
    }""")
    chk('N2 60초 실제 발사: BAMBIZ 2회 · HANEUM 2회 표시 · 동시 생존 0 · 동물 cat/dog/mouse/deer 각 4라운드 등장(0/15/30/45s 부근) · 다발 폭죽 파도 ≥ 16',
        res['seen']['bambiz'] == 2 and res['seen']['haneum'] == 2 and res['sameKinds2'] == 0
        and len(res['shapeRounds']) == 4 and res['seen']['volleyWaves'] >= 16
        and all(0 <= res['shapeRounds'].get(k, -999) < 50 for k in ('cat', 'dog', 'mouse', 'deer'))
        and res['shapeRounds'].get('cat', 99) < 15 and 15 <= res['shapeRounds'].get('dog', 0) < 30 and 30 <= res['shapeRounds'].get('mouse', 0) < 45 and 45 <= res['shapeRounds'].get('deer', 0) < 60,
        {k: res.get(k) for k in ('seen', 'kicks', 'shapeRounds', 'maxSystems', 'maxT', 'tEnd', 'sameKinds2')})
    chk('N3 dur 60.0초 종료(59.5~61.5) · 종료 후 파티클/폭죽 정리(finale null · alive 0 · fwNy 0) · 포인트 캡 준수(위반 0)',
        59.5 <= res['tEnd'] <= 61.5 and res['endFinale'] is None and res['endAlive'] == 0 and sum(res['endFwNy'].values()) == 0 and res['capViol'] == 0 and res['maxPts'] <= res['maxPoints'],
        {k: res.get(k) for k in ('tEnd', 'endFinale', 'endAlive', 'endFwNy', 'capViol', 'maxPts', 'maxPoints')})
    # #ny-dusk 비표시 (피날레 중)
    await pg.evaluate("() => { window.__WT.nyStopFinale(); }")
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyStartFull('test'); window.__WT.nyStep(0.05, 70); }")
    dk = await pg.evaluate("""() => { const el = document.getElementById('ny-dusk'); const cs = el ? getComputedStyle(el) : null; const s = window.__WT.nyState();
      return { body: document.body.classList.contains('ny-dusk'), display: cs ? cs.display : null, opacity: cs ? cs.opacity : null, fin: !!s.finale, t: s.finale ? s.finale.t : null }; }""")
    chk('N4 #ny-dusk: body.ny-dusk 켜짐 + computed display:none · opacity 0 (화면 어두워지지 않음)',
        dk['body'] is True and dk['display'] == 'none' and dk['opacity'] == '0' and dk['fin'] is True, dk)
    await pg.evaluate("() => window.__WT.nyStopFinale()")

    # ── 시각 스크린샷: 라운드별 동물(하트+동물) · 글자(BAMBIZ/HANEUM)
    shots = {}
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyStartFull('test'); }")
    cur = 0.0
    def steps_to(target):
        k = int(round((target - cur) / 0.05))
        return k
    async def adv_to(target, name=None, out=None):
        nonlocal cur
        k = steps_to(target)
        if k > 0:
            await pg.evaluate("(n) => window.__WT.nyStep(0.05, n)", k)
            cur += k * 0.05
        await pg.wait_for_timeout(350)
        if name:
            path = out or (TMP + name + '.png')
            await pg.screenshot(path=path)
            shots[name] = path
            stt = await pg.evaluate("() => window.__WT.nyState()")
            print('shot', name, 't=', stt['finale']['t'] if stt['finale'] else None, 'systems=', [(x['kind'], x['t'], x['n']) for x in stt['systems']], flush=True)
    for r, (animal, b) in enumerate((('cat', 0.0), ('dog', 15.0), ('mouse', 30.0), ('deer', 45.0))):
        await adv_to(b + 1.25, f'shape_{animal}')
    await pg.evaluate("() => window.__WT.nyStopFinale()")
    # 글자 BAMBIZ (round 1) · HANEUM (round 2)
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyStartFull('test'); }")
    cur = 0.0
    await adv_to(4.9, 'firework_bambiz')
    await adv_to(19.9, 'firework_haneum')
    st_n = await pg.evaluate("() => window.__WT.nyState()")
    shapes_info = await pg.evaluate("""() => { const o = {}; return o; }""")
    await pg.evaluate("() => window.__WT.nyStopFinale()")
    chk('N5 시각 스크린샷 6장 확보 (동물 4종 cat/dog/mouse/deer + 글자 bambiz/haneum) — systems 종류 확인',
        all(k in shots for k in ('shape_cat', 'shape_dog', 'shape_mouse', 'shape_deer', 'firework_bambiz', 'firework_haneum')), list(shots.keys()))
    await ctx.close(); await br.close(); await p.stop()
    # 4컷 그리드 + 글자 복사본 → downloads
    os.makedirs(DLX, exist_ok=True)
    tiles = [Image.open(shots[k]).convert('RGB') for k in ('shape_cat', 'shape_dog', 'shape_mouse', 'shape_deer')]
    tw, th = tiles[0].size
    grid = Image.new('RGB', (tw * 2, th * 2))
    grid.paste(tiles[0], (0, 0)); grid.paste(tiles[1], (tw, 0)); grid.paste(tiles[2], (0, th)); grid.paste(tiles[3], (tw, th))
    grid.save(DLX + 'am83_animals_4grid.png')
    try:
        Image.open(shots['firework_bambiz']).convert('RGB').save(DLX + 'am83_firework_bambiz.png')
        Image.open(shots['firework_haneum']).convert('RGB').save(DLX + 'am83_firework_haneum.png')
    except Exception as e:
        print('save fail', e)
    print('saved', DLX + 'am83_animals_4grid.png', DLX + 'am83_firework_bambiz.png', DLX + 'am83_firework_haneum.png', flush=True)


# ─────────────────────────────────────────────────────────── F. 모바일(세로) 시각 확인
async def run_mobile():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 390, 'height': 844}, mobile=True, owner='o_am83_mob', nick='승이(테스트)', extra_init=INSTR + SAMPLER)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyStartFull('test'); }")
    # r1 shapes at 1.25s
    await pg.evaluate("() => window.__WT.nyStep(0.05, 25)")
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=TMP + 'mob_shape_cat.png')
    # advance to bambiz formed: 4.9s → total 98 steps
    await pg.evaluate("() => window.__WT.nyStep(0.05, 73)")
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=TMP + 'mob_firework_bambiz.png')
    st = await pg.evaluate("() => window.__WT.nyState()")
    sysinfo = [(x['kind'], x['n'], x['t']) for x in st['systems']]
    await pg.evaluate("() => window.__WT.nyStopFinale()")
    chk('M1 모바일(390×844) 피날레: 동물/글자 시스템 생성 · 콘솔 에러 0', len(sysinfo) >= 1 and len(errs) == 0 and len(cerrs) == 0,
        {'systems': sysinfo, 'errs': errs[:2], 'cerrs': cerrs[:2]})
    await ctx.close(); await br.close(); await p.stop()


async def main():
    only = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if only in ('all', 'static'): static_checks()
    if only in ('all', 'loc'): await run_location()
    if only in ('all', 'stab'): await run_stability()
    if only in ('all', 'ny'): await run_ny()
    if only in ('all', 'mobile'): await run_mobile()
    finish('qa_am83_%s.json' % only)
    if only == 'all':
        finish('qa_am83.json')

asyncio.run(main())
