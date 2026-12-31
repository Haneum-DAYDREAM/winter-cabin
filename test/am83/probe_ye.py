import sys, asyncio
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import *

async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am83_ye', nick='승이(테스트)')
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => window.__WT.tvApplyYearend(true, Date.now())")
    await pg.wait_for_timeout(1200)
    ye = await pg.evaluate("() => { const y = window.__WT.tvYeState(); return { on: y.on, count: y.count, list: y.list.map((x) => x.src), dur: y.totalDur, extra: y.list.slice(-2) }; }")
    print('count', ye['count'], 'dur', ye['dur'])
    print('last2', ye['extra'])
    await pg.evaluate("() => window.__WT.tvApplyYearend(false, 0)")
    await pg.wait_for_timeout(400)
    ch = await pg.evaluate("() => { const s = window.__WT.tvState(); return { idx: s.idx }; }")
    print('errs', errs[:2], 'cerrs', cerrs[:2])
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())
