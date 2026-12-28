import os, sys, json, asyncio, time
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
URL = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261228am51'
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        errs, cerrs, bad = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
        async def _route(route, request):
            u = request.url
            if '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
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
        print('SCRIPTS', await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))"), flush=True)
        s0 = await pg.evaluate("() => window.__WT.stealthState()")
        # #17 기본 투명 ON 시각 확인
        stv = await pg.evaluate("""() => { const d = window.__WT.deer; let n=0, op=0; d.root.traverse(o => { if(!o.material) return; const ms = Array.isArray(o.material)?o.material:[o.material];
            for (const m of ms) { if (!m || m.isSprite || m.isMeshBasicMaterial) continue; n++; if (m.transparent && (m.opacity == null ? 1 : m.opacity) <= 0.36) op++; } }); return { n, op }; }""")
        print('STEALTH default on:', s0.get('on'), 'allowed:', s0.get('allowed'), 'deer_mats', stv, flush=True)
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2200)
        info = await pg.evaluate("""() => ({ ver: [...document.scripts].map(s => s.src).filter(s => s.includes('main.js')),
            desk: window.__WT.attDesks(),
            mon: window.__WT.attMonitors().map(m => ({ k: m.kind, frames: m.frames, alive: m.alive, wave: m.wave })),
            mood: { e: window.__WT.atticMood().exposure, d: window.__WT.atticMood().skyDimK, L: window.__WT.atticMood().lights },
            castle: window.__WT.world.atticAlbumCastle ? { x: window.__WT.world.atticAlbumCastle.x, z: window.__WT.world.atticAlbumCastle.z, topY: +window.__WT.world.atticAlbumCastle.topY.toFixed(2) } : null,
            cols: window.__WT.atticColliders().filter(c => c.type==='box' && Math.abs(c.x + 4) < 0.05).length,
            gauto: window.__WT.galleryAutoState().interval.slice(0, 2),
            admin: (() => { const a = document.getElementById('admin-panel'); return { open: a.classList.contains('open'), on: a.classList.contains('on') }; })(),
            inAttic: window.__WT.state.inAttic,
            radio: (() => { try { return { totalSec: window.__wcBgm.radio().totalSec, hasWanna: window.__wcBgm.radio().order.some(t => /WANNA/i.test(t)) }; } catch (e) { return null; } })(),
        })""")
        print('LIVE_INFO', json.dumps(info, ensure_ascii=False)[:1400], flush=True)
        # 앨범 성 텍스처 실제 로딩 확인
        tex = await pg.evaluate("""() => { const g = window.__WT.world.atticAlbumCastle && window.__WT.world.atticAlbumCastle.group; if (!g) return null; let imgs = 0, loaded = 0, w = 0;
            g.traverse(o => { if (!o.material) return; const ms = Array.isArray(o.material) ? o.material : [o.material]; for (const m of ms) { if (m && m.map) { imgs++; const im = m.map.image; if (im && im.width > 0) { loaded++; w = Math.max(w, im.width); } } } });
            return { imgs, loaded, w }; }""")
        print('CASTLE_TEX', json.dumps(tex), flush=True)
        # 앨범 결제 상호작용(근처 컨텍스트 버튼 표시) 확인
        await pg.evaluate("() => window.__WT.atticSeed(-4, 9.4, 0)"); await pg.wait_for_timeout(900)
        ctxb = await pg.evaluate("() => { const b = document.getElementById('ctx-album'); return b ? { has: true, show: b.classList.contains('show'), lbl: b.querySelector('.lbl').textContent } : { has: false }; }")
        print('ALBUM_CTX', json.dumps(ctxb, ensure_ascii=False), flush=True)
        await pg.evaluate("() => { try { window.__WT.albumPay.click(); } catch(e){} }"); await pg.wait_for_timeout(300)
        ap = await pg.evaluate("() => window.__WT.albumPay.state()")
        print('ALBUM_PAY', json.dumps({k: ap[k] for k in ('step', 'yoonState')}, ensure_ascii=False), flush=True)
        # 다락방 나와서 광장 조명(누수 없음) 확인
        await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { try { window.__exitCabinForGame(); } catch(e){} }"); await pg.wait_for_timeout(1200)
        mo = await pg.evaluate("() => window.__WT.atticMood()")
        print('AFTER_OUT', json.dumps({'exposure': mo['exposure'], 'skyDimK': mo['skyDimK'], 'sky': mo['sky']}), flush=True)
        print('ERRORS', len(errs), errs[:5], 'CERRS', len(cerrs), cerrs[:5], 'BAD', bad[:5], flush=True)
        await br.close()
asyncio.run(main())
