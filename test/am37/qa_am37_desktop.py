"""am37 보조 검증 — 데스크톱(1280×800) 마우스 클릭으로 모달 포커스 · 토글 동작 + 스크린샷"""
import os, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8438; OUT=f'{ROOT}/test/am37/qa_local'; os.makedirs(OUT, exist_ok=True)
URL=f'http://127.0.0.1:{PORT}/?v=20261227am37'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address=True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1',PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass
async def main():
    threading.Thread(target=serve, daemon=True).start()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-watchdog','--disable-gpu-process-crash-limit'])
        ctx = await br.new_context(viewport={'width':1280,'height':800}); pg = await ctx.new_page()
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.route('**/rest/v1/**', lambda r,q: r.fulfill(status=201, body='', headers={'content-type':'application/json'}) if q.method in ('POST','PATCH','DELETE') else r.continue_())
        await pg.add_init_script(WS_BLOCK)
        await pg.goto(URL, wait_until='load', timeout=180000); await pg.wait_for_timeout(2500)
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if (m) m.classList.remove('open'); }")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { const W=window.__WT; for (let i=0;i<5;i++) W.atticBedTap(); }"); await pg.wait_for_timeout(300)
        print('focused:', await pg.evaluate("() => document.activeElement && document.activeElement.id"))
        await pg.screenshot(path=f'{OUT}/desktop_modal.png')
        await pg.fill('#admin-pw-input', '승이짱'); await pg.click('#admin-pw-ok'); await pg.wait_for_timeout(700)
        print('panel:', await pg.evaluate("() => ({on: document.getElementById('admin-panel').classList.contains('on'), txt: document.getElementById('admin-taeyang-toggle').textContent})"))
        await pg.screenshot(path=f'{OUT}/desktop_panel.png')
        await pg.click('#admin-taeyang-toggle'); await pg.wait_for_timeout(300)
        a = await pg.evaluate("() => ({txt: document.getElementById('admin-taeyang-toggle').textContent, en: window.__WT.taeyangEnabled(), vis: !!window.__WT.taeyang.root.visible})")
        await pg.click('#admin-taeyang-toggle'); await pg.wait_for_timeout(600)
        b = await pg.evaluate("() => ({txt: document.getElementById('admin-taeyang-toggle').textContent, en: window.__WT.taeyangEnabled(), vis: !!window.__WT.taeyang.root.visible})")
        print('desktop toggle:', json.dumps([a, b], ensure_ascii=False), 'errs:', errs)
        await ctx.close(); await br.close()
asyncio.run(main())
