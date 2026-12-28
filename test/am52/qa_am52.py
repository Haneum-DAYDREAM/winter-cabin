import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am52')
from am52_util import *

OWNER = 'omxdw1bhwqkcvsr26'
FAILS = []
def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:700]), flush=True)
    if not ok: FAILS.append(label)
    return ok

def cam(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx*dx + dy*dy + dz*dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/dist), 'dist': dist}

async def shot(pg, path, a, fov=None):
    for _ in range(3):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            im = Image.open(path).convert('L')
            if sum(im.resize((32, 20)).getdata()) / 640 > 8: return
        except Exception:
            pass
        await pg.wait_for_timeout(400)
    print('SHOT_DARK', path, flush=True)

IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1'
VOL_LOCK_JS = "(() => { try { Object.defineProperty(HTMLMediaElement.prototype, 'volume', { get() { return 1; }, set(v) {}, configurable: true }); window.__volLockEmu = true; } catch (e) {} })();"

async def part_desktop(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
    oy1 = await pg.evaluate("() => window.__WT.world.roomOriginY")
    # ---------- #1 동키 인형 ----------
    dk = await pg.evaluate("() => window.__WT.donkeyToyState()")
    print('DONKEY', json.dumps(dk), flush=True)
    chk(dk and dk['visible'] and dk['parentVisible'] and dk['meshes'] >= 30, '#1 1층 동키 인형 존재(38메시)', dk)
    chk(abs(dk['x'] - 17.35) < 0.01 and abs(dk['z'] + 5.15) < 0.01, '#1 동키 위치 (17.35,-5.15) 장난감 공 옆 구석', dk)
    await shot(pg, TMP + 'v_donkey_front.png', cam(17.35, oy1 + 0.55, -5.15, 15.5, oy1 + 1.5, -3.7), fov=46)
    await shot(pg, TMP + 'v_donkey_area.png', cam(16.6, oy1 + 0.6, -6.0, 19.8, oy1 + 4.6, -0.8), fov=60)
    tapok = await pg.evaluate("() => window.__WT.donkeyToyTap()"); await pg.wait_for_timeout(250)
    dk2 = await pg.evaluate("() => window.__WT.donkeyToyState()")
    st = await pg.evaluate("() => window.__WT.albumPay.state()" )
    bub = await pg.evaluate("() => window.__WT.albumPay.state().bubbles.filter(b => b.who==='deer').map(b => b.text)")
    print('DONKEY_TAP', tapok, json.dumps(dk2), bub, flush=True)
    chk(dk2['taps'] >= 1 and dk2['tapT'] > 0, '#1 동키 인형 톡 → 말랑 튐(tapT>0)', dk2)
    chk(any('삑' in t or '동키' in t for t in bub), '#1 동키 인형 톡 말풍선', bub)
    # collider check: place player right inside the donkey and walk (W) — must be pushed out to r+0.12+0.42=1.04? (r+0.12=0.62)
    await pg.evaluate("() => { const W = window.__WT; W.player.pos.x = 17.35; W.player.pos.z = -5.55; W.keys.up = true; W.debugStep(30, 1/60); W.keys.up = false; }")
    pp = await pg.evaluate("() => [+window.__WT.player.pos.x.toFixed(2), +window.__WT.player.pos.z.toFixed(2)]")
    dd = math.hypot(pp[0] - 17.35, pp[1] + 5.15)
    print('DONKEY_COLLIDE', pp, round(dd, 2), flush=True)
    chk(dd >= 0.6, '#1 동키 인형 충돌(플레이어 통과 불가 · 중심 거리>=0.62)', [pp, dd])

    # ---------- #3 ESN 사무실 책상 ----------
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2600)
    oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
    desks = await pg.evaluate("""() => window.__WT.world.atticOfficeDecor.desks.map(d => ({x:d.x,z:d.z,hw:d.hw,hd:d.hd,chairX:+d.chairX.toFixed(2),chairZ:+d.chairZ.toFixed(2),rotY:+d.rotY.toFixed(3),faceX:+d.faceX.toFixed(2),faceZ:+d.faceZ.toFixed(2),label:d.label,monitor:d.monitor}))""")
    print('DESKS', json.dumps(desks, ensure_ascii=False), flush=True)
    pac = next(d for d in desks if d['monitor'] == 'pacman'); tet = next(d for d in desks if d['monitor'] == 'tetris'); gal = next(d for d in desks if d['monitor'] == 'galaga')
    chk(abs(pac['rotY'] - math.pi/2) < 0.01 and pac['hw'] < 1 and pac['hd'] > 1 and abs(pac['chairX'] - (pac['x'] + 1.15)) < 0.05, '#3 팩맨(1번) 책상 = 세로형(rotY π/2 · 의자 오른쪽)', pac)
    chk(abs(tet['rotY']) < 0.01 and tet['hw'] > 1 and tet['hd'] < 1 and abs(tet['chairZ'] - (tet['z'] + 1.15)) < 0.05, '#3 테트리스(2번) 책상 = 가로형(rotY 0 · 의자 남쪽)', tet)
    chk(abs(gal['rotY']) < 0.01, '#3 갤러그(3번) 책상 가로형 유지', gal)
    chk(pac['z'] < 5.2 and tet['z'] < 6.3 and gal['z'] < 5.9, '#3 세 책상 모두 놀이방(가벽) 쪽으로 당김(z 4.9/6.0/5.6)', [pac['z'], tet['z'], gal['z']])
    cols = await pg.evaluate("""() => (window.__WT.world.atticColliders||[]).filter(c => c.x>3 && c.x<23 && c.z>1 && c.z<20)""")
    boxp = [c for c in cols if c['type']=='box' and abs(c['x']-pac['x'])<0.01]
    chk(boxp and abs(boxp[0]['hw']-0.68)<0.01 and abs(boxp[0]['hd']-1.5)<0.01, '#3 팩맨 책상 충돌 박스(세로형) 동기화', boxp)
    # gaps: passable corridors around desks
    gaps = await pg.evaluate("""() => { const W = window.__WT; const op = (x,z,p) => { const b = W.world.atticColliders||[]; for (const c of b) { if (c.type==='circle') { if (Math.hypot(x-c.x,z-c.z) < c.r+ (p||0.42)) return false; } else { if (Math.abs(x-c.x) < c.hw+(p||0.42) && Math.abs(z-c.z) < c.hd+(p||0.42)) return false; } } return true; };
        return { betweenPacTet: op(12.3, 4.9, 0), betweenTetGal: op(16.6, 5.0, 0), frontWall: op(10.2, 2.2, 0), frontWall2: op(14.6, 2.2, 0), frontWall3: op(18.8, 2.2, 0), southWalk: op(14.6, 8.6, 0), toTetChair: op(14.6, 8.2, 0) }; }""")
    print('DESK_GAPS', json.dumps(gaps), flush=True)
    chk(gaps['betweenPacTet'] and gaps['betweenTetGal'] and gaps['frontWall'] and gaps['frontWall2'] and gaps['frontWall3'] and gaps['southWalk'], '#3 책상 사이·가벽 앞·앞쪽 통로 모두 통행 가능(0.42 여유)', gaps)
    await pg.evaluate("() => window.__WT.atticSeed(10.5, 10.0, Math.PI)"); await pg.wait_for_timeout(700)
    await shot(pg, TMP + 'v_desks_aerial.png', cam(14.2, oy + 0.6, 5.4, 14.4, oy + 8.6, 12.8), fov=62)
    await shot(pg, TMP + 'v_desks_front.png', cam(14.2, oy + 1.2, 5.4, 14.2, oy + 3.4, 14.2), fov=64)
    # monitors tick on new desks
    await pg.wait_for_timeout(1400)
    mon = await pg.evaluate("() => window.__WT.attMonitors().map(m => ({k:m.kind,x:+m.deskX.toFixed(2),z:+m.deskZ.toFixed(2),fr:m.frames}))")
    print('MON', json.dumps(mon), flush=True)
    chk(all(m['fr'] > 0 for m in mon) and any(m['k']=='pacman' and abs(m['x']-10.2)<0.01 for m in mon), '#3 새 책상 좌표에서 픽셀 모니터 3개 갱신(pacman 10.2,4.9)', mon)
    # 윤성모 감시 목표(모니터 정면) 가 막히지 않았는지
    ins = await pg.evaluate("""() => { const W = window.__WT.world; const ds = W.atticOfficeDecor.desks; return ds.map(dk => { const fx = dk.faceX, fz = dk.faceZ; const tx = dk.x + fx*2.25, tz = dk.z + fz*2.25; return {k:dk.monitor, tx:+tx.toFixed(2), tz:+tz.toFixed(2)}; }); }""")
    print('INSPECT_TARGETS', json.dumps(ins), flush=True)
    # 윤성모 이사 모니터 감시 순회가 새 책상 위치에서 정상 도착하는지 (감시 동선 정합)
    for i in range(220):
        await pg.evaluate("() => window.__WT.debugStep(15, 1/30)")
        st_ins = await pg.evaluate("() => window.__WT.officeInspectState()")
        if st_ins['hongState'] in ('idle', 'sit') and not st_ins['banterActive'] and st_ins['state'] in ('idle', 'return', 'wander', 'wanderLook'): break
    started = await pg.evaluate("() => window.__WT.officeInspect()")
    reached = None; last_ins = None
    for i in range(160):
        await pg.evaluate("() => window.__WT.debugStep(10, 1/30)")
        await pg.wait_for_timeout(55)
        st_ins = await pg.evaluate("() => window.__WT.officeInspectState()"); last_ins = st_ins
        if st_ins['state'] == 'monitorLook': reached = st_ins; break
    print('INSPECT_RUN', started, json.dumps(reached, ensure_ascii=False) if reached else json.dumps(last_ins, ensure_ascii=False), flush=True)
    chk(reached is not None and reached['inspectCount'] >= 1, '#3 윤 이사 모니터 감시 순회가 새 책상 위치에서 정상 도착', reached or last_ins)
    # 복귀까지
    back = None
    for i in range(160):
        await pg.evaluate("() => window.__WT.debugStep(10, 1/30)")
        await pg.wait_for_timeout(45)
        st_ins = await pg.evaluate("() => window.__WT.officeInspectState()")
        if st_ins['state'] in ('idle', 'wander', 'wanderLook'): back = st_ins; break
    print('INSPECT_BACK', json.dumps(back, ensure_ascii=False) if back else json.dumps(st_ins, ensure_ascii=False), flush=True)
    chk(back is not None and back['inspectSaid'] >= 1, '#3 윤 이사 감시 후 "잘 하고 있습니다" 대사·제자리 복귀', back or st_ins)

    # ---------- #4 앨범 성 ----------
    cas = await pg.evaluate("() => window.__WT.albumPay.state().castle")
    print('CASTLE', json.dumps(cas), flush=True)
    chk(abs(cas['x']-5.5)<0.01 and abs(cas['z']-18.75)<0.01 and abs(cas['scale']-1.5)<0.01, '#4 앨범 성 (5.5,18.75) 갈색 박스 옆 이동 + 1.5배 스케일', cas)
    chk(abs(cas['hw']-1.98)<0.02 and abs(cas['hd']-0.69)<0.02, '#4 앨범 성 충돌 박스 1.5배(hw 1.98 · hd 0.69)', cas)
    ccol = [c for c in cols if c['type']=='box' and abs(c['x']-5.5)<0.01]
    chk(ccol and abs(ccol[0]['hw']-1.98)<0.02, '#4 성 충돌 박스 atticColliders 에 1.5배로 반영', ccol)
    # 5면 텍스처 유지 확인
    tex = await pg.evaluate("""() => { const g = window.__WT.world.atticAlbumCastle.group; let imgs=0, loaded=0, uniq=new Set(); g.traverse(o => { if (!o.material) return; const ms = Array.isArray(o.material)?o.material:[o.material]; for (const m of ms) { if (m && m.map) { imgs++; const im=m.map.image; if (im && im.width>0) { loaded++; if (im.src) uniq.add(String(im.src).split('/').pop()); } } } }); return {imgs, loaded, uniq:[...uniq].sort()}; }""")
    print('CASTLE_TEX', json.dumps(tex), flush=True)
    chk(tex['loaded'] >= 6 and any('day' in u or 'dream' in u for u in tex['uniq']), '#4 실물 5면 daydream_box 텍스처 유지', tex)
    # proximity: 5.15 / 5.75 경계
    prox = await pg.evaluate("""() => { const W = window.__WT; const a = W.world.atticAlbumCastle; const test = (dx, dz) => { W.player.pos.x = a.x + dx; W.player.pos.z = a.z + dz; W.debugStep(1, 1/60); return document.getElementById('ctx-album').classList.contains('show'); };
        return { d3: test(0, -3.0), d5_0: test(0, -5.0), d5_4: test(0, -5.4), d6_2: test(0, -6.2) }; }""")
    print('PROX', json.dumps(prox), flush=True)
    chk(prox['d3'] and prox['d5_0'] and not prox['d6_2'], '#4 성 근접 판정: 3.0·5.0m 표시 / 6.2m 숨김(반경 5.15)', prox)
    far = await pg.evaluate("() => { const W = window.__WT; const a = W.world.atticAlbumCastle; W.player.pos.x = a.x; W.player.pos.z = a.z - 6.0; return W.albumPay.click(); }")
    chk(far is False, '#4 6.0m 밖에서 결제 클릭 무시(5.75m 경계)', far)
    await pg.evaluate("() => window.__WT.atticSeed(5.5, 15.4, 0)"); await pg.wait_for_timeout(700)
    await shot(pg, TMP + 'v_castle_boxes.png', cam(6.8, oy + 0.9, 18.4, 2.2, oy + 3.6, 14.6), fov=58)
    await shot(pg, TMP + 'v_castle_close.png', cam(5.5, oy + 0.9, 18.75, 5.2, oy + 2.9, 14.4), fov=56)

    # ---------- #5·#6 결제 체인 ----------
    await pg.evaluate("() => window.__WT.atticSeed(5.5, 15.4, 0)"); await pg.wait_for_timeout(500)
    ctxb = await pg.evaluate("() => ({ show: document.getElementById('ctx-album').classList.contains('show'), lbl: document.querySelector('#ctx-album .lbl').textContent })")
    chk(ctxb['show'] and ctxb['lbl'] == '홍동명 카드로 결제하기', '#5 앨범 성 근처 컨텍스트 버튼 [홍동명 카드로 결제하기]', ctxb)
    await pg.evaluate("() => document.getElementById('ctx-album').click()"); await pg.wait_for_timeout(250)
    s1 = await pg.evaluate("() => window.__WT.albumPay.state()")
    t1 = {(b['who'], b['text']) for b in s1['bubbles']}
    tt1 = s1['toasts'][0]
    print('STEP1', json.dumps({'step': s1['step'], 'bubbles': s1['bubbles'], 'toast': tt1}, ensure_ascii=False), flush=True)
    chk(s1['step'] == 1 and ('deer', '삐빅- 한도 초과입니다.') in t1, '#5 홍동명 카드 → 삐빅 한도 초과 말풍선(1곳)', s1['bubbles'])
    chk(not (tt1['show'] and '한도 초과' in tt1['el']), '#5 같은 문구가 토스트에 중복 표시되지 않음', tt1)
    lbl1 = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
    chk(lbl1 == '윤성모 카드로 결제하기', '#5 버튼이 [윤성모 카드로 결제하기] 로 전환', lbl1)
    await pg.evaluate("() => document.getElementById('ctx-album').click()"); await pg.wait_for_timeout(250)
    s2 = await pg.evaluate("() => window.__WT.albumPay.state()")
    print('STEP2', json.dumps({'step': s2['step'], 'bubbles': s2['bubbles'], 'toast': s2['toasts'][0], 'yoon': s2['yoonState']}, ensure_ascii=False), flush=True)
    chk(s2['step'] == 2 and s2['yoonState'] == 'albumRun', '#6 윤성모 카드 → 윤 이사 출발(albumRun)', s2['yoonState'])
    chk(not (s2['toasts'][0]['show'] and '카드로 결제' in s2['toasts'][0]['el']), '#5 결제 문구가 토스트로도 뜨지 않음', s2['toasts'][0])
    # advance until say
    said_step = None; reset_step = None; say_bubbles = None; say_toast = None; reset_bubbles = None
    for i in range(140):
        await pg.evaluate("() => window.__WT.debugStep(10, 1/30)")
        s = await pg.evaluate("() => window.__WT.albumPay.state()")
        if said_step is None and s['yoonSay'] == '무슨 짓입니까!':
            said_step = i
            say_bubbles = s['bubbles']; say_toast = s['toasts'][0]
            print('SAY@', i, json.dumps({'yoon': s['yoonState'], 'pos': s['yoonPos'], 'bubbles': say_bubbles, 'toast': say_toast, 'step': s['step']}, ensure_ascii=False), flush=True)
        if said_step is not None and s['step'] == 0:
            reset_step = i; reset_bubbles = s['bubbles']
            print('RESET@', i, 'afterSay', i - said_step, json.dumps({'step': s['step'], 'bubbles': reset_bubbles, 'toast': s['toasts'][0], 'yoon': s['yoonState'], 'resets': s['resets']}, ensure_ascii=False), flush=True)
            break
    chk(said_step is not None and any(b['who'] == 'yoon' and b['text'] == '무슨 짓입니까!' for b in say_bubbles), '#6 윤 이사 달려와 "무슨 짓입니까!" 말풍선', say_bubbles)
    chk(say_toast is None or not (say_toast['show'] and '무슨 짓입니까' in say_toast['el']), '#5 "무슨 짓입니까!" 가 토스트와 겹치지 않음', say_toast)
    chk(reset_step is not None, '#6 "무슨 짓입니까!" 대사 뒤 자동 리셋(step 0)', reset_step)
    chk(reset_step is not None and 6 <= (reset_step - said_step) <= 10, '#6 리셋 시점 = 말풍선(2.6초)이 끝나는 순간(70~100프레임)', (reset_step - said_step) if reset_step else None)
    lbl2 = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
    chk(lbl2 == '홍동명 카드로 결제하기', '#6 리셋 후 버튼 라벨 [홍동명 카드로 결제하기]', lbl2)
    chk(not any(b['text'] == '무슨 짓입니까!' for b in reset_bubbles), '#6 리셋 시점에 "무슨 짓입니까!" 말풍선이 사라짐(겹침 0)', reset_bubbles)
    # 다시 누르면 홍동명부터
    await pg.evaluate("() => document.getElementById('ctx-album').click()"); await pg.wait_for_timeout(200)
    s3 = await pg.evaluate("() => window.__WT.albumPay.state()")
    chk(s3['step'] == 1 and any(b['who']=='deer' and b['text']=='삐빅- 한도 초과입니다.' for b in s3['bubbles']), '#6 리셋 뒤 다시 누르면 [홍동명 카드]부터 다시 시작', s3['bubbles'])
    # 안전 타이머(폴백) 단독 검증: step2 진입 직후 강제로 짧은 폴백 타이머 → step0 확인
    await pg.evaluate("() => { window.__WT.albumPay.reset(false); }")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__WT.albumPay.click()"); await pg.wait_for_timeout(120)
    await pg.evaluate("() => window.__WT.albumPay.click()"); await pg.wait_for_timeout(60)
    pre = await pg.evaluate("() => window.__WT.albumPay.state()")
    await pg.evaluate("() => window.__WT.albumPay.armReset(500)")
    await pg.wait_for_timeout(900)
    post = await pg.evaluate("() => window.__WT.albumPay.state()")
    print('FALLBACK', pre['step'], '->', post['step'], post.get('resets'), flush=True)
    chk(pre['step'] == 2 and post['step'] == 0, '#6 안전 타이머(리더가 리셋 못 알려도) 0.5초 뒤 홍동명으로 리셋', [pre['step'], post['step']])
    print('ERRORS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
    await ctx.close(); await br.close()

async def part_iphone_duck(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER, mobile=True, ua=IPHONE_UA, extra_init=VOL_LOCK_JS, vp={'width': 390, 'height': 844})
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2600)
    # user gesture (taps) to unlock audio
    await pg.mouse.click(195, 400); await pg.wait_for_timeout(400)
    await pg.mouse.click(195, 420); await pg.wait_for_timeout(400)
    st0 = await pg.evaluate("() => window.__WT.carolDuckState()")
    print('IPHONE_INIT', json.dumps(st0, ensure_ascii=False), flush=True)
    chk(st0['iphoneVolLocked'] is True, '#7 iPhone UA → IS_IPHONE_VOL_LOCKED=true', st0['iphoneVolLocked'])
    chk(st0['gainAttached'] is True, '#7 캐롤 <audio> → MediaElementSource+GainNode 연결됨', {k: st0[k] for k in ('gainAttached','gainCtx','gain','failed','err','sfxCtx')})
    chk(st0['sfxCtx'] == 'running' and st0['gainCtx'] == 'running', '#7 AudioContext.state=running', [st0['sfxCtx'], st0['gainCtx']])
    # far: park in the middle of shelter away from frames
    await pg.evaluate("() => window.__WT.atticSeed(0, -8, 0)"); await pg.wait_for_timeout(2600)
    st_far = await pg.evaluate("() => window.__WT.carolDuckState()")
    print('FAR', json.dumps(st_far, ensure_ascii=False), flush=True)
    chk(st_far['duck']['cur'] > 0.98 and abs(st_far['duck']['target'] - 1) < 0.01, '#7 액자 멀리(중앙) → 덕킹 없음(cur≈1)', st_far['duck'])
    far_gain = st_far['gain']
    # find a frame showing a video right now
    fr = await pg.evaluate("""() => { const W = window.__WT; const frs = W.world.atticGalleryFrames || []; const items = W.atticGalleryItems(); const cur = W.atticGalleryCur();
        return frs.map((f, i) => { const v = f.position.clone(); f.getWorldPosition(v); return { i, t: items[i], src: cur[i], x: +v.x.toFixed(2), z: +v.z.toFixed(2) }; }); }""")
    print('FRAMES', json.dumps(fr), flush=True)
    vid = [f for f in fr if f['t'] == 'v']
    chk(len(vid) >= 1, '#7 지금 영상이 걸린 액자 1개 이상', fr)
    f0 = vid[0]
    if f0['z'] < -20:        # north wall
        sx, sz, yaw = f0['x'], f0['z'] + 1.3, math.pi
    else:                    # east wall
        sx, sz, yaw = f0['x'] - 1.3, f0['z'], math.pi / 2
    print('NEAR_SPOT', f0, sx, sz, round(yaw, 2), flush=True)
    await pg.evaluate("([x,z,y]) => window.__WT.atticSeed(x, z, y)", [sx, sz, yaw]); await pg.wait_for_timeout(600)
    await pg.mouse.click(195, 400)   # gesture → unmute gallery video
    trail = []
    for i in range(46):
        await pg.evaluate("() => window.__WT.debugStep(8, 1/30)")
        await pg.wait_for_timeout(300)
        st = await pg.evaluate("() => window.__WT.carolDuckState()")
        trail.append({'i': i, 'cur': st['duck']['cur'], 'tgt': st['duck']['target'], 'd': st['duck']['dist'], 'why': st['duck']['why'], 'gain': st['gain'], 'cvol': st['carolVol'], 'gbus': st['galleryBus']['gain'] if st['galleryBus'] else None, 'gon': st['gallery']['on'], 'gmuted': st['gallery']['muted'], 'gvol': st['gallery']['vol'], 'gact': st['gallery']['activeGi']})
    print('TRAIL', json.dumps(trail, ensure_ascii=False), flush=True)
    st_near = await pg.evaluate("() => window.__WT.carolDuckState()")
    print('NEAR', json.dumps(st_near, ensure_ascii=False), flush=True)
    chk(st_near['duck']['why'] == 'duck' and st_near['duck']['cur'] <= 0.11, '#7 액자 바로 앞 → 덕킹 배율 <= 0.11 (목표 0.085)', st_near['duck'])
    chk(st_near['gain'] is not None and st_near['gain'] <= 0.055 and st_near['gain'] < far_gain * 0.4, '#7 실제 출력 GainNode.gain 이 멀리 있을 때보다 60% 이상 크게 내려감', [far_gain, st_near['gain']])
    chk(st_near['galleryBus'] is not None and st_near['gallery']['on'] is True, '#7 액자 영상도 실제 GainNode 로 재생(볼륨 잠김 우회)', {'gbus': st_near['galleryBus'], 'gallery': st_near['gallery']})
    np_path = TMP + 'v_duck_near.png'
    await pg.screenshot(path=np_path); print('shot', np_path, flush=True)
    # move away again → duck releases
    await pg.evaluate("() => window.__WT.atticSeed(0, -8, 0)"); await pg.wait_for_timeout(400)
    trail2 = []
    for i in range(10):
        await pg.evaluate("() => window.__WT.debugStep(6, 1/30)")
        await pg.wait_for_timeout(300)
        st = await pg.evaluate("() => window.__WT.carolDuckState()")
        trail2.append({'i': i, 'cur': st['duck']['cur'], 'tgt': st['duck']['target'], 'gain': st['gain'], 'cvol': st['carolVol']})
    print('TRAIL2', json.dumps(trail2), flush=True)
    st_after = await pg.evaluate("() => window.__WT.carolDuckState()")
    chk(st_after['duck']['cur'] > 0.95 and st_after['gain'] is not None and st_after['gain'] > far_gain * 0.85, '#7 멀어지면 덕킹 해제 · gain 원복', [st_after['duck']['cur'], st_after['gain'], far_gain])
    print('IPHONE_ERR', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
    await ctx.close(); await br.close()

async def main():
    serve()
    async with async_playwright() as p:
        await part_desktop(p)
        await part_iphone_duck(p)
    print('FAILS', FAILS, flush=True)

asyncio.run(main())
