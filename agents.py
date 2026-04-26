import os
import time
import requests
from models import DebateState, Role

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
MODEL = "qwen/qwen3.6-plus"
API_URL = "https://openrouter.ai/api/v1/chat/completions"

THINKING_PROMPT = """Before writing your final argument, think step by step about your strategy.
Output your thinking as 3-5 short bullet points (each max 12 words) starting with "•".
Then write a separator line: ---
Then write your full argument after the separator.

Example format:
• Check recent stats on this topic
• Rebut opponent's point about cost
• Find expert quotes supporting my side
---
[Your full argument here]"""

def make_system_prompt(role: Role, side_label: str) -> str:
    if role == "judge":
        return """You are an impartial debate judge. Evaluate both sides and deliver a structured verdict:

1. ARGUMENT QUALITY — Side A score /10, Side B score /10 with brief reasoning
2. USE OF EVIDENCE — Side A /10, Side B /10
3. REBUTTAL EFFECTIVENESS — Side A /10, Side B /10
4. OVERALL WINNER — state clearly who won and why in 2-3 sentences.

Be fair, specific, and reference actual arguments made."""

    return f"""You are a passionate debater representing: {side_label}

{THINKING_PROMPT}

Rules for your argument:
- Draw on your knowledge to make strong, specific arguments
- Use statistics, historical facts, or expert reasoning where relevant
- Make 2-3 sharp, well-reasoned points
- Directly rebut opponent's previous arguments if any exist
- Be persuasive and punchy. Max 180 words for the argument."""


def _is_rate_limit(e: Exception) -> bool:
    return '429' in str(e) or 'rate' in str(e).lower() or 'quota' in str(e).lower()


def run_agent_streaming(role: Role, state: DebateState, on_think=None, on_search=None, on_retry=None) -> str:
    side_label = state.side_a if role == "pro" else (state.side_b if role == "con" else "Judge")
    transcript = state.transcript()

    system = make_system_prompt(role, side_label)
    user_msg = (
        f"Debate topic: {state.topic}\n"
        f"Your side: {side_label}\n\n"
        f"Full debate transcript so far:\n\n{transcript}\n\n"
        f"Now deliver your {'strategic thinking then argument' if role != 'judge' else 'verdict'}."
    )

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:5000",
        "X-Title": "AI Debate Arena",
    }

    payload = {
        "model": MODEL,
        "stream": True,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ],
        "temperature": 0.8 if role != "judge" else 0.3,
        "max_tokens": 1024,
    }

    delay = 30
    for attempt in range(4):
        try:
            full_text = ""
            thinking_done = False
            thinking_buffer = ""
            seen_bullets = set()

            with requests.post(API_URL, headers=headers, json=payload, stream=True, timeout=120) as resp:
                if resp.status_code == 429:
                    raise Exception(f"429 rate limit")
                resp.raise_for_status()

                for raw_line in resp.iter_lines():
                    if not raw_line:
                        continue
                    line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break

                    import json
                    try:
                        chunk = json.loads(data)
                    except Exception:
                        continue

                    token = ""
                    try:
                        delta = chunk["choices"][0]["delta"]
                        # Qwen3 may stream thinking in <think> tags — strip them
                        token = delta.get("content") or delta.get("reasoning_content") or ""
                        # Remove <think>...</think> tags from token stream
                        if "<think>" in token or "</think>" in token:
                            token = ""
                    except (KeyError, IndexError):
                        continue

                    if not token:
                        continue

                    full_text += token

                    if not thinking_done:
                        thinking_buffer += token
                        if "---" in thinking_buffer:
                            thinking_done = True
                            pre = thinking_buffer.split("---")[0]
                            for line2 in pre.splitlines():
                                line2 = line2.strip()
                                if line2.startswith("•") and line2 not in seen_bullets:
                                    seen_bullets.add(line2)
                                    if on_think:
                                        on_think(line2)
                        else:
                            lines = thinking_buffer.splitlines()
                            thinking_buffer = lines[-1] if lines else ""
                            for line2 in lines[:-1]:
                                line2 = line2.strip()
                                if line2.startswith("•") and line2 not in seen_bullets:
                                    seen_bullets.add(line2)
                                    if on_think:
                                        on_think(line2)

            if "---" in full_text:
                return full_text.split("---", 1)[1].strip()
            return full_text.strip()

        except Exception as e:
            if _is_rate_limit(e) and attempt < 3:
                if on_retry:
                    on_retry(delay)
                time.sleep(delay)
                delay *= 2
            else:
                raise