import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8371
OUT = f'{ROOT}/test/am20/probe'; os.makedirs(OUT, exist_ok=True)
URL = f'http://127.0.0.1:{PORT}/?v=20261225am19'
CFG = [{"nickname":"concert_2026","species":"on"},{"nickname":"birthday_2026","species":"on"},{"nickname":"edit_public_2026","species":"on"},{"nickname":"popcorn_2026","species":"off"},{"nickname":"group_dance_2026","species":"off"},{"nickname":"anon_ball_2026","species":"off"}]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h) as httpd: httpd.serve_forever()
    except OSError: pass

SCAN_JS = r"""
() => {
  const W = window.__WT; const w = W.world; const B = W.snowDrawBlockedAt;
  // 0.25m grid over a wide box around slot2: x 10..85, z -105..-35
  const X0 = 10, X1 = 85, Z0 = -105, Z1 = -35, STEP = 0.25;
  const nx = Math.round((X1 - X0) / STEP), nz = Math.round((Z1 - Z0) / STEP);
  const grid = new Uint8Array(nx * nz);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x = X0 + (i + 0.5) * STEP, z = Z0 + (j + 0.5) * STEP;
    grid[j * nx + i] = B(x, z, 1) ? 1 : 0;
  }
  // largest empty axis-aligned rectangle (histogram method)
  let best = null;
  const heights = new Int32Array(nx);
  for (let j = 0; j < nz; j++) {
    const js = j - 1;  // top of rect is j-1 (last blocked or previous)
    // heights: consecutive free cells ending at row j
    for (let i = 0; i < nx; i++) heights[i] = grid[j * nx + i] ? 0 : heights[i] + 1;
    const stack = [];
    for (let i = 0; i <= nx; i++) {
      const h = i < nx ? heights[i] : 0;
      while (stack.length && heights[stack[stack.length - 1]] >= h) {
        const top = stack.pop();
        const hh = heights[top];
        const left = stack.length ? stack[stack.length - 1] + 1 : 0;
        const wid = i - left;
        if (hh > 0 && wid > 0) {
          const area = hh * wid;
          if (!best || area > best.area) {
            best = { area, i0: left, i1: i - 1, j1: j, j0: j - hh };
          }
        }
      }
      stack.push(i);
    }
  }
  const rect = best ? {
    x0: +(X0 + best.i0 * STEP).toFixed(2), x1: +(X0 + (best.i1 + 1) * STEP).toFixed(2),
    z0: +(Z0 + best.j0 * STEP).toFixed(2), z1: +(Z0 + (best.j1 + 1) * STEP).toFixed(2),
    w: +((best.i1 - best.i0 + 1) * STEP).toFixed(2), d: +((best.j1 - best.j0 + 1) * STEP).toFixed(2),
  } : null;
  // also: largest rect that must overlap/contain current slot2 center region (to see best trade-off)
  // compression: scan several candidate widths and find widest for each — approximate via row/col runs
  // ascii map at 1m resolution for debugging (x 15..80, z -100..-35)
  const map = [];
  for (let z = -100; z <= -36; z += 1) {
    let row = '';
    for (let x = 15; x <= 80; x += 1) row += B(x, z, 1) ? '#' : '.';
    map.push(String(z).padStart(4) + ' ' + row);
  }
  const ck = w.birthdayCakePos;
  const cols = (w.colliders || []).filter(c => c.x > 20 && c.x < 85 && c.z > -100 && c.z < -35).map(c => c.type === 'circle' ? {t:'c', x:+c.x.toFixed(2), z:+c.z.toFixed(2), r:+c.r.toFixed(2), tag:(c.cake?'cake':'')+(c.fence?'fence':'')+(c.concert?'conc':'')} : {t:'b', x:+c.x.toFixed(2), z:+c.z.toFixed(2), hw:+c.hw.toFixed(2), hd:+c.hd.toFixed(2), rot:+(c.rot||0).toFixed(2), tag:(c.cake?'cake':'')+(c.fence?'fence':'')+(c.concert?'conc':'')});
  const fir = (w.firTreePts||[]).filter(p => p.x > 15 && p.x < 85 && p.z > -105 && p.z < -35).map(p => [+p.x.toFixed(1), +p.z.toFixed(1), +(p.s||0).toFixed(2)]);
  return { rect, cake: ck ? [ck.x, ck.y, ck.z] : null, cols, fir, map };
}
"""

async def main():
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        ctx = await br.new_context(viewport={'width':430,'height':932}); pg = await ctx.new_page()
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        async def _route(route, request):
            u = request.url
            if request.method in ('POST','DELETE','PATCH'): await route.fulfill(status=201, body='', headers={'content-type':'application/json'})
            elif 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type':'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u: await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'})
            else: await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.goto(URL, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', 'QA점검용'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        if await pg.is_visible('#xmas-hour-banner'): await pg.evaluate("() => window.__wcXmas.end('timer')"); await pg.wait_for_timeout(400)
        r = await pg.evaluate(SCAN_JS)
        open(f'{OUT}/rect_scan.json','w').write(json.dumps(r, ensure_ascii=False, indent=1))
        print('RECT', json.dumps(r['rect']))
        print('CAKE', r['cake'])
        print('COLS', json.dumps(r['cols'], ensure_ascii=False))
        print('FIR', json.dumps(r['fir']))
        print('MAP')
        for line in r['map']: print(line)
        # aerial shot centred near slot2
        await pg.evaluate("() => { const W=window.__WT; W.teleport(47,-58); W.view.yaw=0; W.view.pitch=1.25; W.view.dist=70; W.snapCamera(); }")
        await pg.wait_for_timeout(1000); await pg.screenshot(path=f'{OUT}/aerial_before.png', timeout=60000)
        print('ERRS', errs[:3])
        await br.close()
asyncio.run(main())
