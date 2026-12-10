import asyncio, json, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8791"

async def main():
    out = {}
    async with async_playwright() as p:
        b = await p.webkit.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 860})
        errs, cons = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: cons.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        await pg.goto(BASE + "/index.html?intro", wait_until="load")
        await pg.wait_for_timeout(2500)
        out["loaded"] = await pg.evaluate("!!window.__WT && window.__WT.ready === true")
        out["pageerrors"] = errs
        out["console"] = cons[:10]
        # enter game
        try:
            await pg.evaluate("window.__wcEnter ? window.__wcEnter() : null")
        except Exception as e:
            out["enterErr"] = str(e)
        await pg.wait_for_timeout(1500)
        out["started"] = await pg.evaluate("!!(window.__WT && window.__WT.state && window.__WT.state.started)")
        out["loopErr"] = await pg.evaluate("window.__wcLoopErr")
        out["audio"] = await pg.evaluate("window.__WT.audioDebug ? window.__WT.audioDebug() : null")
        out["sfx"] = await pg.evaluate("""(() => {
          const names = ['jump','land','throw','hit','hitPerson','step','pop','quack','golden','chat','ui','bell','door','doorClose','sit','sitSoft','roast','photo','whistle','fly','eat'];
          const r = {};
          for (const n of names) r[n] = window.__WT.sfxPlay(n);
          return r;
        })()""")
        out["loopErr2"] = await pg.evaluate("window.__wcLoopErr")
        out["giftWhistle"] = await pg.evaluate("window.__WT.giftWhistleState ? window.__WT.giftWhistleState() : null")
        out["gift"] = await pg.evaluate("window.__WT.giftState ? window.__WT.giftState() : null")
        # simulate: jump via button path & throw via API
        out["jumpThrow"] = await pg.evaluate("""(() => {
          try {
            const W = window.__WT;
            W.state.intro = false;
            W.playThrow ? null : null;
            document.getElementById('btn-snow') && document.getElementById('btn-snow').click();
            const bj = document.getElementById('btn-jump');
            if (bj) bj.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true}));
            return { jumpY: W.player.jumpY, vy: W.player.vy };
          } catch (e) { return 'err:' + e.message; }
        })()""")
        await pg.wait_for_timeout(1200)
        out["afterJump"] = await pg.evaluate("({jumpY: window.__WT.player.jumpY, vy: window.__WT.player.vy, loopErr: window.__wcLoopErr})")
        out["pageerrors2"] = errs
        await b.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))

asyncio.run(main())
