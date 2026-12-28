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

async def dom_shot(pg, path, tries=6):
    for k in range(tries):
        try:
            await pg.screenshot(path=path, timeout=20000)
            print('shot', path, flush=True); return True
        except Exception as e:
            print('dom_shot retry', k, str(e)[:90], flush=True)
            await pg.wait_for_timeout(900)
    return False

async def part_world(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1400)
    oy1 = await pg.evaluate("() => window.__WT.world.roomOriginY")
    # 1) 동키 인형
    await shot(pg, TMP + 'f_donkey_close.png', cam(17.2, oy1 + 0.55, -5.4, 15.3, oy1 + 1.55, -3.5), fov=50)
    await shot(pg, TMP + 'f_donkey_wide.png', cam(16.4, oy1 + 0.6, -6.6, 19.9, oy1 + 4.4, -0.6), fov=58)
    hcat([TMP + 'f_donkey_close.png', TMP + 'f_donkey_wide.png'], DL + 'am52_donkey_toy.png')
    # 2) 다락방 – 책상 + 앨범 성
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2600)
    oy = await pg.evaluate("() => window.__WT.world.atticOriginY")
    await pg.evaluate("() => window.__WT.atticSeed(10.5, 10.0, Math.PI)"); await pg.wait_for_timeout(700)
    await shot(pg, TMP + 'f_desks_front.png', cam(14.2, oy + 1.2, 5.4, 14.2, oy + 3.4, 14.2), fov=64)
    await shot(pg, TMP + 'f_desks_aerial.png', cam(14.2, oy + 0.6, 5.4, 14.4, oy + 8.6, 12.8), fov=62)
    await shot(pg, TMP + 'f_castle_boxes.png', cam(6.8, oy + 0.9, 18.4, 2.2, oy + 3.6, 14.6), fov=58)
    hcat([TMP + 'f_desks_aerial.png', TMP + 'f_castle_boxes.png'], DL + 'am52_office_desks_castle.png')
    print('WORLD_ERRS', len(errs), errs[:3], 'CERR', len(cerrs), cerrs[:3], 'BAD', len(bad), bad[:2], flush=True)
    await ctx.close(); await br.close()

async def part_pay(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER, vp={'width': 1120, 'height': 700})
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
    # 입장 웰컴 연출이 끝나기를 기다림 (실시간 대기 포함)
    for i in range(220):
        await pg.evaluate("() => window.__WT.debugStep(15, 1/30)")
        await pg.wait_for_timeout(45)
        st_ins = await pg.evaluate("() => window.__WT.officeInspectState()")
        tshow = await pg.evaluate("() => document.getElementById('toast').classList.contains('show')")
        hb = await pg.evaluate("() => window.__WT.albumPay.state().bubbles.filter(b => b.who === 'hong').length")
        if st_ins['hongState'] in ('idle', 'sit') and not st_ins['banterActive'] and not tshow and hb == 0: break
    print('welcome done', i, flush=True)
    await pg.evaluate("() => window.__WT.atticSeed(5.5, 15.1, 0)")
    await pg.evaluate("() => { const v = window.__WT.view; v.yaw = Math.PI; v.pitch = 0.30; v.dist = 7.6; window.__WT.debugStep(45, 1/30); v.yaw = Math.PI; v.pitch = 0.30; v.dist = 7.6; window.__WT.debugStep(5, 1/30); }")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const v = window.__WT.view; v.yaw = Math.PI; v.pitch = 0.30; v.dist = 7.6; }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.getElementById('ctx-album').click()"); await pg.wait_for_timeout(250)
    await pg.evaluate("() => window.__WT.debugStep(10, 1/30)"); await pg.wait_for_timeout(500)
    p1 = TMP + 'f_pay_step1.png'
    await dom_shot(pg, p1)
    await pg.evaluate("() => document.getElementById('ctx-album').click()"); await pg.wait_for_timeout(150)
    for i in range(90):
        await pg.evaluate("() => window.__WT.debugStep(6, 1/30)")
        await pg.wait_for_timeout(30)
        st = await pg.evaluate("() => window.__WT.albumPay.state()")
        yb = [b for b in st['bubbles'] if b['who'] == 'yoon' and b['text'] == '무슨 짓입니까!']
        if yb and yb[0]['t'] >= 0.6: break
    await pg.wait_for_timeout(350)
    st = await pg.evaluate("() => window.__WT.albumPay.state()")
    print('SCOLD_STATE', json.dumps({k: st[k] for k in ('step','yoonState','yoonSay','yoonPos','bubbles')}, ensure_ascii=False), flush=True)
    p2 = TMP + 'f_pay_scold.png'
    await dom_shot(pg, p2)
    hcat([p1, p2], DL + 'am52_album_pay_clean.png')
    # 리셋까지
    for i in range(70):
        await pg.evaluate("() => window.__WT.debugStep(6, 1/30)")
        await pg.wait_for_timeout(25)
        st = await pg.evaluate("() => window.__WT.albumPay.state()")
        if st['step'] == 0 and st['resets'] >= 1: break
    lbl = await pg.evaluate("() => document.querySelector('#ctx-album .lbl').textContent")
    print('FINAL_STATE', json.dumps({k: st[k] for k in ('step','resets','bubbles','yoonState')}, ensure_ascii=False), 'lbl', lbl, flush=True)
    print('PAY_ERRS', len(errs), errs[:3], 'CERR', len(cerrs), cerrs[:3], 'BAD', len(bad), bad[:2], flush=True)
    await ctx.close(); await br.close()

async def main():
    serve()
    async with async_playwright() as p:
        await part_world(p)
        await part_pay(p)

asyncio.run(main())
