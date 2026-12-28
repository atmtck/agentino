#!/usr/bin/env python3
import json, os, readline, subprocess, sys, urllib.request

URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8080/v1").rstrip("/") + "/chat/completions"
KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("MODEL", "default")
TOOLS = [{"type": "function", "function": {
    "name": "bash",
    "description": "Run a bash command.",
    "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]},
}}]


def chat(messages):
    headers = {"Content-Type": "application/json"}
    if KEY:
        headers["Authorization"] = f"Bearer {KEY}"
    body = {"model": MODEL, "messages": messages, "tools": TOOLS}
    req = urllib.request.Request(URL, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"], data.get("usage")


def run_bash(call):
    try:
        cmd = json.loads(call["function"]["arguments"])["cmd"]
    except (ValueError, KeyError, TypeError) as e:
        call["function"]["arguments"] = "{}"
        print(f"\n[bad tool call: {e}]")
        return f"[bad tool call: {e}]"
    print(f"\n\033[33m$ {cmd}")
    try:
        p = subprocess.run(["bash", "-c", cmd], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
        raw, failed, status = p.stdout, p.returncode, f"[exit {p.returncode}]"
    except subprocess.TimeoutExpired as e:
        raw, failed, status = e.stdout or b"", True, "[timed out]"
    out = raw.decode(errors="replace")
    if text := out[-128_000:].rstrip():
        print(text)
    if omitted := max(0, len(out) - 128_000):
        note = f"[... truncated {omitted:,} chars ...]"
        print(f"\033[0;2m{note}")
        out = f"{note}\n{out[-128_000:]}"
    print(f"\033[0;{31 if failed else 32}m{status}\033[0m")
    return f"{out}\n{status}"


messages = []
total_in = total_out = 0
prompt = " ".join(sys.argv[1:])

while True:
    try:
        prompt = prompt or input("\n> ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if not prompt:
        continue
    turn = len(messages)
    messages.append({"role": "user", "content": prompt})
    prompt = ""
    try:
        while True:
            msg, usage = chat(messages)
            messages.append(msg)
            if usage:
                ctx = usage.get("prompt_tokens") or 0
                total_in += ctx
                total_out += usage.get("completion_tokens") or 0
            if content := (msg.get("content") or "").rstrip():
                print(f"\n{content}")
            for call in msg.get("tool_calls") or ():
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": run_bash(call)})
            if usage:
                print(f"\033[2m[ctx: {ctx:,} | total: {total_in:,} in / {total_out:,} out]\033[0m")
            if not msg.get("tool_calls"):
                break
    except (Exception, KeyboardInterrupt) as e:
        print(f"\033[0m\n[aborted: {e or 'interrupted'}]")
        del messages[turn:]
