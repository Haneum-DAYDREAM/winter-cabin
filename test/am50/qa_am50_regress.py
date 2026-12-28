import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am50')
from am50_util import *
OWNER = 'omxdw1bhwqkcvsr26'
RES = {}; FAILS = []
def chk(cond, label):
    ok = all(cond.values()) if isinstance(cond, dict) else bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(cond, ensure_ascii=False)[:500]), flush=True)
    if not ok: FAILS.append(label)

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        s0 = await pg.evaluate("() => window.__WT.stealthState()")
        RES['stealth'] = {k: s0.get(k) for k in ['allowed', 'on', 'blocked']}
        chk({'on': s0.get('on') is True}, 'am50 regression: 승이 기기 기본 👻 투명 ON')
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        # 1F: halligalli bots 1~3
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        hg = await pg.evaluate("""async () => { const W = window.__WT; const sleep = (ms) => new Promise(r => setTimeout(r, ms)); const out = {};
            W.leaveHalliQueue(); await sleep(200);
            W.hgBotQuickStart(1); await sleep(300); out.b1 = W.hgRooms();
            W.leaveHalliQueue(); await sleep(250);
            W.enterHalliRoom ? W.enterHalliRoom(1) : null; await sleep(200);
            out.cyc = [];
            for (let i = 0; i < 3; i++) { W.hgCycleBots(); await sleep(150); out.cyc.push(W.hgRooms()); }
            W.leaveHalliQueue(); await sleep(200);
            return out; }""")
        RES['hg'] = hg
        q_counts = [c.get('q3') for c in hg.get('cyc', [])]
        print('HG', json.dumps(hg, ensure_ascii=False)[:300], flush=True)
        # attic mood zone
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        await pg.evaluate("() => window.__WT.atticSeed(10.0, 8.0, Math.PI)")
        for _ in range(20):
            await pg.evaluate("() => window.__WT.debugStep(30, 1/30)")
            m1 = await pg.evaluate("() => window.__WT.atticMood()")
            if m1['lights'] and m1['lights'].get('officeBright'): break
            await pg.wait_for_timeout(150)
        await pg.evaluate("() => window.__WT.atticSeed(0.0, -5.0, Math.PI)")
        for _ in range(20):
            await pg.evaluate("() => window.__WT.debugStep(30, 1/30)")
            m2 = await pg.evaluate("() => window.__WT.atticMood()")
            if m2['lights'] and not m2['lights'].get('officeBright'): break
            await pg.wait_for_timeout(150)
        RES['mood'] = {'office': m1, 'shelter': m2}
        print('MOOD office', json.dumps(m1, ensure_ascii=False)[:300], flush=True)
        print('MOOD shelter', json.dumps(m2, ensure_ascii=False)[:300], flush=True)
        chk({'officeBright': bool(m1['lights'] and m1['lights'].get('officeBright')), 'shelterDark': bool(m2['lights'] and not m2['lights'].get('officeBright'))},
            'am50 유지: 휴식방↔ESN 사무실 존 기반 조명 전환 (z>0.35 사무실 고른 밝기 · z<=0.35 쉼터 밤 무드)')
        frames = await pg.evaluate("() => ({gallery: (window.__WT.world.atticGalleryFrames||[]).length, office: (window.__WT.world.atticOfficeFrames||[]).length})")
        RES['frames'] = frames
        chk({'gallery11': frames['gallery'] == 11, 'office0': frames['office'] == 0}, 'frames intact: 태양이 액자 11개 · 사무실 액자 0개')
        chk({'errs': len(errs) == 0 and len(cerrs) == 0}, 'console errors 0')
        json.dump(RES, open(TMP + 'qa_am50_regress.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('FAILS', FAILS)
        await br.close()
asyncio.run(main())
