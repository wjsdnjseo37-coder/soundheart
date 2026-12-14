# -*- coding: utf-8 -*-
"""Gemini 교차 검수 — 2026-12-15 사운드하트 19+ 게이트 개편 (오리건 릴레이 경유)."""
import json, os, sys, urllib.error, urllib.request

BASE = os.environ.get("SH_GEMINI_BASE_URL", "https://gemini-relay-7y90.onrender.com/v1beta").rstrip("/")
MODEL = os.environ.get("SH_GEMINI_MODEL", "gemini-3.5-flash-lite")
KEY = os.environ.get("GEMINI_API_KEY", "")
TOKEN = os.environ.get("SH_RELAY_TOKEN") or os.environ.get("AICA_RELAY_TOKEN") or ""

SYS = ("당신은 한국 실서비스(웹앱) 보안·UX 검수자입니다. 칭찬 없이 배포 전 반드시 고칠 것만 "
       "우선순위로 짚습니다. 각 지적에 코드 위치 근거를 붙이고, 확인되지 않은 것은 '확인 필요'로 표시합니다. "
       "한국어로 짧게, 목록으로 답합니다.")

def ask(prompt, timeout=600):
    url = f"{BASE}/models/{MODEL}:generateContent?key={KEY}"
    body = {
        "systemInstruction": {"parts": [{"text": SYS}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 8192},
    }
    headers = {"Content-Type": "application/json"}
    if TOKEN:
        headers["x-aica-relay"] = TOKEN
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode())
    parts = []
    for c in data.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            if "text" in p:
                parts.append(p["text"])
    return "\n".join(parts)

if __name__ == "__main__":
    out, prompt_path = sys.argv[1], sys.argv[2]
    prompt = open(prompt_path, encoding="utf-8").read()
    text = ask(prompt)
    open(out, "w", encoding="utf-8").write(text + "\n")
    print("wrote", out, len(text))
