import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am49')
from am49_util import *
OWNER = 'omxdw1bhwqkcvsr26'
RES = {}; FAILS = []
def chk(cond, label):
    ok = all(cond.values()) if isinstance(cond, dict) else bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(cond, ensure_ascii=False)[:500]), flush=True)
    if not ok: FAILS.append(label)

MEASURE = """() => { const W = window.__WT;
    const N = 81, du = 0.050, dv = 0.046, u0 = 0.5, v0 = 0.5;
    const SD = W.snowDrawSlots()[0];
    const D = [];
    for (let j = 0; j < N; j++) { const row = []; for (let i = 0; i < N; i++) {
      const u = u0 - du + (2 * du) * i / (N - 1), v = v0 - dv + (2 * dv) * j / (N - 1);
      row.push(1 - W.snowDrawPixel(u, v));
    } D.push(row); }
    const car = (j, i) => D[j][i] > 0.16;
    let cnt = 0, minJ = N, maxJ = -1, minI = N, maxI = -1;
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) if (car(j, i)) { cnt++; minJ = Math.min(minJ, j); maxJ = Math.max(maxJ, j); minI = Math.min(minI, i); maxI = Math.max(maxI, i); }
    const rowRuns = (j) => { let runs = [], inr = false, a = 0; for (let i = 0; i < N; i++) { const c = car(j, i); if (c && !inr) { inr = true; a = i; } else if (!c && inr) { inr = false; runs.push([a, i - 1]); } } if (inr) runs.push([a, N - 1]); return runs; };
    const wj = []; for (let j = 0; j < N; j++) { const rs = rowRuns(j); wj.push(rs.reduce((s, r) => s + (r[1] - r[0] + 1), 0)); }
    const span = Math.max(1, maxJ - minJ);
    const jTop = minJ + Math.round(span * 0.04), jMid = minJ + Math.round(span * 0.5), jBot = maxJ - Math.round(span * 0.07);
    const jCleft = minJ + Math.round(span * 0.26);
    let symErr = 0, symN = 0;
    for (let j = minJ; j <= maxJ; j++) for (let i = minI; i <= maxI; i++) { const mi = (minI + maxI) - i; symErr += Math.abs(D[j][i] - D[j][mi]); symN++; }
    const maxW = Math.max.apply(null, wj); const maxWJrel = (wj.indexOf(maxW) - minJ) / span;
    const cellU = (2 * du / (N - 1)) * SD.w, cellV = (2 * dv / (N - 1)) * SD.d;
    return { cnt, bbox: [minI, maxI, minJ, maxJ], span,
      topRuns: rowRuns(jTop), midRuns: rowRuns(jMid), bottomRuns: rowRuns(jBot), cleftRuns: rowRuns(jCleft),
      topWidth: wj[jTop], midWidth: wj[jMid], bottomWidth: wj[jBot], maxWidth: maxW, maxWRrel: +maxWJrel.toFixed(2),
      symAvg: +(symErr / symN).toFixed(4), cxRel: +(((minI + maxI) / 2) / (N - 1)).toFixed(3), cyRel: +(((minJ + maxJ) / 2) / (N - 1)).toFixed(3),
      widthM: +(((maxI - minI + 1)) * cellU).toFixed(2), heightM: +(((maxJ - minJ + 1)) * cellV).toFixed(2),
      sizeConst: 0, W: SD.W, H: SD.H, w: SD.w, d: SD.d }; }"""

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, vp={'width': 402, 'height': 711}, mobile=True, owner=OWNER)
        # make sure we are outside
        await pg.evaluate("() => { try { if (window.__WT.state.inCabin) window.__exitCabinForGame(); } catch (e) {} }")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.teleport(64, -13.2)")
        await pg.wait_for_timeout(800)
        ok = await pg.evaluate("() => window.__WT.snowDrawEnter(0)")
        await pg.wait_for_timeout(1800)
        st = await pg.evaluate("() => window.__WT.snowDrawState()")
        print('enter', ok, json.dumps({k: st.get(k) for k in ['active','cur','W','H','cam']}, ensure_ascii=False)[:300], flush=True)
        await pg.evaluate("() => window.__WT.snowDrawSetTool('stamp', 'heart')")
        t = await pg.evaluate("() => window.__WT.snowDrawStampAt('heart', 0.5, 0.5, 0)")
        await pg.wait_for_timeout(500)
        m = await pg.evaluate(MEASURE)
        RES['heart'] = m
        print('HEART', json.dumps(m, ensure_ascii=False), flush=True)
        tipc = (m['bottomRuns'][0][0] + m['bottomRuns'][0][1]) / 2 if len(m['bottomRuns']) == 1 else -99
        chk({'carved': m['cnt'] > 200, 'twoLobesTop': len(m['topRuns']) == 2, 'oneTipBottom': len(m['bottomRuns']) == 1,
             'centeredTip': abs(tipc - 40) <= 3, 'sym': m['symAvg'] < 0.03, 'center': abs(m['cxRel'] - 0.5) < 0.02,
             'smallerW': 0.85 <= m['widthM'] <= 1.2, 'smallerH': 0.75 <= m['heightM'] <= 1.1,
             'ratioWide': 1.0 <= m['widthM'] / m['heightM'] <= 1.3}, '❤️ heart stamp: smaller (~1.0m) & clear heart (2 lobes, V cleft, 1 tip, symmetric)')
        # zoom shot
        await pg.evaluate("() => { const W = window.__WT; W.view.dist = 14; W.snapCamera(); }")
        await pg.wait_for_timeout(900)
        await pg.screenshot(path=TMP + 'heart_stamp_mobile.png')
        await pg.evaluate("() => { const W = window.__WT; W.view.dist = 22; W.snapCamera(); }")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=TMP + 'heart_stamp_mobile_wide.png')
        RES['errs'] = {'page': len(errs), 'console': len(cerrs), 'sample': (errs[:2] + cerrs[:2])}
        print('errs', errs[:3], cerrs[:3], flush=True)
        chk({'errs': len(errs) == 0 and len(cerrs) == 0}, 'snow-draw console errors 0')
        json.dump(RES, open(TMP + 'qa_am49_snow.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('FAILS', FAILS)
        await br.close()
asyncio.run(main())
