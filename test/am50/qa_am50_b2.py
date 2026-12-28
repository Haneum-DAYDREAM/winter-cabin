import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am50')
from am50_util import *
OWNER = 'omxdw1bhwqkcvsr26'
FAILS = []


def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:400]), flush=True)
    if not ok: FAILS.append(label)
    return ok


async def step(pg, n=40, dt=1/30):
    await pg.evaluate("([n, dt]) => window.__WT.debugStep(n, dt)", [n, dt])


async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
        # ---- #7 액자 보고 있을 때 자동 전환 정지 ----
        fr = await pg.evaluate("() => window.__WT.atticFrames()")
        gi = min(range(len(fr)), key=lambda i: fr[i]['z']); f = fr[gi]
        await pg.evaluate("(a) => { const W = window.__WT; W.atticSeed(a.x, a.z + 8.0, Math.PI); W.view.yaw = 0; W.view.pitch = 0.18; W.view.dist = 9; }", f)
        await step(pg, 90, 1/30); await pg.wait_for_timeout(800)
        gv = await pg.evaluate("""(gi) => { const W = window.__WT; const c = W.camera; const d = new W.player.pos.constructor(); c.getWorldDirection(d); const fp = W.world.atticGalleryFrames[gi].getWorldPosition(new W.player.pos.constructor()); const to = fp.clone().sub(c.position); const dist = to.length(); to.normalize(); return { dist: +dist.toFixed(1), dot: +to.dot(d).toFixed(2) }; }""", gi)
        g0 = await pg.evaluate("() => window.__WT.galleryAutoState()")
        await pg.evaluate("(gi) => window.__WT.galleryAutoDue(gi, 150)", gi)
        await pg.wait_for_timeout(1500)
        g1 = await pg.evaluate("() => window.__WT.galleryAutoState()")
        print('GAL', gi, gv, json.dumps({'before': g0['idx'][gi], 'after': g1['idx'][gi], 'nextAt': g1['nextAt'][gi], 'auto': g1['autoCount'] - g0['autoCount']}), flush=True)
        chk(gv['dist'] < 38 and gv['dot'] > 0.3 and g1['idx'][gi] == g0['idx'][gi] and g1['nextAt'][gi] < 10, '액자 보고 있을 때(시야 안): 자동 전환 안 됨 · due 연기', {'gi': gi, 'nextAt': g1['nextAt'][gi]})
        # 시야 밖: 재개
        await pg.evaluate("(a) => { const W = window.__WT; W.atticSeed(a.x, a.z + 16.0, 0); W.view.yaw = Math.PI; W.view.pitch = 0.18; W.view.dist = 9; }", f)
        await step(pg, 90, 1/30); await pg.wait_for_timeout(800)
        g2 = await pg.evaluate("() => window.__WT.galleryAutoState()")
        await pg.evaluate("(gi) => window.__WT.galleryAutoDue(gi, 150)", gi)
        await pg.wait_for_timeout(1500)
        g3 = await pg.evaluate("() => window.__WT.galleryAutoState()")
        chk(g3['idx'][gi] != g2['idx'][gi], '안 보고 있을 땐 자동 전환 재개', {'gi': gi})
        # 수동 클릭(cycle)은 보고 있어도 즉시 바뀐다 — cycle 함수 직접 호출은 __WT 에 없으면 생략
        # ---- #6 조명: 사용자 반려로 am50 조명 변경은 원복(HEAD=am48/am49 그대로) 확인 ----
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, 0)")
        m0 = None
        for _ in range(60):
            await pg.wait_for_timeout(400)
            m0 = await pg.evaluate("() => window.__WT.atticMood()")
            if m0['lights'] and not m0['lights'].get('officeBright'): break
        print('MOOD0', json.dumps({'exp': m0['exposure'], 'sky': m0['skyDimK'], 'shelter': m0['lights']['shelterLight'], 'ambAttic': m0['lights']['ambAttic'], 'officeBright': m0['lights']['officeBright']}), flush=True)
        chk((not m0['lights'].get('officeBright')) and abs(m0['exposure'] - 0.84) < 0.02 and abs(m0['lights']['shelterLight'] - 14) < 0.3, '조명 원복(k=0 놀이방): am44 밤 무드(14) · exp 0.84 · officeBright false', m0['lights'])
        await pg.evaluate("() => window.__WT.atticSeed(4, 9, 0)")
        m1 = None
        for _ in range(60):
            await pg.wait_for_timeout(400)
            m1 = await pg.evaluate("() => window.__WT.atticMood()")
            if m1['lights'] and m1['lights'].get('officeBright'): break
        print('MOOD1', json.dumps({'exp': m1['exposure'], 'sky': m1['skyDimK'], 'shelter': m1['lights']['shelterLight'], 'ambAttic': m1['lights']['ambAttic'], 'atticAmb': m1['lights']['atticAmb'], 'officeBright': m1['lights']['officeBright']}), flush=True)
        chk(m1['lights'].get('officeBright') and abs(m1['lights']['atticAmb'] - 2.0) < 0.05 and abs(m1['lights']['ambAttic'] - 190) < 1 and abs(m1['lights']['officeLight'] - 70) < 1, '조명 원복(k=1 사무실): am48/0e23fdb 고른 조명(atticAmb 2.0 · 190/70/120 · officeBright true)', m1['lights'])
        print('errs', len(errs), errs[:3], cerrs[:3], flush=True)
        print('FAILS', FAILS, flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
