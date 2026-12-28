import sys, asyncio, json, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am53')
from am53_util import *

OWNER = 'omxdw1bhwqkcvsr26'
B_OWNER = 'omtestowner0000000B'
IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1'
VOL_LOCK_JS = "(() => { try { Object.defineProperty(HTMLMediaElement.prototype, 'volume', { get() { return 1; }, set(v) {}, configurable: true }); window.__volLockEmu = true; } catch (e) {} })();"


def cam(tx, ty, tz, camx, camy, camz):
    dx, dy, dz = camx - tx, camy - ty, camz - tz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return {'tx': tx, 'ty': ty, 'tz': tz, 'yaw': math.atan2(dx, dz), 'pitch': math.asin(dy / dist), 'dist': dist}


async def shot(pg, path, a, fov=None):
    for _ in range(3):
        await canvas_shot(pg, path, a, fov=fov)
        try:
            im = Image.open(path).convert('L')
            if sum(im.resize((32, 20)).getdata()) / 640 > 8:
                return
        except Exception:
            pass
        await pg.wait_for_timeout(400)
    print('SHOT_DARK', path, flush=True)


async def part_owner(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    print('SCRIPTS', await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('main.js'))"), flush=True)
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.wait_for_timeout(500)
    # ---- #1 밤 하늘 톤 + #6 1층 조명 ----
    sky = await pg.evaluate("""() => { const W = window.__WT; const m = W.atticMood(); const w = W.world;
        return { sky: m.sky, exposure: m.exposure, night: (typeof w.skyNightLevel === 'number' ? w.skyNightLevel : null),
          amb: w.roomAmbLight ? { hex: w.roomAmbLight.color.getHexString(), i: +w.roomAmbLight.intensity.toFixed(1) } : null,
          hearth: w.roomHearthGlow ? +w.roomHearthGlow.intensity.toFixed(2) : null,
          fire: w.roomFireLight ? { hex: w.roomFireLight.color.getHexString(), on: !!w.roomFireOn } : null,
          atticLights: (typeof w.atticLightState === 'function') ? w.atticLightState() : null }; }""")
    print('SKY_NIGHT', json.dumps(sky, ensure_ascii=False)[:900], flush=True)
    # plaza night shot (밖에서)
    tp = await pg.evaluate("""() => { const w = window.__WT.world; return { tree: w.tree ? [w.tree.pos.x, w.tree.pos.y, w.tree.pos.z] : null, cabin: w.cabin ? [w.cabin.position.x, w.cabin.position.y, w.cabin.position.z] : null, door: w.cabinDoorPos ? [w.cabinDoorPos.x, w.cabinDoorPos.y, w.cabinDoorPos.z] : null, p: [window.__WT.player ? 0 : 0] }; }""")
    print('POS', json.dumps(tp), flush=True)
    t = tp['tree'] or [0, 0, -4]
    await shot(pg, TMP + 'plaza_night_a.png', cam(t[0], 6.0, t[2], t[0] + 9, 15.0, t[2] + 46), fov=52)
    cn = tp['cabin'] or [0, 0, 20]
    await shot(pg, TMP + 'plaza_night_b.png', cam(cn[0], 5.0, cn[2], cn[0] + 10, 9.0, cn[2] + 34), fov=54)
    hcat([TMP + 'plaza_night_a.png', TMP + 'plaza_night_b.png'], DL + 'am53_plaza_night.png')

    # ---- 1층 오두막 진입 → 조명 + 확인샷 ----
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2200)
    cab = await pg.evaluate("""() => { const W = window.__WT; const w = W.world;
        return { oy: w.roomOriginY, amb: w.roomAmbLight ? { hex: w.roomAmbLight.color.getHexString(), i: +w.roomAmbLight.intensity.toFixed(1) } : null,
          hearth: w.roomHearthGlow ? +w.roomHearthGlow.intensity.toFixed(2) : null,
          exp: +Number(window.__WT.atticMood().exposure).toFixed(2), skyHe: window.__WT.atticMood().sky ? window.__WT.atticMood().sky.hemi : null,
          inCabin: !!W.state.inCabin, fireOn: !!w.roomFireOn }; }""")
    print('CABIN_LIGHT', json.dumps(cab, ensure_ascii=False), flush=True)
    oy = cab['oy']
    await shot(pg, TMP + 'cabin_cozy_a.png', cam(0, oy + 1.6, -2.0, 12.0, oy + 6.5, 16.5), fov=64)
    await shot(pg, TMP + 'cabin_cozy_b.png', cam(0, oy + 1.8, -10.0, 0.0, oy + 4.2, 15.0), fov=62)
    hcat([TMP + 'cabin_cozy_a.png', TMP + 'cabin_cozy_b.png'], DL + 'am53_cabin_cozy.png')

    # ---- #8 관리자 모드 라벨 + #9 녹화 버튼 ----
    st = await pg.evaluate("() => window.__WT.stealthState()")
    print('STEALTH_ON', json.dumps({k: st[k] for k in ('allowed', 'on', 'btn')}, ensure_ascii=False), flush=True)
    off = await pg.evaluate("() => { window.__WT.stealthToggle(false); const s = window.__WT.stealthState(); return { on: s.on, btn: s.btn, vis: (() => { const b = document.getElementById('btn-stealth'); const cs = getComputedStyle(b); return { disp: cs.display, text: b.textContent }; })() }; }")
    print('STEALTH_OFF', json.dumps(off, ensure_ascii=False), flush=True)
    await pg.evaluate("() => window.__WT.stealthToggle(true)")
    st2 = await pg.evaluate("() => window.__WT.stealthState()")
    print('STEALTH_BACK_ON', json.dumps({k: st2[k] for k in ('on', 'btn')}, ensure_ascii=False), flush=True)

    r0 = await pg.evaluate("() => window.__WT.recState()")
    print('REC_INIT', json.dumps(r0, ensure_ascii=False), flush=True)
    rs = await pg.evaluate("() => window.__WT.recStart()")
    await pg.wait_for_timeout(3000)
    r1 = await pg.evaluate("() => window.__WT.recState()")
    print('REC_START', rs, json.dumps(r1, ensure_ascii=False), flush=True)
    btn1 = await pg.evaluate("() => { const b = document.getElementById('btn-recfilm'); const cs = getComputedStyle(b); return { text: b.textContent, cls: b.className, disp: cs.display }; }")
    print('REC_BTN_REC', json.dumps(btn1, ensure_ascii=False), flush=True)
    await pg.wait_for_timeout(5000)
    r2 = await pg.evaluate("() => window.__WT.recState()")
    print('REC_TICK', json.dumps({k: r2[k] for k in ('recording', 'elapsedMs', 'btn', 'chunks', 'frames')}, ensure_ascii=False), flush=True)
    await pg.evaluate("() => window.__WT.recStop()")
    await pg.wait_for_timeout(3500)
    r3 = await pg.evaluate("() => window.__WT.recState()")
    print('REC_STOP', json.dumps(r3, ensure_ascii=False), flush=True)
    print('REMOTE_KEEP', await pg.evaluate("() => window.__WT.remoteKeepMs()"), flush=True)

    # ---- #4 콘서트장 팬서비스 멘트 제거 ----
    try:
        hc = await pg.evaluate("() => { const h = window.__WT.world.concertHallPos; return h ? { x: h.x, z: h.z, y: h.y } : null; }")
        print('HALL', json.dumps(hc), flush=True)
        if hc:
            if await pg.evaluate("() => !!window.__WT.state.inCabin"):
                await pg.evaluate("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(800)
            await pg.evaluate("(h) => window.__WT.teleport(h.x, h.z + 5.0)", hc)
            await pg.wait_for_timeout(2500)
            await pg.evaluate("() => { const now = Date.now(); window.__WT.concFanShift(5500 - (now % 60000)); }")
            await pg.wait_for_timeout(1500)
            cf1 = await pg.evaluate("() => window.__WT.concFanState()")
            await pg.wait_for_timeout(2600)
            cf2 = await pg.evaluate("() => window.__WT.concFanState()")
            print('CONC_FAN_1', json.dumps({k: cf1[k] for k in ('applied', 'inHall', 'built', 'phase', 't', 'line', 'bubbles', 'count', 'hearts', 'spectators')}, ensure_ascii=False), flush=True)
            print('CONC_FAN_2', json.dumps({k: cf2[k] for k in ('applied', 'inHall', 'built', 'phase', 't', 'line', 'bubbles', 'count', 'hearts', 'spectators')}, ensure_ascii=False), flush=True)
    except Exception as e:
        print('CONC_FAN_ERR', str(e)[:200], flush=True)

    print('OWNER_ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
    await ctx.close(); await br.close()


async def part_other(p):
    """비-본인: 관리자/녹화 버튼 비노출 · clicks 저장 확인"""
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=B_OWNER, nick='밤비B', vp={'width': 1280, 'height': 800})
    btns = await pg.evaluate("""() => { const f = (id) => { const b = document.getElementById(id); if (!b) return null; const cs = getComputedStyle(b); return { cls: b.className, disp: cs.display, text: b.textContent }; };
        return { stealth: f('btn-stealth'), rec: f('btn-recfilm'), st: window.__WT.stealthState().allowed, recS: window.__WT.recState() }; }""")
    print('OTHER_BTNS', json.dumps(btns, ensure_ascii=False)[:800], flush=True)
    print('OTHER_RECSTART', await pg.evaluate("() => window.__WT.recStart()"), flush=True)

    # clicks 시나리오 (1층 → 2층)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__WT.donkeyToyTap()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.petTaeyang()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1600)
    await pg.evaluate("() => window.__WT.atticPoseToggle('hammock', 0)"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__WT.hammockSwing()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.atticPoseToggle()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.snackBite()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.atticFridgeToggle(true)"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.atticCdTap()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.atticCocoaDrink()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__WT.atticSeed(5.5, 15.1, 0)"); await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__WT.albumPay.click()"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__WT.karaokeSingToggle()"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const b = document.getElementById('ctx-karaoke'); if (b && b.classList.contains('show')) b.click(); }"); await pg.wait_for_timeout(300)
    # flush (pagehide → keepalive POST)
    await pg.evaluate("() => window.dispatchEvent(new Event('pagehide'))")
    await pg.wait_for_timeout(1500)
    clicks = None
    for b in bodies:
        try:
            j = json.loads(b)
            if j.get('kind') == 'stay_log':
                sp = json.loads(j.get('species') or '{}')
                clicks = sp.get('clicks')
        except Exception:
            pass
    print('CLICKS', json.dumps(clicks, ensure_ascii=False), flush=True)
    print('OTHER_ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
    await ctx.close(); await br.close()


async def part_iphone(p):
    """아이폰 UA(volume 잠금) — 영상은 GainNode 에 안 묶임 확인"""
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, mobile=True, ua=IPHONE_UA, extra_init=VOL_LOCK_JS, vp={'width': 390, 'height': 844})
    await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2600)
    cd = await pg.evaluate("() => window.__WT.carolDuckState()")
    print('IPHONE_CAROL', json.dumps({k: cd.get(k) for k in ('sfxCtx', 'gainAttached', 'gainCtx', 'gain', 'failed', 'err', 'galleryBus', 'gallery')}, ensure_ascii=False)[:900], flush=True)
    print('IPHONE_ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
    await ctx.close(); await br.close()


async def main():
    serve()
    async with async_playwright() as p:
        which = sys.argv[1:] or ['owner', 'other', 'iphone']
        if 'owner' in which: await part_owner(p)
        if 'other' in which: await part_other(p)
        if 'iphone' in which: await part_iphone(p)

asyncio.run(main())
