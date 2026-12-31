"""am82 probe — 전광판 소리 끊김 원인 진단 (현재 코드 am81 기준)
 - 페이지 안에서 HTMLMediaElement 의 currentTime 설정·muted/volume 변경·play/pause 호출·미디어 이벤트를 계수
 - 연말결산(TV_YE) 모드에서 전광판 소리 ON 상태로 N초 관찰 → seek 횟수·muted 플랩핑·play/pause·timeupdate 끊김 확인
usage: python3 test/am82/probe_stutter.py [ye=1] [stage=1] [secs=14]
"""
import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am82')
from am82_util import *

INSTR = r"""
(() => {
  const S = window.__ST = { ctSets: [], mutedSets: [], volSets: [], plays: [], pauses: [], ev: [], t: 0 };
  const now = () => Math.round(performance.now());
  const cp = HTMLMediaElement.prototype;
  for (const prop of ['currentTime', 'muted', 'volume']) {
    const d = Object.getOwnPropertyDescriptor(cp, prop);
    if (!d || !d.set) continue;
    Object.defineProperty(cp, prop, {
      configurable: true,
      get: d.get,
      set(v) {
        const id = this.id || this.tagName;
        let cur = null; try { cur = d.get.call(this); } catch (e) {}
        if (prop === 'currentTime') { if (Math.abs((Number(v) || 0) - (Number(cur) || 0)) > 0.05) S.ctSets.push([now(), id, +(Number(v) || 0).toFixed(2), +(Number(cur) || 0).toFixed(2)]); }
        else if (prop === 'muted') { if (!!v !== !!cur) S.mutedSets.push([now(), id, !!v]); }
        else { if (Math.abs((Number(v) || 0) - (Number(cur) || 0)) > 0.02) S.volSets.push([now(), id, +(Number(v) || 0).toFixed(2)]); }
        d.set.call(this, v);
      },
    });
  }
  const op = cp.play, oq = cp.pause;
  cp.play = function () { S.plays.push([now(), this.id || this.tagName, !!this.muted, +this.volume.toFixed(2)]); return op.apply(this, arguments); };
  cp.pause = function () { S.pauses.push([now(), this.id || this.tagName, !!this.paused]); return oq.apply(this, arguments); };
  for (const ev of ['seeking', 'seeked', 'waiting', 'stalled', 'playing', 'pause', 'play', 'ended', 'suspend', 'ratechange']) {
    document.addEventListener(ev, (e) => {
      const t = e.target; if (!t || !(t instanceof HTMLMediaElement)) return;
      if (ev === 'ratechange' && Math.abs(Number(t.playbackRate) - 1) < 0.001) return;
      S.ev.push([now(), ev, t.id || t.tagName, +(Number(t.currentTime) || 0).toFixed(2), t.paused ? 'P' : 'R', t.muted ? 'M' : 'U', +Number(t.volume || 0).toFixed(2)]);
    }, true);
  }
  S.sample = () => { const el = window.__WT ? window.__WT.tvCurEl && null : null; return null; };
})();
"""

POLL = r"""
() => {
  const W = window.__WT; const S = window.__ST;
  const el = (function () { try { return W.tvCurEl ? W.tvCurEl() : null; } catch (e) { return null; } })();
  return { t: Math.round(performance.now()),
    els: Array.from(document.querySelectorAll('video.tv-src')).map((e) => ({ id: e.id, muted: !!e.muted, paused: !!e.paused, vol: +Number(e.volume || 0).toFixed(2), ct: +(e.currentTime || 0).toFixed(2), rs: e.readyState, seeking: !!e.seeking })),
    nEls: document.querySelectorAll('video.tv-src').length, chans: (() => { try { return W.tvState().channels.length; } catch (e) { return null; } })(),
    tv: (() => { try { const s = W.tvState(); return { idx: s.idx, muted: s.muted, soundByUser: s.soundByUser, paused: s.paused, blocked: s.autoplayBlocked, audibleEls: s.audibleEls }; } catch (e) { return null; } })(),
    o: (() => { try { const o = W.outdoorAudioState(); return { inHall: o.inHall, inCabin: o.inCabin, concMuted: o.concMuted, concSoundByUser: o.concSoundByUser, tvAudibleNow: o.tvAudibleNow, stageSounding: o.stageScreenSounding, bgm: o.bgm, tvBgmPaused: o.tvBgmPaused, winner: W.audioGuardState().winner, audible: W.audioGuardState().audible, boardDist: o.boardDist, boardNear: o.boardNear }; } catch (e) { return null; } })(),
    ye: (() => { try { const y = W.tvYeState(); return { on: y.on, idx: y.idx, curSrc: y.curSrc, pos: y.pos }; } catch (e) { return null; } })(),
    st: { ctSets: S.ctSets.length, mutedSets: S.mutedSets.length, volSets: S.volSets.length, plays: S.plays.length, pauses: S.pauses.length, ev: S.ev.length },
  };
}
"""


async def main():
    ye = (sys.argv[1] if len(sys.argv) > 1 else '1') == '1'
    stage = (sys.argv[2] if len(sys.argv) > 2 else '1') == '1'
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 14.0
    serve()
    if ye:
        CFG[:] = [c for c in CFG if c.get('nickname') != 'tv_yearend_2026']
        CFG.append({"nickname": "tv_yearend_2026", "species": "on@%d" % int(time.time() * 1000), "created_at": "2026-12-31T12:00:00Z"})
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='o_am82_probe', nick='윤슬', extra_init=INSTR)
    print('errs0', errs[:3], cerrs[:3], flush=True)
    await pg.evaluate("""() => { const W = window.__WT; const tb = W.world.tiktokBoard; const ny = tb.group.rotation.y;
        const nx = Math.sin(ny), nz = Math.cos(ny); const p = tb.pos; let dir = 1;
        if (Math.hypot(p.x + nx * 4.2, p.z + nz * 4.2) > Math.hypot(p.x - nx * 4.2, p.z - nz * 4.2)) dir = -1;
        const px = p.x + nx * dir * 4.2, pz = p.z + nz * dir * 4.2;
        W.player.pos.x = px; W.player.pos.z = pz;
        const yaw = Math.atan2(-(p.x - px), -(p.z - pz));
        W.view.yaw = yaw; W.view.pitch = 0.0; W.view.dist = 9.0; return { px, pz }; }""")
    await pg.wait_for_timeout(1600)
    for _ in range(30):
        s = await pg.evaluate(POLL)
        if s['tv'] and s['tv']['idx'] is not None:
            break
        await pg.wait_for_timeout(500)
    print('A boot:', json.dumps(await pg.evaluate(POLL), ensure_ascii=False), flush=True)

    if ye:
        await pg.wait_for_timeout(1500)
        print('B ye ON:', json.dumps(await pg.evaluate(POLL), ensure_ascii=False), flush=True)
    # clear counters after setup
    await pg.evaluate("() => { const S = window.__ST; S.ctSets.length = 0; S.mutedSets.length = 0; S.volSets.length = 0; S.plays.length = 0; S.pauses.length = 0; S.ev.length = 0; }")
    await pg.evaluate("() => window.__WT.tvSetSound(true)")
    await pg.wait_for_timeout(1200)
    print('C tv ON:', json.dumps(await pg.evaluate(POLL), ensure_ascii=False), flush=True)
    if not stage:
        await pg.evaluate("() => { window.__WT.__killStageForProbe = true; }")
    # observe
    t0 = time.time()
    samples = []
    while time.time() - t0 < secs:
        samples.append(await pg.evaluate(POLL))
        await pg.wait_for_timeout(250)
    S = await pg.evaluate("() => { const S = window.__ST; return { ctSets: S.ctSets, mutedSets: S.mutedSets, volSets: S.volSets, plays: S.plays, pauses: S.pauses, ev: S.ev }; }")
    print('=== SUMMARY ===', flush=True)
    print('ctSets', len(S['ctSets']), json.dumps(S['ctSets'][:20]))
    print('mutedSets', len(S['mutedSets']), json.dumps(S['mutedSets'][:40]))
    print('volSets', len(S['volSets']), json.dumps(S['volSets'][:30]))
    print('plays', len(S['plays']), json.dumps(S['plays'][:20]))
    print('pauses', len(S['pauses']), json.dumps(S['pauses'][:20]))
    evs = S['ev']
    from collections import Counter
    print('events', Counter(e[1] for e in evs))
    print('ev sample', json.dumps(evs[:30]))
    # timeupdate gap analysis
    for i, s in enumerate(samples):
        els = [e for e in s['els'] if not e['paused']]
        print('S%02d t=%d tvIdx=%s ye=%s/%s chans=%s els=%s audible=%s winner=%s' % (i, s['t'], s['tv']['idx'] if s['tv'] else None, (s['ye'] or {}).get('idx'), (s['ye'] or {}).get('curSrc'), s['chans'], json.dumps(els), (s['o'] or {}).get('audible'), (s['o'] or {}).get('winner'), ), flush=True)
    print('tv states', [(s['tv']['muted'] if s['tv'] else None, s['tv']['paused'] if s['tv'] else None, s['tv']['soundByUser'] if s['tv'] else None) for s in samples])
    print('audible', [s['o']['audible'] if s['o'] else None for s in samples[::4]])
    print('errs', errs[:5], 'cerrs', cerrs[:5], 'bad', bad[:3])
    await ctx.close(); await br.close(); await p.stop()

asyncio.run(main())
