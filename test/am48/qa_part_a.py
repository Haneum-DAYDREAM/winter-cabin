import sys, asyncio, json
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am48')
from am48_util import *
OWNER = 'omxdw1bhwqkcvsr26'

async def main():
    serve()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad, posts = await open_page(br, owner=OWNER)
        print('READY', await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"), flush=True)

        # ---------- A1 stealth default ON ----------
        s0 = await pg.evaluate("() => window.__WT.stealthState()")
        bi = await pg.evaluate("() => ({ myInfo: window.__WT.myInfo(), btnDisp: getComputedStyle(document.getElementById('btn-stealth')).display, btnVis: !!document.getElementById('btn-stealth').offsetParent })")
        print('A1 stealth_initial', json.dumps(s0, ensure_ascii=False), '| btn', json.dumps(bi, ensure_ascii=False), flush=True)
        probe = await pg.evaluate("() => window.__WT.stealthFetchProbe()")
        s1 = await pg.evaluate("() => ({ st: window.__WT.stealthState(), posts: window.__WT._stealthBlockedDb || 0, bcBlocked: window.__WT._bcBlocked || 0, bcLog: (window.__WT.bcLog(8)||[]) })")
        print('A1 probe', json.dumps(probe), '| after', json.dumps(s1, ensure_ascii=False)[:900], '| posts_to_net', posts[:6], flush=True)
        await pg.click('#btn-stealth'); await pg.wait_for_timeout(400)
        print('A1 toggleOFF', json.dumps(await pg.evaluate("() => window.__WT.stealthState()"), ensure_ascii=False), flush=True)
        await pg.click('#btn-stealth'); await pg.wait_for_timeout(400)
        print('A1 toggleON', json.dumps(await pg.evaluate("() => window.__WT.stealthState()"), ensure_ascii=False), flush=True)

        # ---------- A2 candle toast (new year) ----------
        await pg.evaluate("() => window.__WT.teleport(64, -27.5)")
        shown = False
        for _ in range(30):
            if await pg.evaluate("() => document.getElementById('ctx-cake').classList.contains('show')"): shown = True; break
            await pg.wait_for_timeout(400)
        await pg.evaluate("() => { try { window.__party.setCakeCandles(71, { toast: false }); } catch (e) {} }")
        await pg.wait_for_timeout(300)
        await pg.click('#ctx-cake'); await pg.wait_for_timeout(500)
        toastTxt = await pg.evaluate("() => ({ txt: document.getElementById('toast').textContent, show: document.getElementById('toast').classList.contains('show'), cnt: window.__party.CAKE_FX ? window.__party.CAKE_FX.count : null, ny: (() => { try { return isNewYearCakeDate(); } catch (e) { return null; } })() })")
        print('A2 candle ctxShown', shown, json.dumps(toastTxt, ensure_ascii=False), flush=True)

        # ---------- A3 polaroid frame ----------
        await pg.evaluate("() => { const b = document.getElementById('btn-photo'); if (b) b.click(); }")
        for _ in range(20):
            ok = await pg.evaluate("() => { const ph = document.getElementById('photo'); const im = document.getElementById('photo-img'); return !!(ph && ph.classList.contains('open') && im && im.src && im.src.startsWith('data:image') && im.naturalWidth > 300); }")
            if ok: break
            await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(800)
        ps = await pg.evaluate("() => ({ src: (document.getElementById('photo-img').src || '').slice(0, 24), w: document.getElementById('photo-img').naturalWidth, h: document.getElementById('photo-img').naturalHeight, open: document.getElementById('photo').classList.contains('open') })")
        await pg.locator('#photo-img').screenshot(path=DL + 'am48_polaroid_ivory_blue.png')
        print('A3 polaroid', json.dumps(ps, ensure_ascii=False), flush=True)
        await pg.evaluate("() => { const b = document.getElementById('photo-close'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)

        # ---------- A4 cabin mute button ----------
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1600)
        js_m = """() => { const b=document.getElementById('btn-sound'); const r=window.__WT.world.roomTV; const v=r&&r.video;
          let vtv=null; try { vtv = window.__WT.verticalTvNow ? window.__WT.verticalTvNow() : null; } catch(e){}
          return { btn: { text:b.textContent, title:b.title, cls:b.className }, rMuted: r?!!r.muted:null, vMuted: v?!!v.muted:null, vPaused: v?!!v.paused:null, userMuted: (()=>{ try { return window.__WT.verticalTvNow().userMuted; } catch(e){ return null; } })(), pending: vtv?vtv.soundPending:null, health: window.__WT.audioReunlockState ? window.__WT.audioReunlockState().fixes : null }; }"""
        print('A4 cabin before', json.dumps(await pg.evaluate(js_m), ensure_ascii=False), flush=True)
        await pg.click('#btn-sound'); await pg.wait_for_timeout(350)
        print('A4 cabin click1', json.dumps(await pg.evaluate(js_m), ensure_ascii=False), flush=True)
        await pg.wait_for_timeout(2400)
        # 다른 곳 터치(캔버스) — 자동 복구가 되살리지 않아야 함
        await pg.mouse.click(640, 430); await pg.wait_for_timeout(600)
        print('A4 cabin after_wait+tap', json.dumps(await pg.evaluate(js_m), ensure_ascii=False), flush=True)
        await pg.click('#btn-sound'); await pg.wait_for_timeout(600)
        print('A4 cabin click2', json.dumps(await pg.evaluate(js_m), ensure_ascii=False), flush=True)
        await pg.click('#btn-sound'); await pg.wait_for_timeout(400)
        print('A4 cabin click3', json.dumps(await pg.evaluate(js_m), ensure_ascii=False), flush=True)
        await pg.click('#btn-sound'); await pg.wait_for_timeout(300)   # 원복(소리 ON)

        # ---------- A5 Taeyang cabin nap ----------
        await pg.evaluate("() => { const W=window.__WT; W.taeyang.task=null; W.taeyang.petT=-1; W.taeyangPut(15.2, -9.15, 0); }")
        await pg.wait_for_timeout(200)
        st = await force_sleep(pg)
        m = await pg.evaluate(MEASURE_JS)
        print('A5 cabin nap measure', json.dumps(m, ensure_ascii=False), flush=True)
        # 연출용: zZz 스폰 대기
        await pg.wait_for_timeout(900)
        oy = await pg.evaluate("() => window.__WT.world.roomOriginY")
        cx, cz = 15.2, -9.15
        await canvas_shot(pg, TMP + 'taeyang_front.png', {'tx': cx, 'ty': oy + 0.42, 'tz': cz, 'yaw': -1.029, 'pitch': 0.20, 'dist': 4.6, 'hideDeer': True}, fov=46)
        await canvas_shot(pg, TMP + 'taeyang_side.png', {'tx': cx, 'ty': oy + 0.42, 'tz': cz, 'yaw': -1.029 + 1.5, 'pitch': 0.10, 'dist': 4.4, 'hideDeer': True}, fov=46)
        await canvas_shot(pg, TMP + 'taeyang_top.png', {'tx': cx, 'ty': oy + 0.42, 'tz': cz, 'yaw': -1.029, 'pitch': 0.95, 'dist': 4.2, 'hideDeer': True}, fov=46)
        hcat([TMP + 'taeyang_front.png', TMP + 'taeyang_side.png', TMP + 'taeyang_top.png'], DL + 'am48_taeyang_cushion_fix.png')
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.wait_for_timeout(300)

        # ---------- A6 Halligalli bots ----------
        await pg.evaluate("() => window.__WT.joinHalliQueue()"); await pg.wait_for_timeout(700)
        await pg.screenshot(path=TMP + 'hg_modal.png')
        await pg.click('#hg-botpick .hg-botbtn[data-bots="3"]'); await pg.wait_for_timeout(900)
        r0 = await pg.evaluate("""() => { const W=window.__WT, hg=W.hgRef(); const rm=hg.rooms[hg.myRoom];
          return { myRoom: hg.myRoom, active: rm.active, finished: rm.finished, n: rm.players.length,
            players: rm.players.map(p=>({id:p.id, nick:p.nick, icon:p.icon, bot:!!p.bot, cards:p.deck.length+p.open.length})),
            queue: rm.queue.map(u=>u.nick), modalOn: document.getElementById('hg-modal').classList.contains('on'),
            seats: [...document.querySelectorAll('#hg-seats .hg-seat .hg-sname')].map(e=>e.textContent.trim()),
            msg: rm.msg, toast: document.getElementById('toast').textContent }; }""")
        print('A6 start3', json.dumps(r0, ensure_ascii=False), flush=True)
        await pg.locator('.hg-board').screenshot(path=TMP + 'hg_board4.png')
        await pg.wait_for_timeout(400)
        # 결정론적 봇 동작 검증: 오종(땡) · 정답 종치기
        det = await pg.evaluate("""async () => { const W=window.__WT, hg=W.hgRef(); const rno=hg.myRoom; const rm=hg.rooms[rno];
          const out = {};
          const sleep = (ms) => new Promise(r=>setTimeout(r, ms));
          // 1) 5개 아닌 상태 만들기: 모두 open 비우고 딸기 1개만
          rm.players.forEach(p=>{ p.open = []; p.out = false; if (p.deck.length < 5) p.deck.push('s1'); });
          rm.turnIdx = 0; rm.turnEndsAt = Date.now() + 6000; rm.bellLock = false;
          rm.players[0].open = ['s1'];
          rm.players[1].deck.unshift('b1'); rm.players[2].deck.unshift('l1'); rm.players[3].deck.unshift('p1');
          rm.bellLock = false; // ensure
          const ai = W.hgBotAI()[rno];
          ai['hg-bot-cocoa'] = { bellAt: 0, errAt: Date.now() - 1 };
          const cocoaBefore = rm.players.find(p=>p.id==='hg-bot-cocoa').deck.length;
          await sleep(800);
          const cocoaAfter = rm.players.find(p=>p.id==='hg-bot-cocoa').deck.length;
          out.wrong = { msg: rm.msg, delta: cocoaAfter - cocoaBefore, msgHas: rm.msg.includes('핫초코') && rm.msg.includes('땡') };
          // 2) 5개 맞는 상태: 딸기 3 + 딸기 2
          rm.players.forEach(p=>{ p.open = []; p.out = false; if (p.deck.length < 5) p.deck.push('s2'); });
          rm.players[0].open = ['s3']; rm.players[1].open = ['s2'];
          rm.bellLock = true; await sleep(420); rm.bellLock = false;
          const snowBefore = rm.players.find(p=>p.id==='hg-bot-snow').deck.length;
          const matchNow = !!W.getHgFiveMatch(rm);
          ai['hg-bot-snow'] = { bellAt: Date.now() - 1, errAt: 0 };
          await sleep(800);
          const after = rm.players.find(p=>p.id==='hg-bot-snow');
          out.correct = { matchBefore: matchNow, msg: rm.msg, snowDelta: after.deck.length - snowBefore, msgHas: rm.msg.includes('눈송이') && rm.msg.includes('딸기 5개') };
          return out; }""")
        print('A6 deterministic', json.dumps(det, ensure_ascii=False), flush=True)
        print('A6 det room', json.dumps(await pg.evaluate("""() => { const W=window.__WT, hg=W.hgRef(); const rm=hg.rooms[hg.myRoom]; return { active: rm.active, finished: rm.finished, msg: rm.msg, players: rm.players.map(p=>({nick:p.nick, out:!!p.out, cards:p.deck.length+p.open.length})) }; }"""), ensure_ascii=False), flush=True)

        # 방 나가고 새 4인 게임으로 빠른 오토플레이 (봇 종치기·턴·탈락·우승 확인)
        await pg.evaluate("() => window.__WT.leaveHalliQueue()"); await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__WT.hgBotQuickStart(3)"); await pg.wait_for_timeout(800)
        auto = await pg.evaluate("""async () => { const W=window.__WT, hg=W.hgRef(); const rno=hg.myRoom; const rm=hg.rooms[rno];
          const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
          const msgs=[]; let last=''; let flips=0; let myRings=0; const t0=Date.now(); let matchWaitStart=0;
          while (rm.active && Date.now()-t0 < 105000) {
            if (rm.msg && rm.msg !== last) { last = rm.msg; if (msgs.length < 60) msgs.push(rm.msg); }
            const match = W.getHgFiveMatch(rm);
            if (match) {
              if (!matchWaitStart) matchWaitStart = Date.now();
              if (Date.now() - matchWaitStart > 5200 && !rm.bellLock) { W.doHgBell(rno, W.myInfo().id); myRings++; matchWaitStart = 0; }
              await sleep(110); continue;
            }
            matchWaitStart = 0;
            const cur = rm.players[rm.turnIdx];
            if (cur) { W.doHgFlip(rno, cur.id, true); flips++; }
            await sleep(105);
          }
          const fin = rm.players.map(p=>({nick:p.nick, bot:!!p.bot, out:!!p.out, cards:p.deck.length+p.open.length}));
          return { ms: Date.now()-t0, active: rm.active, finished: rm.finished, flips, myRings, match: rm.msg, losers: fin.filter(p=>p.out).map(p=>p.nick), winner: fin.filter(p=>!p.out).map(p=>p.nick), fin, msgs: msgs.slice(-18) }; }""")
        print('A6 autoplay', json.dumps(auto, ensure_ascii=False), flush=True)
        # 우승 후 화면
        await pg.locator('.hg-board').screenshot(path=TMP + 'hg_board_win.png')
        await pg.wait_for_timeout(300)

        # 1·2명 빠른 시작 카운트 + 대기 pill 봇 순환
        await pg.evaluate("() => window.__WT.leaveHalliQueue()"); await pg.wait_for_timeout(400)
        c2 = await pg.evaluate("""async () => { const W=window.__WT, hg=W.hgRef(); const out={};
          const sleep=(ms)=>new Promise(r=>setTimeout(r, ms));
          W.hgBotQuickStart(2); await sleep(300);
          out.two = { n: hg.rooms[hg.myRoom].players.length, names: hg.rooms[hg.myRoom].players.map(p=>p.nick), bots: hg.rooms[hg.myRoom].players.filter(p=>p.bot).length };
          W.leaveHalliQueue(); await sleep(250);
          W.hgBotQuickStart(1); await sleep(300);
          out.one = { n: hg.rooms[hg.myRoom].players.length, names: hg.rooms[hg.myRoom].players.map(p=>p.nick), bots: hg.rooms[hg.myRoom].players.filter(p=>p.bot).length };
          W.leaveHalliQueue(); await sleep(250);
          W.enterHalliRoom(1); await sleep(300);
          out.enterQ = { q: hg.rooms[1].queue.map(u=>u.nick), pill: document.getElementById('hg-pill-txt').textContent, pillBots: document.getElementById('hg-pill-bots').textContent, pillBotsDisp: document.getElementById('hg-pill-bots').style.display };
          W.hgCycleBots(); out.cyc1 = { q: hg.rooms[1].queue.length, bots: hg.rooms[1].queue.filter(u=>u.bot).length, pill: document.getElementById('hg-pill-txt').textContent, btn: document.getElementById('hg-pill-bots').textContent };
          W.hgCycleBots(); out.cyc2 = { q: hg.rooms[1].queue.length, bots: hg.rooms[1].queue.filter(u=>u.bot).length, pill: document.getElementById('hg-pill-txt').textContent, btn: document.getElementById('hg-pill-bots').textContent };
          W.leaveHalliQueue(); await sleep(200);
          return out; }""")
        print('A6 counts', json.dumps(c2, ensure_ascii=False), flush=True)

        print('A ERRS', len(errs), errs[:6], 'CERRS', len(cerrs), cerrs[:6], 'BAD', bad[:4], flush=True)
        await br.close()

asyncio.run(main())
