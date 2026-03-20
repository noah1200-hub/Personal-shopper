import os
import json
from flask import Flask, render_template, request, Response, stream_with_context
import anthropic
from dotenv import load_dotenv
from personas import SYSTEM_PROMPT

load_dotenv()

app = Flask(__name__)


def get_client():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable not set")
    return anthropic.Anthropic(api_key=api_key)


def sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


def build_user_prompt(category: str, query: str) -> str:
    if category == "homeware":
        return (
            f"My wife would love some homeware recommendations. Request: {query}\n\n"
            "Please use web search to find real, currently available pieces. "
            "Focus on Liberty London stocked items and similar quality independents. "
            "Have all three personas weigh in with their 5 picks each, then debate."
        )
    return (
        f"My wife needs {query}.\n\n"
        "Please use web search to find real, currently available products. "
        "Prioritise her favourite brands where appropriate. "
        "Each persona should find 5 options in her sizes (UK S tops, 27 trousers, M pants, 32DD bras), "
        "then debate their picks."
    )


def stream_debate(category: str, query: str):
    """
    Agentic SSE generator.
    - Streams text deltas to the client in real time.
    - Signals web-search activity so the UI can show a live indicator.
    - Handles pause_turn (server-side tool loop limit) by re-sending automatically.
    """
    client = get_client()
    user_prompt = build_user_prompt(category, query)
    messages = [{"role": "user", "content": user_prompt}]
    tools = [{"type": "web_search_20260209", "name": "web_search"}]

    max_continuations = 6  # safety cap on re-sends for pause_turn

    for _ in range(max_continuations):
        try:
            with client.messages.stream(
                model="claude-opus-4-6",
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=tools,
                messages=messages,
                thinking={"type": "adaptive"},
            ) as stream:
                for event in stream:
                    event_type = getattr(event, "type", None)

                    if event_type == "content_block_start":
                        cb = event.content_block
                        cb_type = getattr(cb, "type", None)

                        if cb_type == "server_tool_use":
                            tool_name = getattr(cb, "name", "")
                            if tool_name == "web_search":
                                # Extract search query from input if available
                                tool_input = getattr(cb, "input", {}) or {}
                                search_q = tool_input.get("query", "products") if isinstance(tool_input, dict) else "products"
                                yield sse({"type": "searching", "query": search_q})

                        elif cb_type == "web_search_tool_result":
                            yield sse({"type": "search_done"})

                    elif event_type == "content_block_delta":
                        delta = getattr(event, "delta", None)
                        delta_type = getattr(delta, "type", None)
                        if delta_type == "text_delta":
                            yield sse({"type": "text", "content": delta.text})

                final = stream.get_final_message()

            if final.stop_reason == "end_turn":
                break

            elif final.stop_reason == "pause_turn":
                # Server hit its internal iteration limit — re-send to continue
                messages = [
                    {"role": "user", "content": user_prompt},
                    {"role": "assistant", "content": final.content},
                ]
                continue

            else:
                # Any other stop reason (max_tokens, refusal, etc.) — stop
                break

        except anthropic.AuthenticationError:
            yield sse({"type": "error", "message": "Invalid API key. Please check your ANTHROPIC_API_KEY."})
            break
        except anthropic.RateLimitError:
            yield sse({"type": "error", "message": "Rate limit reached. Please wait a moment and try again."})
            break
        except anthropic.APIError as e:
            yield sse({"type": "error", "message": f"API error: {e.message}"})
            break
        except Exception as e:
            yield sse({"type": "error", "message": f"Unexpected error: {str(e)}"})
            break

    yield sse({"type": "done"})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/shop", methods=["POST"])
def shop():
    data = request.get_json(silent=True) or {}
    category = data.get("category", "clothing").strip().lower()
    query = (data.get("query") or "").strip()

    if not query:
        return {"error": "Please describe what you're looking for."}, 400

    if category not in ("clothing", "homeware"):
        category = "clothing"

    def generate():
        yield sse({"type": "start"})
        yield from stream_debate(category, query)

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


if __name__ == "__main__":
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n⚠  ANTHROPIC_API_KEY is not set.")
        print("   Copy .env.example to .env and add your key.\n")
    else:
        print("\n✓  API key found.")
        print("   Starting The Personal Shopper on http://localhost:5000\n")

    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port, threaded=True)
