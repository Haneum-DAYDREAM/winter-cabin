"""am16 QA (single) — ① 오두막 한음이 액자 29장(heb 5장) ② 꼬리잡기 10초 대기 카운트다운 ③ 자동 난이도(실시간 고무줄 + 판별 배율)
④ 🏆 대회장 👑 꼬리잡기 탭 + 기록 저장/렌더 ⑤ 촛불 끄기 버튼·동작 제거(촛불 꽂기·케이크 먹기·촛불 표시 유지)
usage: python3 test/am16/qa_am16.py [local|live] [ver]
"""
import os, sys, json, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8316
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261224am16'
OUT = f'{ROOT}/test/am16/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
CFG = [{"nickname":"concert_2026","species":"on"},{"nickname":"birthday_2026","species":"on"},{"nickname":"edit_public_2026","species":"on"},{"nickname":"popcorn_2026","species":"off"},{"nickname":"group_dance_2026","species":"off"},{"nickname":"anon_ball_2026","species":"off"}]
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
SAMPLE_REC = {"roundId":"ttsample1","dur":60,"botFill":True,"count":5,
  "scores":[{"nick":"루돌프","sec":22.4,"isBot":True},{"nick":"QA점검용","sec":15.2,"isBot":False},{"nick":"눈송이","sec":11.8,"isBot":True},{"nick":"핫초코","sec":6.3,"isBot":True},{"nick":"종소리","sec":4.3,"isBot":True}],
  "winner":"루돌프","winnerSec":22.4,"createdAt":"2026-12-24T13:10:00.000Z"}
SAMPLE_ROW = {"id":"tt_sample_1","kind":"tt_match","nickname":"루돌프","species":json.dumps(SAMPLE_REC, ensure_ascii=False),"owner_id":"sample_owner","created_at":SAMPLE_REC["createdAt"]}

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h) as httpd: httpd.serve_forever()
    except OSError: pass

async def shot(pg, path):
    for _ in range(3):
        try: await pg.screenshot(path=path, timeout=45000); return True
        except Exception as e: print('shot retry', path, str(e)[:50]); await pg.wait_for_timeout(500)
    return False

def chk(d, name):
    ok = all(d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False))
    return ok

async def main():
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    res = {}; fails = []
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required'])
        ctx = await br.new_context(viewport={'width':1280,'height':800}); pg = await ctx.new_page()
        errs, cerr, writes, http_bad, tt_writes, cwrites = [], [], [], [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: cerr.append(m.text) if m.type == 'error' else None)
        pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:120]}') if r.status >= 400 else None)
        async def _route(route, request):
            u = request.url
            if request.method in ('POST','DELETE','PATCH'):
                writes.append(request.method + ' ' + u.split('/rest/v1/')[-1][:60])
                try:
                    bd = json.loads(request.post_data or '{}')
                    if isinstance(bd, dict):
                        if bd.get('kind') == 'tt_match': tt_writes.append(bd)
                        if bd.get('kind') == 'cake_candle': cwrites.append(bd)
                except Exception: pass
                await route.fulfill(status=201, body='', headers={'content-type':'application/json'})
            elif 'kind=eq.tt_match' in u:
                await route.fulfill(status=200, body=json.dumps([SAMPLE_ROW], ensure_ascii=False), headers={'content-type':'application/json'})
            elif 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type':'application/json'})
            elif '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'})
            else: await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.goto(URL, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', 'QA점검용'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
        for _ in range(45):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.world.skate && window.__WT.cabinPhotos)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        if await pg.is_visible('#xmas-hour-banner'): await pg.evaluate("() => window.__wcXmas && window.__wcXmas.end && window.__wcXmas.end('timer')"); await pg.wait_for_timeout(600)
        await pg.evaluate("() => { localStorage.removeItem('wc_tt_skill_mul_v1'); localStorage.removeItem('wc_tt_records_v1'); localStorage.removeItem('wc_my_candles_v1'); }")
        await pg.wait_for_timeout(300)

        # ================= ① 오두막 액자 29장 =================
        photos = await pg.evaluate("() => window.__WT.cabinPhotos()")
        res['photoN'] = len(photos); res['photoTail'] = photos[-5:]
        chk({'count29': len(photos) == 29,
             'tail_srcs': [p['src'] for p in photos[-5:]] == [f'./assets/fancon_frames/heb_0{i}.jpg' for i in range(1, 6)],
             'tail_titles': all(('옴니버스' in p['title']) if i < 3 else ('늠깅' in p['title']) for i, p in enumerate(photos[-5:])),
             'first24_intact': photos[0]['src'].endswith('kkikki_01.jpg') and photos[23]['src'].endswith('muen_03.jpg')}, 'photos list')
        imgs = await pg.evaluate("""async () => { const out=[]; for (const n of ['01','02','03','04','05']) {
          const r = await fetch('./assets/fancon_frames/heb_'+n+'.jpg?v=20261224am16'); const b = await r.blob();
          const d = await new Promise(res=>{ const i=new Image(); i.onload=()=>res({w:i.naturalWidth,h:i.naturalHeight}); i.onerror=()=>res(null); i.src=URL.createObjectURL(b); });
          out.push({n, status:r.status, size:b.size, w:d&&d.w, h:d&&d.h, a:d?+(d.w/d.h).toFixed(4):null}); } return out; }""")
        res['hebImgs'] = imgs; print('HEB_IMGS', json.dumps(imgs))
        orig = {'01':0.6639,'02':0.6583,'03':0.6562,'04':0.6664,'05':0.7393}
        chk({'http200': all(i['status'] == 200 for i in imgs),
             'aspect_match': all(abs(i['a'] - orig[i['n']]) < 0.003 for i in imgs),
             'h1200': all(i['h'] == 1200 for i in imgs),
             'size_ok': all(60000 < i['size'] < 400000 for i in imgs)}, 'heb images')
        await pg.evaluate("() => { const W=window.__WT; if (W.world.roomOriginY) window.__enterCabinForGame(); }")
        await pg.wait_for_timeout(1800)
        res['inCabin'] = await pg.evaluate("() => !!window.__WT.state.inCabin")
        await pg.evaluate("() => window.__WT.cabinPhotoOpen(24)")
        try: await pg.wait_for_function("() => document.getElementById('pm-img') && document.getElementById('pm-img').naturalWidth > 0", timeout=15000)
        except Exception as e: print('photo wait', str(e)[:60])
        await pg.wait_for_timeout(300)
        res['modal'] = await pg.evaluate("""() => ({ disp: getComputedStyle(document.getElementById('photo-modal')).display, count: (document.getElementById('pm-count')||{}).textContent,
          title: (document.getElementById('pm-title')||{}).textContent, src: (document.getElementById('pm-img')||{}).src,
          nw: (document.getElementById('pm-img')||{}).naturalWidth, nh: (document.getElementById('pm-img')||{}).naturalHeight })""")
        print('PHOTO_MODAL', json.dumps(res['modal'], ensure_ascii=False))
        chk({'modal_open': res['modal']['disp'] == 'flex', 'count_25_29': res['modal']['count'] == '25 / 29',
             'title_heb1': '헤브 옴니버스 #1' in (res['modal']['title'] or ''), 'src_heb01': 'heb_01.jpg' in (res['modal']['src'] or ''),
             'img_loaded': res['modal']['nw'] == 797 and res['modal']['nh'] == 1200}, 'photo modal')
        await shot(pg, f'{DL}/am16_cabin_heb_frames.png')
        await pg.evaluate("() => { document.getElementById('pm-close').click(); if (window.__WT.state.inCabin) window.__exitCabinForGame(); }")
        await pg.wait_for_timeout(1200)

        # ================= ⑤ 촛불 끄기 제거 · 촛불 꽂기 · 케이크 먹기 =================
        await pg.evaluate("() => { const W=window.__WT; const c=W.world.birthdayCakePos; W.teleport(c.x + 3.0, c.z + 3.0); }")
        await pg.wait_for_timeout(1500)
        res['cakeZone'] = await pg.evaluate("""() => { const W=window.__WT; const c=W.world.birthdayCakePos;
          const ctx = document.getElementById('ctx-cake'); const lbl = ctx ? ctx.querySelector('.lbl') : null;
          const visBtns = [...document.querySelectorAll('button')].filter(b => b.offsetParent && b.getClientRects().length).map(b => b.textContent.replace(/\\s+/g,' ').trim());
          return { cakePos: c && { x:+c.x.toFixed(1), z:+c.z.toFixed(1) }, ctxShow: !!(ctx && ctx.classList.contains('show')), ctxLabel: lbl ? lbl.textContent : null,
            eatShow: !!document.getElementById('cake-eat-btn').classList.contains('show'), blowBtns: visBtns.filter(t => /촛불.*끄기|끄기.*촛불/.test(t)),
            ctxCakeText: ctx ? ctx.textContent : null, bdayApplied: !!(window.__WT && document.getElementById('ctx-cake')), count: window.__party.CAKE_FX ? window.__party.CAKE_FX.count : null }; }""")
        print('CAKE_ZONE', json.dumps(res['cakeZone'], ensure_ascii=False))
        chk({'ctx_show': res['cakeZone']['ctxShow'], 'label_꽂기': '촛불 꽂기' in (res['cakeZone']['ctxLabel'] or ''),
             'no_끄기_btn': len(res['cakeZone']['blowBtns']) == 0, 'eat_show': res['cakeZone']['eatShow']}, 'cake zone buttons')
        await pg.evaluate("() => document.getElementById('ctx-cake').click()")
        await pg.wait_for_timeout(700)
        res['candle1'] = await pg.evaluate("() => ({ st: window.__party.cakeState(), label: document.querySelector('#ctx-cake .lbl').textContent, toast: document.getElementById('toast').textContent, candleCount: window.__WT.world.cakeFx ? window.__WT.world.cakeFx.candleCount : null, lit: window.__WT.world.cakeFx ? !!window.__WT.world.cakeFx.lit : null })")
        print('CANDLE1', json.dumps(res['candle1'], ensure_ascii=False))
        chk({'count1': res['candle1']['st']['count'] == 1 and res['candle1']['candleCount'] == 1 and res['candle1']['lit'] is True,
             'label_1_72': res['candle1']['label'] == '🕯️ 촛불 꽂기 (1/72)', 'toast_꽂': '촛불을 꽂았어요' in (res['candle1']['toast'] or ''),
             'post_candle': len(cwrites) == 1 and cwrites[0].get('kind') == 'cake_candle'}, 'candle light')
        await shot(pg, f'{DL}/am16_candle_ctx.png')
        # 가득 찬 상태에서도 '촛불 끄기' 없음 · 눌러도 꺼지지 않음
        res['candleFull'] = await pg.evaluate("""() => { const W=window.__WT; window.__party.setCakeCandles(71, {toast:false});
          const before = document.querySelector('#ctx-cake .lbl').textContent;
          document.getElementById('ctx-cake').click();
          const after = document.querySelector('#ctx-cake .lbl').textContent;
          window.__party.setCakeCandles(72, {toast:false});
          const full = document.querySelector('#ctx-cake .lbl').textContent;
          document.getElementById('ctx-cake').click();
          return { before, after, full, afterFull: document.querySelector('#ctx-cake .lbl').textContent, st: window.__party.cakeState(), toasts: document.getElementById('toast').textContent }; }""")
        print('CANDLE_FULL', json.dumps(res['candleFull'], ensure_ascii=False))
        chk({'no_끄기_label_71': '끄기' not in res['candleFull']['before'] and '72/72' in res['candleFull']['after'],
             'label_full_72': res['candleFull']['full'] == '🕯️ 촛불 꽂기 (72/72)',
             'click_full_no_off': res['candleFull']['st']['count'] == 72 and '끄기' not in res['candleFull']['afterFull']}, 'candle full no-off')
        # 케이크 먹기
        res['cakeEat'] = await pg.evaluate("""() => { document.getElementById('cake-eat-btn').click(); return { st: window.__WT.cakeEatState(), toast: document.getElementById('toast').textContent }; }""")
        print('CAKE_EAT', json.dumps(res['cakeEat'], ensure_ascii=False))
        chk({'eating': (res['cakeEat']['st'].get('t', 0) if isinstance(res['cakeEat']['st'], dict) else 0) > 0 or '크리스마스 케이크를 냠냠' in (res['cakeEat']['toast'] or ''),
             'toast_eat': '크리스마스 케이크를 냠냠' in (res['cakeEat']['toast'] or '')}, 'cake eat')
        # 꽂힌 촛불 표시 유지 확인(72개)
        res['candlesKept'] = await pg.evaluate("() => ({ st: window.__party.cakeState(), lit: window.__WT.world.cakeFx.lit, c: window.__WT.world.cakeFx.candleCount })")
        chk({'candles_kept': res['candlesKept']['st']['count'] == 72 and res['candlesKept']['lit'] is True and res['candlesKept']['c'] > 0}, 'candles display kept')
        await pg.evaluate("() => window.__party.setCakeCandles(0, {toast:false})")
        await pg.evaluate("() => window.__WT.teleport(0, 2)")
        await pg.wait_for_timeout(1200)

        # ================= ② 10초 카운트다운 =================
        await pg.evaluate("() => document.getElementById('tt-open-btn').click()")
        await pg.wait_for_timeout(700)
        res['rules'] = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { rulesOn: s.dom.rulesOn, skillVal: s.dom.skillVal, skillMul: s.skillMul, startDisabled: s.dom.startDisabled, active: s.active }; }")
        print('RULES', json.dumps(res['rules'], ensure_ascii=False))
        chk({'rules_open': res['rules']['rulesOn'], 'skill_100': res['rules']['skillVal'] == '100%' and res['rules']['skillMul'] == 1.0}, 'rules card')
        # 취소 테스트
        await pg.evaluate("() => document.getElementById('tt-start').click()")
        await pg.wait_for_timeout(300)
        res['cdCancel0'] = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { cdOn: s.dom.cdOn, cdNum: s.dom.cdNum, cdMsg: s.dom.cdMsg, cdNames: s.dom.cdNames, cdGo: s.dom.cdGoDisplay, cancel: s.dom.cdCancel, active: s.active, rulesOn: s.dom.rulesOn, cd: s.cd }; }")
        print('CD0', json.dumps(res['cdCancel0'], ensure_ascii=False))
        chk({'cd_on': res['cdCancel0']['cdOn'], 'cd10': res['cdCancel0']['cdNum'] == '10',
             'msg': res['cdCancel0']['cdMsg'] == '⏳ 친구 기다리는 중… 10초', 'go_visible': res['cdCancel0']['cdGo'] == '',
             'cancel_취소': res['cdCancel0']['cancel'] == '취소', 'not_active_yet': res['cdCancel0']['active'] is False,
             'names_live': '참가자 1명' in (res['cdCancel0']['cdNames'] or '') and '나머지 4자리 AI 봇' in (res['cdCancel0']['cdNames'] or '')}, 'countdown shows')
        await shot(pg, f'{DL}/am16_tail_tag_countdown.png')
        # 스크린샷 동안 카운트다운이 끝났을 수 있음 — 정리하고 틱·취소를 다시 측정
        res['afterShot'] = await pg.evaluate("() => { const W=window.__WT; const s=W.tailTagState(); const was={active:s.active,cdOn:s.dom.cdOn,ended:s.ended}; if (s.active) W.tailTagExit(); return was; }")
        print('AFTER_SHOT', json.dumps(res['afterShot'], ensure_ascii=False))
        await pg.wait_for_timeout(400)
        if not await pg.evaluate("() => window.__WT.tailTagState().dom.rulesOn"):
            await pg.evaluate("() => window.__WT.teleport(0, 2)")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => window.__WT.tailTagOpen()")
            await pg.wait_for_timeout(400)
        await pg.evaluate("() => document.getElementById('tt-start').click()")
        cd1s = {'cdOn': False, 'num': None, 'msg': '', 'remainSec': None}
        for _ in range(30):
            await pg.wait_for_timeout(200)
            cd1s = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { num: s.dom.cdNum, msg: s.dom.cdMsg, remainSec: s.cd ? s.cd.remainSec : null, cdOn: s.dom.cdOn }; }")
            if cd1s['cdOn'] and cd1s['num'] != '10': break
        print('CD_TICK', json.dumps(cd1s, ensure_ascii=False))
        chk({'ticking': cd1s['cdOn'] and cd1s['num'] in ('9', '8') and cd1s['msg'] == f"⏳ 친구 기다리는 중… {cd1s['num']}초"}, 'countdown ticks')
        # 취소
        await pg.evaluate("() => document.getElementById('tt-cd-cancel').click()")
        await pg.wait_for_timeout(300)
        res['cdCancelled'] = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { cdOn: s.dom.cdOn, cd: s.cd, active: s.active, rulesOn: s.dom.rulesOn, toast: document.getElementById('toast').textContent }; }")
        print('CD_CANCEL', json.dumps(res['cdCancelled'], ensure_ascii=False))
        chk({'cancelled': res['cdCancelled']['cdOn'] is False and res['cdCancelled']['cd'] is None and res['cdCancelled']['active'] is False and res['cdCancelled']['rulesOn'] is True}, 'countdown cancel')
        # 다시 시작 → [지금 바로 시작!]
        await pg.evaluate("() => document.getElementById('tt-start').click()")
        await pg.wait_for_timeout(350)
        await pg.evaluate("() => document.getElementById('tt-cd-go').click()")
        await pg.wait_for_timeout(500)
        res['goNow'] = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { active: s.active, isHost: s.isHost, cdOn: s.dom.cdOn, cd: s.cd, hudOn: s.dom.hudOn, n: s.players.length, bots: s.players.filter(p=>p.isBot).length, rulesOn: s.dom.rulesOn, t: s.t }; }")
        print('GO_NOW', json.dumps(res['goNow'], ensure_ascii=False))
        chk({'started_now': res['goNow']['active'] and res['goNow']['isHost'] and res['goNow']['cdOn'] is False and res['goNow']['cd'] is None,
             'five': res['goNow']['n'] == 5 and res['goNow']['bots'] == 4, 'hud': res['goNow']['hudOn']}, 'go now immediate')
        res['goNowToast'] = await pg.evaluate("() => document.getElementById('toast').textContent")
        print('GO_NOW_TOAST', res['goNowToast'])

        # ================= ③ 실시간 고무줄 배율 실측 =================
        res['rubber'] = await pg.evaluate("""() => { const W=window.__WT, T=W.tailTag; const st=()=>W.tailTagState();
          T.t = 20; T.ended=false; T.graceUntil = T.t + 99;
          const bots = T.players.filter(p=>p.isBot);
          T.holderId = T.me.id; T.graceUntil = T.t + 99;
          W.tailTagDebugPut('me', -3, -44.5);
          bots.forEach((b,i)=>W.tailTagDebugPut(b.id, -10 + i*4, -52));
          T.me.hold = 12; bots.forEach((b,i)=>{ b.hold = i===0 ? 2 : 1; b.curSpeed=0; b.dashUntil=0; b.dashReadyAt=1e9; });
          for (let i=0;i<24;i++) W.tailTagStep(0.05);
          const ahead = { rubber: st().rubberMul, auto: st().autoMul, skill: st().skillMul, speeds: bots.map(b=>+b.curSpeed.toFixed(2)), base: bots.map(b=>b.ai.speed),
            expected: bots.map((b,i)=> +(b.ai.speed*0.5+b.ai.speed*0.5*1.14).toFixed(2)) };
          // 중간(-2초) → 선형(보유 차이 -2 → 1 + (-2)*0.02 = 0.96)
          T.holderId = bots[0].id; T.graceUntil = T.t + 99;
          T.me.hold = 0; bots.forEach((b,i)=>{ b.hold = 2; b.curSpeed=0; b.dashUntil=0; b.dashReadyAt=1e9; });
          W.tailTagStep(0.01);
          const mid = { rubber: st().rubberMul };
          // 뒤처짐
          T.holderId = bots[0].id; T.graceUntil = T.t + 99;
          W.tailTagDebugPut(bots[0].id, 0, -44.5); W.tailTagDebugPut('me', -16, -44.5);
          bots.forEach((b,i)=>W.tailTagDebugPut(b.id, i===0? 0 : (-12+i*3), -52));
          T.me.hold = 1; bots[0].hold = 10; bots[1].hold = 3; bots[2].hold = 3; bots[3].hold = 3;
          bots.forEach(b=>{ b.curSpeed=0; b.dashUntil=0; b.dashReadyAt=1e9; });
          for (let i=0;i<24;i++) W.tailTagStep(0.05);
          const behind = { rubber: st().rubberMul, auto: st().autoMul, chase: +bots[1].curSpeed.toFixed(2), chaseBase: bots[1].ai.speed,
            holder: +bots[0].curSpeed.toFixed(2), holderBase: bots[0].ai.speed };
          return { ahead, mid, behind }; }""")
        print('RUBBER', json.dumps(res['rubber'], ensure_ascii=False))
        ra, rb = res['rubber']['ahead'], res['rubber']['behind']
        chk({'ahead_rubber_1_14': ra['rubber'] == 1.14 and ra['auto'] == 1.14,
             'ahead_speed_up': all(abs(s - b*1.14) < 0.25 for s, b in zip(ra['speeds'], ra['base'])),
             'mid_linear': abs(res['rubber']['mid']['rubber'] - 0.96) < 0.01,
             'behind_rubber_0_84': rb['rubber'] == 0.84 and rb['auto'] == 0.84,
             'behind_chase_slow': abs(rb['chase'] - rb['chaseBase']*0.84) < 0.25,
             'behind_holder_slow': abs(rb['holder'] - rb['holderBase']*0.92*0.84) < 0.25}, 'rubber band')
        await pg.wait_for_timeout(200)

        # ---- 1판 종료: 1위 → +0.05, 기록 저장 1회 ----
        res['fin1'] = await pg.evaluate("""() => { const W=window.__WT, T=W.tailTag; T.players.forEach((p,i)=>{ p.hold = p.isMe ? 25.5 : (20 - i*4); });
          T.t = T.dur - 0.01; W.tailTagStep(0.06);
          const s = W.tailTagState(); const recs = JSON.parse(localStorage.getItem('wc_tt_records_v1') || '[]');
          return { ended: s.ended, resultOn: s.dom.resultOn, skillMul: s.skillMul, chg: s.lastSkillChange, recordSaved: s.recordSaved, lsSkill: localStorage.getItem('wc_tt_skill_mul_v1'),
            skillVal: document.getElementById('tt-skill-val').textContent, recs, roundId: s.roundId, rows: s.dom.resultRows, sub: document.getElementById('tt-result-sub').textContent }; }""")
        print('FIN1', json.dumps({k: v for k, v in res['fin1'].items() if k != 'recs'}, ensure_ascii=False))
        await pg.wait_for_timeout(600)
        r1 = res['fin1']['recs'][0] if res['fin1']['recs'] else {}
        chk({'ended': res['fin1']['ended'] and res['fin1']['resultOn'], 'rank1_plus': res['fin1']['skillMul'] == 1.05 and res['fin1']['lsSkill'] == '1.05' and res['fin1']['skillVal'] == '105%',
             'chg': res['fin1']['chg'] == {'rank': 1, 'before': 1.0, 'after': 1.05},
             'rec1': len(res['fin1']['recs']) == 1 and r1.get('winner') == 'QA점검용' and r1.get('winnerSec') == 25.5 and r1.get('count') == 5 and len(r1.get('scores', [])) == 5
               and [x['isBot'] for x in r1.get('scores', [])].count(True) == 4 and r1.get('roundId') == res['fin1']['roundId'] and r1.get('dur') == 60 and r1.get('botFill') is True,
             'post1': len(tt_writes) == 1}, 'finish rank1 + record')
        if tt_writes:
            w0 = tt_writes[0]; sp = json.loads(w0.get('species', '{}'))
            res['postRow'] = {k: (v if k != 'species' else sp) for k, v in w0.items()}
            chk({'post_kind': w0.get('kind') == 'tt_match', 'post_nick': w0.get('nickname') == 'QA점검용', 'post_owner': bool(w0.get('owner_id')),
                 'post_cols': w0.get('x') == 0 and w0.get('z') == 0 and w0.get('rot') == 0 and w0.get('scarf') == 0 and str(w0.get('id', '')).startswith('tt_'),
                 'post_species_json': sp.get('winner') == 'QA점검용' and sp.get('winnerSec') == 25.5 and len(sp.get('scores', [])) == 5 and sp.get('roundId') == res['fin1']['roundId']}, 'tt_match POST row')
        # 중복 방지
        res['dup'] = await pg.evaluate("() => { const W=window.__WT; W.tailTagEnd(); return { recs: JSON.parse(localStorage.getItem('wc_tt_records_v1') || '[]').length, ended: W.tailTagState().ended }; }")
        await pg.wait_for_timeout(300)
        chk({'no_dup': res['dup']['recs'] == 1 and len(tt_writes) == 1}, 'no duplicate record')

        # ---- 다시하기 → 바로 새 판(기존 동작 유지) ----
        await pg.evaluate("() => document.getElementById('tt-again').click()")
        await pg.wait_for_timeout(450)
        res['again'] = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { active: s.active, ended: s.ended, isHost: s.isHost, n: s.players.length, bots: s.players.filter(p=>p.isBot).length, skillMul: s.skillMul, t: s.t, resultOn: s.dom.resultOn, cdOn: s.dom.cdOn }; }")
        print('AGAIN', json.dumps(res['again'], ensure_ascii=False))
        chk({'again_immediate': res['again']['active'] and not res['again']['ended'] and res['again']['isHost'] and res['again']['n'] == 5 and res['again']['skillMul'] == 1.05 and res['again']['cdOn'] is False}, 'again restarts')

        # ---- 2판 종료: 5위 → -0.05 ----
        res['fin2'] = await pg.evaluate("""() => { const W=window.__WT, T=W.tailTag; const bots = T.players.filter(p=>p.isBot);
          T.me.hold = 0.4; bots.forEach((b,i)=>{ b.hold = 15 - i*2; });
          T.t = T.dur - 0.01; W.tailTagStep(0.06);
          const s = W.tailTagState(); const recs = JSON.parse(localStorage.getItem('wc_tt_records_v1') || '[]');
          return { ended: s.ended, skillMul: s.skillMul, chg: s.lastSkillChange, lsSkill: localStorage.getItem('wc_tt_skill_mul_v1'), skillVal: document.getElementById('tt-skill-val').textContent, recs, rows: s.dom.resultRows }; }""")
        print('FIN2', json.dumps({k: v for k, v in res['fin2'].items() if k != 'recs'}, ensure_ascii=False))
        await pg.wait_for_timeout(600)
        chk({'rank5_minus': res['fin2']['skillMul'] == 1.0 and res['fin2']['lsSkill'] == '1' and res['fin2']['skillVal'] == '100%' and res['fin2']['chg'] == {'rank': 5, 'before': 1.05, 'after': 1.0},
             'rec2': len(res['fin2']['recs']) == 2 and res['fin2']['recs'][0]['winner'] == '눈송이' and abs(res['fin2']['recs'][0]['winnerSec'] - 15.0) <= 0.1,
             'post2': len(tt_writes) == 2}, 'finish rank5 -0.05 + record2')

        # ---- 자동 0초 출발: 룰 카드 [시작하기] → 카운트다운 → startedAt을 9.3초 앞으로 → 자동 tag_start ----
        await pg.evaluate("() => { window.__WT.tailTagExit(); }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => { window.__WT.teleport(0, 2); }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { window.__WT.tailTagOpen(); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => document.getElementById('tt-start').click()")
        await pg.wait_for_timeout(350)
        res['cdAuto'] = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { cdOn: s.dom.cdOn, num: s.dom.cdNum, active: s.active }; }")
        await pg.evaluate("() => { const T=window.__WT.tailTag; T.cd.startedAt -= 9300; }")
        await pg.wait_for_timeout(1600)
        res['autoStart'] = await pg.evaluate("() => { const s=window.__WT.tailTagState(); return { active: s.active, isHost: s.isHost, cdOn: s.dom.cdOn, cd: s.cd, n: s.players.length, hudOn: s.dom.hudOn, t: s.t, toast: document.getElementById('toast').textContent }; }")
        print('AUTO_START', json.dumps(res['autoStart'], ensure_ascii=False))
        chk({'auto_countdown_shown': res['cdAuto']['cdOn'] and res['cdAuto']['num'] == '10' and res['cdAuto']['active'] is False,
             'auto_started': res['autoStart']['active'] and res['autoStart']['isHost'] and res['autoStart']['cdOn'] is False and res['autoStart']['n'] == 5}, 'auto start at 0s')
        res['fin3'] = await pg.evaluate("""() => { const W=window.__WT, T=W.tailTag; T.me.hold = 26.0; T.players.filter(p=>p.isBot).forEach((b,i)=>{ b.hold = 9 - i; }); T.t = T.dur - 0.01; W.tailTagStep(0.06);
          const s = W.tailTagState(); return { ended: s.ended, skillMul: s.skillMul, recs: JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]').length, recsArr: JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]') }; }""")
        print('FIN3', json.dumps({k: v for k, v in res['fin3'].items() if k != 'recsArr'}, ensure_ascii=False))
        await pg.wait_for_timeout(600)
        chk({'auto_round_recorded': res['fin3']['ended'] and res['fin3']['recs'] == 3 and res['fin3']['skillMul'] == 1.05 and len(tt_writes) == 3}, 'auto-started round result + record3')

        # ---- 4위도 -0.05 · 2~3위 유지 · 클램프 ----
        async def play_round(rank, pre_ls=None, measure=False):
            if pre_ls is not None: await pg.evaluate(f"() => localStorage.setItem('wc_tt_skill_mul_v1', '{pre_ls}')")
            await pg.evaluate("() => { window.__WT.tailTagExit(); }")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => { window.__WT.tailTagOpen(); }")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.getElementById('tt-start').click()")
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => document.getElementById('tt-cd-go').click()")
            await pg.wait_for_timeout(400)
            js = """(rank) => { const W=window.__WT, T=W.tailTag;
              let pre = null;
              if (rank === 1) {
                T.t = 20; T.ended = false; T.graceUntil = T.t + 99; T.holderId = T.me.id;
                T.players.forEach((p) => { p.hold = p.isMe ? 30 : 1; });
                for (let i = 0; i < 24; i++) W.tailTagStep(0.05);
                pre = { skill: W.tailTagState().skillMul, rubber: W.tailTagState().rubberMul, auto: W.tailTagState().autoMul };
              }
              const hs = [30, 22, 16, 9, 3];
              const others = hs.filter((_, k) => k !== rank - 1);
              let bi = 0;
              T.players.forEach((p) => { p.hold = p.isMe ? hs[rank - 1] : others[bi++]; });
              T.t = T.dur - 0.01; W.tailTagStep(0.06);
              const s = W.tailTagState(); return { rank: rank, ended: s.ended, skillMul: s.skillMul, chg: s.lastSkillChange, ls: localStorage.getItem('wc_tt_skill_mul_v1'), pre, rows: s.dom.resultRows, recs: JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]').length }; }"""
            out = await pg.evaluate(js, rank)
            await pg.wait_for_timeout(300)
            return out
        res['r4'] = await play_round(4); print('R4', json.dumps(res['r4'], ensure_ascii=False))
        res['r3'] = await play_round(3); print('R3', json.dumps(res['r3'], ensure_ascii=False))
        res['rMax'] = await play_round(1, '1.20', True); print('RMAX', json.dumps(res['rMax'], ensure_ascii=False))
        res['rMin'] = await play_round(5, '0.75'); print('RMIN', json.dumps(res['rMin'], ensure_ascii=False))
        chk({'rank4_minus': res['r4']['skillMul'] == 1.0 and res['r4']['ls'] == '1' and res['r4']['chg'] == {'rank': 4, 'before': 1.05, 'after': 1.0},
             'rank3_same': res['r3']['skillMul'] == 1.0 and res['r3']['ls'] == '1' and res['r3']['chg'] == {'rank': 3, 'before': 1.0, 'after': 1.0},
             'clamp_max_1_20': res['rMax']['skillMul'] == 1.20 and res['rMax']['ls'] in ('1.2', '1.20'),
             'composite_clamp_1_28': res['rMax']['pre'] and res['rMax']['pre']['skill'] == 1.2 and res['rMax']['pre']['rubber'] == 1.14 and res['rMax']['pre']['auto'] == 1.28,
             'clamp_min_0_75': res['rMin']['skillMul'] == 0.75 and res['rMin']['ls'] == '0.75'}, 'skill round adjust + clamps')
        await pg.evaluate("() => localStorage.setItem('wc_tt_skill_mul_v1', '1')")
        # 라운드 7판(처음 3판 + 4판) → 기록 7건
        res['recCountAfter'] = await pg.evaluate("() => JSON.parse(localStorage.getItem('wc_tt_records_v1') || '[]').length")
        chk({'records7': res['recCountAfter'] == 7 and len(tt_writes) == 7}, 'records accumulate')

        # ================= 비방장(tag_countdown 수신 · 자동 합류 · 기록 저장 안 함) =================
        await pg.evaluate("() => { window.__WT.tailTagExit(); }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => { window.__WT.teleport(0, 2); }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => { window.__WT.tailTagOpen(); }")
        await pg.wait_for_timeout(400)
        res['peer'] = await pg.evaluate("""() => { const W=window.__WT, myId = W.tailTag.me ? W.tailTag.me.id : null;
          const startedAt = Date.now();
          W.tailTagRemote('tag_countdown', { hostId: 'peer_host', hostNick: '방장테스트', startedAt, sec: 10, botFill: true });
          const s = W.tailTagState();
          const a = { cdOn: s.dom.cdOn, num: s.dom.cdNum, msg: s.dom.cdMsg, names: s.dom.cdNames, go: s.dom.cdGoDisplay, cancel: s.dom.cdCancel, active: s.active, hostId: s.cd && s.cd.hostId, myId };
          W.tailTagRemote('tag_start', { roundId: 'ttpeer1', seed: 12345, hostId: 'peer_host', holderId: myId, startedAt: Date.now(), dur: 60, botFill: 1,
            participants: [{ id: myId, n: 'QA점검용' }, { id: 'peer_host', n: '방장테스트' }, { id: 'bot0', n: '눈송이', b: 1 }] });
          const s2 = W.tailTagState();
          return { a, b: { active: s2.active, isHost: s2.isHost, cdOn: s2.dom.cdOn, cd: s2.cd, n: s2.players.length, hostId: s2.hostId, roundId: s2.roundId, hudOn: s2.dom.hudOn } }; }""")
        print('PEER', json.dumps(res['peer'], ensure_ascii=False))
        chk({'peer_sees_cd': res['peer']['a']['cdOn'] and res['peer']['a']['num'] == '10' and res['peer']['a']['go'] == 'none' and res['peer']['a']['cancel'] == '나가기',
             'peer_cd_msg': res['peer']['a']['msg'] == '⏳ 친구 기다리는 중… 10초' and '방장테스트' in (res['peer']['a']['names'] or ''),
             'peer_joins': res['peer']['b']['active'] and res['peer']['b']['isHost'] is False and res['peer']['b']['cdOn'] is False and res['peer']['b']['n'] == 3,
             'peer_hostId': res['peer']['b']['hostId'] == 'peer_host' and res['peer']['b']['roundId'] == 'ttpeer1'}, 'non-host countdown + join')
        res['peerFin'] = await pg.evaluate("""() => { const W=window.__WT, T=W.tailTag; T.players.forEach((p,i)=>{ p.hold = p.isMe ? 22 : (p.isBot ? 8 : 3); }); T.t = T.dur - 0.01; W.tailTagStep(0.06);
          const s = W.tailTagState(); return { ended: s.ended, isHost: s.isHost, recordSaved: s.recordSaved, recs: JSON.parse(localStorage.getItem('wc_tt_records_v1')||'[]').length, skillMul: s.skillMul }; }""")
        print('PEER_FIN', json.dumps(res['peerFin'], ensure_ascii=False))
        chk({'peer_no_save': res['peerFin']['ended'] and res['peerFin']['recordSaved'] is False and res['peerFin']['recs'] == 7 and len(tt_writes) == 7,
             'peer_skill_updated': res['peerFin']['skillMul'] == 1.05}, 'non-host does not save record')
        await pg.evaluate("() => localStorage.setItem('wc_tt_skill_mul_v1', '1')")
        await pg.evaluate("() => { window.__WT.tailTagExit(); }")
        await pg.wait_for_timeout(300)

        # ================= ④ 대회장 👑 꼬리잡기 탭 =================
        await pg.evaluate("() => { window.__WT.openSfSheet(); }")
        await pg.wait_for_timeout(600)
        res['sheetTabs'] = await pg.evaluate("""() => ({ open: document.getElementById('sf-sheet').classList.contains('open'), tabs: [...document.querySelectorAll('#sf-sheet .list-tabs .list-tab')].map(b => b.textContent.trim()), sub: document.getElementById('sf-sub').textContent })""")
        print('SHEET', json.dumps(res['sheetTabs'], ensure_ascii=False))
        chk({'tabs': res['sheetTabs']['tabs'] == ['❄️ 1:1 눈싸움', '🐥 눈오리 대결', '👑 꼬리잡기'], 'sub': '꼬리잡기' in res['sheetTabs']['sub']}, 'trophy tabs')
        await pg.evaluate("() => document.getElementById('mg-tab-tt').click()")
        await pg.wait_for_timeout(800)
        res['ttTab'] = await pg.evaluate("""() => ({ on: document.getElementById('mg-tab-tt').classList.contains('on'), sfOn: document.getElementById('mg-tab-sf').classList.contains('on'), dkOn: document.getElementById('mg-tab-dk').classList.contains('on'),
          disp: [ 'mg-panel-sf','mg-panel-dk','mg-panel-tt' ].map(id => getComputedStyle(document.getElementById(id)).display),
          move: (document.getElementById('tt-move-btn')||{}).textContent, cards: [...document.querySelectorAll('#tt-board-body .sf-rec')].length,
          texts: [...document.querySelectorAll('#tt-board-body .sf-rec')].map(e => e.textContent.replace(/\\s+/g,' ').trim()),
          recs: window.__WT.tailTagRecords().length, first: window.__WT.tailTagRecords()[0] })""")
        print('TT_TAB', json.dumps({k: v for k, v in res['ttTab'].items() if k != 'first'}, ensure_ascii=False))
        print('TT_FIRST', json.dumps(res['ttTab']['first'], ensure_ascii=False))
        ct = res['ttTab']['texts'][0] if res['ttTab']['texts'] else ''
        chk({'exclusive': res['ttTab']['on'] and not res['ttTab']['sfOn'] and not res['ttTab']['dkOn'] and res['ttTab']['disp'] == ['none', 'none', 'flex'],
             'move_btn': '꼬리잡기 바로가기' in (res['ttTab']['move'] or ''),
             'cards8': res['ttTab']['cards'] == 8 and res['ttTab']['recs'] == 8,
             'sample_shown': any('루돌프' in t and '22.4s' in t and '참가 5명' in t and '봇 4' in t and '🥇 루돌프 22.4s' in t for t in res['ttTab']['texts']),
             'latest_first': res['ttTab']['first'] and res['ttTab']['first']['winner'] == '눈송이' and '👑 눈송이' in ct and '30.0s' in ct and '참가 5명 · 사람 1 · 봇 4' in ct}, 'tt tab board')
        await shot(pg, f'{DL}/am16_trophy_tail_tag.png')
        # 탭 전환 배타
        res['tabSwitch'] = await pg.evaluate("""() => { const r = {}; const d = () => [ 'mg-panel-sf','mg-panel-dk','mg-panel-tt' ].map(id => getComputedStyle(document.getElementById(id)).display);
          document.getElementById('mg-tab-sf').click(); r.sf = { on: document.getElementById('mg-tab-sf').classList.contains('on'), d: d() };
          document.getElementById('mg-tab-dk').click(); r.dk = { on: document.getElementById('mg-tab-dk').classList.contains('on'), d: d() };
          document.getElementById('mg-tab-tt').click(); r.tt = { on: document.getElementById('mg-tab-tt').classList.contains('on'), d: d() }; return r; }""")
        print('TAB_SWITCH', json.dumps(res['tabSwitch'], ensure_ascii=False))
        chk({'sf_switch': res['tabSwitch']['sf']['d'] == ['flex', 'none', 'none'] and res['tabSwitch']['sf']['on'],
             'dk_switch': res['tabSwitch']['dk']['d'] == ['none', 'flex', 'none'] and res['tabSwitch']['dk']['on'],
             'tt_switch': res['tabSwitch']['tt']['d'] == ['none', 'none', 'flex'] and res['tabSwitch']['tt']['on']}, 'tab exclusive switching')
        # 바로가기
        await pg.evaluate("() => document.getElementById('tt-move-btn').click()")
        await pg.wait_for_timeout(500)
        res['move'] = await pg.evaluate("() => ({ open: document.getElementById('sf-sheet').classList.contains('open'), x: +window.__WT.player.pos.x.toFixed(2), z: +window.__WT.player.pos.z.toFixed(2), toast: document.getElementById('toast').textContent })")
        print('MOVE', json.dumps(res['move'], ensure_ascii=False))
        chk({'sheet_closed': res['move']['open'] is False, 'at_rink_south': abs(res['move']['x'] - (-3)) < 0.5 and abs(res['move']['z'] - (-44.5 + 12.8 + 2.6)) < 0.8 and '꼬리잡기 경기장' in (res['move']['toast'] or '')}, 'move shortcut')

        res['errs'] = errs; res['cerr'] = cerr; res['writes'] = writes; res['http_bad'] = http_bad; res['tt_writes'] = len(tt_writes)
        print('ERRS', len(errs), errs[:6]); print('CERR', len(cerr), cerr[:6]); print('WRITES', len(writes), writes[:10]); print('HTTP_BAD', len(http_bad), http_bad[:6])
        chk({'pageerror0': len(errs) == 0, 'consoleerror0': len(cerr) == 0, 'http0': len(http_bad) == 0}, 'errors')
        res['loopErr'] = await pg.evaluate("() => window.__wcLoopErr")
        print('LOOPERR', res['loopErr'])
        chk({'loop_err_none': res['loopErr'] is None}, 'loop error')
        await br.close()
    json.dump(res, open(f'{OUT}/result.json', 'w'), ensure_ascii=False, indent=1)
    print('DONE', OUT)

asyncio.run(main())
