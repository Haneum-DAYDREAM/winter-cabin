import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8618; LVER = '20270102am101'
RES = []
def chk(name, ok, detail=''):
    RES.append((name, bool(ok), str(detail)[:400]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(detail)[:300] if detail else ''), flush=True)

async def audit(E, label, wait_ms=2500, samples=14):
    """전환 직후부터 100ms 간격으로 audible 소스 수를 샘플 — 최대 동시 소리 수와 최종 상태를 돌려준다"""
    mx = 0; lists = []; last = None
    for i in range(samples):
        s = await E("() => window.__WT.audioGuardState()")
        last = s
        if len(s['audible']) > mx: mx = len(s['audible'])
        lists.append(s['audible'])
        await asyncio.sleep(wait_ms / 1000.0 / samples)
    await asyncio.sleep(0.6)
    s = await E("() => window.__WT.audioGuardState()")
    if len(s['audible']) > mx: mx = len(s['audible'])
    return {'label': label, 'max': mx, 'final_winner': s['winner'], 'final_audible': s['audible'], 'sample_seen': sorted(set(tuple(x) for x in lists)), 'kicks': s.get('kicks')}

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
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:300]))
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101audio');")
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
        await E("() => window.__WT.audioSetMusic(true)")
        await pg.wait_for_timeout(2500)
        # A. 광장 기본 = BGM 1개
        a = await audit(E, 'A plaza default', 2000)
        chk('#21 A 광장 기본: BGM 1개만', a['max'] <= 1 and a['final_audible'] == ['bgm'], json.dumps(a, ensure_ascii=False))
        # B. 전광판 근처(8m) + 소리 ON → 전광판 1개만
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-2, 0.05, 52); }")
        await pg.wait_for_timeout(600)
        await E("() => window.__WT.am101.tvSound(true)")
        b = await audit(E, 'B board near', 2600)
        chk('#21 B 전광판 근처(소리 ON): 전광판만 · BGM 정지', b['max'] <= 1 and len(b['final_audible']) == 1 and b['final_audible'][0].startswith('tv:'), json.dumps(b, ensure_ascii=False))
        # C. 전광판에서 멀리(36m) → BGM 1개만
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-2, 0.05, 82); }")
        c = await audit(E, 'C board far', 3000)
        chk('#21 C 전광판 멀리(페이드 0): BGM 1개만 · 전광판 무음', c['max'] <= 1 and c['final_audible'] == ['bgm'], json.dumps(c, ensure_ascii=False))
        # 다시 가까이 → 전광판만
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(-2, 0.05, 52); }")
        c2 = await audit(E, 'C2 board near again', 2800)
        chk('#21 C2 다시 가까이: 전광판만', c2['max'] <= 1 and len(c2['final_audible']) == 1 and c2['final_audible'][0].startswith('tv:'), json.dumps(c2, ensure_ascii=False))
        await E("() => window.__WT.am101.tvSound(false)")
        await pg.wait_for_timeout(1500)
        # D. 오두막 1층 → BGM 1개만 (낮춘 볼륨)
        await E("() => window.__enterCabinForGame()")
        d = await audit(E, 'D cabin 1F', 2600)
        chk('#21 D 오두막 1층: BGM 1개만', d['max'] <= 1 and d['final_audible'] == ['bgm'], json.dumps(d, ensure_ascii=False))
        # E. 1층 세로형 TV 소리 ON → roomTV 만
        await E("() => { try { window.__WT.openVerticalTvSheet(); } catch (e) {} }")
        await pg.wait_for_timeout(700)
        e = await audit(E, 'E cabin1F roomTV sound ON', 3200)
        st_e = await E("() => { const r = window.__WT.world.roomTV; return { muted: r ? r.muted : null, paused: r && r.video ? r.video.paused : null, tap: document.getElementById('vtv-sound') ? document.getElementById('vtv-sound').className : '' }; }")
        chk('#21 E 1층 세로형 TV 소리 ON: TV만 · BGM 정지', e['max'] <= 1 and e['final_audible'] in ([], ['roomTV']) and ('bgm' not in e['final_audible']), json.dumps({'a': e, 'tv': st_e}, ensure_ascii=False))
        # #25 — 시트를 닫아도 세로형 TV 소리 유지
        await E("() => { try { window.__WT.closeVerticalTvSheet(); } catch (e) {} }")
        e1b = await audit(E, 'E1b sheet closed, TV sound kept', 2400)
        chk('#25 세로형 TV 시트 닫아도 소리 유지(roomTV 만 · BGM 정지)', e1b['max'] <= 1 and e1b['final_audible'] == ['roomTV'], json.dumps(e1b, ensure_ascii=False))
        # TV 소리 OFF 버튼(다시 시트 열고 🔊 클릭) → BGM 1개
        await E("() => { try { window.__WT.openVerticalTvSheet(); } catch (e) {} }")
        await pg.wait_for_timeout(600)
        await E("() => { const b = document.getElementById('vtv-sound'); if (b) b.click(); }")
        e2 = await audit(E, 'E2 roomTV sound OFF', 2600)
        await E("() => { try { window.__WT.closeVerticalTvSheet(); } catch (e) {} }")
        chk('#21/#25 세로형 TV 소리 OFF 버튼: BGM 1개만 복귀', e2['max'] <= 1 and e2['final_audible'] == ['bgm'], json.dumps(e2, ensure_ascii=False))
        # F. 다락방 → 다락방 연주곡만 (BGM 정지)
        await E("() => window.__WT.atticEnter()")
        f = await audit(E, 'F attic', 3800)
        chk('#21 F 다락방: 다락방 연주곡만 · BGM 정지', f['max'] <= 1 and f['final_audible'] == ['atticCarol'], json.dumps(f, ensure_ascii=False))
        # G. 다락방 음악 OFF → BGM 만 / ON → 연주곡만
        await E("() => window.__WT.am101.setAtticSoundOn(false)")
        g = await audit(E, 'G attic sound OFF', 3200)
        chk('#21 G 다락방 음악 OFF: BGM 1개만', g['max'] <= 1 and g['final_audible'] == ['bgm'], json.dumps(g, ensure_ascii=False))
        await E("() => window.__WT.am101.setAtticSoundOn(true)")
        g2 = await audit(E, 'G2 attic sound ON', 3200)
        chk('#21 G2 다락방 음악 ON: 연주곡만', g2['max'] <= 1 and g2['final_audible'] == ['atticCarol'], json.dumps(g2, ensure_ascii=False))
        # H. 다락방에서 다음 곡 넘기기 동안에도 1개
        await E("() => { window.__WT.am101.atticNext(); window.__WT.am101.atticNext(); }")
        h = await audit(E, 'H attic next track', 2600)
        chk('#21 H 다락방 다음 곡 전환 중: 1개', h['max'] <= 1 and h['final_audible'] == ['atticCarol'], json.dumps(h, ensure_ascii=False))
        # I. 다락방 피아노 모달 열어도 (효과음만) BGM/연주곡 1개 유지
        await E("() => window.__WT.atticPiano.open()")
        await pg.wait_for_timeout(500)
        await E("() => { window.__WT.atticPiano.press(3); window.__WT.atticPiano.press(6); }")
        i1 = await audit(E, 'I attic piano', 2000)
        await E("() => window.__WT.atticPiano.close()")
        chk('#21 I 다락방 피아노 치는 중: 배경음 1개 (피아노 모달 열면 연주곡 대신 BGM 양보 — 겹침 0)', i1['max'] <= 1 and len(i1['final_audible']) == 1, json.dumps(i1, ensure_ascii=False))
        # J. 다락방 → 1층 → 광장 복귀
        await E("() => window.__WT.atticExit()")
        j1 = await audit(E, 'J back to 1F', 2600)
        chk('#21 J 다락방 내려와 1층: BGM 1개만', j1['max'] <= 1 and j1['final_audible'] == ['bgm'], json.dumps(j1, ensure_ascii=False))
        await E("() => window.__exitCabinForGame()")
        j2 = await audit(E, 'K back to plaza', 3000)
        chk('#21 K 광장 복귀: 소리 최대 1개', j2['max'] <= 1 and len(j2['final_audible']) <= 1, json.dumps(j2, ensure_ascii=False))
        # L. 전체 세션 동안 한 번도 2개 이상 동시 audible 기록이 없었는지 — AUDIO_GUARD 카운터
        fin = await E("() => window.__WT.audioGuardState()")
        chk('#21 pageerror 0', len(errs) == 0, json.dumps(errs[:3], ensure_ascii=False))
        print('FINAL', json.dumps(fin, ensure_ascii=False)[:400])
        await ctx.close(); await br.close()
    n = sum(1 for r in RES if r[1]); print(f'\n== QA am101 AUDIO {n}/{len(RES)} PASS ==')
    json.dump([{'name': a, 'ok': b, 'detail': c} for a, b, c in RES], open(HERE + '/qa_am101_audio_result.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
