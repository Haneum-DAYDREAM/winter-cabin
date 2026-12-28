import os, sys, json, asyncio, time
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
URL = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261229am53'
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = """(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"""

T0 = [time.time()]
async def main():
    T0[0] = time.time()
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send('Log.enable')
        await cdp.send('Runtime.enable')
        cdp.on('Runtime.exceptionThrown', lambda e: cerrs.append('EXC:' + json.dumps(e.get('exceptionDetails', {}), ensure_ascii=False)[:500]))
        cdp.on('Log.entryAdded', lambda ev: cerrs.append('CDP:' + json.dumps({k: ev.get('entry', {}).get(k) for k in ('level', 'text', 'url', 'lineNumber', 'source')}, ensure_ascii=False)[:300]))
        errs, cerrs, bad = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300] + ' || t=' + str(round(time.time() - T0[0], 1)) + ' || ' + (str(getattr(e, 'stack', ''))[:400])))
        pg.on('console', lambda m: cerrs.append(m.type + ':' + m.text[:300]) if m.type in ('error', 'warning') else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
        async def _route(route, request):
            u = request.url
            if '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("window.__errLog = []; window.addEventListener('error', function (e) { try { window.__errLog.push([String(e.message||''), String(e.filename||''), e.lineno||0, e.colno||0, e.error && e.error.stack ? String(e.error.stack).slice(0,300) : '']); } catch (_) {} }, true);")
        await pg.add_init_script("window.addEventListener('unhandledrejection', function (e) { try { window.__errLog.push(['REJ', String(e.reason && e.reason.stack || e.reason).slice(0,300)]); } catch (_) {} });")
        await pg.add_init_script("try { localStorage.setItem('wc_owner_id_v1','omxdw1bhwqkcvsr26'); } catch (e) {}")
        t0 = time.time()
        await pg.goto(URL + '?v=' + VER, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(3000)
        for i in range(120):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        print('loaded in', round(time.time() - t0, 1), 's', flush=True)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m){m.classList.remove('open'); m.style.display='none';} }")
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception:
            pass
        await pg.wait_for_timeout(2500)
        scr = await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))")
        print('SCRIPTS', scr, flush=True)
        info = await pg.evaluate("""() => { const W = window.__WT; const m = W.atticMood(); const st = W.stealthState(); const rc = W.recState(); const w = W.world;
            return { sky: m.sky, exposure: m.exposure, amb: w.roomAmbLight ? { hex: w.roomAmbLight.color.getHexString(), i: +w.roomAmbLight.intensity.toFixed(1) } : null, hearth: w.roomHearthGlow ? +w.roomHearthGlow.intensity.toFixed(2) : null,
              keep: W.remoteKeepMs(), stealth: { allowed: st.allowed, on: st.on, text: st.btn && st.btn.text }, rec: { allowed: rc.allowed, btn: rc.btn, pickMime: rc.pickMime }, admin: (() => { const a = document.getElementById('admin-panel'); return a ? { open: a.classList.contains('open'), on: a.classList.contains('on') } : null; })() }; }""")
        print('LIVE_INFO', json.dumps(info, ensure_ascii=False), flush=True)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
        print('STEALTH_OFF_TEXT', await pg.evaluate("() => document.getElementById('btn-stealth').textContent"), flush=True)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
        cab = await pg.evaluate("() => { const w = window.__WT.world; return { amb: w.roomAmbLight ? { hex: w.roomAmbLight.color.getHexString(), i: +w.roomAmbLight.intensity.toFixed(1) } : null, hearth: w.roomHearthGlow ? +w.roomHearthGlow.intensity.toFixed(2) : null, inCabin: !!window.__WT.state.inCabin }; }")
        print('LIVE_CABIN', json.dumps(cab), flush=True)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2200)
        dk = await pg.evaluate("""() => { const W = window.__WT; const cols = (W.atticColliders() || []).filter(function (c) { return c.x > 8 && c.x < 24 && c.z > 1 && c.z < 9; });
            return { desks: cols.map(function (c) { return c.type + ':' + c.x.toFixed(1) + ',' + c.z.toFixed(1); }), mon: (W.attMonitors ? W.attMonitors() : []).map(function (m) { return m.kind + '@' + m.deskZ.toFixed(1); }) }; }""")
        print('LIVE_DESKS', json.dumps(dk, ensure_ascii=False), flush=True)
        el = await pg.evaluate("() => window.__errLog || []")
        print('ERRLOC', json.dumps(el, ensure_ascii=False)[:1200], flush=True)
        print('RES', json.dumps(await pg.evaluate("() => performance.getEntriesByType('resource').filter(function(e){return e.initiatorType==='script'||e.name.indexOf('.js')>=0}).map(function(e){return e.name.split('/').pop()})"), ensure_ascii=False)[:600], flush=True)
        print('ERRORS', len(errs), errs[:5], 'CERRS', len(cerrs), cerrs[:5], 'BAD', bad[:5], flush=True)
        await br.close()
asyncio.run(main())
