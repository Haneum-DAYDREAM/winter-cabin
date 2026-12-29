import sys, asyncio, json, math, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am57')
from am57_util import *

FAKE_WS = r"""
(() => {
  const Real = window.WebSocket;
  window.WebSocket = function(url, proto) {
    if (String(url).indexOf('winter-rt-relay') < 0) return proto === undefined ? new Real(url) : new Real(url, proto);
    const self = this;
    this.url = url; this.readyState = 0; this.onopen = null; this.onmessage = null; this.onclose = null; this.onerror = null;
    this._ls = {};
    this.addEventListener = (t, f) => { (self._ls[t] = self._ls[t] || []).push(f); };
    this.removeEventListener = (t, f) => { self._ls[t] = (self._ls[t] || []).filter(x => x !== f); };
    this.send = (s) => {
      let m; try { m = JSON.parse(s); } catch (e) { return; }
      if (m.event === 'phx_join') { setTimeout(() => { self._emit({ event: 'phx_reply', ref: m.ref, payload: { status: 'ok' }, topic: m.topic }); }, 30); return; }
      if (m.event === 'broadcast' && m.payload) window.__rtSend(JSON.stringify({ event: 'broadcast', payload: m.payload, topic: m.topic }));
    };
    this.close = () => { self.readyState = 3; };
    this._emit = (msg) => { const ev = { data: JSON.stringify(msg) }; try { if (self.onmessage) self.onmessage(ev); } catch (e) {} (self._ls.message || []).forEach(f => f(ev)); };
    window.__fakeWsList = window.__fakeWsList || []; window.__fakeWsList.push(this);
    setTimeout(() => { self.readyState = 1; try { if (self.onopen) self.onopen({}); } catch (e) {} (self._ls.open || []).forEach(f => f({})); }, 20);
  };
  window.WebSocket.CONNECTING = 0; window.WebSocket.OPEN = 1; window.WebSocket.CLOSING = 2; window.WebSocket.CLOSED = 3;
  window.__rtDeliver = (s) => { for (const ws of (window.__fakeWsList || [])) ws._emit(JSON.parse(s)); };
})();
"""

async def main():
    serve(PORT)
    p = await async_playwright().start()
    br = await launch(p)
    ctxA, pgA, errsA, cerrsA, badA, _, _ = await open_page(br, vp={'width': 900, 'height': 650}, owner='ownerA00000000001', nick='승이(테스트)', extra_init=FAKE_WS)
    ctxB, pgB, errsB, cerrsB, badB, _, _ = await open_page(br, vp={'width': 900, 'height': 650}, owner='ownerB00000000002', nick='태스트비', extra_init=FAKE_WS)
    async def route(src, dst):
        async def h(s):
            for d in dst:
                try: await d.evaluate("(s) => window.__rtDeliver(s)", s)
                except Exception: pass
        await src.expose_function('__rtSend', h)
    await route(pgA, [pgB]); await route(pgB, [pgA])
    for pg in (pgA, pgB):
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
    await pgA.wait_for_timeout(500)
    await pgA.evaluate("() => window.__enterCabinForGame()"); await pgB.evaluate("() => window.__enterCabinForGame()")
    await pgA.wait_for_timeout(1500)
    await pgA.evaluate("() => window.__WT.atticEnter()"); await pgB.evaluate("() => window.__WT.atticEnter()")
    await pgA.wait_for_timeout(2500)
    print('A rt', await pgA.evaluate("() => window.__WT.rt()"), 'B rt', await pgB.evaluate("() => window.__WT.rt()"))
    # A: jjim room near tray
    await pgA.evaluate("""() => { const W=window.__WT; W.player.pos.set(-36.0, 220.04, 15.8); W.player.baseY = 220.04; W.player.yaw = -1.5; W.player.targetYaw=-1.5; }""")
    await pgA.evaluate("() => { const W=window.__WT; W.debugStep(2, 1/60); }")
    await pgA.wait_for_timeout(500)
    r = await pgA.evaluate("() => window.__WT.jjimEgg('director')")
    print('A tap', r)
    await pgA.evaluate("() => { window.__WT.debugStep(8, 1/60); }")
    await pgA.wait_for_timeout(600)
    print('A bc', await pgA.evaluate("() => (window.__WT._bcLog||[]).filter(x=>x.ev==='jjim_eat').slice(-1)"))
    stB = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote, yoon: s.yoon, hong: s.hong }; }")
    print('B before step', json.dumps(stB, ensure_ascii=False))
    # step B through sequence in chunks and sample
    for k in range(10):
        await pgB.evaluate("() => { window.__WT.debugStep(22, 1/60); }")
        await pgB.wait_for_timeout(120)
        stB = await pgB.evaluate("() => { const s=window.__WT.jjimEggState(); return { remote: s.remote, yoon: { eggT: s.yoon.eggT, say: s.yoon.say, bub: s.yoon.bubbles }, hong: { eggT: s.hong.eggT }, fx: s.fx, target: s.target, line: s.line, active: s.active, phase: s.phase, t: s.t }; }")
        print('B', k, json.dumps(stB, ensure_ascii=False))
    # A finish
    await pgA.evaluate("() => { window.__WT.debugStep(200, 1/60); }")
    await pgA.wait_for_timeout(300)
    stA = await pgA.evaluate("() => { const s=window.__WT.jjimEggState(); return { active: s.active, phase: s.phase, t: s.t, player: s.player, from: s.from, to: s.to, cracked: s.cracked, yoon: { eggT: s.yoon.eggT, say: s.yoon.say }, hong: { eggT: s.hong.eggT }, my: s.myBubbles }; }")
    print('A after', json.dumps(stA, ensure_ascii=False))
    print('errsA', errsA[:4], cerrsA[:4], 'errsB', errsB[:4], cerrsB[:4])
    await br.close(); await p.stop()

asyncio.run(main())
