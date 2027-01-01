# am95 검증 기록 (2027-01-01)

## feat(am95) 커밋
- `1684106` feat: 복주머니 거치대 투명 히트박스 확대 + 내 닉네임표 겹침 시 거치대 우선 · 메인 불꽃 완화 · v=20270101am95
- `afe07eb` fix: 글자 불꽃 불티 크기 되올림(coreSize 0.108 — am83 과 동일, 점 간격·헤일로·잔상만 축소)

## 로컬 QA — `qa_am95.py` → `qa_am95_local.json` (24/24 PASS)
- 정적: 캐시버스터 · wishHitbox(bounds x -2.30~2.72 · y 0~3.22 · z -0.62~0.86) · 불꽃 완화 상수 · am94 기능 문자열 유지
- 거치대: 투명 히트박스 상태 / 8곳 실제 마우스 클릭(중심 빈 공간 · 라벨 · 팻말 옆 · 초롱불 · 앞 바닥 · 좌우/위 여유) → 모두 `#wish-modal` 열림 유지 · 옆 전광판 클릭은 전광판으로 · am94 소원 비번 UI 유지
- 불꽃: 글자 BAMBIZ n 2956→1844 · 잔상 150→96 / 도형 heart·cat n 1016·1071(유지) · 잔상 70→44 · 점 크기 0.146→0.152(도형) 0.108(글자 유지) · 헤일로 1.40→1.24 · 받침 0.95→0.88 · 핫코어 0.50→0.42
- 불꽃: 60초 4라운드 유지 · 포인트 캡 준수 · 종료 정리 · 다발 폭죽 파도 1.35~1.65s(발 3/2·입자 150/118·pointK 0.34·volley 4.4s) · 🎆 폭죽 5→3발
- pageerror 0 · console error 0 · 4xx 0 · 실 DB 쓰기 0(모든 /rest/v1 은 mock 가로채기)

## 라이브 QA — `qa_am95_live.py` → `qa_am95_live.json` (9/9 PASS)
- md5 일치: index.html `bc8d8715af` · main.js `e5cf913393` · world.js `a7fec5c89f`
- 라이브 거치대 5곳 클릭 → 모두 `#wish-modal` 열림 · 라이브 불꽃 n 값 반영 · 10.2초 volley 프레임 저장

## 스크린샷 (downloads/)
- `am95_firework_before.png` (am94 · t=10.2s volley) ↔ `am95_live_firework_after.png` (am95 라이브 · t=10.2s)
- `am95_firework_compare.png` — shape(1.25s)/text(4.9s)/volley(10.2s) 전·후 비교 시트
- `msgbook_attic_latest_01_wide.png` · `_02_piano.png` · `_03_arcade.png` · `_04_esn.png` — 1920×1080 (16:9) 최신 다락방 가로샷 (동일 파일 `attic_shots/`)
