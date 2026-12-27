import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'

async def poll(pg, js, cond, timeout=60, step=0.4):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js)
        if cond(last): return last
        await pg.wait_for_timeout(int(step*1000))
    return last

async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':480,'height':360}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1500)
        print('FPS', await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0>2000) r(n/2); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(()=>r(-n), 6000); })"))
        # skip welcome sequence so hong is idle
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); const W=window.__WT; W.world.atticFridge && (W.world.atticFridge.target = 0); }")
        await pg.wait_for_timeout(600)
        print('HONG0', await pg.evaluate("() => window.__WT.officeInspectState()"))

        # ---- monitors: force ticks ----
        m0 = await pg.evaluate("() => ({m: window.__WT.attMonitors(), s: window.__WT.world._monSteps})")
        await pg.evaluate("() => { for (let i=0;i<20;i++) window.__WT.world.atticOfficeMonitorTick(0.2); }")
        m1 = await pg.evaluate("() => ({m: window.__WT.attMonitors(), s: window.__WT.world._monSteps})")
        print('MON0', json.dumps(m0)); print('MON1', json.dumps(m1))

        # ---- snowball zone ----
        await pg.evaluate("() => window.__WT.setSnow(30)")
        await pg.evaluate("() => window.__WT.atticSeed(0, -6, 0)")
        s1 = await poll(pg, "() => window.__WT.snowballZone()", lambda v: v['btnHidden'] is True, 15, 0.3)
        print('SNOW shelter', s1)
        await pg.evaluate("() => window.__WT.throwSnowball()")
        await pg.wait_for_timeout(400)
        print('SNOW after throw shelter', await pg.evaluate("() => window.__WT.snowballZone()"))
        await pg.evaluate("() => window.__WT.atticSeed(4, 8, 0)")
        s2 = await poll(pg, "() => window.__WT.snowballZone()", lambda v: v['btnHidden'] is False and v['allowed'] is True, 15, 0.3)
        print('SNOW office', s2)
        await pg.evaluate("() => window.__WT.throwSnowball()")
        await pg.wait_for_timeout(400)
        print('SNOW after throw office', await pg.evaluate("() => window.__WT.snowballZone()"))

        # ---- RPS (win) ----
        pos = (await pg.evaluate("() => window.__WT.officeInspectState()"))['pos']
        await pg.evaluate("(p) => window.__WT.atticSeed(p[0] - 1.6, p[1] + 0.4, 0.3)", pos)
        await pg.wait_for_timeout(500)
        ys = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['state'] in ('idle',), 30, 0.3)
        print('yoon before rps', ys['state'], ys['pos'], 'player seeded near', pos)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()")
        await pg.wait_for_timeout(500)
        print('rps inline', await pg.evaluate("() => window.__WT.rpsState().inlineShown"))
        await pg.evaluate("""() => { window.__rec = []; window.__recT = setInterval(() => { const s = window.__WT.rpsState(); window.__rec.push([Math.round(performance.now()), s.yoonSay, s.bubblesDeer.join('|'), s.bubblesYoon.join('|'), s.yoonState, s.result, s.seq ? ((s.seq.saidResult ? 1 : 0) + ':' + (s.seq.gave ? 1 : 0)) : '-', s.iceVisible, s.coneOnYoon]); }, 40); }""")
        await pg.evaluate("() => { window.__t0 = performance.now(); const R = Math.random; Math.random = () => 0.0; window.__WT.rpsPlay('r'); Math.random = R; }")
        fin = await poll(pg, "() => window.__WT.rpsState()", lambda s: (not s['busy']) and (s['seq'] is None) and s['rounds'] >= 1, 150, 0.3)
        await pg.evaluate("() => clearInterval(window.__recT)")
        rec = await pg.evaluate("() => ({ t0: window.__t0, rec: window.__rec })")
        t0 = rec['t0']; rr = rec['rec']
        def first(pred):
            for e in rr:
                if pred(e): return e[0] - t0
            return None
        print('RPS result', fin.get('result'), 'winnerGiven', fin.get('winnerGiven'), 'rec', len(rr))
        print('RPS t(deerBubble)=%s t(yoonSay)=%s t(yoonBubble)=%s t(saidResult)=%s t(gave)=%s t(iceVisible)=%s t(coneOnYoon)=%s t(done)=%s' % (
            first(lambda e: e[2]), first(lambda e: e[1]), first(lambda e: e[3]), first(lambda e: e[6] != '-' and e[6][0] == '1'),
            first(lambda e: e[6] != '-' and e[6][2] == '1'), first(lambda e: e[7]), first(lambda e: e[8]), rr[-1][0]-t0))
        print('RPS first yoon bubbles', [e[3] for e in rr if e[3]][:3], 'deer', [e[2] for e in rr if e[2]][:2], 'last yoonSay', fin.get('yoonSay'))
        await pg.wait_for_timeout(800)

        # ---- sneak eat ----
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, 1.57)")
        sh = await poll(pg, "() => document.getElementById('ctx-icecream').classList.contains('show')", lambda v: v is True, 15, 0.3)
        print('ctx-icecream shown', sh)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(500)
        print('SNEAK noticed', await pg.evaluate("() => window.__WT.iceStealState()"))
        say1 = await poll(pg, "() => window.__WT.rpsState().yoonSay", lambda v: v in ('어! 거기 제 건데!', '아이고, 들겼네요!', '아이고, 들킨네요!') or (v is not None), 20, 0.3)
        print('SNEAK yoonSay', say1)
        await pg.evaluate("() => window.__WT.coneEatStop()")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.99; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(500)
        print('SNEAK not noticed', await pg.evaluate("() => window.__WT.iceStealState()"))
        await pg.wait_for_timeout(2500)
        print('SNEAK yoonSay after quiet', await pg.evaluate("() => window.__WT.rpsState().yoonSay"))
        await pg.evaluate("() => window.__WT.coneEatStop()")
        await pg.wait_for_timeout(500)

        # ---- inspect ----
        print('errs so far', errs[:5], cerrs[:5], bad[:5])
        ys = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['state'] in ('idle',), 30, 0.3)
        await pg.evaluate("() => window.__WT.atticSeed(0, 6, 0)")
        await pg.wait_for_timeout(400)
        ok = await pg.evaluate("() => window.__WT.officeInspect()")
        print('inspect kick', ok, await pg.evaluate("() => window.__WT.officeInspectState()"))
        w1 = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['state'] == 'monitorWalk', 25, 0.2)
        print('inspect walk', w1['state'], w1['pos'], 'hongState', w1['hongState'], w1['banterActive'])
        zs = []
        t0 = time.time()
        while time.time() - t0 < 200:
            s = await pg.evaluate("() => window.__WT.officeInspectState()")
            zs.append((s['state'], s['pos']))
            if s['inspectSaid'] >= 1 and s['state'] == 'monitorLook': break
            await pg.wait_for_timeout(400)
        print('inspect look', json.dumps(s, ensure_ascii=False))
        print('inspect minZ', min(z[1][1] for z in zs), 'states', sorted(set(z[0] for z in zs)))
        t0 = time.time(); done = None
        while time.time() - t0 < 240:
            s = await pg.evaluate("() => window.__WT.officeInspectState()")
            zs.append((s['state'], s['pos']))
            if s['state'] == 'idle' and s['inspectSaid'] >= 1: done = s; break
            await pg.wait_for_timeout(500)
        print('inspect done', json.dumps(done, ensure_ascii=False), 'minZ', min(z[1][1] for z in zs))
        print('errs final', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
