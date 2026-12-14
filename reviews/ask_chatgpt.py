# -*- coding: utf-8 -*-
"""ChatGPT(Codex 백엔드) 교차 검수 — 2026-12-15 사운드하트 19+ 게이트 개편."""
import json, sys, time, urllib.request

AUTH = "/workspace/.codex/auth.json"
SYS = ("당신은 한국 실서비스(웹앱) 보안·UX 검수자입니다. 칭찬 없이, 배포 전 반드시 고칠 것만 "
       "우선순위로 짚습니다. 각 지적에 코드 위치 근거를 붙이고, 확인되지 않은 것은 '확인 필요'로 표시합니다. "
       "한국어로 짧게, 목록으로 답합니다.")

def auth():
    d = json.load(open(AUTH))
    return d["tokens"]["access_token"], d["tokens"]["account_id"]

def ask(prompt, model="gpt-6.2-sol", effort="high", sink=None, timeout=1800):
    tok, acc = auth()
    body = {
        "model": model,
        "instructions": SYS,
        "input": [{"type": "message", "role": "user", "content": [{"type": "input_text", "text": prompt}]}],
        "stream": True, "store": False, "reasoning": {"effort": effort},
        "tools": [], "include": [], "parallel_tool_calls": False,
    }
    req = urllib.request.Request(
        "https://chatgpt.com/backend-api/codex/responses",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + tok, "chatgpt-account-id": acc,
            "OpenAI-Beta": "responses=experimental", "originator": "codex_cli_rs",
            "User-Agent": "codex_cli_rs/1.0.0", "session_id": "a1f0c0de-2026-1215-9a11-000000000001",
            "Accept": "text/event-stream", "Content-Type": "application/json",
        },
    )
    chunks = []
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data: "):
                continue
            try:
                ev = json.loads(line[6:])
            except json.JSONDecodeError:
                continue
            t = ev.get("type")
            if t == "response.output_text.delta":
                d = ev.get("delta", "")
                chunks.append(d)
                if sink:
                    sink.write(d); sink.flush()
            elif t == "response.failed":
                print("FAILED:", json.dumps(ev, ensure_ascii=False)[:800])
    return "".join(chunks)

if __name__ == "__main__":
    out, prompt_path = sys.argv[1], sys.argv[2]
    prompt = open(prompt_path, encoding="utf-8").read()
    with open(out, "w", encoding="utf-8") as f:
        text = ask(prompt, sink=f)
        f.write("\n")
    print("wrote", out, len(text))
