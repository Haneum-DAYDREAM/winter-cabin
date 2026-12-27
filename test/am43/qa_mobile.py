"""am43 모바일(390×844) 스모크 — 부팅·1층·2층·노래방 모달 열고 닫기·오류 0·4xx 0"""
import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:200] if detail else ''), flush=True)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 390, 'height': 844}, True)
        ok('mobile.boot', await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"))
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        st = await pg.evaluate("() => ({ c: window.__WT.taeyangState().floor, snackBtn: !!document.getElementById('ctx-snack') })")
        ok('mobile.cabin_ok', st['c'] == 'cabin', st)
        await to_attic(pg, 1500)
        await pg.wait_for_timeout(800)
        s2 = await pg.evaluate("() => ({ a: window.__WT.state.inAttic, ls: window.__WT.world.atticLightState(), frames: window.__WT.atticFrames().length, ch: window.__WT.karaokeChannels().length, tv: window.__WT.karaokeState().tv })")
        ok('mobile.attic_ok', s2['a'] is True and s2['frames'] == 11 and s2['ch'] == 10, {k: s2[k] for k in ('a', 'frames', 'ch')})
        ok('mobile.tv_video', s2['tv']['mapKind'] == 'video', s2['tv'])
        await pg.evaluate("() => window.__WT.openKaraoke()")
        await pg.wait_for_timeout(1200)
        km = await pg.evaluate("() => window.__WT.karaokeState()")
        ok('mobile.karaoke_open', km['open'] is True and km['modalOn'] is True, {k: km[k] for k in ('open', 'modalOn')})
        await pg.screenshot(path='test/am43/qa_shots/mobile_karaoke.png', timeout=45000)
        await pg.evaluate("() => window.__WT.closeKaraoke()")
        await pg.wait_for_timeout(600)
        kc = await pg.evaluate("() => window.__WT.karaokeState()")
        ok('mobile.karaoke_close', kc['open'] is False and kc['iframeSrc'] in ('about:blank', '', None), kc['iframeSrc'])
        try: await pg.screenshot(path='test/am43/qa_shots/mobile_attic.png', timeout=45000)
        except Exception as e: print('mobile shot err', str(e)[:60])
        ok('mobile.no_errors', not errs and not bad, f'errs={errs[:2]} bad={bad[:2]}')
        print('SUCCESS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        print('errs', errs[:4], 'cerrs', cerrs[:3], 'bad', bad[:4], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
