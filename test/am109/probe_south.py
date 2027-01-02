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
        await pg.evaluate("""() => { const W=window.__WT; try { window.__enterCabinForGame(); } catch(e){}
          const OY=W.world.roomOriginY||120; W.player.pos.set(9, OY+0.04, 10.0); W.player.baseY=OY+0.04; try{W.deer.root.position.copy(W.player.pos);}catch(e){} }""")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const W=window.__WT; W.qaSetView(Math.PI, 0.05, 16); }")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=f'{OUT}/_probe_south.png')
        r = await pg.evaluate("""() => {
          const W = window.__WT; const ray = new (W.raycaster ? W.raycaster.constructor : Object)();
          const THREE = W.THREE || null;
          return 'need three';
        }""")
        # use internal raycaster via __WT? list exports
        keys = await pg.evaluate("() => Object.keys(window.__WT).filter(k => /ray|three|scene|cam/i.test(k)).slice(0,30)")
        print('keys', keys)
        r2 = await pg.evaluate("""() => {
          const W = window.__WT; const out = [];
          const collect = (root, label) => { root.traverse(o => { if (!o.isMesh && !o.isInstancedMesh) return; const wp = new (o.position.constructor)(); o.getWorldPosition(wp); if (o.isInstancedMesh) { if (wp.y > 125 && wp.y < 132 && wp.z > 5 && wp.z < 22) out.push({label, inst:true, name:o.name, n:o.count, pos:[+wp.x.toFixed(2), +(wp.y-120).toFixed(2), +wp.z.toFixed(2)], geo:o.geometry.type}); } }); };
          collect(W.world.cabinRoom, 'room');
          collect(W.world.scene || W.scene, 'scene');
          return out;
        }""")
        print('inst', json.dumps(r2, ensure_ascii=False)[:2000])
        await br.close()
asyncio.run(main())
