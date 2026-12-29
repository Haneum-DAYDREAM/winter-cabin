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
    await pg.evaluate("() => { try { window.__WT.renderer.setSize(160, 100, false); window.__WT.renderer.setPixelRatio(0.5); } catch (e) {} }")
    await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-28.2, 14.6, 0); W.view.yaw = 0; W.view.pitch=0.3; }")
    await pg.wait_for_timeout(200)
    await pg.keyboard.down('w'); await pg.wait_for_timeout(4000); await pg.keyboard.up('w'); await pg.wait_for_timeout(200)
    await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-29.0, 17.0, 0); W.view.yaw = Math.PI; W.view.pitch=0.3; }")
    await pg.wait_for_timeout(200)
    await pg.evaluate("""() => { const W=window.__WT; const p=W.player.pos; let _x=p.x; try { delete p.x; } catch(e){} Object.defineProperty(p, 'x', { configurable:true, get(){ return _x; }, set(v){ if (Math.abs(v-_x) > 0.8) { window.__jumpStack = (new Error('jump '+_x+'->'+v)).stack; window.__jumpPos = [ +W.player.pos.x.toFixed(2), +W.player.pos.z.toFixed(2) ]; } _x = v; } }); }""")
    await pg.keyboard.down('w')
    prev = None
    for i in range(60):
        await pg.wait_for_timeout(120)
        cur = await pg.evaluate("() => { const W=window.__WT; return { x:+W.player.pos.x.toFixed(2), z:+W.player.pos.z.toFixed(2), jy: W.player.jumpY||0, sl: W.player.speed }; }")
        if prev and abs(cur['x'] - prev['x']) > 0.5:
            print('JUMP', prev, '->', cur)
            near = await pg.evaluate("""(p) => { const c=window.__WT.world.atticColliders; const out=[]; c.forEach((b,i)=>{ let d; if(b.type==='box'){ const cx=Math.max(b.x-b.hw,Math.min(p[0],b.x+b.hw)), cz=Math.max(b.z-b.hd,Math.min(p[1],b.z+b.hd)); d=Math.hypot(p[0]-cx,p[1]-cz); } else d=Math.hypot(p[0]-b.x,p[1]-b.z)-b.r; if (d < 1.2) out.push({i, ...b, d:+d.toFixed(2)}); }); return out; }""", [prev['x'], prev['z']])
            print('NEAR prev', json.dumps(near))
            break
        prev = cur
    print('STACK', await pg.evaluate("() => window.__jumpStack || null"))
    await pg.keyboard.up('w')
    await br.close(); await p.stop()
asyncio.run(main())
