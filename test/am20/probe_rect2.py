import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8372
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
  const W = window.__WT; const B = W.snowDrawBlockedAt;
  const STEP = 0.25, X0 = 18, X1 = 80, Z0 = -95, Z1 = -40;
  const nx = Math.round((X1 - X0) / STEP), nz = Math.round((Z1 - Z0) / STEP);
  const inWalk = (x, z) => (Math.hypot(x, z + 4) <= 92) || (Math.hypot(x - 64, z + 37) <= 38);
  const grid = new Uint8Array(nx * nz);   // 1 = blocked (incl. outside walk)
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x = X0 + (i + 0.5) * STEP, z = Z0 + (j + 0.5) * STEP;
    grid[j * nx + i] = (B(x, z, 1) || !inWalk(x, z)) ? 1 : 0;
  }
  // largest all-free rectangle
  function largest(g, nx, nz) {
    let best = null; const heights = new Int32Array(nx);
    for (let j = 0; j < nz; j++) {
      for (let i = 0; i < nx; i++) heights[i] = g[j * nx + i] ? 0 : heights[i] + 1;
      const stack = [];
      for (let i = 0; i <= nx; i++) {
        const h = i < nx ? heights[i] : 0;
        while (stack.length && heights[stack[stack.length - 1]] >= h) {
          const top = stack.pop(); const hh = heights[top];
          const left = stack.length ? stack[stack.length - 1] + 1 : 0;
          const wid = i - left;
          if (hh > 0 && wid > 0 && (!best || hh * wid > best.area)) best = { area: hh * wid, i0: left, i1: i - 1, j1: j, j0: j - hh };
        }
        stack.push(i);
      }
    }
    if (!best) return null;
    const r = { x0: +(X0 + best.i0 * STEP).toFixed(2), x1: +(X0 + (best.i1 + 1) * STEP).toFixed(2), z0: +(Z0 + best.j0 * STEP).toFixed(2), z1: +(Z0 + (best.j1 + 1) * STEP).toFixed(2) };
    r.w = +(r.x1 - r.x0).toFixed(2); r.d = +(r.z1 - r.z0).toFixed(2); r.areaM2 = +(r.w * r.d).toFixed(1);
    return r;
  }
  const freeAll = largest(grid, nx, nz);
  // largest rect that keeps the current visible west edge (x<=35) ... alternatives: rects with given north edge z0
  const out = { freeAll };
  for (const z0 of [-70, -74, -78, -80, -82, -84]) {
    const j0 = Math.round((z0 - Z0) / STEP);
    const sub = grid.slice(j0 * nx); const r = largest(sub, nx, nz - j0);
    if (r) { r.z0 = z0; r.z1 = +(z0 + (r.z1 - Z0) * -1 + Z0).toFixed(2); r.z1 = r.z0 + r.d; }
    out['top' + z0] = r;
  }
  // largest rect with south edge z1 = -49.6 (current)
  {
    const j1 = Math.round((-49.6 - Z0) / STEP);
    const sub = grid.slice(0, j1 * nx); const r = largest(sub, nx, j1);
    out.south496 = r;
  }
  // if margin to blocked cells required: erode by 0.5m (2 cells)
  const er = new Uint8Array(nx * nz);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    let b = 0; for (let dj = -2; dj <= 2 && !b; dj++) for (let di = -2; di <= 2; di++) { const jj = j + dj, ii = i + di; if (jj < 0 || jj >= nz || ii < 0 || ii >= nx || grid[jj * nx + ii]) { b = 1; break; } }
    er[j * nx + i] = b;
  }
  out.freeAllEroded05 = largest(er, nx, nz);
  // ASCII map incl walk boundary (W)
  const map = [];
  for (let z = -90; z <= -42; z += 1) { let row = ''; for (let x = 18; x <= 80; x += 1) { const i = Math.floor((x - X0) / STEP), j = Math.floor((z - Z0) / STEP); row += grid[j * nx + i] ? '#' : '.'; } map.push(String(z).padStart(4) + ' ' + row); }
  out.map = map;
  return out;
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
        open(f'{OUT}/rect_scan2.json','w').write(json.dumps(r, ensure_ascii=False, indent=1))
        for k in r:
            if k != 'map': print(k.upper(), json.dumps(r[k]))
        print('MAP')
        for line in r['map']: print(line)
        # far aerial shot (no HUD overlay via clipping? just screenshot)
        await pg.evaluate("() => { const W=window.__WT; W.teleport(45,-62); W.view.yaw=0; W.view.pitch=1.3; W.view.dist=130; W.snapCamera(); }")
        await pg.wait_for_timeout(1200); await pg.screenshot(path=f'{OUT}/aerial_far.png', timeout=60000)
        print('ERRS', errs[:3])
        await br.close()
asyncio.run(main())
