"""am42 QA Part A — 1층 오두막: 낮잠 높이·미끄럼 0·공 던지기 기상·공 물어오기('여기 있어!')·같이 찍기·간식('냠냠!')·발자국·멍멍·인사('안녕!')·대사 동기화."""
import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

DL = '/workspace/downloads'; OUT = 'test/am42/qa_shots'
os.makedirs(OUT, exist_ok=True); os.makedirs(DL, exist_ok=True)
PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:230] if detail else ''), flush=True)

HELP = """
window.__qa = {
  place(x, z) { const W = window.__WT; const y = W.player.pos.y; W.player.pos.set(x, y, z); W.player.baseY = y; try { W.deer.root.position.copy(W.player.pos); } catch (e) {} return true; },
};
true;
"""

async def poll(fn, cond, timeout=30.0, step=0.3):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last

async def hi(pg):
    await pg.evaluate("() => { try { window.__WT.renderer.setPixelRatio(1); } catch (e) {} }")
    await pg.wait_for_timeout(500)
async def lo(pg):
    await pg.evaluate("() => { try { window.__WT.renderer.setPixelRatio(0.35); } catch (e) {} }")
    await pg.wait_for_timeout(200)

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate(HELP)
        ok('boot.ready', await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"))
        ok('boot.no_errors', not errs and not bad, f'errs={errs[:2]} bad={bad[:2]}')
        await lo(pg)
        await to_cabin(pg, 1200)
        await pg.evaluate("() => window.__WT.taeyangWake()")   # 초기 셀프 공 task 정리
        await pg.wait_for_timeout(400)
        ts = await pg.evaluate("() => window.__WT.taeyangState()")
        a42 = await pg.evaluate("() => window.__WT.taeyangAm42()")
        ok('taeyang.cabin.exists', ts['floor'] == 'cabin' and ts['visible'])
        ok('taeyang.scarf.santa', a42['scarf'] is True and a42['scarfChildren'] >= 4, a42['scarfChildren'])
        ok('gallery.p23_removed', a42['galleryAuto']['hasP23'] is False and a42['galleryAuto']['n'] == 43, a42['galleryAuto']['n'])

        # --- 1) 낮잠 높이 (1층 방석) ---
        r = await pg.evaluate("() => window.__WT.taeyangSleepNow()")
        ok('nap.cabin.start', r is True, r)
        s1 = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda x: x['ts']['sleeping'] and x['ts']['y'] >= 0.55, 25)
        ok('nap.cabin.sleeping', s1['ts']['sleeping'] is True and s1['ts']['idleAct'] == 'sleep', s1['ts']['idleAct'])
        ok('nap.cabin.lift_height', s1['ts']['y'] >= 0.55, f"rootY={s1['ts']['y']} spot={s1['a']['sleepSpot']}")
        p0 = (s1['ts']['x'], s1['ts']['z'])
        await pg.wait_for_timeout(2500)
        s2 = await pg.evaluate("() => window.__WT.taeyangState()")
        ok('sleep.pin.no_slide', abs(s2['x'] - p0[0]) < 0.005 and abs(s2['z'] - p0[1]) < 0.005 and s2['sleeping'], f"{p0} -> {(s2['x'], s2['z'])}")
        await hi(pg)
        await snap(pg, f'{DL}/am42_taeyang_nap_height.png', {'oy': 'cabin', 'tx': s2['x'], 'tz': s2['z'], 'yaw': 2.4, 'pitch': 0.22, 'dist': 2.6, 'pyaw': 0.0}, wait=900)
        await lo(pg)

        # --- 2) 자는 중 공 던지기 → 즉시 기상 ---
        await pg.evaluate("() => window.__WT.taeyangThrowBall(0)")
        w1 = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is False and r['idleAct'] != 'sleep', 4)
        ok('throw.wake_from_sleep', w1['sleeping'] is False and w1['idleAct'] != 'sleep' and str(w1['task']).startswith('fetch'), f"idleAct={w1['idleAct']} task={w1['task']} pin={w1['sleepPin']}")
        ok('throw.wake.floor_y_reset', w1['y'] < 0.3, w1['y'])
        # --- 공 물어오기 → '여기 있어!' ---
        got_bubble = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().bubbles"), lambda b: any('여기 있어' in x for x in b), 90)
        ok('fetch.drop_bubble', any('여기 있어' in x for x in (got_bubble or [])), got_bubble)
        fb = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['task'] is None, 30)
        ok('fetch.task_ends', fb['task'] is None, fb['task'])
        bs = await pg.evaluate("() => window.__WT.taeyangBallState()")
        ok('fetch.ball_rest', bs and bs['state'] == 'rest', bs)

        # --- 3) 같이 찍기 포즈 ---
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.5, t.z); return true; }")
        await pg.wait_for_timeout(800)
        btn = await pg.evaluate("() => ({ photo: document.getElementById('ctx-photo').classList.contains('show'), snack: document.getElementById('ctx-snack').classList.contains('show'), lbl: (document.querySelector('#ctx-photo .lbl') || {}).textContent })")
        ok('ctx.photo_snack_visible', btn['photo'] and btn['snack'], btn)
        await pg.evaluate("() => document.getElementById('ctx-photo').click()")
        ph = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: r['a']['photoT'] >= 0 and r['ts']['idleAct'] == 'photo', 4)
        ok('photo.pose_active', ph['a']['photoT'] >= 0 and ph['ts']['idleAct'] == 'photo', f"photoT={ph['a']['photoT']} idleAct={ph['ts']['idleAct']}")
        px = await pg.evaluate("() => window.__WT.player.pos.x"); pz = await pg.evaluate("() => window.__WT.player.pos.z")
        d_ph = ((ph['ts']['x'] - px) ** 2 + (ph['ts']['z'] - pz) ** 2) ** 0.5
        ok('photo.distance_ok', 0.85 <= d_ph <= 1.30, round(d_ph, 2))
        facing = await pg.evaluate("""() => { const W = window.__WT; const t = W.taeyangState(); const c = W.camera.position;
            const want = Math.atan2(c.x - t.x, c.z - t.z); let d = t.yaw - want; while (d > Math.PI) d -= 2*Math.PI; while (d < -Math.PI) d += 2*Math.PI; return +Math.abs(d).toFixed(2); }""")
        ok('photo.faces_camera', facing < 0.5, facing)
        await hi(pg)
        await snap(pg, f'{DL}/am42_taeyang_photo_pose.png', {'oy': 'cabin', 'tx': ph['ts']['x'], 'tz': ph['ts']['z'], 'yaw': 2.2, 'pitch': 0.22, 'dist': 3.4, 'pyaw': 0.0}, wait=700)
        await lo(pg)
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 5.0, t.z); return true; }")
        pe = await poll(lambda: pg.evaluate("() => window.__WT.taeyangAm42().photoT"), lambda v: v < 0, 6)
        ok('photo.ends_far', pe < 0, pe)

        # --- 4) 간식 주기 ---
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.4, t.z); return true; }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => document.getElementById('ctx-snack').click()")
        sn = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: r['a']['boneVisible'] is True and str(r['ts']['task']).startswith('snack'), 5)
        ok('snack.bone_appears', sn['a']['boneVisible'] is True and str(sn['ts']['task']).startswith('snack'), f"task={sn['ts']['task']} bone={sn['a']['boneVisible']}")
        snb = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().bubbles"), lambda b: any('냠냠' in x for x in b), 30)
        ok('snack.yum_bubble', any('냠냠' in x for x in (snb or [])), snb)
        await hi(pg)
        await snap(pg, f'{DL}/am42_taeyang_snack.png', {'oy': 'cabin', 'tx': sn['ts']['x'], 'tz': sn['ts']['z'], 'yaw': 2.2, 'pitch': 0.24, 'dist': 3.0, 'pyaw': 0.0}, wait=400)
        await lo(pg)
        sn_end = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().task"), lambda v: v is None, 45)
        ok('snack.ends', sn_end is None, sn_end)

        # --- 5) 발자국 ---
        pw = await poll(lambda: pg.evaluate("() => ({ a: window.__WT.taeyangAm42(), ts: window.__WT.taeyangState() })"), lambda r: r['a']['pawActive'] > 0, 40)
        ok('paw.spawned', pw['a']['pawActive'] > 0 and pw['a']['pawPool'] == 20, f"active={pw['a']['pawActive']} pool={pw['a']['pawPool']}")
        await hi(pg)
        await snap(pg, f'{DL}/am42_taeyang_pawprints.png', {'oy': 'cabin', 'tx': pw['ts']['x'], 'tz': pw['ts']['z'], 'yaw': 2.4, 'pitch': 0.42, 'dist': 3.6, 'pyaw': 0.0}, wait=300)
        await lo(pg)

        # --- 6) 멍멍 (깨어 있을 때만) ---
        await pg.evaluate("() => window.__WT.taeyangBarkAt(1)")
        bk1 = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: r['a']['barkT'] >= 0, 6)
        ok('bark.awake', bk1['a']['barkT'] >= 0 and any(('멍' in x) for x in bk1['ts']['bubbles']), f"barkT={bk1['a']['barkT']} bubbles={bk1['ts']['bubbles']}")
        await poll(lambda: pg.evaluate("() => window.__WT.taeyangAm42().barkT"), lambda v: v < 0, 25)   # 짖기 모션 끝날 때까지
        await pg.evaluate("() => { window.__WT.taeyangSetIdleAct('sleep'); window.__WT.taeyangBarkAt(1); return true; }")
        await pg.wait_for_timeout(2500)
        bk2 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('bark.silent_asleep', bk2['a']['barkT'] < 0 and not any('멍' in x for x in bk2['ts']['bubbles']), f"barkT={bk2['a']['barkT']} bubbles={bk2['ts']['bubbles']}")
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(600)

        # --- 7) 인사 → 안녕! ---
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.8, t.z); return true; }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => document.getElementById('btn-wave').click()")
        gr = await poll(lambda: pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })"), lambda r: any('안녕' in x for x in r['ts']['bubbles']) or (r['a']['sayLast'] or {}).get('text') == '안녕!', 4)
        ok('greet.hello', any('안녕' in x for x in gr['ts']['bubbles']) and gr['a']['greetT'] >= 0, f"bubbles={gr['ts']['bubbles']} greetT={gr['a']['greetT']}")

        # --- 8) 대사 실시간 동기화 ---
        bc = await pg.evaluate("() => (window.__WT._bcLog || []).filter(x => x.ev === 'pet_say').map(x => x.p.text)")
        ok('say.broadcast_sent', len(bc) >= 1 and any('안녕' in t for t in bc), bc[:6])
        await pg.evaluate("() => window.__WT.relayInject('pet_say', { floor: 'cabin', id: 'other:1', text: '멍멍!', dur: 2, lift: -1.5, by: 'other' })")
        await pg.wait_for_timeout(400)
        sy1 = await pg.evaluate("() => window.__WT.taeyangState().bubbles")
        await pg.evaluate("() => window.__WT.relayInject('pet_say', { floor: 'cabin', id: 'other:1', text: '멍멍!', dur: 2, lift: -1.5, by: 'other' })")
        await pg.wait_for_timeout(400)
        sy2 = await pg.evaluate("() => window.__WT.taeyangState().bubbles")
        ok('say.remote_shown_once', sum(1 for x in sy2 if x == '멍멍!') == 1 and sum(1 for x in sy1 if x == '멍멍!') == 1, sy2)
        await pg.evaluate("() => window.__WT.relayInject('pet_say', { floor: 'attic', id: 'other:2', text: '같은층아님', dur: 2, lift: -1.5, by: 'other' })")
        await pg.wait_for_timeout(400)
        sy3 = await pg.evaluate("() => window.__WT.taeyangState().bubbles")
        ok('say.other_floor_ignored', not any('같은층아님' in x for x in sy3), sy3)

        ok('run.no_errors', not errs and not bad, f'errs={errs[:3]} cerrs={cerrs[:3]} bad={bad[:6]}')
        await ctx.close(); await br.close()
        print('\n=== PART A RESULT: PASS %d / FAIL %d ===' % (len(PASS), len(FAIL)), flush=True)
        if FAIL: print('FAILED:', FAIL, flush=True)
        with open('test/am42/qa_local_a.log', 'w') as f:
            f.write('PASS %d FAIL %d\n' % (len(PASS), len(FAIL)) + '\n'.join(PASS) + '\nFAILED: ' + ', '.join(FAIL) + '\n')

asyncio.run(main())
