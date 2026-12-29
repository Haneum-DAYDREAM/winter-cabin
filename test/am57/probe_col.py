import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *
OWNER = 'omxdw1bhwqkcvsr26'
async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, _, _ = await open_page(br, vp={'width': 800, 'height': 500}, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
    r = await pg.evaluate("""() => { const c = window.__WT.world.atticColliders; const x=-29, z=19.05; const out=[];
      c.forEach((b,i)=>{ if (b.type==='box') { const inside = Math.abs(x-b.x)<=b.hw && Math.abs(z-b.z)<=b.hd; const cx=Math.max(b.x-b.hw,Math.min(x,b.x+b.hw)), cz=Math.max(b.z-b.hd,Math.min(z,b.z+b.hd)); const d=Math.hypot(x-cx,z-cz); if (inside || d<0.6) out.push({i, ...b, inside, d:+d.toFixed(2)}); }
      else if (b.type==='circle') { const d=Math.hypot(x-b.x,z-b.z); if (d < b.r+0.6) out.push({i, ...b, d:+d.toFixed(2)}); } });
      return { n:c.length, out, all: c.filter(b=>b.type==='box'&&b.x<-24&&b.z>7) }; }""")
    print(json.dumps(r, ensure_ascii=False, indent=1))
    await br.close(); await p.stop()
asyncio.run(main())
