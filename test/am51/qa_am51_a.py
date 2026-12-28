import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
OWNER = 'omxdw1bhwqkcvsr26'

def cam_shot_args(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}

async def shot(pg, path, a, fov=None, tries=3):
    for _ in range(tries):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            im = Image.open(path).convert('L')
            if sum(im.resize((32, 20)).getdata()) / 640 > 6: return
        except Exception:
            pass
        await pg.wait_for_timeout(500)
    print('SHOT_DARK', path, flush=True)

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        r0 = await pg.evaluate("""() => { const ap = document.getElementById('admin-panel'), mm = document.getElementById('admin-mode-modal');
            return { open: ap.classList.contains('open'), on: ap.classList.contains('on'), modal: mm.classList.contains('open') }; }""")
        print('ADMIN_load', r0, flush=True)
        await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(200)
        # night plaza shot (outdoor brightness check)
        await pg.wait_for_timeout(1200)
        print('MOOD_plaza', json.dumps(await pg.evaluate("() => window.__WT.atticMood()")), flush=True)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2500)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        r1 = await pg.evaluate("""() => { const ap = document.getElementById('admin-panel'), mm = document.getElementById('admin-mode-modal');
            return { open: ap.classList.contains('open'), on: ap.classList.contains('on'), modal: mm.classList.contains('open') }; }""")
        print('ADMIN_enterAttic', r1, flush=True)
        # shelter zone
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)"); await pg.wait_for_timeout(2200)
        m_shelter = await pg.evaluate("() => window.__WT.atticMood()")
        print('MOOD_shelter', json.dumps({k: m_shelter[k] for k in ('exposure', 'skyDimK', 'sky')}), json.dumps(m_shelter['lights']), flush=True)
        # office zone
        await pg.evaluate("() => window.__WT.atticSeed(0, 6, Math.PI)"); await pg.wait_for_timeout(2200)
        m_office = await pg.evaluate("() => window.__WT.atticMood()")
        print('MOOD_office', json.dumps({k: m_office[k] for k in ('exposure', 'skyDimK', 'sky')}), json.dumps(m_office['lights']), flush=True)
        def _core(l):
            d = dict(l); d.pop('fireGlow', None); d.pop('fairy', None); d.pop('exposure', None); return d
        same = (_core(m_shelter['lights']) == _core(m_office['lights']) and abs(m_shelter['skyDimK'] - m_office['skyDimK']) < 1e-9 and abs(m_shelter['sky']['hemi'] - m_office['sky']['hemi']) < 1e-6 and abs(m_shelter['lights']['exposure'] - m_office['lights']['exposure']) < 1e-6)
        print('LIGHT_FIXED', same, 'exp_shelter', m_shelter['exposure'], 'exp_office', m_office['exposure'], flush=True)
        # monitors
        await pg.wait_for_timeout(2600)
        mon = await pg.evaluate("() => window.__WT.attMonitors()")
        print('MONITORS', json.dumps([{k: m.get(k) for k in ('kind', 'deskX', 'deskZ', 'frames', 'score', 'hits', 'wave', 'alive', 'lines', 'pieces', 'beams')} for m in mon]), flush=True)
        await pg.wait_for_timeout(3200)
        mon2 = await pg.evaluate("() => window.__WT.attMonitors()")
        print('MONITORS2', json.dumps([{k: m.get(k) for k in ('kind', 'frames', 'score', 'hits', 'wave', 'alive', 'lines', 'pieces')} for m in mon2]), flush=True)
        print('DESKS', json.dumps(await pg.evaluate("() => window.__WT.attDesks()")), flush=True)
        print('CASTLE', json.dumps(await pg.evaluate("() => ({ c: window.__WT.albumPay.state().castle, colliders: (window.__WT.world.atticColliders||[]).filter(c => c.type==='box' && Math.abs(c.x+4)<0.01) })")), flush=True)
        # ----- shots -----
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)"); await pg.wait_for_timeout(600)
        await shot(pg, TMP + 's_from_shelter.png', cam_shot_args(2.0, oy + 2.0, 3.0, -2.0, oy + 4.6, -17.0), fov=68)
        await shot(pg, TMP + 's_office_wide.png', cam_shot_args(-6.0, oy + 1.6, 9.0, 24.5, oy + 8.5, 19.5), fov=82)
        await shot(pg, TMP + 's_office_west.png', cam_shot_args(-21.5, oy + 1.6, 9.4, -5.5, oy + 4.4, 14.0), fov=60)
        await shot(pg, TMP + 's_castle_close.png', cam_shot_args(-4.0, oy + 0.6, 12.0, -4.2, oy + 2.8, 15.4), fov=50)
        await shot(pg, TMP + 's_galaga_desk.png', cam_shot_args(18.8, oy + 1.45, 6.8, 17.9, oy + 2.1, 9.7), fov=50)
        await shot(pg, TMP + 's_desks_wide.png', cam_shot_args(14.6, oy + 1.2, 7.2, 14.2, oy + 3.6, 13.4), fov=62)
        # ----- album pay chain -----
        await pg.evaluate("() => window.__WT.atticSeed(-4, 9.4, 0)"); await pg.wait_for_timeout(700)
        near = await pg.evaluate("() => ({ show: document.getElementById('ctx-album').classList.contains('show'), lbl: document.querySelector('#ctx-album .lbl').textContent })")
        print('ALBUM_ctx', json.dumps(near, ensure_ascii=False), flush=True)
        c1 = await pg.evaluate("() => { window.__WT.albumPay.click(); return window.__WT.albumPay.state(); }")
        await pg.wait_for_timeout(300)
        toasts = await pg.evaluate("() => Array.from(document.querySelectorAll('.toast, #toast, #toasts > *')).map(e => e.textContent).filter(Boolean).slice(-4)")
        # click via DOM button
        await pg.evaluate("() => document.getElementById('ctx-album').click()")
        await pg.wait_for_timeout(400)
        st2 = await pg.evaluate("() => window.__WT.albumPay.state()")
        lbl2 = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
        print('ALBUM_step2', json.dumps({'after1': c1, 'lbl1': near['lbl'], 'after2': st2, 'lbl2': lbl2}, ensure_ascii=False), flush=True)
        says = []
        for i in range(40):
            st = await pg.evaluate("() => window.__WT.albumPay.state()")
            says.append((st['yoonState'], st['yoonSay']))
            if st['yoonSay'] == '무슨 짓입니까!': break
            await pg.wait_for_timeout(300)
        print('YOON_seq', json.dumps(says[-8:], ensure_ascii=False), flush=True)
        # wait until reset step 0 (debugStep 으로 시뮬레이션 시간을 빠르게 진행)
        st3 = None
        for i in range(40):
            await pg.evaluate("() => window.__WT.debugStep(15, 1/30)")
            st3 = await pg.evaluate("() => window.__WT.albumPay.state()")
            lbl3 = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
            if st3['step'] == 0 and st3['yoonState'] in ('idle', 'return', 'wander'): break
            await pg.wait_for_timeout(120)
        print('ALBUM_reset', json.dumps(st3, ensure_ascii=False), 'lbl', lbl3, flush=True)
        # gallery state
        g = await pg.evaluate("() => window.__WT.galleryAutoState()")
        print('GALLERY', json.dumps(g), flush=True)
        # exit attic + leak check
        await pg.evaluate("() => window.__WT.atticSeed(0, -8, Math.PI)"); await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(1800)
        ex1 = await pg.evaluate("() => window.__WT.atticMood()")
        print('AFTER_EXIT_ATTIC', json.dumps({k: ex1[k] for k in ('exposure', 'skyDimK', 'sky')}), flush=True)
        await pg.evaluate("() => { window.__WT.atticSkyDimK = 0.13; window.__WT.world.atticMoodLock = { exposure: 0.84 }; window.__WT.world.refreshSkyNow(); }")
        await pg.evaluate("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1500)
        ex2 = await pg.evaluate("() => window.__WT.atticMood()")
        print('AFTER_EXIT_CABIN', json.dumps({k: ex2[k] for k in ('exposure', 'skyDimK', 'sky')}), flush=True)
        print('ERRS', len(errs), errs[:5], 'CERR', len(cerrs), cerrs[:5], 'BAD', len(bad), bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
