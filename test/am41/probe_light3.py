import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
from PIL import Image

def bright(p):
    im = Image.open(p).convert('L').resize((40, 20)); px = list(im.getdata()); return round(sum(px) / len(px), 1)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1920, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 1500)
        lights = await pg.evaluate("""() => { const out = []; window.__WT.world.atticRoom.traverse((o) => { if (o.isLight) out.push({ t: o.type, i: +o.intensity.toFixed(2), d: +(o.distance || 0).toFixed(1), p: [o.position.x, o.position.y, o.position.z].map(v => +v.toFixed(1)) }); }); return out; }""")
        print('LIGHTS', json.dumps(lights), flush=True)
        for name, cam in [('A_wide', {'tx': 0.0, 'tz': -13.0, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0}),
                          ('R_right', {'tx': 15.0, 'tz': -12.0, 'yaw': -1.5708, 'pitch': -0.02, 'dist': 13.0, 'pyaw': 1.5708}),
                          ('F_fire', {'tx': 10.3, 'tz': -21.0, 'yaw': -0.73, 'pitch': 0.02, 'dist': 6.2, 'pyaw': 0.0}),
                          ('B_office', {'tx': -17.5, 'tz': 2.4, 'yaw': 1.5708, 'pitch': 0.05, 'dist': 9.5, 'pyaw': -1.5708})]:
            await snap(pg, f'test/am41/probe/l_{name}.png', cam)
            print(name, 'bright', bright(f'test/am41/probe/l_{name}.png'), flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
