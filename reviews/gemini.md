- `[치명]` **정적 JS(`data.js`)에 19+ 작품 본문(episode body 등)이 통째로 포함되어 우회 노출됨**
  - 근거: `assets/js/data.js`의 `W()` 데이터 선언부 및 프론트에서 전체 `data.js`를 로드하여 클라이언트 단에서 필터링함.
  - 고칠 방법: 19+ 작품의 민감한 본문(episodes data)은 `data.js`에서 분리하고, 서버 API(`/api/works` 또는 `/api/works/{id}`)에서 `_adult_ok(u)` 검증 후 내려주도록 수정.

- `[높
음]` **미인증 사용자가 직접 URL 접근 시 (`#/play/w25`) 서버 검증 부재 및 클라이언트 우회 가능성**
  - 근거: `server/app.py`의 작품 상세/재생 API(`GET /api/works` 외 개별 작품/에피소드 조회 API 발췌 없음, `assets/js/app.js`에서 해시 라우팅만 제어).
  - 고칠 방법: 개별 작품/에피소드 데이터를 반환하는 백엔드 API 단에서도 `_adult_ok(u)` 체크를 추가하여 403을 반환하도록 강제.

- `[보통]` **SQLite 마이그레이션 `ALTER TABLE` 중복 실행 시 앱 구동 중단 위험**
  - 근거: `server/db.py`의 `MIGRATIONS` 리스트 (`ALTER TABLE sh_users ADD COLUMN...`). SQLite는 컬럼 존재 여부(`IF NOT EXISTS`)를 컬럼 단위로 지원하지 않음.
  - 고칠 방법: 테이블 컬럼 존재 여부를 PRAGMA로 사전 체크하거나, 예외 처리를 감싸는 마이그레이션 러너 함수로 보완.

- `[보통]` **모바일 브라우저 `<select>`(생년월일 입력) 터치 UX 및 뷰포트 가독성**
  - 근거: `assets/js/app.js`의 `gateFormHTML()` 내 3개의 `<select>` (년, 월, 일) 연속 배치.
  - 고칠 방법: 390px 폭에서 3분할 select 박스가 모바일 브라우저 기본 UI와 겹치거나 터치 영역이 좁을 수 있으므로, 단일 `YYYY-MM-DD` 텍스트 입력+숫자 패드(`type="date"` 또는 `inputmode="numeric"`)로 변경 검토.

- `[보통]` **로그인하지 않은 상태에서 19+ 게이트 모달 진입 시 명확한 유도 부족**
  - 근거: `assets/js/app.js`의 `bindGateSubmit()`에서 `login_required` 시 토스트만 띄우고 모달이 유지됨.
  - 고칠 방법: 비로그인 상태일 경우 성인인증 버튼 클릭 시 로그인 모달을 먼저 띄우거나 안내 문구를 직관적으로 개선.

**지금 배포 가능/보류**: **보류** (정적 JS를 통한 19+ 컨텐츠 노출 보안 결함 및 개별 API 단의 성인 권한 검증 누락 해결 후 재배포 필요)
