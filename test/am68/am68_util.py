import os, sys, json, asyncio, base64, threading, http.server, functools, time
os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu')
from playwright.async_api import async_playwright
from PIL import Image

ROOT = '/workspace/work/haneum-winter-cabin-git'
VER = '20261230am68'
PORT = 8518
DL = '/workspace/downloads/'
TMP = '/workspace/tmp_am68/'
os.makedirs(TMP, exist_ok=True)
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
CFG = [{"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"}]
OWNER_TEST = 'omxdw1bhwqkcvsr26'


def _mk_arcade_rows():
    rows = []
    def add(game, score, nick, owner, lvl, ts='2026-12-29T12:00:00Z'):
        base = game.replace('cabin_', '')
        sp = {'v': 1, 'game': game, 'score': score}
        if game.startswith('cabin_'): sp['venue'] = 'cabin'
        if base == 'galaga': sp.update({'wave': lvl, 'combo': 0})
        elif base == 'pacman': sp.update({'stage': lvl, 'cookies': 120 + lvl * 10, 'ghosts': lvl})
        else: sp.update({'stars': lvl, 'meters': score // 10})
        rows.append({'id': f'arc_{game}_{nick}_{score}', 'nickname': nick[:12], 'species': json.dumps(sp), 'owner_id': owner, 'scarf': score, 'created_at': ts})
    gal = [(48200, '한음이바라기', 'o_a1', 4), (39100, '밤비즈1호', 'o_a2', 4), (27450, '별똥별', 'o_a3', 3), (21000, '겨울사슴', 'o_a4', 3),
           (15800, '코코아', 'o_a5', 2), (9800, '트리요정', 'o_a6', 2), (7400, '루돌프', 'o_a7', 2), (5200, '밤비즈2호', 'o_a8', 1),
           (3900, '눈사람', 'o_a9', 1), (2100, '산타', 'o_a10', 1), (1200, '첫눈', 'o_a11', 1), (30000, '승이(테스트)', OWNER_TEST, 3), (500, '승이(테스트)', OWNER_TEST, 1)]
    for sc, nk, ow, lv in gal: add('galaga', sc, nk, ow, lv)
    pac = [(18600, '쿠키몬스터', 'o_b1', 6), (12400, '유령사냥꾼', 'o_b2', 4), (8300, '와카와카', 'o_b3', 3), (4100, '미로탐험가', 'o_b4', 2), (1900, '파워펠렛', 'o_b5', 1)]
    for sc, nk, ow, lv in pac: add('pacman', sc, nk, ow, lv)
    jmp = [(22800, '점프왕', 'o_c1', 14), (19400, '하늘사슴', 'o_c2', 11), (15100, '별수집가', 'o_c3', 9), (12700, '런너', 'o_c4', 7), (9900, '뛰어', 'o_c5', 5), (8400, '뿌뇨', 'o_c6', 4)]
    for sc, nk, ow, lv in jmp: add('jump', sc, nk, ow, lv)
    cgal = [(12500, '오두막갤러그왕', 'o_cg1', 5), (7300, '오두막손님', 'o_cg2', 2), (4100, '갤러그초보', 'o_cg3', 1), (30000, '승이(테스트)', OWNER_TEST, 6)]
    cpac = [(9800, '오두막팩맨왕', 'o_cp1', 3), (5600, '쿠키사냥꾼', 'o_cp2', 2), (1200, '승이(테스트)', OWNER_TEST, 1)]
    cjmp = [(15500, '오두막도약왕', 'o_cj1', 9), (6400, '오두막노루', 'o_cj2', 4), (2200, '한걸음', 'o_cj3', 1)]
    for sc, nk, ow, lv in cgal: add('cabin_galaga', sc, nk, ow, lv)
    for sc, nk, ow, lv in cpac: add('cabin_pacman', sc, nk, ow, lv)
    for sc, nk, ow, lv in cjmp: add('cabin_jump', sc, nk, ow, lv)
    rows.sort(key=lambda r: -r['scarf'])
    return rows


ARCADE_ROWS = _mk_arcade_rows()

_SRV = {}
def serve(port=PORT):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
        threading.Thread(target=h.serve_forever, daemon=True).start()
        _SRV[port] = h
        time.sleep(0.5)
    except OSError:
        pass

async def launch(p):
    return await p.chromium.launch(args=ARGS)


class ArcadeMock:
    """arcade_score GET 동작을 시나리오별로 바꾼다.
       mode: 'ok'(ARCADE_ROWS 200) | 'empty'([] 200) | 'stall'(응답 없음) | 'err500' | 'abort'(네트워크 실패)
             'slow'(delay 초 뒤 ok)"""
    def __init__(self):
        self.mode = 'ok'
        self.delay = 0.0
        self.rows = ARCADE_ROWS
        self.gets = 0
        self.posts = []

    async def route(self, route, request):
        try:
            await self._route(route, request)
        except Exception:
            pass

    async def _route(self, route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            self.posts.append(u)
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.arcade_score' in u:
            self.gets += 1
            m = self.mode
            if m == 'stall':
                await asyncio.sleep(30)
                return
            if m == 'err500':
                await route.fulfill(status=500, body='{"message":"boom"}', headers={'content-type': 'application/json'})
                return
            if m == 'abort':
                await route.abort()
                return
            if m == 'slow':
                await asyncio.sleep(self.delay)
            body = json.dumps([] if m == 'empty' else self.rows)
            await route.fulfill(status=200, body=body, headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()


async def open_page(br, vp=None, mobile=False, owner=OWNER_TEST, nick='승이(테스트)', query='', mock=None, extra_init=None):
    kw = dict(viewport=vp or {'width': 1280, 'height': 800})
    if mobile:
        kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    pg.set_default_timeout(120000)
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    mock = mock or ArcadeMock()
    await pg.route('**/rest/v1/**', mock.route)
    await pg.add_init_script(WS_BLOCK)
    if extra_init:
        await pg.add_init_script(extra_init)
    if owner:
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(owner))
    url = f'http://127.0.0.1:{PORT}/index.html?{query}v={VER}' if query else f'http://127.0.0.1:{PORT}/index.html?v={VER}'
    await pg.goto(url, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick)
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(600)
    try:
        await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    except Exception:
        pass
    return ctx, pg, errs, cerrs, bad, mock
