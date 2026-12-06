# 사운드하트 (SoundHeart)

라이브(실서비스): **https://soundheart.onrender.com** — 모바일 퍼스트(390px 기준) ASMR · 오디오툰 · AI 캐릭터 채팅

- 프론트: HTML/CSS/JS (빌드 없음) — `index.html`, `assets/`
- 디자인: hearheart.com 모바일(390) 구조를 기준으로 한 다크 스킨. 일러스트는 `assets/v2/`(AI 생성 웹툰풍, 41장)
  · 표지 24 · 히어로/채팅 배너 7 · 크리에이터 아바타 12 · 쇼츠 12 · 채팅방 배경 8
- 백엔드: FastAPI — `server/` (회원·출석·쿠폰·리뷰·댓글·캐릭터·대화·코인 API)
- DB: PostgreSQL(`DATABASE_URL`) 또는 SQLite(로컬). 테이블은 모두 `sh_` 접두사
- AI 대사: Google Gemini(`GEMINI_API_KEY`, 싱가포르 지역 차단 때문에 오리건 릴레이 경유)
- 음성: `/api/tts` 가 MP3 를 돌려줍니다(오디오툰 낭독·쇼츠·보이스톡 공용).
  1) **Gemini TTS**(오리건 릴레이 경유, 감정 연기)는 `/api/tts/diag` 로 확인한 결과 릴레이가
     25초 안에 오디오를 돌려주지 못해(타임아웃) **기본 경로에서는 쓰지 않습니다**. `engine=gemini` 로
     명시하면 시도하고, 실패하면 10분간 회로를 차단합니다.
  2) 기본은 **edge-tts**(한국어 신경망 음성 3종)이고, 아래 후처리를 거칩니다. 어느 쪽이든 ① 지문(`*...*`)은 읽지 않고 ② 문장부호로 문장을 쪼개
  ③ 문장마다 속도·음높이·음량을 다르게 주고 ④ 쉼(무음)을 넣은 뒤 ⑤ 따뜻한 EQ·옅은 잔향·라우드니스
  정규화를 겁니다(ffmpeg, `imageio-ffmpeg` 동봉).
  - `/api/tts/preview` 로 엔진·길이·크기를 바로 확인할 수 있습니다.

## 로컬 실행

    python3 -m pip install -r requirements.txt
    GEMINI_API_KEY=... python3 -m uvicorn server.app:app --host 127.0.0.1 --port 8000
    # http://127.0.0.1:8000  (모바일 보기: 브라우저 개발자도구 390px)

## 시험

    python3 -m pytest tests -q                 # API 18건(SQLite 임시 DB)
    python3 tools/check_mobile.py             # 390px 실제 브라우저: 로그인→출석→쿠폰→재생→AI대화→캐릭터→새로고침 유지
    python3 tools/check_mobile.py --base https://soundheart.onrender.com   # 라이브 검사

## AI 채팅 기능

- 비주얼 노블 대화방: 테마 배경(일러스트 블러) + 지문 박스 + 말풍선, **다시 생성(리롤)**, 추천 선택지 3개, 보이스톡
- 호감도 0~100% · 관계 단계(처음 만난 사이 → 친근함 → 특별한 사이 → 깊은 신뢰) · **속마음 엿보기** · 단계별 컬렉션 해금
- **내 페르소나**(이름·관계)와 **기억 노트**(캐릭터별) — DB(`sh_persona`, `sh_memory`)에 저장되고 매 턴 Gemini 프롬프트에 들어갑니다
- **내 캐릭터 만들기**: 이름·한 줄 소개·장르·성격·말투·첫 상황·대표 일러스트·목소리를 정해 DB에 저장
- 상단 `19` 토글: hearheart 자리의 안내 UI. 사운드하트는 전연령 서비스임을 알리는 모달만 띄웁니다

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
| POST | `/api/works` | 크리에이터 스튜디오 작품 등록 |
| DELETE | `/api/works/{id}` | 내가 올린 작품 내리기(운영자용 `/api/admin/works/{id}` 는 `x-admin-token`) |
| GET | `/api/tts` | 낭독 MP3(`text`, `voice`, `tone`) |

## 정적 데모(GitHub Pages)

같은 저장소의 `index.html` 은 서버가 없는 곳(예: GitHub Pages)에서도 열립니다. 이때는 API 대신 브라우저 저장 + 내장 대사 엔진으로 동작합니다(기능 일부 제한).
