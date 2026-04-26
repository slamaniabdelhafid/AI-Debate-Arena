import json
import os
import queue
import threading

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, Response, render_template, request, jsonify, stream_with_context
from models import DebateState, Turn
from agents import run_agent_streaming

app = Flask(__name__)


def run_debate_stream(topic, rounds, side_a, side_b, event_queue):
    def send(etype, data):
        event_queue.put({"type": etype, "data": data})

    state = DebateState(topic=topic, round_count=rounds, side_a=side_a, side_b=side_b)

    for round_num in range(1, rounds + 1):
        state.current_round = round_num
        send("round_start", {"round": round_num, "total": rounds, "side_a": side_a, "side_b": side_b})

        results = {}
        errors = {}
        searches = {"pro": [], "con": []}

        def make_runner(role):
            def runner():
                try:
                    def on_think(bullet):
                        send("think", {"role": role, "bullet": bullet})
                    def on_search(q):
                        searches[role].append(q)
                        send("search", {"role": role, "query": q})
                    def on_retry(delay):
                        send("retry", {"role": role, "delay": delay})
                    results[role] = run_agent_streaming(
                        role, state,
                        on_think=on_think,
                        on_search=on_search,
                        on_retry=on_retry
                    )
                except Exception as e:
                    errors[role] = str(e)
                    send("agent_error", {"role": role, "error": str(e)})
            return runner

        send("agents_start", {"round": round_num, "side_a": side_a, "side_b": side_b})

        t_pro = threading.Thread(target=make_runner("pro"))
        t_con = threading.Thread(target=make_runner("con"))
        t_pro.start()
        t_con.start()
        t_pro.join()
        t_con.join()

        # Only proceed if both agents succeeded
        if "pro" in errors or "con" in errors:
            send("round_error", {"round": round_num, "errors": errors})
            break

        for role in ("pro", "con"):
            turn = Turn(role=role, content=results[role], round_num=round_num)
            state.turns.append(turn)
            send("turn", {
                "role": role, "round": round_num,
                "content": results[role],
                "searches": searches[role],
                "label": side_a if role == "pro" else side_b
            })

    if state.turns:
        send("judge_start", {})
        try:
            verdict = run_agent_streaming("judge", state)
            state.verdict = verdict
            send("verdict", {"content": verdict})
        except Exception as e:
            send("agent_error", {"role": "judge", "error": str(e)})

    send("done", state.to_dict())
    event_queue.put(None)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/debate")
def debate_stream():
    topic = request.args.get("topic", "").strip()
    rounds = int(request.args.get("rounds", 2))
    side_a = request.args.get("side_a", "").strip() or "Pro side"
    side_b = request.args.get("side_b", "").strip() or "Con side"

    if not topic:
        return jsonify({"error": "Topic is required"}), 400
    if not os.environ.get("OPENROUTER_API_KEY"):
        return jsonify({"error": "OPENROUTER_API_KEY not set in .env"}), 500

    event_queue = queue.Queue()
    threading.Thread(
        target=run_debate_stream,
        args=(topic, rounds, side_a, side_b, event_queue),
        daemon=True
    ).start()

    def generate():
        while True:
            item = event_queue.get()
            if item is None:
                break
            yield f"data: {json.dumps(item)}\n\n"
        yield 'data: {"type":"end"}\n\n'

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000, threaded=True)
