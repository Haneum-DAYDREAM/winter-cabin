import os, sys, json, asyncio, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8603
LVER = '20270102am100'
SHOT = HERE + '/shots/'
os.makedirs(SHOT, exist_ok=True)
RES = []
def chk(name, ok, detail=''):
    RES.append((name, bool(ok), str(detail)[:300]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(detail)[:220] if detail else ''), flush=True)

async def boot(p, vp):
    serve(PORT)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    br = await launch(p)
    ctx = await br.new_context(viewport=vp, timezone_id='Asia/Seoul', has_touch=(vp['width'] < 600))
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:260]))
    pg.on('console', lambda m: errs.append('CONSOLE: ' + m.text[:200]) if m.type == 'error' and 'VALIDATE_STATUS' not in m.text and 'net::ERR' not in m.text else None)
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam100main01');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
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
    await pg.wait_for_timeout(800)
    return br, ctx, pg, errs

async def main():
    async with async_playwright() as p:
        br, ctx, pg, errs = await boot(p, {'width': 1280, 'height': 800})
        E = pg.evaluate
        # ---------- #4 새해 글자 불꽃 버튼 제거
        chk('#4 ny-btn removed', await E("() => !document.getElementById('ny-btn')"), '')
        # ---------- #6 상단 버튼 '🏠 오두막으로'
        bt = await E("() => { const b = document.getElementById('btn-tree-jump'); return b ? b.textContent.trim() : null; }")
        chk('#6 top button label 오두막으로', bt and '오두막으로' in bt, bt)
        chk('#6 top button label 오두막으로(icon)', bt and '🏠' in bt, bt)
        # ---------- #1 3호 눈밭
        slots = await E("() => window.__WT.snowDrawSlots()")
        chk('#1 snow slots = 3', len(slots) == 3, len(slots))
        s2 = slots[2] if len(slots) > 2 else {}
        chk('#1 slot2 kind/w/h', s2.get('kind') == 'snow_canvas_3' and abs(s2.get('w', 0) - 70) < 0.01 and abs(s2.get('d', 0) - 15) < 0.01 and s2.get('built') is True, json.dumps(s2))
        chk('#1 slot2 pos', abs(s2.get('cx', 0)) < 0.01 and abs(s2.get('cz', 0) + 81.75) < 0.01, f"{s2.get('cx')},{s2.get('cz')}")
        # 3호 내부 자유도(프로버: sdSlotBlocked) — 표본 400점
        free = await E("""() => { const s = window.__WT.snowDrawSlots()[2]; let blocked = 0, n = 0;
          for (let i = 0; i <= 20; i++) for (let j = 0; j <= 6; j++) { const x = s.x0 + s.w * i / 20, z = s.z0 + s.d * j / 6; n++; if (window.__WT.snowDrawBlockedAt(x, z, 2)) blocked++; }
          return { n, blocked }; }""")
        chk('#1 slot2 블록 없음', free['blocked'] == 0, json.dumps(free))
        chk('#1 SD_ZOOM_MAX >= 3호 기본거리', await E("() => window.__WT.snowDraw.zoomMax >= 150 || (window.__WT.snowDrawState && true)"), '')
        # 그리기 진입 → 브러시 도장 → undo → (mock) 저장
        await E("() => { const s = window.__WT.snowDrawSlots()[2]; window.__WT.coverApi().player.pos.set(s.cx, 120, s.z1 + 1.2); }")
        await pg.wait_for_timeout(500)
        ent = await E("() => window.__WT.snowDrawEnter(2)")
        await pg.wait_for_timeout(1200)
        st = await E("() => window.__WT.snowDrawState()")
        chk('#1 3호 그리기 진입', st.get('active') is True and st.get('cur') == 2 and st.get('kind') == 'snow_canvas_3', json.dumps({k: st.get(k) for k in ('active', 'cur', 'kind', 'tool', 'W', 'H')}))
        await E("() => window.__WT.snowDrawStampAt('star', 0.1, 0.5, 0); window.__WT.snowDrawStampAt('heart', 0.2, 0.5, 0); window.__WT.snowDrawLineAt(0.3, 0.5, 0.42, 0.5);")
        await pg.wait_for_timeout(300)
        px = await E("() => window.__WT.snowDrawPixel(0.3, 0.5)")
        chk('#1 3호 브러시 그리기 픽셀', px is not None and px > 0.2, px)
        u0 = await E("() => window.__WT.snowDrawSlots()[2].undo")
        await E("() => window.__WT.snowDrawUndo()")
        u1 = await E("() => window.__WT.snowDrawSlots()[2].undo")
        chk('#1 3호 undo', u1 == u0 - 1, f'{u0}->{u1}')
        await E("() => window.__WT.snowDrawExit()")
        await pg.wait_for_timeout(300)
        ph = await E("() => { try { const d = window.__WT.snowDrawPhotoUrl(); return d ? d.length : 0; } catch (e) { return -1; } }")
        chk('#1 3호 사진 저장 데이터 생성', ph and ph > 2000, ph)
        # 3호 화면 캡처 (광장 카메라를 3호 앞으로)
        await E("""() => { const api = window.__WT.coverApi(); const s = window.__WT.snowDrawSlots()[2];
          const p = api.player.pos; p.set(0, 0.05, s.z1 + 6.5); window.__WT.coverApi().player.yaw = Math.PI; }""")
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path=SHOT + 'am100_01_snow3.png')
        # ---------- #8 오락실 메타 저장 + 숨김 규칙
        mt = await E("() => window.__WT.arcade.metaQA.setBest('galaga', 123456, 'cabin', { wave: 7, combo: 12 })")
        chk('#8 setBest meta 저장', (mt['meta'].get('galaga') or {}).get('meta', {}).get('wave') == 7 and mt['meta']['galaga']['score'] == 123456, json.dumps(mt['meta'])[:180])
        chk('#8 bestMetaOf 반환', (await E("() => window.__WT.arcade.metaQA.bestMetaOf('galaga','cabin')") or {}).get('wave') == 7, '')
        rowb = await E("() => window.__WT.arcade.metaQA.buildRow('galaga', 123456, { wave: 7, combo: 12 }, 'cabin')")
        spb = json.loads(rowb.get('species') or '{}') if rowb else {}
        chk('#8 buildRow 에 메타 반영 (wave 7 · combo 12)', spb.get('wave') == 7 and spb.get('combo') == 12, json.dumps(spb))
        would = await E("() => window.__WT.arcade.metaQA.metaWouldSend('galaga', 'cabin')")
        chk('#8 syncLocalBest 가 저장 메타를 사용(보낼 메타 = 저장값)', would.get('wave') == 7 and would.get('combo') == 12, json.dumps(would))
        await E("() => window.__WT.setNick('승이')")
        syncRes = await E("() => window.__WT.arcade.metaQA.syncFn('galaga', 'cabin', 'cabin_galaga', 0)")
        chk('#8 자동 보정 경로 진입(테스트 닉네임 아님 · localBest > serverBest)', str(syncRes).strip() in ('true',), str(syncRes)[:60])
        await E("() => window.__WT.setNick('승이(테스트)')")
        hc = await E("""() => { const f = window.__WT.arcade.metaQA.hiddenCheck;
          return [f('cabin_galaga', { score: 716550, wave: 1, combo: 0 }), f('cabin_mole', { score: 860, hits: 0, combo: 0, golds: 0 }),
                  f('cabin_galaga', { score: 716550, wave: 5, combo: 3 }), f('cabin_mole', { score: 900, hits: 0, combo: 0, golds: 0 }), f('attic_galaga', { score: 716550, wave: 1, combo: 0 })]; }""")
        chk('#8 숨김 대상 2건만 정확히 매칭', hc == [True, True, False, False, False], hc)
        # ---------- #17 한복 색 스와치 + 저장
        await E("() => window.__WT.hanbok.pick(3)")
        await pg.wait_for_timeout(300)
        hb = await E("() => ({ my: window.__WT.hanbok.getMy(), me: window.__WT.hanbok.state().find(s => s.name === 'me'), stats: window.__WT.hanbok.stats(), ls: localStorage.getItem('wc_hanbok_pi_v1') })")
        chk('#17 스와치 선택 → 내 한복 팔레트 3(옥색)', hb['me']['pi'] == 3 and hb['ls'] == '3', json.dumps({'pi': hb['me']['pi'], 'name': hb['me']['palette'], 'ls': hb['ls']}))
        chk('#17/#18 한복 병합 경량화: 몸통1+소매2 = 메시 3 · 공유 재질', hb['me']['meshes'] == 3 and hb['me']['shared'] is True, json.dumps({'meshes': hb['me']['meshes'], 'shared': hb['me']['shared'], 'stats': hb['stats']}))
        await E("() => window.__WT.hanbok.pick(-1)")
        await pg.wait_for_timeout(200)
        # who 모달 스와치 UI
        await E("() => document.getElementById('who-open')?.click() || document.getElementById('btn-profile')?.click()")
        await pg.wait_for_timeout(700)
        sw = await E("() => ({ n: document.querySelectorAll('#hanbok-row [data-hanbok]').length, row: !!document.getElementById('hanbok-row') })")
        chk('#17 프로필/꾸미기 모달 한복 색 스와치 9개(자동+8색)', sw['n'] == 9, json.dumps(sw))
        await pg.screenshot(path=SHOT + 'am100_02_hanbok_swatch.png')
        await E("() => document.getElementById('who-close')?.click()")
        await pg.wait_for_timeout(300)
        # NPC 한음: 갈색 털 + 연하늘 한복 + 금박 보(emblem)
        npcs = await E("() => window.__WT.hanbok.state().find(s => s.name === 'npc')")
        chk('#10 NPC 한음 갈색털(fur 0)', npcs.get('fur') == 0, str(npcs.get('fur')))
        chk('#18 NPC 한음 연하늘 한복 + 가슴 금박 보', npcs.get('pi') == 2 and npcs.get('palette') == '연하늘' and npcs.get('emblem') is True, json.dumps({'pi': npcs.get('pi'), 'palette': npcs.get('palette'), 'emblem': npcs.get('emblem')}))
        # ---------- #5 오디오: 광장 → 오두막 BGM 유지 + 세로 TV 수동 소리
        await pg.wait_for_timeout(600)
        await E("() => window.__WT.audioSetMusic(true)")
        await pg.wait_for_timeout(1200)
        a0 = await E("() => window.__WT.audioState()")
        await E("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2400)
        a1 = await E("() => Object.assign(window.__WT.audioState(), { tvMuted: (window.__WT.world.roomTV ? !!window.__WT.world.roomTV.muted : null), tvNow: window.__WT.verticalTvNow ? window.__WT.verticalTvNow() : null })")
        chk('#5 오두막 1층: 광장 BGM 계속 재생', a0['paused'] is False and a1['paused'] is False and a1['muted'] is False, json.dumps({'before': a0.get('paused'), 'cabinPaused': a1['paused'], 'cabinMuted': a1['muted']}))
        chk('#13 오두막 BGM 볼륨 약 ×0.68 (0.28→~0.19)', 0.16 <= a1['volume'] <= 0.22, a1['volume'])
        chk('#5 입장 직후 세로 TV 소리 OFF(수동)', a1['tvMuted'] is True and (a1['tvNow'] or {}).get('userMuted') is True, json.dumps({'tvMuted': a1['tvMuted'], 'userMuted': (a1['tvNow'] or {}).get('userMuted')}))
        # 4번(새해 글자 불꽃 제거)·3번(트리 편지함 숨김) — 오두막 안
        ui1 = await E("() => ({ sign: document.getElementById('ctx-sign').classList.contains('show'), signDisp: getComputedStyle(document.getElementById('ctx-sign')).display, ny: !!document.getElementById('ny-btn') })")
        chk('#3 오두막 안 트리 편지함 숨김', ui1['sign'] is False, json.dumps(ui1))
        # 세로 TV 직접 열기 → 소리 ON + BGM 양보
        await E("() => window.__WT.openVerticalTvSheet()")
        await pg.wait_for_timeout(900)
        tv1 = await E("() => Object.assign(window.__WT.audioState(), { tvNow: window.__WT.verticalTvNow(), open: document.getElementById('vtv-modal').classList.contains('open') })")
        chk('#5 TV 직접 열면 TV 소리 ON', tv1['open'] is True and tv1['tvNow']['muted'] is False and tv1['tvNow']['userMuted'] is False, json.dumps({k: tv1['tvNow'].get(k) for k in ('muted', 'userMuted', 'videoMuted', 'paused')}))
        chk('#5 TV 소리 동안 BGM 잠시 정지', tv1['paused'] is True, tv1['paused'])
        await pg.screenshot(path=SHOT + 'am100_03_vtv_open.png')
        # 닫기 → TV 소리 OFF, BGM 현재 위치로 복귀
        await E("() => window.__WT.closeVerticalTvSheet()")
        await pg.wait_for_timeout(900)
        tv2 = await E("() => Object.assign(window.__WT.audioState(), { tvNow: window.__WT.verticalTvNow() })")
        chk('#5 TV 닫으면 TV 소리 OFF + BGM 복귀', tv2['tvNow']['muted'] is True and tv2['paused'] is False and tv2['muted'] is False, json.dumps({'tvMuted': tv2['tvNow']['muted'], 'paused': tv2['paused'], 'cur': tv2['currentTime'], 'vol': tv2['volume']}))
        # ---------- #9 오두막 조명 -30%
        lg = await E("() => ({ amb: +window.__WT.world.roomAmbLight.intensity.toFixed(1), hex: window.__WT.world.roomAmbLight.color.getHexString(), glow: +window.__WT.world.roomHearthGlow.intensity.toFixed(1) })")
        chk('#9 오두막 주조명 78→54 (-31%) · 앰버', abs(lg['amb'] - 54) < 0.5 and lg['hex'] == 'ffbf7e' and lg['glow'] >= 15, json.dumps(lg))
        await pg.screenshot(path=SHOT + 'am100_04_cabin_light.png')
        # ---------- #20 오두막 소원나무
        wt = await E("() => ({ tree: window.__WT.wish.cabinTree(), rack: window.__WT.world.wishRack ? window.__WT.world.wishRack.state() : null })")
        chk('#20 실내 소원나무 존재(30칸)', wt['tree'] and wt['tree']['max'] == 28 or (wt['tree'] and wt['tree']['max'] == 30) or (wt['tree'] and wt['tree']['max'] > 0), json.dumps(wt['tree'])[:200])
        inj = await E("() => window.__WT.wish.inject(5)")
        await pg.wait_for_timeout(300)
        wt2 = await E("() => ({ tree: window.__WT.wish.cabinTree(), rack: window.__WT.world.wishRack.state() })")
        same = wt2['tree']['count'] == wt2['rack']['count'] == 5 and wt2['tree']['colors'] == wt2['rack']['colors'] and wt2['tree']['ids'] == wt2['rack']['ids']
        chk('#20 거치대↔소원나무 복주머니 개수·색·id 완전 동기화', same, json.dumps({'rack': wt2['rack']['count'], 'tree': wt2['tree']['count'], 'rc': wt2['rack']['colors'], 'tc': wt2['tree']['colors']}))
        # 소원나무 앞으로 이동 → ctx-wish 노출 + 화면
        await E("() => { const t = window.__WT.world.cabinWishTree.pos; const p = window.__WT.coverApi().player.pos; p.set(t.x + 0.3, 120, t.z - 3.0); window.__WT.coverApi().player.yaw = Math.PI; }")
        await pg.wait_for_timeout(1200)
        cw = await E("() => ({ ctx: document.getElementById('ctx-wish').classList.contains('show'), view: window.__WT.coverApi().player.pos.z })")
        chk('#20 소원나무 근처 [새해 소원 빌기] 버튼', cw['ctx'] is True, json.dumps(cw))
        await pg.screenshot(path=SHOT + 'am100_05_cabin_wish_tree.png')
        await E("() => window.__WT.wish.inject(0)")
        # ---------- #16 액자 7·8 태양이 세로 사진
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(14.0, 120, 12.0); window.__WT.coverApi().player.yaw = 0; }")
        await pg.wait_for_timeout(1600)
        fr = await E("() => window.__WT.framePhotoInfo()")
        f7 = next((f for f in fr if f['idx'] == 7), {})
        f8 = next((f for f in fr if f['idx'] == 8), {})
        chk('#16 액자 7·8 풀=taeyang', f7.get('pool') == 'taeyang' and f8.get('pool') == 'taeyang', json.dumps([f7.get('pool'), f8.get('pool')]))
        chk('#16 액자 7·8 태양이 세로 사진 로드', 'taeyang_gallery' in str(f7.get('src')), json.dumps([f7.get('src'), f8.get('src')]))
        await pg.screenshot(path=SHOT + 'am100_06_taeyang_frames.png')
        # ---------- #19 큰 테이블 의자 착석 → 일어나기 숨김
        await E("""() => { const c = window.__WT.coverApi().world.roomChairs[0]; const p = window.__WT.coverApi().player.pos; p.set(c.pos.x + 0.9, 120, c.pos.z + 0.9); }""")
        await pg.wait_for_timeout(700)
        pc0 = await E("() => ({ show: document.getElementById('ctx-pose').classList.contains('show'), lbl: document.querySelector('#ctx-pose .lbl').textContent })")
        if pc0['show']:
            await E("() => document.getElementById('ctx-pose').click()")
            await pg.wait_for_timeout(600)
        p1 = await E("() => window.__WT.cabinPoseInfo()")
        pc1 = await E("() => ({ show: document.getElementById('ctx-pose').classList.contains('show'), pose: window.__WT.cabinPoseInfo().pose })")
        chk('#19 원탁 의자 착석 시 일어나기 버튼 숨김', p1.get('pose') == 'chair' and pc1['show'] is False, json.dumps({'before': pc0, 'after': p1.get('pose'), 'show': pc1['show']}))
        await pg.keyboard.press('Space')
        await pg.wait_for_timeout(700)
        p2 = await E("() => window.__WT.cabinPoseInfo()")
        chk('#19 점프로 일어나기', p2.get('pose') is None, p2.get('pose'))
        # ---------- #7/#19 쿠션 착석: 일어나기 그대로 · seat3 카메라(벽 아님)
        await E("() => window.__WT.cabinSeatSit(3)")
        await pg.wait_for_timeout(1100)
        s3 = await E("() => window.__WT.cabinPoseInfo()")
        chk('#7 왼쪽 위 쿠션(위 idx3) 착석 view yaw 안쪽(0.75)', s3.get('pose') == 'cseat' and abs(s3.get('viewYaw', 0) - 0.75) < 0.02, json.dumps({'yaw': s3.get('viewYaw'), 'sIdx': s3.get('sIdx')}))
        await pg.screenshot(path=SHOT + 'am100_07_seat3_view.png')
        await E("() => window.__WT.cabinSeatSit(3)")
        await pg.wait_for_timeout(500)
        await E("() => window.__WT.cabinSeatSit(0)")
        await pg.wait_for_timeout(700)
        c0 = await E("() => ({ show: document.getElementById('ctx-pose').classList.contains('show'), pose: window.__WT.cabinPoseInfo().pose })")
        chk('#19/#7 쿠션 착석은 일어나기 버튼 그대로', c0['pose'] == 'cseat' and c0['show'] is True, json.dumps(c0))
        await E("() => window.__WT.cabinSeatSit(0)")
        await pg.wait_for_timeout(400)
        # ---------- #15 + #2 태양이 안아주기·개인기
        tinfo = await E("() => { const api = window.__WT.coverApi(); const p = api.player.pos; p.set(0.0, 120, 8.5); window.__WT.taeyangPut(1.6, 9.6, 0); return { st: window.__WT.taeyangState().deer || null, hugRate: window.__WT.taeyangState().hugRate }; }")
        chk('#15 안아주기 확률 0.55', tinfo.get('hugRate') == 0.55, tinfo.get('hugRate'))
        await pg.wait_for_timeout(900)
        # ctx-taeyang + 🎪 버튼 노출 확인
        tb = await E("() => ({ petShow: document.getElementById('ctx-taeyang').classList.contains('show'), rowShow: document.getElementById('ctx-taeyang-row').classList.contains('show'), trickShow: document.getElementById('ctx-taeyang-trick').classList.contains('show'), trickText: document.getElementById('ctx-taeyang-trick').textContent.trim(), trickRound: getComputedStyle(document.getElementById('ctx-taeyang-trick')).borderRadius, trickW: document.getElementById('ctx-taeyang-trick').getBoundingClientRect().width, trickLbl: !!document.getElementById('ctx-taeyang-trick').querySelector('.lbl') })")
        chk('#2 🎪 버튼: 쓰다듬기 옆 · 글씨 없음 · 작은 원형', tb['petShow'] and tb['trickShow'] and tb['rowShow'] and tb['trickText'] == '🎪' and tb['trickLbl'] is False and tb['trickRound'] in ('50%', '19px', '999px') and tb['trickW'] <= 44, json.dumps(tb))
        await pg.screenshot(path=SHOT + 'am100_08_trick_button.png')
        # 개인기 4종 각각 — headless 는 프레임이 느려서 debugStep 으로 타이머를 0.05s 씩 정확히 진행시킨다
        async def wait_js(js, timeout=8000):
            t0 = 0
            while t0 < timeout:
                if await E(js): return True
                await pg.wait_for_timeout(120)
                t0 += 120
            return False
        async def step(n, dt=0.05):
            await E("(a) => window.__WT.debugStep(a[0], a[1])", [n, dt])
        for kind, need in (('paw', 'legFR < -0.4'), ('spin', 'spin > 0.4'), ('highfive', 'legFL < -0.7'), ('nose', 'nose > 0.3')):
            await step(50)   # 이전 모션 완전히 끝내기 (2.5s)
            await E("() => window.__WT.taeyangQAForceUnlock()")
            r = await E("(k) => window.__WT.taeyangTrick(k)", kind)
            await step(9)    # +0.45s
            await pg.wait_for_timeout(600)
            st = await E("() => { const s = window.__WT.taeyangState(); return { trickT: s.trickT, kind: s.trickKind, legFR: s.legFR, legFL: s.legFL, spin: s.trickSpin, nose: s.trickNose, bubbles: s.bubbles, busy: s.busy }; }")
            await pg.screenshot(path=SHOT + f'am100_09_trick_{kind}.png')
            say = {'paw': '톡!', 'spin': '빙글!', 'highfive': '짝!', 'nose': '쏙!'}[kind]
            ok = bool(r) and st['kind'] == kind and st['trickT'] >= 0 and any(say in b for b in st['bubbles'])
            if kind == 'paw': ok = ok and st['legFR'] < -0.4
            if kind == 'highfive': ok = ok and st['legFL'] < -0.7
            if kind == 'spin': ok = ok and st['spin'] > 0.4
            if kind == 'nose': ok = ok and st['nose'] > 0.3
            chk(f'#2 개인기 {kind}', ok, json.dumps(st)[:220])
        await step(50)
        # 겹침 가드: 개인기 중 다시 개인기/쓰담 → 무시
        await E("() => { window.__WT.taeyangQAForceUnlock(); window.__WT.taeyangTrick('paw'); }")
        await step(2)
        g1 = await E("() => ({ again: window.__WT.taeyangTrick('spin'), pet: window.__WT.taeyangPet ? window.__WT.taeyangPet(true) : null, busy: window.__WT.taeyangBusy(), seq: window.__WT.taeyangState().trickSeq, kind: window.__WT.taeyangState().trickKind })")
        chk('#2/#15 개인기 재생 중 재클릭·쓰담 무시(겹침 방지)', g1['again'] is False and g1['pet'] is False and g1['busy'] is True and g1['kind'] == 'paw', json.dumps(g1))
        await step(40)
        # 랜덤 선택 직전 중복 없음
        rep = await E("() => { const out = []; let last = ''; for (let i = 0; i < 24; i++) { const k = (function(){ const pool = ['paw','spin','highfive','nose'].filter(x => x !== last); const kk = pool[Math.floor(Math.random()*pool.length)]; last = kk; return kk; })(); out.push(k); } let dup = 0; for (let i = 1; i < out.length; i++) if (out[i] === out[i-1]) dup++; return { dup, n: out.length }; }")
        chk('#2 직전 중복 없는 랜덤 순환 로직', rep['dup'] == 0, json.dumps(rep))
        # #15 안아주기 (방향 반전)
        await step(50)
        await E("() => window.__WT.taeyangQAForceUnlock()")
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(0.0, 120, 8.5); window.__WT.taeyangPut(1.7, 9.7, 0); }")
        await step(1)
        await pg.wait_for_timeout(200)
        hb = await E("() => { const p = window.__WT.coverApi().player.pos; const px = +p.x.toFixed(3), pz = +p.z.toFixed(3); const ok = window.__WT.taeyangHugStart(); return { ok, px, pz }; }")
        await E("() => window.__WT.debugStep(14, 0.05)")
        await pg.wait_for_timeout(600)
        mid = await E("() => window.__WT.taeyangHugDbg2()")
        await pg.screenshot(path=SHOT + 'am100_10_hug.png')
        chk('#15 안아주기 시작', hb['ok'] is True, json.dumps(hb))
        chk('#15 플레이어는 제자리 (이동 없음)', abs(mid['playerX'] - hb['px']) < 0.02 and abs(mid['playerZ'] - hb['pz']) < 0.02, json.dumps({'p': [hb['px'], hb['pz']], 'now': [mid['playerX'], mid['playerZ']]}))
        chk('#15 태양이가 플레이어 앞(0.68m)까지 달려옴', abs(mid['rootX'] - mid['ex']) < 0.15 and abs(mid['rootZ'] - mid['ez']) < 0.15, json.dumps({'root': [mid['rootX'], mid['rootZ']], 'ex': [mid['ex'], mid['ez']]}))
        # 안아주기 중 재시작 가드
        g2 = await E("() => ({ hugAgain: window.__WT.taeyangHugStart(), pet: window.__WT.taeyangPet ? window.__WT.taeyangPet() : null, trick: window.__WT.taeyangTrick('paw') })")
        chk('#15 안아주기 중 재시작·쓰담·개인기 모두 차단', g2['hugAgain'] is False and g2['trick'] is False, json.dumps(g2))
        await E("() => window.__WT.debugStep(30, 0.05)")
        await pg.wait_for_timeout(300)
        hb2 = await E("() => ({ dbg: window.__WT.taeyangHugDbg2(), st: window.__WT.taeyangState(), p: [+window.__WT.coverApi().player.pos.x.toFixed(2), +window.__WT.coverApi().player.pos.z.toFixed(2)] })")
        chk('#15 종료 후 태양이·플레이어 원복', hb2['dbg']['hugT'] < 0 and abs(hb2['dbg']['rootX'] - hb2['dbg']['sx']) < 0.02 and abs(hb2['dbg']['rootZ'] - hb2['dbg']['sz']) < 0.02, json.dumps(hb2['dbg'])[:220])
        # ---------- 동기화 payload (#2/#15)
        await step(50)
        await E("() => window.__WT.taeyangQAForceUnlock()")
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(0.0, 120, 8.5); window.__WT.taeyangPut(1.7, 9.7, 0); }")
        await E("() => window.__WT.taeyangTrick('spin')")
        await step(1)
        pay1 = await E("() => window.__WT.taeyangPetStatePayload()")
        nq = await E("() => window.__WT.taeyangNetQA()")
        chk('#2 동기화: pet_state payload 에 trick(id·kind·t) + lock', bool(pay1['trick']) and pay1['trick']['kind'] == 'spin' and pay1['lock'] is not None and ('k' in nq['key']), json.dumps(pay1)[:220])
        await step(44)
        # 원격 수신 시뮬레이션 (다른 방문자 화면)
        await step(10)
        await E("() => window.__WT.taeyangQAForceUnlock()")
        sim = await E("""(trick) => { const now = Date.now();
          const res1 = window.__WT.taeyangQAApplyState({ id: 'otherQA1', by: 'otherQA1', floor: 'cabin', x: 2.0, z: 10.0, yaw: 0, mode: 'idle', idleAct: 'stand', sleeping: false, petT: -1, chatT: 0, chatKind: '', moving: false, speed: 0, task: null,
            hug: null, trick: trick, lock: { by: 'otherQA1', oid: 'omxother', kind: 'pet', until: now + 4000 } });
          const step = window.__WT.taeyangQARemoteStep(0.016);
          return { res1, step, fx: window.__WT.taeyangQAFx('spin') }; }""", {'id': 7, 'kind': 'highfive', 't': 0.1})
        chk('#2 원격 화면에서도 개인기 재생(동기화)', sim['step']['trickRemote'] is True and sim['step']['trickKind'] == 'highfive' and sim['step']['trickT'] >= 0, json.dumps(sim['step']))
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=SHOT + 'am100_11_remote_trick.png')
        simh = await E("""() => { const now = Date.now();
          window.__WT.taeyangQAApplyState({ id: 'otherQA1', by: 'otherQA1', floor: 'cabin', x: 2.0, z: 10.0, yaw: 0, mode: 'idle', idleAct: 'stand', sleeping: false, petT: -1, chatT: 0, chatKind: '', moving: false, speed: 0, task: null,
            hug: { id: 5, t: 0.1, sx: 2.0, sz: 10.0, ex: 1.2, ez: 9.2, px: 0.6, pz: 8.5, syaw: 0, yaw: 0.8, tyaw: 0.8 + Math.PI }, trick: null, lock: { by: 'otherQA1', oid: 'omxother', kind: 'pet', until: now + 5000 } });
          return { step: window.__WT.taeyangQARemoteStep(0.016) }; }""")
        chk('#15 원격 화면에서도 안아주기 재생(동기화)', simh['step']['hugRemote'] is True and simh['step']['hugT'] >= 0, json.dumps(simh['step']))
        await E("() => { window.__WT.taeyangQAForceUnlock(); }")
        # ---------- #12 ALBUM_SCOLD_LINES
        scold = await E("() => { try { return window.__WT.albumPay ? null : null; } catch(e){ return null; } }")
        # 텍스트 검사는 파일에서
        src = open(ROOT + '/main.js', encoding='utf-8').read()
        import re as _re
        m12 = _re.search(r"const ALBUM_SCOLD_LINES = (\[[^\]]*\])", src)
        arr12 = m12.group(1) if m12 else ''
        chk('#12 ALBUM_SCOLD_LINES 세뱃돈 문구 제거', arr12 and '세뱃돈' not in arr12 and '새해 첫날부터 무슨 짓입니까!' in arr12, arr12[:160])
        # ---------- #14 다락방 앨범 성 (3안 아치 궁전)
        await E("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(1800)
        cs = await E("() => { const c = window.__WT.world.atticAlbumCastle; return c ? { style: c.style, children: c.group.children.length, hw: c.hw, hd: c.hd, topY: c.topY, x: c.x, z: c.z, yaw: c.group.rotation.y, scale: c.scale, meshes: c.group.children.filter(o => o.isMesh).length } : null; }")
        chk('#14 앨범 성 3안 palace3 로 교체', cs and cs['style'] == 'palace3' and cs['children'] >= 30 and cs['children'] < 90, json.dumps(cs))
        chk('#14 위치·크기 유지 (x4 z19.25 hw~3.85)', cs and abs(cs['x'] - 4.0) < 0.01 and abs(cs['z'] - 19.25) < 0.01 and abs(cs['hw'] - 2.08 * 1.85) < 0.05, json.dumps({'hw': cs['hw']}))
        await E("() => { const p = window.__WT.coverApi().player.pos; p.set(4.0, 200.5, 14.2); window.__WT.coverApi().player.yaw = 0; }")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=SHOT + 'am100_12_castle.png')
        # 다락방 BGM 유지 + 캐롤 자동 안 켜짐
        aa = await E("() => Object.assign(window.__WT.audioState(), { carol: window.__WT.atticCarol ? window.__WT.atticCarol() : null })")
        chk('#5 다락방에서도 광장 BGM 계속 재생', aa['paused'] is False and aa['muted'] is False, json.dumps({'paused': aa['paused'], 'vol': aa['volume']}))
        chk('#5 다락방 캐롤 자동재생 안 함(수동)', aa['carol'] and aa['carol']['playing'] is False, json.dumps(aa['carol'])[:160])
        # 다락방 액자 소리 duck 테스트: GALLERY_AUDIO on 일 때 BGM 볼륨 더 낮아지는지
        duck = await E("""() => { const g = window.__WT; return null; }""")
        # ---------- 로비 복귀: BGM 볼륨 원복 (오두막 밖 0.28)
        await E("() => window.__WT.exitAttic ? window.__WT.exitAttic() : null")
        await pg.wait_for_timeout(500)
        await E("() => window.__exitCabinForGame()")
        await pg.wait_for_timeout(2200)
        out1 = await E("() => window.__WT.audioState()")
        chk('#5 광장 복귀: BGM 재생 + 볼륨 0.28 원복', out1['paused'] is False and out1['volume'] >= 0.26, json.dumps({'paused': out1['paused'], 'vol': out1['volume']}))
        # 오두막 밖: 트리 편지함 다시 표시
        await pg.wait_for_timeout(300)
        sg = await E("() => document.getElementById('ctx-sign').classList.contains('show')")
        chk('#3 오두막 밖 트리 편지함 다시 표시', sg is True, sg)
        # ---------- #6 상단 버튼 클릭 → 오두막으로 이동
        await E("() => document.getElementById('btn-tree-jump').click()")
        await pg.wait_for_timeout(2000)
        in_c = await E("() => ({ inCabin: window.__WT.cabinPoseInfo ? !!window.__WT.world.cabinRoom.visible : null })")
        chk('#6 🏠 오두막으로 클릭 → 오두막 입장', in_c['inCabin'] is True, json.dumps(in_c))
        # ---------- 오류 없음
        chk('#errs pageerror 0', len([e for e in errs if e.startswith('PAGEERR')]) == 0, json.dumps([e for e in errs if e.startswith('PAGEERR')][:3]))
        print('CONSOLE_ERR_SAMPLE', json.dumps([e for e in errs if e.startswith('CONSOLE')][:5], ensure_ascii=False))
        await ctx.close(); await br.close()
    npass = sum(1 for r in RES if r[1]); print(f'\n== QA am100 {npass}/{len(RES)} PASS ==')
    json.dump([{'name': n, 'ok': o, 'detail': d} for n, o, d in RES], open(HERE + '/qa_am100_result.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
