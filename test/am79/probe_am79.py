"""am79 사전 프로브 — 오두막 진입 직후 액자 2·3 상태(영상 모드/사진 모드 · 텍스처 · 위치)와 좌표 확인"""
import sys, asyncio, json, math, os
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am79')
from am79_util import *

SH = TMP + 'probe/'
os.makedirs(SH, exist_ok=True)

STATE_JS = """() => { const W = window.__WT; const w = W.world;
  const f = (i) => (w.roomFrames || []).find(x => x.userData.frameIdx === i);
  const pic = (g) => { let p = null; g.traverse(c => { if (c.isMesh && c.geometry && c.geometry.type === 'PlaneGeometry') p = c; });
    const m = p && p.material && p.material.map; return { has: !!m, img: m && m.image ? (m.image.currentSrc || m.image.src || (m.image.tagName||'')) : null,
      isVideo: !!(m && m.image && m.image.tagName === 'VIDEO'), iw: m && m.image ? (m.image.videoWidth || m.image.naturalWidth || m.image.width || 0) : 0,
      ih: m && m.image ? (m.image.videoHeight || m.image.naturalHeight || m.image.height || 0) : 0 }; };
  const out = {};
  for (const i of [2, 3]) { const g = f(i); out[i] = g ? { pos: [g.position.x, g.position.y, g.position.z].map(v => +v.toFixed(2)), ry: +g.rotation.y.toFixed(3),
      scale: [+g.scale.x.toFixed(3), +g.scale.y.toFixed(3)], cur: g.userData.curPhotoIdx, pic: pic(g) } : null; }
  return { frames: out, videos: W.cabinFrameVideos ? W.cabinFrameVideos() : null, info: W.framePhotoInfo(), inCabin: !!W.state.inCabin,
    cabinPhotos: W.cabinPhotos().length, ig: W.cabinIg261229Photos().length }; }"""

async def main():
    serve()
    p = await async_playwright().start()
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, vp={'width': 1280, 'height': 800}, owner='omxdw1bhwqkcvsr26')
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(5000)
    st = await pg.evaluate(STATE_JS)
    open(TMP+'probe_state.json','w').write(json.dumps(st, ensure_ascii=False, indent=1))
    print('FRAMES', json.dumps(st['frames'], ensure_ascii=False)[:1500]); print('VIDEOS', json.dumps(st['videos'], ensure_ascii=False)[:1200])
    print('ERRS', errs[:3], cerrs[:3], bad[:3])
    # 서쪽 벽 액자 2개 정면 샷 (침대 쪽)
    for i in ['2', '3']:
        g = st['frames'][i]
        if not g: continue
        x, y, z = g['pos']
        # 서쪽 벽 → 동쪽(+x)을 바라보는 카메라: yaw = atan2(dx, dz)
        a = {'tx': x, 'ty': y + 120, 'tz': z, 'yaw': math.pi / 2, 'pitch': 0.0, 'dist': 9.0, 'hideDeer': True}
        await canvas_shot(pg, SH + f'frame{i}_front.png', a, fov=62)
    await canvas_shot(pg, SH + 'west_wall_wide.png', {'tx': -25.75, 'ty': 125.3, 'tz': 0.0, 'yaw': math.pi / 2, 'pitch': 0.0, 'dist': 17.0, 'hideDeer': True}, fov=78)
    await canvas_shot(pg, SH + 'cabin_default_view.png', {'tx': 0.0, 'ty': 121.2, 'tz': 7.5, 'yaw': 0.0, 'pitch': 0.30, 'dist': 11.6, 'hideDeer': True}, fov=60)
    await br.close(); await p.stop()

asyncio.run(main())
