import sys, asyncio
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am45'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1800)
        # look east at desks from room center
        await canvas_shot(pg, '/workspace/work/haneum-winter-cabin-git/test/am46/probe_desk_east.png', {'tx':20.7,'ty':221.5,'tz':7.7,'yaw':-1.5708,'pitch':0.12,'dist':11,'hideDeer':True}, fov=50)
        # look northeast
        await canvas_shot(pg, '/workspace/work/haneum-winter-cabin-git/test/am46/probe_desk_ne.png', {'tx':19.5,'ty':221.6,'tz':7.0,'yaw':-0.9,'pitch':0.18,'dist':7,'hideDeer':True}, fov=50)
        await br.close()
asyncio.run(main())
