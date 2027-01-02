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
          const W = window.__WT; const cam = W.camera; const out = [];
          W.scene.updateMatrixWorld(true); cam.updateMatrixWorld(true);
          const V = cam.position.constructor;
          const path = (o) => { const a=[]; let p=o; while(p && a.length<5){ a.push((p.name||p.type||'?').slice(0,22)); p=p.parent; } return a.join('<'); };
          W.scene.traverse(o => {
            if (!(o.isMesh || o.isInstancedMesh || o.isLine || o.isSprite)) return;
            if (!o.visible) return;
            const wp = new V(); o.getWorldPosition(wp);
            if (wp.y < 120 || wp.y > 135) return;
            const sp = wp.clone().project(cam);
            if (sp.z > 1) return;
            const sx = (sp.x*0.5+0.5)*1280, sy = (-sp.y*0.5+0.5)*800;
            if (sx < 60 || sx > 1100 || sy < 80 || sy > 175) return;
            let dims = null;
            if (o.geometry) { if (!o.geometry.boundingBox) try{o.geometry.computeBoundingBox();}catch(e){}; const bb=o.geometry.boundingBox; if (bb) dims = [+(bb.max.x-bb.min.x).toFixed(2), +(bb.max.y-bb.min.y).toFixed(2), +(bb.max.z-bb.min.z).toFixed(2)]; }
            out.push({p:path(o), pos:[+wp.x.toFixed(1), +(wp.y-120).toFixed(1), +wp.z.toFixed(1)], scr:[Math.round(sx), Math.round(sy)], dims, col: o.material && o.material.color ? o.material.color.getHexString() : '', inst:!!o.isInstancedMesh, n:o.count||0, type:o.type});
          });
          return out;
        }""")
        print(json.dumps(r, ensure_ascii=False)[:5000])
        await br.close()
asyncio.run(main())
