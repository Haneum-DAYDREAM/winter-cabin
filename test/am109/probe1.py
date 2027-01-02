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
        r = await pg.evaluate("""() => {
          const W = window.__WT, w = W.world;
          const out = {};
          out.pond = w.iceFishing ? { y: w.iceFishing.pos.y, pond: w.iceFishing.pond, seats: (w.iceFishing.seats||[]).map(s => ({x:+s.x.toFixed(2), z:+s.z.toFixed(2)})) } : null;
          try { out.gh = [W.groundHeight ? W.groundHeight(-13,-79) : null]; } catch(e) {}
          return out;
        }""")
        print(json.dumps(r, ensure_ascii=False)[:1200])
        # find south wall bar candidates
        r2 = await pg.evaluate("""() => {
          const W = window.__WT, room = W.world.cabinRoom; const out = [];
          room.traverse(o => {
            if (!o.isMesh) return;
            const g = o.geometry; if (!g || !g.parameters) return;
            const p = g.parameters; const wp = new (o.position.constructor)(); o.getWorldPosition(wp);
            const wy = wp.y - 120;
            const ww = p.width || (p.radiusTop != null ? p.radiusTop*2 : 0) || (p.radius != null ? p.radius*2 : 0);
            if (wy > 6.5 && wp.z > 16 && ww > 3.0) out.push({name:o.name||'', type:g.type, w:+(p.width||0).toFixed(2), h:+(p.height||0).toFixed(2), x:+wp.x.toFixed(2), y:+wy.toFixed(2), z:+wp.z.toFixed(2), col: o.material && o.material.color ? o.material.color.getHexString() : ''});
          });
          return out.slice(0, 60);
        }""")
        print('SOUTH', json.dumps(r2, ensure_ascii=False)[:3000])
        r3 = await pg.evaluate("""() => {
          const W = window.__WT, w = W.world;
          const rooms = w.atticJjimRooms; if (!rooms) return 'no rooms';
          const out = [];
          rooms.group.traverse(o => {
            if (!o.isMesh) return;
            const m = o.material; if (!m || !m.map) return;
            const img = m.map.image; if (!img || !img.getContext) return;
            const c = img.getContext('2d'); const d = c.getImageData(0,0,Math.min(img.width,64),Math.min(img.height,40)).data;
            let sum=0, n=0; for (let i=0;i<d.length;i+=4){ sum += d[i]+d[i+1]+d[i+2]; n++; }
            out.push({ px:[img.width, img.height], avg: +(sum/(n*3)).toFixed(1), geo: o.geometry.type, par: o.geometry.parameters, pos: [+o.position.x.toFixed(2), +o.position.y.toFixed(2), +o.position.z.toFixed(2)] });
          });
          return out;
        }""")
        print('DOMESIGNS', json.dumps(r3, ensure_ascii=False)[:2000])
        await br.close()
asyncio.run(main())
