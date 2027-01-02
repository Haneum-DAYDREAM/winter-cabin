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
        await pg.wait_for_timeout(1500)
        r = await pg.evaluate("""() => {
          const W = window.__WT; const r = W.renderer, cv = r.domElement;
          const c2 = document.createElement('canvas'); c2.width = cv.width; c2.height = cv.height; const cx = c2.getContext('2d');
          const sx = Math.round(500 / 1280 * cv.width), sy = Math.round(126 / 800 * cv.height);
          const sample = () => { r.render(W.scene, W.camera); cx.drawImage(cv, 0, 0); const d = cx.getImageData(sx, sy, 1, 1).data; return d[0] + d[1] + d[2]; };
          const base = sample();
          const hits = [];
          const cands = [];
          const collect = (root, label) => { (root.children || []).forEach(c => { if (c && c.visible) cands.push([label, c]); }); };
          collect(W.world.cabinRoom, 'room');
          collect(W.world.cabinRoom.parent || W.scene, 'sceneroot');
          for (const [label, o] of cands) {
            const prev = o.visible; o.visible = false;
            const v = sample(); o.visible = prev;
            if (Math.abs(v - base) > 60) hits.push({label, name:o.name||'', type:o.type, n:(o.children||[]).length, base, v, pos: o.position ? [+o.position.x.toFixed(1), +(o.position.y).toFixed(1), +o.position.z.toFixed(1)] : null});
          }
          return { base, total: cands.length, hits: hits.slice(0, 15) };
        }""")
        print(json.dumps(r, ensure_ascii=False)[:3500])
        await br.close()
asyncio.run(main())
