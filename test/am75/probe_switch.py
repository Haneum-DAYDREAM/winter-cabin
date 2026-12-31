import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_sw', nick='윤슬')
    for venue in ['cabin', 'attic']:
        await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
        await pg.evaluate("([v]) => window.__WT.arcade.open('pacman', { venue: v })", [venue])
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.arcade.setScore(555)")
        await pg.wait_for_timeout(150)
        # 다른 게임 탭 클릭 → 팝업
        await pg.click('#arcade-tabs .arc-tab[data-game="galaga"]')
        await pg.wait_for_timeout(300)
        s1 = await st(pg)
        print(venue, 'tab click while playing:', {k: s1.get(k) for k in ('open', 'game', 'quitConfirm', 'quitShown', 'pendingSwitch', 'over', 'tab', 'score')})
        # 계속하기 → pacman 유지
        await pg.click('#arcade-quit-continue')
        await pg.wait_for_timeout(300)
        s2 = await st(pg)
        print(venue, 'after continue:', {k: s2.get(k) for k in ('open', 'game', 'quitConfirm', 'pendingSwitch', 'over', 'tab', 'score')})
        # 다시 탭 클릭 → 팝업 → 중단하기 → 게임오버
        await pg.click('#arcade-tabs .arc-tab[data-game="galaga"]')
        await pg.wait_for_timeout(300)
        s3 = await st(pg)
        await pg.click('#arcade-quit-stop')
        await pg.wait_for_timeout(700)
        s4 = await st(pg)
        print(venue, 'after stop:', {k: s4.get(k) for k in ('open', 'game', 'quitConfirm', 'pendingSwitch', 'over', 'overShown', 'overScore', 'overTitle', 'tab', 'score', 'bestSaved')}, 'ls', await pg.evaluate("() => ({a: localStorage.getItem('wc_arcade_best_v1'), c: localStorage.getItem('wc_cabin_arcade_best_v1')})"))
        # 게임오버에서 다른 탭 클릭 → 확인 없이 바로 전환
        await pg.click('#arcade-tabs .arc-tab[data-game="galaga"]')
        await pg.wait_for_timeout(400)
        s5 = await st(pg)
        print(venue, 'after tab click on gameover:', {k: s5.get(k) for k in ('open', 'game', 'venue', 'quitConfirm', 'pendingSwitch', 'over', 'playing', 'tab', 'title')})
        await pg.evaluate("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(150)
    print('errs', errs[:3], 'cerrs', cerrs[:3], 'bad', bad[:3])
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())
