import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        print('fps boot measured:', await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0>2000) r(n/2); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(()=>r(-n), 5000); })"))
        await H.to_cabin(pg, 600); await H.to_attic(pg, 2200)
        print('fps attic:', await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0>3000) r(n/3); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(()=>r(-n), 8000); })"))
        print('stealthState', await pg.evaluate("() => window.__WT.stealthState ? window.__WT.stealthState() : 'none'"))
        print('stealthToggle', await pg.evaluate("() => { try { return window.__WT.stealthToggle(true); } catch(e) { return 'ERR '+e; } }"))
        print('stealthState2', await pg.evaluate("() => window.__WT.stealthState ? window.__WT.stealthState() : 'none'"))
        await br.close()
asyncio.run(main())
