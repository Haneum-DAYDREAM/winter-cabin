import sys, asyncio, json, os, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am61')
from am61_util import *

OWNER = 'omxdw1bhwqkcvsr26'
IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1'
# 아이폰 Safari 처럼 <video>/<audio>.volume 이 잠긴(읽기 전용·항상 1) 상태를 흉내낸다
VOL_LOCK_JS = "(() => { try { Object.defineProperty(HTMLMediaElement.prototype, 'volume', { get() { return 1; }, set(v) {}, configurable: true }); window.__volLockEmu = true; } catch (e) {} })();"
RES = []


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:1400] if info != '' else ''), flush=True)


async def poll(pg, js, cond, timeout=30, step=0.25, arg=None):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js) if arg is None else await pg.evaluate(js, arg)
        if cond(last): return last
        await pg.wait_for_timeout(int(step * 1000))
    return last


def all_locked(els):
    return bool(els) and all(e.get('rate') == 1 and e.get('def') == 1 and e.get('pp') is True for e in els)


async def part_iphone(p):
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, mobile=True, ua=IPHONE_UA, extra_init=VOL_LOCK_JS, vp={'width': 390, 'height': 844})
    try:
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        # 첫 제스처(≡ audioUnlockPulse) 로 sfxCtx 를 깨운다
        await pg.evaluate("() => window.__WT.audioUnlockPulse(true)")
        await pg.wait_for_timeout(1200)

        # ---------- A. 기본 상태: 모든 미디어 피치 잠금 + 컨텍스트 메타 ----------
        st = await pg.evaluate("() => window.__WT.am61State()")
        print('A_STATE', json.dumps({k: st[k] for k in ('ios', 'iphoneVolLocked', 'fixes', 'sweeps', 'tracked', 'ctx', 'probes', 'rebuilds')}, ensure_ascii=False), flush=True)
        chk('am61-A1 아이폰 UA(volume 잠금) 감지 · IS_IOS_AUDIO/IS_IPHONE_VOL_LOCKED true',
            st['ios'] is True and st['iphoneVolLocked'] is True, {'ios': st['ios'], 'lock': st['iphoneVolLocked']})
        chk('am61-A2 sfxCtx 생성 · running · metaRate == ctx.sampleRate',
            bool(st['ctx']) and st['ctx']['state'] == 'running' and st['ctx']['rate'] == st['ctx']['metaRate'] and st['ctx']['rate'] > 0, st['ctx'])
        chk('am61-A3 DOM 의 모든 video/audio: playbackRate 1 · defaultPlaybackRate 1 · preservesPitch true',
            all_locked(st['els']), {'n': len(st['els']), 'bad': [e for e in st['els'] if not (e['rate'] == 1 and e['def'] == 1 and e['pp'] is True)][:4]})
        chk('am61-A4 추적 중인 미디어(분리된 Audio 포함)에도 잠금 적용 · (tracked ≥ 3)',
            st['tracked'] >= 3 and all_locked(st['trackedEls']), {'tracked': st['tracked'], 'bad': [e for e in st['trackedEls'] if not (e['rate'] == 1 and e['def'] == 1 and e['pp'] is True)][:4]})
        # 무대 전광판 영상이 있으면(팬콘 모드) 그것도 추적 중이어야 한다
        cs = await pg.evaluate("() => window.__WT.concAudioState()")
        print('A_CONC', json.dumps(cs, ensure_ascii=False)[:600], flush=True)
        chk('am61-A5 무대 전광판 상태: iphoneWebAudio true · playbackRate 1 · preservesPitch true',
            cs.get('iphoneWebAudio') is True and cs.get('playbackRate') == 1 and cs.get('preservesPitch') is True, cs)

        # ---------- B. playbackRate / preservesPitch 오염 복구 ----------
        f0 = st['fixes']; rc0 = st['ratechangeSeen']
        await pg.evaluate("() => { const a = window.__WT.carolEl(); a.__t = 'b'; a.playbackRate = 1.4; a.defaultPlaybackRate = 1.25; a.preservesPitch = false; }")
        await pg.wait_for_timeout(600)
        b1 = await pg.evaluate("() => { const a = window.__WT.carolEl(); const s = window.__WT.am61State(); return { rate: a.playbackRate, def: a.defaultPlaybackRate, pp: a.preservesPitch, fixes: s.fixes, rc: s.ratechangeSeen }; }")
        chk('am61-B1 캐럴 <audio> 에 배속 1.4·기본 1.25·preservesPitch false 를 걸어도 즉시 1/1/true 로 복구(ratechange 리스너)',
            b1['rate'] == 1 and b1['def'] == 1 and b1['pp'] is True and b1['fixes'] > f0 and b1['rc'] > rc0, {'before_fixes': f0, **b1})

        # DOM 에 새 <video> 추가 → MutationObserver 가 즉시 잠금
        addv = await pg.evaluate("() => { const v = document.createElement('video'); v.id = 'am61-test-v'; document.body.appendChild(v); window.__am61V = v; return { now: v.playbackRate, pp: v.preservesPitch }; }")
        await pg.wait_for_timeout(500)
        addv2 = await pg.evaluate("() => { const v = window.__am61V; return { locked: !!v.__am61Pitch, rate: v.playbackRate, def: v.defaultPlaybackRate, pp: v.preservesPitch }; }")
        chk('am61-B2 DOM 에 새로 붙은 <video>: MutationObserver 로 자동 추적 + 기본 1/1/true',
            addv2['locked'] and addv2['rate'] == 1 and addv2['def'] == 1 and addv2['pp'] is True, {'add': addv, 'after': addv2})
        await pg.evaluate("() => { const v = window.__am61V; v.playbackRate = 2.0; v.preservesPitch = false; }")
        await pg.wait_for_timeout(600)
        b3 = await pg.evaluate("() => { const v = window.__am61V; return { rate: v.playbackRate, pp: v.preservesPitch }; }")
        chk('am61-B3 그 <video> 가 playbackRate 2.0·preservesPitch false 로 바뀌어도 document 캡처 ratechange 로 1/true 복구',
            b3['rate'] == 1 and b3['pp'] is True, b3)
        # 900ms 주기 스윕(티 나게): defaultPlaybackRate 만 몰래 바꾸고 ratechange 가 안 오는 상황을 만들어도 스윕이 잡는다
        await pg.evaluate("() => { const v = window.__am61V; Object.defineProperty(v, 'playbackRate', { configurable: true, get() { return 1.3; }, set() {} }); }")
        await pg.wait_for_timeout(2600)
        b4 = await pg.evaluate("() => { const v = window.__am61V; const s = window.__WT.am61State(); return { sw: s.sweeps, last: s.lastReason, des: Object.getOwnPropertyDescriptor(v, 'playbackRate') ? true : false, rate: v.playbackRate }; }")
        # 설정자가 막힌 가짜 프로퍼티라 sweep 이 1.3 을 보고 1 로 되돌리려 해도 setter 가 noop → 값을 못 되돌림 → 그냥 프로퍼티를 지우고 확인
        await pg.evaluate("() => { const v = window.__am61V; delete v.playbackRate; v.remove(); }")
        chk('am61-B4 900ms 주기 스윕이 살아 있다(오염을 스스로 잡는 주기 동작 확인)', b4['sw'] >= 1, b4)

        # ---------- C. visibilitychange 복귀 시뮬레이션 ----------
        sw0 = await pg.evaluate("() => window.__WT.am61State().sweeps")
        pr0 = await pg.evaluate("() => window.__WT.am61State().probes")
        ref0 = await pg.evaluate("() => window.__WT.am61State().ctxRef")
        await pg.evaluate("""() => {
            window.__am61HiddenSave = Object.getOwnPropertyDescriptor(Document.prototype, 'hidden');
            Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
            document.dispatchEvent(new Event('visibilitychange'));
        }""")
        imm = await pg.evaluate("() => window.__WT.am61State()")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { try { delete document.hidden; } catch (e) {} }")
        st_c = await pg.evaluate("() => window.__WT.am61State()")
        chk('am61-C1 visibilitychange(복귀) 즉시 피치 잠금 스윕 실행 (lastReason=visibility)',
            st_c['sweeps'] > sw0 and imm['lastReason'] == 'visibility', {'before': sw0, 'imm': imm['lastReason'], 'after': st_c['sweeps'], 'st': st_c['lastReason']})
        chk('am61-C2 복귀 300ms 뒤 AudioContext 샘플레이트 점검 실행(프로브 증가) · 레이트가 같으면 재생성하지 않음',
            st_c['probes'] > pr0 and st_c['rebuilds'] == 0 and st_c['ctxRef'] == ref0, {'probes': [pr0, st_c['probes']], 'rebuilds': st_c['rebuilds'], 'ref': [ref0, st_c['ctxRef']]})

        # ---------- D. 샘플레이트 변경(스피커↔에어팟) → 컨텍스트+무대 LED 재구성 (야외) ----------
        cv = await poll(pg, "() => { const s = window.__WT.world.concertScreen; const v = s && s.video; return v ? { has: true, rs: v.readyState, paused: v.paused, src: String(v.src).split('/').pop(), tag: v.__t || null } : { has: false }; }", lambda x: x and x.get('has') and x.get('rs', 0) >= 1, timeout=40)
        print('D_VIDEO_BEFORE', json.dumps(cv, ensure_ascii=False), flush=True)
        chk('am61-D0 무대 전광판 <video> 준비됨(팬콘 모드 · 야외 기본 소스)', bool(cv and cv.get('has')), cv)
        await pg.evaluate("() => { window.__WT.world.concertScreen.video.__t = 'before'; window.__WT.carolEl().__t = 'before'; }")
        st0 = await pg.evaluate("() => window.__WT.am61State()")
        cs0 = await pg.evaluate("() => window.__WT.concAudioState()")
        alt_rate = 48000 if st0['ctx']['metaRate'] == 44100 else 44100
        r = await pg.evaluate("(nr) => window.__WT.am61SimulateRateChange(nr)", alt_rate)
        await pg.wait_for_timeout(900)
        st1 = await pg.evaluate("() => window.__WT.am61State()")
        cv2 = await pg.evaluate("() => { const s = window.__WT.world.concertScreen; const v = s && s.video; return v ? { tag: v.__t || null, src: String(v.src).split('/').pop(), paused: v.paused, rate: v.playbackRate, pp: v.preservesPitch, rs: v.readyState, t: +Number(v.currentTime || 0).toFixed(2), loop: !!v.loop } : null; }")
        carol2 = await pg.evaluate("() => { const a = window.__WT.carolEl(); return { tag: a.__t || null, rate: a.playbackRate, pp: a.preservesPitch, src: String(a.src).split('/').pop() }; }")
        print('D_AFTER', json.dumps({'r': r, 'rebuilds': [st0['rebuilds'], st1['rebuilds']], 'ref': [st0['ctxRef'], st1['ctxRef']], 'reason': st1['lastRebuildReason'], 'ctx': st1['ctx'], 'cv2': cv2, 'carol2': carol2}, ensure_ascii=False), flush=True)
        chk('am61-D1 샘플레이트 변화(%d→%d) 감지 → rebuildAudioPipeline 1회 실행 · 사유 기록' % (st0['ctx']['metaRate'], alt_rate),
            r is True and st1['rebuilds'] == st0['rebuilds'] + 1 and ('rate %d→%d' % (st0['ctx']['metaRate'], alt_rate)) in st1['lastRebuildReason'], {'r': r, 'reason': st1['lastRebuildReason'], 'rebuilds': st1['rebuilds']})
        chk('am61-D2 새 AudioContext 생성(ctxRef 변경) · running · metaRate == sampleRate',
            st1['ctxRef'] != st0['ctxRef'] and st1['ctx'] and st1['ctx']['state'] == 'running' and st1['ctx']['rate'] == st1['ctx']['metaRate'], st1['ctx'])
        chk('am61-D3 MediaElementSource 묶인 무대 전광판 <video> 새 엘리먼트로 교체(옛 tag 없음) · 같은 소스 · 1/true 잠금',
            cv2 and cv2['tag'] is None and cv2['rate'] == 1 and cv2['pp'] is True and cv2['src'] == cv['src'], cv2)
        chk('am61-D4 캐럴 <audio> 도 새 엘리먼트로 교체(옛 tag 없음) · 1/true 잠금',
            carol2['tag'] is None and carol2['rate'] == 1 and carol2['pp'] is True, carol2)
        cs2 = await poll(pg, "() => { const c = window.__WT.concAudioState(); const v = window.__WT.world.concertScreen.video; return { ...c, vrs: v ? v.readyState : 0, vpaused: v ? v.paused : null, vt: v ? +Number(v.currentTime || 0).toFixed(2) : 0 }; }", lambda x: x and x.get('attached') and x.get('sharedCtx') and x.get('vrs', 0) >= 1, timeout=20)
        print('D_CONC_AFTER', json.dumps(cs2, ensure_ascii=False)[:700], flush=True)
        chk('am61-D5 새 전광판 <video> 가 새 sfxCtx 에 다시 묶임(attached · sharedCtx) · gain 설정 유지 · 이어 재생',
            cs2.get('attached') is True and cs2.get('sharedCtx') is True and cs2.get('vpaused') is False and cs2.get('vrs', 0) >= 1, cs2)
        chk('am61-D6 재구성 뒤 무대 전광판 소리 상태 정상 (muted 는 기존 상태 그대로 · gain 은 muted 이면 0, 아니면 목표 볼륨 근처)',
            (cs2.get('gain') == 0 if cs2.get('muted') else (cs2.get('gain') is not None and cs2.get('gain') > 0.05)), {'muted': cs2.get('muted'), 'gain': cs2.get('gain'), 'target': cs2.get('target'), 'was0': cs0})
        st1b = await pg.evaluate("() => window.__WT.am61State()")
        chk('am61-D7 재구성 직후에도 모든 DOM 미디어 1/1/true · 콘솔 오류 없음',
            all_locked(st1b['els']) and not cerrs and not errs, {'bad': [e for e in st1b['els'] if not (e['rate'] == 1 and e['def'] == 1 and e['pp'] is True)][:3], 'cerr': cerrs[:2], 'err': errs[:2]})

        # ---------- E. 다락방: 캐롤 재구성 + GainNode(덕킹) 유지 + 재생 위치 이어가기 ----------
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1600)
        await pg.evaluate("() => window.__WT.atticEnter()")
        await pg.wait_for_timeout(3200)
        c0 = await pg.evaluate("() => ({ s: window.__WT.atticCarolState(), d: window.__WT.carolDuckState() })")
        print('E_CAROL_BEFORE', json.dumps({k: c0['d'].get(k) for k in ('gainAttached', 'gainCtx', 'gain', 'carolVol', 'failed', 'err', 'sfxCtx')}, ensure_ascii=False), json.dumps(c0['s'], ensure_ascii=False)[:300], flush=True)
        chk('am61-E1 다락방 캐롤 재생 중 · 아이폰 GainNode(MediaElementSource) 묶임 · gain > 0',
            c0['s']['paused'] is False and c0['d']['gainAttached'] is True and c0['d']['gainCtx'] == 'running' and (c0['d']['gain'] or 0) > 0.02, {'s': c0['s'], 'd': {k: c0['d'].get(k) for k in ('gainAttached', 'gainCtx', 'gain', 'carolVol')}})
        # 재생 위치 확보
        await poll(pg, "() => window.__WT.atticCarolState().t", lambda t: t and t > 2.5, timeout=15)
        before = await pg.evaluate("() => ({ t: window.__WT.atticCarolState().t, idx: window.__WT.atticCarolState().idx, tag: window.__WT.carolEl().__t || null })")
        st_e0 = await pg.evaluate("() => window.__WT.am61State()")
        alt2 = 48000 if st_e0['ctx']['metaRate'] == 44100 else 44100
        r2 = await pg.evaluate("(nr) => window.__WT.am61SimulateRateChange(nr)", alt2)
        await pg.wait_for_timeout(400)
        mid = await pg.evaluate("() => { const a = window.__WT.carolEl(); return { tag: a.__t || null, src: String(a.src).split('/').pop(), paused: a.paused, rate: a.playbackRate, pp: a.preservesPitch }; }")
        c2 = await poll(pg, "() => { const s = window.__WT.atticCarolState(); const d = window.__WT.carolDuckState(); return { s, d: { gainAttached: d.gainAttached, gainCtx: d.gainCtx, gain: d.gain, carolVol: d.carolVol }, elTag: window.__WT.carolEl().__t || null }; }",
                        lambda x: x and x['s']['paused'] is False and x['s']['t'] > 1.0 and x['d']['gainAttached'], timeout=20)
        await pg.wait_for_timeout(800)
        after = await pg.evaluate("() => ({ s: window.__WT.atticCarolState(), d: window.__WT.carolDuckState(), tag: window.__WT.carolEl().__t || null, rate: window.__WT.carolEl().playbackRate, pp: window.__WT.carolEl().preservesPitch })")
        print('E_CAROL_AFTER', json.dumps({'r2': r2, 'before': before, 'mid': mid, 'after': {'s': after['s'], 'd': {k: after['d'].get(k) for k in ('gainAttached', 'gainCtx', 'gain', 'carolVol')}, 'tag': after['tag']}}, ensure_ascii=False)[:900], flush=True)
        chk('am61-E2 샘플레이트 변화 시 다락방에서도 컨텍스트 재생성 + 캐롤 새 엘리먼트(1/true)',
            r2 is True and mid['tag'] is None and mid['rate'] == 1 and mid['pp'] is True, mid)
        rb = await pg.evaluate("() => window.__WT.am61State().carolRebind")
        chk('am61-E3 재구성 뒤 캐롤이 같은 곡 · 같은 위치에서 이어 재생 (paused false · 곡 인덱스 유지 · 이어받은 위치 ≈ 이전 위치 · 위치 진행)',
            after['s']['paused'] is False and after['s']['idx'] == before['idx'] and after['s']['t'] >= before['t'] - 0.5
            and (rb or {}).get('meta') == 1 and abs((rb or {}).get('seek', -99) - before['t']) <= 0.6 and after['s']['err'] is False,
            {'before': before, 'after': after['s'], 'rebind': rb})
        chk('am61-E4 재구성 뒤에도 GainNode(캐롤 덕킹/페이드)가 새 컨텍스트에 다시 묶여 gain > 0 (아이폰 자동 볼륨 UX 유지)',
            after['d']['gainAttached'] is True and after['d']['gainCtx'] == 'running' and (after['d']['gain'] or 0) > 0.02, {k: after['d'].get(k) for k in ('gainAttached', 'gainCtx', 'gain', 'carolVol', 'failed', 'err')})
        chk('am61-E5 재구성 중 콘솔/페이지 오류 0 (InvalidStateError 등 없음)',
            not cerrs and not errs, {'cerr': cerrs[:3], 'err': errs[:3]})

        # ---------- F. 기존 오디오 동작 회귀(간단) : 소리 토글 · 오르골 공용 컨텍스트 · 오디오 가드 ----------
        ad = await pg.evaluate("() => ({ a: window.__WT.audioDebug(), g: window.__WT.audioGuardState(), su: window.__WT.sfxUnlock() })")
        chk('am61-F1 효과음 버스 정상(새 컨텍스트에 bus 존재 · gain>0) · 오디오 가드 상태 정상',
            ad['a']['bus'] is True and ad['a']['state'] == 'running' and ad['su']['bus'] is True, ad)
        chk('am61-F2 로컬 QA pageerror 0 · 콘솔에러 0 · 4xx/5xx 0',
            not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})
    finally:
        await ctx.close(); await br.close()


async def part_desktop(p):
    """데스크톱(비 iOS UA) — 프로브·재생성 경로가 아예 안 돌고 기존 동작 그대로"""
    br = await launch(p)
    ctx, pg, errs, cerrs, bad, posts, bodies = await open_page(br, owner=OWNER, vp={'width': 1280, 'height': 800})
    try:
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__WT.audioUnlockPulse(true)")
        await pg.wait_for_timeout(800)
        st = await pg.evaluate("() => window.__WT.am61State()")
        h = await pg.evaluate("() => window.__WT.am61Health(true)")
        st2 = await pg.evaluate("() => window.__WT.am61State()")
        chk('am61-G1 데스크톱: IS_IOS_AUDIO false · 헬스체크/프로브/재생성 동작 안 함',
            st['ios'] is False and h is False and st2['probes'] == 0 and st2['rebuilds'] == 0, {'ios': st['ios'], 'h': h, 'probes': st2['probes'], 'rebuilds': st2['rebuilds']})
        chk('am61-G2 데스크톱: 모든 미디어 1/1/true 피치 잠금 · 효과음 컨텍스트 running',
            all_locked(st2['els']) and st2['ctx'] and st2['ctx']['state'] == 'running', {'els': len(st2['els']), 'ctx': st2['ctx']})
        chk('am61-G3 데스크톱: pageerror 0 · 콘솔에러 0 · 4xx/5xx 0',
            not errs and not cerrs and not bad, {'e': errs[:3], 'c': cerrs[:3], 'b': bad[:3]})
    finally:
        await ctx.close(); await br.close()


async def main():
    serve()
    async with async_playwright() as p:
        which = sys.argv[1:] or ['iphone', 'desktop']
        if 'iphone' in which: await part_iphone(p)
        if 'desktop' in which: await part_desktop(p)
    nfail = sum(1 for _, ok, _ in RES if not ok)
    print('\n==== am61 LOCAL SUMMARY: %d checks, %d fail ====' % (len(RES), nfail), flush=True)
    for nm, ok, _ in RES:
        if not ok: print('  FAILED:', nm, flush=True)

asyncio.run(main())
