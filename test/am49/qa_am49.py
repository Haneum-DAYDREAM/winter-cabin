import sys, asyncio, json, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am49')
from am49_util import *
OWNER = 'omxdw1bhwqkcvsr26'
RES = {}
FAILS = []

def chk(cond, label):
    ok = all(cond.values()) if isinstance(cond, dict) else bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(cond, ensure_ascii=False)[:500]), flush=True)
    if not ok: FAILS.append(label)
    return ok

async def step(pg, n=30, dt=1/30):
    await pg.evaluate("([n, dt]) => window.__WT.debugStep(n, dt)", [n, dt])

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1000)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1500)

        # ---------- static checks ----------
        src = open(f'{ROOT}/main.js', encoding='utf-8').read()
        html = open(f'{ROOT}/index.html', encoding='utf-8').read()
        wsrc = open(f'{ROOT}/world.js', encoding='utf-8').read()
        st = {'verMain': 'main.js?v=20261228am49' in html, 'verWorld': "world.js?v=20261228am49" in src,
              'snackBite': 'ATTIC_SNACK_BITES' in src, 'hagenLine': '하겐다즈 드신 건 아니죠?' in src,
              'frameLs': 'wc_seen_frame_toast_v1' in src, 'heartPoly': 'SD_HEART_POLY' in src,
              'deskNew': "_mkStaffDesk(12.5, 5.1, '영업팀', 'pacman')" in wsrc and "_mkStaffDesk(16.4, 6.9, '기획팀', 'tetris')" in wsrc}
        RES['static'] = st
        chk(st, 'static: am49 version · new code present')

        # ---------- 1) snack corner ----------
        sn = await pg.evaluate("""() => { const W = window.__WT; const s = W.world.atticSnackCorner; const cols = W.atticColliders().filter(c => c.type==='circle' && Math.abs(c.x - s.pos.x) < 0.05 && Math.abs(c.z - s.pos.z) < 0.05);
           const g = s.group; g.updateMatrixWorld(true);
           let meshes = 0; g.traverse(o => { if (o.isMesh) meshes++; });
           return { pos: [s.pos.x, s.pos.y, s.pos.z], top: s.top, meshes, collider: cols[0] || null }; }""")
        RES['snack'] = sn
        chk({'exists': sn['meshes'] > 60, 'pos': abs(sn['pos'][0] - 14.85) < 0.01 and abs(sn['pos'][2] - (-24.88)) < 0.05,
             'collider': sn['collider'] is not None and abs(sn['collider']['r'] - 1.06) < 0.01}, 'snack: round table group · collider r=1.06 (%d meshes)' % sn['meshes'])
        pool = await pg.evaluate("() => window.__WT.snackBitePool()")
        RES['snackPool'] = pool
        names = ' '.join(b['n'] for b in pool)
        chk({'n': len(pool) >= 8, 'noBungeo': '붕어빵' not in names, 'hasSnack': ('과자' in names or '스낵' in names),
             'hasCookie': '쿠키' in names, 'hasMacaron': '마카롱' in names, 'hasDonut': '도넛' in names,
             'hasCake': '딸기' in names and '케이크' in names, 'hasMarsh': '마시멜로' in names}, 'snack pool: 과자·쿠키 중심 + 마카롱·도넛·딸기 케이크·마시멜로 (붕어빵 없음)')
        bites = []
        for i in range(24):
            b = await pg.evaluate("() => ({ b: window.__WT.snackBite(), toast: document.getElementById('toast').textContent })")
            bites.append(b)
        uniq = sorted(set(b['b']['n'] for b in bites))
        RES['snackBites'] = {'uniq': uniq, 'sample': bites[:3]}
        chk({'uniq': len(uniq) >= 7, 'toastNamed': all(b['b']['n'] in b['toast'] for b in bites)}, 'snackBite: random pool rotates (%d kinds/24), toast names the item' % len(uniq))

        # tap test via real handleTap raycast
        await pg.evaluate("() => { const W = window.__WT; W.atticSeed(14.85, -22.3, Math.PI); W.view.yaw = 0; W.view.pitch = 0.36; W.view.dist = 6.0; }")
        await step(pg, 60, 1/30)
        pt = await pg.evaluate("""() => { const W = window.__WT; const cam = W.camera; const r = W.renderer.domElement.getBoundingClientRect();
            const V = cam.position.constructor; const v = new V(14.85, 220.95, -24.88); v.project(cam);
            return { x: Math.round((v.x*0.5+0.5)*r.width), y: Math.round((-v.y*0.5+0.5)*r.height), w: r.width, h: r.height, cam: cam.position.toArray().map(q=>+q.toFixed(2)) }; }""")
        await pg.evaluate("() => { document.getElementById('toast').textContent = ''; }")
        await pg.evaluate("(pt) => window.__WT.tapAt(pt.x, pt.y)", pt)
        await pg.wait_for_timeout(300)
        ttext = await pg.evaluate("() => document.getElementById('toast').textContent")
        RES['snackTap'] = {'pt': pt, 'toast': ttext}
        print('TAP', json.dumps(RES['snackTap'], ensure_ascii=False), flush=True)
        chk({'toast': any(b['n'] in ttext for b in pool)}, 'snack tap (3D raycast) → random snack toast')

        # ---------- 4) desks + colliders + inspect ----------
        dsk = await pg.evaluate("""() => { const W = window.__WT; const ds = W.attDesks(); const c = W.atticColliders();
            const boxes = c.filter(o => o.type === 'box' && o.x > 8 && o.x < 20 && o.z < 12);
            const chairs = c.filter(o => o.type === 'circle' && o.x > 10 && o.x < 20 && o.z < 12 && Math.abs(o.r - 0.5) < 0.001);
            return { desks: ds, boxes, chairs }; }""")
        RES['desks'] = dsk
        chk({'d1': [d['x'] for d in dsk['desks']] == [12.5, 16.4] and [d['z'] for d in dsk['desks']] == [5.1, 6.9],
             'box1': any(abs(b['x'] - 12.5) < 0.01 and abs(b['z'] - 5.1) < 0.01 and abs(b['hw'] - 0.68) < 0.01 and abs(b['hd'] - 1.5) < 0.01 for b in dsk['boxes']),
             'box2': any(abs(b['x'] - 16.4) < 0.01 and abs(b['z'] - 6.9) < 0.01 for b in dsk['boxes']),
             'chair1': any(abs(q['x'] - 13.65) < 0.01 and abs(q['z'] - 5.1) < 0.01 for q in dsk['chairs']),
             'chair2': any(abs(q['x'] - 17.55) < 0.01 and abs(q['z'] - 6.9) < 0.01 for q in dsk['chairs'])},
            'desks: moved to (12.5,5.1)·(16.4,6.9) with matching colliders & chair circles')

        orient = await pg.evaluate("""() => { const W = window.__WT; const ms = W.world.atticOfficeMonitors || [];
            return ms.map(m => { const n = m.scr.getWorldDirection(new (W.camera.position.constructor)()); return { kind: m.kind, deskX: m.deskX, deskZ: m.deskZ, nx: +n.x.toFixed(2), nz: +n.z.toFixed(2) }; }); }""")
        RES['monOrient'] = orient
        chk({'two': len(orient) == 2, 'faceEast': all(o['nx'] > 0.95 for o in orient),
             'pos': any(abs(o['deskX'] - 12.5) < 0.01 for o in orient) and any(abs(o['deskX'] - 16.4) < 0.01 for o in orient)},
            'monitors: pacman/tetris screens still face east at new desks')

        # settle welcome with debugStep
        await pg.evaluate("() => window.__WT.atticSeed(0.0, 8.0, Math.PI)")
        for i in range(30):
            hs = await pg.evaluate("() => window.__WT.hongState()")
            ys = await pg.evaluate("() => window.__WT.yoonState()")
            if hs.get('state') == 'idle' and ys.get('state') in ('idle', 'wander', 'wanderLook'):
                break
            await step(pg, 45, 1/30)
        print('welcome settled', hs.get('state'), ys.get('state'), flush=True)
        # zone: out → in
        await pg.evaluate("() => window.__WT.atticSeed(1.0, 10.0, Math.PI)"); await step(pg, 20, 1/30)
        await pg.evaluate("() => window.__WT.atticSeed(12.5, 8.1, Math.PI)"); await step(pg, 10, 1/30)
        st0 = await pg.evaluate("() => window.__WT.officeInspectState()")
        print('inspect after zone enter', json.dumps(st0, ensure_ascii=False)[:300], flush=True)
        done = None; targets = []
        for i in range(70):
            await pg.wait_for_timeout(300)
            await step(pg, 45, 1/30)     # 1.5 s game time per loop
            s = await pg.evaluate("() => window.__WT.officeInspectState()")
            if s.get('state') == 'monitorWalk' and s.get('target'):
                targets.append(list(s['target']))
            if s.get('inspectSaid', 0) > 0 and s.get('state') in ('monitorLook', 'return'):
                done = s; break
        RES['inspect'] = {'afterEnter': st0, 'final': done, 'targetsSeen': sorted(set(map(tuple, targets)))}
        print('INSPECT final', json.dumps(done, ensure_ascii=False)[:500] if done else None, flush=True)
        near = False
        if done:
            px_, pz_ = done['pos']
            near = (abs(px_ - 14.75) < 0.8 and abs(pz_ - 5.1) < 0.8) or (abs(px_ - 18.65) < 0.8 and abs(pz_ - 6.9) < 0.8)
        chk({'zoneTriggered': (done or {}).get('triggers', 0) > 0, 'said': (done or {}).get('inspectSaid', 0) > 0, 'targetNewDesk': near or any(abs(t[0] - 14.75) < 0.01 or abs(t[0] - 18.65) < 0.01 for t in targets)},
            'monitor inspect sitcom: zone trigger → yoon walks to new desk monitor (x+2.25) → "넵, 잘 하고 있습니다!"')
        # second desk: let yoon return idle, then trigger again until the OTHER desk target shows up
        all_t = set(tuple(t) for t in targets)
        for cyc in range(6):
            for i in range(40):
                await step(pg, 45, 1/30)
                s = await pg.evaluate("() => window.__WT.officeInspectState()")
                if s['state'] == 'idle' and not s['banterActive']: break
            await pg.wait_for_timeout(1200)
            await pg.evaluate("() => window.__WT.officeInspect()")
            hit = None
            for k in range(40):
                await pg.wait_for_timeout(250)
                await step(pg, 45, 1/30)
                s = await pg.evaluate("() => window.__WT.officeInspectState()")
                if s['state'] == 'monitorWalk' and s.get('target'):
                    all_t.add(tuple(s['target']))
                if s.get('state') == 'monitorLook' and s.get('inspectSaid', 0) > 0 and s.get('pos'):
                    hit = s; break
            if hit: RES.setdefault('inspectCycles', []).append({'target': hit['target'], 'pos': hit['pos'], 'said': hit['lastInspectLine']})
            if (14.75, 5.1) in all_t and (18.65, 6.9) in all_t: break
        RES['inspectTargetsAll'] = sorted(all_t)
        print('INSPECT targets all', sorted(all_t), flush=True)
        chk({'bothDesks': (14.75, 5.1) in all_t and (18.65, 6.9) in all_t}, 'monitor inspect targets cover both relocated desks (14.75,5.1) & (18.65,6.9)')
        await step(pg, 60, 1/30)

        # ---------- 3) ice cream hagen ----------
        ic = await pg.evaluate("() => { const p = window.__WT.world.atticIceCream.pos; return { x: +p.x.toFixed(2), z: +p.z.toFixed(2) }; }")
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("(a) => window.__WT.atticSeed(a.x + 1.2, a.z, 0)", ic); await step(pg, 5, 1/30)
        r1 = await pg.evaluate("() => window.__WT.iceSteal()")
        s1 = await pg.evaluate("() => window.__WT.iceStealState()")
        print('STEAL1', r1, json.dumps({k: s1[k] for k in ['count','hagenArmed','hagenCount','eating']}, ensure_ascii=False), flush=True)
        chk({'stolen': r1 is True, 'armed': s1['hagenArmed'] is True}, 'iceSteal → hagenArmed true')
        await pg.evaluate("() => window.__WT.atticSeed(2.0, 12.0, 0)"); await step(pg, 20, 1/30)
        s2 = await pg.evaluate("() => window.__WT.iceStealState()")
        ypos = await pg.evaluate("() => { const y = window.__WT.yoonState(); return { x: y.x, z: y.z }; }")
        chk({'notYet': s2['hagenCount'] == 0 and s2['hagenArmed'] is True}, 'far from yoon → no hagen line yet')
        ypos = await pg.evaluate("() => { const y = window.__WT.yoonState(); return { x: y.x, z: y.z }; }")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.6, p.z, 0)", ypos); await step(pg, 4, 1/30)
        s3 = await pg.evaluate("() => window.__WT.iceStealState()")
        y3 = await pg.evaluate("() => window.__WT.yoonState()")
        RES['hagen1'] = {'state': {k: s3[k] for k in ['hagenArmed','hagenCount','hagenLastAt']}, 'yoon': {'say': y3.get('say'), 'bubbles': y3.get('bubbles')}, 'ypos': ypos}
        print('HAGEN1', json.dumps(RES['hagen1'], ensure_ascii=False), flush=True)
        chk({'once': s3['hagenCount'] == 1, 'unarmed': s3['hagenArmed'] is False,
             'line': '하겐다즈 드신 건 아니죠?' in (y3.get('say') or '') or any('하겐다즈 드신 건 아니죠?' in b for b in (y3.get('bubbles') or []))},
            'approach yoon ≤3m after steal → "하겐다즈 드신 건 아니죠?" once')
        await step(pg, 60, 1/30)
        s4 = await pg.evaluate("() => window.__WT.iceStealState()")
        chk({'stayOnce': s4['hagenCount'] == 1}, 'staying near yoon (2s) → only once per steal')
        # re-steal (cone eat ends after 2.8s game time; step it out)
        await pg.evaluate("(a) => window.__WT.atticSeed(a.x + 1.2, a.z, 0)", ic); await step(pg, 120, 1/30)
        r2 = await pg.evaluate("() => window.__WT.iceSteal()")
        s5 = await pg.evaluate("() => window.__WT.iceStealState()")
        ypos = await pg.evaluate("() => { const y = window.__WT.yoonState(); return { x: y.x, z: y.z }; }")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.6, p.z, 0)", ypos); await step(pg, 4, 1/30)
        s6 = await pg.evaluate("() => window.__WT.iceStealState()")
        print('STEAL2', r2, json.dumps({k: s6[k] for k in ['count','hagenArmed','hagenCount']}, ensure_ascii=False), flush=True)
        chk({'rearm': s5['hagenArmed'] is True and r2 is True, 'second': s6['hagenCount'] == 2}, 're-steal re-arms → second hagen line')
        # stealth gating
        await pg.evaluate("(a) => window.__WT.atticSeed(a.x + 1.2, a.z, 0)", ic); await step(pg, 120, 1/30)
        await pg.evaluate("() => window.__WT.stealthToggle(true)"); await step(pg, 3, 1/30)
        r3 = await pg.evaluate("() => window.__WT.iceSteal()")
        ypos = await pg.evaluate("() => { const y = window.__WT.yoonState(); return { x: y.x, z: y.z }; }")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.6, p.z, 0)", ypos); await step(pg, 20, 1/30)
        s7 = await pg.evaluate("() => window.__WT.iceStealState()")
        print('STEALTH steal', r3, json.dumps({k: s7[k] for k in ['hagenArmed','hagenCount']}, ensure_ascii=False), flush=True)
        chk({'stealthNoFire': s7['hagenCount'] == 2 and s7['hagenArmed'] is True}, 'STEALTH on → no hagen line even near yoon')
        ypos = await pg.evaluate("() => { const y = window.__WT.yoonState(); return { x: y.x, z: y.z }; }")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.6, p.z, 0)", ypos)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await step(pg, 4, 1/30)
        s8 = await pg.evaluate("() => window.__WT.iceStealState()")
        y8 = await pg.evaluate("() => window.__WT.yoonState()")
        RES['hagenStealth'] = {'afterOff': {k: s8[k] for k in ['hagenArmed','hagenCount']}, 'yoonSay': y8.get('say'), 'bubbles': y8.get('bubbles')}
        print('STEALTH off', json.dumps(RES['hagenStealth'], ensure_ascii=False), flush=True)
        chk({'afterStealthOff': s8['hagenCount'] == 3, 'bubble': any('하겐다즈' in b for b in (y8.get('bubbles') or [])) or '하겐다즈' in (y8.get('say') or '')}, 'STEALTH off → hagen line fires (still armed)')

        # ---------- 2) taeyang watchFrame hearts ----------
        await pg.evaluate("() => { const W = window.__WT; W.taeyang.task = null; W.taeyang.petT = -1; W.taeyangPutAt(-16.2, -20.2); W.taeyangFace(0); }")
        await step(pg, 5, 1/30)
        wf = await pg.evaluate("() => window.__WT.taeyangWatchForce()")
        print('watch force', wf, flush=True)
        wst = None
        for i in range(60):
            await step(pg, 15, 1/30)
            stt = await pg.evaluate("() => window.__WT.taeyangState()")
            if stt.get('idleAct') == 'watchFrame' and stt.get('mode') == 'idle':
                wst = stt; break
        print('watch arrived', json.dumps({k: (wst or {}).get(k) for k in ['mode','idleAct','x','z','hearts']}, ensure_ascii=False), flush=True)
        h0 = await pg.evaluate("() => ({ hearts: window.__WT.taeyangHearts.length, wc: window.__WT.taeyang.watchHeartCount || 0, pauseT: +window.__WT.taeyang.pauseT.toFixed(2) })")
        await step(pg, 150, 1/30)    # 5 s game time
        h1 = await pg.evaluate("() => ({ hearts: window.__WT.taeyangHearts.length, wc: window.__WT.taeyang.watchHeartCount || 0, pauseT: +window.__WT.taeyang.pauseT.toFixed(2), idleAct: window.__WT.taeyang.idleAct })")
        RES['watch'] = {'force': wf, 'arrived': bool(wst), 'h0': h0, 'h1': h1}
        print('WATCH', json.dumps(RES['watch'], ensure_ascii=False), flush=True)
        chk({'arrived': bool(wst), 'heartsSpawn': h1['wc'] - h0['wc'] >= 3, 'heartParticles': h1['hearts'] > 0, 'pauseLong': h0['pauseT'] > 5.5},
            'taeyang watchFrame → hearts every ~1.15s (≥3 bursts in 5s) & longer stay (6.6~9.8s)')

        # ---------- 6) frame toast once per frame ----------
        await pg.evaluate("() => localStorage.removeItem('wc_seen_frame_toast_v1')")
        t0 = await pg.evaluate("() => { window.__WT.atticGalleryNext(0); return { toast: document.getElementById('toast').textContent, seen: window.__WT.frameToastSeen() }; }")
        await pg.wait_for_timeout(200)
        await pg.evaluate("() => { document.getElementById('toast').textContent = '__X__'; }")
        t1 = await pg.evaluate("() => { window.__WT.atticGalleryNext(0); return { toast: document.getElementById('toast').textContent, seen: window.__WT.frameToastSeen() }; }")
        await pg.wait_for_timeout(200)
        seen_txt = []
        for gi in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]:
            await pg.evaluate("() => { document.getElementById('toast').textContent = '__X__'; }")
            r = await pg.evaluate("(gi) => { window.__WT.atticGalleryNext(gi); return document.getElementById('toast').textContent; }", gi)
            seen_txt.append([gi, r])
        await pg.evaluate("() => { document.getElementById('toast').textContent = '__X__'; }")
        t2 = await pg.evaluate("() => { window.__WT.atticGalleryNext(3); return { toast: document.getElementById('toast').textContent, seen: window.__WT.frameToastSeen() }; }")
        RES['frameToast'] = {'first0': t0, 'again0': t1, 'others': seen_txt, 'again3': t2}
        chk({'first': '액자를 넘겼어요' in t0['toast'] and t0['seen'] == [0],
             'againNoToast': t1['toast'] == '__X__' and t1['seen'] == [0],
             'eachOnce': all('액자를 넘겼어요' in r for _, r in seen_txt) and len(t2['seen']) == 11,
             'repeatNo': t2['toast'] == '__X__'}, 'frame toast "액자를 넘겼어요" once per frame (localStorage wc_seen_frame_toast_v1)')

        print('ERRORS', len(errs), errs[:5], len(cerrs), cerrs[:5], flush=True)
        chk({'errs': len(errs) == 0 and len(cerrs) == 0}, 'console errors 0')
        json.dump(RES, open(TMP + 'qa_am49_attic.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('FAILS', FAILS)
        await br.close()

asyncio.run(main())
