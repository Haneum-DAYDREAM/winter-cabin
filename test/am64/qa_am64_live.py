import os, sys, json, asyncio, time, hashlib, urllib.request, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am64')
from am64_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261230am64'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:500] if info != '' else ''), flush=True)


def md5_url(u, tries=10):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(6)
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
    errs, cerrs, bad, reqs, posts, bodies, rk_resp = [], [], [], [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
    pg.on('response', lambda r: rk_resp.append(r.status) if 'kind=eq.arcade_score' in r.url else None)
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
            await route.continue_()      # 실제 Supabase GET (랭킹 포함) 은 그대로 통과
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
    chk('라이브 캐시버스트: index.html → main.js?v=20261230am63 → world.js?v=20261230am63 로드',
        any('main.js?v=20261230am63' in u for u in reqs) and any('world.js?v=20261230am63' in u for u in reqs), reqs[:4])
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2600)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(2200)

    mons = await pg.evaluate("() => window.__WT.world.atticOfficeMonitors.map((m) => ({ kind: m.kind, label: m.label, x: m.deskX, z: m.deskZ }))")
    chk('라이브: 다락방 직원 모니터 3대 = 영업팀 pacman · 기획팀 jump · 개발팀 galaga (10.2/14.6/18.8)',
        [(m['kind'], m['label']) for m in mons] == [('pacman', '영업팀'), ('jump', '기획팀'), ('galaga', '개발팀')] and [m['x'] for m in mons] == [10.2, 14.6, 18.8], mons)
    ma = await pg.evaluate("() => window.__WT.attMonitors()")
    await pg.evaluate("() => { for (let i = 0; i < 24; i++) window.__WT.attMonTick(0.2); }")
    mb = await pg.evaluate("() => window.__WT.attMonitors()")
    chk('라이브: 모니터 3대 화면 틱 동작 (24틱 → frames +24 · pacman 쿠키 감소 · jump②galaga 점수 변화)',
        all(b['frames'] - a['frames'] == 24 for a, b in zip(ma, mb)) and (mb[0]['pelletsLeft'] < ma[0]['pelletsLeft'] or mb[0]['pac'] != ma[0]['pac'])
        and mb[1]['score'] > ma[1]['score'] and (mb[2]['score'] > ma[2]['score'] or mb[2]['hits'] > ma[2]['hits']),
        {'fr': [b['frames'] - a['frames'] for a, b in zip(ma, mb)], 'pac': [ma[0].get('kind'), ma[0]['pelletsLeft'], mb[0]['pelletsLeft']], 's': [mb[1]['score'], mb[2]['score']]})

    # 3D 톡(모니터 0 · 영업팀 pacman)
    await pg.evaluate("""() => { const W = window.__WT, w = W.world; const m = w.atticOfficeMonitors[0];
        m.scr.updateWorldMatrix(true, false); const e = m.scr.matrixWorld.elements; const tx = e[12], ty = e[13], tz = e[14];
        const c = W.camera; c.position.set(tx + m.faceX * 2.7, ty + 0.12, tz + m.faceZ * 2.7); c.lookAt(tx, ty, tz); c.updateMatrixWorld(true);
        const v = W.player.pos.clone().set(tx, ty, tz).project(c); const sx = (v.x * 0.5 + 0.5) * innerWidth, sy = (-v.y * 0.5 + 0.5) * innerHeight; W.tapAt(sx, sy); }""")
    await pg.wait_for_timeout(500)
    st0 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 영업팀 모니터 3D 톡 → 🟡 팩맨 팝업 오픈 (game=pacman · 탭 pacman · HUD ❤❤❤/STAGE 1 · 236쿠키 · 유령 4)',
        st0['open'] and st0['game'] == 'pacman' and st0['tab'] == 'pacman' and st0['hud']['life'] == '❤❤❤' and st0['hud']['level'] == 'STAGE 1'
        and st0['pelletsLeft'] == 236 and len(st0['ghostModes']) == 4, {k: st0[k] for k in ('open', 'game', 'tab', 'hud', 'pelletsLeft', 'ghostModes')})
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(400)

    # 상황 버튼(영업팀 = 팩맨)
    await pg.evaluate("() => { const W=window.__WT; const OY=W.world.atticOriginY; W.player.pos.set(11.35, OY+0.04, 4.9); W.player.baseY=OY+0.04; W.deer.root.position.copy(W.player.pos); }")
    shown = await wait_js(pg, "() => document.getElementById('ctx-arcade-pacman').classList.contains('show') && !document.getElementById('ctx-arcade-jump').classList.contains('show') && !document.getElementById('ctx-arcade-galaga').classList.contains('show') ? 'ok' : null", 12, 0.2)
    lbl = await pg.evaluate("() => document.querySelector('#ctx-arcade-pacman .lbl').textContent + '|' + document.querySelector('#ctx-arcade-pacman .emo').textContent")
    chk('라이브: 영업팀 책상 근처 → [🟡 팩맨 하기] 상황 버튼만 표시 · 벽돌깨기 버튼 없음',
        shown == 'ok' and lbl == '팩맨 하기|🟡' and (await pg.evaluate("() => !document.getElementById('ctx-arcade-breakout')")), {'shown': shown, 'lbl': lbl})
    await pg.evaluate("() => document.getElementById('ctx-arcade-pacman').click()")
    await pg.wait_for_timeout(500)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: [팩맨 하기] 버튼 → 🟡 팩맨 팝업 오픈 (HUD ❤❤❤ · STAGE 1 · 힌트 스와이프/방향키 · D-pad 표시)',
        st['open'] and st['game'] == 'pacman' and '스와이프' in st['hint'] and (await pg.evaluate("() => getComputedStyle(document.getElementById('arcade-dpad')).display")) == 'grid',
        {k: st[k] for k in ('open', 'game', 'hud', 'hint')})

    # 팩맨: 방향키 이동 + 쿠키 +10 → 파워 펠렛 → 유령 포획 → 게임오버 → 랭킹
    await pg.evaluate("() => window.__WT.arcade.pause(true)")
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 30)")
    await pg.keyboard.press('ArrowLeft')
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 20)")
    p1 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 팩맨 PC 방향키 ← 이동 · 쿠키 +10 · HUD SCORE/BEST 반영 · 남은 쿠키 감소',
        p1['pac']['tx'] < 10 and p1['cookies'] >= 5 and p1['score'] == 10 * p1['cookies'] and p1['pelletsLeft'] == 236 - p1['cookies']
        and p1['hud']['score'] == str(p1['score']).zfill(6), {'pac': p1['pac'], 'score': p1['score'], 'cookies': p1['cookies'], 'hud': p1['hud']})
    await pg.evaluate("() => window.__WT.arcade.warp(2, 21)")
    await pg.keyboard.press('ArrowLeft')
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 4)")
    p2 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 파워 펠렛(+50) → 6초 겁먹음 · 유령 파랑(frightened)',
        p2['pac']['tx'] == 1 and p2['pac']['ty'] == 21 and p2['powerT'] > 4.5 and p2['frightened'] >= 1 and p2['ghostModes'][0] == 'frightened',
        {k: p2[k] for k in ('pac', 'powerT', 'frightened', 'ghostModes', 'score')})
    before = p2['score']
    await pg.evaluate("() => window.__WT.arcade.ghostWarp(0, 1, 21, 'frightened')")
    await pg.evaluate("() => window.__WT.arcade.tick(0.02, 1)")
    p3 = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 겁먹은 유령 포획 +200 (연속 보너스 첫 단) · ghostsEaten 1 · eaten 상태',
        p3['score'] - before == 200 and p3['ghostsEaten'] == 1 and p3['ghostModes'][0] == 'eaten', {'d': p3['score'] - before, 'ghostsEaten': p3['ghostsEaten'], 'modes': p3['ghostModes']})
    await pg.evaluate("() => window.__WT.arcade.tick(0.05, 8)")
    await pg.evaluate("() => window.__WT.arcade.gameOver()")
    await pg.wait_for_timeout(500)
    go = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 팩맨 게임 오버 → NEW BEST 오버레이 · 최고점수 갱신 · 승이(테스트) 저장 생략(POST 0건)',
        go['over'] and go['overShown'] and 'NEW BEST' in go['overTitle'] and go['bestSaved'] == go['score'] and (go['lastSubmit'] or {}).get('reason') == 'test_or_stealth'
        and not any('winter_snow' in b for b in bodies), {k: go[k] for k in ('score', 'overTitle', 'overScore', 'lastSubmit', 'skipDb', 'bestSaved')})
    await pg.evaluate("() => document.getElementById('arcade-over-rank').click()")
    rk = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); const e = document.querySelector('#arcade-rk-list .arc-rk-empty'); const loaded = s.rankRows > 0 || (e && !e.textContent.includes('불러오는')); return (s.rankShown && loaded) ? s : null; }", 12) or await pg.evaluate("() => window.__WT.arcade.state()")
    rk_empty = await pg.evaluate("() => { const e = document.querySelector('#arcade-rk-list .arc-rk-empty'); return e ? e.textContent : null; }")
    chk('라이브: 🏆 랭킹 보기 → 실제 Supabase arcade_score GET 200 · 🟡 팩맨 TOP 10 패널 표시 (기록 없으면 빈 상태 안내) · 내 최고점수 표기',
        rk['rankShown'] and '팩맨 TOP 10' in rk['rankTitle'] and (rk['rankRows'] > 0 or ('아직 기록이 없어요' in (rk_empty or '')))
        and ('내 최고점수 ' + str(go['score']).zfill(6)) in rk['rankMe'] and len(rk_resp) >= 1 and rk_resp[-1] == 200,
        {'rows': rk['rankRows'], 'title': rk['rankTitle'], 'me': rk['rankMe'], 'empty': rk_empty, 'http': rk_resp[-3:], 'first': rk['rankFirst']})
    await pg.evaluate("() => window.__WT.arcade.closeRank()")
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.arcade.retry()")
    await pg.wait_for_timeout(400)
    rt = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: [다시 하기] 재시작 (점수 0 · 목숨 3 · STAGE 1 · 236쿠키 · 오버레이 해제)',
        (not rt['over']) and (not rt['overShown']) and rt['score'] == 0 and rt['lives'] == 3 and rt['stage'] == 1 and rt['pelletsLeft'] == 236,
        {k: rt[k] for k in ('open', 'over', 'score', 'lives', 'stage', 'pelletsLeft')})

    # 탭으로 갤러그 → 드래그 이동 · 자동 연사 점수
    await pg.click('#arcade-tabs .arc-tab[data-game="galaga"]')
    g0 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.game === 'galaga' && s.startT <= 0) ? s : null; }", 12)
    cb = await pg.evaluate("() => window.__WT.arcade.canvas()")
    await pg.mouse.move(cb['x'] + cb['w'] * 0.5, cb['y'] + cb['h'] * 0.7); await pg.mouse.down()
    await pg.mouse.move(cb['x'] + cb['w'] * 0.3, cb['y'] + cb['h'] * 0.7, steps=8)
    s1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.ship && s.ship[0] < 150 ? s : null; }", 6)
    await pg.mouse.up()
    s2 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return s.score > 0 ? s : null; }", 16)
    chk('라이브: 탭 [🚀 갤러그] 회귀 — 좌우 드래그 이동 + 자동 연사 점수 증가 (HUD 반영 · D-pad 숨김)',
        bool(g0) and bool(s1) and bool(s2) and s2['score'] > 0 and s2['hud']['score'] == str(s2['score']).zfill(6)
        and (await pg.evaluate("() => getComputedStyle(document.getElementById('arcade-dpad')).display")) == 'none',
        {'ship': s1['ship'] if s1 else None, 'score': s2['score'] if s2 else None})

    # 탭으로 레트로 점프 → 탭 점프 → 2단 점프
    await pg.click('#arcade-tabs .arc-tab[data-game="jump"]')
    j0 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.game === 'jump' && s.startT <= 0) ? s : null; }", 12)
    cbj = await pg.evaluate("() => window.__WT.arcade.canvas()")
    await pg.mouse.click(cbj['x'] + cbj['w'] * 0.5, cbj['y'] + cbj['h'] * 0.6)
    j1 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[1] < 396 && s.p[2] >= 1 && !s.p[3]) ? s : null; }", 4, 0.04)
    await pg.keyboard.press('Space')
    j2 = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.p && s.p[2] >= 2) ? s : null; }", 3, 0.04)
    chk('라이브: 탭 [🦘 레트로 점프] 회귀 — 화면 탭 점프(jumps 1) → Space 2단 점프(jumps 2)',
        bool(j0) and bool(j1) and bool(j2) and j2['p'][2] == 2, {'j1': j1['p'] if j1 else None, 'j2': j2['p'] if j2 else None})
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(350)
    cl = await pg.evaluate("() => ({ open: window.__WT.arcade.state().open, modal: document.getElementById('arcade-modal').classList.contains('open') })")
    chk('라이브: ESC → 오락실 팝업 닫힘 (open=false · modal hidden)', (not cl['open']) and (not cl['modal']), cl)

    chk('라이브 콘솔 pageerror=0 · console error=0 · 4xx/5xx 0 · arcade_score POST 0건',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and not any('winter_snow' in b for b in bodies),
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3], 'posts': posts[:5]})

    fails = [r for r in RES if not r[1]]
    print('\n==== am64 LIVE SUMMARY: %d/%d PASS, %d FAIL ====' % (len(RES) - len(fails), len(RES), len(fails)), flush=True)
    for f in fails: print('FAILED:', f[0], '|', str(f[2])[:500], flush=True)
    await ctx.close(); await br.close(); await p.stop()
    sys.exit(0 if not fails else 1)


asyncio.run(main())
