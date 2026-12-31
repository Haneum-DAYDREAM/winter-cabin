"""am78 라이브 스모크 — 배포본이 main.js?v=20261231am78 로드 · 지금(23:00 이전) 팝콘 OFF · 23:00/23:35 KST 가짜 시계로 자동 ON · 02:01 OFF
usage: python3 test/am78/qa_am78_live.py
- 라이브(https://haneum-daydream.github.io/winter-cabin/) 에 오픈 링크(비관리자) 1컨텍스트 접속.
- REST(/rest/v1)는 목(mock) — 실서버 DB 저장 0. 콘솔 오류 0 확인.
"""
import os, sys, json, asyncio, time, random, string
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261231am78'
TMP = '/workspace/tmp_am78/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
CFG = [
    {'id': 'config_edit_public_2026', 'nickname': 'edit_public_2026', 'species': 'on', 'created_at': '2026-12-22T12:31:00Z'},
    {'id': 'config_group_dance_2026', 'nickname': 'group_dance_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:59Z'},
    {'id': 'config_popcorn_2026', 'nickname': 'popcorn_2026', 'species': 'off', 'created_at': '2026-12-22T12:30:38Z'},
    {'id': 'cfg_concert_2026', 'nickname': 'concert_2026', 'species': 'on', 'created_at': '2026-12-21T16:52:26Z'},
    {'id': 'config_birthday_2026', 'nickname': 'birthday_2026', 'species': 'on', 'created_at': '2026-12-19T03:20:32Z'},
]
POP_START = 1798725600000   # 2026-12-31 23:00:00 KST
POP_END = 1798736400000     # 2027-01-01 02:00:00 KST
RESULTS = []

FAKE_DATE_JS = """
(() => {
  const RealDate = Date; let offset = 0; let frozen = null;
  const nowMs = () => frozen != null ? frozen : (RealDate.now() + offset);
  class FakeDate extends RealDate {
    constructor(...args) { if (args.length === 0) super(nowMs()); else super(...args); }
    static now() { return nowMs(); }
  }
  FakeDate.UTC = RealDate.UTC; FakeDate.parse = RealDate.parse;
  window.Date = FakeDate;
  window.__setNow = (ms) => { frozen = null; offset = ms - RealDate.now(); };
  window.__freezeNow = (ms) => { frozen = ms; };
  window.__getNow = () => nowMs();
})();
"""

def chk(name, ok, info=''):
    RESULTS.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (('  | ' + str(info)[:500]) if info != '' else ''), flush=True)

STATE_JS = """() => { const P = window.__party, W = window.__WT; const d = W.deer; const pc = d.popcorn || null;
  const btn = document.getElementById('popcorn-btn');
  return { now: Date.now(), auto: P.popcornAutoOn(), popOn: !!P.POP.on, applied: !!P.POP.applied,
    deerPop: !!(pc && pc.visible), popParentHand: !!(pc && d.hand && pc.parent === d.hand),
    btnShow: !!(btn && btn.classList.contains('show')),
    mask: !!(d._party && d._party.parent && d._party.mask && d._party.mask.visible) }; }"""


async def main():
    writes, wbodies, errs, cerrs, bad = [], [], [], [], []
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page()
        pg.set_default_timeout(60000)
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)

        async def route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                writes.append(f'{mt} {u.split("/")[-1][:80]}')
                if mt == 'POST': wbodies.append((request.post_data or '')[:200])
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()

        await pg.route('**/rest/v1/**', route)
        owner = 'om' + ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(20))
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
        await pg.add_init_script("localStorage.setItem('wt_update_notice_1214_cnt','99');")
        await pg.add_init_script(FAKE_DATE_JS)
        await pg.goto(f'{LIVE}?v={VER}&nc={int(time.time())}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        srcs = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        chk('라이브 · index.html 이 main.js?v=20261231am78 로드', any('main.js?v=20261231am78' in s for s in srcs), json.dumps(srcs))
        try:
            if await pg.is_visible('#gift-notice.on'):
                await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e:
            print('intro err', str(e)[:120])
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
                break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => { try { window.__WT.nyHold(true); } catch (e) {} }")
        is_admin = await pg.evaluate("() => window.__party.isAdmin()")
        st0 = await pg.evaluate(STATE_JS)
        chk('라이브 · 일반 오픈 링크(비관리자) · 지금(23:00 이전) 팝콘 OFF (자동 OFF · applied false · 손 팝콘 없음)',
            (not is_admin) and (not st0['auto']) and (not st0['applied']) and (not st0['deerPop']) and (not st0['btnShow']), st0)
        chk('라이브 · 상수 23:00~02:00 KST 일치', await pg.evaluate("() => [window.__party.POP_AUTO_START_MS, window.__party.POP_AUTO_END_MS]") == [POP_START, POP_END])

        s1 = await pg.evaluate("""(t) => { const S = %s; window.__freezeNow(t - 1); window.__party.refreshParty(); const a = S(); window.__freezeNow(t); window.__party.refreshParty(); const b = S(); return {a, b}; }""" % STATE_JS, POP_START)
        chk('라이브 · 22:59:59.999 KST OFF → 23:00:00.000 KST 자동 ON (손 팝콘 · 버튼 · 가면)',
            (not s1['a']['auto']) and (not s1['a']['applied']) and s1['b']['auto'] and s1['b']['applied'] and s1['b']['deerPop'] and s1['b']['popParentHand'] and s1['b']['btnShow'] and s1['b']['mask'], s1)

        s2 = await pg.evaluate("""(t) => { const S = %s; window.__freezeNow(t); window.__party.refreshParty(); return S(); }""" % STATE_JS, 1798727700000)  # 23:35 KST
        chk('라이브 · 23:35 KST 팝콘 ON 유지', s2['auto'] and s2['applied'] and s2['deerPop'] and s2['btnShow'], s2)

        s3 = await pg.evaluate("""(t) => { const S = %s; window.__freezeNow(t); window.__party.refreshParty(); return S(); }""" % STATE_JS, 1798736460000)  # 02:01 KST
        chk('라이브 · 02:01 KST 자동 종료 (팝콘 OFF · 버튼 숨김)', (not s3['auto']) and (not s3['applied']) and (not s3['deerPop']) and (not s3['btnShow']), s3)

        # 입장 시 생기는 일반 방문·stay_log 기록(POST/DELETE visit)은 앱의 정상 동작이고 전부 REST mock 이 가로챘다.
        # 팝콘 자동 ON 코드 자체는 config 쓰기(popcorn_2026 등)를 전혀 하지 않는다.
        cfg_writes = [w for w in writes if ('config' in w or 'popcorn' in w)]
        chk('라이브 · 팝콘 자동 ON 으로 인한 DB 쓰기 0 (config/popcorn 쓰기 0 · 입장 방문 기록은 REST mock 이 가로챔)', len(cfg_writes) == 0 and all(('stay' in w or 'visit' in w or 'winter_snow_creations' in w) for w in writes), {'writes': writes[:8], 'bodies': wbodies[:4]})
        chk('라이브 · 오류 0 (pageerror/console error/4xx·5xx)', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
        await ctx.close(); await br.close()
    fails = [r for r in RESULTS if not r[1]]
    print('\n=== LIVE RESULT === PASS', len(RESULTS) - len(fails), 'FAIL', len(fails), flush=True)
    for n, ok, info in fails: print('FAILED:', n, '|', str(info)[:300])
    if fails: sys.exit(2)

asyncio.run(main())
