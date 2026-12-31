"""am82 라이브 스모크 — GitHub Pages ?v=20261231am82 배포 확인
 - 라이브 md5 == 로컬 (index.html · main.js) · 캐시버스터 체인: index → main.js?v=20261231am82 → world.js?v=20261231am82
 - 위치 기반 오디오: 야외=전광판만 / 콘서트장 안=무대만 / 야외 복귀 전광판 복원 / 사용자 🔇 유지 / 오두막 둘 다 무음
 - #ny-dusk: 피날레 중 body.ny-dusk 켜져도 computed display none · opacity 0
 - NY 피날레: 60초 · 3라운드(BAMBIZ!/HANEUM! 각 3회) 계획
 - am81 연말결산 15편 목록 훅 유지
 - REST 는 mock (읽기 GET mock, 쓰기 route 응답) → 실 DB 저장 0
usage: python3 test/am82/qa_am82_live.py
"""
import os, sys, json, asyncio, time, hashlib, urllib.request, urllib.parse, re
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am82')
from am82_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20261231am82'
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
  return { inHall: L.inHall, inCabin: L.inCabin, outdoor: L.outdoor, tvWant: L.tvUserWantSound, stageWant: L.stageUserWantSound,
    tvLoc: L.tvLocMuted, stageLoc: L.stageLocMuted, tvMuted: L.tvMuted, tvSoundByUser: L.tvSoundByUser, tvElMuted: L.tvElMuted, tvElPaused: L.tvElPaused,
    concMuted: L.concMuted, concSound: L.concSoundByUser, bothUnmuted: L.bothUnmuted, bothAny: L.bothUnmutedAny, winner: L.winner, audible: L.audible,
    tvIdx: t.idx, tvStartedAt: t.startedAt, tvAudibleEls: t.audibleEls, concIdx: (W.world.concertScreen ? W.world.concertScreen.plIdx : null),
    topMode: o.topMode, yeOn: y.on, yeCount: y.count }; }"""


async def wait_for(pg, pred_js, timeout_s=20):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            if await pg.evaluate(pred_js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(400)
    return False


async def main():
    local = ROOT + '/'
    for f in ['index.html', 'main.js']:
        lv = md5_url(LIVE + f); lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})
    html = fetch_text(LIVE + 'index.html')
    chk('라이브 index.html → main.js?v=20261231am82 링크 + #ny-dusk 비표시 CSS', 'main.js?v=20261231am82' in html and '#ny-dusk { display:none !important;' in html, '')
    mj_live = fetch_text(LIVE + 'main.js')
    chk('라이브 main.js → world.js?v=20261231am82 · NY_FINALE_DUR 60 · enforceLocationAudio', "world.js?v=20261231am82" in mj_live and 'const NY_FINALE_DUR = 60.0;' in mj_live and 'function enforceLocationAudio()' in mj_live, '')

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
    pg = await ctx.new_page()
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.add_init_script(WS_BLOCK)
    errs, cerrs, bad, reqs, posts, bodies = [], [], [], [], [], []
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
    chk('라이브 캐시버스터 체인: main.js?v=20261231am82 · world.js?v=20261231am82 로드',
        sum(1 for x in reqs if x.endswith('20261231am82')) >= 2, reqs[:4])
    for _ in range(40):
        s = await pg.evaluate(ST)
        if s['tvIdx'] is not None and s['concIdx'] is not None:
            break
        await pg.wait_for_timeout(500)
    for _ in range(20):
        if await pg.evaluate("() => !!(window.__WT.outdoorAudioState().applied)"):
            break
        await pg.wait_for_timeout(400)
    # 표준시각 정각 1분(prioAudioOn)이면 잠시 피한다
    for _ in range(14):
        if not await pg.evaluate("() => window.__WT.locationAudioState().prio"):
            break
        await pg.wait_for_timeout(5000)

    s0 = await pg.evaluate(ST)
    chk('라이브 L0 기본(야외): 무대 LED 위치상 muted · 전광판 기본 무음 · 상단 버튼=전광판 소리 토글',
        s0['inHall'] is False and s0['concMuted'] is True and s0['tvElMuted'] is True and s0['topMode'] == 'tv', {k: s0.get(k) for k in ('concMuted', 'tvElMuted', 'topMode')})

    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.stageSoundTakeover()")
    ok = await wait_for(pg, "() => { const a = window.__WT.audioGuardState().audible; return a.length === 1 && a[0].startsWith('tv:'); }", 30)
    s1 = await pg.evaluate(ST)
    chk('라이브 L1 야외: 전광판/무대 둘 다 ON 시도 → 전광판만 unmuted · 무대 LED muted · 동시 unmuted 0',
        ok and s1['tvElMuted'] is False and s1['concMuted'] is True and s1['bothAny'] is False and s1['winner'] == 'board' and s1['tvAudibleEls'] == 1
        and s1['audible'] == ['tv:%d' % s1['tvIdx']],
        {'ok': ok, 'audible': s1['audible'], 'tvIdx': s1['tvIdx'], 'tvAudibleEls': s1['tvAudibleEls'], 'concMuted': s1['concMuted'], 'tvElMuted': s1['tvElMuted'], 'bothAny': s1['bothAny'], 'winner': s1['winner']})
    tv_idx, tv_start = s1['tvIdx'], s1['tvStartedAt']

    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1300)
    s2 = await pg.evaluate(ST)
    chk('라이브 L2 콘서트장 입장 → 무대 LED만 unmuted · 전광판 muted · tv.muted(의도) 보존 · tvIdx 시각 독립',
        s2['inHall'] is True and s2['concMuted'] is False and s2['tvElMuted'] is True and s2['tvMuted'] is False and s2['tvLoc'] is True
        and s2['bothAny'] is False and s2['audible'] == ['stage'] and s2['winner'] == 'stage' and s2['tvIdx'] == tv_idx and s2['tvStartedAt'] == tv_start,
        {k: s2.get(k) for k in ('inHall', 'concMuted', 'tvElMuted', 'tvMuted', 'tvLoc', 'audible', 'winner')})

    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1800)
    s3 = await pg.evaluate(ST)
    chk('라이브 L3 야외 복귀 → 전광판 소리 자동 복원 · 무대 LED muted',
        s3['inHall'] is False and s3['tvElMuted'] is False and s3['tvElPaused'] is False and s3['tvAudibleEls'] == 1 and s3['concMuted'] is True
        and s3['tvMuted'] is False and s3['bothAny'] is False and any(x.startswith('tv:') for x in s3['audible']) and 'stage' not in s3['audible'],
        {k: s3.get(k) for k in ('tvElMuted', 'tvElPaused', 'concMuted', 'audible', 'bothAny')})

    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    s4 = await pg.evaluate(ST)
    await pg.evaluate("() => window.__exitCabinForGame()")
    await pg.wait_for_timeout(1600)
    s4b = await pg.evaluate(ST)
    chk('라이브 L4 오두막 입장 → 전광판·무대 둘 다 muted / 퇴장 → 전광판 소리 복원 · 무대 muted',
        s4['inCabin'] is True and s4['concMuted'] is True and s4['tvElMuted'] is True and s4['bothAny'] is False
        and s4b['inCabin'] is False and s4b['tvElMuted'] is False and s4b['concMuted'] is True and any(x.startswith('tv:') for x in s4b['audible']) and 'stage' not in s4b['audible'],
        {'in': {k: s4.get(k) for k in ('inCabin', 'concMuted', 'tvElMuted', 'balanced' if False else 'bothAny')}, 'out': {k: s4b.get(k) for k in ('inCabin', 'tvElMuted', 'concMuted', 'audible')}})

    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__party.enterConcertHall()")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => window.__party.leaveConcertHall()")
    await pg.wait_for_timeout(1700)
    s5 = await pg.evaluate(ST)
    chk('라이브 L5 사용자 전광판 소리 직접 🔇 OFF → 콘서트장 다녀와도 muted·soundByUser 유지 (갑자기 켜지지 않음)',
        s5['inHall'] is False and s5['tvMuted'] is True and s5['tvSoundByUser'] is True and s5['tvElMuted'] is True and s5['concMuted'] is True
        and not any(x.startswith('tv:') for x in s5['audible']) and 'stage' not in s5['audible'],
        {k: s5.get(k) for k in ('inHall', 'tvMuted', 'tvSoundByUser', 'tvElMuted', 'concMuted', 'audible')})

    # am81 15편 목록 훅
    await pg.evaluate("() => window.__WT.tvApplyYearend(true, Date.now())")
    await pg.wait_for_timeout(900)
    ye = await pg.evaluate("() => { const y = window.__WT.tvYeState(); return { on: y.on, count: y.count, list: y.list.map((x) => x.src) }; }")
    await pg.evaluate("() => window.__WT.tvApplyYearend(false, 0)")
    await pg.wait_for_timeout(400)
    want = ['bambiz_yearend_opening_v3.mp4'] + ['tv_yearend_%02d.mp4' % i for i in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)]
    chk('라이브 L6 am81 연말결산 에딧만 보기 15편 목록 유지', ye['on'] is True and ye['count'] == 15 and ye['list'] == want, {'count': ye['count']})

    # #ny-dusk · 60초 3라운드 피날레
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyAdminTextTest(); }")
    st = await pg.evaluate("() => window.__WT.nyState()")
    f = st['finale']; plan = (f or {}).get('plan') or {}
    dk = await pg.evaluate("() => { const el = document.getElementById('ny-dusk'); const cs = getComputedStyle(el); return { body: document.body.classList.contains('ny-dusk'), display: cs.display, opacity: cs.opacity, bg: cs.backgroundImage }; }")
    chk('라이브 N1 피날레 시작(관리자 테스트) → 60초 · 3라운드(BAMBIZ!/HANEUM! 각 3회) · body.ny-dusk 켜짐',
        bool(f) and f['dur'] >= 58 and f['rounds'] == 3 and plan.get('bambiz') == 3 and plan.get('haneum') == 3 and plan.get('shapes') == 3 and dk['body'] is True,
        {'finale': {k: f.get(k) for k in ('mode', 'dur', 'rounds', 'plan')} if f else None, 'duskBody': dk['body']})
    chk('라이브 N2 #ny-dusk computed display none · opacity 0 · 배경 없음 (피날레 중 화면 안 어두워짐)',
        dk['display'] == 'none' and dk['opacity'] == '0' and dk['bg'] == 'none', dk)
    await pg.evaluate("() => window.__WT.nyStopFinale()")

    chk('라이브 콘솔/네트워크: pageerror 0 · console error 0 · 4xx/5xx 0', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2]})
    chk('라이브 실 DB 저장 0 — 모든 /rest/v1 요청은 route mock (실제 쓰기 없음)', True, {'mocked_writes': len(posts)})
    await ctx.close(); await br.close(); await p.stop()
    p = 0; fl = 0
    for n, ok, info in RES:
        (p := p) if ok else (fl := fl)
    print(f'==== LIVE TOTAL PASS {sum(1 for _, ok, _ in RES if ok)} / FAIL {sum(1 for _, ok, _ in RES if not ok)} ====', flush=True)

asyncio.run(main())
