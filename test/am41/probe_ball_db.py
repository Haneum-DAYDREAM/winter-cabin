import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

OUT = os.path.join(ROOT, 'test/am41/probe')
os.makedirs(OUT, exist_ok=True)

async def main():
    start_server(8462)
    async with async_playwright() as p:
        br = await launch(p)
        kw = dict(viewport={'width': 1280, 'height': 800})
        ctx = await br.new_context(**kw); pg = await ctx.new_page()
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
                await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'id=like.pet_ball' in u:
                await route.fulfill(status=200, body=json.dumps([
                    {'id': 'pet_ball_cabin', 'x': -8.47537721724597, 'z': 2.95978306043441, 'created_at': '2026-12-27T08:11:36.778+00:00'},
                    {'id': 'pet_ball_attic', 'x': -5.68592341022961, 'z': 0.979435500741759, 'created_at': '2026-12-27T07:05:42.551+00:00'}]),
                    headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u and 'kind=eq.config' in u:
                await route.fulfill(status=200, body=json.dumps(CFG_ROWS), headers={'content-type': 'application/json'})
            elif '/rest/v1/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else:
                await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.goto(url('local', '20261227am41', 8462), wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2400)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2400)
        for _ in range(60):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2500)
        st = await pg.evaluate("() => { const W = window.__WT; const b = W.taeyangBallState(); const m = W.world.petBall.attic.mesh; return { ball: b, mesh: { x: m.position.x, y: m.position.y, z: m.position.z }, visible: m.visible, cam: W.camInfo(), player: { x: W.player.pos.x, z: W.player.pos.z } }; }")
        print('BALL AFTER REMOTE LOAD', json.dumps(st), flush=True)
        await pg.screenshot(path=os.path.join(OUT, 'entry_attic_db_ball.png'))
        # close look at the ball spot
        await snap(pg, os.path.join(OUT, 'db_ball_close.png'), {'oy': 'attic', 'tx': -5.7, 'tz': 3.4, 'pyaw': 0, 'yaw': 0, 'pitch': 0.35, 'dist': 5.5})
        await ctx.close(); await br.close()

asyncio.run(main())
