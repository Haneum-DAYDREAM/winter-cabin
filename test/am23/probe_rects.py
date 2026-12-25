"""am23 probe — HUD 버튼(getBoundingClientRect) · 목록 헤더 측정용 (수정 전/후 비교)"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8395
TAG = sys.argv[1] if len(sys.argv) > 1 else 'before'
URL = f'http://127.0.0.1:{PORT}/?noadm=1'
CFG = [{"nickname": "concert_2026", "species": "on"}, {"nickname": "birthday_2026", "species": "on"}, {"nickname": "edit_public_2026", "species": "on"},
       {"nickname": "popcorn_2026", "species": "off"}, {"nickname": "group_dance_2026", "species": "off"}, {"nickname": "anon_ball_2026", "species": "off"}]
BR_ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required']
FAKE_WS = """
(() => {
  const Real = window.WebSocket;
  const F = { sent: [], inst: null };
  window.__fakeWS = F;
  function Fake(url) {
    this.url = url; this.readyState = 0; F.inst = this;
    const self = this;
    setTimeout(() => {
      self.readyState = 1;
      if (self.onopen) { try { self.onopen({}); } catch (e) {} }
      setTimeout(() => {
        self._emit({ event: 'phx_reply', ref: 'join', payload: { status: 'ok', response: {} } });
        self._emit({ event: 'presence_state', payload: {} });
      }, 40);
    }, 20);
  }
  Fake.prototype.send = function (s) { try { const o = JSON.parse(s); if (o && o.event === 'broadcast' && o.payload && o.payload.event === 'pos') return; F.sent.push(o); if (F.sent.length > 200) F.sent.splice(0, F.sent.length - 200); } catch (e) {} };
  Fake.prototype.close = function () { this.readyState = 3; if (this.onclose) { try { this.onclose({}); } catch (e) {} } };
  Fake.prototype.addEventListener = function () {};
  Fake.prototype.removeEventListener = function () {};
  Fake.prototype._emit = function (m) { if (this.onmessage) { try { this.onmessage({ data: JSON.stringify(m) }); } catch (e) {} } };
  window.WebSocket = function (url, proto) {
    if (String(url).indexOf('winter-rt-relay') >= 0) return new Fake(url);
    return proto === undefined ? new Real(url) : new Real(url, proto);
  };
  window.WebSocket.CONNECTING = 0; window.WebSocket.OPEN = 1; window.WebSocket.CLOSING = 2; window.WebSocket.CLOSED = 3;
})();
"""

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
threading.Thread(target=serve, daemon=True).start()

async def prep(ctx, nick='QA점검용'):
    pg = await ctx.new_page()
    errs, cerr, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text[:120]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url[:100]}') if r.status >= 400 else None)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(FAKE_WS)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'):
        await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', nick)
        await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#update-notice-modal.open'):
        await pg.evaluate("() => document.getElementById('un-ok').click()")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    if await pg.is_visible('#xmas-hour-banner'):
        await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)
    for _ in range(30):
        if await pg.evaluate("() => window.__WT.rt && window.__WT.rt().joined"): break
        await pg.wait_for_timeout(250)
    for _ in range(8):
        st = await pg.evaluate("() => ({ n: !!(document.getElementById('update-notice-modal') && document.getElementById('update-notice-modal').classList.contains('open')), intro: !!(window.__WT && window.__WT.state && window.__WT.state.intro), started: !!(window.__WT && window.__WT.state && window.__WT.state.started) })")
        if st['n']:
            await pg.evaluate("() => document.getElementById('un-ok').click()"); await pg.wait_for_timeout(350); continue
        if st['intro'] or not st['started']:
            await pg.evaluate("() => { if (window.__wcEnter) window.__wcEnter(); }"); await pg.wait_for_timeout(700); continue
        break
    await pg.wait_for_timeout(1500)
    return pg, errs, cerr, bad

MEASURE = """() => {
  const one = (id) => {
    const el = document.getElementById(id); if (!el) return null;
    const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    return { id, show: el.classList.contains('show'), text: el.textContent.trim(),
      rect: { x: +r.x.toFixed(2), y: +r.y.toFixed(2), w: +r.width.toFixed(2), h: +r.height.toFixed(2) },
      css: { display: cs.display, padding: cs.padding, border: cs.borderWidth, fontSize: cs.fontSize, fontWeight: cs.fontWeight,
        lineHeight: cs.lineHeight, gap: cs.gap, fontFamily: cs.fontFamily.slice(0, 40), boxSizing: cs.boxSizing, letterSpacing: cs.letterSpacing } };
  };
  return ['tt-open-btn', 'skate-btn', 'lightstick-btn', 'snow-draw-btn'].map(one);
}"""

async def main():
    out = {}
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=BR_ARGS)
        for label, vp in [('mobile', {'width': 390, 'height': 844}), ('desktop', {'width': 1280, 'height': 800})] + ([('w360', {'width': 360, 'height': 800}), ('w320', {'width': 320, 'height': 700})] if TAG == 'narrow' else []):
            ctx = await br.new_context(viewport=vp, device_scale_factor=2 if label == 'mobile' else 1, is_mobile=(label == 'mobile'), has_touch=(label == 'mobile'))
            pg, errs, cerr, bad = await prep(ctx)
            await pg.wait_for_timeout(1200)
            out[label] = {'buttons': await pg.evaluate(MEASURE)}
            # 목록 헤더 측정
            await pg.evaluate("() => window.__WT.openList('all')")
            await pg.wait_for_timeout(500)
            out[label]['listhead'] = await pg.evaluate("""() => {
              const lh = document.querySelector('#list .list-head'); const card = document.querySelector('#list .list-card');
              const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return { x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1), r: +r.right.toFixed(1), b: +r.bottom.toFixed(1) }; };
              const h2 = lh.querySelector('h2'), p = lh.querySelector('p'), x = lh.querySelector('#list-close'), w = lh.querySelector('#list-btn-write');
              return { card: box(card), head: box(lh), h2: box(h2), p: box(p), close: box(x), write: box(w),
                headScrollW: lh.scrollWidth, headClientW: lh.clientWidth, cardScrollW: card.scrollWidth, cardClientW: card.clientWidth,
                writeText: w ? w.textContent.trim() : null };
            }""")
            await pg.evaluate("() => document.getElementById('list-close').click()")
            out[label]['err'] = {'pageerror': len(errs), 'console_error': len(cerr), 'http_bad': len(bad)}
            if errs or cerr or bad: out[label]['errDetail'] = {'e': errs[:3], 'c': cerr[:5], 'b': bad[:5]}
            await ctx.close()
        await br.close()
    path = f'{ROOT}/test/am23/probe_{TAG}.json'
    json.dump(out, open(path, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

asyncio.run(main())
