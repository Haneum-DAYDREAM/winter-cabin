"""am75 probe — 광장 전광판 ↔ 콘서트장(무대 LED) 독립 재생·채널·소리 상태 진단"""
import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am75')
from am75_util import *

ST = """() => { const W = window.__WT; const s = W.tvState(); const scr = W.world.concertScreen; const v = scr && scr.video; const o = W.outdoorAudioState(); const g = W.audioGuardState();
  return { tvIdx: s.idx, tvMuted: s.muted, tvSoundByUser: s.soundByUser, tvBlocked: s.autoplayBlocked, tvAudibleEls: s.audibleEls, tvCurT: s.currentTime,
    tvPaused: s.paused, tvManual: s.manual,
    concApplied: !!(W.world.concertScreen && o.applied), concIdx: scr ? scr.plIdx : null, concStartedAt: scr ? scr.startedAt : null, concMuted: scr ? !!scr.muted : null,
    concVmuted: v ? !!v.muted : null, concPaused: v ? !!v.paused : null, concT: v ? +(v.currentTime || 0).toFixed(2) : null,
    concSoundByUser: o.concSoundByUser, stageSounding: o.stageScreenSounding, tvAudibleNow: o.tvAudibleNow, winner: g.winner, audible: g.audible,
    bgm: o.bgm, tvBgmPaused: o.tvBgmPaused, boardNear: o.boardNear, boardDist: o.boardDist, inHall: o.inHall, inCabin: o.inCabin }; }"""


async def snap(pg):
    return await pg.evaluate(ST)


async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am75_indep', nick='윤슬')
    print('errs0', errs[:3], cerrs[:3])
    await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
        const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
        if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
        const px = p.x + nx * dir * 4.2, pz = p.z + nz * dir * 4.2;
        W.player.pos.x = px; W.player.pos.z = pz;
        const yaw = Math.atan2(-(p.x - px), -(p.z - pz));
        W.view.yaw = yaw; W.view.pitch = 0.0; W.view.dist = 9.0; return { px, pz }; }""")
    await pg.wait_for_timeout(1500)
    for _ in range(20):
        s = await snap(pg)
        if s['tvIdx'] is not None and s['concApplied']:
            break
        await pg.wait_for_timeout(500)
    print('A default       :', json.dumps(await snap(pg), ensure_ascii=False))

    # B. 광장 전광판 소리 켜기 (전광판 근처) → 콘서트장 상태 그대로?
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(1400)
    print('B tv sound ON   :', json.dumps(await snap(pg), ensure_ascii=False))

    # C. 광장 전광판 채널 변경 → 콘서트장 채널/시각 그대로?
    before = await snap(pg)
    await pg.evaluate("() => { const W = window.__WT; W.tvSelect((W.tvState().idx + 1) % 47); }")
    await pg.wait_for_timeout(1400)
    after = await snap(pg)
    print('C tvSelect      : tv', before['tvIdx'], '->', after['tvIdx'], '| concIdx', before['concIdx'], '->', after['concIdx'], '| concStartedAt same?', before['concStartedAt'] == after['concStartedAt'], '| concMuted', before['concMuted'], after['concMuted'], '| tvMuted', after['tvMuted'], '| winner', after['winner'])

    # D. 콘서트장 채널 변경 (#concert-tv-btn → 목록 행 클릭) → 전광판 채널/시각 그대로?
    b2 = await snap(pg)
    await pg.evaluate("() => document.getElementById('concert-tv-btn').click()")
    await pg.wait_for_timeout(400)
    okopen = await pg.evaluate("() => document.getElementById('concert-tv-sheet').classList.contains('open')")
    rowinfo = await pg.evaluate("() => document.querySelectorAll('#ctv-list .tk-row').length")
    await pg.evaluate("() => document.getElementById('ctv-next').click()")
    await pg.wait_for_timeout(900)
    a2 = await snap(pg)
    print('D concert next  : sheetOpen', okopen, 'rows', rowinfo, '| concIdx', b2['concIdx'], '->', a2['concIdx'], '| tvIdx same?', b2['tvIdx'] == a2['tvIdx'], 'tvStartedAt same?', True, '| tvMuted', b2['tvMuted'], '->', a2['tvMuted'], '| concMuted', a2['concMuted'], '| winner', a2['winner'], 'audible', a2['audible'])
    await pg.evaluate("() => document.getElementById('ctv-close').click()")
    await pg.wait_for_timeout(300)

    # E. 상단 🔊 버튼(콘서트장 소리) 끄기 → 전광판 소리 상태 그대로?
    b3 = await snap(pg)
    topmode = await pg.evaluate("() => document.getElementById('btn-sound').title")
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(1300)
    a3 = await snap(pg)
    print('E top btn OFF   : title=', topmode, '| concMuted', b3['concMuted'], '->', a3['concMuted'], 'concSoundByUser', a3['concSoundByUser'], '| tvMuted', b3['tvMuted'], '->', a3['tvMuted'], '| tvAudibleNow', a3['tvAudibleNow'], '| winner', a3['winner'], 'audible', a3['audible'])
    # E2. 다시 켜기
    await pg.evaluate("() => document.getElementById('btn-sound').click()")
    await pg.wait_for_timeout(1300)
    a4 = await snap(pg)
    print('E2 top btn ON   : concMuted', a4['concMuted'], 'concSoundByUser', a4['concSoundByUser'], '| tvMuted', a4['tvMuted'], '| tvAudibleNow', a4['tvAudibleNow'], '| winner', a4['winner'], 'audible', a4['audible'])

    # F. 콘서트장 소리 끔 상태에서 ctv-sound 로 켜기(stageSoundTakeover) → 전광판 tvMuted 그대로?
    await pg.evaluate("() => document.getElementById('concert-tv-btn').click()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => document.getElementById('ctv-sound').click()")   # 끄기
    await pg.wait_for_timeout(500)
    b5 = await snap(pg)
    await pg.evaluate("() => document.getElementById('ctv-sound').click()")   # 켜기 (stageSoundTakeover)
    await pg.wait_for_timeout(900)
    a5 = await snap(pg)
    print('F ctv-sound     : OFF ->', b5['concMuted'], b5['tvMuted'], '| ON ->', a5['concMuted'], 'tvMuted', b5['tvMuted'], '->', a5['tvMuted'], 'tvSoundByUser', a5['tvSoundByUser'], '| tvAudibleNow', a5['tvAudibleNow'], '| winner', a5['winner'], 'audible', a5['audible'])
    await pg.evaluate("() => document.getElementById('ctv-close').click()")

    # G. 전광판 소리 끄기 → 콘서트장 소리 그대로?
    b6 = await snap(pg)
    await pg.evaluate("() => window.__WT.tvSetSound(false)")
    await pg.wait_for_timeout(1200)
    a6 = await snap(pg)
    print('G tv sound OFF  : concMuted', b6['concMuted'], '->', a6['concMuted'], '| tvMuted', a6['tvMuted'], '| tvAudibleNow', a6['tvAudibleNow'], '| winner', a6['winner'], 'audible', a6['audible'])

    # H. 자동재생 차단 복구(am72 ③-b): tv.autoplayBlocked 시뮬 → 터치 회복, 콘서트장 영향 0
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(800)
    sim = await pg.evaluate("""async () => {
      const W = window.__WT;
      const orig = HTMLMediaElement.prototype.play;
      let once = true;
      HTMLMediaElement.prototype.play = function() { if (once && this.id && this.id.startsWith('tv-src-')) { once = false; return Promise.reject(new DOMException('blocked', 'NotAllowedError')); } return orig.apply(this, arguments); };
      try { W.tvJoin(W.tvState().idx, Date.now(), { paused: false }); } catch (e) {}
      await new Promise(r => setTimeout(r, 400));
      HTMLMediaElement.prototype.play = orig;
      const s = W.tvState();
      return { muted: s.muted, blocked: s.autoplayBlocked };
    }""")
    print('H sim blocked   :', sim, json.dumps(await snap(pg), ensure_ascii=False))
    await pg.mouse.click(640, 40)
    await pg.wait_for_timeout(900)
    print('H after gesture :', json.dumps(await snap(pg), ensure_ascii=False))
    print('errs', errs[:5], 'cerrs', cerrs[:5], 'bad', bad[:3])
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())
