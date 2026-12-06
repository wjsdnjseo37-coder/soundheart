"""사운드하트 씨앗 자료 — 쿠폰 코드와 이벤트.

작품·캐릭터 카탈로그는 화면(assets/js/data.js · chat-data.js)에 있고,
여기에는 **여러 사용자가 함께 보는 운영 자료**(쿠폰·이벤트)만 둡니다.
"""

from __future__ import annotations

from .db import new_id, now_iso, store

COUPONS = [
    # (코드, 코인, 이름, 최대 사용 횟수)
    ("WELCOME500", 500, "가입 환영 쿠폰", 0),
    ("HEART1000", 1000, "사운드하트 오픈 기념", 500),
    ("NIGHT300", 300, "심야 낭독 쿠폰", 0),
    ("REVIEW200", 200, "리뷰 참여 감사 쿠폰", 0),
]

EVENTS = [
    ("ev-attend", "매일 출석 이벤트", "7일 연속 출석하면 100코인 보너스까지! 매일 들러 주세요.", 0, "attendance"),
    ("ev-launch", "오픈 기념 코인 이벤트", "지금 참여하면 200코인을 바로 드려요.", 200, "launch"),
    ("ev-creator", "크리에이터 스튜디오 오픈", "내가 만든 오디오툰을 올리면 300코인을 드려요.", 300, "creator"),
    ("ev-quiz", "캐릭터 퀴즈: 누구의 대사일까요?", "정답을 맞히면 100코인. 힌트는 로비의 실시간 대화에 있어요.", 100, "quiz"),
]


def seed():
    s = store()
    for code, amount, label, cap in COUPONS:
        s.upsert("sh_coupons", {"code": code, "amount": amount, "label": label,
                                "max_uses": cap, "uses": 0}, ["code"], [])
    for eid, title, summary, reward, kind in EVENTS:
        s.upsert("sh_events", {"id": eid, "title": title, "summary": summary, "reward": reward,
                               "kind": kind, "starts_at": now_iso(), "ends_at": None}, ["id"], [])
