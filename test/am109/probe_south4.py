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
          const W = window.__WT; const out = [];
          W.scene.updateMatrixWorld(true);
          const path = (o) => { const a=[]; let p=o; while(p && a.length<5){ a.push((p.name||p.type||'?').slice(0,22)); p=p.parent; } return a.join('<'); };
          W.scene.traverse(o => {
            if (!(o.isMesh || o.isInstancedMesh)) return;
            if (!o.visible) return;
            if (!o.geometry) return;
            if (!o.geometry.boundingBox) { try { o.geometry.computeBoundingBox(); } catch(e) { return; } }
            const bb = o.geometry.boundingBox; if (!bb) return;
            const e = o.matrixWorld.elements;
            let mnx=1e9,mxx=-1e9,mny=1e9,mxy=-1e9,mnz=1e9,mxz=-1e9;
            for (let i=0;i<8;i++) { const x=i&1?bb.max.x:bb.min.x, y=i&2?bb.max.y:bb.min.y, z=i&4?bb.max.z:bb.min.z;
              const wx=e[0]*x+e[4]*y+e[8]*z+e[12], wy=e[1]*x+e[5]*y+e[9]*z+e[13], wz=e[2]*x+e[6]*y+e[10]*z+e[14];
              mnx=Math.min(mnx,wx); mxx=Math.max(mxx,wx); mny=Math.min(mny,wy); mxy=Math.max(mxy,wy); mnz=Math.min(mnz,wz); mxz=Math.max(mxz,wz); }
            if (mxz < 17.5 || mnz > 20.6) return;
            if (mxy < 126 || mny > 131.5) return;
            const w = mxx-mnx;
            if (w < 2) return;
            out.push({p:path(o), inst:!!o.isInstancedMesh, n:o.count||0, x:[+mnx.toFixed(1),+mxx.toFixed(1)], y:[+(mny-120).toFixed(1),+(mxy-120).toFixed(1)], z:[+mnz.toFixed(1),+mxz.toFixed(1)], col: o.material && o.material.color ? o.material.color.getHexString() : '', el: o===o.parent ? 'root':''});
          });
          out.sort((a,b)=> (b.x[1]-b.x[0]) - (a.x[1]-a.x[0]));
          return out.slice(0,30);
        }""")
        print(json.dumps(r, ensure_ascii=False)[:4500])
        await br.close()
asyncio.run(main())
