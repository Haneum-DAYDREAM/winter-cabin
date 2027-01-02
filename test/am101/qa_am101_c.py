import os, sys, json, asyncio, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8616
LVER = '20270102am101'
SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
RES = []
def chk(name, ok, detail=''):
    RES.append((name, bool(ok), str(detail)[:320]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(detail)[:250] if detail else ''), flush=True)

async def boot(p, vp=None, ua=None, extra_init=None, owner='omxqaam101main03', port=PORT):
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
        await E("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2200)
        await E("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(3200)
        ac = await E("() => window.__WT.am101.atticCarol()")
        # 다음 곡 → 9곡 순환
        n1 = await E("() => { const a = window.__WT.am101; a.atticNext(); return a.atticCarol().idx; }")
        await pg.wait_for_timeout(500)
        n2 = await E("() => { const a = window.__WT.am101; a.atticNext(); a.atticNext(); return a.atticCarol(); }")
        chk('#1 다음 곡 순환(9곡 · 아늑한 3곡 뒤 캐롤로 이어짐)', n1 == 1 and n2['idx'] == 3 and (n2['cur'].get('cozy') is not True) and len(n2['tracks']) == 9, json.dumps({'n1': n1, 'idx2': n2['idx'], 'cur2': n2['cur']['title']}, ensure_ascii=False))
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=SHOT + 'am101_20_attic_bgm.png')
        # 음악 버튼 OFF → 멈춤, 광장 BGM 복귀
        await E("() => window.__WT.am101.setAtticSoundOn(false)")
        ac2 = None
        for _ in range(40):
            await pg.wait_for_timeout(250)
            ac2 = await E("() => Object.assign(window.__WT.am101.atticCarol(), { au: window.__WT.audioState() })")
            if ac2['playing'] is False: break
        await pg.wait_for_timeout(1200)
        ac2 = await E("() => Object.assign(window.__WT.am101.atticCarol(), { au: window.__WT.audioState() })")
        chk('#1 음악 버튼 OFF → 다락방 음악 정지 · 광장 BGM 복귀', ac2['want'] is False and ac2['playing'] is False and ac2['au']['paused'] is False, json.dumps({'want': ac2['want'], 'playing': ac2['playing'], 'bgmPaused': ac2['au']['paused']}))
        await E("() => window.__WT.am101.setAtticSoundOn(true)")
        await pg.wait_for_timeout(1400)
        # ============ #20 피아노 실시간 동기화 + 토스트 ============
        await E("() => window.__WT.atticPiano.open()")
        await pg.wait_for_timeout(700)
        await E("() => window.__WT.atticPiano.netReset()")
        pr1 = await E("() => { const p = window.__WT.atticPiano; p.press(4); p.press(7); return { net: p.net(), log: (window.__WT._bcLog || []).filter((x) => x.ev === 'attic_piano').slice(-2).map((x) => x.p) }; }")
        chk('#20 피아노 건반 → 실시간 브로드캐스트(attic_piano)', pr1['net']['sent'] == 2 and len(pr1['log']) == 2 and pr1['log'][0]['k'] == 4, json.dumps(pr1, ensure_ascii=False)[:220])
        await E("() => window.__WT.atticPiano.remote({ id: 'otherQA2', nick: '다른밤비', k: 7, at: Date.now() })")
        await pg.wait_for_timeout(500)
        rmt = await E("() => ({ net: window.__WT.atticPiano.net(), toast: document.getElementById('toast').textContent, bubbles: window.__WT.bubbles.map((b) => b.text) })")
        chk('#20 같은 다락방 다른 사람 건반 → 소리·음표·토스트', rmt['net']['recv'] == 1 and '다른밤비님이 피아노를 치고 있어요 🎹' in rmt['toast'], json.dumps(rmt, ensure_ascii=False)[:250])
        await E("() => { window.__WT.atticPiano.netReset(); window.__WT.atticPiano.remote({ id: 'otherQA2', nick: '다른밤비', k: 5, at: Date.now() }); window.__WT.atticPiano.remote({ id: 'otherQA2', nick: '다른밤비', k: 6, at: Date.now() }); window.__WT.atticPiano.remote({ id: 'otherQA2', nick: '다른밤비', k: 8, at: Date.now() }); }")
        await pg.wait_for_timeout(200)
        rmt2 = await E("() => window.__WT.atticPiano.net()")
        chk('#20 토스트 도배 방지 스로틀(같은 사람 5초 1회)', rmt2['recv'] == 3 and rmt2['toastCount'] == 1, json.dumps({'recv': rmt2['recv'], 'toastCount': rmt2['toastCount']}))
        await pg.screenshot(path=SHOT + 'am101_18_piano_sync.png')
        await pg.wait_for_timeout(600)
        sp = await E("() => { const p = window.__WT.atticPiano; for (let i = 0; i < 20; i++) p.press(i % 17); return p.net(); }")
        chk('#20 연타 스로틀(0.5초 창 9음 상한 · 초과분 버림)', sp['dropped'] >= 5, json.dumps({'sent': sp['sent'], 'dropped': sp['dropped']}))
        await E("() => window.__WT.atticPiano.close()")
        await pg.wait_for_timeout(400)
        # ============ #18 가위바위보 — 홍동명 대표 콩트 중에도 즉시 반응 ============
        pos = await E("() => window.__WT.officeInspectState()")
        yp = pos['pos']
        await E("(p) => { const pp = window.__WT.coverApi().player.pos; pp.set(p[0] + 1.6, 220.05, p[1] + 1.6); }", yp)
        await pg.wait_for_timeout(1000)
        bf = await E("() => window.__WT.am101.officeBanterForce()")
        await pg.wait_for_timeout(300)
        b_on = await E("() => window.__WT.officeBanterState()")
        chk('#18 준비: 홍동명 대표 콩트 재생 중', b_on['active'] is True, json.dumps({'force': bf, 'state': b_on}, ensure_ascii=False)[:220])
        op = await E("() => window.__WT.rpsOpen()")
        await pg.wait_for_timeout(150)
        st_open = await E("() => window.__WT.rpsState()")
        play = await E("""async () => { const W = window.__WT; let frames = 0, done = false;
            const tick = () => { frames++; if (!done) requestAnimationFrame(tick); };
            requestAnimationFrame(tick);
            const r = W.rpsPlay('r');
            await new Promise((res) => { const chk = () => { const s = W.rpsState(); if (s.seq || frames > 60) { done = true; res(); } else requestAnimationFrame(chk); }; requestAnimationFrame(chk); });
            const s2 = W.rpsState(); return { r, frames, seqFound: !!s2.seq, seq: s2.seq, busy: s2.busy, banter: W.officeBanterState().active, yoonState: s2.yoonState, bub: s2.bubblesDeer }; }""")
        chk('#18 콩트 재생 중 가위바위보 즉시 시작(1~2프레임 내 · 밀림 없음)', op is True and play['r'] is True and play['seqFound'] is True and play['frames'] <= 2 and play['busy'] is True, json.dumps({'op': op, 'armed': st_open.get('armed'), 'r': play['r'], 'frames': play['frames'], 'seqFound': play['seqFound'], 'busy': play['busy'], 'banter': play['banter']}, ensure_ascii=False))
        chk('#18 콩트 즉시 중단되고 RPS 시작', play['banter'] is False and play['seqFound'] is True, json.dumps({'banter': play['banter'], 'yoonState': play['yoonState']}))
        dbl = await E("() => window.__WT.rpsPlay('s')")
        chk('#18 중복 클릭 방지 가드 유지(진행 중 재입력 무시)', dbl is False, str(dbl))
        await E("() => { window.__WT.am101.officeBanterForce(); window.__WT.officeBanterNow(); }")
        await pg.wait_for_timeout(400)
        bn = await E("() => window.__WT.officeBanterState()")
        chk('#18 RPS 진행 중에는 콩트가 끼어들지 않음', bn['active'] is False, json.dumps(bn, ensure_ascii=False)[:160])
        await pg.screenshot(path=SHOT + 'am101_19_rps_in_banter.png')
        await E("() => window.__WT.rpsClose()")
        await pg.wait_for_timeout(200)
        # ============ 다락방 → 오두막 나가기: BGM/음악 복귀 ============
        await E("() => window.__WT.atticExit()")
        await pg.wait_for_timeout(1200)
        ac3 = await E("() => Object.assign(window.__WT.am101.atticCarol(), { au: window.__WT.audioState() })")
        chk('#1 다락방 내려오면 다락방 음악 정지 · 광장 BGM 복귀', ac3['playing'] is False and ac3['au']['paused'] is False, json.dumps({'playing': ac3['playing'], 'bgmPaused': ac3['au']['paused']}))
        await E("() => window.__exitCabinForGame()")
        await pg.wait_for_timeout(1800)
        chk('#load pageerror 0 (3/3)', len([e for e in errs if e.startswith('PAGEERR')]) == 0, json.dumps([e for e in errs if e.startswith('PAGEERR')][:3], ensure_ascii=False))
        chk('#load 4xx 0 (3/3)', len(bad) == 0, json.dumps(bad[:5]))
        await ctx.close(); await br.close()
    npass = sum(1 for r in RES if r[1]); print(f'\n== QA am101 (3/3) {npass}/{len(RES)} PASS ==')
    json.dump([{'name': n, 'ok': o, 'detail': d} for n, o, d in RES], open(HERE + '/qa_am101_result3.json', 'w'), ensure_ascii=False, indent=1)

asyncio.run(main())
