import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8607
LVER = '20270102am100'
SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
NOTES = []

class Sess:
    def __init__(self):
        self.w = 390; self.h = 844; self.pg = None; self.ctx = None; self.br = None; self.errs = []

async def open_sess(p, w=390, h=844, label='m'):
    s = Sess(); s.w = w; s.h = h
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    s.br = await launch(p)
    s.ctx = await s.br.new_context(viewport={'width': w, 'height': h}, timezone_id='Asia/Seoul', has_touch=True, device_scale_factor=1)
    s.pg = await s.ctx.new_page()
    s.pg.on('pageerror', lambda e: s.errs.append('PAGEERR ' + str(e)[:200]))
    s.pg.on('console', lambda m: s.errs.append('CONSOLE[' + m.type + '] ' + m.text[:200]) if (m.type == 'error' or 'WebGL' in m.text or 'context' in m.text.lower()) else None)
    await s.pg.route('**/rest/v1/**', _route)
    await s.pg.add_init_script(WS_BLOCK)
    await s.pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam100mob01');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
    await s.pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
    await s.pg.wait_for_timeout(2600)
    try:
        if await s.pg.is_visible('#gift-notice.on'): await s.pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await s.pg.is_visible('#intro-start'):
            await s.pg.fill('#intro-nick', '승이(테스트)'); await s.pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception: pass
    await s.pg.wait_for_timeout(1800)
    await s.pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(80):
        if await s.pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await s.pg.wait_for_timeout(800)
    await s.pg.wait_for_timeout(800)
    return s

async def snap(s, name, wait=1200):
    await s.pg.wait_for_timeout(wait)
    await s.pg.screenshot(path=SHOT + name)
    lost = await s.pg.evaluate("() => { try { return window.__WT.coverApi().renderer.getContext().isContextLost(); } catch (e) { return null; } }")
    NOTES.append({'shot': name, 'ctxLost': lost, 'errs': len(s.errs)})
    print('SHOT', name, 'ctxLost=', lost, flush=True)

async def main():
    serve(PORT)
    async with async_playwright() as p:
        # ---------------- Session A: 광장 (390×844)
        s = await open_sess(p, 390, 844)
        g = s.pg.evaluate
        await g("() => window.__WT.audioSetMusic(true)")
        # 3호 눈밭
        await g("""() => { const a = window.__WT.coverApi(); const sl = window.__WT.snowDrawSlots()[2];
          a.player.pos.set(0, 0.08, sl.z1 + 1.6); a.player.yaw = Math.PI; window.__WT.qaSetView(0.0, 0.46, 34); }""")
        await snap(s, 'am100_m01_snow3_plaza.png', 2200)
        # 3호 그리기 화면 (모바일)
        await g("() => window.__WT.snowDrawEnter(2)")
        await snap(s, 'am100_m02_snow3_draw.png', 1600)
        await g("() => window.__WT.snowDrawExit()")
        await s.ctx.close(); await s.br.close()

        # ---------------- Session B: 오두막 1층 (390×844)
        s = await open_sess(p, 390, 844)
        g = s.pg.evaluate
        await g("() => window.__WT.audioSetMusic(true)")
        await g("() => window.__enterCabinForGame()")
        await snap(s, 'am100_m03_cabin_light.png', 2600)
        # 왼쪽 위 쿠션(idx3) 착석 뷰
        await g("() => { window.__WT.cabinSeatSit(3); }")
        await snap(s, 'am100_m04_seat3_view.png', 1800)
        await g("() => { window.__WT.cabinSeatSit(3); }")
        await s.pg.wait_for_timeout(600)
        # 소원나무 — 방 안쪽 카메라가 보이게: 나무 북동쪽에 서서 바라봄
        await g("""() => { const a = window.__WT.coverApi(); const t = window.__WT.world.cabinWishTree.pos;
          window.__WT.wish.inject(7); a.player.pos.set(t.x + 2.5, 120, t.z - 3.4); a.player.yaw = Math.atan2(t.x - (t.x + 2.5), t.z - (t.z - 3.4)); window.__WT.qaSetView(Math.PI - 0.34, 0.16, 6.9); }""")
        await snap(s, 'am100_m05_cabin_wish_tree.png', 2000)
        await g("() => window.__WT.wish.inject(0)")
        # 액자 7·8 (태양이 세로 사진) — 남쪽 벽 앞에서 북서쪽? 카메라가 보게 서쪽에서
        await g("""() => { const a = window.__WT.coverApi(); a.player.pos.set(14.2, 120, 13.0); a.player.yaw = Math.PI; window.__WT.qaSetView(Math.PI, 0.20, 11.5); }""")
        await snap(s, 'am100_m06_taeyang_frames.png', 2200)
        # 태양이 개인기 버튼 + 포즈
        await g("() => { const a = window.__WT.coverApi(); a.player.pos.set(2.0, 120, 10.2); window.__WT.taeyangPut(4.2, 10.6, 0); }")
        await s.pg.wait_for_timeout(900)
        await snap(s, 'am100_m07_trick_button.png', 1200)
        await g("() => { window.__WT.taeyangTrick('highfive'); window.__WT.debugStep(9, 0.05); }")
        await snap(s, 'am100_m08_trick_highfive.png', 900)
        await g("() => window.__WT.debugStep(40, 0.05)")
        await g("() => { window.__WT.taeyangPut(3.4, 10.6, 0); }")
        await s.pg.wait_for_timeout(400)
        await g("() => { window.__WT.taeyangHugStart(); window.__WT.debugStep(14, 0.05); }")
        await snap(s, 'am100_m09_hug.png', 900)
        await g("() => window.__WT.debugStep(40, 0.05)")
        await s.ctx.close(); await s.br.close()

        # ---------------- Session C: 다락방 (390×844)
        s = await open_sess(p, 390, 844)
        g = s.pg.evaluate
        await g("() => window.__WT.audioSetMusic(true)")
        await g("() => window.__enterCabinForGame()")
        await s.pg.wait_for_timeout(1200)
        await g("() => window.__WT.atticEnter()")
        await s.pg.wait_for_timeout(1800)
        await g("() => { try { window.__atticArcadeNotice && window.__atticArcadeNotice.hide(); } catch (e) {} const ok = document.getElementById('attic-arcade-ok'); if (ok && ok.offsetParent) ok.click(); }")
        await s.pg.wait_for_timeout(300)
        await g("""() => { const a = window.__WT.coverApi(); a.player.pos.set(4.0, window.__WT.world.atticOriginY + 0.05, 13.2); a.player.yaw = 0; window.__WT.qaSetView(Math.PI, 0.22, 6.0); }""")
        await snap(s, 'am100_m10_castle_palace.png', 2200)
        await s.ctx.close(); await s.br.close()

        # ---------------- Session D: 402×874 한복/프로필
        s = await open_sess(p, 402, 874)
        g = s.pg.evaluate
        await g("() => document.getElementById('who-open')?.click() || document.getElementById('btn-profile')?.click()")
        await snap(s, 'am100_m11_profile_swatch.png', 1400)
        await s.ctx.close(); await s.br.close()
    print('NOTES', json.dumps(NOTES, ensure_ascii=False))
asyncio.run(main())
