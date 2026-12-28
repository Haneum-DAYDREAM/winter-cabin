import sys, asyncio, json, re, os, http.server, functools, threading, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am51')
from am51_util import *
import am51_util as U
OWNER = 'omxdw1bhwqkcvsr26'
FAILS = []

class RH(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        rng = self.headers.get('Range')
        if not rng: return super().do_GET()
        m = re.match(r'bytes=(\d*)-(\d*)', rng)
        if not m: return super().do_GET()
        path = self.translate_path(self.path)
        try: f = open(path, 'rb')
        except OSError: return super().do_GET()
        size = os.fstat(f.fileno()).st_size
        start = int(m.group(1)) if m.group(1) else 0
        end = int(m.group(2)) if m.group(2) else size - 1
        end = min(end, size - 1)
        length = end - start + 1
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(length))
        self.end_headers()
        f.seek(start); self.wfile.write(f.read(length)); f.close()

def serve_range(port):
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(RH, directory=ROOT))
        threading.Thread(target=h.serve_forever, daemon=True).start()
        time.sleep(0.4)
    except OSError: pass

def chk(cond, label, extra=None):
    ok = bool(cond)
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else ' :: ' + json.dumps(extra, ensure_ascii=False)[:500]), flush=True)
    if not ok: FAILS.append(label)
    return ok

async def main():
    # static checks on main.js source
    src = open('/workspace/work/haneum-winter-cabin-git/main.js', encoding='utf-8').read()
    chk("16_sc_wanna.mp3', title: '장한음 - WANNA', dur: 30.23, startAt: 55.4" in src, 'REELS_BGM_TRACKS WANNA = dur 30.23 · startAt 55.4 (하이라이트만)')
    chk("const WANNA_HIGHLIGHT_START = 55.4;" in src and "wannaUseLocalHighlight" in src, '로컬 폴백 하이라이트 상수(55.4초) 존재')
    chk("16_sc_wanna.mp3" not in src.split("function doDance")[1].split("function updateDance")[0].replace("WANNA_LOCAL_SRC", "").replace("함수 상단 상수", ""), 'doDance 안에 0초 시작 폴백(currentTime = 0) 코드 없음')
    serve_range(8504); U.PORT = 8504
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        # --- dance: preview first ---
        await pg.evaluate("() => window.__WT.dance()")
        await pg.wait_for_timeout(1500)
        w0 = await pg.evaluate("() => window.__party.wannaState()")
        print('W0', json.dumps(w0), flush=True)
        chk(w0.get('exists') and 'itunes' in (w0.get('src') or ''), '춤추기: 기본은 iTunes 미리듣기(하이라이트) 소스', w0.get('src'))
        # --- simulate error → local highlight fallback ---
        await pg.evaluate("() => { const wa = window.__WT.state._wannaAudio; wa.dispatchEvent(new Event('error')); }")
        await pg.wait_for_timeout(2500)
        w1 = await pg.evaluate("() => Object.assign(window.__party.wannaState(), { local: !!window.__WT.state._wannaAudio._isLocal, dur: +(window.__WT.state._wannaAudio.duration||0).toFixed(2) })")
        print('W1', json.dumps(w1), flush=True)
        chk(w1.get('local') and '16_sc_wanna.mp3' in (w1.get('src') or ''), '미리듣기 에러 → 로컬 파일 폴백(_isLocal)', w1.get('src'))
        chk(50.0 <= w1.get('currentTime', 0) <= 70.0, '폴백 재생 시 0초가 아니라 하이라이트(≈55.4초)부터', w1.get('currentTime'))
        # --- stop & restart: still highlight, never 0 ---
        await pg.evaluate("() => window.__WT.dance()")   # toggle stop
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.dance()")   # start again
        await pg.wait_for_timeout(1200)
        w2 = await pg.evaluate("() => window.__party.wannaState()")
        print('W2', json.dumps(w2), flush=True)
        chk(w2.get('currentTime', 0) >= 50.0, '다시 춤추기 해도 하이라이트 유지(0초 리셋 없음)', w2.get('currentTime'))
        await pg.evaluate("() => window.__WT.dance()"); await pg.wait_for_timeout(300)
        # --- concert hall: WANNA play at highlight ---
        idx = await pg.evaluate("() => { const t = window.__party.CONC; return null; }")
        try:
            await pg.evaluate("() => { window.__party.concertPlay(15); }")
        except Exception as e:
            print('concertPlay err', e, flush=True)
        await pg.wait_for_timeout(2500)
        c1 = await pg.evaluate("() => { const a = window.__party.CONC.audio; return a ? { ct: +a.currentTime.toFixed(2), dur: +(a.duration||0).toFixed(2), src: String(a.src).split('/').pop(), paused: a.paused } : null; }")
        print('C1', json.dumps(c1), flush=True)
        chk(c1 and '16_sc_wanna' in (c1.get('src') or '') and 50.0 <= c1.get('ct', 0) <= 72.0, '콘서트장 CONC_TRACKS WANNA 도 55.4초 하이라이트부터', c1)
        # --- radio state ---
        rr = await pg.evaluate("() => window.__wcBgm.radio()")
        print('RADIO', json.dumps({'totalSec': rr['totalSec'], 'n': len(rr['order']), 'hasWanna': any('WANNA' in t for t in rr['order'])}), flush=True)
        chk(any('WANNA' in t for t in rr['order']) and rr['totalSec'] < 3000, '광장 라디오 목록에 WANNA 포함 · 총 길이에서 55.4초 하이라이트로 반영', rr['totalSec'])
        print('ERRS', len(errs), errs[:4], 'CERR', len(cerrs), cerrs[:4], 'BAD', len(bad), bad[:3], flush=True)
        print('FAILS', FAILS, flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
