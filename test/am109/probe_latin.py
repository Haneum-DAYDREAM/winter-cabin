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
        await pg.wait_for_timeout(1500)
        r = await pg.evaluate("""() => {
          const W = window.__WT; const out = []; const V = W.camera.position.constructor;
          W.scene.updateMatrixWorld(true);
          const path = (o) => { const a=[]; let p=o; while(p && a.length<5){ a.push((p.name||p.type||'?').slice(0,22)); p=p.parent; } return a.join('<'); };
          const e = new (W.camera.matrixWorld.constructor)();
          W.scene.traverse(o => {
            if (!o.visible) return;
            if (o.isLine) {
              const pa = o.geometry && o.geometry.attributes && o.geometry.attributes.position; if (!pa) return;
              let mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
              const v = new V(); o.updateMatrixWorld(true);
              for (let i=0;i<pa.count;i++){ v.fromBufferAttribute(pa,i).applyMatrix4(o.matrixWorld); const a=[v.x,v.y-120,v.z]; for(let k=0;k<3;k++){ mn[k]=Math.min(mn[k],a[k]); mx[k]=Math.max(mx[k],a[k]); } }
              if (mx[2] < 14 || mn[2] > 22) return; if (mx[1] < 8 || mn[1] > 12) return;
              out.push({p:path(o), kind:'line', n:pa.count, x:[+mn[0].toFixed(1),+mx[0].toFixed(1)], y:[+mn[1].toFixed(1),+mx[1].toFixed(1)], z:[+mn[2].toFixed(1),+mx[2].toFixed(1)], col:o.material&&o.material.color?o.material.color.getHexString():''});
            } else if (o.isInstancedMesh) {
              const n = o.count; if (n > 2000) return;
              const m4 = new (W.camera.matrixWorld.constructor)();
              let cnt = 0, sx=0, sy=0, sz=0, mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
              const v = new V();
              for (let i=0;i<n;i++){ o.getMatrixAt(i, m4); v.setFromMatrixPosition(m4).applyMatrix4(o.matrixWorld); const ly=v.y-120; if (v.z>17 && ly>8 && ly<12) { cnt++; sx+=v.x; sy+=ly; sz+=v.z; } }
              if (!cnt) return;
              out.push({p:path(o), kind:'inst', n, cnt, avg:[+(sx/cnt).toFixed(1),+(sy/cnt).toFixed(1),+(sz/cnt).toFixed(1)], col:o.material&&o.material.color?o.material.color.getHexString():''});
            } else if (o.isPoints) {
              const pa = o.geometry && o.geometry.attributes && o.geometry.attributes.position; if (!pa) return;
              const v = new V(); o.updateMatrixWorld(true); let cnt=0, sy=0, sz=0, sx=0;
              for (let i=0;i<pa.count;i++){ v.fromBufferAttribute(pa,i).applyMatrix4(o.matrixWorld); const ly=v.y-120; if (v.z>15 && ly>8 && ly<12) { cnt++; sx+=v.x; sy+=ly; sz+=v.z; } }
              if (!cnt) return;
              out.push({p:path(o), kind:'points', n:pa.count, cnt, avg:[+(sx/cnt).toFixed(1),+(sy/cnt).toFixed(1),+(sz/cnt).toFixed(1)]});
            }
          });
          return out;
        }""")
        print(json.dumps(r, ensure_ascii=False)[:3500])
        await br.close()
asyncio.run(main())
