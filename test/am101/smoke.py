import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8611
LVER = '20270102am101'
async def boot(p, vp=None, ua=None):
    serve(PORT)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    br = await launch(p)
    kw = dict(viewport=vp or {'width': 1280, 'height': 800}, timezone_id='Asia/Seoul', has_touch=((vp or {'width':1280})['width'] < 600))
    if ua: kw['user_agent'] = ua
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:400]))
    pg.on('console', lambda m: errs.append('CONSOLE: ' + m.text[:300]) if m.type == 'error' and 'VALIDATE_STATUS' not in m.text and 'net::ERR' not in m.text else None)
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101main01');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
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
    await pg.wait_for_timeout(800)
    return br, ctx, pg, errs

async def main():
    async with async_playwright() as p:
        br, ctx, pg, errs = await boot(p)
        E = pg.evaluate
        print('ERRS', json.dumps(errs[:8], ensure_ascii=False))
        st = await E("""() => ({
          hasAm101: !!window.__WT.am101, hasIce: !!window.__WT.iceFish,
          wish: window.__WT.wish.trees ? window.__WT.wish.trees().map(t=>({n:t.name,pos:t.pos,max:t.max})) : null,
          fish: window.__WT.iceFish ? window.__WT.iceFish.worldState() : null,
          snow: window.__WT.am101 ? window.__WT.am101.snowJokduri() : null,
          bg: window.__WT.am101 ? window.__WT.am101.browserGuide() : null,
          species: window.__WT.playerStyle ? window.__WT.playerStyle() : null,
        })""")
        print('STATE', json.dumps(st, ensure_ascii=False)[:3000])
        await ctx.close(); await br.close()
asyncio.run(main())
