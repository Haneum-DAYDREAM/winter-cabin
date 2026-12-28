import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am46')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am47'
TMP = '/workspace/tmp_am47/'
DL = '/workspace/downloads/'

async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        for _ in range(40):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("() => !!(window.__WT && window.__WT.state && window.__WT.state.inCabin)"): break
        await pg.evaluate("() => window.__WT.atticEnter()")
        for _ in range(40):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("() => !!(window.__WT && window.__WT.state && window.__WT.state.inAttic)"): break
        await pg.wait_for_timeout(900)
        print('STATE', await pg.evaluate("() => ({cabin: window.__WT.state.inCabin, attic: window.__WT.state.inAttic, z: window.__WT.player.pos.z})"), flush=True)
        AY = await pg.evaluate("() => window.__WT.world.atticOriginY || 220")
        print('AY', AY, flush=True)
        # 1) ESN 안내판 클로즈업
        await canvas_shot(pg, DL + 'am47_esn_notice.png', {'tx': -10.0, 'ty': AY + 5.6, 'tz': 19.9, 'yaw': 3.14159, 'pitch': 0.0, 'dist': 5.4, 'hideDeer': True}, fov=52)
        # 2) 해먹 ↔ 액자 정렬
        await canvas_shot(pg, TMP + 'align_east.png', {'tx': 25.9, 'ty': AY + 4.6, 'tz': -11.2, 'yaw': -1.5708, 'pitch': 0.03, 'dist': 18.5, 'hideDeer': True}, fov=62)
        await canvas_shot(pg, TMP + 'align_west.png', {'tx': -25.9, 'ty': AY + 4.6, 'tz': -10.6, 'yaw': 1.5708, 'pitch': 0.03, 'dist': 17.0, 'hideDeer': True}, fov=62)
        # 3) 아이스크림 먹기 (정면·측면)
        ic = await pg.evaluate("() => window.__WT.world.atticIceCream ? window.__WT.world.atticIceCream.pos : null")
        await pg.evaluate("(p) => window.__WT.atticSeed(p.x + 1.2, p.z + 1.0, 1.9)", ic)
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => window.__WT.iceSteal()")
        captured = False
        for _ in range(160):
            await pg.wait_for_timeout(250)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            t = st.get('animT') or 0
            if 0.95 <= t <= 1.30 and st.get('animOn'):
                pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z, window.__WT.player.yaw]")
                await canvas_shot(pg, TMP + 'ice_front.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 0.0, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
                await canvas_shot(pg, TMP + 'ice_side.png', {'tx': pp[0], 'ty': pp[1] + 1.15, 'tz': pp[2], 'yaw': pp[3] + 1.35, 'pitch': 0.04, 'dist': 2.6, 'hideDeer': False}, fov=46)
                captured = True; print('ice t', t, flush=True); break
        print('ice captured', captured)
        print('ERRS', len(errs), errs[:3], 'CERR', len(cerrs), cerrs[:3])
        await br.close()

    from PIL import Image
    def hcat(paths, out, pad=16, bg=(18, 20, 30)):
        ims = [Image.open(p).convert('RGB') for p in paths]
        h = max(i.height for i in ims); w = sum(i.width for i in ims) + pad * (len(ims) + 1)
        c = Image.new('RGB', (w, h + pad * 2), bg); x = pad
        for i in ims: c.paste(i, (x, pad)); x += i.width + pad
        c.save(out); print('composed', out)
    def vcat(paths, out, pad=14, bg=(18, 20, 30)):
        ims = [Image.open(p).convert('RGB') for p in paths]
        w = max(i.width for i in ims); h = sum(i.height for i in ims) + pad * (len(ims) + 1)
        c = Image.new('RGB', (w + pad * 2, h), bg); y = pad
        for i in ims: c.paste(i, (pad, y)); y += i.height + pad
        c.save(out); print('composed', out)
    vcat([TMP + 'align_east.png', TMP + 'align_west.png'], DL + 'am47_hammock_frame_align.png')
    hcat([TMP + 'ice_front.png', TMP + 'ice_side.png'], DL + 'am47_icecream_eat_fix.png')

asyncio.run(main())
