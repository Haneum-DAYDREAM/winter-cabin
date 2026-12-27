"""am42 QA Part B — 2층 다락방: 창문(2 유지+파노라마)·액자 16·자동 슬라이드·동영상 자동재생(1개)·근접 소리·
공 클램프·낮잠 높이(쿠션/햇살)·기상·코타츠 6자리·침대 시점·노래방 모달·캐롤 복귀·시계 실시간·사무실 인사·이름표·조명 무드."""
import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

DL = '/workspace/downloads'; OUT = 'test/am42/qa_shots'
os.makedirs(OUT, exist_ok=True); os.makedirs(DL, exist_ok=True)
PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:230] if detail else ''), flush=True)

async def poll(fn, cond, timeout=30.0, step=0.3):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last

async def hi(pg):
    await pg.evaluate("() => { try { window.__WT.renderer.setPixelRatio(1); } catch (e) {} }"); await pg.wait_for_timeout(500)
async def lo(pg):
    await pg.evaluate("() => { try { window.__WT.renderer.setPixelRatio(0.35); } catch (e) {} }"); await pg.wait_for_timeout(200)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        ok('boot.ready', await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"))
        await lo(pg)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 2200)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)

        inf = await pg.evaluate("""() => ({ w: window.__WT.atticWindowsInfo(), fr: window.__WT.atticFrames().length, auto: window.__WT.atticGalleryAuto(),
            a: window.__WT.taeyangAm42(), ts: window.__WT.taeyangState(), lab: window.__WT.taeyangLabelState(), kot: window.__WT.atticKotatsu(),
            beds: window.__WT.atticBedsInfo(), kara: window.__WT.atticKaraokeInfo(), clk: window.__WT.atticClockState(), items: window.__WT.atticGalleryItems() })""")
        ok('attic.windows_3', len(inf['w']) == 3 and any(abs(w['x'] + 20.6) < 0.2 for w in inf['w']) and any(abs(w['x'] - 20.6) < 0.2 for w in inf['w']), inf['w'])
        ok('attic.frames_16', inf['fr'] == 16, inf['fr'])
        ok('attic.label_visible', inf['lab']['visible'] is True and inf['lab']['floor'] == 'attic', inf['lab'])
        ok('attic.kotatsu_6seats', inf['kot'] and inf['kot']['seats'] == 6 and inf['kot']['cushions'] == 16, inf['kot'])
        ok('attic.beds_corner', [b['x'] for b in inf['beds']] == [18.9, 21.5, 24.1] and all(b['z'] == -23 for b in inf['beds']), inf['beds'])
        ok('attic.karaoke_office', abs(inf['kara']['x'] + 20.8) < 0.2 and abs(inf['kara']['z'] - 17.3) < 0.2, inf['kara'])
        ok('attic.clock_realtime', inf['clk'] and abs(inf['clk']['hourDeg'] - inf['clk']['expectHourDeg']) < 2.5, inf['clk'])
        c1 = await pg.evaluate("() => window.__WT.atticClockState().secDeg")
        await pg.wait_for_timeout(1300)
        c2 = await pg.evaluate("() => window.__WT.atticClockState().secDeg")
        ok('attic.clock_moves', abs(c2 - c1) > 0.4, f'{c1} -> {c2}')
        ok('attic.p23_absent', inf['a']['galleryAuto']['hasP23'] is False and inf['a']['galleryAuto']['n'] == 43)

        # --- 액자 자동 슬라이드 (60초) ---
        before = inf['auto']['idx']
        await pg.evaluate("() => window.__WT.taeyangGalleryAutoForce(59.6)")
        sl = await poll(lambda: pg.evaluate("() => window.__WT.atticGalleryAuto()"), lambda r: r['count'] >= 1, 8)
        after = sl['idx']
        ok('gallery.auto_slide_fires', sl['count'] >= 1 and sl['sec'] == 60, f"count={sl['count']}")
        ok('gallery.auto_slide_distinct', len(set(after)) == len(after) == 16 and all(a != b for a, b in zip(before, after)), sorted(after))
        ok('gallery.auto_slide_no_video', sl['playing'] == 0, sl['playing'])

        # --- 동영상 액자 자동 재생 (최대 1개) + 근접 소리 ---
        items = await pg.evaluate("() => window.__WT.atticGalleryItems()")
        vidx = [i for i, t in enumerate(items) if t == 'v']
        ok('gallery.has_video_frames', len(vidx) >= 1, items)
        if vidx:
            gi = vidx[0]; fr = (await pg.evaluate("() => window.__WT.atticFrames()"))[gi]
            if fr['z'] < -24: cam = {'tx': fr['x'], 'tz': fr['z'] + 0.4, 'yaw': 0.0, 'pitch': 0.12, 'dist': 6.0, 'pyaw': 0.0}
            elif fr['x'] > 24: cam = {'tx': fr['x'] - 0.4, 'tz': fr['z'], 'yaw': -1.5708, 'pitch': 0.12, 'dist': 6.0, 'pyaw': 0.0}
            else: cam = {'tx': fr['x'] + 0.4, 'tz': fr['z'], 'yaw': 1.5708, 'pitch': 0.12, 'dist': 6.0, 'pyaw': 0.0}
            await snap(pg, f'{OUT}/gallery_video_view.png', cam, wait=1600)
            gp = await poll(lambda: pg.evaluate("() => window.__WT.atticGalleryAuto()"), lambda r: r['playing'] >= 1 and r['active'] == gi, 14)
            ok('gallery.video_autoplay', gp['playing'] == 1 and gp['active'] == gi, f"playing={gp['playing']} active={gp['active']} gi={gi}")
            ok('gallery.video_muted_without_gesture', gp['activeMuted'] is True and gp['unmutedPlaying'] == 0, gp)
            # 가까이(≤4.5m) + 제스처 → unmute + volume>0
            await pg.mouse.click(640, 400)
            await snap(pg, f'{OUT}/gallery_video_near.png', {'tx': fr['x'], 'tz': (fr['z'] if fr['z'] < -24 else fr['z']), 'yaw': cam['yaw'], 'pitch': 0.8, 'dist': 2.4, 'pyaw': 0.0}, wait=1500)
            gp2 = await poll(lambda: pg.evaluate("() => ({ g: window.__WT.galleryAudioState(), a: window.__WT.atticGalleryAuto() })"), lambda r: r['g']['on'] and not r['a']['activeMuted'] and r['a']['activeVol'] > 0.05, 14)
            ok('gallery.audio_near_unmuted', gp2['g']['on'] is True and gp2['a']['activeMuted'] is False and gp2['a']['activeVol'] > 0.05, gp2)
            ok('gallery.audio_single_video', gp2['a']['playing'] == 1 and gp2['a']['unmutedPlaying'] <= 1, gp2['a'])
            # 멀리 → mute + volume 0
            await snap(pg, f'{OUT}/gallery_video_far.png', {'tx': 0, 'tz': -12, 'yaw': 0.0, 'pitch': 0.3, 'dist': 10, 'pyaw': 0.0}, wait=1500)
            gp3 = await poll(lambda: pg.evaluate("() => ({ g: window.__WT.galleryAudioState(), a: window.__WT.atticGalleryAuto() })"), lambda r: r['a']['activeMuted'] is True, 14)
            ok('gallery.audio_far_muted', gp3['g']['on'] is False and gp3['a']['activeMuted'] is True, gp3)
        else:
            ok('gallery.video_autoplay', False, 'no video frame on display')

        # --- 2층 공 클램프 (ESN 사무실 진입 차단) ---
        cp = await pg.evaluate("() => window.__WT.petBallClampProbe()")
        ok('clamp.probe_inside', all(-24.4 <= c['r']['x'] <= 24.4 and -24.4 <= c['r']['z'] <= -1.2 for c in cp), cp)
        await pg.evaluate("() => { const W = window.__WT; W.atticSeed(0, -1.5, 0); W.player.yaw = 0; W.player.targetYaw = 0; return true; }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.taeyangThrowBall(0)")
        zmax = -99; seen = 0
        for _ in range(20):
            await pg.wait_for_timeout(150)
            zs = await pg.evaluate("() => window.__WT.taeyangBallState()")
            if zs: zmax = max(zmax, zs['cz']); seen += 1
        ok('clamp.attic_ball_stays_in_shelter', seen > 0 and zmax <= -1.1, f'zmax={zmax} n={seen}')
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)

        # --- 2층 낮잠 높이 & 미끄러짐 ---
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('cushion')")
        n1 = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: r['ts']['sleeping'] and r['ts']['y'] >= 0.55, 25)
        ok('nap.attic.cushion_lift', n1['ts']['sleeping'] and n1['ts']['y'] >= 0.55, f"y={n1['ts']['y']} spot={n1['a']['sleepSpot']}")
        await pg.wait_for_timeout(2000)
        n2 = await pg.evaluate("() => window.__WT.taeyangState()")
        ok('nap.attic.no_slide', abs(n2['x'] - n1['ts']['x']) < 0.005 and abs(n2['z'] - n1['ts']['z']) < 0.005, f"{(n1['ts']['x'], n1['ts']['z'])} -> {(n2['x'], n2['z'])}")
        await hi(pg)
        await snap(pg, f'{OUT}/nap_attic_cushion.png', {'tx': n2['x'], 'tz': n2['z'], 'yaw': 0.9, 'pitch': 0.3, 'dist': 3.0, 'pyaw': 0.0}, wait=700)
        await lo(pg)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('sun')")
        n3 = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: r['ts']['sleeping'] and r['ts']['y'] >= 0.45, 25)
        ok('nap.attic.sun_lift', n3['ts']['sleeping'] and n3['ts']['y'] >= 0.45, f"y={n3['ts']['y']} spot={n3['a']['sleepSpot']}")
        await hi(pg)
        await snap(pg, f'{OUT}/nap_attic_sun.png', {'tx': n3['ts']['x'], 'tz': n3['ts']['z'], 'yaw': 0.9, 'pitch': 0.3, 'dist': 2.8, 'pyaw': 0.0}, wait=700)
        # 자는 중 공 던지기 → 즉시 기상 (2층)
        await pg.evaluate("() => window.__WT.taeyangThrowBall(0)")
        w2 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is False and r['idleAct'] != 'sleep', 4)
        ok('throw.attic.wake_from_sleep', w2['sleeping'] is False and w2['idleAct'] != 'sleep' and str(w2['task']).startswith('fetch'), f"idleAct={w2['idleAct']} task={w2['task']}")
        await pg.evaluate("() => window.__WT.taeyangWake()")

        # --- 태양이 용품 코너 스크린샷 (집·이름표·스티커·햇살 방석·밥그릇·간식·공) ---
        await pg.evaluate("() => { const W = window.__WT; W.atticSeed(-19.0, -14.0, 2.4); return true; }")
        await pg.wait_for_timeout(400)
        await snap(pg, f'{DL}/am42_taeyang_house_sign.png', {'tx': -22.2, 'tz': -16.6, 'yaw': 0.74, 'pitch': 0.38, 'dist': 8.2, 'pyaw': 0.5})
        await snap(pg, f'{DL}/am42_taeyang_corner.png', {'tx': -22.4, 'tz': -16.2, 'yaw': 1.24, 'pitch': 0.3, 'dist': 9.5, 'pyaw': 1.5})
        # --- 쉼터 조명 무드 (따뜻한 주황·어둑) ---
        await snap(pg, f'{OUT}/shelter_wide.png', {'tx': 0, 'tz': -13, 'yaw': 0.0, 'pitch': 0.32, 'dist': 11.5, 'pyaw': 0.0})
        await lo(pg)

        # --- 코타츠 6자리 앉기 ---
        kot = await pg.evaluate("() => window.__WT.atticKotatsu()")
        seat = kot['seatIdx'][0]
        await pg.evaluate("(s) => window.__WT.atticPoseToggle('cushion', s)", seat)
        await pg.wait_for_timeout(500)
        rp = await pg.evaluate("() => ({ pose: window.__WT.state.roomPose, ci: window.__WT.state._atticCushionIdx })")
        ok('kotatsu.seat_sit', rp['pose'] == 'cushion' and rp['ci'] == seat, f'seat={seat} rp={rp}')
        await pg.evaluate("(s) => window.__WT.atticPoseToggle('cushion', s)", seat)
        await pg.wait_for_timeout(300)

        # --- 침대 눕기 3/4 시점 ---
        await pg.evaluate("() => window.__WT.atticPoseToggle('bed', 1)")
        await pg.wait_for_timeout(600)
        bv = await pg.evaluate("() => ({ yaw: +window.__WT.view.yaw.toFixed(2), pitch: +window.__WT.view.pitch.toFixed(2), dist: +window.__WT.view.dist.toFixed(1), pose: window.__WT.state.roomPose })")
        ok('bed.view_3_4', bv['pose'] == 'bed' and abs(bv['yaw'] + 0.74) < 0.05, bv)
        await hi(pg); await pg.wait_for_timeout(600)
        await pg.screenshot(path=f'{DL}/am42_attic_bed_view.png')
        await lo(pg)
        await pg.evaluate("() => window.__WT.atticPoseToggle('bed', 1)")
        await pg.wait_for_timeout(300)

        # --- 노래방 모달 ---
        await pg.mouse.click(640, 500)
        await pg.evaluate("() => window.__WT.openKaraoke()")
        kk = await poll(lambda: pg.evaluate("() => window.__WT.karaokeState()"), lambda k: k['paused'] is False and k['readyState'] >= 2 and k['t'] > 0.2, 15)
        ok('karaoke.modal_open_video', kk['modalOn'] and kk['open'] and 'tv_cartoon_karaoke.mp4' in (kk['src'] or ''), kk)
        ok('karaoke.carol_paused', kk['carolPaused'] is True, kk)
        ok('karaoke.playing', kk['paused'] is False and kk['readyState'] >= 2, kk)
        await hi(pg); await pg.wait_for_timeout(700)
        await pg.screenshot(path=f'{DL}/am42_karaoke_modal.png')
        await lo(pg)
        await pg.evaluate("() => window.__WT.closeKaraoke()")
        kc = await poll(lambda: pg.evaluate("() => ({ k: window.__WT.karaokeState(), c: window.__WT.atticCarolState() })"), lambda r: r['k']['paused'] is True and r['c']['paused'] is False, 12)
        ok('karaoke.close_pauses_video', kc['k']['modalOn'] is False and kc['k']['paused'] is True, kc['k'])
        ok('karaoke.carol_resumes', kc['c']['want'] is True and kc['c']['paused'] is False, kc['c'])
        # 캐롤 와치독: 강제로 멈춰도 다시 재생
        await pg.evaluate("() => window.__WT.atticCarolForceBreak()")
        cw = await poll(lambda: pg.evaluate("() => window.__WT.atticCarolState()"), lambda c: c['paused'] is False, 16)
        ok('carol.watchdog_recover', cw['paused'] is False and cw['want'] is True, cw)

        # --- 티키타카 간격 ---
        bt = await pg.evaluate("() => window.__WT.officeBanterState()")
        ok('banter.state_present', bt is not None, bt)

        # --- ESN 사무실 인사(웨이브) ---
        await pg.evaluate("() => { const W = window.__WT; W.atticSeed(-14.0, 5.5, 0); return true; }")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => document.getElementById('btn-wave').click()")
        await pg.wait_for_timeout(1500)
        of = await pg.evaluate("() => window.__WT.officeBanterState()")
        line = (of.get('hong') or '') + '|' + (of.get('yoon') or '')
        ok('office.wave_greet', ('오셨습니까' in line or '안녕하십니까' in line) and '아이' not in line and '야' not in line, line)

        # --- 관리자 모드 기기 제한 해제 ---
        adm = await pg.evaluate("() => { const W = window.__WT; return { open: (function(){ try { return W.atticDownOpen ? 'has' : 'no'; } catch(e) { return 'err'; } })() }; }")
        ok('admin.gate_removed', await pg.evaluate("() => { try { return typeof window.__WT.admModalOpen === 'function'; } catch (e) { return false; } }") is True, adm)

        ok('run.no_errors', not errs and not bad, f'errs={errs[:3]} cerrs={cerrs[:3]} bad={bad[:6]}')
        await ctx.close(); await br.close()
        print('\n=== PART B RESULT: PASS %d / FAIL %d ===' % (len(PASS), len(FAIL)), flush=True)
        if FAIL: print('FAILED:', FAIL, flush=True)
        with open('test/am42/qa_local_b.log', 'w') as f:
            f.write('PASS %d FAIL %d\n' % (len(PASS), len(FAIL)) + '\n'.join(PASS) + '\nFAILED: ' + ', '.join(FAIL) + '\n')

asyncio.run(main())
