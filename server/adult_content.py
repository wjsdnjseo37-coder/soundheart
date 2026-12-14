"""19+ 전용 작품 카탈로그 — **서버에만** 있는 콘텐츠.

정적 번들(assets/js/data.js)에는 19+ 작품의 제목·소개·대사가 들어가지 않습니다.
성인인증을 마친 세션에만 `GET /api/adult/works` 가 이 목록을 내려줍니다.

원칙: 노골적인 성적 묘사 없이 '성숙한 로맨스·느와르·스릴러'의 분위기와 서사만 다룹니다.
"""

from __future__ import annotations

EP_TITLES = ["첫 번째 밤", "두 번째 밤", "세 번째 밤", "네 번째 밤", "다섯 번째 밤", "마지막 밤"]

SCRIPTS = {
    "romance": [
        "그날은 유난히 비가 많이 내렸습니다. 우산도 없이, 당신은 골목에 서 있었지요.",
        "2년 만에 걸려온 전화였습니다. 목소리는 여전히 같은 자리에서 시작되었습니다.",
        "‘지금, 창밖 봐.’ 짧은 말 뒤로 도시의 불빛이 천천히 흐트러졌습니다.",
        "우리는 서로가 무엇을 숨기고 있는지 알면서도, 먼저 말하지 않았습니다.",
        "끊지 못하는 통화 사이로, 두 사람의 마지막 밤이 다시 흐릅니다.",
        "어떤 마음은 늦게 도착해서 더 오래 남습니다.",
    ],
    "noir": [
        "비는 세 시간째 그치지 않았습니다. 간판 불빛만 젖은 아스팔트 위에서 흔들렸죠.",
        "그는 담배를 끄고, 주머니 안의 사진 한 장을 다시 확인했습니다. 오늘로 세 번째였습니다.",
        "문이 열리면 모든 것이 정해진다는 걸, 그는 알고 있었습니다.",
        "안쪽에서는 낮은 재즈가 흐르고, 누군가 잔을 내려놓는 소리가 났습니다.",
        "선택은 늘 짧고, 대가는 오래 남습니다.",
        "새벽이 오면 이 도시는 아무 일도 없었던 얼굴을 하겠지요.",
    ],
    "thriller": [
        "새벽 3시, 막차가 떠난 지하철역. 플랫폼 끝에 한 사람이 서 있었습니다.",
        "어제도, 그제도. 그 사람은 같은 자리에서 같은 열차를 기다리고 있었습니다.",
        "안내방송이 끊기고, 형광등 하나가 천천히 꺼졌습니다.",
        "발소리가 하나였습니다. 그런데 그림자는 둘이었습니다.",
        "돌아보지 않는 것이 유일한 방법이라는 걸, 그는 본능으로 알고 있었습니다.",
        "오늘 밤은 이 이야기와 함께 편안히 잠드세요. 아직, 아무 일도 일어나지 않았으니까.",
    ],
    "drama": [
        "자정부터 새벽 두 시까지, 아무도 듣지 않는 방송이 있었습니다.",
        "어느 밤, 단 한 명의 청취자가 사연을 보내왔습니다. 주소도, 이름도 없이.",
        "그는 사연을 읽었습니다. 읽는 동안 스튜디오의 시계 소리가 유난히 크게 들렸습니다.",
        "다음 주 같은 시간, 같은 필체의 편지가 또 도착했습니다.",
        "두 사람만 아는 주파수 위에서, 이야기는 천천히 가까워졌습니다.",
        "당신의 밤에도 그런 주파수 하나쯤 있기를 바라며.",
    ],
}

WORKS = [
    dict(id="w25", title="미드나잇 콜", genre="romance", type="음성", creator="midnight",
         cover="midnight-call", scene="night", dur=252, price=20, views=88420, likes=2640,
         tags=["심야", "로맨스", "이별", "전화", "어른"], created="2026-12-12",
         desc="2년 만에 걸려온 새벽 두 시의 전화. 헤어진 사람의 목소리는 여전히 같은 자리에서 시작됩니다. "
              "‘지금, 창밖 봐.’ 끊지 못하는 통화 사이로, 두 사람의 마지막 밤이 다시 흐릅니다. "
              "성인의 감정으로 듣는 심야 로맨스."),
    dict(id="w26", title="벨벳 느와르", genre="noir", type="음성", creator="noirhouse",
         cover="velvet-noir", scene="city", dur=268, price=20, views=64130, likes=1980,
         tags=["느와르", "재즈바", "형사", "밀회", "밤"], created="2026-12-11",
         desc="비 내리는 골목 끝, 문에 불이 꺼진 재즈바. 형사와 한 여자가 같은 잔을 사이에 두고 앉습니다. "
              "서로가 무엇을 숨기고 있는지 알면서도, 아무도 먼저 말하지 않습니다."),
    dict(id="w27", title="마지막 열차", genre="thriller", type="음성", creator="noirhouse",
         cover="last-train", scene="city", dur=238, price=20, views=52980, likes=1540,
         tags=["스릴러", "지하철", "추적", "새벽", "긴장"], created="2026-12-10",
         desc="새벽 3시, 막차가 떠난 지하철역. 플랫폼 끝에 서 있는 한 사람이 나와 같은 열차를 기다리고 있었습니다. "
              "어제도, 그제도. 스릴러의 긴장을 끝까지 끌고 가는 19+ 전용작."),
    dict(id="w28", title="느린 연소", genre="romance", type="음성", creator="velvetroom",
         cover="slow-burn", scene="rain", dur=276, price=20, views=71240, likes=2310,
         tags=["로맨스", "어른", "촛불", "비", "감정"], created="2026-12-09",
         desc="촛불 하나, 비 내리는 창, 마주 놓인 두 손. 말하지 않아도 오래 걸리는 사람들 사이의 거리. "
              "서두르지 않는 어른의 로맨스를 담았습니다."),
    dict(id="w29", title="창문 너머의 목격자", genre="thriller", type="음성", creator="midnight",
         cover="silent-witness", scene="city", dur=244, price=20, views=44610, likes=1210,
         tags=["스릴러", "목격", "비", "도시", "미스터리"], created="2026-12-08",
         desc="비가 내리는 밤, 맞은편 건물의 창문이 열려 있었습니다. 다음 날 아침, 그 방의 사람은 사라졌습니다. "
              "목격자는 하나뿐이고, 그 목격자는 아무에게도 말하지 못합니다."),
    dict(id="w30", title="심야 방송국", genre="drama", type="음성", creator="velvetroom",
         cover="night-studio", scene="night", dur=258, price=20, views=38220, likes=980,
         tags=["드라마", "라디오", "심야", "청취자", "어른"], created="2026-12-07",
         desc="자정부터 새벽 두 시까지, 아무도 듣지 않는 방송을 하는 남자. 어느 밤, 단 한 명의 청취자가 사연을 보내옵니다. "
              "두 사람만 아는 주파수 위의 드라마."),
]


def _episodes(w: dict) -> list[dict]:
    n = 4
    out = []
    for k in range(n):
        out.append({
            "n": k + 1,
            "title": f"{k + 1}화 · {EP_TITLES[min(k, len(EP_TITLES) - 1)]}",
            "dur": round(w["dur"] * (0.7 + ((k * 37) % 40) / 100)),
            "price": 0 if k == 0 else w["price"],
        })
    return out


def _script(w: dict) -> list[dict]:
    lines = SCRIPTS.get(w["genre"]) or SCRIPTS["drama"]
    return [{"at": round((i / len(lines)) * w["dur"]), "text": t} for i, t in enumerate(lines)]


GENRE_NAME = {"romance": "심야 로맨스", "thriller": "스릴러", "noir": "느와르",
              "asmr": "힐링 ASMR", "drama": "오디오 드라마"}
SCENE_LABEL = {"rain": "빗소리 · 창가", "city": "도시 새벽", "night": "밤 · 도시", "room": "방 안 · 난로"}


def catalog() -> list[dict]:
    out = []
    for w in WORKS:
        item = dict(w)
        item["adult"] = True
        item["badge"] = "19"
        item["episodes"] = _episodes(w)
        item["script"] = _script(w)
        item["sceneLabel"] = SCENE_LABEL.get(w["scene"], "앰비언트")
        item["genreName"] = GENRE_NAME.get(w["genre"], "심야")
        out.append(item)
    return out


def teasers() -> list[dict]:
    """잠금 상태 미리보기 — 표지 이름만. 제목·소개는 내려주지 않습니다."""
    return [{"cover": w["cover"], "adult": True} for w in WORKS]
