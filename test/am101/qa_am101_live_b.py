import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20270102am101'
DL = '/workspace/downloads/am101/'; os.makedirs(DL, exist_ok=True)
RES = []
def chk(n, ok, d=''):
    RES.append((n, bool(ok), str(d)[:300])); print(('PASS ' if ok else 'FAIL ') + n + (' | ' + str(d)[:240] if d else ''), flush=True)

async def main():
    async with async_playwright() as p:
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' not in u: await route.continue_(); return
            if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
            if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul', has_touch=True, device_scale_factor=1)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:220]))
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101live2');localStorage.setItem('wt_joined','1');localStorage.setItem('wc_browser_guide_v1','1');")
        await pg.goto(LIVE + 'index.html?v=' + LVER, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(900)
        await pg.wait_for_timeout(600)
        E = pg.evaluate
        await E("() => window.__WT.audioSetMusic(true)")
        # 라이브 누수: 예열 후 6회 왕복, 회차별 기록
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1200)
        seq = []
        for i in range(6):
            await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(700)
            await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(700)
            m = await E("() => { const m = window.__WT.coverApi().renderer.info.memory; return { g: m.geometries, t: m.textures }; }")
            seq.append(m)
        dg = seq[-1]['g'] - seq[1]['g']; dt = seq[-1]['t'] - seq[1]['t']
        chk('live: 오두막 6회 왕복 누수 없음(회차별 안정)', abs(dg) <= 2 and abs(dt) <= 2, json.dumps(seq))
        # 소원나무(투표함 왼쪽)
        vl = await E("() => { const t = window.__WT.world.wishTreeVoteLeft; return t ? [t.pos.x, t.pos.z] : null; }")
        chk('live: 위시나무 4곳 존재', bool(vl) and await E("() => window.__WT.wish.trees().length") == 4, json.dumps(vl))
        await E("(p) => { const W = window.__WT; W.coverApi().player.pos.set(p[0] + 2.6, 0.05, p[1] + 3.2); W.qaSetView(Math.PI + 0.28, 0.2, 7.6); }", vl)
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=DL + 'am101_m06_wish_tree.png')
        # 오두막 1층 + 태양이 한복
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2000)
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(0, 120, 8.5); window.__WT.taeyangPut(1.7, 9.7, 0); window.__WT.qaSetView(0.4, 0.16, 3.4); }")
        await pg.wait_for_timeout(1400)
        th = await E("() => { const s = window.__WT.taeyangState(); return { hanbok: s.hanbok, n: s.hanbokMeshes }; }")
        chk('live: 태양이 한복 착용', th['hanbok'] is True and th['n'] >= 5, json.dumps(th))
        await pg.screenshot(path=DL + 'am101_m08_taeyang_hanbok.png')
        # 다락방
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2300)
        await E("() => { const b = document.getElementById('attic-arcade-ok') || document.getElementById('attic-arcade-x'); if (b) b.click(); const n = document.getElementById('attic-arcade-notice'); if (n) n.style.display = 'none'; }")
        ac = await E("() => { const a = window.__WT.am101.atticCarol(); return { playing: a.playing, cozy: !!a.cur.cozy, title: a.cur.title }; }")
        chk('live: 다락방 전용 연주곡 자동 재생', ac['playing'] is True and ac['cozy'] is True, json.dumps(ac, ensure_ascii=False))
        await E("() => { document.getElementById('hud').style.opacity = '0'; }")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=DL + 'am101_m09_attic_room.png')
        # 앨범 성 (정면 근접)
        await E("() => { const W = window.__WT; W.coverApi().player.pos.set(4.0, 220.05, 15.0); W.qaSetView(3.1416, 0.10, 4.4); try { W.deer.root.visible = false; } catch (e) {} }")
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path=DL + 'am101_m10_album_castle.png')
        await E("() => { try { window.__WT.deer.root.visible = true; } catch (e) {} document.getElementById('hud').style.opacity = ''; }")
        # 해먹 (액자 밑)
        await E("() => { const W = window.__WT; const h = W.world.atticHammocks[2]; W.coverApi().player.pos.set(h.pos.x - 1.6, 220.05, h.pos.z); }")
        await pg.wait_for_timeout(500)
        await E("() => window.__WT.atticPoseToggle('hammock', 2)"); await pg.wait_for_timeout(900)
        ps = await E("() => window.__WT.cabinPoseInfo().pose")
        chk('live: 다락방 해먹 눕기(액자 밑)', ps == 'hammock', str(ps))
        await pg.screenshot(path=DL + 'am101_m11_attic_hammock.png')
        await E("() => window.__WT.atticPoseToggle('stand')"); await pg.wait_for_timeout(500)
        ag = await E("() => window.__WT.audioGuardState()")
        chk('live: 다락방 소리 1개만(연주곡)', len(ag['audible']) <= 1 and ag['audible'] == ['atticCarol'], json.dumps({'w': ag['winner'], 'a': ag['audible']}))
        chk('live: pageerror 0', len(errs) == 0, json.dumps(errs[:3], ensure_ascii=False))
        await ctx.close(); await br.close()
    n = sum(1 for r in RES if r[1]); print(f'\n== QA am101 LIVE(b) {n}/{len(RES)} PASS ==')
    json.dump([{'name': a, 'ok': b, 'detail': c} for a, b, c in RES], open(HERE + '/qa_am101_live_result_b.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
