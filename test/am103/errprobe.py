import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8609
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
class Srv:
    def __init__(self,port):
        http.server.ThreadingHTTPServer.allow_reuse_address=True
        self.h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=ROOT))
        threading.Thread(target=self.h.serve_forever,daemon=True).start(); time.sleep(0.4)
async def main():
    Srv(PORT); errs=[]
    async with async_playwright() as p:
        br=await launch(p); ctx=await br.new_context(viewport={'width':800,'height':600}, timezone_id='Asia/Seoul')
        pg=await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append('PE: '+str(e)[:300]))
        pg.on('console', lambda m: errs.append('CE: '+m.text[:200]) if m.type=='error' else None)
        async def route(rq, request):
            u=request.url; m=request.method
            if '/rest/v1/' not in u: await rq.continue_(); return
            await rq.fulfill(status=200 if m=='GET' else 201, body=(json.dumps(CFG) if 'kind=eq.config' in u else ('[]' if m=='GET' else '')), headers={'content-type':'application/json'})
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam103err');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270103am104', wait_until='load', timeout=120000)
        await pg.wait_for_timeout(6000)
        print('WT?', await pg.evaluate("() => typeof window.__WT"))
        try:
            await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e: print('intro skip', str(e)[:80])
        await pg.wait_for_timeout(4000)
        print('ready', await pg.evaluate("() => (window.__WT ? window.__WT.ready : 'noWT')"))
        print('errs', errs[:6])
        await br.close()
asyncio.run(main())
