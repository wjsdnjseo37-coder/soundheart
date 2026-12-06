# 사운드하트 (SoundHeart)

라이브: https://wjsdnjseo37-coder.github.io/soundheart/

전연령 건전 ASMR · 오디오툰 · 보이스 드라마 웹앱 데모.
- 순수 정적 사이트 (HTML/CSS/JS, 빌드 없음)
- 모든 표지·배너·아바타는 `assets/` 안의 자체 제작 SVG
- 재생: Web Audio API 앰비언트(빗소리·모닥불·파도 등) + Web Speech API 한국어 낭독
- 저장: localStorage (좋아요·팔로우·코인·해금·리뷰·출석)

로컬 실행: `python3 -m http.server 8000` 후 http://localhost:8000

## AI 캐릭터 채팅 (v11~)
- `#/chat` 로비(캐릭터 캐러셀·장르 탭·신규 캐릭터·실시간 LIVE), `#/char/<id>` 상세(성격 스탯·시나리오 미리보기·시크릿 컬렉션·댓글), `#/chatroom/<id>` 대화방, `#/collection` 컬렉션
- 캐릭터 15명(오디오툰 원작 5 + 오리지널 10) · 장면 카드 45장 · 직접 만든 캐릭터는 localStorage에 저장
- 대사·지문 상황극, 추천답변 칩, 보이스톡(Web Speech TTS), 자동대화, 호감도/코인 해금
- 아트: `assets/chars/*.jpg`(포트레이트, images 생성) · `assets/chars/scenes/*.svg`(장면 카드, gen_chat_art.py) · `tools/gen_chat_art.py`
