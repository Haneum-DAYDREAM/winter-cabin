"""am43 QA (1/3) — 부팅 · 1층: 발소리 볼륨 · 간식 연출(옵션 2) · 낮잠 방향/중앙"""
import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:240] if detail else ''), flush=True)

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
        ok('boot.ready', await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"))
        ok('boot.no_errors', not errs and not bad, f'errs={errs[:2]} bad={bad[:2]}')

        await to_cabin(pg, 1500)
        a = await pg.evaluate("() => ({ pawVol: window.__WT.pawSfxVol(), am42: window.__WT.taeyangAm42(), ts: window.__WT.taeyangState() })")
        ok('#1 paw.vol_half', a['pawVol'] == 0.5, a['pawVol'])
        ok('#1 paw.pool20_kept', a['am42']['pawPool'] == 20, a['am42']['pawPool'])

        # ---- #2 간식 주기 (옵션 2: 뼈다귀 없음 · 손 내밀기 + 냠냠 + 하트/반짝임 + 꼬리) ----
        await pg.evaluate("() => { const W = window.__WT; const t = W.taeyangState(); window.__qa.place(t.x + 1.7, t.z + 0.3); }")
        await pg.wait_for_timeout(700)
        shown = await pg.evaluate("() => ({ snack: document.getElementById('ctx-snack').classList.contains('show'), lbl: (document.querySelector('#ctx-snack .lbl') || {}).textContent })")
        ok('#2 snack.button_visible', shown['snack'], shown)
        await pg.evaluate("() => document.getElementById('ctx-snack').click()")
        await pg.wait_for_timeout(400)
        s0 = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42(), feed: window.__WT.taeyangFeed() })")
        ok('#2 snack.task_started', str(s0['ts'].get('task', '')).startswith('snack'), s0['ts'].get('task'))
        ok('#2 snack.feed_anim', s0['feed'] > 0, s0['feed'])
        ok('#2 snack.no_bone', s0['a']['boneVisible'] is False, s0['a'])
        # 냠냠 말풍선 + 뼈다귀 여전히 없음 + 하트
        bub = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().bubbles"), lambda b: any('냠냠' in x for x in (b or [])), 40)
        ok('#2 snack.eat_bubble', any('냠냠' in x for x in (bub or [])), bub)
        mid = await pg.evaluate("() => ({ a: window.__WT.taeyangAm42(), ts: window.__WT.taeyangState() })")
        ok('#2 snack.no_bone_while_eating', mid['a']['boneVisible'] is False and mid['a']['snackVis'] == 0, f"bone={mid['a']['boneVisible']} snackVis={mid['a']['snackVis']}")
        ok('#2 snack.pose_eat', str(mid['ts'].get('task', '')).find('eat') >= 0, mid['ts'].get('task'))
        end = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState().task"), lambda v: v is None, 80, 0.4)
        ok('#2 snack.task_ends', end is None, end)
        endst = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), a: window.__WT.taeyangAm42() })")
        ok('#2 snack.ends_wag', endst['ts'].get('idleAct') == 'wag', endst['ts'].get('idleAct'))
        ok('#2 snack.no_bone_after', endst['a']['boneVisible'] is False, endst['a']['boneVisible'])

        # ---- #10 1층 낮잠: 방 안쪽(오두막 중앙) 보고 방석 정중앙 ----
        for _ in range(4):
            if await pg.evaluate("() => window.__WT.taeyangSleepNow()"): break
            await pg.wait_for_timeout(600)
        ts = await poll(lambda: pg.evaluate("() => window.__WT.taeyangState()"), lambda r: r['sleeping'] is True, 12)
        import math
        want = await pg.evaluate("(t) => window.__WT.taeyangNapFaceYaw(t.x, t.z)", ts)
        dyaw = abs(((ts['yaw'] - want + math.pi) % (2 * math.pi)) - math.pi)
        _ex = 15.2 + math.sin(ts['yaw']) * 0.44 - math.cos(ts['yaw']) * 0.265; _ez = -9.15 + math.cos(ts['yaw']) * 0.44 + math.sin(ts['yaw']) * 0.265
        ok('#10 cabin.nap_center', ts.get('sleepSpot') == 'cushion' and abs(ts['x'] - _ex) < 0.02 and abs(ts['z'] - _ez) < 0.02, f"x={ts['x']} z={ts['z']} exp=({_ex:.2f},{_ez:.2f}) spot={ts.get('sleepSpot')} pin={ts.get('sleepPin')}")
        ok('#10 cabin.nap_faces_room', dyaw < 0.08, f"yaw={round(ts['yaw'],2)} want={round(want,2)}")
        print('SUCCESS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        print('errs', errs[:4], 'cerrs', cerrs[:2], 'bad', bad[:4], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
