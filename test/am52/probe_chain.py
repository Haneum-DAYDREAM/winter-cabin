import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am52')
from am52_util import *
OWNER = 'omxdw1bhwqkcvsr26'

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        await pg.evaluate("() => window.__WT.atticSeed(5.5, 16.2, 0)"); await pg.wait_for_timeout(600)
        print('CTX', await pg.evaluate("() => ({ show: document.getElementById('ctx-album').classList.contains('show'), lbl: document.querySelector('#ctx-album .lbl').textContent })"))
        await pg.evaluate("() => { window.__WT.albumPay.click(); }"); await pg.wait_for_timeout(200)
        s = await pg.evaluate("() => window.__WT.albumPay.state()")
        print('S1', json.dumps({k: s[k] for k in ('step','bubbles','toasts')}, ensure_ascii=False))
        await pg.evaluate("() => { window.__WT.albumPay.click(); }"); await pg.wait_for_timeout(200)
        s = await pg.evaluate("() => window.__WT.albumPay.state()")
        print('S2', json.dumps({k: s[k] for k in ('step','bubbles','toasts','yoonState','yoonSay','yoonPos')}, ensure_ascii=False))
        # advance with debugStep
        got_say = False; t_say = None; t_reset = None
        for i in range(120):
            await pg.evaluate("() => window.__WT.debugStep(10, 1/30)")
            s = await pg.evaluate("() => window.__WT.albumPay.state()")
            if not got_say and s['yoonSay'] == '무슨 짓입니까!':
                got_say = True; t_say = i
                print('SAY@', i, json.dumps({k: s[k] for k in ('step','bubbles','toasts','yoonState','yoonPos','resets')}, ensure_ascii=False))
            if got_say and s['step'] == 0:
                t_reset = i
                lbl = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
                print('RESET@', i, 'afterSaySteps', i - t_say, json.dumps({k: s[k] for k in ('step','bubbles','toasts','yoonState','yoonSay','resets')}, ensure_ascii=False), 'lbl', lbl)
                break
            if i % 20 == 0:
                print('  ..', i, s['step'], s['yoonState'], s['yoonPos'], json.dumps(s['bubbles'], ensure_ascii=False)[:160])
        # click again after reset => should start from 홍동명
        await pg.evaluate("() => { window.__WT.albumPay.click(); }"); await pg.wait_for_timeout(200)
        s = await pg.evaluate("() => window.__WT.albumPay.state()")
        print('AFTER_RESET_CLICK', json.dumps({k: s[k] for k in ('step','bubbles','clicks')}, ensure_ascii=False))
        print('ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3])
        await ctx.close(); await br.close()
asyncio.run(main())
