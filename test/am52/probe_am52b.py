import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am52')
from am52_util import *

OWNER = 'omxdw1bhwqkcvsr26'

def cam(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx*dx + dy*dy + dz*dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy/dist), 'dist': dist}

async def shot(pg, path, a, fov=None):
    for _ in range(3):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            im = Image.open(path).convert('L')
            if sum(im.resize((32, 20)).getdata()) / 640 > 8: return
        except Exception:
            pass
        await pg.wait_for_timeout(400)
    print('SHOT_DARK', path, flush=True)

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
        oy1 = await pg.evaluate("() => window.__WT.world.roomOriginY")
        print('1F_DONKEY', json.dumps(await pg.evaluate("() => window.__WT.donkeyToyState()")), flush=True)
        # 1F donkey shots
        await shot(pg, TMP + 'q_donkey_close.png', cam(17.35, oy1 + 0.55, -5.15, 15.4, oy1 + 1.9, -2.6), fov=50)
        await shot(pg, TMP + 'q_donkey_area.png', cam(16.6, oy1 + 0.6, -6.0, 19.8, oy1 + 4.6, -0.8), fov=60)
        # attic
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2600)
        oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
        desks = await pg.evaluate("""() => window.__WT.world.atticOfficeDecor.desks.map(d => ({x:d.x,z:d.z,hw:d.hw,hd:d.hd,chairX:+d.chairX.toFixed(2),chairZ:+d.chairZ.toFixed(2),rotY:+d.rotY.toFixed(3),faceX:+d.faceX.toFixed(2),faceZ:+d.faceZ.toFixed(2),label:d.label,monitor:d.monitor}))""")
        print('DESKS', json.dumps(desks, ensure_ascii=False), flush=True)
        cols = await pg.evaluate("""() => (window.__WT.world.atticColliders||[]).filter(c => c.x > 3 && c.x < 23 && c.z > 1 && c.z < 20).map(c => ({t:c.type, x:+c.x.toFixed(2), z:+c.z.toFixed(2), r:c.r, hw:c.hw, hd:c.hd}))""")
        print('ATTIC_COLS_E', json.dumps(cols), flush=True)
        print('CASTLE', json.dumps(await pg.evaluate("() => window.__WT.albumPay.state().castle")), flush=True)
        print('MON', json.dumps(await pg.evaluate("() => window.__WT.attMonitors().map(m => ({k:m.kind,x:+m.deskX.toFixed(2),z:+m.deskZ.toFixed(2),fr:m.frames}))")), flush=True)
        # office shots
        await pg.evaluate("() => window.__WT.atticSeed(10.5, 10.0, Math.PI)"); await pg.wait_for_timeout(800)
        await shot(pg, TMP + 'q_desks_aerial.png', cam(14.2, oy + 0.6, 5.4, 14.4, oy + 8.6, 12.8), fov=62)
        await shot(pg, TMP + 'q_desks_front.png', cam(14.2, oy + 1.2, 5.4, 14.2, oy + 3.4, 14.2), fov=64)
        await shot(pg, TMP + 'q_castle_far.png', cam(4.5, oy + 1.0, 14.0, 4.2, oy + 6.0, 8.0), fov=62)
        await shot(pg, TMP + 'q_castle_close.png', cam(5.5, oy + 0.9, 18.75, 5.2, oy + 2.6, 15.2), fov=55)
        await shot(pg, TMP + 'q_castle_boxes.png', cam(6.8, oy + 0.9, 18.4, 2.2, oy + 3.6, 14.6), fov=58)
        # album pay chain
        await pg.evaluate("() => window.__WT.atticSeed(5.5, 16.2, 0)"); await pg.wait_for_timeout(800)
        near = await pg.evaluate("() => ({ show: document.getElementById('ctx-album').classList.contains('show'), lbl: document.querySelector('#ctx-album .lbl').textContent })")
        print('CTX_near', json.dumps(near, ensure_ascii=False), flush=True)
        await pg.evaluate("() => { window.__WT.albumPay.click(); }"); await pg.wait_for_timeout(350)
        st1 = await pg.evaluate("() => window.__WT.albumPay.state()")
        print('AFTER1', json.dumps({k: st1[k] for k in ('step','bubbles','toasts','resets')}, ensure_ascii=False), flush=True)
        await pg.wait_for_timeout(2400)
        await pg.evaluate("() => document.getElementById('ctx-album').click()"); await pg.wait_for_timeout(400)
        st2 = await pg.evaluate("() => window.__WT.albumPay.state()")
        print('AFTER2', json.dumps({k: st2[k] for k in ('step','bubbles','toasts','yoonState','yoonSay','resets')}, ensure_ascii=False), flush=True)
        # wait for yoon to arrive and say
        said = None
        for i in range(70):
            st = await pg.evaluate("() => window.__WT.albumPay.state()")
            if st['yoonSay'] == '무슨 짓입니까!' and said is None:
                said = st
                print('SAID', json.dumps({k: st[k] for k in ('step','bubbles','toasts','yoonState','yoonSay','yoonPos','resets')}, ensure_ascii=False), flush=True)
                await shot(pg, TMP + 'q_scold.png', cam(5.5, oy + 1.1, 16.2, 8.4, oy + 2.5, 19.4), fov=58)
            if said is not None and st['step'] == 0:
                print('RESET', json.dumps({k: st[k] for k in ('step','bubbles','toasts','yoonState','yoonSay','resets')}, ensure_ascii=False), 'msSinceSay', flush=True)
                lbl = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
                print('RESET_LBL', lbl, flush=True)
                break
            await pg.wait_for_timeout(200)
        print('ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
