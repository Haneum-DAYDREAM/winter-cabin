"""am43 QA (2/3) — 2층 정적 항목: 조명(am40 불끄기) · 액자 11 · 팻말 폰트/스티커 · 파노라마 창 · 갤러리 영상 근접 소리 · 침대 스탠드 버튼"""
import os, sys, json, asyncio, time, math
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:260] if detail else ''), flush=True)

HELP = """
window.__qa = {
  place(x, z) { const W = window.__WT; const y = W.player.pos.y; W.player.pos.set(x, y, z); W.player.baseY = y; try { W.deer.root.position.copy(W.player.pos); } catch (e) {} return true; },
};
true;
"""

async def poll(fn, cond, timeout=10.0, step=0.2):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate(HELP)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1000)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await to_attic(pg, 900)
        await pg.wait_for_timeout(600)

        # ---- #11 am40 불 끄기 조명 ----
        ls = await pg.evaluate("""() => { const W = window.__WT; const L = W.world.atticLightRefs; const s = W.world.atticLightState();
           return { s, cols: { shelter: L.shelterLight.color.getHexString(), fillW: L.fillW.color.getHexString(), atticAmb: L.atticAmb.color.getHexString() },
                    dist: { shelter: L.shelterLight.distance, fillW: L.fillW.distance },
                    exposure: W.renderer.toneMappingExposure, hasToggle: !![...document.querySelectorAll('button.ctx.show')].find(b => /불\s*켜기|불\s*끄기/.test(b.textContent || '')) || document.getElementById('ctx-light') }; }""")
        s = ls['s']
        ok('#11 shelterLight_3.5', abs(s['shelterLight'] - 3.5) < 0.01, s['shelterLight'])
        ok('#11 fillW_E_0.8', abs(s['fillW'] - 0.8) < 0.01 and abs(s['fillE'] - 0.8) < 0.01, (s['fillW'], s['fillE']))
        ok('#11 am42_warm_lights_off', s['shelterWarm'] == 0 and s['shelterWarmW'] == 0 and s['shelterWarmE'] == 0, (s['shelterWarm'], s['shelterWarmW'], s['shelterWarmE']))
        ok('#11 atticAmb_0.045_ffe9d2', abs(s['atticAmb'] - 0.045) < 0.01 and ls['cols']['atticAmb'] == 'ffe9d2', (s['atticAmb'], ls['cols']['atticAmb']))
        ok('#11 fire_base42_light2_0', s['fireBase'] == 42 and s['fireLight2'] == 0, (s['fireBase'], s['fireLight2']))
        ok('#11 colors_am40', ls['cols']['shelter'] == 'ffc98a' and ls['cols']['fillW'] == 'ffe2c4', ls['cols'])
        ok('#11 exposure_1.15', abs(ls['exposure'] - 1.15) < 0.01, ls['exposure'])
        ok('#11 no_toggle_button', not ls['hasToggle'], ls['hasToggle'])
        # 사무실은 밝게 유지
        ok('#11 office_still_lit', s['ambAttic'] >= 150 and s['officeLight'] >= 100 and s['officeEastLight'] >= 100, (s['ambAttic'], s['officeLight'], s['officeEastLight']))

        # ---- #8 액자 11개 ----
        fr = await pg.evaluate("() => window.__WT.atticFrames()")
        ok('#8 frames_11', len(fr) == 11, len(fr))
        north = [f for f in fr if abs(f['z'] + 25.5) < 3.0 and abs(f['x']) < 26]
        east = [f for f in fr if f['x'] > 24]
        west = [f for f in fr if f['x'] < -24]
        ok('#8 layout_5_3_3', len(north) == 5 and len(east) == 3 and len(west) == 3, (len(north), len(east), len(west)))
        # 최소 간격 (같은 벽끼리)
        def min_gap(a, b, ax):
            xs = sorted(f[ax] for f in a); return min([round(xs[i+1]-xs[i],2) for i in range(len(xs)-1)] or [99])
        ok('#8 gaps_ok', min_gap(north, east, 'x') >= 4.5 and min_gap(east, west, 'z') >= 4.0, (min_gap(north, east, 'x'), min_gap(east, west, 'z')))

        # ---- #6/#7 팻말 폰트(Galmuri11) + 스티커 0 ----
        sg = await pg.evaluate("""() => { const W = window.__WT; const tc = W.world.atticTaeyangCorner;
           return { font: tc.signFont, stickerLen: (tc.stickers || []).length, hasSign: !!tc.sign, signTex: !!(tc.signTex && tc.signTex.image), house: !!tc.house,
                    signW: tc.sign ? tc.sign.geometry.parameters.width : null }; }""")
        ok('#6 sign_font_Galmuri11', sg['font'] == 'Galmuri11' and sg['hasSign'] and sg['signTex'], sg)
        ok('#7 stickers_removed_4', sg['stickerLen'] == 0, sg['stickerLen'])
        ok('#7 house_kept', sg['house'] is True, sg['house'])

        # ---- #3 파노라마 통창: 비율 · 세로 창살 ----
        pw = await pg.evaluate("""() => { const W = window.__WT; const w = W.world.atticPanoramaWindow; if (!w) return null;
           const mats = []; w.traverse(o => { if (o.isMesh && o.material && o.material.map) mats.push(o.material.map); });
           const m = mats[0]; return { size: w.userData.windowSize || null, mullions: w.userData.mullions || 0, repeatX: m ? +m.repeat.x.toFixed(3) : null, offX: m ? +m.offset.x.toFixed(3) : null,
             childCount: w.children.length, pos: [w.position.x, +w.position.y.toFixed(2), w.position.z] }; }""")
        ok('#3 pano_h_4.8', pw and abs(pw['size'][1] - 4.8) < 0.01 and abs(pw['size'][0] - 13.0) < 0.01, pw)
        ok('#3 mullions_4', pw and pw['mullions'] == 4, pw and pw['mullions'])
        ok('#3 crop_no_stretch', pw and pw['repeatX'] is not None and 0.6 < pw['repeatX'] < 0.99, pw and (pw['repeatX'], pw['offX']))

        # ---- #13 화이트보드(소스 검증: 캔버스 텍스처 색 검사 대신 '시정 예정' 문구가 아틀릭 소스에 없음) ----
        wb = await pg.evaluate("""() => { const W = window.__WT; let found = null;
           W.world.atticRoom.traverse(o => { if (o.isMesh && o.material && o.material.map && o.material.map.image && o.material.map.image.tagName === 'CANVAS' && o.material.map.image.width === 768) found = o.material.map.image; });
           if (!found) return null; const c = found.getContext('2d'); const d = c.getImageData(0, 0, found.width, found.height).data; let green = 0, dark = 0;
           for (let i = 0; i < d.length; i += 4) { if (d[i] < 90 && d[i+1] > 90 && d[i+2] < 120 && d[i+3] > 100) green++; if (d[i] < 120 && d[i+3] > 100) dark++; }
           return { w: found.width, h: found.height, greenPx: green, darkPx: dark }; }""")
        ok('#13 whiteboard_canvas_found', wb is not None and wb['w'] == 768, wb)
        # 초록색('시정 예정 ✔' 줄当初 #2f7a4f)은 없어야 함 (aa 로는 '#7b8794' 회색의 '오늘도 화이팅~'은 남음)
        ok('#13 whiteboard_no_green_line', wb is not None and wb['greenPx'] == 0, wb)

        # ---- #9 동영상 액자 근접 소리 (XZ 5.5m) ----
        gi = await poll(lambda: pg.evaluate("""() => { const W = window.__WT; const items = W.atticGalleryItems(); const idx = items.indexOf('v');
              for (let k = 0; k < 60; k++) { const cur = W.atticGalleryActive(); if (cur && cur.gi === idx) return idx; W.atticGalleryNext(idx); if (k === 0) break; }
              return (W.atticGalleryActive() ? W.atticGalleryActive().gi : -1); }"""), lambda v: isinstance(v, int) and v >= 0, 12, 0.4)
        print('gallery video gi', gi, flush=True)
        await pg.wait_for_timeout(800)
        ga0 = await pg.evaluate("() => ({ a: window.__WT.atticGalleryAuto(), g: window.__WT.galleryAudioState(), fr: window.__WT.atticFrames() })")
        active_gi = ga0['a']['active']
        frp = ga0['fr'][active_gi] if active_gi is not None and active_gi >= 0 else None
        # 플레이어를 그 액자 바로 밑(XZ 2.0m)으로
        if frp:
            await pg.evaluate("(p) => window.__qa.place(p.x + 1.40, p.z + 1.40)", frp)
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true}))")
        await pg.wait_for_timeout(1500)
        ga1 = await poll(lambda: pg.evaluate("() => ({ g: window.__WT.galleryAudioState(), a: window.__WT.atticGalleryAuto() })"), lambda r: r['g']['on'] is True, 12)
        g = ga1['g']
        ok('#9 gallery_near_5.5m_on', g['on'] is True and g['muted'] is False and g['vol'] > 0.02, {k: g[k] for k in ('on', 'muted', 'vol', 'dist', 'near', 'far')})
        ok('#9 gallery_xz_dist_used', g['dist'] is not None and g['dist'] <= 5.5, g['dist'])
        ok('#9 gallery_playing_source', ga1['a']['playing'] >= 1, ga1['a'])
        # 멀어지면 mute
        if frp is None:
            frp = await pg.evaluate("() => { const W = window.__WT; const gi = (W.atticGalleryActive() || {}).gi; const fr = W.atticFrames(); return (gi != null && fr[gi]) ? fr[gi] : null; }")
        await pg.evaluate("(p) => window.__qa.place(p.x + 12.0, p.z + 12.0)", frp)
        await pg.wait_for_timeout(2000)
        ga2 = await poll(lambda: pg.evaluate("() => window.__WT.galleryAudioState()"), lambda r: r['muted'] is True and r['on'] is False, 12)
        ok('#9 gallery_far_mutes', ga2['muted'] is True and ga2['on'] is False, {k: ga2[k] for k in ('on', 'muted', 'vol', 'dist')})

        # ---- #12 침대 앞 접근 → 스탠드 버튼 ----
        await pg.evaluate("() => window.__qa.place(21.5, -19.9)")
        bl = await poll(lambda: pg.evaluate("""() => ({ show: document.getElementById('ctx-bedlamp').classList.contains('show'), lbl: (document.querySelector('#ctx-bedlamp .lbl') || {}).textContent, lamps: window.__WT.atticBedLamps() })"""), lambda r: r['show'] is True, 12, 0.3)
        ok('#12 bed_near_shows', bl['show'] is True, bl['show'])
        ok('#12 bed_near_label_off', bl['lbl'] == '스탠드 끄기' and bl['lamps'][1]['on'] is True, (bl['lbl'], bl['lamps'][1]['on']))
        await pg.evaluate("() => document.getElementById('ctx-bedlamp').click()")
        await pg.wait_for_timeout(600)
        bl2 = await poll(lambda: pg.evaluate("""() => ({ lbl: (document.querySelector('#ctx-bedlamp .lbl') || {}).textContent, lamps: window.__WT.atticBedLamps() })"""), lambda r: r['lamps'][1]['on'] is False, 5)
        ok('#12 bed_click_toggles_off', bl2['lamps'][1]['on'] is False and bl2['lamps'][1]['light'] == 0 and bl2['lbl'] == '스탠드 켜기', (bl2['lamps'][1], bl2['lbl']))
        await pg.evaluate("() => document.getElementById('ctx-bedlamp').click()")
        await pg.wait_for_timeout(600)
        bl3 = await poll(lambda: pg.evaluate("() => window.__WT.atticBedLamps()"), lambda r: r[1]['on'] is True, 5)
        ok('#12 bed_click_toggles_on', bl3[1]['on'] is True and bl3[1]['light'] > 0, bl3[1])

        print('SUCCESS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        print('errs', errs[:4], 'cerrs', cerrs[:4], 'bad', bad[:4], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
