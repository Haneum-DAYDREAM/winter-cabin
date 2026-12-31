"""am75 probe — 1층(cabin) vs 2층(attic) 오락기 종료 동작 차이 전수 비교(수정 전 진단용)"""
import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *

SH = TMP + 'probe/'
os.makedirs(SH, exist_ok=True)


async def st(pg):
    return await pg.evaluate("() => window.__WT.arcade.state()")


async def open_g(pg, game, venue):
    await pg.evaluate("([g,v]) => window.__WT.arcade.open(g, { venue: v })", [game, venue])
    await pg.wait_for_timeout(420)
    return await st(pg)


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_probe', nick='윤슬')
    for venue in ['cabin', 'attic']:
        for game in ['pacman', 'jump', 'galaga']:
            await pg.evaluate("() => { localStorage.removeItem('wc_arcade_best_v1'); localStorage.removeItem('wc_cabin_arcade_best_v1'); }")
            s0 = await open_g(pg, game, venue)
            print(venue, game, 'open:', {k: s0.get(k) for k in ('open', 'playing', 'venue', 'rankKey', 'title', 'skipDb', 'over', 'quitConfirm')})
            await pg.wait_for_timeout(900)
            s1 = await st(pg)
            print('   after 0.9s:', {k: s1.get(k) for k in ('open', 'playing', 't', 'score', 'over')})
            # geometry of close button & modal
            geo = await pg.evaluate("""() => {
              const q = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), disp: cs.display, z: cs.zIndex, vis: cs.visibility, op: cs.opacity, pe: cs.pointerEvents }; };
              return { close: q('#arcade-close'), card: q('#arcade-card'), quit: q('#arcade-quit'), modal: q('#arcade-modal'), topEl: (() => { const e = document.querySelector('#arcade-close'); const r = e.getBoundingClientRect(); const t = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2); return t ? (t.id || t.className || t.tagName) : null; })() };
            }""")
            print('   geo:', json.dumps(geo, ensure_ascii=False))
            await pg.click('#arcade-close')
            await pg.wait_for_timeout(320)
            s2 = await st(pg)
            print('   after ×:', {k: s2.get(k) for k in ('open', 'quitConfirm', 'quitShown', 'over', 't', 'score', 'quitTitle', 'quitSub')})
            # continue
            if s2['quitConfirm']:
                await pg.click('#arcade-quit-continue')
                await pg.wait_for_timeout(300)
            # ESC
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(300)
            s3 = await st(pg)
            print('   after ESC:', {k: s3.get(k) for k in ('open', 'quitConfirm', 'quitShown', 'over')})
            if s3['quitConfirm']:
                await pg.click('#arcade-quit-continue')
                await pg.wait_for_timeout(250)
            # switch tab while playing
            tabs = await pg.evaluate("() => [...document.querySelectorAll('#arcade-tabs .arc-tab')].map(b => b.dataset.game)")
            other = [g for g in tabs if g != game][0]
            await pg.click(f'#arcade-tabs .arc-tab[data-game="{other}"]')
            await pg.wait_for_timeout(350)
            s4 = await st(pg)
            print('   after tab-click(%s):' % other, {k: s4.get(k) for k in ('open', 'game', 'venue', 'quitConfirm', 'quitShown', 'over', 'playing', 't', 'score')})
            # close out
            if s4['quitConfirm']:
                await pg.click('#arcade-quit-stop'); await pg.wait_for_timeout(300)
            await pg.evaluate("() => window.__WT.arcade.close()")
            await pg.wait_for_timeout(200)
    print('ERRS', errs[:3], cerrs[:3], 'bad', bad[:3])
    await ctx.close(); await br.close(); await p.stop()


asyncio.run(main())
