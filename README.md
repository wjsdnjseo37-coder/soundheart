# 사운드하트 (SoundHeart)

라이브(실서비스): **https://soundheart.onrender.com** — 20~40대를 위한 심야 다크무드 ASMR · 오디오툰 · AI 캐릭터 채팅 (19+ 전용관 포함)

- 프론트: HTML/CSS/JS (빌드 없음) — `index.html`, `assets/`
- 디자인: hearheart.com 모바일(390) 구조를 기준으로 한 **심야 다크 무드**(먹색 + 로즈/앰버, 세리프 제목). 일러스트는 `assets/v2/`(AI 생성, 47장 — 2026-12-15 다크 무드 히어로 3장·19+ 표지 6장 추가)
  · 표지 24 · 히어로/채팅 배너 7 · 크리에이터 아바타 12 · 쇼츠 12 · 채팅방 배경 8
- 백엔드: FastAPI — `server/` (회원·출석·쿠폰·리뷰·댓글·캐릭터·대화·코인 API)
- DB: PostgreSQL(`DATABASE_URL`) 또는 SQLite(로컬). 테이블은 모두 `sh_` 접두사
- AI 대사: Google Gemini(`GEMINI_API_KEY`, 싱가포르 지역 차단 때문에 오리건 릴레이 경유)
- 음성: `/api/tts` 가 MP3 를 돌려줍니다(오디오툰 낭독·쇼츠·보이스톡 공용).
  1) 기본 엔진은 **edge-tts**(한국어 신경망 음성 3종: 선희·인준·현수). **한 줄을 통째로** 합성해
     문장 안 억양이 끊기지 않고, 속도는 -8% 이내·음높이는 0에 가깝게(사람이 말하는 범위) 둡니다.
     마스터링은 존재감을 살리는 얕은 보정만 겁니다(고역 살짝, 약한 디에서, 라이트 컴프레션, 라우드니스
     -16 LUFS). 예전처럼 문장을 토막 내 이어 붙이거나 인공 잔향·고역 컷을 넣지 않습니다.
  2) **Gemini TTS**(오리건 릴레이 경유, 감정 연기)는 문장당 10~40초가 걸려 **기본 경로에서 쓰지 않습니다**
     (한국어 발음도 "챙기지"를 "장기지"로 읽는 사례 확인). `engine=gemini` 로 명시할 때만 시도합니다.
  3) **대표작은 미리 만든 음성**(`voice/*.mp3`, `tools/gen_voice_presets.py`)을 `preset` 으로 즉시 돌려줍니다
     (첫 클릭 6ms, 합성 없음). 나머지는 메모리·임시디스크 캐시.
  4) 재생 화면에서 **AI 성우(선희/인준/현수)와 톤(나른하게·차분하게·다정하게·낭독…)** 을 고를 수 있고,
     고른 값은 기기에 남습니다. 1.25·1.5배속은 실제 발성 속도에도 반영됩니다.
  5) 휴대폰 자동재생 제한은 첫 터치에서 오디오를 풀어 두고 한 번 더 시도해 넘깁니다. 그래도 막히면
     그때만 기기 음성으로 내려가며, 실제로 무엇이 울렸는지는 `POST /api/tts/report` 로 서버가 셉니다
     (`/api/health` 의 `tts.play`).
  - `/api/tts/preview` 로 엔진·길이·크기를 바로 확인할 수 있습니다.

## 로컬 실행

    python3 -m pip install -r requirements.txt
    GEMINI_API_KEY=... python3 -m uvicorn server.app:app --host 127.0.0.1 --port 8000
    # http://127.0.0.1:8000  (모바일 보기: 브라우저 개발자도구 390px)

## 시험

    python3 -m pytest tests -q                 # API 36건(SQLite 임시 DB, 성인인증·미디어 포함)
    python3 tools/check_mobile.py             # 390px 실제 브라우저: 로그인→출석→쿠폰→재생→AI대화→캐릭터→새로고침 유지
    python3 tools/check_adult.py              # 390px 19+ 게이트: 잠금→미성년 거절→인증→전용관→스튜디오 19+ 등록(이미지·음원 업로드)→재생→해제
    python3 tools/check_mobile.py --base https://soundheart.onrender.com   # 라이브 검사

## AI 채팅 기능

- 비주얼 노블 대화방: 테마 배경(일러스트 블러) + 지문 박스 + 말풍선, **다시 생성(리롤)**, 추천 선택지 3개, 보이스톡
- 호감도 0~100% · 관계 단계(처음 만난 사이 → 친근함 → 특별한 사이 → 깊은 신뢰) · **속마음 엿보기** · 단계별 컬렉션 해금
- **내 페르소나**(이름·관계)와 **기억 노트**(캐릭터별) — DB(`sh_persona`, `sh_memory`)에 저장되고 매 턴 Gemini 프롬프트에 들어갑니다
- **내 캐릭터 만들기**: 이름·한 줄 소개·장르·성격·말투·첫 상황·대표 일러스트·목소리를 정해 DB에 저장
- 전연령 콘텐츠와 19+ 전용관을 분리 운영하며, 19+ 작품은 성인인증 후에만 열립니다.

## 19+ 성인인증 게이트 (2026-12-15)

- **게이트**: 상단 `19` 토글 → 생년월일(년/월/일) + 만 19세 이상 확인 + 약관·개인정보 동의 → `POST /api/adult/verify`.
  서버가 KST 기준 만 나이를 계산하고, 만 19세 미만은 403. 인증은 **1년 유효**(`adult_at` + 365일).
- **저장/개인정보**: 인증 상태는 **추가 전용 감사 로그 `sh_adult_verify`** 가 원본입니다(마지막 `ok` 행 + 1년 유효). 생년월일 **원본은 저장하지 않고** `1990.05.**`처럼 일(day)을 가린 값과 인증 시점의 만 나이만 남깁니다. 시도·거절·해제도 같은 로그에 쌓입니다. 10분 8회 시도 제한.
  스튜디오 19+ 작품 표시는 `sh_adult_works`(작품 id만) 로 분리해, 기존 테이블에 컬럼을 더하지 않습니다(배포 중 테이블 잠금 회피).
- **본인인증 연동 자리**: `POST /api/adult/challenge` → 일회용 `ticket`(15분, 계정 귀속) → 인증사 결과를
  `POST /api/adult/provider` 로 받습니다. `payload`를 `SH_ADULT_PROVIDER_SECRET` 로 HMAC-SHA256 서명한 값과 `result:"success"`, 같은 `ticket` 이어야 하며 ticket 은 1회만 사용됩니다.
  (PASS·NICE·KCB 등 실제 인증사를 붙일 때 이 두 엔드포인트만 연결하면 됩니다.)
- **접근 제어**: 19+ 작품의 제목·소개·대사는 **정적 번들(`data.js`)에 없고** `GET /api/adult/works` 가
  인증 세션에만 내려줍니다(`Cache-Control: private, no-store`). 미인증 세션에는 표지 이름만(teaser).
  `/api/works` 목록·리뷰·해금(`/api/spend`)·`/api/me` 리뷰 묶음도 미인증 세션에서는 19+ 를 제외합니다.
- **크리에이터 스튜디오**: `19+ 전용 작품으로 등록` 스위치(성인인증 계정만). `POST /api/works` 는 `adult:true` 를
  인증 계정에만 허용하고, 노골적 표현이 들어간 제목·본문은 400으로 막습니다.
- **음원·이미지 직접 등록**: 스튜디오에서 표지 이미지와 회차 음원 파일을 올릴 수 있습니다(`POST /api/works/{id}/media`,
  base64 → DB `sh_media`, 5MB 이하, 이미지 jpeg/png/webp/gif·음원 mp3/m4a/aac/wav/ogg). 내려받기는 `GET /api/media/{id}` 이고,
  19+ 작품의 미디어는 성인인증 세션에만 전송됩니다(`Cache-Control: private, no-store`). 음원이 있는 회차는 재생 화면에서
  브라우저 기본 플레이어로 재생되고, 없으면 기존 TTS 낭독으로 재생됩니다.
- **인증 해제**: `POST /api/adult/revoke` (계정 전체). 해제 즉시 19+ 목록·재생이 다시 잠깁니다.
- 콘텐츠 원칙: 19+ 작품도 **노골적인 성적 묘사 없이** 성숙한 로맨스·느와르·스릴러의 분위기와 서사만 다룹니다.

## 화면

- 오디오툰: 홈·신작·시리즈·TOP100·장르·쇼츠·할인관·선물함·이벤트·쿠폰·출석체크·공지·고객센터·통합검색·플레이어
- AI 채팅(사운드챗): 로비(캐러셀·장르·신규 캐릭터·실시간 대화 LIVE)·캐릭터 상세(성격 스탯·시크릿 컬렉션·댓글)·대화방(지문/대사/추천답변/보이스톡/자동대화)·나만의 캐릭터 만들기
- 크리에이터 스튜디오: 유저가 직접 작품·회차를 올리면 신작·검색·장르·TOP100 에 바로 노출

## API 요약

| 방식 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/api/health` | 상태(DB·AI·TTS 캐시) |
| GET | `/api/me` | 로그인 사용자 상태(코인·좋아요·해금·출석·대화 세션) |
| POST | `/api/auth/register` · `/login` · `/demo` · `/guest` · `/logout` | 이메일 가입·로그인, 1클릭 체험 |
| PUT | `/api/state` | 화면 상태 저장(좋아요·해금·호감도·설정) |
| POST | `/api/attendance` | 출석(하루 1회, 30코인, 7일 연속 +100) |
| POST | `/api/coupons/redeem` | 쿠폰 코드 등록(`WELCOME500` 등) |
| POST | `/api/gifts/{id}/claim` · `/api/events/{id}/join` | 선물·이벤트 코인 |
| POST | `/api/spend` | 코인 쓰기(회차·장면·작품 해금) |
| GET/POST | `/api/works/{id}/reviews` | 리뷰 |
| GET/POST | `/api/chars/{id}/comments` · `/api/comments/{id}/like` | 댓글·좋아요 |
| GET | `/api/chat/live` | 캐릭터 실시간 대화 피드(DB) |
| GET | `/api/chat/ranking` | 최근 7일 대화 랭킹(DB 집계) |
| POST | `/api/chat/send` | 대화 전송 → Gemini 대사·추천답변 |
| GET/POST | `/api/chat/sessions` | 대화 세션 |
| GET | `/api/adult/status` | 19+ 인증 상태(세션) |
| POST | `/api/adult/verify` | 생년월일+약관 동의로 성인인증(만 19세 미만 403) |
| POST | `/api/adult/challenge` | 본인인증사 연동용 일회용 ticket |
| POST | `/api/adult/provider` | 본인인증사 서명 결과 수신(HMAC-SHA256, ticket 1회) |
| POST | `/api/adult/revoke` | 성인인증 해제(계정 전체) |
| GET | `/api/adult/works` | 19+ 작품 목록(인증 세션 전용, 미인증은 teaser만) |
| POST | `/api/works/{id}/media` | 표지 이미지·회차 음원 등록(base64, 5MB) |
| GET | `/api/media/{id}` | 미디어 파일(19+ 는 인증 세션만) |
| DELETE | `/api/media/{id}` | 내가 올린 미디어 삭제 |
| POST | `/api/works` | 크리에이터 스튜디오 작품 등록(`adult:true`는 인증 계정만) |
| DELETE | `/api/works/{id}` | 내가 올린 작품 내리기(운영자용 `/api/admin/works/{id}` 는 `x-admin-token`) |
| GET | `/api/tts` | 낭독 MP3(`text`, `voice`, `tone`, `rate`, `pitch`) — preset/캐시 우선 |
| GET | `/api/tts/voices` | 고를 수 있는 AI 성우 3종·톤 7종·preset 수 |
| POST | `/api/tts/report` | 화면이 실제로 울린 경로(neural/browser) 기록 — `/api/health` 의 `tts.play` |

## 정적 데모(GitHub Pages)

같은 저장소의 `index.html` 은 서버가 없는 곳(예: GitHub Pages)에서도 열립니다. 이때는 API 대신 브라우저 저장 + 내장 대사 엔진으로 동작합니다(기능 일부 제한).
