"""am38 통합 QA — 한글 관리자 입력 · 태양이 코너/멘트/낮잠/공 동기화 · 창문 4종 · 이불 연장 · 다락방 확장 · 홍동명 웰컴 드링크 · 다락 TV · 채팅 격리 · 눈오리 경기 제거 · 촛불 누적 · WANNA 복원
usage: python3 test/am38/qa_am38.py [mobile|desktop] [local|live] [ver]
"""
import os, sys, json, asyncio, threading, http.server, functools, re
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8450
MODE = sys.argv[1] if len(sys.argv) > 1 else 'mobile'
NET = sys.argv[2] if len(sys.argv) > 2 else 'local'
VER = sys.argv[3] if len(sys.argv) > 3 else '20261227am38'
OUT = f'{ROOT}/test/am38/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if NET == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
LAUNCH_ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
FAILS = []
REQS = []; WRITES = []

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass

def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    FAILS.append((name, ok))
    return ok

def static_checks():
    idx = open(f'{ROOT}/index.html', encoding='utf-8').read()
    mj = open(f'{ROOT}/main.js', encoding='utf-8').read()
    wj = open(f'{ROOT}/world.js', encoding='utf-8').read()
    chk({
        'cache buster am38': f'main.js?v={VER}' in idx and f"world.js?v={VER}" in mj,
        'admin input type text': re.search(r'id="admin-pw-input"[^>]*type="text"', idx) is not None,
        'admin input attrs': all(a in idx.split('id="admin-pw-input"')[1].split('>')[0] for a in ['autocomplete="off"', 'autocorrect="off"', 'autocapitalize="off"', 'spellcheck="false"']),
        'no -webkit-text-security anywhere': 'text-security' not in idx and 'text-security' not in mj,
        'admin modal plain (no spoiler)': all(x in idx for x in ['<h2>관리자 모드</h2>', 'id="admin-pw-ok">확인</button>', 'id="admin-pw-cancel">취소</button>']) and not any(w in idx.split('id="admin-mode-modal"')[1].split('id="admin-pw-input"')[0] for w in ['다락방', '2층', '비밀', '히든', '쉼터', 'ESN']),
        'am37 touch css retained': all(x in idx for x in ['#admin-mode-modal { position:fixed; inset:0; z-index:97;', 'pointer-events:auto !important', '-webkit-user-select:text !important', 'touch-action:manipulation !important', '#admin-panel.on { display:flex; }']),
        'admin v2 default ON': "localStorage.getItem('wc_taeyang_on_v2') !== '0'" in mj and "localStorage.setItem('wc_taeyang_on_v2'" in mj,
        'duck race UI removed (html)': all(x not in idx for x in ['dk-rule-banner', 'mg-tab-dk', 'mg-panel-dk', 'sf-inv-mid']) and '눈오리 대결' not in idx and '눈오리 땅따먹기' not in idx,
        'duck race start disabled (js)': 'startDuckWar({ matchId, mode, teams, names, isHost, isBot = false, arenaNo = 1 }) {\n  /* am38' in mj and "ev.startsWith('dk_')" in mj,
        'attic-down modal html': 'id="attic-down-modal"' in idx and 'id="attic-down-yes">아래로 내려가기</button>' in idx and 'id="attic-down-no">취소</button>' in idx,
        'dance floor & duplicate tables removed': 'extraTableCenters = [[-14.0, -9.5]]' in wj and 'world.danceStagePos = null' in wj and 'mirrorBall = null' in wj,
        'pet lines exact + 25pct': "const TAEYANG_PET_LINES = ['킁킁, 좋은 냄새!', '보들보들… 졸려요', '반가워!', '사랑해', '보고 싶었어!'];" in mj and 'TAEYANG_PET_LINE_RATE = 0.25' in mj,
        'eat lines split': "const TAEYANG_EAT_LINES = { food: ['냠냠 맛있다'], water: ['찹찹'] };" in mj and 'const TAEYANG_FETCH_LINES = [];' in mj,
        'pet ball broadcast + save': "broadcast('pet_ball'" in mj and "kind: 'pet_ball'" in mj and "id: rowId" in mj and "handlePetBallEvent" in mj,
        'chat isolation code': "inAttic: !!state.inAttic" in mj and "const senderInAttic = !!(p.inAttic || (_aPrev && _aPrev.inAttic) || (_aPrev && _aPrev.root && _aPrev.root.position.y > 170));" in mj and "if (senderInAttic !== !!state.inAttic) return;" in mj,
        'hong greet only 2 lines (no 앉으세요)': "HONG_GREET_LINES: ['{n} 님 오셨습니까.', '{n} 님 안녕하세요.']," in mj and '앉으세요' not in mj,
        'attic privacy notice string': '이곳에서의 모든 대화는 외부로 공유되지 않습니다.' in wj,
        'no attic frames': 'world.atticFrames = [];' in wj,
        'attic 52x40x12': 'const AW = 52.0, AD = 40.0, AH = 12.0;' in wj,
        'attic TV shares main material': 'screenMaterial: screenMat' in wj and 'new THREE.PlaneGeometry(M.w, M.h), screenMat' in wj and 'standGroup' in wj,
        'cake candle accumulate (no nickname filter / no date guard)': "kind=eq.${CAKE_CANDLE_KIND}&select=id&limit=${CAKE_FX.max}" in mj and 'nickname=eq.${encodeURIComponent(day)}&select=id' not in mj and '날짜가 바뀐 늦은 응답은 버린다' not in mj,
        'midnight no candle reset': 'if ((CAKE_FX.count || 0) > 0) setCakeCandles(0, { toast: false });' not in mj,
        'wanna restored': "new Audio('./assets/bgm_sc/16_sc_wanna.mp3')" in mj and "if (state._wannaAudio && !state._wannaAudio.paused && !state._wannaAudio.ended) return 'wanna';" in mj,
        'taeyang label white+gray outline': "g.fillStyle = '#ffffff';" in mj and 'rgba(92, 96, 108, 0.86)' in mj and "labelStyle = 'white-gray-outline'" in mj,
        'attic label hidden': "if (taeyang.label) taeyang.label.visible = floor === 'cabin';" in mj,
        'sleep zzz + cushion both floors': 'function taeyangStartSleepWalk' in mj and 'spawnTaeyangZzz' in mj and 'out.cushionPos' in wj,
    }, 'S 정적 — am38 코드/HTML 검증')

async def boot(br, vp, mobile, init_ls=None):
    kw = dict(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs = []; cerrs = []; bad = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url or '/rest/v1/' in r.url or 'github.io' in r.url or 'haneum' in r.url) else None)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u:
            if mt in ('POST', 'PATCH', 'DELETE'):
                REQS.append((mt, u.split('/rest/v1/')[-1][:160], (request.post_data or '')[:200]))
                if mt == 'POST' and 'winter_snow_creations' in u and 'pet_ball' in (request.post_data or ''):
                    WRITES.append(('pet_ball', request.post_data or ''))
                await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
            else:
                REQS.append(('GET', u.split('/rest/v1/')[-1][:220], ''))
                if 'cake_candle' in u:
                    arr = [{'id': f'cc_test{i}'} for i in range(5)]
                    await route.fulfill(status=200, body=json.dumps(arr), headers={'content-type': 'application/json'})
                elif 'pet_ball_' in u:
                    arr = [{'id': 'pet_ball_cabin', 'x': 3.5, 'z': 4.5, 'created_at': '2026-12-27T00:00:00Z'}]
                    await route.fulfill(status=200, body=json.dumps(arr), headers={'content-type': 'application/json'})
                else:
                    await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    if init_ls:
        await pg.add_init_script("try { %s } catch (e) {}" % '; '.join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)})" for k, v in init_ls.items()))
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2600)
    if await pg.is_visible('#gift-notice.on'):
        await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', '승이(테스트)')
        if mobile: await pg.evaluate("() => document.getElementById('intro-start').click()")
        else: await pg.click('#intro-start')
    await pg.wait_for_timeout(2500)
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    await pg.wait_for_timeout(300)
    return ctx, pg, errs, cerrs, bad

async def tap_sel(pg, sel, mobile):
    r = await pg.evaluate("(s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return { x: r.left + r.width/2, y: r.top + r.height/2, w: r.width, h: r.height }; }", sel)
    if not r or r['w'] <= 0: return False
    if mobile: await pg.touchscreen.tap(r['x'], r['y'])
    else: await pg.mouse.click(r['x'], r['y'])
    return True

async def mobile_run(br):
    vp = {'width': 390, 'height': 844}
    ctx, pg, errs, cerrs, bad = await boot(br, vp, True)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2000)

    # ---- am37 회귀: 태양이 기본 ON ----
    st0 = await pg.evaluate("() => ({ en: window.__WT.taeyangEnabled(), ls: localStorage.getItem('wc_taeyang_on_v2'), inputType: document.getElementById('admin-pw-input').type, adminVisible: !!document.querySelector('#admin-mode-modal') })")
    chk({'default ON': st0['en'] is True and st0['ls'] in (None, '1'), 'input type text': st0['inputType'] == 'text'}, 'M1 am37 회귀 — 태양이 기본 ON · 입력칸 type=text')

    # ---- 관리자 모달: 실제 터치 → 한글 입력 → 확인 ----
    await pg.evaluate("() => window.__WT.admModalOpen()")
    await pg.wait_for_timeout(400)
    modal_txt = await pg.evaluate("() => document.getElementById('admin-mode-modal').innerText")
    spoiler = [w for w in ['다락방', '2층', '비밀', '히든', '쉼터', 'ESN'] if w in modal_txt]
    tap_ok = await tap_sel(pg, '#admin-pw-input', True)
    await pg.wait_for_timeout(300)
    focused = await pg.evaluate("() => document.activeElement && document.activeElement.id")
    await pg.keyboard.type('승이짱')
    await pg.wait_for_timeout(200)
    val = await pg.evaluate("() => document.getElementById('admin-pw-input').value")
    await tap_sel(pg, '#admin-pw-ok', True)
    await pg.wait_for_timeout(600)
    adm = await pg.evaluate("() => ({ unlocked: window.__WT.adminUnlocked(), panelOn: !!document.querySelector('#admin-panel.on'), toggleTxt: (document.getElementById('admin-taeyang-toggle')||{}).textContent || '' })")
    chk({'modal focused input': focused == 'admin-pw-input', 'korean value': val == '승이짱', 'unlocked': adm['unlocked'] and adm['panelOn'], 'toggle ON label': 'ON' in adm['toggleTxt']},
        'M2 관리자 모드 — 터치 포커스 · 한글 "승이짱" 입력 · 잠금 해제')
    chk({'spoiler 0': len(spoiler) == 0, 'tap reached': tap_ok}, 'M3 관리자 모달 심플 UI (스포일러 0)')
    # 승이짱 제출은 1층에서 히든 다락방으로 입장시키므로, 1층 검증을 위해 다시 1층으로 내려온다
    await pg.evaluate("() => window.__WT.atticExit()")
    await pg.wait_for_timeout(600)
    back1 = await pg.evaluate("() => ({ inCabin: window.__WT.atticState().inCabin, inAttic: window.__WT.atticState().inAttic, cabinVisible: window.__WT.atticState().cabinVisible, unlocked: window.__WT.adminUnlocked() })")
    chk({'back to 1F cabin': back1['inCabin'] and not back1['inAttic'] and back1['cabinVisible'], 'admin still unlocked': back1['unlocked']}, 'M3b 다락방 입장 확인 후 1층 복귀 (관리자 유지)')

    # ---- 관리자 [태양이 표시] 토글 터치 (OFF → ON) ----
    await tap_sel(pg, '#admin-taeyang-toggle', True); await pg.wait_for_timeout(400)
    off = await pg.evaluate("() => ({ en: window.__WT.taeyangEnabled(), ls: localStorage.getItem('wc_taeyang_on_v2'), txt: document.getElementById('admin-taeyang-toggle').textContent })")
    await tap_sel(pg, '#admin-taeyang-toggle', True); await pg.wait_for_timeout(400)
    on = await pg.evaluate("() => ({ en: window.__WT.taeyangEnabled(), ls: localStorage.getItem('wc_taeyang_on_v2'), txt: document.getElementById('admin-taeyang-toggle').textContent })")
    chk({'toggle OFF': off['en'] is False and off['ls'] == '0' and 'OFF' in off['txt'], 'toggle ON': on['en'] is True and on['ls'] != '0' and 'ON' in on['txt']}, 'M4 [태양이 표시] 토글 터치 (OFF→ON)')
    await pg.evaluate("() => window.__WT.admModalClose()")

    # ---- 1층 오두막 레이아웃/창문/이불 ----
    lay = await pg.evaluate("""() => {
      const W = window.__WT, cfg = W.taeyangConfig(), L = W.cabinLayout();
      const cvs = W.world.cabinWindows.map(cw => cw.sceneTex.image);
      const stats = cvs.map(cv => { const c = cv.getContext('2d'); const d = c.getImageData(0,0,cv.width,cv.height).data; let lum=0, white=0; const n=cv.width*cv.height;
        for (let i=0;i<d.length;i+=4){ const r=d[i],g=d[i+1],b=d[i+2]; lum += 0.2126*r+0.7152*g+0.0722*b; if (r>220&&g>220&&b>220) white++; }
        return { w:cv.width, h:cv.height, meanLum:+(lum/n).toFixed(1), whiteRatio:+(white/n).toFixed(3) }; });
      const small = cvs.map(cv => { const c=cv.getContext('2d'); const d=c.getImageData(0,0,cv.width,cv.height).data; const out=[]; for(let yy=0; yy<8; yy++) for(let xx=0; xx<8; xx++){ const px=Math.floor(xx*cv.width/8+8), py=Math.floor(yy*cv.height/8+8); const idx=(py*cv.width+px)*4; out.push(d[idx],d[idx+1],d[idx+2]); } return out; });
      let minDiff=1e9; for(let i=0;i<small.length;i++) for(let j=i+1;j<small.length;j++){ let s=0; for(let k=0;k<small[i].length;k++) s+=Math.abs(small[i][k]-small[j][k]); minDiff=Math.min(minDiff, s/small[i].length); }
      const qb = L.quiltBBox;
      return { cfg, L, win: { kinds: L.windowKinds, stats, minDiff: +minDiff.toFixed(1), uniqueTex: new Set(cvs).size }, quiltEndZ: qb ? qb.maxZ : null, quiltStartZ: qb ? qb.minZ : null,
        tableDist: L.extraTableCenters, roomChairs: L.roomChairs, frames: L.roomFrames };
    }""")
    L = lay['L']; Wq = lay['win']; cfg = lay['cfg']
    chk({
        'dance stage removed': L['danceStage'] is False and L['mirrorBall'] is False and L['stageGlow'] is False,
        '2 small tables removed (1 left)': len(L['extraTableCenters']) == 1 and L['extraTableCenters'][0] == [-14.0, -9.5],
        'room chairs reduced': lay['roomChairs'] <= 26,
        'doghouse/cushion/lamp present': L['petCorner']['hasDoghouse'] and L['petCorner']['hasCushion'] and L['petCorner']['hasLamp'],
        'bowls + ball count 1': L['petCorner']['foodPos'] is not None and L['petCorner']['waterPos'] is not None and len(L['petBalls']) == 1,
        'corner near old stage area': abs(L['petCorner']['pos']['x'] - 12.9) < 1.0 and abs(L['petCorner']['pos']['z'] + 8.0) < 1.0,
        'pet lines 5 + 25%': cfg['petLines'] == ['킁킁, 좋은 냄새!', '보들보들… 졸려요', '반가워!', '사랑해', '보고 싶었어!'] and cfg['petLineRate'] == 0.25,
        'eat lines split / fetch empty': cfg['eatLines'] == {'food': ['냠냠 맛있다'], 'water': ['찹찹']} and cfg['fetchLines'] == [],
        'room photos frames untouched': lay['frames'] >= 6,
    }, 'M5 1층 리모델링 — 댄스플로어/테이블 제거 · 태양이 코너 · 공 1개 · 멘트 설정')
    chk({
        '4 window kinds': Wq['kinds'] == ['yard', 'concert', 'forest', 'snowman'],
        'no shared RT': L['windowRT'] is False and L['windowRenders'] == 0,
        '4 unique textures': Wq['uniqueTex'] == 4,
        'not washed out (meanLum<=140, whiteRatio<=.12)': all(s['meanLum'] <= 140 and s['whiteRatio'] <= 0.12 for s in Wq['stats']),
        'each scene distinct (minDiff>=12)': Wq['minDiff'] >= 12,
    }, 'M6 창문 4종 — 덜 하얗고 창문마다 다른 겨울밤 풍경')
    chk({'quilt foot reaches mattress end (maxZ>=1.69)': lay['quiltEndZ'] is not None and lay['quiltEndZ'] >= 1.69 and abs((lay['quiltEndZ'] - 1.70)) < 0.02,
         'quilt start unchanged (-0.62)': lay['quiltStartZ'] is not None and abs(lay['quiltStartZ'] + 0.62) < 0.02},
        'M7 침대 이불 — 발끝 매트리스 끝까지 · 시작 위치 그대로')

    # ---- 태양이 이름표 픽셀 + 2층 숨김 (뒤에서) ----
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { try { window.__WT.debugStep(4, 1/60); } catch (e) {} }")
    lab = await pg.evaluate("""() => { const W = window.__WT, sp = W.taeyang.label; if (!sp) return null; const cv = sp.material.map.image; const c = cv.getContext('2d'); const d = c.getImageData(0,0,cv.width,cv.height).data;
      let white=0, gray=0, transparent=0; for (let i=0;i<d.length;i+=4){ const r=d[i],g=d[i+1],b=d[i+2],a=d[i+3]; if (a<20) transparent++; if (a>200 && r>238&&g>238&&b>238) white++; if (a>120 && Math.abs(r-g)<18 && Math.abs(g-b)<22 && r>70 && r<170) gray++; }
      const ts = W.taeyangState();
      return { style: sp.userData.labelStyle, w: cv.width, h: cv.height, white, gray, transparent, visible: sp.visible, hasBg: transparent < 0.3*cv.width*cv.height, rootVis: ts.visible, enabled: W.taeyangEnabled(), floor: ts.floor, inCabin: W.state.inCabin, labelVisState: ts.label }; }""")
    chk({'white text pixels': lab and lab['white'] > 120, 'gray outline pixels': lab and lab['gray'] > 60, 'no background box': lab and lab['transparent'] > lab['w'] * lab['h'] * 0.55, 'label style tag': lab and lab['style'] == 'white-gray-outline', 'visible in cabin': lab and lab['visible'] and lab['labelVisState'] and lab['rootVis'] and lab['enabled'] and lab['inCabin'] and lab['floor'] == 'cabin'},
        'M8 태양이 이름표 — 흰색 글씨 + 은은한 회색 아웃라인 · 바탕 없음')

    # ---- 쓰다듬기 멘트 25% 확률 + 하트 매번 ----
    petstats = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, cfg = W.taeyangConfig(), OY = W.world.roomOriginY;
      W.player.pos.set(2.4, OY+0.04, 9.2); W.player.baseY = OY+0.04; W.player.yaw = Math.PI; W.player.targetYaw = Math.PI;
      W.taeyangPut(2.0, 8.0, 0.4); T.mode='idle'; T.idleAct='stand'; T.pauseT=999; T.sleeping=false; T.task=null; T.petT=-1; T.petCd=0; W.debugStep(2,1/60);
      let bub=0, heartsFail=0, badTxt=[]; const N=80;
      for (let i=0;i<N;i++){ W.petTaeyang(); const bt = W.bubbleTexts().filter(t => t && cfg.petLines.includes(t) === false && (t.includes('!') || t.includes('…')) ); const mine = W.bubbleTexts().filter(t => cfg.petLines.includes(t)); if (mine.length) bub++; if (!(W.taeyangHearts && W.taeyangHearts.length > 0)) heartsFail++; W.debugStep(165, 1/60); }
      return { N, bub, heartsFail, expected: N * 0.25 }; }""")
    chk({'~25% bubbles (range)': 6 <= petstats['bub'] <= 38, 'hearts every touch': petstats['heartsFail'] == 0}, f"M9 쓰다듬기 — 말풍선 {petstats['bub']}/{petstats['N']} (≈25%) · 하트는 매번")

    # ---- 밥그릇/물그릇 멘트 분리 ----
    bowls = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, pc = W.world.petCorners.cabin; const out = {};
      for (const kind of ['water','food']) { W.taeyangPut(pc.pos.x + 0.2, pc.pos.z + 1.6, Math.PI); T.pauseT=999; W.debugStep(3,1/60);
        const before = new Set(W.bubbleTexts()); W.taeyangBowl(kind); let steps=0; while (T.task && steps < 900) { W.debugStep(1,1/60); steps++; }
        const after = W.bubbleTexts().filter(t => !before.has(t)); out[kind] = { steps, task: T.task ? T.task.kind : null, texts: after }; W.debugStep(20,1/60); }
      return out; }""")
    chk({'water 찹찹': any('찹찹' in t for t in bowls['water']['texts']) and not any('챱챱' in t for t in bowls['water']['texts']),
         'food 냠냠 맛있다': any('냠냠 맛있다' in t for t in bowls['food']['texts']) and not any('냠냠냠' in t for t in bowls['food']['texts'])}, 'M10 밥·물그릇 멘트 분리 (물=찹찹 · 밥=냠냠 맛있다)')

    # ---- 공 던지기 → 물어오기 (멘트 없음) + 동기화 이벤트 + 저장 ----
    if True:
        await pg.evaluate("() => { window.__WT._bcLog = []; }")
        fetchres = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
          W.player.pos.set(16.0, OY+0.04, 2.0); W.player.baseY=OY+0.04; W.player.yaw=Math.PI; W.player.targetYaw=Math.PI;
          W.taeyangPut(14.6, -4.6, 0); T.mode='idle'; T.idleAct='stand'; T.pauseT=999; T.sleeping=false; T.task=null; T.ballCd=0; W.debugStep(3,1/60);
          const before = new Set(W.bubbleTexts()); const threw = W.taeyangThrowBall(0);
          const states = new Set(); let steps=0; while (T.task && steps < 3000) { W.debugStep(1,1/60); steps++; const b = W.taeyangBallState(); if (b) states.add(b.state); if (steps === 1) { const b0 = W.taeyangBallState(); if (b0) states.add(b0.state); } }
          const after = W.bubbleTexts().filter(t => !before.has(t));
          const ball = W.taeyangBallState();
          const events = (window.__WT._bcLog || []).filter(e => e.ev === 'pet_ball').map(e => ({ phase: e.p.phase, floor: e.p.floor, hasXYZ: typeof e.p.x === 'number' && typeof e.p.z === 'number', hasVel: typeof e.p.vx === 'number' }));
          return { threw, steps, taskLeft: T.task ? T.task.kind : null, states: [...states], after, ball, events }; }""")
        ph = [e['phase'] for e in fetchres['events']]
        chk({'fetch completed': fetchres['threw'] and fetchres['taskLeft'] is None, 'states fly→carried→rest': 'fly' in fetchres['states'] and 'carried' in fetchres['states'] and fetchres['ball'] and fetchres['ball']['state'] == 'rest',
             'no fetch bubble': not any(('헥헥' in t or '물어왔다' in t or '가져왔어' in t or '던져줘' in t) for t in fetchres['after']),
             'broadcast throw+move+rest': 'throw' in ph and 'move' in ph and 'rest' in ph and all(e['floor'] == 'cabin' and e['hasXYZ'] for e in fetchres['events']),
             'throw carries velocity': any(e['hasVel'] and e['phase'] == 'throw' for e in fetchres['events'])},
            f"M11 공 물어오기 — 모션만(멘트 제거) · pet_ball 방송 {sorted(set(ph))} · 상태 {fetchres['states']}")
        await pg.wait_for_timeout(1400)
        saved = [w for w in WRITES if w[0] == 'pet_ball']
        chk({'pet_ball 1행 저장 POST': len(saved) >= 1 and 'pet_ball_cabin' in saved[-1][1] and '"kind":"pet_ball"' in saved[-1][1]}, 'M12 공 위치 1행 저장 (winter_snow_creations · kind=pet_ball)')

    # ---- 공 원격 동기화 (같은 층) + 입장자 로드 ----
    sync = await pg.evaluate("""async () => { const W = window.__WT; const out = {};
      const log0 = (W._bcLog || []).filter(e => e.ev === 'pet_ball').length;
      W.petBallInject({ floor:'cabin', phase:'throw', by:'remote-x', x:5, y:0.6, z:6, vx:0, vy:1.5, vz:0 });
      const a = W.taeyangBallState(); out.throwState = { state: a.state, remote: a.remote, cx: a.cx, cz: a.cz };
      W.debugStep(180, 1/60); const b = W.taeyangBallState(); out.afterFly = { state: b.state, cx: b.cx, cz: b.cz };
      const log1 = (W._bcLog || []).filter(e => e.ev === 'pet_ball').length; out.noEchoBroadcast = (log1 === log0);
      W.petBallInject({ floor:'cabin', phase:'rest', by:'remote-x', x:8.2, z:9.1 });
      const c = W.taeyangBallState(); out.rest = { state: c.state, remote: c.remote, cx: c.cx, cz: c.cz };
      W.petBallInject({ floor:'cabin', phase:'move', by:'remote-x', x:8.9, y:0.4, z:9.7 });
      const d = W.taeyangBallState(); out.move = { state: d.state, remote: d.remote };
      W.debugStep(30, 1/60); const e = W.taeyangBallState(); out.moveLerp = { cx: e.cx, cz: e.cz };
      W.petBallInject({ floor:'cabin', phase:'rest', by:'remote-x', x:8.2, z:9.1 });
      // 입장자 로드(서버 1행 stub: pet_ball_cabin 3.5, 4.5)
      await W.petBallLoadRemote(); const f = W.taeyangBallState(); out.loaded = { cx: f.cx, cz: f.cz, state: f.state };
      // 다른 층(다락) 이벤트는 1층 공에 섞이지 않는다
      W.petBallInject({ floor:'attic', phase:'rest', by:'remote-x', x:-19.0, z:-14.6 });
      const g = W.taeyangBallState(); out.cabinUnaffected = { cx: g.cx, cz: g.cz };
      return out; }""")
    chk({'remote throw → fly': sync['throwState']['state'] == 'fly' and sync['throwState']['remote'] is True,
         'remote flight settles, no echo': sync['afterFly']['state'] == 'rest' and sync['noEchoBroadcast'] is True,
         'remote rest applies': sync['rest']['state'] == 'rest' and sync['rest']['cx'] == 8.2 and sync['rest']['cz'] == 9.1,
         'remote move lerps': sync['move']['state'] == 'remote' and sync['moveLerp']['cx'] > 8.4,
         'entry load from DB row': sync['loaded']['cx'] == 3.5 and sync['loaded']['cz'] == 4.5,
         'floor-scoped': sync['cabinUnaffected']['cx'] == 3.5},
        'M13 공 실시간 동기화 — throw/move/rest 반영 · 다른 층 격리 · 입장자 로드')

    # ---- 낮잠(zZz) + 깨우기 ----
    sleep = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, pc = W.world.petCorners.cabin, OY = W.world.roomOriginY; const out = {};
      W.taeyangPut(pc.cushionPos.x, pc.cushionPos.z, 0.3); T.pauseT=999; T.task=null; T.sleeping=false; W.debugStep(2,1/60);
      out.started = W.taeyangStartSleepWalk(true); W.debugStep(70, 1/60);
      const s1 = W.taeyangState(); out.sleeping = s1.sleeping; out.idleAct = s1.idleAct; out.zzz = s1.zzz; out.cushionDist = s1.cushion ? s1.cushion.dist : null;
      W.player.pos.set(pc.cushionPos.x + 1.4, OY+0.04, pc.cushionPos.z + 1.4); W.player.baseY = OY+0.04; W.taeyang.petCd = 0;
      W.petTaeyang(); const s2 = W.taeyangState(); out.wokeByPet = !s2.sleeping; out.petTask = s2.task;
      W.debugStep(60,1/60); W.taeyangPut(pc.cushionPos.x, pc.cushionPos.z, 0.3); T.task=null; T.petT=-1; T.pauseT=999; W.taeyangStartSleepWalk(true); W.debugStep(30,1/60);
      const s3 = W.taeyangState(); out.sleepAgain = s3.sleeping; W.taeyangThrowBall(0); const s4 = W.taeyangState(); out.wokeByBall = !s4.sleeping; out.taskAfterBall = s4.task ? s4.task.kind : null;
      return out; }""")
    chk({'sleeps on cushion': sleep['started'] and sleep['sleeping'] is True and sleep['idleAct'] == 'sleep' and sleep['cushionDist'] is not None and sleep['cushionDist'] < 0.05,
         'zZz particles spawn': sleep['zzz'] > 0, 'pet wakes': sleep['wokeByPet'] is True, 'ball throw wakes': sleep['sleepAgain'] is True and sleep['wokeByBall'] is True and sleep['taskAfterBall'] == 'fetch'},
        f"M14 태양이 쿠션 낮잠 — 동글동글 눕기 · zZz {sleep['zzz']}개 · 쓰다듬기/공 던지면 깨움")

    # ---- 1층 카메라 벽 관통 클램프 ----
    cc = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY; const out = [];
      const cases = [[24.0,16.0,0.785,15],[ -24.0,16.0,-0.785,15],[24.0,-16.0,2.356,15],[-24.0,-16.0,-2.356,15],[0,17.5,0,15],[22.5,2.0,1.45,14],[-19.0,-16.0,-0.4,16]];
      for (const [x,z,yaw,dist] of cases) { W.state.roomPose=null; W.player.pos.set(x, OY+0.04, z); W.player.baseY=OY+0.04; W.view.yaw=yaw; W.view.pitch=0.28; W.view.dist=dist; W.view.target.set(x, OY+1.15, z); W.debugStep(6,1/60); W.snapCamera();
        const c = W.camera.position; out.push({ x:+c.x.toFixed(2), y:+c.y.toFixed(2), z:+c.z.toFixed(2), inside: c.x>=-25.11 && c.x<=25.11 && c.z>=-19.11 && c.z<=19.11 && c.y>=OY+0.99 && c.y<=OY+11.01 }); }
      return out; }""")
    chk({'all corner cams inside 1F walls': all(c['inside'] for c in cc)}, 'M15 1층 카메라 클램프 — 구석/소파에서도 벽 안쪽(0.9m) 유지')

    # ---- WANNA (춤 버튼) ----
    wanna = await pg.evaluate("""async () => { const W = window.__WT; const r = W.dance(); await new Promise(r2 => setTimeout(r2, 900));
      const s1 = W.wannaState(); const w1 = s1.winner; await new Promise(r2 => setTimeout(r2, 700)); const s2 = W.wannaState(); const w2 = s2.winner;
      const active = W.danceState.t >= 0; W.stopDance(); await new Promise(r2 => setTimeout(r2, 250)); const s3 = W.wannaState();
      return { r, s1, w1, s2, w2, active, s3, afterDanceT: W.danceState.t }; }""")
    chk({'dance started': wanna['r'] is True and wanna['active'] is True,
         'WANNA audio exists & playing': wanna['s1']['exists'] and '16_sc_wanna.mp3' in wanna['s1']['src'] and wanna['s1']['paused'] is False and wanna['s1']['muted'] is False,
         'audio guard winner wanna': wanna['w1'] == 'wanna' and wanna['w2'] == 'wanna' and wanna['s2']['paused'] is False,
         'stopDance pauses WANNA': wanna['s3']['paused'] is True and wanna['afterDanceT'] < 0},
        f"M16 춤 버튼 WANNA 복원 — {wanna['s1']['src'].split('/')[-1]} · winner={wanna['w1']} · t={wanna['s1']['currentTime']}s")

    # ---- 눈오리 경기 UI 제거 + 일반 눈오리 유지 ----
    dk = await pg.evaluate("""() => ({ rule: !!document.getElementById('dk-rule-banner'), tab: !!document.getElementById('mg-tab-dk'), panel: !!document.getElementById('mg-panel-dk'), invMid: !!document.getElementById('sf-inv-mid'),
      sfSub: (document.getElementById('sf-sub')||{}).textContent || '', duckFns: typeof window.__WT.spawnSnowDuck === 'function' && typeof window.__WT.tapSnowDuckGround === 'function', dkActive: !!(window.__WT.sfState && window.__WT.sfState().dkActive), arenaHidden: !!(window.__WT.world && window.__WT.world.duckArenaHidden), sign: window.__WT.world.duckSignGroup })""")
    chk({'race UI gone': not dk['rule'] and not dk['tab'] and not dk['panel'] and not dk['invMid'] and '눈오리' not in dk['sfSub'],
         'normal ducks intact': dk['duckFns'] and dk['dkActive'] is False and dk['arenaHidden'] is True and dk['sign'] is None},
        'M17 눈오리 경기 UI 완전 제거 · 일반 눈오리 기능 유지')

    # ---- 케이크 촛불 누적 ----
    cake_uris = [u for m, u, _ in REQS if m == 'GET' and 'cake_candle' in u]
    cake = await pg.evaluate("async () => { const W = window.__WT; const before = W.cakeState(); await W.loadCakeCandlesRemote(); const after = W.cakeState(); return { before, after }; }")
    chk({'server count 5 (query has no nickname, limit=72)': cake_uris and all('nickname=' not in u for u in cake_uris) and all(f'limit={72}' in u for u in cake_uris),
         'candles accumulate from all rows': cake['after']['count'] == 5 and cake['after']['serverCount'] == 5 and cake['after']['lit'] is True and cake['after']['serverLoaded'] is True},
        f"M18 케이크 촛불 누적 — count {cake['after']['count']}/72 · 쿼리 {cake_uris[:1]}")

    # ---- 소감: 콘솔/오류/HTTP ----
    chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerrs) == 0, 'HTTP 4xx/5xx 0': len(bad) == 0}, f'M19 모바일 — 콘솔/오류/HTTP 0건 (errs={errs[:1]} cerrs={cerrs[:1]} bad={bad[:2]})')
    await ctx.close()

async def desktop_run(br):
    vp = {'width': 1280, 'height': 800}
    ctx, pg, errs, cerrs, bad = await boot(br, vp, False)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2200)

    # TV 켜기 (메인 전광판) → 다락방 TV 가 같은 소재/영상을 공유하는지
    tv1 = await pg.evaluate("""async () => { const W = window.__WT; W.tvSelect(0); await new Promise(r => setTimeout(r, 1500)); const s = W.tvState(); return { idx: s.idx, elPaused: s.elPaused, muted: s.muted, ready: s.ready, textureReady: s.textureReady }; }""")

    # ---- 5연속 침대 탭 → 관리자 모드 → 승이짱 → 2층 다락방 ----
    await pg.evaluate("() => { const W = window.__WT; for (let i=0;i<5;i++) W.atticBedTap(); }")
    await pg.wait_for_timeout(400)
    amodal = await pg.evaluate("() => ({ open: !!document.getElementById('admin-mode-modal').classList.contains('on') || getComputedStyle(document.getElementById('admin-mode-modal')).display !== 'none', type: document.getElementById('admin-pw-input').type })")
    await pg.fill('#admin-pw-input', '승이짱')
    await pg.click('#admin-pw-ok')
    await pg.wait_for_timeout(1400)
    adm = await pg.evaluate("() => ({ unlocked: window.__WT.adminUnlocked(), inAttic: window.__WT.atticState().inAttic, inCabin: window.__WT.atticState().inCabin, roomVisible: window.__WT.atticState().roomVisible })")
    chk({'bed 5tap opens admin': amodal['open'] and amodal['type'] == 'text', 'unlock enters attic': adm['unlocked'] and adm['inAttic'] and adm['inCabin'] and adm['roomVisible']}, 'D1 1층 침대 5연속 탭 → 관리자 모드 → 승이짱 → 다락방 입장')

    # ---- 다락방 구조 (확장·액자 제거·해먹 2·의자·TV 스탠드·안내판·사다리) ----
    at = await pg.evaluate("""() => { const W = window.__WT, A = W.atticState(), t = W.taeyangState();
      return { A, t, tvEq: W.world.atticTv ? { sameMat: W.world.atticTv.mesh.material === W.world.tiktokBoard.screenMaterial, sameTex: W.world.atticTv.mesh.material.map === W.world.tiktokBoard.screenTex, sharesFlag: W.world.atticTv.sharesMainMaterial, standFlag: W.world.atticTv.stand, centerZ: W.world.atticTv.center.z, wallZ: -W.world.atticSize.d/2, standGroup: !!W.world.atticTv.standGroup } : null,
        mainTvSame: !!(W.world.tiktokBoard && W.world.tiktokBoard.screenMaterial && W.world.tiktokBoard.screenTex), mainTvNow: W.tvState(), tvTries: W.atticTvPlayTries() }; }""")
    A = at['A']; ta = at['t']; tveq = at['tvEq']
    chk({'expanded 52x40x12 (same as 1F)': A['size'] == {'w': 52, 'd': 40, 'h': 12},
         'no partition colliders (open space)': not any(c.get('x0') is not None and c['x1'] - c['x0'] > 8 for c in (await pg.evaluate("() => window.__WT.atticColliders()"))) and A['colliders'] <= 15,
         'attic frames removed': A['frames'] == 0 and A['hasAtticFrames'] is False,
         'hammocks x2 on walls': len(A['hammocks']) == 2 and all(h['lieAboveSurface'] >= 0.25 and h['lieAboveSurface'] <= 0.4 for h in A['hammocks']) and abs(abs(A['hammocks'][0]['pos']['x']) - 25.06) < 0.2 and abs(abs(A['hammocks'][1]['pos']['x']) - 25.06) < 0.2,
         'desk chair rotated 0 (faces desk)': A['deskChair'] and A['deskChair']['rotY'] == 0,
         '6 chat chairs': len(A['chairs']) == 6,
         'ladder short & corner': A['ladderPos']['x'] == 22.5 and A['ladderPos']['z'] > 18.0,
         'privacy notice text': A['noticeText'] == '이곳에서의 모든 대화는 외부로 공유되지 않습니다.',
         'TV freestanding stand': tveq and tveq['standFlag'] and tveq['standGroup'] and (tveq['centerZ'] - tveq['wallZ']) > 2.5,
         'TV shares main material': tveq and tveq['sameMat'] and tveq['sharesFlag'] and (tveq and tveq['sameTex'] or at['mainTvNow']['idx'] is not None),
         'TV main idx set': at['mainTvNow']['idx'] is not None,
         'TV muted in attic': at['mainTvNow']['muted'] is True,
         'TV kept playing in attic (or play attempted muted)': (at['mainTvNow']['elPaused'] is False) or at['tvTries'] > 0,
         'attic label hidden / cushion exists': ta['label'] is False and ta['labelVisible'] is False and ta['floor'] == 'attic' and ta['cushion'] is not None and A['petCorner']['cushion'] is not None,
         'attic ball 1': len(await pg.evaluate("() => window.__WT.world.petBalls.attic")) == 1,
        }, 'D2 다락방 확장 구조 — 52×40×12 · 액자 0 · 해먹 2 · 의자 6 · TV 스탠드(소재 공유) · 안내판 · 사다리')

    # ---- 홍동명 대표님 웰컴 드링크 연출 ----
    wel = await pg.evaluate("""() => { const W = window.__WT; const log = []; const seen = new Set(); let fOpenMax = 0, fTargets = new Set(), bubblesSeen = new Set();
      const snap = () => { const A = W.atticState(); seen.add(A.hong.state); if (A.fridge) { fOpenMax = Math.max(fOpenMax, A.fridge.open); fTargets.add(A.fridge.target); } (A.hong.bubbles || []).forEach(b => bubblesSeen.add(b)); };
      snap(); for (let i = 0; i < 3000; i++) { W.debugStep(1, 1/60); if (i % 15 === 0) snap(); if (i > 200 && W.atticState().hong.state === 'idle') break; }
      snap();
      return { seen: [...seen], fOpenMax: +fOpenMax.toFixed(2), fTargets: [...fTargets], bubbles: [...bubblesSeen], greetCount: W.atticState().hong.greetCount, hongPos: { x: W.atticState().hong.x, z: W.atticState().hong.z } }; }""")
    nick = '승이(테스트)'
    chk({'welcome order toFridge→fridgeOpen→takeDrink→toPlayer→greetTalk→return→idle': all(s in wel['seen'] for s in ['toFridge', 'fridgeOpen', 'takeDrink', 'toPlayer', 'greetTalk', 'return', 'idle']),
         'fridge door opened & closed': wel['fOpenMax'] > 0.6 and 1 in wel['fTargets'] and 0 in wel['fTargets'],
         'two greets only': f'{nick} 님 오셨습니까.' in wel['bubbles'] and f'{nick} 님 안녕하세요.' in wel['bubbles'] and not any('앉으세요' in b for b in wel['bubbles']),
         'returned home': abs(wel['hongPos']['x'] - (-8.2)) < 0.4 and abs(wel['hongPos']['z'] - 7.0) < 0.4},
        f"D3 홍동명 웰컴 드링크 — {wel['seen']} · fridge {wel['fTargets']} max {wel['fOpenMax']} · {wel['bubbles']}")

    # ---- 대표님 인사 버튼 (2종 중 하나만) ----
    gr = await pg.evaluate("""() => { const W = window.__WT, nick = W.getNick(); const before = new Set(W.bubbleTexts()); const ok = W.hongGreet(); const seen = new Set(); let steps = 0;
      while (steps < 900) { W.debugStep(1, 1/60); steps++; (W.atticState().hong.bubbles || []).forEach(b => seen.add(b)); if (W.atticState().hong.state === 'greetTalk' && seen.size) { for (let k=0;k<60;k++) { W.debugStep(1,1/60); (W.atticState().hong.bubbles || []).forEach(b => seen.add(b)); } break; } }
      return { ok, seen: [...seen], greetCount: W.atticState().hong.greetCount, state: W.atticState().hong.state, lines: ['오셨습니까.', '안녕하세요.'] }; }""")
    chk({'greet walked & spoke one line': gr['ok'] and len(gr['seen']) >= 1 and all((b == f'{nick} 님 오셨습니까.' or b == f'{nick} 님 안녕하세요.') for b in gr['seen']),
         'only 2 lines (no long text)': not any('앉으세요' in b for b in gr['seen'])}, f"D4 대표님 인사 버튼 — {gr['seen']}")

    # ---- 홍동명 눈덩이 피격 ----
    sb = await pg.evaluate("""() => { const W = window.__WT, A = W.atticState(), OY = W.world.atticOriginY; const before = new Set(W.bubbleTexts());
      // 인사 후 idle 복귀
      W.debugStep(260,1/60); const hx = W.atticState().hong.x, hz = W.atticState().hong.z;
      W.spawnRemoteSnowball({ x: hx, y: OY + 1.1, z: hz, vx: 0, vy: 0, vz: 0 }); W.debugStep(2, 1/60);
      const a2 = W.atticState(); const nb = W.bubbleTexts().filter(t => !before.has(t));
      return { reactT: a2.hong.reactT, bubbles: nb.filter(t => t === '아야!' || t === '아이고!'), any: nb }; }""")
    chk({'hong reacts & says 아야!/아이고!': sb['reactT'] > 0 and len(sb['bubbles']) >= 1}, f"D5 홍동명 눈덩이 피격 — reactT {sb['reactT']} · {sb['bubbles']}")

    # ---- 다락방 채팅 격리 ----
    chat = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.atticOriginY; const out = {};
      const n0 = W.chatLogState().n; const b0 = W.bubbleTexts().length;
      // 1) 다락방에 있는데 1층(비다락) 채팅 → 무시
      W.relayInject('chat', { id: 'other2', nick: '테스트밤비', msg: '일층누출테스트', inAttic: false }); const n1 = W.chatLogState().n; const bt1 = W.bubbleTexts();
      out.floorLeakBlocked = (n1 === n0) && !bt1.some(t => t.includes('일층누출테스트'));
      // 2) 같은 다락방 사람(pos attic) 채팅 → 보임 + 로그
      W.relayInject('pos', { id: 'other3', nick: '옆집밤비', x: 2, y: OY + 0.04, z: 8, yaw: 0, inCabin: true, attic: true });
      W.relayInject('chat', { id: 'other3', nick: '옆집밤비', msg: '다락인사', inAttic: true });
      out.sameFloorShown = W.bubbleTexts().some(t => t.includes('다락인사')); out.sameFloorLogged = W.chatLogState().n === n1 + 1;
      out.logItems = W.chatLogState().items;
      // 3) 1층으로 내려가면 다락방 사람 채팅이 안 보여야
      W.atticExit(); const n2 = W.chatLogState().n; const bt2 = W.bubbleTexts();
      W.relayInject('chat', { id: 'other3', nick: '옆집밤비', msg: '다락또왔음', inAttic: true }); const n3 = W.chatLogState().n;
      out.crossFloorHidden = (n3 === n2) && !W.bubbleTexts().some(t => t.includes('다락또왔음'));
      out.afterExit = { inAttic: W.atticState().inAttic, inCabin: W.atticState().inCabin, cabinVisible: W.atticState().cabinVisible };
      return out; }""")
    chk({'attic chat from 1F blocked': chat['floorLeakBlocked'], 'same-floor attic chat shown+logged': chat['sameFloorShown'] and chat['sameFloorLogged'], 'attic chat hidden after exit': chat['crossFloorHidden'], 'exit to 1F ok': chat['afterExit']['inAttic'] is False and chat['afterExit']['inCabin'] and chat['afterExit']['cabinVisible']},
        f"D6 다락방 채팅 완전 격리 — {chat['logItems'][-1:]}")
    # 다시 다락방으로 (입장할 때마다 웰컴 드링크 무조건)
    ent2 = await pg.evaluate("() => { const W = window.__WT; const ok = W.atticEnter(); const s = W.atticState(); return { ok, state: s.hong.state, greetCount: s.hong.greetCount, inAttic: s.inAttic }; }")
    chk({'re-enter starts welcome every time': ent2['ok'] and ent2['inAttic'] and ent2['state'] == 'toFridge' and ent2['greetCount'] >= 2}, f"D7 다락방 재입장 — 웰컴 드링크 매번 시작 ({ent2['state']}, greetCount {ent2['greetCount']})")

    # ---- 사다리 확인 모달 (취소/아래로 내려가기) ----
    await pg.evaluate("() => { const W = window.__WT; W.atticDownOpen(); }")
    await pg.wait_for_timeout(300)
    m1 = await pg.evaluate("() => ({ open: window.__WT.atticDownModalOpen(), txt: document.getElementById('attic-down-modal').innerText })")
    await pg.click('#attic-down-no'); await pg.wait_for_timeout(250)
    m2 = await pg.evaluate("() => ({ open: window.__WT.atticDownModalOpen(), inAttic: window.__WT.atticState().inAttic })")
    await pg.evaluate("() => { window.__WT.atticDownOpen(); }"); await pg.wait_for_timeout(200)
    await pg.click('#attic-down-yes'); await pg.wait_for_timeout(600)
    m3 = await pg.evaluate("() => ({ open: window.__WT.atticDownModalOpen(), inAttic: window.__WT.atticState().inAttic, inCabin: window.__WT.atticState().inCabin, x: +window.__WT.player.pos.x.toFixed(1), z: +window.__WT.player.pos.z.toFixed(1) })")
    chk({'modal opens with buttons': m1['open'] and '아래로 내려가기' in m1['txt'] and '취소' in m1['txt'], 'cancel keeps attic': not m2['open'] and m2['inAttic'], 'confirm exits to 1F': not m3['open'] and not m3['inAttic'] and m3['inCabin'] and abs(m3['x'] + 20.6) < 1 and abs(m3['z'] + 1.0) < 1},
        'D8 사다리 탭 → 아래로 내려가기 확인 모달 (취소/즉시 이동)')

    # ---- 해먹 2개 눕기 · 의자 앉기 ----
    await pg.evaluate("() => { window.__WT.atticEnter(); }")
    await pg.wait_for_timeout(500)
    pose = await pg.evaluate("""() => { const W = window.__WT, A0 = W.atticState(), out = { hammocks: [], chairs: [] };
      for (let i = 0; i < 2; i++) { W.atticPoseToggle('hammock', i); W.debugStep(8, 1/60); const s = W.atticState(); const h = s.hammocks[i];
        out.hammocks.push({ pose: s.roomPose, py: +W.player.pos.y.toFixed(2), lieY: h.liePos.y, surfaceY: +(s.originY + h.surfaceY).toFixed(2), above: +(W.player.pos.y - (s.originY + h.surfaceY)).toFixed(2) });
        W.atticPoseToggle(); W.debugStep(3, 1/60); }
      W.atticPoseToggle('chair', -1); W.debugStep(6, 1/60); let s = W.atticState(); out.chairs.push({ which: 'desk', pose: s.roomPose, py: +W.player.pos.y.toFixed(2), yaw: +W.player.yaw.toFixed(2), rotY: s.deskChair.rotY }); W.atticPoseToggle(); W.debugStep(3, 1/60);
      for (const i of [0, 3]) { W.atticPoseToggle('chair', i); W.debugStep(6, 1/60); s = W.atticState(); out.chairs.push({ which: 'chat' + i, pose: s.roomPose, py: +W.player.pos.y.toFixed(2), yaw: +W.player.yaw.toFixed(2), seatX: s.chairs[i].x, seatZ: s.chairs[i].z, px: +W.player.pos.x.toFixed(2), pz: +W.player.pos.z.toFixed(2) }); W.atticPoseToggle(); W.debugStep(3, 1/60); }
      return out; }""")
    hk = pose['hammocks']; ck_ = pose['chairs']
    chk({'hammock 0 lies above cloth surface (>=0.28)': hk[0]['pose'] == 'hammock' and hk[0]['above'] >= 0.28 and abs(hk[0]['py'] - hk[0]['lieY']) < 0.05,
         'hammock 1 lies above cloth surface': hk[1]['pose'] == 'hammock' and hk[1]['above'] >= 0.28 and abs(hk[1]['py'] - hk[1]['lieY']) < 0.05,
         'desk chair sit (rot 0, yaw pi)': ck_[0]['pose'] == 'chair' and ck_[0]['rotY'] == 0 and abs(ck_[0]['yaw'] - 3.14159) < 0.02 and abs(ck_[0]['py'] - 220.56) < 0.05,
         'chat chairs sit at seats': all(c['pose'] == 'chair' and abs(c['px'] - c['seatX']) < 0.05 and abs(c['pz'] - c['seatZ']) < 0.05 and abs(c['py'] - 220.56) < 0.05 for c in ck_[1:])},
        f"D9 해먹 눕기(천 윗표면 위) · 의자 7개 앉기 — {[(h['above'], h['lieY']) for h in hk]}")

    # ---- 다락방 카메라 클램프 ----
    ac = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.atticOriginY; const out = [];
      const cases = [[23.5,15.5,0.785,16],[-23.5,15.5,-0.785,16],[23.5,-15.5,2.356,16],[-23.5,-15.5,-2.356,16],[0,17.5,0,16],[22.0,-3.0,1.45,15],[-21.0,3.0,-1.45,15]];
      for (const [x,z,yaw,dist] of cases) { W.state.roomPose=null; W.player.pos.set(x, OY+0.04, z); W.player.baseY=OY+0.04; W.view.yaw=yaw; W.view.pitch=0.3; W.view.dist=dist; W.view.target.set(x, OY+1.15, z); W.debugStep(6,1/60); W.snapCamera();
        const c = W.camera.position; out.push({ x:+c.x.toFixed(2), y:+c.y.toFixed(2), z:+c.z.toFixed(2), inside: c.x>=-25.11 && c.x<=25.11 && c.z>=-19.11 && c.z<=19.11 && c.y>=OY+0.89 && c.y<=OY+11.01 }); }
      return out; }""")
    chk({'all corner cams inside attic walls': all(c['inside'] for c in ac)}, 'D10 다락방 카메라 클램프 — 벽 경계 0.9m 안쪽')

    # ---- 다락방 태양이 이름표 숨김 & 1층 복귀 시 표시 ----
    lbl = await pg.evaluate("() => { const W = window.__WT; const a = W.taeyangState(); W.atticExit(); W.debugStep(5,1/60); const b = W.taeyangState(); return { atticLabel: a.label, cabinLabel: b.label, floorAfter: b.floor }; }")
    chk({'hidden in attic': lbl['atticLabel'] is False, 'shown back in cabin': lbl['cabinLabel'] is True and lbl['floorAfter'] == 'cabin'}, 'D11 태양이 이름표 — 다락방에서는 숨김 · 1층에서는 표시')

    chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerrs) == 0, 'HTTP 4xx/5xx 0': len(bad) == 0}, f'D12 데스크톱 — 콘솔/오류/HTTP 0건 (errs={errs[:1]} cerrs={cerrs[:1]} bad={bad[:2]})')
    await ctx.close()

async def main():
    threading.Thread(target=serve, daemon=True).start()
    static_checks()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=LAUNCH_ARGS)
        if MODE == 'mobile': await mobile_run(br)
        else: await desktop_run(br)
        await br.close()
    fails = [n for n, ok in FAILS if not ok]
    print('SUMMARY', json.dumps({'mode': MODE, 'total': len(FAILS), 'failed': len(fails), 'fail_names': fails}, ensure_ascii=False), flush=True)
    sys.exit(1 if fails else 0)

asyncio.run(main())
