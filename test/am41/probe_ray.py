import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 1200)
        res = await pg.evaluate("""() => { const W = window.__WT;
          const THREE_NS = W.THREE || null;
          return { hasTHREE: !!THREE_NS };
        }""")
        print('three?', res, flush=True)
        out = await pg.evaluate("""() => { const W = window.__WT;
          // scene 의 모든 mesh 중 카메라-타깃 선분에 가까운 것 찾기 (월드 좌표 bounding box)
          const cam = W.camera, tgt = { x: 10.3, y: 221.19, z: -21 };
          const ax = 6.16, ay = 221.31, az = -16.36;
          const bx = tgt.x, by = tgt.y, bz = tgt.z;
          const hits = [];
          const v = { x: bx-ax, y: by-ay, z: bz-az }; const L = Math.hypot(v.x, v.y, v.z); v.x/=L; v.y/=L; v.z/=L;
          W.scene.traverse((o) => { if (!o.isMesh || !o.visible) return; let p = o; let vis = true; while (p) { if (p.visible === false) { vis = false; break; } p = p.parent; } if (!vis) return;
            if (!o.geometry) return; try { o.geometry.computeBoundingSphere(); } catch (e) { return; }
            const c = o.geometry.boundingSphere.center; const r = o.geometry.boundingSphere.radius * Math.max(o.scale.x, o.scale.y, o.scale.z, 1);
            const wp = o.localToWorld(c.clone ? c.clone() : new c.constructor(c.x, c.y, c.z));
            const t = (wp.x-ax)*v.x + (wp.y-ay)*v.y + (wp.z-az)*v.z; if (t < 0 || t > L + r) return;
            const px = ax + v.x*t, py = ay + v.y*t, pz = az + v.z*t; const d = Math.hypot(wp.x-px, wp.y-py, wp.z-pz);
            if (d < r) hits.push({ name: o.name || o.parent && o.parent.name || '', t: +t.toFixed(1), d: +d.toFixed(1), r: +r.toFixed(1), wp: [+wp.x.toFixed(1), +wp.y.toFixed(1), +wp.z.toFixed(1)], col: o.material && o.material.color ? '#' + o.material.color.getHexString() : null });
          });
          hits.sort((a, b) => a.t - b.t);
          return hits.slice(0, 15);
        }""")
        print('HITS', json.dumps(out, ensure_ascii=False), flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
