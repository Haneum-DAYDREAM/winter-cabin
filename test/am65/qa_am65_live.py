import os, sys, json, asyncio, time, hashlib, urllib.request, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am65')
from am65_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261230am65'
MSG = '직원 모니터에서 미니게임 3종을 즐겨보세요!'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:500] if info != '' else ''), flush=True)


def md5_url(u, tries=12):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(5)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


async def wait_js(pg, js, timeout=10, step=0.15, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js, arg) if arg is not None else await pg.evaluate(js)
        if last:
            return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


NOTICE_JS = """() => {
  const el = document.getElementById('attic-arcade-notice');
  if (!el) return { exists: false };
  const cardEl = el.querySelector('.aan-card'); const r = cardEl.getBoundingClientRect();
  const msg = document.getElementById('attic-arcade-msg');
  const arc = document.getElementById('arcade-modal');
  return { exists: true, on: el.classList.contains('on'), aria: el.getAttribute('aria-hidden'), display: getComputedStyle(el).display,
    open: window.__atticArcadeNotice ? window.__atticArcadeNotice.isOpen() : null, z: +getComputedStyle(el).zIndex, zArcade: arc ? +getComputedStyle(arc).zIndex : null,
    ss: sessionStorage.getItem('wc_attic_arcade_notice_v1'),
    msg: msg ? msg.textContent : null, font: msg ? getComputedStyle(msg).fontFamily : null,
    chips: Array.from(el.querySelectorAll('.aan-chip')).map((c) => c.textContent.trim()),
    okText: (document.getElementById('attic-arcade-ok') || {}).textContent || '',
    card: [r.left, r.top, r.right, r.bottom, r.width, r.height], vw: innerWidth, vh: innerHeight,
    cardScroll: cardEl.scrollHeight, cardClient: cardEl.clientHeight, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight };
}"""

SETTLE_JS = "() => { const e = document.getElementById('attic-arcade-notice'); if (!e || !e.classList.contains('on')) return true; const c = e.querySelector('.aan-card'); return (getComputedStyle(c).transform === 'none' && getComputedStyle(e).opacity === '1') ? true : null; }"


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg = await ctx.new_page()
    errs, cerrs, bad, reqs, posts, bodies = [], [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
    pg.on('request', lambda r: posts.append(f'{r.method} {r.url.split("/")[-1][:40]}') if r.method in ('POST', 'PATCH', 'DELETE') else None)
    pg.on('request', lambda r: bodies.append(r.post_data or '') if (r.method in ('POST', 'PATCH') and '/rest/v1/' in r.url) else None)
    CFG = [{"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"}]

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()      # 실제 Supabase GET 은 그대로 통과
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.goto(LIVE + 'index.html?v=' + VER, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    chk('라이브 캐시버스트: index.html → main.js?v=' + VER + ' → world.js?v=' + VER + ' 로드',
        any('main.js?v=' + VER in u for u in reqs) and any('world.js?v=' + VER in u for u in reqs), reqs[:4])
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)

    n0 = await pg.evaluate(NOTICE_JS)
    chk('라이브: 팝업 요소 배포 확인(#attic-arcade-notice 존재 · 입장 전 숨김 · z 148 < 오락실 150 · 문구 "' + MSG + '")',
        n0.get('exists') and (not n0['on']) and n0['display'] == 'none' and n0['z'] == 148 and n0['zArcade'] == 150 and n0['msg'] == MSG
        and n0['chips'] == ['🟡 팩맨', '🦘 레트로 점프', '🚀 갤러그'] and 'Galmuri' in (n0['font'] or ''),
        {k: n0.get(k) for k in ('exists', 'on', 'z', 'zArcade', 'msg', 'chips', 'font')})

    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2600)
    await pg.evaluate("() => window.__WT.admSubmit('승이짱')")
    await pg.wait_for_timeout(700)
    st = await wait_js(pg, "() => { const s = window.__WT.atticState(); return s.inAttic ? s : null; }", 8, 0.2)
    await pg.wait_for_timeout(500)
    n1 = await pg.evaluate(NOTICE_JS)
    chk('라이브: 다락방 입장(__WT.admSubmit("승이짱") → enterAttic) → 팝업 즉시 노출 (on · display flex · aria-hidden false · sessionStorage 1회 기록)',
        bool(st) and n1['on'] and n1['display'] == 'flex' and n1['aria'] == 'false' and n1['open'] is True and n1['ss'] == '1',
        {'inAttic': bool(st), 'd': {k: n1.get(k) for k in ('on', 'display', 'aria', 'open', 'ss')}})
    chk('라이브: 팝업 문구 정확히 "' + MSG + '" · 3종 칩 · [확인] · Galmuri11 폰트',
        n1['msg'] == MSG and n1['chips'] == ['🟡 팩맨', '🦘 레트로 점프', '🚀 갤러그'] and n1['okText'].strip() == '확인' and 'Galmuri' in (n1['font'] or ''),
        {k: n1.get(k) for k in ('msg', 'chips', 'okText', 'font')})
    await wait_js(pg, SETTLE_JS, 15, 0.25)
    n1b = await pg.evaluate(NOTICE_JS)
    chk('라이브: 데스크톱 1280×800 레이아웃 — 카드 뷰포트 안·중앙 정렬·스크롤 0',
        n1b['card'][0] >= 0 and n1b['card'][1] >= 0 and n1b['card'][2] <= n1b['vw'] and n1b['card'][3] <= n1b['vh']
        and abs((n1b['card'][0] + n1b['card'][2]) / 2 - n1b['vw'] / 2) < 2 and abs((n1b['card'][1] + n1b['card'][3]) / 2 - n1b['vh'] / 2) < 2
        and n1b['cardScroll'] <= n1b['cardClient'] + 1 and n1b['sw'] <= n1b['vw'] and n1b['sh'] <= n1b['vh'],
        {k: n1b.get(k) for k in ('card', 'vw', 'vh', 'cardScroll', 'cardClient', 'sw', 'sh')})

    # 이동 키 차단
    pos0 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    await pg.keyboard.down('w'); await pg.wait_for_timeout(700); await pg.keyboard.up('w')
    pos1 = await pg.evaluate("() => window.__WT.player.pos.toArray().map(v => +v.toFixed(3))")
    chk('라이브: 팝업 표시 중 W 키 → 광장 이동 차단 (위치 불변)', pos0 == pos1, {'pos0': pos0, 'pos1': pos1})

    # [확인] 닫기
    await pg.click('#attic-arcade-ok')
    await pg.wait_for_timeout(300)
    n2 = await pg.evaluate(NOTICE_JS)
    chk('라이브: [확인] 클릭 → 팝업 닫힘 (on=false · display none · open=false) · sessionStorage 기록 유지',
        (not n2['on']) and n2['display'] == 'none' and (not n2['open']) and n2['ss'] == '1',
        {k: n2.get(k) for k in ('on', 'display', 'open', 'ss')})

    # 같은 세션 재입장 → 재노출 없음
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(700)
    n3 = await pg.evaluate(NOTICE_JS)
    chk('라이브: 같은 세션 다락방 재입장 → 팝업 다시 뜨지 않음 (1회 노출)', (not n3['on']) and (not n3['open']) and n3['ss'] == '1',
        {k: n3.get(k) for k in ('on', 'open', 'ss')})

    # 초기화 후 재노출 → 배경 탭으로 닫기
    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(700)
    n4 = await pg.evaluate(NOTICE_JS)
    await pg.mouse.click(30, 420)
    await pg.wait_for_timeout(300)
    n4b = await pg.evaluate(NOTICE_JS)
    chk('라이브: 노출 초기화 후 재입장 → 다시 노출 · 배경(화면 밖) 클릭 → 닫힘', n4['on'] and (not n4b['on']) and (not n4b['open']),
        {'before': n4['on'], 'after': {k: n4b.get(k) for k in ('on', 'display', 'open')}})

    # 초기화 후 재노출 → ESC 닫기
    await pg.evaluate("() => window.__atticArcadeNotice.reset()")
    await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(700)
    n5 = await pg.evaluate(NOTICE_JS)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    n5b = await pg.evaluate(NOTICE_JS)
    chk('라이브: 재노출 → ESC → 닫힘', n5['on'] and (not n5b['on']) and (not n5b['open']),
        {'before': n5['on'], 'after': {k: n5b.get(k) for k in ('on', 'display', 'open')}})

    # 회귀: 모니터 3D 톡 → 팩맨 오락실 (입장 팝업 닫힌 상태)
    await pg.evaluate("""() => { const W = window.__WT, w = W.world; const m = w.atticOfficeMonitors[0];
        m.scr.updateWorldMatrix(true, false); const e = m.scr.matrixWorld.elements; const tx = e[12], ty = e[13], tz = e[14];
        const c = W.camera; c.position.set(tx + m.faceX * 2.7, ty + 0.12, tz + m.faceZ * 2.7); c.lookAt(tx, ty, tz); c.updateMatrixWorld(true);
        const v = W.player.pos.clone().set(tx, ty, tz).project(c); const sx = (v.x * 0.5 + 0.5) * innerWidth, sy = (-v.y * 0.5 + 0.5) * innerHeight; W.tapAt(sx, sy); }""")
    await pg.wait_for_timeout(500)
    stx = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브 회귀: 영업팀 모니터 3D 톡 → 🟡 팩맨 오락실 팝업 오픈 (game=pacman · HUD ❤❤❤/STAGE 1 · 236쿠키)',
        stx['open'] and stx['game'] == 'pacman' and stx['tab'] == 'pacman' and stx['hud']['life'] == '❤❤❤' and stx['hud']['level'] == 'STAGE 1' and stx['pelletsLeft'] == 236,
        {k: stx[k] for k in ('open', 'game', 'tab', 'hud', 'pelletsLeft')})
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(350)
    chk('라이브 회귀: ESC → 오락실 팝업 닫힘 · 입장 팝업은 되살아나지 않음',
        (not (await pg.evaluate("() => window.__WT.arcade.state().open"))) and (not (await pg.evaluate("() => window.__atticArcadeNotice.isOpen()"))), {})

    chk('라이브 콘솔 pageerror=0 · console error=0 · 4xx/5xx 0 · Supabase POST 0건',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and not any('winter_snow' in b for b in bodies),
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3], 'posts': posts[:5]})

    fails = [r for r in RES if not r[1]]
    print('\n==== am65 LIVE SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails: print('FAILED:', f[0], '|', str(f[2])[:500], flush=True)
    await ctx.close(); await br.close(); await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())
