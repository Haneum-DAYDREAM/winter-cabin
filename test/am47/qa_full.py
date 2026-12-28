import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am46')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am47'
OUT = '/workspace/tmp_am47/'

async def poll(pg, js, cond, timeout=25, step=0.3):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js)
        if cond(last): return last
        await pg.wait_for_timeout(int(step * 1000))
    return last

async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width': 1280, 'height': 800}, False)
        await poll(pg, "() => !!(window.__WT && window.__WT.world && window.__WT.world.birthdayCakeOn)", lambda v: v is True, 40)
        await pg.wait_for_timeout(1200)
        res = {}
        # ---------- 1) 케이크 상태 / 명패 / 문구 ----------
        res['cake'] = await pg.evaluate("""() => { const W = window.__WT.world; const c = W.birthdayCake; const g = c.getObjectByName('cakeXmasGift'); const w = c.getObjectByName('cakeWhiteBody');
          return { on: W.birthdayCakeOn, gift: g.visible, white: w.visible, xmas: !!W.cakeXmasOn, kids: g.children.length,
                   candleMats: W.cakeCandleSwap ? W.cakeCandleSwap.meshes.length : 0, stair: typeof W.cakeStairInfo === 'function' && !!W.cakeStairInfo(64,-30) }; }""")
        print('RES cake', json.dumps(res['cake'], ensure_ascii=False))

        # ---------- 2) 상호작용: 촛불 꽂기 / 케이크 먹기 / 눈밭 그리기 ----------
        await pg.evaluate("() => window.__WT.teleport(64, -27.5)")
        await pg.wait_for_timeout(900)
        shown = await poll(pg, "() => document.getElementById('ctx-cake').classList.contains('show')", lambda v: v is True, 12)
        c0 = await pg.evaluate("() => (window.__party.CAKE_FX||window.__WT.CAKE_FX||{}).count")
        await pg.evaluate("() => document.getElementById('ctx-cake').click()")
        await pg.wait_for_timeout(900)
        c1 = await pg.evaluate("() => (window.__party.CAKE_FX||window.__WT.CAKE_FX||{}).count")
        res['candle'] = {'ctxShown': shown, 'before': c0, 'after': c1}
        print('RES candle', json.dumps(res['candle']))
        # 케이크 먹기
        eatShown = await poll(pg, "() => document.getElementById('cake-eat-btn').classList.contains('show')", lambda v: v is True, 10)
        await pg.evaluate("() => document.getElementById('cake-eat-btn').click()")
        await pg.wait_for_timeout(500)
        toastTxt = await pg.evaluate("() => document.getElementById('toast').textContent")
        res['eat'] = {'btnShown': eatShown, 'toast': toastTxt}
        print('RES eat', json.dumps(res['eat'], ensure_ascii=False))
        # 눈밭 그리기 버튼 존재 + 클릭
        res['snowdraw'] = await pg.evaluate("""() => { const b = document.getElementById('snow-draw-btn'); if (!b) return {exists:false}; const r = b.getBoundingClientRect(); const vis = r.width > 0 && b.offsetParent !== null; if (vis) b.click(); return {exists:true, vis, w: Math.round(r.width)}; }""")
        await pg.wait_for_timeout(700)
        res['snowdraw']['after'] = await pg.evaluate("() => ({ sdOn: document.body.classList.contains('sd-on'), err: window.__lastErr || null })")
        print('RES snowdraw', json.dumps(res['snowdraw'], ensure_ascii=False))
        # 시트 열렸으면 닫기
        await pg.evaluate("() => { document.body.classList.remove('sd-on'); document.querySelectorAll('.sheet.open').forEach(e => e.classList.remove('open')); }")

        # ---------- 3) 다락방: 노래 부르기 ----------
        await H.to_cabin(pg, 500); await H.to_attic(pg, 1500)
        kinfo = await pg.evaluate("() => window.__WT.world.atticKaraoke.pos")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.6, p.z + 1.2, 1.9)", kinfo)
        await pg.wait_for_timeout(700)
        kshown = await poll(pg, "() => document.getElementById('ctx-karaoke').classList.contains('show')", lambda v: v is True, 12)
        await pg.evaluate("() => document.getElementById('ctx-karaoke').click()")
        await pg.wait_for_timeout(1200)
        k1 = await pg.evaluate("""() => { const s = window.__WT.karaokeSingState(); return { on: s.on, lastLine: s.lastLine, bubbles: s.bubbles, tvPlaying: s.tvPlaying, tvMuted: s.tvMuted, carolWant: s.carolWant, lbl: document.querySelector('#ctx-karaoke .lbl').textContent, toast: document.getElementById('toast').textContent, toastShown: document.getElementById('toast').classList.contains('show') }; }""")
        print('RES karaoke_on', json.dumps(k1, ensure_ascii=False))
        await pg.wait_for_timeout(1200)
        k1b = await pg.evaluate("() => { const s = window.__WT.karaokeSingState(); return { bubbles: s.bubbles, lastLine: s.lastLine }; }")
        await pg.evaluate("() => document.getElementById('ctx-karaoke').click()")
        await pg.wait_for_timeout(1000)
        k2 = await pg.evaluate("""() => { const s = window.__WT.karaokeSingState(); return { on: s.on, bubbles: s.bubbles, tvPlaying: s.tvPlaying, carolWant: s.carolWant, lbl: document.querySelector('#ctx-karaoke .lbl').textContent, toast: document.getElementById('toast').textContent, toastShown: document.getElementById('toast').classList.contains('show'), notes: (window.__party.getDanceNotes ? window.__party.getDanceNotes() : null), micVisible: s.micVisible }; }""")
        print('RES karaoke_off', json.dumps(k2, ensure_ascii=False))
        res['karaoke'] = {'shown': kshown, 'on': k1, 'bubble2': k1b, 'off': k2}

        # ---------- 4) 직원 모니터 구역 첫 진입 → 감시 시트콤 ----------
        await pg.evaluate("() => window.__WT.atticSeed(8, 8.0, -1.57)")
        await pg.wait_for_timeout(1200)
        t0 = await pg.evaluate("() => ({ trig: window.__WT.officeInspectState().triggers, insp: window.__WT.officeInspectState().inspectCount })")
        await pg.evaluate("() => window.__WT.atticSeed(17.3, 8.0, -1.57)")
        await pg.wait_for_timeout(3500)
        t1 = await pg.evaluate("() => { const s = window.__WT.officeInspectState(); return { trig: s.triggers, insp: s.inspectCount, last: s.lastTrigger, state: s.state }; }")
        print('RES inspect', json.dumps({'before': t0, 'after': t1}, ensure_ascii=False))
        res['inspect'] = {'before': t0, 'after': t1}

        # ---------- 5) 액자 조건부 1.5배 ----------
        g0 = await pg.evaluate("""() => { const f = window.__WT.world.atticGalleryFrames[0]; return { sx: +f.scale.x.toFixed(3), sy: +f.scale.y.toFixed(3), x: +f.position.x.toFixed(2), y: +f.position.y.toFixed(2), cur: window.__WT.atticGalleryCur()[0] }; }""")
        print('RES frame_initial', json.dumps(g0))
        # 사진이 나올 때까지(가로형 영상이 아닌 항목) 돌리기
        for _ in range(60):
            cur = await pg.evaluate("() => window.__WT.atticGalleryCur()[0]")
            if cur and not cur.startswith('v08'):
                break
            await pg.evaluate("() => window.__WT.atticGalleryNext(0)")
            await pg.wait_for_timeout(120)
        gp = await pg.evaluate("""() => { const f = window.__WT.world.atticGalleryFrames[0]; return { cur: window.__WT.atticGalleryCur()[0], sx: +f.scale.x.toFixed(3), sy: +f.scale.y.toFixed(3), x: +f.position.x.toFixed(2), y: +f.position.y.toFixed(2) }; }""")
        print('RES frame_photo', json.dumps(gp))
        # v08(가로형 영상)이 나올 때까지 돌리기
        for _ in range(80):
            cur = await pg.evaluate("() => window.__WT.atticGalleryCur()[0]")
            if cur and cur.startswith('v08'):
                break
            await pg.evaluate("() => window.__WT.atticGalleryNext(0)")
            await pg.wait_for_timeout(120)
        gv = await pg.evaluate("""() => { const f = window.__WT.world.atticGalleryFrames[0]; return { cur: window.__WT.atticGalleryCur()[0], sx: +f.scale.x.toFixed(3), sy: +f.scale.y.toFixed(3), x: +f.position.x.toFixed(2), y: +f.position.y.toFixed(2) }; }""")
        print('RES frame_v08', json.dumps(gv))
        res['frame'] = {'init': g0, 'photo': gp, 'v08': gv}

        # ---------- 6) 해먹 ↔ 액자 정렬 ----------
        res['align'] = await pg.evaluate("""() => { const W = window.__WT.world; const fr = W.atticGalleryFrames.map((f) => ({ x: +f.position.x.toFixed(2), z: +f.position.z.toFixed(2), ry: +f.rotation.y.toFixed(2) }));
          const hm = W.atticHammocks.map((h) => ({ idx: h.idx, side: h.side, x: +h.pos.x.toFixed(2), z: +h.pos.z.toFixed(2) }));
          return { frames: fr, hammocks: hm }; }""")
        print('RES align', json.dumps(res['align']))

        # ---------- 7) iOS 콜아웃 CSS 확인 ----------
        res['css'] = await pg.evaluate("""() => { const gs = (el) => { if (!el) return null; const s = getComputedStyle(el); return { us: s.webkitUserSelect || s.userSelect, tc: s.webkitTouchCallout, ta: s.touchAction }; };
          return { ctx: gs(document.getElementById('ctx-karaoke')), btn: gs(document.getElementById('btn-jump')), chat: gs(document.getElementById('chat-input')), chatBar: gs(document.getElementById('chat-bar')), send: gs(document.getElementById('chat-send')) }; }""")
        print('RES css', json.dumps(res['css']))

        # ---------- 8) BGM: 캐롤을 일시정지시킨 뒤 아무 버튼 터치 → 재개? ----------
        await pg.evaluate("""() => { const W = window.__WT; try { window.__karaTest = { before: W.atticCarolState() }; } catch (e) {} }""")
        try:
            await pg.evaluate("() => { const a = document.querySelector('audio'); if (a) a.pause(); }")
            # 모든 audio 요소 중 캐롤 등 찾기: atticCarolState 의 paused 로 확인
            st_paused = await pg.evaluate("() => { const s = window.__WT.atticCarolState(); return { paused: s.paused, want: s.want, vol: s.vol }; }")
            await pg.evaluate("() => { window.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); }")
            await pg.wait_for_timeout(1200)
            st_after = await pg.evaluate("() => { const s = window.__WT.atticCarolState(); const h = window.__WT.audioReunlockState(); return { paused: s.paused, want: s.want, vol: s.vol, health: h.fixes ?? null }; }")
            print('RES bgm', json.dumps({'paused': st_paused, 'after': st_after}))
            res['bgm'] = {'paused': st_paused, 'after': st_after}
        except Exception as ex:
            print('RES bgm ERR', ex)

        print('ERRS', len(errs), errs[:5])
        print('CERRS', len(cerrs), cerrs[:5])
        print('BAD', bad[:5])
        await br.close()

asyncio.run(main())
