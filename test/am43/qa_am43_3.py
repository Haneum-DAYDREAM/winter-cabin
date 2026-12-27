"""am43 QA (3/3) — 2층 오디오·노래방: 캐롤 자동 재개(제스처) · 자동 다음 곡 · 노래방 10채널 모달 · 전광판 · 윤 이사 대사 · 효과음 재개 펄스"""
import os, sys, json, asyncio, time, math
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

PASS = []; FAIL = []
def ok(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail)[:260] if detail else ''), flush=True)

async def poll(fn, cond, timeout=10.0, step=0.25):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1000)
        await to_attic(pg, 1200)
        await pg.wait_for_timeout(800)

        # ---- #4/#14 캐롤 기본 재생 + auto-next ----
        c0 = await pg.evaluate("() => ({ c: window.__WT.atticCarol(), wd: window.__WT.carolWd(), loop: window.__WT.carolLoopFlag() })")
        ok('#14 carol_loop_false', c0['loop'] is False, c0['loop'])
        ok('#14 carol_playing', c0['c']['playing'] is True and c0['c']['paused'] is False, {k: c0['c'][k] for k in ('playing', 'paused', 'idx', 'src')})
        idx0 = c0['c']['idx']
        # 메타데이터(readyState>=2) 로드 후 끝으로 보내기 (로드 전 duration=NaN 이면 skip 이 무시됨)
        rs = await poll(lambda: pg.evaluate("() => window.__WT.atticCarolState().rs"), lambda v: v is not None and v >= 2, 20, 0.4)
        dur = await pg.evaluate("() => window.__WT.carolDur()")
        print('carol readyState', rs, 'dur', dur, flush=True)
        # 로컬 SimpleHTTP 서버는 Range 미지원(seek 불가) → 브라우저의 'ended' 대신 ended 이벤트를 직접 발생시켜 자동 다음 곡 핸들러 검증
        seek_ok = await pg.evaluate("() => { const a = window.__WT.carolEl(); try { a.currentTime = (a.duration || 0) - 0.2; return a.currentTime > 1; } catch (e) { return false; } }")
        print('seek possible?', seek_ok, flush=True)
        if not seek_ok:
            await pg.evaluate("() => { const a = window.__WT.carolEl(); a.dispatchEvent(new Event('ended')); }")
        nx = await poll(lambda: pg.evaluate("() => ({ c: window.__WT.atticCarol(), wd: window.__WT.carolWd() })"), lambda r: r['c']['idx'] != idx0 and r['c']['paused'] is False, 15, 0.3)
        ok('#14 auto_next_on_ended', nx['c']['idx'] != idx0 and nx['c']['paused'] is False, f"idx {idx0}->{nx['c']['idx']} src={nx['c']['src']} seek={seek_ok}")

        # ---- #4 끊긴 캐롤 → 일반 화면 터치로 자동 재개 (음소거 버튼 없이) ----
        st = await pg.evaluate("""() => { const W = window.__WT; W.atticCarolForceBreak(); return { c: W.atticCarol(), wd: W.carolWd() }; }""")
        print('after force break', json.dumps({k: st['c'][k] for k in ('paused', 'idx')}), 'pulses', st['wd']['pulses'], flush=True)
        await pg.evaluate("() => window.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")
        wd2 = await pg.evaluate("() => window.__WT.carolWd()")
        ok('#4 gesture_pulse_fired', (wd2['pulses'] or 0) > (st['wd']['pulses'] or 0), f"pulses {st['wd']['pulses']} -> {wd2['pulses']}")
        res = await poll(lambda: pg.evaluate("() => window.__WT.atticCarol()"), lambda r: r['paused'] is False, 8, 0.25)
        ok('#4 gesture_resumes_carol', res['paused'] is False, {k: res[k] for k in ('playing', 'paused', 'idx')})

        # ---- 노래방 모달 10채널 + 전광판 ----
        ch = await pg.evaluate("() => window.__WT.karaokeChannels()")
        ok('#16 channels_10', len(ch) == 10 and ch[0]['kind'] == 'mp4' and sum(1 for c in ch if c['kind'] == 'yt') == 9, (len(ch), ch[0]['kind']))
        ok('#16 yt_embeds_nocookie', all(('youtube-nocookie.com/embed/' in (c['embed'] or '')) for c in ch if c['kind'] == 'yt'), ch[1]['embed'])
        k0 = await pg.evaluate("() => window.__WT.karaokeState()")
        ok('#16 walltv_default_cartoon_video', k0['tv']['channel'] == 0 and k0['tv']['mapKind'] == 'video' and k0['tv']['hasVideo'] and k0['tv']['videoMuted'] is True and k0['tv']['videoLoop'] is True, k0['tv'])
        ok('#16 walltv_playing_muted', k0['tv']['videoPaused'] is False, k0['tv'])

        await pg.evaluate("() => window.__WT.openKaraoke()")
        await pg.wait_for_timeout(600)
        km = await poll(lambda: pg.evaluate("() => window.__WT.karaokeState()"), lambda r: r['open'] is True and r['paused'] is False, 10)
        ok('#16 modal_open_cartoon', km['open'] is True and km['modalOn'] is True and km['kind'] == 'mp4' and 'tv_cartoon_karaoke.mp4' in (km['src'] or ''), {k: km[k] for k in ('open', 'modalOn', 'idx', 'src', 'paused')})
        ok('#16 modal_pauses_carol', km['carolPaused'] is True and km['carolWant'] is False, (km['carolPaused'], km['carolWant']))
        ok('#16 modal_cartoon_tv_paused', km['tv']['videoPaused'] is True, km['tv'])

        await pg.evaluate("() => window.__WT.karaokeSelect(2)")
        await pg.wait_for_timeout(500)
        ky = await poll(lambda: pg.evaluate("() => window.__WT.karaokeState()"), lambda r: r['idx'] == 2, 4)
        ok('#16 select_yt_channel', ky['idx'] == 2 and ky['kind'] == 'yt' and ky['ytOn'] is True and 'IhMTIc54iWk' in (ky['iframeSrc'] or '') and 'youtube-nocookie.com/embed/' in (ky['iframeSrc'] or ''), {k: ky[k] for k in ('idx', 'kind', 'ytOn', 'iframeSrc', 'paused')})
        ok('#16 select_yt_tv_card', ky['tv']['channel'] == 2 and ky['tv']['mapKind'] == 'canvas', ky['tv'])
        await pg.evaluate("() => window.__WT.karaokeSelect(-1)")
        await pg.wait_for_timeout(300)
        kw = await pg.evaluate("() => window.__WT.karaokeState()")
        ok('#16 prev_wraps_to_10', kw['idx'] == 9 and kw['ytOn'] is True and 'XV9cB3eV_Ro' in (kw['iframeSrc'] or ''), {k: kw[k] for k in ('idx', 'iframeSrc')})
        await pg.evaluate("() => window.__WT.karaokeSelect(0)")
        await pg.wait_for_timeout(500)
        kb = await pg.evaluate("() => window.__WT.karaokeState()")
        ok('#16 back_to_cartoon_clears_iframe', kb['idx'] == 0 and kb['ytOn'] is False and (kb['iframeSrc'] in ('about:blank', '', None)) and kb['tv']['mapKind'] == 'video', {k: kb[k] for k in ('idx', 'ytOn', 'iframeSrc')})

        await pg.evaluate("() => window.__WT.closeKaraoke()")
        await pg.wait_for_timeout(500)
        kc = await poll(lambda: pg.evaluate("() => ({ k: window.__WT.karaokeState(), c: window.__WT.atticCarol() })"), lambda r: r['k']['open'] is False and r['c']['paused'] is False, 12)
        ok('#16 close_modal_clears_iframe', kc['k']['open'] is False and kc['k']['modalOn'] is False and (kc['k']['iframeSrc'] in ('about:blank', '', None)), {k: kc['k'][k] for k in ('open', 'modalOn', 'iframeSrc')})
        ok('#4 close_modal_resumes_carol', kc['c']['paused'] is False and kc['k']['carolWant'] is True, {k: kc['c'][k] for k in ('playing', 'paused', 'src')})
        ok('#16 close_modal_resumes_tv', kc['k']['tv']['videoPaused'] is False, kc['k']['tv'])

        # ---- #15 윤성모 이사 대사에 '네, 알겠습니다, 대표님.' ----
        yl = await pg.evaluate("() => window.__WT.yoonLines()")
        bp = await pg.evaluate("() => window.__WT.banterPairs()")
        ok('#15 yoon_correction_lines', any('네, 알겠습니다, 대표님.' in x for x in yl), yl[-3:])
        ok('#15 banter_pairs', sum(1 for p in bp if '네, 알겠습니다, 대표님.' in p[1]) >= 3, sum(1 for p in bp if '네, 알겠습니다, 대표님.' in p[1]))
        ypos = await pg.evaluate("() => { const s = window.__WT.yoonState(); return [s.x, s.z]; }")
        await pg.evaluate("(p) => { const W = window.__WT; const y = W.player.pos.y; W.player.pos.set(p[0] + 1.6, y, p[1] + 0.5); W.player.baseY = y; W.deer.root.position.copy(W.player.pos); }", ypos)
        await pg.wait_for_timeout(800)
        seen = set()
        for i in range(24):
            await pg.evaluate("() => window.__WT.yoonPoke()")
            await pg.wait_for_timeout(120)
            s = await pg.evaluate("() => window.__WT.yoonState()")
            if s.get('say'): seen.add(s['say'])
            for b in (s.get('bubbles') or []): seen.add(b)
        ok('#15 yoon_poke_says_phrase', any('네, 알겠습니다, 대표님.' in x for x in seen), list(seen)[:8])

        # ---- 자동 재개 펄스(효과음) ----
        s0 = await pg.evaluate("() => window.__WT.sfxUnlock()")
        await pg.evaluate("() => window.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")
        await pg.wait_for_timeout(300)
        s1 = await pg.evaluate("() => window.__WT.sfxUnlock()")
        ok('sfx.pulse_on_gesture', (s1['pulses'] or 0) > (s0['pulses'] or 0) and s1['ctx'] == 'running' and (s1['busGain'] or 0) > 0.05, s1)
        tt = await pg.evaluate("() => window.__WT.ttKeepState()")
        ok('tailtag.state_readable', tt is not None and 'bgm' in tt, {k: tt.get(k) for k in ('ttKeep', 'bgmKeep', 'concertApplied') if k in tt})

        print('SUCCESS', len(PASS), 'FAIL', len(FAIL), FAIL, flush=True)
        print('errs', errs[:4], 'cerrs', cerrs[:4], 'bad', bad[:4], flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
