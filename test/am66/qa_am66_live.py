import os, sys, json, asyncio, time, hashlib, urllib.request, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am66')
from am66_util import *

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261230am66'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'
ATTIC_TOP = ['한음이바라기', '밤비즈1호', '별똥별', '쿠키몬스터', '유령사냥꾼']


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:600] if info != '' else ''), flush=True)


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


ATOM_TAP_JS = """([x,y,z]) => { const W = window.__WT; const v = W.player.pos.clone().set(x, y, z); v.project(W.camera);
  const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
  W.tapAt(sx, sy); return { sx: +sx.toFixed(1), sy: +sy.toFixed(1) }; }"""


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
    pg.set_default_timeout(120000)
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
    chk('라이브 캐시버스트: main.js?v=' + VER + ' → world.js?v=' + VER + ' 로드',
        any('main.js?v=' + VER in u for u in reqs) and any('world.js?v=' + VER in u for u in reqs), reqs[:4])
    await pg.evaluate("() => { try { window.__WT.stealthToggle(false); } catch (e) {} }")
    await pg.wait_for_timeout(300)

    info = await pg.evaluate("""() => { const w = window.__WT.world; const L = (w.cabinArcade && w.cabinArcade.list) || [];
      return { n: L.length, kinds: L.map(c => c.kind), labels: L.map(c => c.label), keys: L.map(c => c.key), xs: L.map(c => c.x), z: L[0] ? L[0].z : null,
        title: (document.getElementById('arcade-title') || {}).textContent, hasFn: typeof w.cabinArcadeTick }; }""")
    chk('라이브: 1층 오두막 미니 오락기 3대 존재(팩맨 7.50 · 레트로 점프 6.10 · 갤러그 4.70 · z 19.50 · cabin_* 키)',
        info['n'] == 3 and info['kinds'] == ['pacman', 'jump', 'galaga'] and info['labels'] == ['팩맨', '레트로 점프', '갤러그']
        and info['keys'] == ['cabin_pacman', 'cabin_jump', 'cabin_galaga'] and info['xs'] == [7.5, 6.1, 4.7] and info['z'] == 19.5, info)

    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2600)
    a0 = await pg.evaluate("() => window.__WT.world.cabinArcadeState()")
    a1 = await wait_js(pg, "(f0) => { const s = window.__WT.world.cabinArcadeState(); return s[0].frames > f0[0] ? s : null; }", 30, 0.25, [x['frames'] for x in a0]) or await pg.evaluate("() => window.__WT.world.cabinArcadeState()")
    chk('라이브: 1층 오두막에서 오락기 화면 자동 갱신(프레임 증가) · 캔버스 96×120', all(s['canvas'] == [96, 120] for s in a1) and a1[0]['frames'] > a0[0]['frames'], {'f0': [x['frames'] for x in a0], 'f1': [x['frames'] for x in a1]})

    await pg.evaluate("() => { const W=window.__WT; W.player.pos.set(6.1, 120.04, 15.6); W.player.baseY = 120.04; W.player.speed = 0; W.player.moving = false; W.deer.root.position.copy(W.player.pos); W.player.yaw = 0; W.player.targetYaw = 0; W.view.yaw = Math.PI; W.view.pitch = 0.20; W.view.dist = 8.8; }")
    await wait_js(pg, "() => window.__WT.view.target.distanceTo(window.__WT.player.pos) < 1.4", 25, 0.25)
    await pg.wait_for_timeout(400)
    tap = await pg.evaluate(ATOM_TAP_JS, [7.5, 121.5, 19.44])   # 팩맨 오락기
    await pg.wait_for_timeout(600)
    st = await pg.evaluate("() => window.__WT.arcade.state()")
    chk('라이브: 1층 팩맨 오락기 톡 → 팝업 · venue=cabin · 헤더 "🕹️ 1층 오두막 오락기 · 팩맨" · venue-cabin 클래스',
        st['open'] and st['game'] == 'pacman' and st['venue'] == 'cabin' and st['title'] == '🕹️ 1층 오두막 오락기 · 팩맨' and st['rankKey'] == 'cabin_pacman'
        and await pg.evaluate("() => document.getElementById('arcade-modal').classList.contains('venue-cabin')"), {'tap': tap, 'state': {k: st.get(k) for k in ('open', 'game', 'venue', 'title', 'rankKey')}})

    # 1층 랭킹 (실제 Supabase — 아직 1층 기록이 없어야 한다: 2층 기록이 절대 보이면 안 됨)
    await pg.evaluate("() => window.__WT.arcade.rank('pacman', { force: true })")
    stc = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && (s.rankRows > 0 || (document.getElementById('arcade-rk-list').textContent || '').indexOf('아직 기록이 없어요') >= 0)) ? s : null; }", 12, 0.2) or await pg.evaluate("() => window.__WT.arcade.state()")
    rows_c = await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map(r => (r.querySelector('.arc-rk-nick')||{}).textContent || '')")
    empty_c = await pg.evaluate("() => (document.getElementById('arcade-rk-list').textContent || '').indexOf('아직 기록이 없어요') >= 0")
    chk('라이브: 1층 팩맨 랭킹 제목 "🏆 1층 오두막 오락기 · 팩맨 TOP 10" · 실제 DB에 섞인 2층 기록 없음(아직 1층 기록 없음 → 빈 안내) · 내 최고점수/안내문 표시',
        stc['rankTitle'] == '🏆 1층 오두막 오락기 · 팩맨 TOP 10'
        and (len(rows_c) == 0 and empty_c or all(not any(a in n for a in ATTIC_TOP) for n in rows_c))
        and '내 최고점수' in stc['rankMe'] and '테스트 닉네임은 랭킹에 저장되지 않아요' in stc['rankMe'],
        {'title': stc['rankTitle'], 'rows': rows_c[:5], 'empty': empty_c, 'me': stc['rankMe']})
    await pg.screenshot(path=TMP + 'live_cabin_rank.png')
    await pg.evaluate("() => window.__WT.arcade.closeRank()")
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    # 2층 기존 랭킹 — 실제 DB 기록 그대로(1층 키와 안 섞임)
    await pg.evaluate("() => window.__WT.arcade.open('pacman', { venue: 'attic' })")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.arcade.rank('pacman', { force: true, venue: 'attic' })")
    sta = await wait_js(pg, "() => { const s = window.__WT.arcade.state(); return (s.rankShown && (s.rankRows > 0 || (document.getElementById('arcade-rk-list').textContent || '').indexOf('아직 기록이 없어요') >= 0)) ? s : null; }", 12, 0.2) or await pg.evaluate("() => window.__WT.arcade.state()")
    rows_a = await pg.evaluate("() => Array.from(document.querySelectorAll('#arcade-rk-list .arc-rk-row')).map(r => (r.querySelector('.arc-rk-nick')||{}).textContent || '')")
    chk('라이브: 2층 다락방 팩맨 랭킹(회귀) 제목 "🏆 2층 다락방 오락실 · 팩맨 TOP 10" · 헤더 "🕹️ 2층 다락방 오락실 · 팩맨" · venue-cabin 해제',
        sta['rankTitle'] == '🏆 2층 다락방 오락실 · 팩맨 TOP 10' and sta['title'] == '🕹️ 2층 다락방 오락실 · 팩맨' and sta['venue'] == 'attic'
        and not await pg.evaluate("() => document.getElementById('arcade-modal').classList.contains('venue-cabin')"), {'title': sta['rankTitle'], 'rows': rows_a[:6], 'rowsN': sta['rankRows']})
    await pg.evaluate("() => window.__WT.arcade.closeRank()")
    await pg.evaluate("() => window.__WT.arcade.close()")
    await pg.wait_for_timeout(300)

    arc_bodies = [b for b in bodies if 'arcade' in b]
    chk('라이브: 오류 0건 · arcade_score POST 0건(승이(테스트) 저장 생략 가드 유지)',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and len(arc_bodies) == 0,
        {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3], 'post': len(arc_bodies)})

    print('\n==== LIVE SUMMARY %d/%d PASS ====' % (sum(1 for _, ok, _ in RES if ok), len(RES)))
    for n, ok, _ in RES:
        if not ok: print('FAILED:', n)
    open(TMP + 'qa_am66_live_result.json', 'w', encoding='utf-8').write(json.dumps([{'name': n, 'ok': ok, 'info': str(i)[:2000]} for n, ok, i in RES], ensure_ascii=False, indent=1))
    try:
        await ctx.close(); await br.close(); await p.stop()
    except Exception as e:
        print('close warn', e)


asyncio.run(main())
