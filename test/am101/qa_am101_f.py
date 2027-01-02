import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8625; LVER = '20270102am101'; SHOT = HERE + '/shots/'
RES = []
def chk(name, ok, detail=''):
    RES.append((name, bool(ok), str(detail)[:400]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(detail)[:260] if detail else ''), flush=True)

async def main():
    async with async_playwright() as p:
        serve(PORT)
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' not in u: await route.continue_(); return
            if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
            if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:300]))
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101f');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(80):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        E = pg.evaluate
        # ============ #2 얼음 낚시 — 놓치기 + 터치 획득 ============
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-22.6, 0.05, -54.2); window.__WT.coverApi().player.yaw = Math.PI; window.__WT.qaSetView(Math.PI + 0.15, 0.2, 6.2); }")
        await pg.wait_for_timeout(1600)
        await E("() => document.getElementById('ctx-icefish').click()")
        for _ in range(40):
            s = await E("() => window.__WT.iceFish.state()")
            if s['phase'] == 'wait': break
            await pg.wait_for_timeout(150)
        chk('#2 낚시 시작 → 기다리기(wait)', s['phase'] == 'wait', s['phase'])
        await E("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        for _ in range(30):
            s = await E("() => window.__WT.iceFish.state()")
            if s['phase'] == 'bite': break
            await pg.wait_for_timeout(100)
        chk('#2 ! 입질 표시(bite · bang · tap)', s['phase'] == 'bite' and s['bangOn'] and s['tapOn'], json.dumps({'p': s['phase'], 'bang': s['bangOn'], 'tap': s['tapOn']}))
        # 놓치기: 그냥 기다림
        for _ in range(70):
            s2 = await E("() => window.__WT.iceFish.state()")
            if s2['phase'] != 'bite': break
            await pg.wait_for_timeout(150)
        chk('#2 타이밍 놓치면 다시 wait (misses +1)', s2['phase'] == 'wait' and s2['misses'] >= 1, json.dumps({'p': s2['phase'], 'misses': s2['misses']}))
        await E("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        for _ in range(30):
            s = await E("() => window.__WT.iceFish.state()")
            if s['phase'] == 'bite': break
            await pg.wait_for_timeout(100)
        await E("() => document.getElementById('icefish-tap').click()")
        await pg.wait_for_timeout(500)
        s3 = await E("() => ({ st: window.__WT.iceFish.state(), bub: window.__WT.bubbles.map((b) => b.text) })")
        chk('#2 ! 버튼 터치 → 랜덤 획득(result) + 결과 패널 + 머리 위 말풍선', s3['st']['phase'] == 'result' and s3['st']['lastResult'] is not None and s3['st']['resOn'] and s3['st']['catches'] == 1 and any(any(x in b for x in ['🐟', '🐠', '🍥', '🥾', '⛄', '✨', '🧧']) for b in s3['bub']), json.dumps({'res': s3['st']['lastResult'], 'bub': s3['bub']}, ensure_ascii=False)[:260])
        await pg.screenshot(path=SHOT + 'am101_24_icefish_catch.png')
        await E("() => window.__WT.iceFish.stop()")
        # ============ #29 다락방 해먹 → 액자 바로 밑 ============
        await E("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(2600)
        await E("() => { const b = document.getElementById('attic-arcade-ok') || document.getElementById('attic-arcade-x'); if (b) b.click(); const n = document.getElementById('attic-arcade-notice'); if (n) n.style.display = 'none'; }")
        hm = await E("() => window.__WT.world.atticHammocks.map((h) => ({ idx: h.idx, side: h.side, x: +h.pos.x.toFixed(2), z: +h.pos.z.toFixed(2), lie: [+h.liePos.x.toFixed(2), +h.liePos.z.toFixed(2)] }))")
        fr = await E("() => window.__WT.world.atticGalleryFrames.map((f, i) => ({ i, x: +f.position.x.toFixed(2), z: +f.position.z.toFixed(2) }))")
        eastFr = [f for f in fr if f['x'] > 0 and f['z'] < 0]
        near = all(any(abs(h['z'] - f['z']) < 0.3 and abs(h['x']) > 23.5 for f in eastFr) for h in hm if h['side'] == 'east')
        westFr = [f for f in fr if f['x'] < 0 and f['z'] < 0]
        westOk = all(any(abs(h['z'] - f['z']) < 0.3 and abs(h['x']) > 23.5 for f in westFr) for h in hm if h['side'] == 'west')
        chk('#29 해먹이 액자 바로 밑(벽 쪽 x ±24.35 · 액자 z 와 1:1 정렬)', near and westOk and all(abs(h['x']) > 23.5 for h in hm), json.dumps({'hammocks': hm, 'eastFrames': eastFr}, ensure_ascii=False)[:400])
        # 해먹 눕기: 동쪽 해먹 idx 2 (z -4.6)
        h2 = next(h for h in hm if h['idx'] == 2)
        await E("(h) => { const p = window.__WT.coverApi().player.pos; p.set(h.x - 1.6, 220.05, h.z); window.__WT.qaSetView(0, 0.2, 6); }", h2)
        await pg.wait_for_timeout(900)
        await E("() => window.__WT.atticPoseToggle('hammock', 2)")
        await pg.wait_for_timeout(1200)
        ps = await E("() => { const W = window.__WT; const c = W.cabinPoseInfo(); const h = W.world.atticHammocks[2]; const p = W.coverApi().player.pos; return { pose: c.pose, px: +p.x.toFixed(2), pz: +p.z.toFixed(2), blocked: W.am101.hugBlocked(p.x, p.z, 0.05), hy: +p.y.toFixed(2) }; }")
        chk('#29 해먹 눕기 정상(좌표·충돌 없음)', ps['pose'] == 'hammock' and ps['blocked'] is False, json.dumps(ps))
        await pg.screenshot(path=SHOT + 'am101_25_attic_hammock_frame.png')
        # 개인기 버튼도 여전히 동작
        tr = await E("() => { const W = window.__WT; const p = W.coverApi().player.pos; W.taeyangPut(p.x - 1.4, p.z + 0.1, 0); const r = W.taeyangTrick('spin'); return { r, pose: W.cabinPoseInfo().pose }; }")
        await pg.wait_for_timeout(600)
        chk('#29/#27 해먹 눕고 액자 보면서도 개인기 동작', tr['r'] == 'spin' and tr['pose'] == 'hammock', json.dumps(tr, ensure_ascii=False))
        await E("() => window.__WT.atticPoseToggle('stand')")
        chk('#load pageerror 0 (f)', len(errs) == 0, json.dumps(errs[:3], ensure_ascii=False))
        await ctx.close(); await br.close()
    n = sum(1 for r in RES if r[1]); print(f'\n== QA am101 (f) {n}/{len(RES)} PASS ==')
    json.dump([{'name': a, 'ok': b, 'detail': c} for a, b, c in RES], open(HERE + '/qa_am101_result_f.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
