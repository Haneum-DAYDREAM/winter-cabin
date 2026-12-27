import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
PASS=[]; FAIL=[]
def ok(n,c,d=''):
    (PASS if c else FAIL).append(n); print(('PASS ' if c else 'FAIL ')+n+(' | '+str(d)[:260] if d else ''), flush=True)
async def poll(fn, cond, timeout=12.0, step=0.2):
    t0=time.time(); last=None
    while time.time()-t0<timeout:
        last=await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last

async def open_user(br, oid, nick, vp=(480,360)):
    ctx = await br.new_context(viewport={'width':vp[0],'height':vp[1]})
    await ctx.add_init_script("try{localStorage.setItem('wc_owner_id_v1','%s');localStorage.setItem('wc_taeyang_on_v2','1');}catch(e){}" % oid)
    pg = await ctx.new_page()
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    async def _route(route, request):
        u=request.url; mt=request.method
        if '/rest/v1/' in u and mt in ('POST','PATCH','DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type':'application/json'})
            return
        if '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type':'application/json'}); return
        if '/rest/v1/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'}); return
        await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.goto(url('local', VER, PORT), wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2200)
    try:
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', nick); await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception: pass
    await pg.wait_for_timeout(2200)
    for _ in range(40):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(800)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if (m&&m.classList.contains('open')) { const b=document.getElementById('un-ok'); if(b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    await poll(lambda: pg.evaluate("() => window.__WT.isRealtime()"), lambda v: v, 20, 0.3)
    return ctx, pg, errs

async def att(pg):
    await pg.evaluate("() => window.__ENTER_CABIN_NOOP || window.__enterCabinForGame()")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__WT.atticEnter()")
    await pg.wait_for_timeout(1400)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctxA, A, eA = await open_user(br, 'omxdw1bhwqkcvsr26', '승이(테스트)')
        ctxB, B, eB = await open_user(br, 'otestb0001xyz', '친구(테스트)')
        await A.evaluate("() => window.__enterCabinForGame()"); await A.wait_for_timeout(700)
        await B.evaluate("() => window.__enterCabinForGame()"); await B.wait_for_timeout(700)
        await A.evaluate("() => window.__WT.atticEnter()"); await A.wait_for_timeout(1200)
        await B.evaluate("() => window.__WT.atticEnter()"); await B.wait_for_timeout(1200)
        await A.evaluate("() => window.__WT.atticSeed(-6, -10, 0)"); await A.wait_for_timeout(500)
        sa = await A.evaluate("() => window.__WT.stealthState()")
        sb = await B.evaluate("() => window.__WT.stealthState()")
        ok('#15 A_gate_allowed', sa['allowed'] is True and sa['btn'] and sa['btn']['on'], sa)
        ok('#15 B_gate_hidden', sb['allowed'] is False and sb['btn'] is None, sb)
        # wait B sees A
        bv = await poll(lambda: B.evaluate("() => ({o: window.__WT.rt(), steam: window.__WT.stealthState()})"), lambda v: v['o']['others'] >= 1, 10)
        ok('#15 B_sees_A_before', bv['o']['others'] >= 1 and len(bv['steam']['others']) >= 1, bv['o'])
        # A ON
        await A.evaluate("() => window.__WT.stealthToggle(true)")
        hidden = await poll(lambda: B.evaluate("() => ({o: window.__WT.rt(), steam: window.__WT.stealthState(), names: document.getElementById('who-list') ? document.getElementById('who-list').innerText : ''})"), lambda v: len(v['steam']['hidden']) >= 1, 8)
        ok('#15 B_A_hidden_on', len(hidden['steam']['hidden']) >= 1 and all(x not in hidden['names'] for x in ['승이(테스트)']), hidden['steam'])
        ok('#15 A_opacity', (await A.evaluate("() => window.__WT.stealthState()"))['sampleOpacity'] is not None and abs((await A.evaluate("() => window.__WT.stealthState()"))['sampleOpacity'] - 0.35) < 0.02, await A.evaluate("() => window.__WT.stealthState()"))
        ok('#15 A_B_still_visible', len((await A.evaluate("() => window.__WT.othersAttic()"))) >= 1, await A.evaluate("() => window.__WT.othersAttic()"))
        # screenshot (A sees semi-transparent self + B normal; B sees no A)
        await A.evaluate("() => { const W=window.__WT; W.atticSeed(-6,-9,Math.PI*0.9); }")
        await B.evaluate("() => { const W=window.__WT; W.atticSeed(-6,-6,Math.PI); }")
        await A.wait_for_timeout(400)
        # A actions while ON: greet, dance, chat
        b0 = await B.evaluate("() => ({b: window.__WT.bubbleTexts ? window.__WT.bubbleTexts() : [], o: window.__WT.rt()})")
        blk0 = await A.evaluate("() => window.__WT.stealthState().blocked")
        await A.evaluate("() => document.getElementById('btn-wave').click()")
        await A.wait_for_timeout(500)
        await A.evaluate("() => document.getElementById('btn-dance').click()")
        await A.wait_for_timeout(500)
        await A.evaluate("() => { const i=document.getElementById('chat-input'); i.value='비밀채팅테스트'; const b=document.getElementById('chat-send'); b.click(); }")
        await A.wait_for_timeout(700)
        toastA = await A.evaluate("() => document.getElementById('toast').innerText")
        ok('#15 chat_block_toast', '투명 모드 중에는 채팅을 보낼 수 없어요' in toastA, toastA)
        a_log = await A.evaluate("() => window.__WT.bcLog(30)")
        chat_after = [x for x in a_log if x['ev'] == 'chat']
        ok('#15 chat_not_broadcast', len(chat_after) == 0, a_log[-3:])
        ok('#15 actions_blocked', (await A.evaluate("() => window.__WT.stealthState().blocked")) > blk0 + 1, (blk0, await A.evaluate("() => window.__WT.stealthState().blocked")))
        await A.wait_for_timeout(800)
        b1 = await B.evaluate("() => ({b: window.__WT.bubbleTexts ? window.__WT.bubbleTexts() : [], o: window.__WT.rt(), steam: window.__WT.stealthState()})")
        ok('#15 B_no_bubbles_from_A', len(b1['steam']['hidden']) >= 1 and all('비밀채팅' not in str(x) for x in (b1['b'] or [])), b1['b'])
        # A OFF -> B sees A again
        await A.evaluate("() => window.__WT.stealthToggle(false)")
        back = await poll(lambda: B.evaluate("() => ({steam: window.__WT.stealthState(), o: window.__WT.rt()})"), lambda v: len(v['steam']['hidden']) == 0, 8)
        ok('#15 B_A_visible_off', len(back['steam']['hidden']) == 0 and len(back['steam']['others']) >= 1, back['steam'])
        sa2 = await A.evaluate("() => window.__WT.stealthState()")
        ok('#15 A_opacity_restored', sa2['matBackup'] == 0 and sa2['on'] is False, sa2)
        # bed lock: A lie on bed, B near bed should not see 눕기
        await A.evaluate("() => { const W=window.__WT; W.atticSeed(24.1, -20.8, Math.PI); }")
        await A.wait_for_timeout(500)
        await A.evaluate("() => window.__WT.atticPose('bed', 0)")
        await A.wait_for_timeout(1000)
        apose = await A.evaluate("() => ({p: window.__WT.state.roomPose, idx: window.__WT.state._atticBedIdx})")
        ok('#9 A_bed_lied', apose['p'] == 'bed', apose)
        await B.evaluate("() => { const W=window.__WT; W.atticSeed(24.1, -20.8, Math.PI); }")
        await B.wait_for_timeout(900)
        bv2 = await poll(lambda: B.evaluate("() => ({taken: window.__WT.atticSeatTaken('bed',0), pose: document.getElementById('ctx-pose').classList.contains('show'), lbl: (document.querySelector('#ctx-pose .lbl')||{}).textContent})"), lambda v: v['taken'] is not None, 6)
        ok('#9 B_sees_bed_taken', bv2['taken'] is not None, bv2)
        ok('#9 B_bed_button_hidden', bv2['pose'] is False, bv2)
        res = await B.evaluate("() => window.__WT.atticPose('bed', 0)")
        toastB = await B.evaluate("() => document.getElementById('toast').innerText")
        ok('#9 B_bed_lie_silent', res is False and '이미 누가' not in toastB, (res, toastB))
        # A stands -> B button back
        await A.evaluate("() => window.__WT.atticPose()")
        await A.wait_for_timeout(1200)
        bv3 = await poll(lambda: B.evaluate("() => ({taken: window.__WT.atticSeatTaken('bed',0), pose: document.getElementById('ctx-pose').classList.contains('show')})"), lambda v: v['taken'] is None, 6)
        ok('#9 B_bed_free_again', bv3['taken'] is None, bv3)
        # lamp sync
        await A.evaluate("() => window.__WT.atticLampSet(false)")
        lampB = await poll(lambda: B.evaluate("() => window.__WT.atticLampState()"), lambda v: v['lamps'][0]['on'] is False, 6)
        ok('#Lamp B_sync_off', lampB['lamps'][0]['on'] is False, lampB)
        await A.evaluate("() => window.__WT.atticLampSet(true)")
        await B.wait_for_timeout(600)
        # taeyang sync: say + position
        await A.evaluate("() => window.__WT.taeyangSayTest('멍!', 3)")
        bub = await poll(lambda: B.evaluate("() => window.__WT.taeyangState().bubbles"), lambda v: any('멍!' in x for x in (v or [])), 8)
        ok('#11 taeyang_say_sync', any('멍!' in x for x in (bub or [])), bub)
        taA = await A.evaluate("() => window.__WT.taeyangState()")
        leader, follower = (B, A) if taA['remoteDriven'] else (A, B)
        await leader.evaluate("() => window.__WT.taeyangPlace(-5, -12)")
        await leader.wait_for_timeout(900)
        tl = await leader.evaluate("() => window.__WT.taeyangState()")
        tf = await poll(lambda: follower.evaluate("() => window.__WT.taeyangState()"), lambda v: (v['net'] is not None and abs(v['net']['x'] - tl['x']) < 2.5 and abs(v['net']['z'] - tl['z']) < 2.5) or (abs(v['x'] - tl['x']) < 2.5 and abs(v['z'] - tl['z']) < 2.5), 8)
        ok('#11 taeyang_pos_sync', tf['net'] is not None and abs(tf['net']['x'] - tl['x']) < 2.5 and abs(tf['net']['z'] - tl['z']) < 2.5, {'leader': (tl['x'], tl['z']), 'followerNet': tf['net'], 'leaderIsB': leader is B})
        print('errs A', eA[:2], 'B', eB[:2], flush=True)
        ok('no_errors', len(eA)==0 and len(eB)==0, (eA[:2], eB[:2]))
        print('RESULT PASS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        await ctxA.close(); await ctxB.close(); await br.close()
asyncio.run(main())
