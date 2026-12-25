import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8373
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
  const STEP = 0.25, X0 = 18, X1 = 84, Z0 = -92, Z1 = -42;
  const nx = Math.round((X1 - X0) / STEP), nz = Math.round((Z1 - Z0) / STEP);
  const FRX = 33.0 * 1.19, FRZ = 21.0 * 1.19, FCX = -3.0, FCZ = -44.5;   // 울타리 타원(FENCE_K 1.19)
  const fenceIn = (x, z) => Math.hypot((x - FCX) / FRX, (z - FCZ) / FRZ) <= 1.0 + 0.35 / 30; // +0.35m 여유
  const inWalk = (x, z) => Math.hypot(x, z + 4) <= 92;
  const grid = new Uint8Array(nx * nz);   // 1 = blocked
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x = X0 + (i + 0.5) * STEP, z = Z0 + (j + 0.5) * STEP;
    grid[j * nx + i] = (B(x, z, 1) || fenceIn(x, z) || !inWalk(x, z)) ? 1 : 0;
  }
  function largest(g, nx, nz, jOffset, jMax) {
    jMax = jMax == null ? nz : jMax;
    let best = null; const heights = new Int32Array(nx);
    for (let j = 0; j < jMax; j++) {
      for (let i = 0; i < nx; i++) heights[i] = g[(jOffset + j) * nx + i] ? 0 : heights[i] + 1;
      const stack = [];
      for (let i = 0; i <= nx; i++) {
        const h = i < nx ? heights[i] : 0;
        while (stack.length && heights[stack[stack.length - 1]] >= h) {
          const top = stack.pop(); const hh = heights[top];
          const left = stack.length ? stack[stack.length - 1] + 1 : 0;
          const wid = i - left;
          if (hh > 0 && wid > 0 && (!best || hh * wid > best.area)) best = { area: hh * wid, i0: left, i1: i - 1, j1: j + jOffset, j0: j - hh + jOffset };
        }
        stack.push(i);
      }
    }
    if (!best) return null;
    const r = { x0: +(X0 + best.i0 * STEP).toFixed(2), x1: +(X0 + (best.i1 + 1) * STEP).toFixed(2), z0: +(Z0 + best.j0 * STEP).toFixed(2), z1: +(Z0 + (best.j1 + 1) * STEP).toFixed(2) };
    r.w = +(r.x1 - r.x0).toFixed(2); r.d = +(r.z1 - r.z0).toFixed(2); r.areaM2 = +(r.w * r.d).toFixed(1);
    return r;
  }
  const out = { freeAll: largest(grid, nx, nz) };
  // candidates by south edge
  for (const z1 of [-50.0, -52.0, -53.75, -55.0, -56.0]) {
    const j1 = Math.round((z1 - Z0) / STEP);
    const r = largest(grid, nx, nz, 0, j1); out['south' + z1] = r;
  }
  // candidates by north edge
  for (const z0 of [-66, -70, -74, -78, -82]) {
    const j0 = Math.round((z0 - Z0) / STEP);
    const r = largest(grid, nx, nz, j0, nz - j0);
    if (r) { const d = r.z1 - r.z0; r.z0 = z0; r.z1 = +(z0 + d).toFixed(2); r.d = +d.toFixed(2); r.areaM2 = +(r.w * d).toFixed(1); }
    out['north' + z0] = r;
  }
  // free ratio of proposed rects (probe areas we consider)
  const testRects = [
    { name:'A_south5375', x0:33.5, x1:59.75, z0:-74, z1:-53.75 },
    { name:'B_big', x0:33.5, x1:66, z0:-72, z1:-53.75 },
    { name:'C_cur', x0:35, x1:56, z0:-68.5, z1:-49.6 },
  ];
  out.ratios = testRects.map(rc => { let tot=0, free=0; for (let j=0;j<nz;j++) for (let i=0;i<nx;i++){ const x=X0+(i+0.5)*STEP, z=Z0+(j+0.5)*STEP; if (x>=rc.x0&&x<=rc.x1&&z>=rc.z0&&z<=rc.z1){ tot++; if(!grid[j*nx+i]) free++; } } return { name: rc.name, total: tot, free, freePct: +(100*free/tot).toFixed(1) }; });
  const map = [];
  for (let z = -86; z <= -44; z += 1) { let row = ''; for (let x = 18; x <= 84; x += 1) { const i = Math.floor((x - X0) / STEP), j = Math.floor((z - Z0) / STEP); row += grid[j * nx + i] ? '#' : '.'; } map.push(String(z).padStart(4) + ' ' + row); }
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
        open(f'{OUT}/rect_scan3.json','w').write(json.dumps(r, ensure_ascii=False, indent=1))
        for k in r:
            if k != 'map': print(k.upper(), json.dumps(r[k]))
        print('MAP')
        for line in r['map']: print(line)
        print('ERRS', errs[:3])
        await br.close()
asyncio.run(main())
