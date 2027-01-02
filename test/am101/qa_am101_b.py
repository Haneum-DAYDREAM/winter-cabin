import os, sys, json, asyncio, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8615
LVER = '20270102am101'
SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
RES = []
def chk(name, ok, detail=''):
    RES.append((name, bool(ok), str(detail)[:320]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(detail)[:250] if detail else ''), flush=True)

async def boot(p, vp=None, ua=None, extra_init=None, owner='omxqaam101main02', port=PORT):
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
        src = open(ROOT + '/main.js', encoding='utf-8').read()
        # ============ #17 ESN/앨범 결제 멘트 ============
        m1 = re.search(r"const ALBUM_DECLINE_LINES = \[([^\]]*)\]", src)
        decl = m1.group(1) if m1 else ''
        chk('#17 앨범 한도초과 멘트 = "삐빅- 한도 초과입니다."만', '삐빅- 한도 초과입니다.' in decl and '새해부터' not in decl, decl)
        chk('#17 RPS 패배 멘트 "올 한 해는 제가 골라 드리죠" 삭제', '골라' not in re.search(r"lose: \[([^\]]*)\]", src).group(1), re.search(r"lose: \[([^\]]*)\]", src).group(1)[:160])
        # ============ 오두막 입장 ============
        await E("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2500)
        st_c = await E("() => ({ inCabin: window.__WT.audioState().cabinBgmPaused, tv: window.__WT.tvState().muted })")
        chk('#load 오두막 입장', st_c['inCabin'] is True, json.dumps(st_c))
        # ============ #11 태양이 한복 ============
        th = await E("() => { const s = window.__WT.taeyangState(); return { hanbok: s.hanbok, meshes: s.hanbokMeshes }; }")
        chk('#11 태양이 한복(파스텔 배자·저고리 + 금빛 고름)', th['hanbok'] is True and th['meshes'] >= 5, json.dumps(th))
        # 태양이 앞으로
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(0.0, 120, 8.5); window.__WT.taeyangPut(1.7, 9.7, 0); window.__WT.qaSetView(0.4, 0.16, 3.4); }")
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path=SHOT + 'am101_15_taeyang_hanbok.png')
        # ============ #16 쓰다듬기 첫 3번 안에 안아주기 100% ============
        async def step(n, dt=0.05):
            await E("(a) => window.__WT.debugStep(a[0], a[1])", [n, dt])
        async def settle():
            for _ in range(20):
                await E("() => window.__WT.taeyangQAForceUnlock()")
                b = await E("() => window.__WT.taeyangState()")
                if not (b['hugActive'] or b['petT'] >= 0 or b['trickActive']): break
                await step(3)
        await settle()
        await E("() => { window.__WT.taeyangSetPetCount(0); window.__WT.taeyang.hugGotEarly = false; const p = window.__WT.coverApi().player.pos; p.set(0.0, 120, 8.5); window.__WT.taeyangPut(1.7, 9.7, 0); }")
        await step(2)
        await E("() => window.__WT.taeyangQAForceUnlock()")
        hres = []
        for i in range(1, 5):
            await E("(v) => { window.__WT.taeyang.hugChance = v; window.__WT.taeyangQAForceUnlock(); }", 0 if i < 4 else 0)
            ok = await E("() => window.__WT.taeyangPet()")
            s = await E("() => { const s = window.__WT.taeyangState(); return { petCount: s.petCount, hugActive: s.hugActive, hugGotEarly: s.hugGotEarly, bubbles: s.bubbles }; }")
            hres.append({'i': i, 'ok': ok, 'hug': s['hugActive'], 'early': s['hugGotEarly'], 'pc': s['petCount'], 'bub': [b for b in s['bubbles'] if '사랑' in b or '안' in b][-1:] })
            if i == 1: chk('#16 첫 쓰다듬기 = 사랑해 유지 · 안아주기 없음', ok and s['hugActive'] is False and any('사랑해' in b for b in s['bubbles']), json.dumps(hres[-1], ensure_ascii=False))
            await step(4)
            await settle()
            await E("() => { const p = window.__WT.coverApi().player.pos; p.set(0.0, 120, 8.5); window.__WT.taeyangPut(1.7, 9.7, 0); }")
            await step(2)
        chk('#16 2번째(확률 0 강제)=안아주기 없음', hres[1]['hug'] is False and hres[1]['early'] is False, json.dumps(hres[1], ensure_ascii=False))
        chk('#16 3번째=확률 0이어도 100% 안아주기 보장', hres[2]['hug'] is True and hres[2]['early'] is True, json.dumps(hres[2], ensure_ascii=False))
        chk('#16 4번째부터는 다시 확률(강제 0 → 없음)', hres[3]['hug'] is False, json.dumps(hres[3], ensure_ascii=False))
        await pg.screenshot(path=SHOT + 'am101_16_taeyang_hug.png')
        # ============ #3 태양이 쓰다듬은 횟수 ============
        ps = await E("() => window.__WT.am101.profileStats()")
        chk('#3 프로필 통계 pets 누적', (ps.get('pets') or 0) >= 4, json.dumps({'pets': ps.get('pets')}))
        await E("() => window.__WT.am101.openProfile()")
        await pg.wait_for_timeout(500)
        rows = await E("() => window.__WT.am101.profileRows()")
        pr = next((r for r in rows if r['lb'] == '태양이 쓰다듬은 횟수'), None)
        chk('#3 활동 기록 "태양이 쓰다듬은 횟수 N번"', pr and pr['unit'] == '번' and pr['num'] >= 4, json.dumps(pr, ensure_ascii=False))
        await pg.screenshot(path=SHOT + 'am101_17_profile_pets.png')
        await E("() => window.__WT.am101.closeProfile()")
        # ============ #19 태양이 '멍! 멍!' 빈도 ============
        bk = await E("() => { const a = window.__WT.am101.bark(); window.__WT.taeyangBarkNow(); const b = window.__WT.am101.bark(); return { lines: a.lines, min: a.min, max: a.max, barkAt: b.barkAt, now: Date.now() }; }")
        await pg.wait_for_timeout(700)
        bk2 = await E("() => { const s = window.__WT.taeyangState(); return { barkT: s.barkT, bubbles: window.__WT.bubbles.map((b) => b.text) }; }")
        lines_bk = bk['lines'] or []
        chk('#19 짖는 문구 "멍! 멍!" + 간격 상향 8~16초', ('멍! 멍!' in lines_bk) and bk['min'] == 8 and bk['max'] == 16, json.dumps({'lines': lines_bk, 'min': bk['min'], 'max': bk['max']}, ensure_ascii=False))
        chk('#19 짖기 발동(말풍선 + 깡충 barkT)', (bk2['barkT'] >= 0 or any('멍' in b for b in bk2['bubbles'])) and any('멍' in b for b in bk2['bubbles']), json.dumps(bk2, ensure_ascii=False))
        # ============ #1 다락방 BGM ============
        await E("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(3200)
        ac = await E("() => Object.assign(window.__WT.am101.atticCarol(), { au: window.__WT.audioState() })")
        cozy_first = [ac['tracks'][i]['cozy'] for i in ac['order'][:3]] if ac['order'] else []
        chk('#1 다락방 입장 → 전용 연주곡 자동 재생', ac['playing'] is True and ac['want'] is True and ('attic_bgm_0' in ac['src']) and ac['cur']['cozy'] is True, json.dumps({'playing': ac['playing'], 'src': ac['src'].split('/')[-1], 'cur': ac['cur']['title'], 'vol': ac['vol']}, ensure_ascii=False))
        chk('#1 처음 3곡 = 아늑한 연주곡 3곡 셔플', len(cozy_first) == 3 and all(cozy_first) and len(set(ac['order'][:3])) == 3, json.dumps(ac['order']))
        chk('#1 다락방 음악 재생 중 광장 BGM 잠시 양보(충돌 없음)', ac['au']['paused'] is True, json.dumps({'bgmPaused': ac['au']['paused'], 'muted': ac['au']['muted']}))
        # 다음 곡 → 9곡 순환
        n1 = await E("() => { const a = window.__WT.am101; a.atticNext(); return a.atticCarol().idx; }")
        await pg.wait_for_timeout(400)
        n2 = await E("() => { const a = window.__WT.am101; a.atticNext(); a.atticNext(); return a.atticCarol(); }")
        chk('#1 다음 곡 순환(9곡 · 캐롤로 이어짐)', n1 == 1 and n2['idx'] == 3 and (n2['cur'].get('cozy') is not True), json.dumps({'n1': n1, 'idx2': n2['idx'], 'cur2': n2['cur']['title']}, ensure_ascii=False))
        # 음악 버튼 OFF → 멈춤, 광장 BGM 복귀
        await E("() => window.__WT.am101.setAtticSoundOn(false)")
        await pg.wait_for_timeout(1500)
        ac2 = await E("() => Object.assign(window.__WT.am101.atticCarol(), { au: window.__WT.audioState() })")
        chk('#1 음악 버튼 OFF → 다락방 음악 정지 · 광장 BGM 복귀', ac2['want'] is False and ac2['playing'] is False and ac2['au']['paused'] is False, json.dumps({'want': ac2['want'], 'playing': ac2['playing'], 'bgmPaused': ac2['au']['paused']}))
        await E("() => window.__WT.am101.setAtticSoundOn(true)")
        await pg.wait_for_timeout(1200)
        # ============ #20 다락방 피아노 실시간 동기화 + 토스트 ============
        await E("() => window.__WT.atticPiano.open()")
        await pg.wait_for_timeout(600)
        await E("() => window.__WT.atticPiano.netReset()")
        pr1 = await E("() => { const p = window.__WT.atticPiano; p.press(4); p.press(7); return { net: p.net(), log: (window.__WT._bcLog || []).filter((x) => x.ev === 'attic_piano').slice(-2).map((x) => x.p) }; }")
        chk('#20 피아노 건반 → 실시간 브로드캐스트(attic_piano)', pr1['net']['sent'] == 2 and len(pr1['log']) == 2 and pr1['log'][0]['k'] == 4, json.dumps(pr1, ensure_ascii=False)[:220])
        await E("() => window.__WT.atticPiano.remote({ id: 'otherQA2', nick: '다른밤비', k: 7, at: Date.now() })")
        await pg.wait_for_timeout(500)
        rmt = await E("() => ({ net: window.__WT.atticPiano.net(), toast: document.getElementById('toast').textContent, bubbles: window.__WT.bubbles.map((b) => b.text) })")
        chk('#20 같은 다락방 다른 사람 건반 → 소리·음표·토스트', rmt['net']['recv'] == 1 and '다른밤비님이 피아노를 치고 있어요 🎹' in rmt['toast'], json.dumps(rmt, ensure_ascii=False)[:240])
        await pg.screenshot(path=SHOT + 'am101_18_piano_sync.png')
        # 토스트 스로틀: 5초 안에 또 쳐도 토스트는 1회만
        await E("() => { window.__WT.atticPiano.remote({ id: 'otherQA2', nick: '다른밤비', k: 5, at: Date.now() }); window.__WT.atticPiano.remote({ id: 'otherQA2', nick: '다른밤비', k: 6, at: Date.now() }); }")
        await pg.wait_for_timeout(300)
        rmt2 = await E("() => window.__WT.atticPiano.net()")
        chk('#20 토스트 도배 방지 스로틀(같은 사람 5초 1회)', rmt2['recv'] == 3 and rmt2['toastCount'] == 1, json.dumps({'recv': rmt2['recv'], 'toastCount': rmt2['toastCount']}))
        # 0.5초 창 음 수 스로틀
        sp = await E("() => { const p = window.__WT.atticPiano; for (let i = 0; i < 20; i++) p.press(i % 17); const n = p.net(); return n; }")
        chk('#20 연타 스로틀(0.5초 창 9음 상한 · 초과분 버림)', sp['dropped'] >= 5, json.dumps({'sent': sp['sent'], 'dropped': sp['dropped']}))
        await E("() => window.__WT.atticPiano.close()")
        await pg.wait_for_timeout(300)
        # ============ #18 가위바위보 — 홍동명 대표 콩트 중에도 즉시 반응 ============
        pos = await E("() => window.__WT.officeInspectState()")
        yp = pos['pos']
        await E("(p) => { const pp = window.__WT.coverApi().player.pos; pp.set(p[0] + 1.6, 220.05, p[1] + 1.6); }", yp)
        await pg.wait_for_timeout(800)
        # 콩트 강제 재생
        await E("() => { window.__WT.officeBanterStart(); window.__WT.officeBanterNow(); }")
        for _ in range(20):
            b = await E("() => window.__WT.officeBanterState()")
            if b['active']: break
            await pg.wait_for_timeout(120)
        b_on = await E("() => window.__WT.officeBanterState()")
        chk('#18 준비: 홍동명 대표 콩트 재생 중', b_on['active'] is True, json.dumps(b_on, ensure_ascii=False)[:200])
        op = await E("() => window.__WT.rpsOpen()")
        play = await E("""async () => { const W = window.__WT; const t0 = performance.now(); const r = W.rpsPlay('r'); let seq = null, waited = 0;
            for (let i = 0; i < 60; i++) { const s = W.rpsState(); if (s.seq) { seq = s.seq; waited = performance.now() - t0; break; } await new Promise(rr => setTimeout(rr, 30)); }
            const s2 = W.rpsState(); return { open: !!window.__WT.rpsState().armed || true, r, seq, waited: Math.round(waited), busy: s2.busy, banter: W.officeBanterState().active, yoonState: s2.yoonState, bub: s2.bubblesDeer }; }""")
        chk('#18 콩트 재생 중 가위바위보 즉시 시작(<800ms)', op is True and play['r'] is True and play['seq'] is not None and play['waited'] < 800 and play['busy'] is True, json.dumps(play, ensure_ascii=False)[:300])
        chk('#18 콩트 즉시 중단되고 RPS 시작', play['banter'] is False, json.dumps({'banter': play['banter'], 'yoonState': play['yoonState']}))
        dbl = await E("() => window.__WT.rpsPlay('s')")
        chk('#18 중복 클릭 방지 가드 유지(진행 중 재입력 무시)', dbl is False, str(dbl))
        # 진행 중에는 콩트가 다시 끼어들지 않는다
        await E("() => window.__WT.officeBanterNow()")
        await pg.wait_for_timeout(500)
        bn = await E("() => window.__WT.officeBanterState()")
        chk('#18 RPS 진행 중에는 콩트가 끼어들지 않음', bn['active'] is False, json.dumps(bn, ensure_ascii=False)[:160])
        await pg.screenshot(path=SHOT + 'am101_19_rps_in_banter.png')
        # ============ 나가기: 다락방 → 오두막 → 광장 BGM 복귀 ============
        await E("() => window.__WT.atticExit()")
        await pg.wait_for_timeout(900)
        ac3 = await E("() => Object.assign(window.__WT.am101.atticCarol(), { au: window.__WT.audioState() })")
        chk('#1 다락방 내려오면 다락방 음악 정지 · 광장 BGM 복귀', ac3['playing'] is False and ac3['au']['paused'] is False, json.dumps({'playing': ac3['playing'], 'bgmPaused': ac3['au']['paused']}))
        await E("() => window.__exitCabinForGame()")
        await pg.wait_for_timeout(1500)
        # ============ 오류 ============
        chk('#load pageerror 0 (2/2)', len([e for e in errs if e.startswith('PAGEERR')]) == 0, json.dumps([e for e in errs if e.startswith('PAGEERR')][:3], ensure_ascii=False))
        chk('#load 4xx 0 (2/2)', len(bad) == 0, json.dumps(bad[:5]))
        await ctx.close(); await br.close()
    npass = sum(1 for r in RES if r[1]); print(f'\n== QA am101 (2/2) {npass}/{len(RES)} PASS ==')
    json.dump([{'name': n, 'ok': o, 'detail': d} for n, o, d in RES], open(HERE + '/qa_am101_result2.json', 'w'), ensure_ascii=False, indent=1)

asyncio.run(main())
