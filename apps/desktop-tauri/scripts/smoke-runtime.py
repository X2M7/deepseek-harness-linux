#!/usr/bin/env python3
"""Exercise the installed experimental CLI, using a disposable home and no model credentials."""
import http.client
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import time
from urllib.parse import urlparse

CLI = "/usr/bin/dsh-lite"
RESOURCES = Path("/opt/deepseek-harness-lite-experiment/resources")
NODE = RESOURCES / "runtime/primary-runtime/dependencies/node/bin/node"
ENTRY = RESOURCES / "dsh/node_modules/@deepseek-ai/dsh/lib/bin.js"


def probe(env, previous_cookie=None):
    proc = subprocess.Popen(
        [CLI, "--profile", "web", "--no-open", "--host", "127.0.0.1", "--port", "0"],
        env=env, cwd=env["HOME"], text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    )
    lines = queue.Queue()

    def read():
        for line in proc.stdout:
            if line.startswith("dsh web: http://127.0.0.1:") and "?token=" in line:
                lines.put(line.removeprefix("dsh web: ").strip())

    threading.Thread(target=read, daemon=True).start()
    try:
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline and proc.poll() is None:
            try:
                url = urlparse(lines.get(timeout=1))
                break
            except queue.Empty:
                pass
        else:
            raise RuntimeError(f"no authenticated Host announcement, exit={proc.poll()}")
        assert url.hostname == "127.0.0.1" and url.port and url.query.startswith("token=")
        conn = http.client.HTTPConnection(url.hostname, url.port, timeout=10)

        def get(path, cookie=None):
            conn.request("GET", path, headers={"Cookie": cookie} if cookie else {})
            response = conn.getresponse()
            return response.status, response.getheader("Set-Cookie"), response.read()

        assert get("/")[0] == 401
        if previous_cookie is not None:
            assert get("/", previous_cookie)[0] == 401
        status, cookie, _ = get("/?" + url.query)
        assert status == 303 and cookie
        cookie = cookie.split(";", 1)[0]
        status, _, html = get("/", cookie)
        print(f"Authenticated HTML: HTTP {status}, {len(html)} bytes")
        assert status == 200 and len(html) > 500 and b"<html" in html.lower() and b"<script" in html.lower()
        conn.close()
        return url.query, cookie
    finally:
        proc.terminate()
        try:
            exit_code = proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise RuntimeError("owned Host did not shut down gracefully")
        assert exit_code == 0, exit_code


with tempfile.TemporaryDirectory(prefix="dsh-lite-smoke-") as home:
    env = os.environ.copy()
    env.update(HOME=home, XDG_DATA_HOME=str(Path(home) / "data"))
    for key in ("DEEPSEEK_API_KEY", "NODE_OPTIONS", "NODE_PATH", "DSH_HOME"):
        env.pop(key, None)
    version = subprocess.check_output([CLI, "--version"], env=env, cwd=home, text=True).strip()
    assert version == "0.4.0-rc.1", version
    subprocess.run([str(NODE), "-e", r"""
const {createRequire} = require("node:module");
const r = createRequire(process.argv[1]);
const k = r("koffi");
if (!k.version) process.exit(1);
const t = r("node-pty").spawn("/bin/sh", ["-c", "printf LITE_PTY_OK"], {name:"xterm",cols:80,rows:24});
let data = "";
t.onData(chunk => data += chunk);
t.onExit(({exitCode}) => {if (exitCode !== 0 || !data.includes("LITE_PTY_OK")) process.exitCode=1; else console.log("PASS: installed native PTY and koffi")});
""", str(ENTRY)], env=env, cwd=home, check=True, timeout=30)
    first_token, first_cookie = probe(env)
    second_token, _ = probe(env, first_cookie)
    assert first_token != second_token
    assert not (Path(home) / ".dsh").exists()
    print("PASS: pinned CLI 0.4.0-rc.1; 401/303/200; new token and old cookie rejected; both Host exits 0; isolated home")
