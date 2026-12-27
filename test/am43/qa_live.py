"""am43 라이브 스모크 — GitHub Pages (haneum-daydream.github.io/winter-cabin/?v=20261227am43)"""
import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:220] if detail else ''), flush=True)

async def main():
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False, net='live')
        ok('live.ready', await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"))
        ok('live.cache_buster', await pg.evaluate("() => [...document.scripts].some(s => (s.src||'').includes('v=20261227am43'))"), '')
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        ok('live.paw_vol', await pg.evaluate("() => window.__WT.pawSfxVol()") == 0.5)
        await to_attic(pg, 1500)
        await pg.wait_for_timeout(800)
        st = await pg.evaluate("""() => { const W = window.__WT; return {
            ls: W.world.atticLightState(), frames: W.atticFrames().length, sign: W.world.atticTaeyangCorner.signFont, stickers: (W.world.atticTaeyangCorner.stickers||[]).length,
            pano: W.world.atticPanoramaWindow ? W.world.atticPanoramaWindow.userData.windowSize : null, mull: W.world.atticPanoramaWindow ? W.world.atticPanoramaWindow.userData.mullions : null,
            kara: W.karaokeState(), ch: W.karaokeChannels().length }; }""")
        ok('live.lights_am40', st['ls']['shelterLight'] == 3.5 and st['ls']['fillW'] == 0.8 and st['ls']['fireBase'] == 42 and st['ls']['fireLight2'] == 0, st['ls'])
        ok('live.frames_11', st['frames'] == 11, st['frames'])
        ok('live.sign_font', st['sign'] == 'Galmuri11' and st['stickers'] == 0, (st['sign'], st['stickers']))
        ok('live.pano', st['pano'] and st['pano'][1] == 4.8 and st['mull'] == 4, (st['pano'], st['mull']))
        ok('live.karaoke_10ch', st['ch'] == 10 and st['kara']['tv']['channel'] == 0 and st['kara']['tv']['mapKind'] == 'video', {k: st['kara']['tv'] for k in ('channel', 'mapKind', 'videoPaused')})
        ok('live.carol_playing', await pg.evaluate("() => window.__WT.atticCarol().playing") is True)
        ok('live.no_errors', not errs and not bad, f'errs={errs[:2]} bad={bad[:3]}')
        print('SUCCESS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        print('errs', errs[:4], 'cerrs', cerrs[:4], 'bad', bad[:6], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
