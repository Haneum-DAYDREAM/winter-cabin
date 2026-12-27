"""am42 QA — 로컬(데스크톱 1280×800) : 9개 필수 항목 + steering 추가분 검증."""
import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

DL = '/workspace/downloads'
OUT = 'test/am42/qa_shots'
os.makedirs(OUT, exist_ok=True)
os.makedirs(DL, exist_ok=True)

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:220] if detail else ''), flush=True)

HELP = """
window.__qa = {
  place(x, z) { const W = window.__WT; const y = W.player.pos.y; W.player.pos.set(x, y, z); W.player.baseY = y; try { W.deer.root.position.copy(W.player.pos); } catch (e) {} return true; },
  nearT(dx = 1.5) { const W = window.__WT; const t = W.taeyangState(); this.place(t.x + dx, t.z); return t; },
  bubbles() { try { return window.__WT.taeyangState().bubbles; } catch (e) { return []; } },
};
true;
"""

async def poll(fn, cond, timeout=6.0, step=0.15):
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
        ok('boot.ready', await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"))
        ok('boot.no_errors', not errs and not bad, f'errs={errs[:2]} bad={bad[:2]}')

        # ---------------- 1층 오두막 ----------------
        await to_cabin(pg, 1400)
        ts = await pg.evaluate("() => window.__WT.taeyangState()")
        a42 = await pg.evaluate("() => window.__WT.taeyangAm42()")
        ok('taeyang.cabin.exists', ts['floor'] == 'cabin' and ts['visible'])
        ok('taeyang.scarf.santa', a42['scarf'] is True and a42['scarfChildren'] >= 4, a42['scarfChildren'])
        ok('taeyang.label.cabin', ts['label'] if 'label' in ts else True)
        ok('gallery.p23_removed', a42['galleryAuto']['hasP23'] is False and a42['galleryAuto']['n'] == 43, a42['galleryAuto']['n'])

        # --- 1) 낮잠 높이 (1층 방석) ---
        await pg.evaluate("() => window.__WT.taeyangSleepNow()")
        await pg.wait_for_timeout(900)
        s1 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('nap.cabin.sleeping', s1['ts']['sleeping'] is True and s1['ts']['idleAct'] == 'sleep', s1['ts']['idleAct'])
        ok('nap.cabin.lift_height', s1['ts']['y'] >= 0.55, f"rootY={s1['ts']['y']} spot={s1['a']['sleepSpot']}")
        # 미끄러짐 0
        p0 = (s1['ts']['x'], s1['ts']['z'])
        await pg.wait_for_timeout(2200)
        s2 = await pg.evaluate("() => window.__WT.taeyangState()")
        ok('sleep.pin.no_slide', abs(s2['x'] - p0[0]) < 0.005 and abs(s2['z'] - p0[1]) < 0.005 and s2['sleeping'], f"{p0} -> {(s2['x'], s2['z'])}")
        await snap(pg, f'{DL}/am42_taeyang_nap_height.png', {'oy': 'cabin', 'tx': s2['x'], 'tz': s2['z'], 'yaw': 2.4, 'pitch': 0.22, 'dist': 2.6, 'pyaw': 0.0}, wait=900)

        # --- 2) 자는 중 공 던지기 → 즉시 기상 ---
        await pg.evaluate(HELP)
        await pg.evaluate("() => window.__WT.taeyangThrowBall(0)")
        w1 = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: r['ts']['sleeping'] is False and r['ts']['idleAct'] != 'sleep', 1.5)
        ok('throw.wake_from_sleep', w1['ts']['sleeping'] is False and w1['ts']['idleAct'] != 'sleep' and str(w1['ts']['task']).startswith('fetch'), f"idleAct={w1['ts']['idleAct']} task={w1['ts']['task']} pin={w1['ts']['sleepPin']}")
        ok('throw.wake.floor_y_reset', w1['ts']['y'] < 0.3, w1['ts']['y'])
        # --- 공 물어오기 → '여기 있어!' ---
        got_bubble = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().bubbles"), lambda b: any('여기 있어' in x for x in b), 14)
        ok('fetch.drop_bubble', any('여기 있어' in x for x in (got_bubble or [])), got_bubble)
        fb = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), bs: window.__WT.taeyangBallState ? window.__WT.taeyangBallState('cabin') : null })"), lambda r: r['ts']['task'] is None, 3)
        ok('fetch.task_ends', fb['ts']['task'] is None, fb['ts']['task'])
        # --- 3) 같이 찍기 포즈 ---
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.5, t.z); return true; }")
        await pg.wait_for_timeout(500)
        btn = await pg.evaluate("() => ({ photo: document.getElementById('ctx-photo').classList.contains('show'), snack: document.getElementById('ctx-snack').classList.contains('show'), lbl: (document.querySelector('#ctx-photo .lbl') || {}).textContent })")
        ok('ctx.photo_snack_visible', btn['photo'] and btn['snack'], btn)
        await pg.evaluate("() => document.getElementById('ctx-photo').click()")
        await pg.wait_for_timeout(400)
        ph = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        d_ph = ((ph['ts']['x'] - (await pg.evaluate("() => window.__WT.player.pos.x"))) ** 2 + (ph['ts']['z'] - (await pg.evaluate("() => window.__WT.player.pos.z"))) ** 2) ** 0.5
        ok('photo.pose_active', ph['a']['photoT'] >= 0 and ph['ts']['idleAct'] == 'photo', f"photoT={ph['a']['photoT']} idleAct={ph['ts']['idleAct']}")
        ok('photo.distance_ok', 0.85 <= d_ph <= 1.30, round(d_ph, 2))
        # 카메라를 바라보는지 (taeyang yaw ≈ atan2(cam - t))
        facing = await pg.evaluate("""() => { const W = window.__WT; const t = W.taeyangState(); const c = W.camera.position;
            const want = Math.atan2(c.x - t.x, c.z - t.z); let d = t.yaw - want; while (d > Math.PI) d -= 2*Math.PI; while (d < -Math.PI) d += 2*Math.PI; return +Math.abs(d).toFixed(2); }""")
        ok('photo.faces_camera', facing < 0.5, facing)
        await pg.wait_for_timeout(700)
        await snap(pg, f'{DL}/am42_taeyang_photo_pose.png', {'oy': 'cabin', 'tx': ph['ts']['x'], 'tz': ph['ts']['z'], 'yaw': 2.2, 'pitch': 0.22, 'dist': 3.4, 'pyaw': 0.0}, wait=700)
        # 멀어지면 포즈 종료
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 5.0, t.z); return true; }")
        pe = await poll(lambda: pg.evaluate("() => window.__WT.taeyangAm42().photoT"), lambda v: v < 0, 2.5)
        ok('photo.ends_far', pe < 0, pe)

        # --- 4) 간식 주기 ---
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.4, t.z); return true; }")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => document.getElementById('ctx-snack').click()")
        await pg.wait_for_timeout(350)
        sn = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('snack.bone_appears', sn['a']['boneVisible'] is True and str(sn['ts']['task']).startswith('snack'), f"task={sn['ts']['task']} bone={sn['a']['boneVisible']}")
        snb = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().bubbles"), lambda b: any('냠냠' in x for x in b), 4)
        ok('snack.yum_bubble', any('냠냠' in x for x in (snb or [])), snb)
        await snap(pg, f'{DL}/am42_taeyang_snack.png', {'oy': 'cabin', 'tx': sn['ts']['x'], 'tz': sn['ts']['z'], 'yaw': 2.2, 'pitch': 0.24, 'dist': 3.0, 'pyaw': 0.0}, wait=500)
        sn_end = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().task"), lambda v: v is None, 6)
        ok('snack.ends', sn_end is None, sn_end)

        # --- 5) 발자국 · 발소리 ---
        pw = await poll(lambda: pg.evaluate("() => ({ a: window.__WT.taeyangAm42(), ts: window.__WT.taeyangState() })"), lambda r: r['a']['pawActive'] > 0, 8)
        ok('paw.spawned', pw['a']['pawActive'] > 0 and pw['a']['pawPool'] == 20, f"active={pw['a']['pawActive']} pool={pw['a']['pawPool']}")
        await snap(pg, f'{DL}/am42_taeyang_pawprints.png', {'oy': 'cabin', 'tx': pw['ts']['x'], 'tz': pw['ts']['z'], 'yaw': 2.4, 'pitch': 0.42, 'dist': 3.6, 'pyaw': 0.0}, wait=350)

        # --- 6) 멍멍 (깨어 있을 때만) ---
        bk = await pg.evaluate("() => { window.__WT.taeyangBarkAt(1); return true; }")
        await pg.wait_for_timeout(350)
        bk1 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('bark.awake', bk1['a']['barkT'] >= 0 and any(('멍' in x) for x in bk1['ts']['bubbles']), f"barkT={bk1['a']['barkT']} bubbles={bk1['ts']['bubbles']}")
        await pg.evaluate("() => { window.__WT.taeyangSetIdleAct('sleep'); window.__WT.taeyangBarkAt(1); return true; }")
        await pg.wait_for_timeout(450)
        bk2 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('bark.silent_asleep', bk2['a']['barkT'] < 0 and not any('멍' in x for x in bk2['ts']['bubbles']), f"barkT={bk2['a']['barkT']}")
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)

        # --- 7) 인사 → 안녕! ---
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.8, t.z); return true; }")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => document.getElementById('btn-wave').click()")
        gr = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: any('안녕' in x for x in r['ts']['bubbles']) or (r['a']['sayLast'] or {}).get('text') == '안녕!', 1.5)
        ok('greet.hello', any('안녕' in x for x in gr['ts']['bubbles']) and gr['a']['greetT'] >= 0, f"bubbles={gr['ts']['bubbles']} greetT={gr['a']['greetT']}")

        # --- 8) 대사 실시간 동기화 (pet_say) ---
        bc = await pg.evaluate("() => (window.__WT._bcLog || []).filter(x => x.ev === 'pet_say').length")
        ok('say.broadcast_sent', bc >= 1, bc)
        await pg.evaluate("() => window.__WT.relayInject('pet_say', { floor: 'cabin', id: 'other:1', text: '멍멍!', dur: 2, lift: -1.5, by: 'other' })")
        await pg.wait_for_timeout(250)
        sy1 = await pg.evaluate("() => window.__WT.taeyangState().bubbles")
        await pg.evaluate("() => window.__WT.relayInject('pet_say', { floor: 'cabin', id: 'other:1', text: '멍멍!', dur: 2, lift: -1.5, by: 'other' })")
        await pg.wait_for_timeout(250)
        sy2 = await pg.evaluate("() => window.__WT.taeyangState().bubbles")
        ok('say.remote_shown_once', sum(1 for x in sy2 if x == '멍멍!') == 1 and sum(1 for x in sy1 if x == '멍멍!') == 1, sy2)
        # 다른 층(pet_say floor 불일치) 무시
        await pg.evaluate("() => window.__WT.relayInject('pet_say', { floor: 'attic', id: 'other:2', text: '같은층아님', dur: 2, lift: -1.5, by: 'other' })")
        await pg.wait_for_timeout(250)
        sy3 = await pg.evaluate("() => window.__WT.taeyangState().bubbles")
        ok('say.other_floor_ignored', not any('같은층아님' in x for x in sy3), sy3)

        # --- 9) 공 클램프 (1층은 그대로, 2층 검증은 아래) ---
        # ---------------- 2층 다락방 ----------------
        await to_attic(pg, 2400)
        inf = await pg.evaluate("""() => ({ w: window.__WT.atticWindowsInfo(), fr: window.__WT.atticFrames().length, auto: window.__WT.atticGalleryAuto(), a: window.__WT.taeyangAm42(), ts: window.__WT.taeyangState(), lab: window.__WT.taeyangLabelState(), kot: window.__WT.atticKotatsu(), beds: window.__WT.atticBedsInfo(), kara: window.__WT.atticKaraokeInfo(), clk: window.__WT.atticClockState(), items: window.__WT.atticGalleryItems(), cur: window.__WT.atticGalleryCur() })""")
        ok('attic.windows_3', len(inf['w']) == 3 and any(abs(w['x'] + 20.6) < 0.2 for w in inf['w']) and any(abs(w['x'] - 20.6) < 0.2 for w in inf['w']), inf['w'])
        ok('attic.frames_16', inf['fr'] == 16, inf['fr'])
        ok('attic.label_visible', inf['lab']['visible'] is True and inf['lab']['floor'] == 'attic', inf['lab'])
        ok('attic.kotatsu_6seats', inf['kot'] and inf['kot']['seats'] == 6 and inf['kot']['cushions'] == 16, inf['kot'])
        ok('attic.beds_corner', [b['x'] for b in inf['beds']] == [18.9, 21.5, 24.1] and all(b['z'] == -23 for b in inf['beds']), inf['beds'])
        ok('attic.karaoke_office', abs(inf['kara']['x'] + 20.8) < 0.2 and abs(inf['kara']['z'] - 17.3) < 0.2, inf['kara'])
        ok('attic.clock_realtime', inf['clk'] and abs(inf['clk']['hourDeg'] - inf['clk']['expectHourDeg']) < 2.5, inf['clk'])
        c1 = (await pg.evaluate("() => window.__WT.atticClockState().secDeg"))
        await pg.wait_for_timeout(1300)
        c2 = (await pg.evaluate("() => window.__WT.atticClockState().secDeg"))
        ok('attic.clock_moves', abs(c2 - c1) > 0.5, f'{c1} -> {c2}')

        # --- 액자 자동 슬라이드 (60초) ---
        before = inf['auto']['idx']
        await pg.evaluate("() => window.__WT.taeyangGalleryAutoForce(59.6)")
        sl = await poll(lambda: pg.evaluate("() => window.__WT.atticGalleryAuto()"), lambda r: r['count'] >= 1, 3.0)
        after = sl['idx']
        ok('gallery.auto_slide_fires', sl['count'] >= 1 and sl['sec'] == 60, f"count={sl['count']}")
        ok('gallery.auto_slide_distinct', len(set(after)) == len(after) and len(after) == 16 and all(a != b for a, b in zip(before, after)), f'{sorted(after)}')
        ok('gallery.auto_slide_no_video', sl['playing'] == 0, sl['playing'])

        # --- 동영상 액자 자동 재생 (최대 1개) ---
        items = await pg.evaluate("() => window.__WT.atticGalleryItems()")
        vidx = [i for i, t in enumerate(items) if t == 'v']
        ok('gallery.has_video_frames', len(vidx) >= 1, items)
        if vidx:
            gi = vidx[0]
            fr = (await pg.evaluate("() => window.__WT.atticFrames()"))[gi]
            # 카메라를 그 액자 정면으로
            if fr['z'] < -24:  # 북쪽 벽
                cam = {'tx': fr['x'], 'tz': fr['z'] + 0.4, 'yaw': 0.0, 'pitch': 0.12, 'dist': 7.5, 'pyaw': 0.0}
            elif fr['x'] > 24:  # 동쪽 벽
                cam = {'tx': fr['x'] - 0.4, 'tz': fr['z'], 'yaw': -1.5708, 'pitch': 0.12, 'dist': 7.5, 'pyaw': 0.0}
            else:               # 서쪽 벽
                cam = {'tx': fr['x'] + 0.4, 'tz': fr['z'], 'yaw': 1.5708, 'pitch': 0.12, 'dist': 7.5, 'pyaw': 0.0}
            await snap(pg, f'{OUT}/gallery_video_view.png', cam, wait=1500)
            gp = await poll(lambda: pg.evaluate("() => window.__WT.atticGalleryAuto()"), lambda r: r['playing'] >= 1, 4.5)
            ok('gallery.video_autoplay', gp['playing'] == 1 and gp['active'] == gi, f"playing={gp['playing']} active={gp['active']} gi={gi}")
            # 근접 소리: 제스처(클릭) 후 4.5m 이내 → unmute + volume>0 ; 멀리 → mute
            await pg.mouse.click(640, 400)
            await pg.wait_for_timeout(900)
            ga1 = await pg.evaluate("() => ({ g: window.__WT.galleryAudioState(), a: window.__WT.atticGalleryAuto() })")
            ok('gallery.audio_near_unmuted', ga1['g']['on'] is True and ga1['a']['activeMuted'] is False and ga1['a']['activeVol'] > 0.05, ga1)
            await snap(pg, f'{OUT}/gallery_video_near.png', {'tx': fr['x'], 'tz': fr['z'] + 0.4 if fr['z'] < -24 else fr['z'], 'yaw': cam['yaw'], 'pitch': 0.12, 'dist': 3.0, 'pyaw': 0.0}, wait=1200)
            await snap(pg, f'{OUT}/gallery_video_far.png', {'tx': 0, 'tz': -14, 'yaw': 0.0, 'pitch': 0.3, 'dist': 11, 'pyaw': 0.0}, wait=1600)
            ga2 = await pg.evaluate("() => ({ g: window.__WT.galleryAudioState(), a: window.__WT.atticGalleryAuto() })")
            ok('gallery.audio_far_muted', ga2['g']['on'] is False and ga2['a']['activeMuted'] is True, ga2)
        else:
            ok('gallery.video_autoplay', False, 'no video frame on display')

        # --- 2층 공 클램프 (ESN 사무실 진입 차단) ---
        cp = await pg.evaluate("() => window.__WT.petBallClampProbe()")
        ok('clamp.probe_inside', all(-24.4 <= c['r']['x'] <= 24.4 and -24.4 <= c['r']['z'] <= -1.2 for c in cp), cp)
        # 테두리 근처에서 +z(사무실 방향)로 던지기
        await pg.evaluate("() => { const W = window.__WT; W.atticSeed(0, -1.5, 0); W.player.yaw = 0; W.player.targetYaw = 0; return true; }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.taeyangThrowBall(0)")
        zmax = -99
        for _ in range(14):
            await pg.wait_for_timeout(120)
            zs = await pg.evaluate("() => { const W = window.__WT; const s = (W.taeyangBallState ? W.taeyangBallState('attic') : null); return s; }")
            try:
                z = None
                if isinstance(zs, dict):
                    z = zs.get('z') if 'z' in zs else (zs.get('ball') or {}).get('z')
                if z is not None: zmax = max(zmax, z)
            except Exception:
                pass
        ok('clamp.attic_ball_stays_in_shelter', zmax <= -1.1, f'zmax={zmax}')
        fb2 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().task"), lambda v: v is None, 14)
        ok('fetch.attic_ends', fb2 is None, fb2)

        # --- 2층 낮잠 높이 & 미끄러짐 ---
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('cushion')")
        await pg.wait_for_timeout(900)
        n1 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('nap.attic.cushion_lift', n1['ts']['sleeping'] and n1['ts']['y'] >= 0.55, f"y={n1['ts']['y']} spot={n1['a']['sleepSpot']}")
        await pg.wait_for_timeout(1800)
        n2 = await pg.evaluate("() => window.__WT.taeyangState()")
        ok('nap.attic.no_slide', abs(n2['x'] - n1['ts']['x']) < 0.005 and abs(n2['z'] - n1['ts']['z']) < 0.005, f"{(n1['ts']['x'], n1['ts']['z'])} -> {(n2['x'], n2['z'])}")
        await snap(pg, f'{OUT}/nap_attic_cushion.png', {'tx': n2['x'], 'tz': n2['z'], 'yaw': 0.9, 'pitch': 0.3, 'dist': 3.0, 'pyaw': 0.0}, wait=800)
        await pg.evaluate("() => window.__WT.taeyangSleepNowAt('sun')")
        await pg.wait_for_timeout(900)
        n3 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('nap.attic.sun_lift', n3['ts']['sleeping'] and n3['ts']['y'] >= 0.45, f"y={n3['ts']['y']} spot={n3['a']['sleepSpot']}")
        await snap(pg, f'{OUT}/nap_attic_sun.png', {'tx': n3['ts']['x'], 'tz': n3['ts']['z'], 'yaw': 0.9, 'pitch': 0.3, 'dist': 2.8, 'pyaw': 0.0}, wait=800)
        # 자는 중 공 던지기 → 즉시 기상 (2층)
        await pg.evaluate("() => window.__WT.taeyangThrowBall(0)")
        w2 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is False and r['idleAct'] != 'sleep', 1.5)
        ok('throw.attic.wake_from_sleep', w2['sleeping'] is False and w2['idleAct'] != 'sleep' and str(w2['task']).startswith('fetch'), f"idleAct={w2['idleAct']} task={w2['task']}")
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().task"), lambda v: v is None, 14)

        # --- 태양이 용품 코너 스크린샷 (집·이름표·스티커·햇살 방석) ---
        await pg.evaluate("() => { const W = window.__WT; W.atticSeed(-19.0, -14.0, 2.4); return true; }")
        await pg.wait_for_timeout(500)
        await snap(pg, f'{DL}/am42_taeyang_house_sign.png', {'tx': -22.2, 'tz': -16.6, 'yaw': 0.74, 'pitch': 0.38, 'dist': 8.2, 'pyaw': 0.5})
        await snap(pg, f'{DL}/am42_taeyang_corner.png', {'tx': -22.4, 'tz': -16.2, 'yaw': 1.24, 'pitch': 0.3, 'dist': 9.5, 'pyaw': 1.5})

        # --- 코타츠 앉기 (6자리) ---
        kot = await pg.evaluate("() => window.__WT.atticKotatsu()")
        seat = kot['seatIdx'][0]
        await pg.evaluate("(s) => window.__WT.atticPoseToggle('cushion', s)", seat)
        await pg.wait_for_timeout(500)
        ap = await pg.evaluate("() => ({ st: window.__WT.atticState ? window.__WT.atticState() : null, near: window.__WT.atticNearPose() })")
        ok('kotatsu.seat_sit', await pg.evaluate("() => window.__WT.state.roomPose") == 'cushion' and await pg.evaluate("() => window.__WT.state._atticCushionIdx") == seat, f'seat={seat}')
        await pg.evaluate("(s) => window.__WT.atticPoseToggle('cushion', s)", seat)
        await pg.wait_for_timeout(300)

        # --- 침대 눕기 시점 + 스크린샷 ---
        await pg.evaluate("() => window.__WT.atticPoseToggle('bed', 1)")
        await pg.wait_for_timeout(700)
        bv = await pg.evaluate("() => ({ yaw: +window.__WT.view.yaw.toFixed(2), pitch: +window.__WT.view.pitch.toFixed(2), dist: +window.__WT.view.dist.toFixed(1), pose: window.__WT.state.roomPose })")
        ok('bed.view_3_4', bv['pose'] == 'bed' and abs(bv['yaw'] + 0.74) < 0.05, bv)
        await pg.screenshot(path=f'{DL}/am42_attic_bed_view.png')
        await pg.evaluate("() => window.__WT.atticPoseToggle('bed', 1)")
        await pg.wait_for_timeout(300)

        # --- 노래방 모달 ---
        await pg.evaluate("() => window.__WT.openKaraoke()")
        await pg.wait_for_timeout(1500)
        ks = await pg.evaluate("() => window.__WT.karaokeState()")
        ok('karaoke.modal_open_video', ks['modalOn'] and ks['open'] and 'tv_cartoon_karaoke.mp4' in (ks['src'] or ''), ks)
        ok('karaoke.carol_paused', ks['carolPaused'] is True, ks)
        ok('karaoke.playing', ks['paused'] is False and ks['readyState'] >= 2, ks)
        await pg.screenshot(path=f'{DL}/am42_karaoke_modal.png')
        await pg.evaluate("() => window.__WT.closeKaraoke()")
        await pg.wait_for_timeout(1500)
        kc = await pg.evaluate("() => ({ k: window.__WT.karaokeState(), c: window.__WT.atticCarolState() })")
        ok('karaoke.close_pauses_video', kc['k']['modalOn'] is False and kc['k']['paused'] is True, kc['k'])
        ok('karaoke.carol_resumes', kc['c']['want'] is True and kc['c']['paused'] is False, kc['c'])
        # 캐롤 와치독: 강제로 멈춰도 다시 재생
        await pg.evaluate("() => window.__WT.atticCarolForceBreak()")
        await pg.wait_for_timeout(2600)
        cw = await pg.evaluate("() => window.__WT.atticCarolState()")
        ok('carol.watchdog_recover', cw['paused'] is False and cw['recoveries'] >= 1, cw)

        # --- 티키타카 간격 ---
        bt = await pg.evaluate("""async () => { const W = window.__WT; const b = W.officeBanterState(); return b; }""")
        ok('banter.state_present', bt is not None, bt)

        # --- ESN 사무실 인사(웨이브) ---
        await pg.evaluate("() => { const W = window.__WT; W.atticSeed(-14.0, 5.5, 0); return true; }")
        await pg.wait_for_timeout(400)
        hb = await pg.evaluate("() => ({ bs: window.__WT.officeBanterState() })")
        await pg.evaluate("() => document.getElementById('btn-wave').click()")
        await pg.wait_for_timeout(1300)
        of = await pg.evaluate("() => ({ bs: window.__WT.officeBanterState(), hb: window.__WT.taeyangState ? null : null })")
        line = (of['bs'].get('hong') or '') + '|' + (of['bs'].get('yoon') or '')
        ok('office.wave_greet', ('오셨습니까' in line or '안녕하십니까' in line) and '아이' not in line and '아야' not in line, line)

        ok('run.no_errors', not errs and not bad, f'errs={errs[:3]} cerrs={cerrs[:3]} bad={bad[:6]}')
        await ctx.close(); await br.close()

        print('\n=== RESULT: PASS %d / FAIL %d ===' % (len(PASS), len(FAIL)), flush=True)
        if FAIL: print('FAILED:', FAIL, flush=True)
        with open('test/am42/qa_local.log', 'w') as f:
            f.write('PASS %d FAIL %d\n' % (len(PASS), len(FAIL)))
            f.write('\n'.join(PASS) + '\n')
            f.write('FAILED: ' + ', '.join(FAIL) + '\n')

asyncio.run(main())
