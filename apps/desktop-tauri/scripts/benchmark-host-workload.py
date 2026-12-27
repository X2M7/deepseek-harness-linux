#!/usr/bin/env python3
"""Replay synthetic streamed turns through the pinned SDK profile, without an API account.

The desktop uses the same pinned Node runtime and V8 arguments; the SDK profile
is deliberately a separate Host-only workload, not evidence of GUI model parity.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import re
import statistics
import subprocess
import tempfile
import threading
import time

ROOT = Path("/opt/deepseek-harness-lite-experiment/resources")
NODE = ROOT / "runtime/primary-runtime/dependencies/node/bin/node"
CLI = ROOT / "dsh/node_modules/@deepseek-ai/dsh/lib/bin.js"
FLAGS = ("--optimize-for-size", "--max-semi-space-size=4")
TURNS = int(os.environ.get("DSH_LITE_BENCH_TURNS", "8"))
REPETITIONS = int(os.environ.get("DSH_LITE_BENCH_RESPONSE_REPEATS", "128"))
assert 1 <= TURNS <= 32 and 1 <= REPETITIONS <= 1024
TEXT = "A synthetic offline response, with code and math: f(x) = x^2.\n" * REPETITIONS
PROMPT = "Offline benchmark input: alpha beta gamma delta.\n" * 64


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert self.headers.get("x-api-key") == "offline-memory-fixture"
        assert request.get("messages")
        self.server.requests += 1
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        events = [
            {"type": "message_start", "message": {"id": f"memory-{self.server.requests}",
              "type": "message", "role": "assistant", "model": "deepseek-v4-pro",
              "content": [], "usage": {"input_tokens": 1000, "output_tokens": 0}}},
            {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        ]
        for index in range(0, len(TEXT), 512):
            events.append({"type": "content_block_delta", "index": 0,
                           "delta": {"type": "text_delta", "text": TEXT[index:index + 512]}})
        events.extend([
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
             "usage": {"output_tokens": 1600}},
            {"type": "message_stop"},
        ])
        for event in events:
            self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())
            self.wfile.flush()
            if event["type"] == "content_block_delta":
                time.sleep(.015)

    def log_message(self, *args):
        pass


def pss(pid):
    pairs = [tuple(map(int, row.split())) for row in
             subprocess.check_output(["ps", "-eo", "pid=,ppid="], text=True).splitlines() if row.strip()]
    selected = {pid}
    while True:
        updated = selected | {child for child, parent in pairs if parent in selected}
        if updated == selected:
            break
        selected = updated
    total = 0
    for child in selected:
        try:
            text = Path(f"/proc/{child}/smaps_rollup").read_text()
            total += int(re.search(r"^Pss:\s+(\d+) kB", text, re.M)[1])
        except FileNotFoundError:
            # A short-lived child exited between the process table and smaps reads.
            continue
    return total / 1024


def run(profile):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.requests = 0
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="dsh-host-memory-") as home:
            env = os.environ.copy()
            env.update(HOME=home, DSH_HOME=home + "/harness", DSH_TELEMETRY_DISABLED="1",
                       DSH_PRIMARY_RUNTIME=str(ROOT / "runtime/primary-runtime"),
                       DEEPSEEK_API_KEY="offline-memory-fixture",
                       DEEPSEEK_BASE_URL=f"http://127.0.0.1:{server.server_port}",
                       PATH=str(NODE.parent) + ":" + env.get("PATH", ""))
            for key in ("NODE_OPTIONS", "NODE_PATH"):
                env.pop(key, None)
            flags = FLAGS if profile == "compact" else ()
            messages = queue.Queue()
            proc = subprocess.Popen([str(NODE), *flags, str(CLI), "--profile", "sdk"], cwd=home,
                                    env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, text=True, bufsize=1)
            def reader():
                for line in proc.stdout:
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    messages.put(event)
            threading.Thread(target=reader, daemon=True).start()
            samples = []
            stop = threading.Event()
            def sampler():
                while not stop.wait(.15):
                    if proc.poll() is None:
                        try:
                            samples.append(pss(proc.pid))
                        except (FileNotFoundError, ProcessLookupError):
                            continue
            measure = threading.Thread(target=sampler, daemon=True)
            measure.start()
            def send(identity, method, params):
                proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": identity,
                                            "method": method, "params": params}) + "\n")
                proc.stdin.flush()
            def until(predicate):
                end = time.monotonic() + 60
                while time.monotonic() < end and proc.poll() is None:
                    try:
                        event = messages.get(timeout=.25)
                    except queue.Empty:
                        continue
                    if predicate(event):
                        return event
                raise RuntimeError(f"SDK response timed out, exit={proc.poll()}")
            try:
                start = time.monotonic()
                send(1, "initialize", {"cwd": home, "provider": "deepseek-official",
                                       "model": "deepseek-v4-pro", "reasoningEffort": "max"})
                initialized = until(lambda value: value.get("id") == 1)
                assert initialized.get("result"), initialized.get("error")
                init_s = time.monotonic() - start
                durations = []
                for i in range(TURNS):
                    start = time.monotonic()
                    send(i + 2, "session/prompt", {"sessionId": "main",
                         "contentBlocks": [{"type": "text", "text": f"Turn {i+1}: {PROMPT}"}]})
                    accepted = until(lambda value: value.get("id") == i + 2)
                    assert accepted.get("result"), accepted.get("error")
                    event = until(lambda value: value.get("method") == "session.event"
                                  and value.get("params", {}).get("event", {}).get("type") == "turn/end")
                    reason = event["params"]["event"]["data"]["reason"]["kind"]
                    assert reason == "completed", reason
                    durations.append(time.monotonic() - start)
                assert server.requests == TURNS, server.requests
                time.sleep(2)
                retained = [pss(proc.pid) for _ in range(3)]
                assert not (Path(home) / ".dsh").exists()
                print(json.dumps({"profile": profile, "turns": TURNS, "requests": server.requests,
                      "prompt_bytes": len(PROMPT.encode()), "response_bytes": len(TEXT.encode()),
                      "init_s": round(init_s, 3), "median_turn_s": round(statistics.median(durations), 3),
                      "peak_observed_pss_mib": round(max(samples), 2),
                      "retained_pss_mib": round(statistics.median(retained), 2)}), flush=True)
            finally:
                stop.set()
                measure.join(timeout=3)
                proc.stdin.close()
                try:
                    exit_code = proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    exit_code = proc.wait(timeout=10)
                assert exit_code == 0, exit_code
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


if __name__ == "__main__":
    for profile in ("default", "compact", "compact", "default"):
        run(profile)
