import sys, asyncio, json, os, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am58')
from am58_util import *
from PIL import Image

OWNER = 'omxdw1bhwqkcvsr26'
SH = '/workspace/tmp_am58/shots/'
os.makedirs(SH, exist_ok=True)


async def run(p, vp, mobile, tag):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp=vp, mobile=mobile, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1900)
    await pg.evaluate("""() => { const W=window.__WT; W.hongPut(-16.4, 4.4); W.yoonPut(-13.4, 4.2);
        W.atticSeed(-42.6, 16.6, 1.5708); W.view.yaw=1.5708; W.view.pitch=0.24; W.view.dist=(window.innerWidth/window.innerHeight<0.72)?15.5:12.2; W.view.target.set(-42.6, 221.2, 16.6); }""")
    await pg.wait_for_timeout(600)
    await pg.screenshot(path=SH + tag + '_00_before.png')
    r = await pg.evaluate("() => window.__WT.jjimEgg('ceo')")
    st0 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return {active:s.active, phase:s.phase, dashT:s.dashT, backT:s.backT, pathL:s.pathL, pathPts:s.pathPts, cam:s.cam, camSaved:s.camSaved, camTarget:s.camTarget, from:s.from, to:s.to}; }")
    print(tag, 'st0', json.dumps(st0, ensure_ascii=False), flush=True)
    # step until crack
    dT = st0['dashT']
    n = int(dT * 60) + 2
    await pg.evaluate("(n) => window.__WT.debugStep(n, 1/60)", n)
    await pg.wait_for_timeout(150)
    st1 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return {active:s.active, phase:s.phase, t:s.t, cracked:s.cracked, cam:s.cam, camPos:s.camPos, player:s.player, hong:{say:s.hong.say, eggT:s.hong.eggT}, my:s.myBubbles}; }")
    print(tag, 'crack', json.dumps(st1, ensure_ascii=False), flush=True)
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=SH + tag + '_01_crack.png')
    # mid dash shot: redo? skip. step to end
    await pg.evaluate("() => window.__WT.debugStep(240, 1/60)")
    await pg.wait_for_timeout(150)
    st2 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return {active:s.active, phase:s.phase, player:s.player, from:s.from, cam:s.cam, camSaved:s.camSaved, camBackT:s.camBackT}; }")
    print(tag, 'end', json.dumps(st2, ensure_ascii=False), flush=True)
    await pg.evaluate("() => window.__WT.debugStep(60, 1/60)"); await pg.wait_for_timeout(150)
    st3 = await pg.evaluate("() => { const s=window.__WT.jjimEggState(); return {active:s.active, cam:s.cam, camSaved:s.camSaved, camBackT:s.camBackT}; }")
    print(tag, 'restored', json.dumps(st3, ensure_ascii=False), flush=True)
    await pg.screenshot(path=SH + tag + '_02_after.png')
    print(tag, 'ERRS', errs[:3], cerrs[:3], bad[:3], flush=True)
    await ctx.close(); await br.close()


async def main():
    serve()
    p = await async_playwright().start()
    await run(p, {'width': 390, 'height': 844}, True, 'portrait')
    await run(p, {'width': 1280, 'height': 800}, False, 'desktop')
    await p.stop()

asyncio.run(main())
