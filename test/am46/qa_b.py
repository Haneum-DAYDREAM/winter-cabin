import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def poll(pg, js, cond, timeout=60, step=0.3):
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
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1200)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        print('FPS', await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0>2000) r(n/2); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(()=>r(-n), 6000); })"))
        # RPS
        pos = (await pg.evaluate("() => window.__WT.officeInspectState()"))['pos']
        await pg.evaluate("(p) => window.__WT.atticSeed(p[0] - 1.6, p[1] + 0.4, 0.3)", pos)
        await pg.wait_for_timeout(500)
        ys = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['state'] in ('idle',), 30, 0.3)
        print('yoon before rps', ys['state'], ys['pos'], 'player near', pos)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()")
        await pg.wait_for_timeout(500)
        print('rps inline', await pg.evaluate("() => window.__WT.rpsState().inlineShown"))
        await pg.evaluate("""() => { window.__rec = []; window.__recT = setInterval(() => { const s = window.__WT.rpsState(); window.__rec.push([Math.round(performance.now()), s.yoonSay, s.bubblesDeer.join('|'), s.bubblesYoon.join('|'), s.yoonState, s.result, s.seq ? ((s.seq.saidResult ? 1 : 0) + ':' + (s.seq.gave ? 1 : 0)) : '-', s.iceVisible, s.coneOnYoon]); }, 40); }""")
        await pg.evaluate("() => { window.__t0 = performance.now(); const R = Math.random; Math.random = () => 0.0; window.__WT.rpsPlay('r'); Math.random = R; }")
        fin = await poll(pg, "() => window.__WT.rpsState()", lambda s: (not s['busy']) and (s['seq'] is None) and s['rounds'] >= 1, 120, 0.3)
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
        print('RPS bubbles', [ (e[2], e[3], e[1]) for i,e in enumerate(rr) if i==0 or (e[2],e[3],e[1]) != (rr[i-1][2], rr[i-1][3], rr[i-1][1])][:12])
        # draw result (lose): force ypick so player loses: pick 's', ypick 'r'
        await poll(pg, "() => window.__WT.rpsState()", lambda s: s['yoonState'] == 'idle', 40, 0.3)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { window.__t0 = performance.now(); const R = Math.random; Math.random = () => 0.99; window.__WT.rpsPlay('s'); Math.random = R; }")
        await pg.wait_for_timeout(200)
        print('RPS2 immediate', await pg.evaluate("() => { const s = window.__WT.rpsState(); return { yoonSay: s.yoonSay, deer: s.bubblesDeer, yoon: s.bubblesYoon, result: s.result, state: s.yoonState }; }"))
        fin2 = await poll(pg, "() => window.__WT.rpsState()", lambda s: (not s['busy']) and (s['seq'] is None), 60, 0.3)
        print('RPS2 lose end', fin2.get('result'), fin2.get('yoonSay'), 'rounds', fin2.get('rounds'))
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
