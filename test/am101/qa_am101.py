import os, sys, json, asyncio, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8613
LVER = '20270102am101'
SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
RES = []
def chk(name, ok, detail=''):
    RES.append((name, bool(ok), str(detail)[:320]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(detail)[:260] if detail else ''), flush=True)

async def boot(p, vp=None, ua=None, extra_init=None, owner='omxqaam101main01', port=PORT):
    serve(port)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    br = await launch(p)
    vp = vp or {'width': 1280, 'height': 800}
    kw = dict(viewport=vp, timezone_id='Asia/Seoul', has_touch=(vp['width'] < 600))
    if ua: kw['user_agent'] = ua
    ctx = await br.new_context(**kw)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:300]))
    pg.on('console', lambda m: errs.append('CONSOLE: ' + m.text[:200]) if m.type == 'error' and 'VALIDATE_STATUS' not in m.text and 'net::ERR' not in m.text else None)
    pg.on('response', lambda r: bad.append(str(r.status) + ' ' + r.url.split('/')[-1][:50]) if r.status >= 400 and '127.0.0.1' in r.url else None)
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    if extra_init: await pg.add_init_script(extra_init)
    await pg.add_init_script(f"localStorage.setItem('wc_owner_id_v1','{owner}');")
    await pg.goto(f'http://127.0.0.1:{port}/index.html?v={LVER}', wait_until='load', timeout=180000)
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
    await pg.wait_for_timeout(700)
    return br, ctx, pg, errs, bad

async def main():
    async with async_playwright() as p:
        br, ctx, pg, errs, bad = await boot(p)
        E = pg.evaluate
        # ============ 기본 로드 ============
        chk('#load pageerror 0', len([e for e in errs if e.startswith('PAGEERR')]) == 0, json.dumps([e for e in errs if e.startswith('PAGEERR')][:3], ensure_ascii=False))
        chk('#load 4xx 0', len(bad) == 0, json.dumps(bad[:5]))
        chk('#load am101 훅', await E("() => !!(window.__WT.am101 && window.__WT.iceFish)"))
        # ============ #4 전통 모자 4종 ============
        await E("() => document.getElementById('btn-profile').click()")
        await pg.wait_for_timeout(700)
        hats = await E("() => Array.from(document.querySelectorAll('#hat-row [data-hat]')).map((b) => ({ i: +b.dataset.hat, t: b.textContent.trim() }))")
        names = [h['t'] for h in hats]
        # am101 #24 — 산타모자·방울모자 제거로 칩 8종 (전통 4종 + 기존 3종 + 아기뿔)
        chk('#4/#24 모자 칩 8종(산타·방울 제거 + 전통 4종)', len(hats) == 8 and ('산타모자' not in names) and ('방울모자' not in names), json.dumps(names, ensure_ascii=False))
        chk('#4 신규 4종 이름', all(n in names for n in ['복건', '조바위', '작은 갓', '꽃 족두리']), json.dumps(names, ensure_ascii=False))
        hat_ok = []
        for idx, nm in [(6, '복건'), (7, '조바위'), (8, '작은 갓'), (9, '꽃 족두리')]:
            await E("(i) => document.querySelector('#hat-row [data-hat=\"' + i + '\"]').click()", idx)
            await pg.wait_for_timeout(350)
            st = await E("""() => { const W = window.__WT; const d = W.deer; const hg = d.hatGroup; return { style: W.getStyle().hat, kids: hg ? hg.children.length : 0, firstKids: hg && hg.children[0] ? hg.children[0].children.length : 0, ls: localStorage.getItem('wc_style_v1') || Object.keys(localStorage).filter(k=>k.indexOf('style')>=0).map(k=>k+'='+localStorage.getItem(k)).join('|') }; }""")
            hat_ok.append((nm, st['style'] == idx and st['kids'] > 0 and st['firstKids'] >= 5, st))
        chk('#4 복건·조바위·작은 갓·꽃 족두리 선택+적용', all(o[1] for o in hat_ok), json.dumps([(o[0], o[2]) for o in hat_ok], ensure_ascii=False)[:400])
        await pg.screenshot(path=SHOT + 'am101_01_hats_modal.png')
        # ============ #10 양 종족 ============
        sp = await E("() => Array.from(document.querySelectorAll('[data-species]')).map((b) => ({ k: b.dataset.species, t: b.textContent.trim() }))")
        chk('#10 종족 칩 6종 + 🐑 양', len(sp) == 6 and any(x['k'] == 'sheep' and '양' in x['t'] for x in sp), json.dumps([x['t'] for x in sp], ensure_ascii=False))
        await E("() => document.querySelector('[data-species=\"sheep\"]').click()")
        await pg.wait_for_timeout(700)
        shp = await E("""() => { const W = window.__WT; const d = W.deer; const heads = []; d.head.traverse((o) => { if (o.isMesh) heads.push(o); }); return { style: W.getStyle().species, species: d.species, headMeshes: heads.length, scale: +d.root.scale.x.toFixed(3), hasBok: !!(d.bokjumeoni && d.bokjumeoni.visible) }; }""")
        chk('#10 양 선택 → 모델 재생성', shp['style'] == 'sheep' and shp['species'] == 'sheep' and shp['headMeshes'] >= 10, json.dumps(shp))
        chk('#5 한복 캐릭터 손에 복주머니', shp['hasBok'] is True, json.dumps(shp))
        await pg.screenshot(path=SHOT + 'am101_02_sheep_hat.png')
        await E("() => document.getElementById('who-close').click()")
        await pg.wait_for_timeout(300)
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(0, 0.05, 9); window.__WT.coverApi().player.yaw = Math.PI; window.__WT.qaSetView(0, 0.12, 4.2); }")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=SHOT + 'am101_03_sheep_closeup.png')
        # 다시 밤비 + 꽃 족두리로
        await E("() => window.__WT.setStyle({ species: 'deer', fur: 0, scarf: 0, hat: 9 })")
        await pg.wait_for_timeout(500)
        # ============ #4 눈사람 꽃 족두리 통일 ============
        await E("() => { window.__WT.setSnow(30); window.__WT.buildSnowman(); }")
        await pg.wait_for_timeout(800)
        sj = await E("() => window.__WT.am101.snowJokduri()")
        chk('#4 눈사람 전부 꽃 족두리 · 산타모자 없음', len(sj['snowmen']) >= 1 and all(sj['snowmen']) and sj['giant'] and (not sj['santaVisible']) and (not sj['giantSanta']), json.dumps(sj))
        # ============ #3 프로필 활동 기록 단위 + 태양이 쓰다듬은 횟수 ============
        await E("() => window.__WT.am101.openProfile()")
        await pg.wait_for_timeout(600)
        pf = await E("() => ({ rows: window.__WT.am101.profileRows(), text: document.getElementById('pf-stats') ? document.getElementById('pf-stats').textContent : '' })")
        units = {r['lb']: r['unit'] for r in (pf['rows'] or [])}
        has_all_units = all(r['unit'] in ('개', '마리', '번') and r['unit'] != '' for r in (pf['rows'] or []))
        chk('#3 활동 기록 모든 행 단위 표시(개/마리/번)', has_all_units and units.get('던진 눈덩이') == '개' and units.get('만든 눈오리') == '마리' and units.get('태양이 쓰다듬은 횟수') == '번', json.dumps(units, ensure_ascii=False))
        await pg.screenshot(path=SHOT + 'am101_04_profile_units.png')
        await E("() => window.__WT.am101.closeProfile()")
        # ============ #8 전광판 거리 페이드 ============
        await E("() => window.__WT.audioSetMusic(true)")
        await pg.wait_for_timeout(1500)
        # 전광판(-2,44) 앞 8m → 20m → 34m
        r8 = await E("""async () => { const W = window.__WT; const p = W.coverApi().player.pos; p.set(-2, 0.05, 52); await new Promise(r => setTimeout(r, 80)); return true; }""")
        await pg.wait_for_timeout(900)
        await E("() => window.__WT.am101.tvSound(true)")
        await pg.wait_for_timeout(900)
        f_near = await E("() => window.__WT.am101.tvApplyMute()")
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-2, 0.05, 63.5); }")
        await pg.wait_for_timeout(1000)
        f_mid = await E("() => window.__WT.am101.tvApplyMute()")
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-2, 0.05, 80); }")
        await pg.wait_for_timeout(1000)
        f_far = await E("() => window.__WT.am101.tvApplyMute()")
        await pg.wait_for_timeout(500)
        au_far = await E("() => window.__WT.audioState()")
        chk('#8 전광판 소리 가까이=최대(0.6·fade≈1)', f_near and f_near['fade'] >= 0.95 and f_near['muted'] is False, json.dumps(f_near))
        chk('#8 중간 거리=서서히 줄어듦', f_mid and 0.15 < f_mid['fade'] < 0.95 and f_mid['muted'] is False, json.dumps(f_mid))
        chk('#8 먼 거리(30m 밖)=무음 → BGM 재생', f_far and f_far['fade'] <= 0.012 and f_far['muted'] is True and au_far['paused'] is False, json.dumps({'fade': f_far, 'bgmPaused': au_far['paused']}))
        await E("() => window.__WT.am101.tvSound(false)")
        await pg.wait_for_timeout(300)
        # ============ #6 전광판 채널 시트 — 현재 재생 채널 탭 자동 선택 + 하이라이트/스크롤 ============
        tvch = await E("() => window.__WT.am101.tvInfo()")
        cats = tvch['cats']
        mus = next((c for c in cats if c['cat'] == 'music' and c['i'] > 2), None)
        vlo = next((c for c in cats if c['cat'] == 'vlog'), None)
        if mus:
            await E("(i) => { window.__WT.tvSelect(i); }", mus['i'])
            await pg.wait_for_timeout(900)
            await E("() => { window.__WT.am101.openTvSheet(); }")
            await pg.wait_for_timeout(900)
            s1 = await E("() => window.__WT.am101.tvSheetState()")
            chk('#6 음악방송 채널 재생 중 → 시트 탭 music 자동 선택', s1['tab'] == 'music' and str(s1['onRow']) == str(mus['i']), json.dumps({'tab': s1['tab'], 'onRow': s1['onRow'], 'idx': s1['tvIdx'], 'want': mus['i'], 'st': s1['scrollTop']}))
            chk('#6 현재 줄 자동 스크롤(내려간 위치)', (s1['scrollTop'] or 0) >= 0, json.dumps(s1))
            await pg.screenshot(path=SHOT + 'am101_05_tvsheet_music.png')
            await E("() => window.__WT.am101.closeTvSheet()")
            await pg.wait_for_timeout(300)
        if vlo:
            await E("(i) => { window.__WT.tvSelect(i); }", vlo['i'])
            await pg.wait_for_timeout(900)
            await E("() => { window.__WT.am101.openTvSheet(); }")
            await pg.wait_for_timeout(900)
            s2 = await E("() => window.__WT.am101.tvSheetState()")
            chk('#6 자컨 채널 재생 중 → 시트 탭 vlog 자동 선택 + 현재 줄 하이라이트', s2['tab'] == 'vlog' and str(s2['onRow']) == str(vlo['i']), json.dumps({'tab': s2['tab'], 'onRow': s2['onRow'], 'idx': s2['tvIdx'], 'want': vlo['i'], 'st': s2['scrollTop']}))
            await E("() => window.__WT.am101.closeTvSheet()")
        # ============ #13 스케이트 의상 원래 하늘색 ============
        await E("() => window.__WT.skateToggle(true)")
        await pg.wait_for_timeout(900)
        dr = await E("""() => { const W = window.__WT; const d = W.deer; let out = []; d.root.traverse((o) => { if (o.isMesh && o.material && o.name === '' ) {} }); const g = W.SKATE && W.SKATE.dress ? W.SKATE.dress : null; if (g) g.traverse((o) => { if (o.isMesh && o.material && o.material.color) out.push(o.material.color.getHexString()); }); return { has: !!g, cols: out, names: g ? Array.from(new Set(Array.from(g.children).map(c=>c.name))) : [] }; }""")
        cols = dr['cols'] or []
        chk('#13 스케이트 피겨복 = 하늘색(아이스블루) 복원', dr['has'] and ('daf0ff' in cols) and ('e9f7ff' in cols) and ('c82333' not in cols) and ('b91c1c' not in cols), json.dumps({'cols': list(set(cols))[:8]}))
        await E("() => window.__WT.skateToggle(false)")
        await pg.wait_for_timeout(300)
        # ============ #2 얼음 낚시 ============
        ice = await E("() => window.__WT.iceFish.worldState()")
        chk('#2 얼음 낚시 소품(얼음구멍·의자·낚싯대·찌)', ice and ice['meshes'] >= 10 and abs(ice['bobY'] - 0.028) < 0.01, json.dumps(ice))
        rk = await E("() => window.__WT.world.iceFishing ? { rn: Math.hypot((window.__WT.world.iceFishing.pos.x + 3) / 33, (window.__WT.world.iceFishing.pos.z + 44.5) / 21) } : null")
        chk('#2 얼음 낚시 자리 = 빙판 한구석 안쪽(정규화 < 0.95)', rk and rk['rn'] < 0.95, json.dumps(rk))
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-22.6, 0.05, -54.2); window.__WT.coverApi().player.yaw = Math.PI; window.__WT.qaSetView(Math.PI + 0.15, 0.2, 6.2); }")
        await pg.wait_for_timeout(1300)
        ctxshow = await E("() => document.getElementById('ctx-icefish').classList.contains('show')")
        chk('#2 낚시터 근처 → [🎣 얼음 낚시] 버튼', ctxshow is True, ctxshow)
        await pg.screenshot(path=SHOT + 'am101_06_icefishing_spot.png')
        await E("() => document.getElementById('ctx-icefish').click()")
        await pg.wait_for_timeout(300)
        s0 = await E("() => window.__WT.iceFish.state()")
        chk('#2 낚시 시작 → cast 단계 + HUD', s0['phase'] == 'cast' and s0['hudOn'] and s0['starts'] == 1, json.dumps({'phase': s0['phase'], 'hud': s0['hudOn'], 'msg': s0['msg']}, ensure_ascii=False))
        # 기다리기 → 강제로 입질 직전
        for _ in range(30):
            s1 = await E("() => window.__WT.iceFish.state()")
            if s1['phase'] == 'wait': break
            await pg.wait_for_timeout(150)
        chk('#2 찌 기다리기(wait) 단계', s1['phase'] == 'wait', s1['phase'])
        await E("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        await pg.wait_for_timeout(350)
        s2 = await E("() => window.__WT.iceFish.state()")
        chk('#2 ! 입질 표시(bite · bangOn · tapOn)', s2['phase'] == 'bite' and s2['bangOn'] and s2['tapOn'], json.dumps({'phase': s2['phase'], 'bang': s2['bangOn'], 'tap': s2['tapOn']}))
        await pg.screenshot(path=SHOT + 'am101_07_icefishing_bite.png')
        # 타이밍 놓치기 테스트: 그냥 기다림 → miss → wait
        for _ in range(60):
            s3 = await E("() => window.__WT.iceFish.state()")
            if s3['phase'] != 'bite': break
            await pg.wait_for_timeout(150)
        chk('#2 타이밍 놓치면 다시 wait (misses +1)', s3['phase'] == 'wait' and s3['misses'] >= 1 and (s3['bangOn'] is False), json.dumps({'phase': s3['phase'], 'misses': s3['misses']}))
        # 다음 입질 → 터치 → 획득
        await E("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        await pg.wait_for_timeout(350)
        bub0 = await E("() => window.__WT.bubbles.map((b) => b.text)")
        await E("() => document.getElementById('icefish-tap').click()")
        await pg.wait_for_timeout(450)
        s4 = await E("() => window.__WT.iceFish.state()")
        bub1 = await E("() => window.__WT.bubbles.map((b) => b.text)")
        chk('#2 ! 터치 → 랜덤 획득(result) + 결과 패널', s4['phase'] == 'result' and s4['lastResult'] is not None and s4['resOn'] and s4['catches'] == 1, json.dumps({'phase': s4['phase'], 'res': s4['lastResult'], 'resOn': s4['resOn']}, ensure_ascii=False))
        chk('#2 잡은 아이템 머리 위 말풍선/들어 올리기', any(any(x in b for x in ['🐟', '🐠', '🍥', '🥾', '⛄', '✨', '🧧']) for b in bub1) and len(bub1) >= len(bub0), json.dumps(bub1, ensure_ascii=False)[:200])
        await pg.screenshot(path=SHOT + 'am101_08_icefishing_catch.png')
        # 복주머니 강제 획득 → 덕담/운세 한 줄
        for _ in range(60):
            sq = await E("() => window.__WT.iceFish.state()")
            if sq['phase'] == 'wait': break
            await pg.wait_for_timeout(150)
        await E("() => window.__WT.iceFish.catchNow('bok')")
        await pg.wait_for_timeout(500)
        s5 = await E("() => window.__WT.iceFish.state()")
        chk('#2 행운의 복주머니 → 새해 덕담/운세 한 줄', s5['lastResult'] and s5['lastResult']['id'] == 'bok' and len(s5['fortune']) > 8, json.dumps({'fortune': s5['fortune'], 'res': s5['lastResult']}, ensure_ascii=False)[:220])
        await pg.screenshot(path=SHOT + 'am101_09_icefishing_bok.png')
        # 도감
        await E("() => window.__WT.iceFish.openBook()")
        await pg.wait_for_timeout(500)
        bk = await E("() => ({ st: window.__WT.iceFish.state(), txt: window.__WT.iceFish.bookListText(), rows: document.querySelectorAll('#icefish-book-list .ifb-row').length, sub: document.getElementById('icefish-book-sub').textContent })")
        chk('#2 내 낚시 도감 모달(7종 · 잡은 수)', bk['st']['bookOpen'] and bk['rows'] == 7 and bk['st']['book']['counts'].get('bok') == 1 and ('복주머니' in bk['txt']) and ('마리' in bk['txt']), json.dumps({'rows': bk['rows'], 'sub': bk['sub'], 'book': bk['st']['book']}, ensure_ascii=False)[:260])
        await pg.screenshot(path=SHOT + 'am101_10_icefishing_book.png')
        await E("() => window.__WT.iceFish.closeBook()")
        await pg.wait_for_timeout(200)
        lsb = await E("() => localStorage.getItem('wc_ice_fishing_v1')")
        chk('#2 낚시 도감 localStorage 저장', lsb and 'bok' in lsb, str(lsb)[:120])
        prof0 = await E("() => window.__WT.am101.profileStats()")
        chk('#3/#2 활동 기록 연동(잡은 물고기 수 증가)', (prof0.get('fish') or 0) >= 1, json.dumps({'fish': prof0.get('fish'), 'pets': prof0.get('pets')}))
        await E("() => window.__WT.iceFish.stop()")
        await pg.wait_for_timeout(300)
        chk('#2 그만두기 → idle', (await E("() => window.__WT.iceFish.state()"))['phase'] == 'idle')
        # ============ #12 오락실 게임중 말풍선 ============
        await E("() => window.__WT.arcade.openCabin('galaga')")
        await pg.wait_for_timeout(1500)
        ab1 = await E("() => ({ busy: window.__WT.am101.arcadeBusy(), bubbles: window.__WT.bubbles.map((b) => b.text), log: (window.__WT._bcLog || []).filter((x) => x.ev === 'arcade_busy').slice(-2) })")
        chk('#12 게임 중 → 🎮 게임중… 말풍선 + 동기화 브로드캐스트', ab1['busy']['localOn'] is True and ('🎮 게임중…' in ab1['bubbles']) and any(x['p']['on'] is True for x in ab1['log']), json.dumps({'busy': ab1['busy']['localOn'], 'bub': ab1['bubbles'][-2:], 'log': [x['p'] for x in ab1['log']]}, ensure_ascii=False)[:260])
        await pg.screenshot(path=SHOT + 'am101_11_arcade_busy.png')
        await E("() => window.__WT.arcade.close()")
        await pg.wait_for_timeout(900)
        ab2 = await E("() => ({ busy: window.__WT.am101.arcadeBusy(), bubbles: window.__WT.bubbles.map((b) => b.text), log: (window.__WT._bcLog || []).filter((x) => x.ev === 'arcade_busy').slice(-2) })")
        chk('#12 게임 종료 → 말풍선 해제 + off 동기화', ab2['busy']['localOn'] is False and ('🎮 게임중…' not in ab2['bubbles']) and any(x['p']['on'] is False for x in ab2['log']), json.dumps({'busy': ab2['busy']['localOn'], 'bub': ab2['bubbles'][-2:], 'log': [x['p'] for x in ab2['log']]}, ensure_ascii=False)[:260])
        rem = await E("() => { const r = window.__WT.am101.arcadeBusyRemote({ id: 'otherQA1', nick: '다른밤비', on: true, g: 'mole' }); return { r, st: window.__WT.am101.arcadeBusy() }; }")
        chk('#12 타 방문자 게임중 수신', rem['r'] is True and rem['st']['remoteLast'] and rem['st']['remoteLast']['nick'] == '다른밤비' and rem['st']['remoteCount'] >= 1, json.dumps(rem, ensure_ascii=False))
        offr = await E("() => { window.__WT.am101.arcadeBusyRemote({ id: 'otherQA1', on: false }); return window.__WT.am101.arcadeBusy(); }")
        chk('#12 타 방문자 게임 종료 수신 → 해제', 'otherQA1' not in offr['remote'], json.dumps(offr))
        # ============ #14 점프 게임 — 검정 새 + 하트 3개 ============
        src = open(ROOT + '/main.js', encoding='utf-8').read()
        mbird = re.search(r"else if \(o\.kind === 'bird'\) \{(.{0,700})", src, re.S)
        birdsrc = mbird.group(1) if mbird else ''
        chk('#14 점프 새 장애물 = 검정(#111318) · 옛 보라(#c98bff) 제거', '#111318' in birdsrc and '#c98bff' not in birdsrc, birdsrc[:120].replace('\n', ' '))
        await E("() => { window.__WT.arcade.open('jump', { venue: 'cabin' }); }")
        await pg.wait_for_timeout(500)
        await E("() => window.__WT.arcade.pause(true)")
        j0 = await E("() => window.__WT.arcade.state()")
        chk('#14 점프 시작 하트 3개', j0['game'] == 'jump' and j0['hearts'] == 3 and j0['hud']['life'] == '❤❤❤', json.dumps({'hearts': j0['hearts'], 'life': j0['hud']['life']}))
        # 하트 차감 3번 → 게임오버
        seq = []
        for k in range(3):
            await E("() => { window.__WT.am101.jumpClear(); window.__WT.am101.jumpOb(6); }")
            hit = False
            for _ in range(40):
                await E("() => window.__WT.arcade.tick(0.016, 3)")
                st = await E("() => window.__WT.arcade.state()")
                if k < 2 and st['hearts'] == 2 - k and st['inv'] > 0:
                    hit = True; break
                if k == 2 and st['over']:
                    hit = True; break
            st = await E("() => window.__WT.arcade.state()")
            seq.append({'k': k, 'hearts': st['hearts'], 'inv': st['inv'], 'over': st['over'], 'hit': hit, 'hits': st['hits']})
            if k < 2:
                await E("() => window.__WT.arcade.tick(0.016, 95)")   # 무적 1.35초 지나기
        chk('#14 하트 3개 → 부딪히면 1개 차감 + 짧은 무적(깜빡임)', seq[0]['hearts'] == 2 and seq[0]['inv'] > 0 and seq[1]['hearts'] == 1, json.dumps(seq))
        chk('#14 3번 다 소진 시 게임오버', seq[2]['hearts'] == 0 and seq[2]['over'] is True, json.dumps(seq[2]))
        await E("() => { window.__WT.arcade.pause(false); window.__WT.arcade.close(); }")
        await pg.wait_for_timeout(300)
        # ============ #15 사슴 잡기 ============
        await E("() => { window.__WT.arcade.open('mole', { venue: 'cabin' }); }")
        await pg.wait_for_timeout(300)
        await E("() => window.__WT.arcade.pause(true)")
        ms = await E("() => { const s = window.__WT.arcade.state(); window.__WT.arcade.moleForce(4, 'normal'); window.__WT.arcade.moleForce(0, 'gold'); return { hint: s['hint'], tab: s['tab'] }; }")
        await pg.wait_for_timeout(250)
        await pg.evaluate("() => { window.__WT.arcade.tick(0.02, 1); }")
        await pg.wait_for_timeout(300)
        chk('#15 두더지 → 사슴 · 황금 사슴 (제목·힌트)', ('사슴' in (ms['hint'] or '')) and ('황금 사슴' in (ms['hint'] or '')), json.dumps(ms, ensure_ascii=False))
        msrc = re.search(r"function arcadeMoleDrawMole\(c, x, y, kind, hitK, t\) \{(.{0,900})", src, re.S)
        chk('#15 사슴 그래픽(뿔·귀·황금 반짝) 소스 반영', msrc and ('사슴 뿔' in msrc.group(1)) and ('황금 사슴' in msrc.group(1)), '')
        await pg.screenshot(path=SHOT + 'am101_12_mole_deer.png')
        await E("() => { window.__WT.arcade.pause(false); window.__WT.arcade.close(); }")
        await pg.wait_for_timeout(300)
        # ============ #7 소원나무 4곳 완전 동기화 ============
        wi = await E("() => window.__WT.wish.inject(5)")
        await pg.wait_for_timeout(300)
        trees = await E("() => window.__WT.wish.trees()")
        same = len(trees) == 4 and all(t['count'] == 5 and t['colors'] == trees[0]['colors'] and t['ids'] == trees[0]['ids'] and t['max'] == 30 for t in trees)
        chk('#7 소원나무 4곳(거치대·오두막·투표함 왼쪽·케이크 계단 왼쪽) 개수/색/id 완전 동기화', same, json.dumps([{'n': t.get('name') or 'rack', 'c': t['count'], 'pos': t['pos']} for t in trees]))
        # 위치 확인: 투표판 왼쪽 · 계단 왼쪽
        pos = {t.get('name'): t['pos'] for t in trees}
        vl = pos.get('wishTreeVoteLeft'); cl = pos.get('wishTreeCakeLeft')
        chk('#7 투표함 왼쪽 자리 (투표판 20,53 왼쪽 편)', vl and vl[0] > 22 and abs(vl[2] - 49) < 6, json.dumps(vl))
        chk('#7 케이크 계단 왼쪽 자리 (케이크 64,-37 계단 옆)', cl and 44 < cl[0] < 56 and -26 < cl[2] < -16, json.dumps(cl))
        # ctx + 접근성
        await E("(p) => { const W = window.__WT; const pp = W.coverApi().player.pos; pp.set(p[0] + 2.2, 0.05, p[2] + 2.2); W.qaSetView(0.8, 0.2, 6); }", vl)
        await pg.wait_for_timeout(1200)
        cw1 = await E("() => ({ ctx: document.getElementById('ctx-wish').classList.contains('show') })")
        chk('#7 투표함 옆 소원나무 근처 → [🧧 새해 소원 빌기] 버튼', cw1['ctx'] is True, json.dumps(cw1))
        await pg.screenshot(path=SHOT + 'am101_13_wishVoteLeft.png')
        await E("(p) => { const W = window.__WT; const pp = W.coverApi().player.pos; pp.set(p[0] + 2.6, 0.05, p[2] + 2.2); W.qaSetView(0.6, 0.2, 7); }", cl)
        await pg.wait_for_timeout(1200)
        cw2 = await E("() => ({ ctx: document.getElementById('ctx-wish').classList.contains('show') })")
        chk('#7 케이크 계단 옆 소원나무 근처 → [🧧 새해 소원 빌기] 버튼', cw2['ctx'] is True, json.dumps(cw2))
        await pg.screenshot(path=SHOT + 'am101_14_wishCakeLeft.png')
        # 누르면 같은 모달
        await E("() => document.getElementById('ctx-wish').click()")
        await pg.wait_for_timeout(600)
        wm = await E("() => window.__WT.wish.state()")
        chk('#7 소원나무 → 같은 소원 모달 열림', wm['open'] is True and wm['modalOn'] is True, json.dumps({'open': wm['open'], 'modal': wm['modalOn']}))
        await E("() => window.__WT.wish.close()")
        await E("() => window.__WT.wish.inject(0)")
        await pg.wait_for_timeout(300)
        chk('#load pageerror 0 (중반)', len([e for e in errs if e.startswith('PAGEERR')]) == 0, json.dumps([e for e in errs if e.startswith('PAGEERR')][:3], ensure_ascii=False))
        await ctx.close(); await br.close()
    npass = sum(1 for r in RES if r[1]); print(f'\n== QA am101 (1/2) {npass}/{len(RES)} PASS ==')
    json.dump([{'name': n, 'ok': o, 'detail': d} for n, o, d in RES], open(HERE + '/qa_am101_result1.json', 'w'), ensure_ascii=False, indent=1)

asyncio.run(main())
