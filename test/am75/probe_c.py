import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *
ST = """() => { const W = window.__WT; const s = W.tvState(); const scr = W.world.concertScreen; const o = W.outdoorAudioState(); const g = W.audioGuardState();
  return { tvIdx: s.idx, tvMuted: s.muted, tvSoundByUser: s.soundByUser, tvBlocked: s.autoplayBlocked, tvAudibleEls: s.audibleEls, tvPaused: s.paused, tvManual: s.manual, curT: s.currentTime,
    concIdx: scr.plIdx, concMuted: scr.muted, concVmuted: scr.video && scr.video.muted, concPaused: scr.video && scr.video.paused, concSoundByUser: o.concSoundByUser, tvAudibleNow: o.tvAudibleNow, winner: g.winner, audible: g.audible, bgm: o.bgm, tvBgmPaused: o.tvBgmPaused, boardNear: o.boardNear }; }"""
async def main():
    serve(); p = await async_playwright().start(); br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_c', nick='윤슬')
    await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
        const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
        if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
        W.player.pos.x = p.x + nx * dir * 4.2; W.player.pos.z = p.z + nz * dir * 4.2;
        W.view.yaw = Math.atan2(-(p.x - W.player.pos.x), -(p.z - W.player.pos.z)); W.view.pitch = 0.0; W.view.dist = 9.0; }""")
    await pg.wait_for_timeout(2500)
    print('0', json.dumps(await pg.evaluate(ST)))
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(1200)
    print('1 soundOn', json.dumps(await pg.evaluate(ST)))
    await pg.evaluate("() => { const W = window.__WT; W.tvSelect((W.tvState().idx + 1) % W.tvState().channels.length); }")
    await pg.wait_for_timeout(1500)
    print('2 select ', json.dumps(await pg.evaluate(ST)))
    await pg.mouse.click(640, 40)
    await pg.wait_for_timeout(900)
    print('3 gesture', json.dumps(await pg.evaluate(ST)))
    print('errs', errs[:3], cerrs[:3])
    await ctx.close(); await br.close(); await p.stop()
asyncio.run(main())
