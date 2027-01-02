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
          const px = 500, py = 126;
          W.scene.traverse(o => {
            if (!(o.isMesh || o.isLine || o.isSprite || o.isInstancedMesh)) return;
            let vis = true; let q = o; while (q) { if (!q.visible) { vis = false; break; } q = q.parent; }
            if (!vis) return;
            if (!o.geometry) return;
            if (!o.geometry.boundingBox) { try { o.geometry.computeBoundingBox(); } catch(e) { return; } }
            const bb = o.geometry.boundingBox; if (!bb) return;
            if (o.isInstancedMesh) return;
            const e = o.matrixWorld.elements; let sx0=1e9,sx1=-1e9,sy0=1e9,sy1=-1e9, ok=false, behind=0;
            for (let i=0;i<8;i++) { const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
              const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
              const v = new V(wx,wy,wz); v.project(cam);
              const sxp=(v.x*0.5+0.5)*1280, syp=(-v.y*0.5+0.5)*800;
              sx0=Math.min(sx0,sxp); sx1=Math.max(sx1,sxp); sy0=Math.min(sy0,syp); sy1=Math.max(sy1,syp); if (v.z>1) behind++;
            }
            if (behind>0) return;
            if (px >= sx0 && px <= sx1 && py >= sy0 && py <= sy1) {
              const wp = new V(); o.getWorldPosition(wp);
              out.push({p:path(o), type:o.type, scr:[Math.round(sx0),Math.round(sx1),Math.round(sy0),Math.round(sy1)], pos:[+wp.x.toFixed(1), +(wp.y-120).toFixed(1), +wp.z.toFixed(1)], col: o.material && o.material.color ? o.material.color.getHexString() : ''});
            }
          });
          return out;
        }""")
        print(json.dumps(r, ensure_ascii=False)[:4000])
        await br.close()
asyncio.run(main())
