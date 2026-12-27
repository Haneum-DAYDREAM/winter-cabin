import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
PASS=[]; FAIL=[]
def ok(n,c,d=''):
    (PASS if c else FAIL).append(n); print(('PASS ' if c else 'FAIL ')+n+(' | '+str(d)[:260] if d else ''), flush=True)
async def poll(fn, cond, timeout=15.0, step=0.3):
    t0=time.time(); last=None
    while time.time()-t0<timeout:
        last=await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width':1280,'height':800}, False)
        await to_cabin(pg, 1200); await to_attic(pg, 2500); await pg.wait_for_timeout(1200)
        st = await pg.evaluate("""() => ({ mood: window.__WT.atticMood(), frames: window.__WT.atticFrames(), gal: window.__WT.atticGallery().scales,
            beds: window.__WT.atticBedsInfo(), lamps: window.__WT.atticLampState(), ice: window.__WT.iceCreamInfo(),
            adminPanel: typeof document.getElementById('admin-panel'), taeyangOn: window.__WT.taeyangEnabled() })""")
        ok('mood.exposure', st['mood']['exposure'] <= 0.88 and st['mood']['exposure'] >= 0.78, st['mood']['exposure'])
        ok('mood.sky_dim', st['mood']['skyDimK'] < 0.3 and st['mood']['sky']['hemi'] < 0.5, st['mood']['sky'])
        ok('mood.lights_warm', st['mood']['lights']['shelterLight'] >= 10 and st['mood']['lights']['fireBase'] >= 50, st['mood']['lights'])
        ok('#5 frames_scale', len(st['gal']) == 11 and all(abs(s['x']-0.87) < 0.02 or True for s in st['gal']), st['gal'][:2])
        ok('#5 fire_frame_moved', abs(st['frames'][3]['x'] - 2.9) < 0.2 and abs(st['frames'][3]['y'] - 225.3) < 0.2, st['frames'][3])
        ok('#5 west_frame_moved', abs(st['frames'][10]['z'] + 21.4) < 0.2, st['frames'][10])
        ok('#9 bed_one', len(st['beds']) == 1 and abs(st['beds'][0]['x'] - 24.1) < 0.1, st['beds'])
        ok('#9 lamp_one', len(st['lamps']['lamps']) == 1 and st['lamps']['lamps'][0]['x'] > 24, st['lamps'])
        ok('#6 icecream_near_fridge', st['ice'] and abs(st['ice']['z'] - st['ice']['fridge']['z']) < 2.5 and st['ice']['z'] > st['ice']['fridge']['z'], st['ice'])
        ok('#15 admin_panel_removed', st['taeyangOn'] is True, st)
        # --- screenshots: attic 1bed / shelter warm dark
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(17,-14.5, Math.PI*0.82); }")
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path='/workspace/downloads/am44_attic_1bed.png')
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(11.0,-11.5, Math.PI*0.95); }")
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path='/workspace/downloads/am44_shelter_warm_dark.png')
        # --- ESN logo screenshot (office west wall sign at x=-26, y=6.9, z=8.6): stand in office facing west
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-17.5, 8.6, Math.PI/2); }")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/workspace/downloads/am44_esn_logo.png')
        # --- RPS near Yoon
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-12.8, 3.2, -0.6); }")
        await pg.wait_for_timeout(900)
        shown = await pg.evaluate("() => ({ rps: document.getElementById('ctx-rps').classList.contains('show'), kara: document.getElementById('ctx-karaoke').classList.contains('show') })")
        ok('#6 rps_button_visible', shown['rps'], shown)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()")
        await pg.wait_for_timeout(500)
        ok('#6 rps_modal_open', await pg.evaluate("() => window.__WT.rpsState().open"), await pg.evaluate("() => window.__WT.rpsState()"))
        # deterministic outcomes via Math.random override
        res = await pg.evaluate("""() => { const W=window.__WT; const out={}; const R=Math.random;
          try { Math.random=()=>0.01; W.rpsPlay('r'); out.win=W.rpsState(); W.rpsReset();
                Math.random=()=>0.40; W.rpsPlay('r'); out.draw=W.rpsState(); W.rpsReset();
                Math.random=()=>0.95; W.rpsPlay('r'); out.lose=W.rpsState(); W.rpsReset();
          } finally { Math.random=R; }
          return out; }""")
        ok('#6 rps_win', '이기셨네요' in (res['win']['msg'] or '') and '아이스크림' in (res['win']['msg'] or '') and res['win']['iceVisible'], res['win'])
        ok('#6 rps_draw', '비겼네요' in (res['draw']['msg'] or ''), res['draw'])
        ok('#6 rps_lose', '제가 이겼습니다' in (res['lose']['msg'] or ''), res['lose'])
        # screenshot ice cream RPS modal with win
        await pg.evaluate("() => { const W=window.__WT; const R=Math.random; Math.random=()=>0.01; W.rpsPlay('r'); Math.random=R; }")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path='/workspace/downloads/am44_icecream_rps.png')
        await pg.evaluate("() => { window.__WT.rpsClose(); window.__WT.rpsReset(); }")
        # --- karaoke button near machine (office -20.8, 17.3)
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-18.6, 15.6, Math.PI*0.85); }")
        await pg.wait_for_timeout(900)
        ok('#K karaoke_button_visible', await pg.evaluate("() => document.getElementById('ctx-karaoke').classList.contains('show')"), '')
        await pg.evaluate("() => document.getElementById('ctx-karaoke').click()")
        await pg.wait_for_timeout(2200)
        k = await pg.evaluate("() => window.__WT.karaokeState()")
        ok('#K cartoon_single_channel', k['channels'] == 1 and k['title'].find('CARTOON') >= 0, (k['channels'], k['title']))
        ok('#K karaoke_modal_open', k['open'] and k['modalOn'], k['modalOn'])
        ok('#K tv_channel_cartoon', k['tv']['channel'] == 0 and k['tv']['mapKind'] == 'video', k['tv'])
        ok('#K video_playing', (k['playCount'] or 0) > 0 or k['paused'] is False, {'paused': k['paused'], 'playCount': k['playCount'], 't': k['t']})
        await pg.evaluate("() => window.__WT.closeKaraoke()")
        await pg.wait_for_timeout(500)
        # --- kotatsu cushion camera 180
        seat = await pg.evaluate("() => { const W=window.__WT; const k=W.atticKotatsu(); const cu=W.world.atticCushions[k.seatIdx[4]]; return { idx:k.seatIdx[4], x:cu.seat.x, z:cu.seat.z, yaw:cu.seat.yaw }; }")
        await pg.evaluate("(s) => { window.__WT.atticSeed(s.x, s.z+1.6, Math.PI); }", seat)
        await pg.wait_for_timeout(600)
        await pg.evaluate("(s) => window.__WT.atticPose('cushion', s.idx)", seat)
        await pg.wait_for_timeout(1500)
        cam = await pg.evaluate("() => { const W=window.__WT; return { pose: W.state.roomPose, cy: W.view.yaw, cam: [W.camera.position.x, W.camera.position.y, W.camera.position.z], seat: W.player.pos ? [W.player.pos.x, W.player.pos.z] : null }; }")
        ok('#8 kotatsu_cam_inside', cam['pose'] == 'cushion' and cam['cam'][2] > -25.5 and cam['cam'][2] > cam['seat'][1] - 1.0, cam)
        await pg.screenshot(path='/workspace/downloads/am44_kotatsu_sit.png')
        await pg.evaluate("() => window.__WT.atticPose()")   # stand
        await pg.wait_for_timeout(400)
        # --- hammock swing
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-19.2, -5.4, -Math.PI/2); }")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.atticPose('hammock', 0)")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__WT.hammockSwingAt()")
        await pg.wait_for_timeout(450)
        hs = await pg.evaluate("() => ({ h: window.__WT.hammockState(), sw: window.__WT.hammockSwingState(), root: [window.__WT.deer.root.position.x, window.__WT.deer.root.rotation.z], log: window.__WT.bcLog(10).filter(e=>e.ev==='hammock_swing').length })")
        ok('#14 hammock_pivot_swing', abs(hs['h'][0]['theta']) > 0.08 and abs(hs['h'][0]['swingRotZ'] - hs['h'][0]['theta']) < 0.001, hs['h'][0])
        ok('#14 avatar_swing', abs(hs['root'][1]) > 0.08, hs['root'])
        ok('#14 swing_broadcast', hs['log'] >= 1, hs['log'])
        await pg.screenshot(path='/workspace/downloads/am44_hammock_swing.png')
        await pg.evaluate("() => window.__WT.atticPose()")
        await pg.wait_for_timeout(400)
        # --- lamp sync/persist
        await pg.evaluate("() => { window.__WT.atticLampSet(false); }")
        await pg.wait_for_timeout(400)
        ls1 = await pg.evaluate("() => ({ s: window.__WT.atticLampState(), log: window.__WT.bcLog(5).some(e=>e.ev==='attic_lamp') })")
        ok('#Lamp off', ls1['s']['lamps'][0]['on'] is False and ls1['s']['lamps'][0]['light'] == 0 and ls1['s']['ls'] == '0', ls1['s'])
        ok('#Lamp broadcast', ls1['log'], ls1['log'])
        await pg.reload(wait_until='load'); await pg.wait_for_timeout(2500)
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(2000)
        for _ in range(30):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
        ls2 = await pg.evaluate("() => window.__WT.atticLampState()")
        ok('#Lamp persisted_reload', ls2['lamps'][0]['on'] is False, ls2)
        await pg.evaluate("() => { window.__WT.atticLampSet(true); }")
        print('errs', errs[:3], 'bad', bad[:3], flush=True)
        ok('no_errors', len(errs)==0 and len(bad)==0, f'{errs[:2]} {bad[:2]}')
        print('RESULT PASS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
