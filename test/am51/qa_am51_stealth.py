import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
OWNER = 'omxdw1bhwqkcvsr26'
FAILS = []

def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:500]), flush=True)
    if not ok: FAILS.append(label)
    return ok

JS = """() => {
  const d = window.__WT.deer; const out = { n: 0, tr: 0, op: 0, bak: 0, stOp: 0, o35: 0, minOp: 9, maxOp: 0 };
  d.root.traverse((o) => { if (!o.material) return; const ms = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of ms) { if (!m) continue; if (m.isSprite || m.isMeshBasicMaterial) continue; out.n++; if (m.transparent) out.tr++; const op = (m.opacity == null) ? 1 : m.opacity; if (op < 0.999) out.op++; if (m.userData && m.userData._stBak) out.bak++; if (Math.abs(op - 0.35) < 0.005) out.o35++; if (m.userData && m.userData._stBak) { if (op <= 0.36) out.stOp++; out.minOp = Math.min(out.minOp, op); out.maxOp = Math.max(out.maxOp, op); } } });
  return out; }"""

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => window.__WT.stealthState()")
        print('STEALTH_INIT', json.dumps({k: st.get(k) for k in ('allowed', 'on')}), 'btn', await pg.evaluate("() => { const b = document.getElementById('btn-stealth'); return b ? { on: b.classList.contains('on'), txt: b.textContent } : null; }"), flush=True)
        chk(st.get('allowed') and st.get('on'), '승이 기기 진입 기본 👻 투명 ON', st)
        s0 = await pg.evaluate(JS)
        print('MAT_load', json.dumps(s0), flush=True)
        chk(s0['n'] > 0 and s0['bak'] == s0['n'] and s0['stOp'] == s0['n'], '로드 직후(광장) 본인 캐릭터 모든 머티리얼 transparent=true · opacity≈0.35', s0)
        # 입장(startTree → applyMyStyle 로 아바타 재질 교체됨)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1200)
        s1 = await pg.evaluate(JS)
        print('MAT_enter1F', json.dumps(s1), flush=True)
        chk(s1['n'] > 0 and s1['bak'] == s1['n'] and s1['stOp'] == s1['n'], '1층 입장(applyMyStyle 로 새 아바타) 후에도 반투명 유지', s1)
        # 옷 갈아입기(setStyle) 후
        await pg.evaluate("() => window.__WT.setStyle({ species: 'cat', fur: 1, scarf: 2, hat: 1 })")
        await pg.wait_for_timeout(500)
        s2 = await pg.evaluate(JS)
        print('MAT_setStyle', json.dumps(s2), flush=True)
        chk(s2['n'] > 0 and s2['bak'] == s2['n'] and s2['stOp'] == s2['n'], '옷 갈아입기(setStyle → applyMyStyle) 후에도 반투명 유지', s2)
        # 다락방 입장/퇴장
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1400)
        s3 = await pg.evaluate(JS)
        await pg.evaluate("() => window.__WT.atticExit()"); await pg.wait_for_timeout(1400)
        s4 = await pg.evaluate(JS)
        print('MAT_attic', json.dumps(s3), json.dumps(s4), flush=True)
        chk(s3['bak'] == s3['n'] and s4['bak'] == s4['n'] and s3['stOp'] == s3['n'] and s4['stOp'] == s4['n'], '다락방 입장/퇴장 후에도 반투명 유지', [s3, s4])
        # 토글 OFF → 정상 불투명 복귀
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.wait_for_timeout(600)
        s5 = await pg.evaluate(JS)
        print('MAT_off', json.dumps(s5), flush=True)
        chk(s5['n'] > 0 and s5['bak'] == 0 and s5['stOp'] == 0 and s5['o35'] == 0 and s5['op'] <= 12, '투명 OFF 토글 → 착용 전 반투명(홍조·눈 반짝임 등 원래 반투명 파츠 9개만) 으로 정확히 복귀 · 0.35 반투명 0개', s5)
        # 다시 ON
        await pg.evaluate("() => window.__WT.stealthToggle(true)")
        await pg.wait_for_timeout(500)
        s6 = await pg.evaluate(JS)
        chk(s6['bak'] == s6['n'] and s6['stOp'] == s6['n'], '다시 투명 ON → 즉시 반투명', s6)
        # 화면 확인용 샷
        await pg.evaluate("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(900)
        try:
            await pg.screenshot(path=TMP + 'stealth_on_plaza.png')
        except Exception as e:
            print('shot skip', e, flush=True)
        print('ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
        print('FAILS', FAILS, flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
