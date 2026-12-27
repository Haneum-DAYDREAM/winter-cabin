import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
from PIL import Image
async def mean(p):
    im = Image.open(p).convert('L'); px = list(im.getdata()); return round(sum(px)/len(px),1)
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width':1280,'height':800}, False)
        await to_cabin(pg, 1000); await to_attic(pg, 2500)
        await pg.wait_for_timeout(1500)
        info = await pg.evaluate("() => ({mood: window.__WT.atticMood(), st: window.__WT.taeyangState()})")
        print(json.dumps(info, ensure_ascii=False), flush=True)
        out = 'test/am44/qa_shots/attic_default.png'
        await pg.screenshot(path=out)
        print('mean default', await mean(out), flush=True)
        # view toward fire/sign from center
        await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(12.5,-12.0, Math.PI*0.9); }""")
        await pg.wait_for_timeout(1500)
        out2 = 'test/am44/qa_shots/attic_fire_view.png'
        await pg.screenshot(path=out2); print('mean fire_view', await mean(out2), flush=True)
        await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(-12.0,-12.5, -Math.PI*0.5); }""")
        await pg.wait_for_timeout(1500)
        out3 = 'test/am44/qa_shots/attic_west_view.png'
        await pg.screenshot(path=out3); print('mean west_view', await mean(out3), flush=True)
        print('errs', errs[:3], 'bad', bad[:3], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
