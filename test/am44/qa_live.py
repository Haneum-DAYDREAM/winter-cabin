import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
PASS=[]; FAIL=[]
def ok(n,c,d=''):
    (PASS if c else FAIL).append(n); print(('PASS ' if c else 'FAIL ')+n+(' | '+str(d)[:200] if d else ''), flush=True)
async def main():
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width':480,'height':360})
        await ctx.add_init_script("try{localStorage.setItem('wc_owner_id_v1','omxdw1bhwqkcvsr26');localStorage.setItem('wc_taeyang_on_v2','1');}catch(e){}")
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(url('live', VER, PORT), wait_until='load', timeout=180000)
        await pg.wait_for_timeout(3000)
        try:
            if await pg.is_visible('#intro-nick'): await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(2500)
        for _ in range(40):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(800)
        ok('live.ready', await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"))
        ok('live.cache_buster', await pg.evaluate("() => [...document.scripts].some(s => (s.src||'').includes('v=20261228am44'))"))
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        st = await pg.evaluate("""() => ({mood: window.__WT.atticMood(), beds: window.__WT.atticBedsInfo().length, gal: window.__WT.atticGallery().scales.length,
          ch: window.__WT.karaokeChannels().length, stealth: window.__WT.stealthState(), ice: window.__WT.iceCreamInfo(), adminPanel: typeof document.getElementById('admin-panel'),
          frames: window.__WT.atticFrames()})""")
        ok('live.attic_mood', 0.78 <= st['mood']['exposure'] <= 0.88 and st['mood']['skyDimK'] < 0.3, st['mood']['exposure'])
        ok('live.bed1', st['beds'] == 1, st['beds'])
        ok('live.frames11', st['gal'] == 11, st['gal'])
        ok('live.frame_fire_moved', abs(st['frames'][3]['x'] - 2.9) < 0.2, st['frames'][3])
        ok('live.karaoke_cartoon', st['ch'] == 1, st['ch'])
        ok('live.stealth_gate', st['stealth']['allowed'] is True and st['stealth']['btn']['on'], st['stealth'])
        ok('live.icecream', st['ice'] is not None, st['ice'])
        ok('live.admin_panel_removed', st['adminPanel'] == 'undefined', st['adminPanel'])
        ok('live.no_errors', len(errs) == 0, errs[:2])
        print('RESULT PASS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
