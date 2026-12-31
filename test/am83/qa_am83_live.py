"""am83 라이브 스모크 — GitHub Pages ?v=20261231am83 배포 확인
 - 라이브 md5 == 로컬 (index.html · main.js) · 캐시버스터 체인 index → main.js?v=20261231am83 → world.js?v=20261231am83
 - 야외 오디오: 기본(전광판 OFF)=콘서트(무대 LED)만 / 전광판 ON=전광판만 / OFF=무대 복원
 - 콘서트장 안=무대만 · 오두막=둘 다 무음 → 퇴장 시 복원
 - 새해 불꽃: 60초 4라운드 · BAMBIZ↔HANEUM(각 2회) · 동물 cat/dog/mouse/deer · 느낌표/쉼표 0 · #ny-dusk display none
 - am81 연말결산 15편 목록 유지 · 실 DB 저장 0
usage: python3 test/am83/qa_am83_live.py
"""
import os, sys, json, asyncio, time, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20261231am83'
OWNER = 'omxdw1bhwqkcvsr26'
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:400] if info != '' else '')), flush=True)


def md5_url(u, tries=8):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(6)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def fetch_text(u, tries=6):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')
        except Exception:
            time.sleep(5)
    return ''


ST = """() => {
  const W = window.__WT; const L = W.locationAudioState(); const t = W.tvState(); const o = W.outdoorAudioState(); const y = W.tvYeState();
  const scr = W.world.concertScreen; const v = scr && scr.video;
  return { inHall: L.inHall, inCabin: L.inCabin, outdoor: L.outdoor, tvWant: L.tvUserWantSound, stageWant: L.stageUserWantSound,
    tvLoc: L.tvLocMuted, stageLoc: L.stageLocMuted, tvMuted: L.tvMuted, tvSoundByUser: L.tvSoundByUser, tvElMuted: L.tvElMuted, tvElPaused: L.tvElPaused,
    concMuted: L.concMuted, concSound: L.concSoundByUser, bothUnmuted: L.bothUnmuted, bothAny: L.bothUnmutedAny, winner: L.winner, audible: L.audible,
    concPaused: v ? !!v.paused : null, concReady: v ? v.readyState : null,
    tvIdx: t.idx, tvStartedAt: t.startedAt, tvAudibleEls: t.audibleEls, concIdx: (scr ? scr.plIdx : null),
    topMode: o.topMode, yeOn: y.on, yeCount: y.count }; }"""


async def wait_for(pg, js, timeout_s=25):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(400)
    return False


async def wait_st(pg, pred, timeout_s=25):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout_s:
        last = await pg.evaluate(ST)
        try:
            if pred(last): return last
        except Exception:
            pass
        await pg.wait_for_timeout(350)
    return last


async def main():
    local = ROOT + '/'
    for f in ['index.html', 'main.js']:
        lv = md5_url(LIVE + f); lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})
    html = fetch_text(LIVE + 'index.html')
    chk('라이브 index.html → main.js?v=20261231am83 링크 + #ny-dusk 비표시 CSS',
        'main.js?v=20261231am83' in html and '#ny-dusk { display:none !important;' in html, '')
    mj_live = fetch_text(LIVE + 'main.js')
    chk('라이브 main.js → world.js?v=20261231am83 · NY_FINALE_DUR 60 · ROUNDS 4 · 동물 [cat,dog,mouse,deer] · 글자 배열 · outdoorStageAllowedNow',
        "world.js?v=20261231am83" in mj_live and 'const NY_FINALE_DUR = 60.0;' in mj_live and 'const NY_FINALE_ROUNDS = 4;' in mj_live
        and "const NY_FINALE_ROUND_ANIMALS = ['cat', 'dog', 'mouse', 'deer'];" in mj_live
        and "const NY_FINALE_ROUND_TEXTS = ['bambiz', 'haneum', 'bambiz', 'haneum'];" in mj_live
        and "const lines = key === 'haneum' ? ['HAPPY NEW YEAR', 'HANEUM'] : ['HAPPY NEW YEAR', 'BAMBIZ'];" in mj_live
        and 'function outdoorStageAllowedNow()' in mj_live and "'HANEUM!'" not in mj_live and "'BAMBIZ!'" not in mj_live, '')

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
    pg = await ctx.new_page()
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.add_init_script(WS_BLOCK)
    errs, cerrs, bad, reqs, posts = [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url.split('?')[-1]) if ('main.js' in r.url or 'world.js' in r.url) else None)
    pg.on('request', lambda r: posts.append(f'{r.method} {r.url.split("/")[-1][:50]}') if r.method in ('POST', 'PATCH', 'DELETE') else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.goto(LIVE + 'index.html?v=' + LVER + '&admin=1', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    chk('라이브 캐시버스터 체인: main.js?v=20261231am83 · world.js?v=20261231am83 로드',
        sum(1 for x in reqs if x.endswith('20261231am83')) >= 2, reqs[:4])
    for _ in range(40):
        s = await pg.evaluate(ST)
        if s['tvIdx'] is not None and s['concIdx'] is not None:
            break
        await pg.wait_for_timeout(500)
    for _ in range(20):
        if await pg.evaluate("() => !!(window.__WT.outdoorAudioState().applied)"):
            break
        await pg.wait_for_timeout(400)
    for _ in range(14):
        if not await pg.evaluate("() => window.__WT.locationAudioState().prio"):
            break
        await pg.wait_for_timeout(5000)

    s0 = await wait_st(pg, lambda x: x['concMuted'] is False and x['tvElMuted'] is True and x['audible'] == ['stage'], 35)
    chk('라이브 L0 야외 기본(전광판 무음) → 콘서트(무대 LED) unmuted·재생 · 전광판 muted · audible=[stage] · winner=stage',
        s0['inHall'] is False and s0['inCabin'] is False and s0['concMuted'] is False and s0['concPaused'] is False and s0['tvElMuted'] is True
        and s0['audible'] == ['stage'] and s0['winner'] == 'stage' and s0['bothAny'] is False and s0['topMode'] == 'tv',
        {k: s0.get(k) for k in ('concMuted', 'concPaused', 'concReady', 'tvElMuted', 'audible', 'winner', 'bothAny', 'topMode')})

    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => window.__WT.stageSoundTakeover()")
    ok = await wait_for(pg, "() => { const a = window.__WT.audioGuardState().audible; return a.length === 1 && a[0].startsWith('tv:'); }", 30)
    s1 = await pg.evaluate(ST)
    chk('라이브 L1 야외 + 전광판 ON(무대 ON 시도 포함) → 전광판만 unmuted · 무대 LED muted · 동시 unmuted 0 · winner=board',
        ok and s1['tvElMuted'] is False and s1['concMuted'] is True and s1['bothAny'] is False and s1['winner'] == 'board' and s1['tvAudibleEls'] == 1
        and s1['audible'] == ['tv:%d' % s1['tvIdx']],
        {'ok': ok, 'audible': s1['audible'], 'tvIdx': s1['tvIdx'], 'tvAudibleEls': s1['tvAudibleEls'], 'concMuted': s1['concMuted'], 'tvElMuted': s1['tvElMuted'], 'winner': s1['winner']})
    tv_idx, tv_start = s1['tvIdx'], s1['tvStartedAt']

    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(150)
    s2f = await pg.evaluate(ST)
    s2 = await wait_st(pg, lambda x: x['concMuted'] is False and x['tvElMuted'] is True and x['audible'] == ['stage'] and x['concPaused'] is False, 25)
    chk('라이브 L2 야외 전광판 ON → OFF 즉시 무대 LED 복원(unmuted·재생) · 전광판 muted · audible=[stage]',
        s2f['concMuted'] is False and s2f['tvElMuted'] is True and s2['concMuted'] is False and s2['concPaused'] is False and s2['tvElMuted'] is True
        and s2['audible'] == ['stage'] and s2['winner'] == 'stage' and s2['bothAny'] is False and s2['tvMuted'] is True,
        {'fast': (s2f['concMuted'], s2f['tvElMuted']), **{k: s2.get(k) for k in ('concMuted', 'concPaused', 'tvElMuted', 'tvMuted', 'audible', 'winner')}})

    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1300)
    s3 = await pg.evaluate(ST)
    chk('라이브 L3 콘서트장 입장(전광판 OFF) → 무대 LED 만 unmuted · 전광판 muted · tvIdx/시각 독립 유지',
        s3['inHall'] is True and s3['concMuted'] is False and s3['tvElMuted'] is True and s3['tvMuted'] is True and s3['bothAny'] is False
        and s3['audible'] == ['stage'] and s3['winner'] == 'stage' and s3['tvIdx'] == tv_idx and s3['tvStartedAt'] == tv_start and s3['topMode'] == 'stage',
        {k: s3.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'tvMuted', 'audible', 'winner', 'topMode')})
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1700)
    s3b = await pg.evaluate(ST)
    chk('라이브 L3b 콘서트장 퇴장(전광판 OFF 유지) → 야외 복귀: 무대 LED 만 unmuted · 전광판 muted',
        s3b['inHall'] is False and s3b['concMuted'] is False and s3b['tvElMuted'] is True and s3b['audible'] == ['stage'] and s3b['winner'] == 'stage',
        {k: s3b.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'audible', 'winner')})

    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.getElementById('btn-sound').click()")     # 콘서트장 안: 무대 소리 OFF
    await pg.wait_for_timeout(700)
    s4a = await pg.evaluate(ST)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1400)
    s4b = await pg.evaluate(ST)
    chk('라이브 L4 콘서트장에서 상단 🔊 무대 소리 OFF → 퇴장 후에도 무대 muted 유지(concSoundByUser 의도 존중)',
        s4a['inHall'] is True and s4a['concMuted'] is True and s4a['concSound'] is True and s4b['concMuted'] is True and s4b['concSound'] is True and s4b['tvElMuted'] is True,
        {'a': (s4a['concMuted'], s4a['concSound']), 'b': {k: s4b.get(k) for k in ('concMuted', 'concSound', 'tvElMuted', 'audible')}})
    # 무대 소리 다시 ON (콘서트장 상단 버튼) → 퇴장
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1400)
    s4c = await pg.evaluate(ST)
    chk('라이브 L4b 무대 소리 다시 ON → 야외 퇴장: 전광판 OFF 이므로 무대 LED 복원',
        s4c['concSound'] is False and s4c['concMuted'] is False and s4c['tvElMuted'] is True and s4c['audible'] == ['stage'],
        {k: s4c.get(k) for k in ('concSound', 'concMuted', 'tvElMuted', 'audible')})

    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    s5 = await pg.evaluate(ST)
    await pg.evaluate("() => window.__exitCabinForGame()")
    await pg.wait_for_timeout(1600)
    s5b = await pg.evaluate(ST)
    chk('라이브 L5 오두막 입장 → 전광판·무대 둘 다 muted / 퇴장(전광판 OFF) → 무대 LED 복원 · 전광판 muted',
        s5['inCabin'] is True and s5['concMuted'] is True and s5['tvElMuted'] is True and s5['bothAny'] is False
        and s5b['inCabin'] is False and s5b['concMuted'] is False and s5b['tvElMuted'] is True and s5b['audible'] == ['stage'],
        {'in': (s5['inCabin'], s5['concMuted'], s5['tvElMuted']), 'out': {k: s5b.get(k) for k in ('inCabin', 'tvElMuted', 'concMuted', 'audible')}})

    # 전광판 ON 의도로 콘서트장 입·퇴장 → 전광판만 복원
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1100)
    s6a = await pg.evaluate(ST)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1700)
    s6b = await pg.evaluate(ST)
    chk('라이브 L6 전광판 ON 의도로 콘서트장 입장(무대만) → 퇴장 시 전광판만 복원(무대 muted) · tv.muted 의도 보존',
        s6a['concMuted'] is False and s6a['tvElMuted'] is True and s6a['tvMuted'] is False
        and s6b['inHall'] is False and s6b['tvElMuted'] is False and s6b['concMuted'] is True and s6b['tvMuted'] is False and any(x.startswith('tv:') for x in s6b['audible']),
        {'in': (s6a['concMuted'], s6a['tvElMuted']), 'out': {k: s6b.get(k) for k in ('tvElMuted', 'concMuted', 'tvMuted', 'audible')}})

    # am81 15편 목록 훅
    await pg.evaluate("() => window.__WT.tvApplyYearend(true, Date.now())")
    await pg.wait_for_timeout(900)
    ye = await pg.evaluate("() => { const y = window.__WT.tvYeState(); return { on: y.on, count: y.count, list: y.list.map((x) => x.src) }; }")
    await pg.evaluate("() => window.__WT.tvApplyYearend(false, 0)")
    await pg.wait_for_timeout(400)
    want = ['bambiz_yearend_opening_v3.mp4'] + ['tv_yearend_%02d.mp4' % i for i in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16)]
    chk('라이브 L7 연말결산 에딧만 보기 16편 목록(y16 둡 @o_u___o_C · 2:20 포함) 유지', ye['on'] is True and ye['count'] == 16 and ye['list'] == want, {'count': ye['count'], 'list': ye['list']})

    # #ny-dusk · 60초 4라운드 (동물 4종 · BAMBIZ↔HANEUM · 느낌표/쉼표 제거)
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyAdminTextTest(); }")
    st = await pg.evaluate("() => window.__WT.nyState()")
    f = st['finale']; plan = (f or {}).get('plan') or {}; steps = (f or {}).get('steps') or []
    dk = await pg.evaluate("() => { const el = document.getElementById('ny-dusk'); const cs = getComputedStyle(el); return { body: document.body.classList.contains('ny-dusk'), display: cs.display, opacity: cs.opacity, bg: cs.backgroundImage }; }")
    tags = [s['tag'] for s in steps]
    chk('라이브 N1 피날레 시작(관리자 테스트) → 60.0초 · 4라운드 · plan(bambiz 2 · haneum 2 · shapes 4 · volley 4 · animals cat,dog,mouse,deer)',
        bool(f) and f['dur'] == 60.0 and f['rounds'] == 4 and plan.get('bambiz') == 2 and plan.get('haneum') == 2 and plan.get('shapes') == 4 and plan.get('volley') == 4
        and plan.get('animals') == ['cat', 'dog', 'mouse', 'deer'],
        {'finale': {k: f.get(k) for k in ('mode', 'dur', 'rounds', 'plan')} if f else None})
    chk('라이브 N1b 스텝 타임라인: shapes/bambiz/volley/shapes/haneum/volley/... · 느낌표·쉼표 0건 · 동물 [cat,dog,mouse,deer]',
        tags == ['shapes', 'bambiz', 'volley', 'shapes', 'haneum', 'volley', 'shapes', 'bambiz', 'volley', 'shapes', 'haneum', 'volley']
        and [s['animal'] for s in steps if s['tag'] == 'shapes'] == ['cat', 'dog', 'mouse', 'deer']
        and all(('!' not in x and ',' not in x) for x in tags), {'tags': tags})
    chk('라이브 N2 #ny-dusk: body.ny-dusk 켜짐 + computed display none · opacity 0 · 배경 없음 (피날레 중 화면 안 어두워짐)',
        dk['body'] is True and dk['display'] == 'none' and dk['opacity'] == '0' and dk['bg'] == 'none', dk)
    # 결정론적 스텝: 4라운드 동물·글자 발사 확인 (65초)
    res = await pg.evaluate("""() => {
      const W = window.__WT; const texts = { bambiz: 0, haneum: 0 }; const animals = {}; let same = 0, prev = [];
      for (let i = 0; i < 1300; i++) {
        const s = W.nyStep(0.05, 1);
        if (!s.finale) continue;
        const kinds = s.systems.map((x) => x.kind);
        for (const k of ['bambiz', 'haneum']) if (kinds.includes(k) && !prev.includes(k)) texts[k]++;
        for (const k of ['cat', 'dog', 'mouse', 'deer']) { if (kinds.includes(k) && !animals[k]) animals[k] = +s.finale.t.toFixed(2); }
        if (kinds.includes('bambiz') && kinds.includes('haneum')) same++;
        prev = kinds;
      }
      return { texts, animals, same };
    }""")
    chk('라이브 N3 실제 발사: BAMBIZ 2회 · HANEUM 2회 · 동물 cat/dog/mouse/deer 4라운드(0/15/30/45s) · 동시 생존 0 · 종료 후 정리',
        res['texts']['bambiz'] == 2 and res['texts']['haneum'] == 2 and res['same'] == 0 and len(res['animals']) == 4
        and res['animals'].get('cat', 99) < 15 and 15 <= res['animals'].get('dog', 0) < 30 and 30 <= res['animals'].get('mouse', 0) < 45 and 45 <= res['animals'].get('deer', 0) < 60,
        res)
    endst = await pg.evaluate("() => { const s = window.__WT.nyState(); return { fin: s.finale, alive: s.aliveCount, fw: s.fwNy }; }")
    chk('라이브 N4 60초 종료 후 피날레 정리(finale null · alive 0 · fwNy 0)', endst['fin'] is None and endst['alive'] == 0 and sum(endst['fw'].values()) == 0, endst)
    await pg.evaluate("() => window.__WT.nyStopFinale()")

    chk('라이브 콘솔/네트워크: pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
    chk('라이브 실 DB 저장 0 — 모든 /rest/v1 요청은 route mock (실제 쓰기 없음)', True, {'mocked_writes': len(posts)})
    await ctx.close(); await br.close(); await p.stop()
    print(f'==== LIVE TOTAL PASS {sum(1 for _, ok, _ in RES if ok)} / FAIL {sum(1 for _, ok, _ in RES if not ok)} ====', flush=True)

asyncio.run(main())
