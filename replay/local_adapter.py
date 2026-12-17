"""Report independent local runs to replay/run.py using a user-started llama.cpp server."""

import argparse
import json
import sys
import urllib.request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--model", default="Qwen2.5-1.5B-Instruct-Q4_K_M")
    parser.add_argument(
        "--format-only", action="store_true", help="Require two different IDs, any order"
    )
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port out of range")
    prompt = sys.stdin.buffer.read().decode("utf8")
    body = dict(
        model=args.model,
        messages=[dict(role="user", content=prompt)],
        max_tokens=16,
        temperature=0,
        seed=113,
        stream=False,
        cache_prompt=False,
    )
    if args.format_only:
        letters = "ABCDEFGHIJKLMNOP"
        body["grammar"] = (
            "root ::= "
            + " | ".join('"' + x + ' " [' + letters.replace(x, "") + "]" for x in letters)
            + "\n"
        )
    req = urllib.request.Request(
        f"http://127.0.0.1:{args.port}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
        req, timeout=150
    ) as result:
        answer = json.load(result)["choices"][0]["message"]["content"]
    sys.stdout.buffer.write(answer.encode("utf8"))


if __name__ == "__main__":
    main()
