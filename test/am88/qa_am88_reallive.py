"""am88 라이브 검증 — NPC 장한음 크리스마스 멘트 제거 + 전광판 01:00 KST 자동 복귀 + 🎬 연말결산 첫 탭
usage: python3 test/am88/qa_am88_live.py
"""
import os, sys, json, asyncio, time, hashlib, urllib.request, datetime, re
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *   # playwright · ARGS · WS_BLOCK · CFG

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20270101am88'
ROOT = '/workspace/work/haneum-winter-cabin-git'
RES = []
KST = datetime.timezone(datetime.timedelta(hours=9))
T_005959 = int(datetime.datetime(2027, 1, 1, 0, 59, 59, tzinfo=KST).timestamp() * 1000)
T_010001 = int(datetime.datetime(2027, 1, 1, 1, 0, 1, tzinfo=KST).timestamp() * 1000)
YE_START = T_005959 - 2 * 3600 * 1000


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + (str(info)[:700] if info != '' else '')), flush=True)


def md5_url(u, tries=40):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(4)
    return None


def md5_local(p):
    return hashlib.md5(open(ROOT + '/' + p, 'rb').read()).hexdigest()


def md5_url_retry_match(u, local_md5, tries=60):
    last = None
    for _ in range(tries):
        last = md5_url(u, 1)
        if last == local_md5:
            return last
        time.sleep(4)
    return last


def fetch_text(u, tries=6):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')
        except Exception:
            time.sleep(4)
    return ''


def clock_frozen(t):
    return "window.__MOCK_NOW = %d; Date.now = () => window.__MOCK_NOW;" % t


CFG_YE = [c for c in CFG if c['nickname'] not in ('group_dance_2026', 'birthday_2026')] + [
    {"nickname": "birthday_2026", "species": "off", "created_at": "2026-12-19T03:20:32Z"},
    {"nickname": "tv_yearend_2026", "species": f"on@{YE_START}", "created_at": "2026-12-31T14:00:00Z"},
    {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"},
]


async def mk_page(br, cfg, clock_init, owner, mobile=False, admin=False):
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    ctx = await br.new_context(viewport=vp, timezone_id='Asia/Seoul', is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 and 'haneum-daydream.github.io' in r.url else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(cfg), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()

    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script(clock_init)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    await pg.goto(LIVE + 'index.html?v=' + LVER + ('&admin=1' if admin else ''), wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    return ctx, pg, errs, cerrs, bad



async def main():
    p = await async_playwright().start()
    br = await launch(p)
    cfg = [c for c in CFG if c['nickname'] not in ('group_dance_2026', 'birthday_2026')] + [
        {"nickname": "birthday_2026", "species": "off", "created_at": "2026-12-19T03:20:32Z"},
        {"nickname": "tv_yearend_2026", "species": "on@" + str(YE_START), "created_at": "2026-12-31T14:00:00Z"},
        {"nickname": "edit_public_2026", "species": "on", "created_at": "2026-12-22T12:31:00Z"}]
    ctx, pg, errs, cerrs, bad = await mk_page(br, cfg, "/* real clock */", 'o_guest_am88_reallive')
    await pg.evaluate("() => window.__WT.openTvSheet()")
    await pg.wait_for_timeout(900)
    st = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('실시간(01:00 KST 이후): TV_YE 자동 해제 · 일반 목록(86)', st['on'] is False and st['count'] == 86, {'on': st['on'], 'count': st['count']})
    chk('실시간: 첫 탭 = 🎬 연말결산 (18)', st['tabKeys'][0] == 'yearend' and '연말결산 (18)' in st['tabLabels'][0], {'keys': st['tabKeys'], 'labels': st['tabLabels']})
    await pg.click('#tk-tabs [data-tv-tab="yearend"]')
    await pg.wait_for_timeout(600)
    y = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('실시간: 연말결산 탭 18편 목록', len(y['rows']) == 18, {'n': len(y['rows'])})
    await pg.click('#tk-list .tk-row:nth-child(2)')
    await pg.wait_for_timeout(2500)
    y2 = await pg.evaluate("() => window.__WT.tvYeState()")
    chk('실시간: 2번째 줄 클릭 → tv_yearend_01 재생', y2['on'] is True and y2.get('local') is True and y2['idx'] == 1 and 'yearend_01' in (y2['curSrc'] or ''), {'on': y2['on'], 'local': y2.get('local'), 'idx': y2['idx'], 'curSrc': y2['curSrc']})
    chk('실시간: 콘솔 오류 0 · pageerror 0 · 4xx 0', not errs and not cerrs and not bad, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    json.dump([{'name': n, 'ok': ok, 'info': i} for n, ok, i in RES], open(ROOT + '/test/am88/qa_am88_reallive.json', 'w'), ensure_ascii=False, indent=1, default=str)
    ok = sum(1 for _, o, _ in RES if o)
    print(f'== {ok}/{len(RES)} PASS ==')
    sys.exit(0 if ok == len(RES) else 1)

asyncio.run(main())
