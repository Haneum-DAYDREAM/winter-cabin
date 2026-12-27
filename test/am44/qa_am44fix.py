"""am44fix — 관리자 패널(#admin-panel) 모바일 390x844 검수: 세로 카드 복구·스크롤·닫기(×)·겹침."""
import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import start_server, launch, WS_BLOCK, CFG_ROWS, ARGS, PORT
from playwright.async_api import async_playwright

VER = '20261228am44fix'
OUT = '/workspace/downloads/am44fix_admin_panel_mobile.png'
OUT2 = '/workspace/downloads/am44fix_admin_panel_mobile_bottom.png'


async def route(page):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await page.route('**/rest/v1/**', _route)


async def boot(br, query, unlock=True):
    ctx = await br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url) else None)
    await route(pg)
    await pg.add_init_script(WS_BLOCK)
    if unlock:
        await pg.add_init_script("try { sessionStorage.setItem('wc_admin_v1', '1'); } catch (e) {}")
    await pg.goto(f'http://127.0.0.1:{PORT}/?v={VER}{query}', wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2400)
    try:
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2400)
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"):
            break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m) { m.classList.remove('open'); m.style.display = 'none'; } }")
    return ctx, pg, errs, cerrs, bad


PANEL_JS = """() => {
  const p = document.getElementById('admin-panel');
  const cs = getComputedStyle(p);
  const r = p.getBoundingClientRect();
  const fab = document.getElementById('admin-fab');
  const fr = fab ? fab.getBoundingClientRect() : null;
  // panel 밖에서 보이는 버튼·링크들의 사각형
  const others = [];
  for (const el of document.querySelectorAll('button, a')) {
    if (p.contains(el)) continue;
    const s = getComputedStyle(el);
    if (s.display === 'none' || s.visibility === 'hidden' || opacityZero(el)) continue;
    const b = el.getBoundingClientRect();
    if (b.width < 1 || b.height < 1) continue;
    if (b.right <= 0 || b.bottom <= 0 || b.left >= innerWidth || b.top >= innerHeight) continue;
    if (!el.id && !(el.className || '').toString().trim()) continue;
    const inter = !(b.right <= r.left || b.left >= r.right || b.bottom <= r.top || b.top >= r.bottom);
    others.push({ id: el.id || (el.className || '').toString().split(' ')[0], r: [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)], inter });
  }
  function opacityZero(e) { let x = e; while (x && x !== document.body) { if (parseFloat(getComputedStyle(x).opacity) === 0) return true; x = x.parentElement; } return false; }
  const btn = p.querySelector('.ap-btn');
  const bcs = btn ? getComputedStyle(btn) : null;
  const closeBtn = document.getElementById('ap-close');
  const ccs = closeBtn ? getComputedStyle(closeBtn) : null;
  const cr = closeBtn ? closeBtn.getBoundingClientRect() : null;
  return {
    classes: p.className, display: cs.display, position: cs.position, zIndex: cs.zIndex,
    width: Math.round(r.width), height: Math.round(r.height), left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), bottom: Math.round(r.bottom),
    vw: innerWidth, vh: innerHeight, maxHeight: cs.maxHeight, overflowY: cs.overflowY, overflowX: cs.overflowX,
    borderRadius: cs.borderRadius, bgImage: cs.backgroundImage.slice(0, 90), borderTop: cs.borderTopWidth + ' ' + cs.borderTopColor,
    scrollH: p.scrollHeight, clientH: p.clientHeight, scrollW: p.scrollWidth, clientW: p.clientWidth, scrollTop: p.scrollTop,
    fab: fr ? [Math.round(fr.left), Math.round(fr.top), Math.round(fr.right), Math.round(fr.bottom)] : null,
    fabDisplay: fab ? getComputedStyle(fab).display : null,
    others, btnStyle: bcs ? { bg: bcs.backgroundColor, color: bcs.color, border: bcs.borderTopWidth + ' ' + bcs.borderTopColor, radius: bcs.borderRadius, fontSize: bcs.fontSize, padding: bcs.padding } : null,
    closeStyle: ccs ? { w: Math.round(cr.width), h: Math.round(cr.height), padding: ccs.padding, radius: ccs.borderRadius, bg: ccs.backgroundColor, fontSize: ccs.fontSize } : null,
    closeInsideHead: closeBtn ? !!closeBtn.closest('.ap-head') : false,
  };
}"""


def show(tag, d):
    print(f'[{tag}]', json.dumps(d, ensure_ascii=False), flush=True)


async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        # ---------- 1) ?admin=1 + 잠금해제(sessionStorage) : 실제 관리자 흐름 ----------
        ctx, pg, errs, cerrs, bad = await boot(br, '&admin=1')
        st = await pg.evaluate(PANEL_JS)
        show('admin=1 unlocked OPEN', st)
        assert st['display'] == 'block', st['display']
        assert st['zIndex'] == '120', st['zIndex']
        assert st['width'] <= 390 and st['left'] >= 0 and st['right'] <= 390 and st['top'] >= 0 and st['bottom'] <= 844, st
        assert st['scrollH'] > st['clientH'] and st['overflowY'] == 'auto', (st['scrollH'], st['clientH'], st['overflowY'])
        await pg.screenshot(path=OUT)
        print('shot', OUT, flush=True)
        # 세로 스크롤 실제 동작
        sc = await pg.evaluate("""() => { const p = document.getElementById('admin-panel'); p.scrollTop = 99999; return { top: p.scrollTop, max: p.scrollHeight - p.clientHeight }; }""")
        print('[scroll]', sc, flush=True)
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=OUT2)
        await pg.evaluate("() => { document.getElementById('admin-panel').scrollTop = 0; }")
        await pg.wait_for_timeout(300)
        # 닫기(×) 실제 터치 탭
        await pg.tap('#ap-close')
        await pg.wait_for_timeout(600)
        st2 = await pg.evaluate("""() => { const p = document.getElementById('admin-panel'); return { classes: p.className, display: getComputedStyle(p).display }; }""")
        print('[after tap ×]', st2, flush=True)
        assert st2['display'] == 'none', st2
        # FAB 다시 열기 → 닫기
        await pg.tap('#admin-fab')
        await pg.wait_for_timeout(600)
        st3 = await pg.evaluate("""() => { const p = document.getElementById('admin-panel'); return { classes: p.className, display: getComputedStyle(p).display }; }""")
        print('[after tap 🛠️]', st3, flush=True)
        assert st3['display'] == 'block', st3
        await pg.tap('#admin-fab')
        await pg.wait_for_timeout(600)
        st4 = await pg.evaluate("""() => { const p = document.getElementById('admin-panel'); return { classes: p.className, display: getComputedStyle(p).display }; }""")
        print('[after tap 🛠️ again]', st4, flush=True)
        assert st4['display'] == 'none', st4
        print('errs', errs[:4], 'cerrs', cerrs[:4], 'bad', bad[:4], flush=True)
        await ctx.close()

        # ---------- 2) ?admin 없음 + 잠금해제(.on 만) : 브리프의 #admin-panel.on 상태 ----------
        ctx, pg, errs, cerrs, bad = await boot(br, '')
        st = await pg.evaluate(PANEL_JS)
        show('no-admin unlocked (.on only) OPEN', st)
        assert 'on' in st['classes'] and 'open' not in st['classes'], st['classes']
        assert st['display'] == 'block', st['display']
        assert st['zIndex'] == '120' and st['width'] <= 330, st
        await pg.tap('#ap-close')
        await pg.wait_for_timeout(600)
        st2 = await pg.evaluate("""() => { const p = document.getElementById('admin-panel'); return { classes: p.className, display: getComputedStyle(p).display }; }""")
        print('[no-admin after tap ×]', st2, flush=True)
        assert st2['display'] == 'none', st2
        print('errs', errs[:4], 'cerrs', cerrs[:4], 'bad', bad[:4], flush=True)
        await ctx.close()
        await br.close()
    print('ALL OK', flush=True)


asyncio.run(main())
