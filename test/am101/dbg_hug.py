import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8621; LVER = '20270102am101'
async def main():
    serve(PORT)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 1000, 'height': 700}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page()
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101ebg');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(80):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2200)
        out = await pg.evaluate("""() => {
          const W = window.__WT.am101; const B = W.hugBlocked;
          const pts = [];
          for (let x = -26; x <= 26; x += 0.9) for (let z = -18; z <= 18; z += 0.9) { if (!B(x, z, 0.30)) pts.push([x, z]); }
          let pairs = 0, nullCount = 0, badCount = 0, worstBig = 0, ok = null;
          for (let i = 0; i < pts.length && !ok; i++) for (let j = 0; j < pts.length && !ok; j++) {
            const s = pts[i], pl = pts[j]; const d = Math.hypot(s[0]-pl[0], s[1]-pl[1]);
            if (d < 2.2 || d > 4.2) continue;
            const ux = (s[0]-pl[0])/d, uz = (s[1]-pl[1])/d; const ex = pl[0]+ux*0.86, ez = pl[1]+uz*0.86;
            if (B(ex, ez, 0.30)) continue;
            let sb = false; for (let t=0.05;t<=0.95;t+=0.05) { if (B(s[0]+(ex-s[0])*t, s[1]+(ez-s[1])*t, 0.26)) { sb = true; break; } }
            if (!sb) continue; pairs++;
            const pb = W.hugPathBuild(s[0], s[1], ex, ez);
            if (!pb) { nullCount++; continue; }
            if (pb.bad > 0) { badCount++; continue; }
            if (pb.worst > 0.5) { worstBig++; continue; }
            ok = { s, p: pl, e: [+ex.toFixed(2), +ez.toFixed(2)], pb };
          }
          return { free: pts.length, pairs, nullCount, badCount, worstBig, ok };
        }""")
        print('OUT', json.dumps(out, ensure_ascii=False)[:700])
        await ctx.close(); await br.close()
asyncio.run(main())
