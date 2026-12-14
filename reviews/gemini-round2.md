- [치명] `api_adult_provider` 함수에서 `sh_users` 테이블 업데이트 시 `adult_age` 필드가 누락되어 있어, 생년월일 간편인증과 외부 인증사(PASS 등) 간 DB 상태 불일치가 발생합니다. (코드 근처: `api_adult_provider` 내 `s.x("UPDATE sh_users SET birth=?, adult_ok=1...")`)
- [높음] `_user_works` 함수 내부에서 `adult_ok` 인자를 넘길 때 세션의 실제 성인 인증 여부(`_adult_ok(u)`) 대신 기본값 `False`가 주로 전달될 위험이 있어 본인이 올린 19+ 작품 본문이 무단 노출되거나 잠길 수 있습니다. (코드 근처: `_user_works` 정의부 및 호출부)
- [보통] 문의하신 정적 호스팅 폴백 제거 건에 대해: 서버리스/정적 환경(GitHub Pages)에서는 세션과 DB가 없어 보안 게이트 유지가 불가능하므로, 실서비스(Render) 배포 시 서버 강제 검증 구조를 유지하는 것이 맞습니다.

배포 보류
