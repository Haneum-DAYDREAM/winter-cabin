# -*- coding: utf-8 -*-
import os, sys, json, asyncio
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am109')
from smoke import *

async def main():
    Srv(PORT)
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page()
        ready, errs = await boot(pg, PORT, VER)
        print('ready', ready, 'errs', errs[:8])
        await pg.evaluate("() => { const W=window.__WT; try{ window.__enterCabinForGame(); }catch(e){}; }")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const W=window.__WT; const w=W.world; if (w.atticRoom) { w.atticRoom.visible = true; W.state.inAttic = true; W.state.inCabin = true; } const AY = w.atticOriginY || 220; W.player.pos.set(-47.2, AY+0.04, 12.4); W.player.baseY = AY+0.04; try{W.deer.root.position.copy(W.player.pos);}catch(e){} }")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { const W=window.__WT; W.qaSetView(0.5, 0.12, 9); }")
        await pg.wait_for_timeout(900)
        await pg.screenshot(path=f'{OUT}/_probe_dome_now.png')
        # closer look at signs
        await pg.evaluate("() => { const W=window.__WT; const w=W.world; const AY = w.atticOriginY || 220; W.player.pos.set(-44.0, AY+0.04, 12.2); W.player.baseY = AY+0.04; try{W.deer.root.position.copy(W.player.pos);}catch(e){} W.qaSetView(Math.PI*0.5, 0.05, 6.0); }")
        await pg.wait_for_timeout(900)
        await pg.screenshot(path=f'{OUT}/_probe_dome_close.png')
        info = await pg.evaluate("""() => { const W=window.__WT; const r=W.world.atticJjimRooms; const out=[]; r.group.traverse(o=>{ if(o.isMesh && o.geometry && o.geometry.parameters && o.geometry.parameters.height===0.55){ out.push({vis:o.visible, matType:o.material.type, side:o.material.side, transparent:o.material.transparent, opacity:o.material.opacity, hasMap:!!o.material.map, depthTest:o.material.depthTest, renderOrder:o.renderOrder, wp: o.getWorldPosition(new (o.position.constructor)()).toArray() }); }}); return out; }""")
        print(json.dumps(info, ensure_ascii=False))
        await br.close()
asyncio.run(main())
