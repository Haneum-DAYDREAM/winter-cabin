import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am48')
from am48_util import *
OWNER = 'omxdw1bhwqkcvsr26'

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)

        # ---- polaroid 재촬영 (2027 간격·색 보정 후) ----
        await pg.evaluate("() => window.__WT.teleport(64, -27.5)"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { const b = document.getElementById('btn-photo'); if (b) b.click(); }")
        for _ in range(20):
            ok = await pg.evaluate("() => { const ph = document.getElementById('photo'); const im = document.getElementById('photo-img'); return !!(ph && ph.classList.contains('open') && im && im.src && im.src.startsWith('data:image') && im.naturalWidth > 300); }")
            if ok: break
            await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(700)
        await pg.locator('#photo-img').screenshot(path=DL + 'am48_polaroid_ivory_blue.png')
        print('B polaroid retaken', flush=True)
        await pg.evaluate("() => { const b = document.getElementById('photo-close'); if (b) b.click(); }")
        await pg.wait_for_timeout(400)

        # ---- 1층 오두막: Taeyang 낮잠 정면 + 측면 ----
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { const W=window.__WT; W.taeyang.task=null; W.taeyang.petT=-1; W.taeyangPut(15.2, -9.15, 0); }")
        await pg.wait_for_timeout(200)
        await force_sleep(pg)
        await pg.wait_for_timeout(600)
        m1 = await pg.evaluate(MEASURE_JS)
        print('B cabin nap', json.dumps({k:m1[k] for k in ['root','bboxLocal','bboxRoom','cushionPos','cushionTop']}, ensure_ascii=False), flush=True)
        oy = await pg.evaluate("() => window.__WT.world.roomOriginY")
        await canvas_shot(pg, TMP + 'ty_front.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029,'pitch':0.20,'dist':4.6,'hideDeer':True}, fov=46)
        await canvas_shot(pg, TMP + 'ty_side.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029+1.5708,'pitch':0.12,'dist':4.8,'hideDeer':True}, fov=46)
        await canvas_shot(pg, TMP + 'ty_top.png', {'tx':15.2,'ty':oy+0.42,'tz':-9.15,'yaw':-1.029,'pitch':0.95,'dist':4.2,'hideDeer':True}, fov=46)
        hcat([TMP + 'ty_front.png', TMP + 'ty_side.png', TMP + 'ty_top.png'], DL + 'am48_taeyang_cushion_fix.png')
        await pg.evaluate("() => window.__WT.taeyangWake()"); await pg.wait_for_timeout(300)

        # ---- 2층 다락방 ----
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        # (a) 관리자 잠금
        adm = await pg.evaluate("""() => ({ inAttic: window.__WT.state.inAttic, cls: document.body.classList.contains('attic-admin-locked'),
            panel: (()=>{ const p=document.getElementById('admin-panel'); return p ? { on:p.classList.contains('on'), open:p.classList.contains('open'), aria:p.getAttribute('aria-hidden'), disp:getComputedStyle(p).display } : null; })(),
            fabDisp: getComputedStyle(document.getElementById('admin-fab')).display,
            modalOpen: document.getElementById('admin-mode-modal').classList.contains('open'),
            unlocked: window.__WT.adminUnlocked ? window.__WT.adminUnlocked() : null })""")
        print('B attic admin_state', json.dumps(adm, ensure_ascii=False), flush=True)
        g1 = await pg.evaluate("() => ({ openModal: window.__WT.admModalOpen(), modalOpen: document.getElementById('admin-mode-modal').classList.contains('open'), bedTap: window.__WT.roomBedTap(), submit: window.__WT.admSubmit('승이짱'), unlocked: window.__WT.adminUnlocked() })")
        print('B attic admin_guards', json.dumps(g1, ensure_ascii=False), flush=True)

        # (b) 사무실 고른 조명 (원본 값)
        for _ in range(30):
            mo = await pg.evaluate("() => window.__WT.atticMood()")
            if mo['exposure'] > 1.12 and mo['lights']['officeBright']: break
            await pg.wait_for_timeout(400)
        print('B office mood', json.dumps(mo, ensure_ascii=False), flush=True)
        await pg.evaluate("() => window.__WT.atticSeed(4, 8.2, -1.57)"); await pg.wait_for_timeout(700)
        await canvas_shot(pg, TMP + 'office_east.png', {'tx':4.0,'ty':220+1.15,'tz':8.2,'yaw':-1.57,'pitch':0.22,'dist':10.5,'hideDeer':True}, fov=62)
        await pg.evaluate("() => window.__WT.atticSeed(0, 6.0, 0)"); await pg.wait_for_timeout(700)
        await canvas_shot(pg, TMP + 'office_room.png', {'tx':0.0,'ty':220+1.15,'tz':6.0,'yaw':2.6,'pitch':0.24,'dist':11.0,'hideDeer':True}, fov=62)
        hcat([TMP + 'office_east.png', TMP + 'office_room.png'], DL + 'am48_office_even_light.png')

        # (c) ESN 안내판 타이틀 볼드
        await canvas_shot(pg, DL + 'am48_esn_notice_bold.png', {'tx':-10.0,'ty':220+5.6,'tz':19.9,'yaw':3.14159,'pitch':0.0,'dist':5.4,'hideDeer':True}, fov=52)

        # (d) 노래방 전광판 루프 + 노래 부르기/내려놓기
        await pg.wait_for_timeout(1200)
        k0 = await pg.evaluate("() => window.__WT.karaokeSingState()")
        print('B karaoke idle', json.dumps(k0, ensure_ascii=False), flush=True)
        await pg.evaluate("() => window.__WT.karaokeSingToggle()"); await pg.wait_for_timeout(1200)
        k1 = await pg.evaluate("() => window.__WT.karaokeSingState()")
        print('B karaoke ON', json.dumps(k1, ensure_ascii=False), flush=True)
        await pg.wait_for_timeout(1000)
        k1b = await pg.evaluate("() => ({ st: window.__WT.karaokeSingState(), notes: (window.__party && window.__party.getDanceNotes ? window.__party.getDanceNotes() : null) })")
        print('B karaoke ON+1s', json.dumps(k1b, ensure_ascii=False), flush=True)
        await pg.evaluate("() => window.__WT.karaokeSingToggle()"); await pg.wait_for_timeout(900)
        k2 = await pg.evaluate("() => ({ st: window.__WT.karaokeSingState(), notes: (window.__party && window.__party.getDanceNotes ? window.__party.getDanceNotes() : null), bubbles: document.querySelectorAll('.bubble').length })")
        await pg.wait_for_timeout(1400)
        k2b = await pg.evaluate("() => window.__WT.karaokeSingState()")
        print('B karaoke OFF', json.dumps(k2, ensure_ascii=False), '| +1.4s', json.dumps({k:k2b[k] for k in ['on','tvPlaying','tvMuted','tvTime','micVisible','lastLine']}, ensure_ascii=False), flush=True)

        # (e) 2층 태양이 쿠션(핑크·햇살) 낮잠 위치
        await pg.evaluate("() => { window.__WT.taeyang.task=null; window.__WT.taeyang.petT=-1; }")
        await force_sleep(pg, kind='cushion')
        await pg.wait_for_timeout(500)
        mc = await pg.evaluate(MEASURE_JS)
        print('B attic nap cushion', json.dumps({k:mc[k] for k in ['floor','root','bboxLocal','bboxRoom','cushionPos','cushionTop','cushionR','sleepSpot']}, ensure_ascii=False), flush=True)
        await canvas_shot(pg, TMP + 'ty_attic_cushion.png', {'tx':-23.7,'ty':220+0.40,'tz':-15.1,'yaw':1.40,'pitch':0.22,'dist':4.4,'hideDeer':True}, fov=46)
        await pg.evaluate("() => window.__WT.taeyangWake()"); await pg.wait_for_timeout(300)
        await force_sleep(pg, kind='sun')
        await pg.wait_for_timeout(500)
        ms = await pg.evaluate(MEASURE_JS)
        print('B attic nap sun', json.dumps({k:ms[k] for k in ['floor','root','bboxLocal','bboxRoom','sunPos','sunTop','sunR','sleepSpot']}, ensure_ascii=False), flush=True)
        await canvas_shot(pg, TMP + 'ty_attic_sun.png', {'tx':-21.95,'ty':220+0.30,'tz':-14.35,'yaw':1.42,'pitch':0.22,'dist':4.0,'hideDeer':True}, fov=46)
        hcat([TMP + 'ty_attic_cushion.png', TMP + 'ty_attic_sun.png'], TMP + 'ty_attic_both.png')
        await pg.evaluate("() => window.__WT.taeyangWake()"); await pg.wait_for_timeout(300)

        # (f) 2층 음소거 버튼 (캐롤)
        await pg.evaluate("() => window.__WT.atticSeed(0, 6.0, 0)"); await pg.wait_for_timeout(800)
        js_a = """() => { const b=document.getElementById('btn-sound'); return { btn:{text:b.textContent, title:b.title, cls:b.className}, carol: window.__WT.atticCarolState ? window.__WT.atticCarolState() : null }; }"""
        await pg.wait_for_timeout(1200)
        print('B attic mute before', json.dumps(await pg.evaluate(js_a), ensure_ascii=False)[:500], flush=True)
        await pg.click('#btn-sound'); await pg.wait_for_timeout(400)
        print('B attic mute click1', json.dumps(await pg.evaluate(js_a), ensure_ascii=False)[:500], flush=True)
        await pg.wait_for_timeout(2600)
        print('B attic mute +2.6s', json.dumps(await pg.evaluate(js_a), ensure_ascii=False)[:500], flush=True)
        await pg.mouse.click(640, 460); await pg.wait_for_timeout(600)
        print('B attic mute +tap', json.dumps(await pg.evaluate(js_a), ensure_ascii=False)[:500], flush=True)
        await pg.click('#btn-sound'); await pg.wait_for_timeout(1500)
        print('B attic mute click2', json.dumps(await pg.evaluate(js_a), ensure_ascii=False)[:500], flush=True)
        await pg.click('#btn-sound'); await pg.wait_for_timeout(300)   # 원복 ON
        await pg.wait_for_timeout(1000)

        # (g) 쉼터 밤 무드 복귀
        await pg.evaluate("() => window.__WT.atticSeed(0, -9.5, 0)")
        for _ in range(30):
            mo2 = await pg.evaluate("() => window.__WT.atticMood()")
            if (not mo2['lights']['officeBright']) and mo2['exposure'] < 0.87: break
            await pg.wait_for_timeout(400)
        print('B shelter mood', json.dumps(mo2, ensure_ascii=False), flush=True)
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=TMP + 'shelter_after.png')

        # (h) 다락방 나오기 → 잠금 해제
        await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(700)
        print('B after exitAttic', json.dumps(await pg.evaluate("() => ({ inAttic: window.__WT.state.inAttic, cls: document.body.classList.contains('attic-admin-locked'), panelOn: document.getElementById('admin-panel').classList.contains('on'), panelDisp: getComputedStyle(document.getElementById('admin-panel')).display, fabDisp: getComputedStyle(document.getElementById('admin-fab')).display })"), ensure_ascii=False), flush=True)
        print('B ERRS', len(errs), errs[:6], 'CERRS', len(cerrs), cerrs[:6], 'BAD', bad[:4], flush=True)
        await ctx.close()

        # ---- 일반 방문자: 투명 영향 없음 ----
        ctx2, pg2, errs2, cer2, bad2, _ = await open_page(br, owner='')
        v1 = await pg2.evaluate("() => ({ st: window.__WT.stealthState(), btn: getComputedStyle(document.getElementById('btn-stealth')).display, myInfo: window.__WT.myInfo() })")
        print('B visitor', json.dumps(v1, ensure_ascii=False), flush=True)
        await ctx2.close()

        # ---- ?admin=seung 관리자 페이지: 다락방 진입 시 패널 자동 닫힘·복원 ----
        ctx3, pg3, errs3, cer3, bad3, _ = await open_page(br, owner=OWNER, query='admin=seung&')
        a0 = await pg3.evaluate("() => ({ isAdminCls: document.body.classList.contains('is-admin'), panel: { on: document.getElementById('admin-panel').classList.contains('on'), open: document.getElementById('admin-panel').classList.contains('open'), disp: getComputedStyle(document.getElementById('admin-panel')).display }, fabDisp: getComputedStyle(document.getElementById('admin-fab')).display })")
        print('B admin-page plaza', json.dumps(a0, ensure_ascii=False), flush=True)
        await pg3.evaluate("() => window.__enterCabinForGame()"); await pg3.wait_for_timeout(900)
        await pg3.evaluate("() => window.__WT.atticEnter()"); await pg3.wait_for_timeout(1500)
        a1 = await pg3.evaluate("() => ({ cls: document.body.classList.contains('attic-admin-locked'), panel: { on: document.getElementById('admin-panel').classList.contains('on'), open: document.getElementById('admin-panel').classList.contains('open'), disp: getComputedStyle(document.getElementById('admin-panel')).display }, fabDisp: getComputedStyle(document.getElementById('admin-fab')).display, fabOn: document.getElementById('admin-fab').classList.contains('on'), modalOpen: document.getElementById('admin-mode-modal').classList.contains('open') })")
        print('B admin-page attic', json.dumps(a1, ensure_ascii=False), flush=True)
        await pg3.evaluate("() => window.__WT.atticExit()"); await pg3.wait_for_timeout(800)
        a2 = await pg3.evaluate("() => ({ cls: document.body.classList.contains('attic-admin-locked'), panel: { on: document.getElementById('admin-panel').classList.contains('on'), open: document.getElementById('admin-panel').classList.contains('open'), disp: getComputedStyle(document.getElementById('admin-panel')).display }, fabDisp: getComputedStyle(document.getElementById('admin-fab')).display })")
        print('B admin-page back1F', json.dumps(a2, ensure_ascii=False), flush=True)
        print('B extra ERRS', len(errs2), errs2[:4], '| admin', len(errs3), errs3[:4], flush=True)
        await ctx3.close()
        await br.close()

asyncio.run(main())
