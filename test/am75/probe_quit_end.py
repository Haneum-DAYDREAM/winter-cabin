"""am75 probe2 — 중단하기 → 게임오버·저장(localStorage·랭킹 payload) 1층 vs 2층 비교"""
import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


def arc_rows(bodies):
    out = []
    for b in bodies:
        try: j = json.loads(b)
        except Exception: continue
        if isinstance(j, dict) and j.get('kind') == 'arcade_score': out.append(j)
    return out


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_probe', nick='윤슬')
    for venue in ['cabin', 'attic']:
        for game in ['pacman', 'jump', 'galaga']:
            await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
            await pg.evaluate("([g,v]) => window.__WT.arcade.open(g, { venue: v })", [game, venue])
            await pg.wait_for_timeout(400)
            # 점수 주입(실제 점수 대체) 후 × → 중단하기
            await pg.evaluate("() => window.__WT.arcade.setScore(37)")
            await pg.wait_for_timeout(150)
            await pg.click('#arcade-close')
            await pg.wait_for_timeout(300)
            s1 = await st(pg)
            await pg.click('#arcade-quit-stop')
            await pg.wait_for_timeout(700)
            s2 = await st(pg)
            ls = await pg.evaluate("() => ({ a: localStorage.getItem('wc_arcade_best_v1'), c: localStorage.getItem('wc_cabin_arcade_best_v1') })")
            rows = arc_rows(bodies)
            print(venue, game, '| popup:', s1['quitConfirm'], s1['quitSub'], '| over:', s2['over'], s2['overShown'], s2['overTitle'], s2['overScore'], '|', s2['overBest'], '| ls:', ls, '| lastSubmit:', s2['lastSubmit'] and {k: s2['lastSubmit'].get(k) for k in ('ok', 'status', 'skipped', 'reason', 'id')}, '| rows:', [(r['id'], r['species'], r['nickname']) for r in rows[-1:]])
            await pg.evaluate("() => window.__WT.arcade.close()")
            await pg.wait_for_timeout(150)
    print('ERRS', errs[:3], cerrs[:3], 'bad', bad[:3], 'posts', len(posts))
    await ctx.close(); await br.close(); await p.stop()


asyncio.run(main())
