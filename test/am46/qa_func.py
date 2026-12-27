import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'

async def poll(pg, js, cond, timeout=30, step=0.25):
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
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 2200)

        # ---------- #1/#2 monitors & desks ----------
        m0 = await pg.evaluate("() => ({m: window.__WT.attMonitors(), s: window.__WT.world._monSteps})")
        await pg.wait_for_timeout(4000)
        m1 = await pg.evaluate("() => ({m: window.__WT.attMonitors(), s: window.__WT.world._monSteps})")
        print('MON before', json.dumps(m0)); print('MON after ', json.dumps(m1))
        print('DESKS', await pg.evaluate("() => window.__WT.attDesks()"))

        # ---------- #5 snowball zone ----------
        await pg.evaluate("() => window.__WT.setSnow(30)")
        await pg.evaluate("() => window.__WT.atticSeed(0, -6, 0)")
        await pg.wait_for_timeout(1200)
        print('SNOW shelter', await pg.evaluate("() => window.__WT.snowballZone()"))
        await pg.evaluate("() => window.__WT.throwSnowball()")
        await pg.wait_for_timeout(400)
        print('SNOW after throw shelter', await pg.evaluate("() => window.__WT.snowballZone()"))
        await pg.evaluate("() => window.__WT.atticSeed(4, 8, 0)")
        await pg.wait_for_timeout(1200)
        print('SNOW office', await pg.evaluate("() => window.__WT.snowballZone()"))
        await pg.evaluate("() => window.__WT.throwSnowball()")
        await pg.wait_for_timeout(400)
        print('SNOW after throw office', await pg.evaluate("() => window.__WT.snowballZone()"))

        # ---------- #9 RPS (win) ----------
        await pg.evaluate("() => window.__WT.atticSeed(-12.6, 3.4, 0.6)")
        await pg.wait_for_timeout(500)
        ys = await poll(pg, "() => window.__WT.rpsState().yoonState", lambda v: v in ('idle',), 30)
        print('yoonState before rps', ys)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()")
        await pg.wait_for_timeout(500)
        print('rps inline', await pg.evaluate("() => window.__WT.rpsState().inlineShown"))
        await pg.evaluate("""() => { window.__rec = []; window.__recT = setInterval(() => { const s = window.__WT.rpsState(); window.__rec.push([Math.round(performance.now()), s.yoonSay, s.bubblesDeer.join('|'), s.bubblesYoon.join('|'), s.yoonState, s.result, s.seq ? ((s.seq.saidResult ? 1 : 0) + ':' + (s.seq.gave ? 1 : 0)) : '-', s.iceVisible, s.coneOnYoon]); }, 40); }""")
        await pg.evaluate("() => { window.__t0 = performance.now(); const R = Math.random; Math.random = () => 0.0; window.__WT.rpsPlay('r'); Math.random = R; }")
        fin = await poll(pg, "() => window.__WT.rpsState()", lambda s: (not s['busy']) and s['rounds'] >= 1 and (s['seq'] is None), 45, 0.25)
        await pg.evaluate("() => clearInterval(window.__recT)")
        rec = await pg.evaluate("() => ({ t0: window.__t0, rec: window.__rec })")
        t0 = rec['t0']; rr = rec['rec']
        def first(pred):
            for e in rr:
                if pred(e): return e[0] - t0
            return None
        print('RPS rec len', len(rr), 'result', fin.get('result'), 'winnerGiven', fin.get('winnerGiven'))
        print('RPS t(deerBubble)', first(lambda e: e[2]), 't(yoonSay)', first(lambda e: e[1]), 't(yoonBubble)', first(lambda e: e[3]), 't(saidResult)', first(lambda e: e[6] != '-' and e[6][0] == '1'), 't(gave)', first(lambda e: e[6] != '-' and e[6][2] == '1'), 't(iceVisible)', first(lambda e: e[7]), 't(coneOnYoon)', first(lambda e: e[8]), 't(done)', rr[-1][0]-t0)
        print('RPS last yoonSay', fin.get('yoonSay'))
        await pg.wait_for_timeout(500)

        # ---------- #8 sneak eat ----------
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, 1.57)")
        await pg.wait_for_timeout(800)
        print('ctx-icecream shown', await pg.evaluate("() => document.getElementById('ctx-icecream').classList.contains('show')"))
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(600)
        print('SNEAK noticed', await pg.evaluate("() => window.__WT.iceStealState()"))
        await pg.wait_for_timeout(3600)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.99; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(600)
        print('SNEAK not noticed', await pg.evaluate("() => ({ st: window.__WT.iceStealState(), ys: window.__WT.rpsState().yoonSay })"))
        await pg.wait_for_timeout(3400)
        # stealth: no notice even with low random
        await pg.evaluate("() => window.__WT.stealthToggle && window.__WT.stealthToggle(true)")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        await pg.wait_for_timeout(700)
        print('SNEAK stealth', await pg.evaluate("() => ({ st: window.__WT.iceStealState(), stealth: window.__WT.stealthState ? window.__WT.stealthState().on : null })"))
        await pg.wait_for_timeout(3200)
        await pg.evaluate("() => window.__WT.stealthToggle && window.__WT.stealthToggle(false)")
        await pg.wait_for_timeout(500)

        # ---------- #3 monitor inspect ----------
        await pg.evaluate("() => window.__WT.atticSeed(0, 6, 0)")
        await pg.wait_for_timeout(400)
        ys = await poll(pg, "() => window.__WT.rpsState().yoonState", lambda v: v in ('idle',), 30)
        print('yoonState before inspect', ys, await pg.evaluate("() => window.__WT.officeInspectState()"))
        ok = await pg.evaluate("() => window.__WT.officeInspect()")
        print('inspect kick', ok)
        st1 = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['state'] == 'monitorWalk', 12, 0.2)
        print('inspect -> walk', st1['state'], st1['banterActive'])
        seen = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['inspectSaid'] >= 1 and s['state'] == 'monitorLook', 45, 0.3)
        print('inspect look', json.dumps(seen, ensure_ascii=False))
        back = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['state'] == 'idle' and s['inspectSaid'] >= 1, 60, 0.3)
        print('inspect back', json.dumps(back, ensure_ascii=False))
        print('errs so far', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
