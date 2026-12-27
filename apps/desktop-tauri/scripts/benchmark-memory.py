#!/usr/bin/env python3
"""Measure the installed Tauri desktop's process-tree PSS on the same offline GUI workload."""
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import time
import pyatspi

COMMAND = "/usr/bin/deepseek-harness-lite-experiment"


def descendants(root):
    pairs = [tuple(map(int, line.split())) for line in
             subprocess.check_output(["ps", "-eo", "pid=,ppid="], text=True).splitlines()
             if line.strip()]
    selected = {root}
    while True:
        updated = selected | {pid for pid, parent in pairs if parent in selected}
        if updated == selected:
            return selected
        selected = updated


def snapshot(root):
    values = {}
    for pid in descendants(root):
        proc = Path("/proc") / str(pid)
        pss = int(re.search(r"^Pss:\s+(\d+) kB", (proc / "smaps_rollup").read_text(), re.M)[1])
        name = (proc / "comm").read_text().strip()
        values[name] = values.get(name, 0) + pss
    return values


def walk(node, depth=0):
    if depth > 14:
        return
    try:
        yield node
        count = node.childCount
    except Exception:
        return
    for index in range(min(count, 200)):
        try:
            child = node.getChildAtIndex(index)
        except Exception:
            continue
        yield from walk(child, depth + 1)


def workspace(app):
    deadline = time.monotonic() + 120
    dismissed = set()
    while app.poll() is None and time.monotonic() < deadline:
        roles = []
        for node in walk(pyatspi.Registry.getDesktop(0)):
            try:
                roles.append((node.getRoleName(), node.name or "", node))
            except Exception:
                continue
        buttons = [(name, node) for role, name, node in roles if role == "push button"]
        for marker, button in (("Preview Notice", "Continue"), ("Get started", "Close")):
            if marker not in dismissed and any(name == marker for _, name, _ in roles):
                matches = [node for name, node in buttons if name == button]
                if len(matches) == 1:
                    assert matches[0].queryAction().doAction(0)
                    dismissed.add(marker)
                    break
        else:
            if (len(buttons) >= 6 and any(role in ("entry", "text") for role, _, _ in roles)
                    and any(role == "document web" for role, _, _ in roles)
                    and not any(name in ("Preview Notice", "Get started") for _, name, _ in roles)):
                return
        time.sleep(0.3)
    raise RuntimeError(f"workspace did not mount, exit={app.poll()}")


def run(profile):
    with tempfile.TemporaryDirectory(prefix="dsh-lite-memory-") as home:
        runtime = Path(home) / "run"
        runtime.mkdir(mode=0o700)
        env = os.environ.copy()
        env.update(HOME=home, XDG_DATA_HOME=home + "/data", XDG_CONFIG_HOME=home + "/config",
                   XDG_CACHE_HOME=home + "/cache", XDG_RUNTIME_DIR=str(runtime),
                   DSH_TELEMETRY_DISABLED="1")
        for key in ("DEEPSEEK_API_KEY", "DSH_HOME", "NODE_OPTIONS", "NODE_PATH",
                    "DSH_LITE_MEMORY_PROFILE"):
            env.pop(key, None)
        if profile == "default":
            env["DSH_LITE_MEMORY_PROFILE"] = "default"
        # Compact deliberately uses the packaged default, not a test-only wrapper.
        start = time.monotonic()
        app = subprocess.Popen([COMMAND], env=env, cwd=home,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            workspace(app)
            ready = time.monotonic() - start
            time.sleep(5)
            samples = []
            for _ in range(5):
                samples.append(snapshot(app.pid))
                time.sleep(1)
            names = sorted(set().union(*(sample.keys() for sample in samples)))
            result = {
                "profile": profile,
                "ready_s": round(ready, 3),
                "pss_mib": round(statistics.median(sum(sample.values()) for sample in samples) / 1024, 2),
                "samples_mib": [round(sum(sample.values()) / 1024, 2) for sample in samples],
                "process_mib": {name: round(statistics.median(sample.get(name, 0) for sample in samples) / 1024, 2)
                                for name in names},
            }
            assert not (Path(home) / ".dsh").exists()
            owned = descendants(app.pid) - {app.pid}
            subprocess.run(["wmctrl", "-c", "DeepSeek Harness Lite (Experiment)"], check=True)
            assert app.wait(timeout=30) == 0
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and any(Path(f"/proc/{pid}").exists() for pid in owned):
                time.sleep(.1)
            # WebKit processes can briefly remain as reaped zombies; the known Node Host must be gone.
            for pid in owned:
                comm = Path(f"/proc/{pid}/comm")
                if comm.exists():
                    assert comm.read_text().strip() not in ("node", "MainThread"), "owned Node survived exit"
            print(json.dumps(result), flush=True)
        finally:
            if app.poll() is None:
                app.terminate()
                try:
                    app.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    app.kill()
                    app.wait()


if __name__ == "__main__":
    # ABBAAB interleaves cold profiles and limits warm-cache order bias.
    for profile in ("default", "compact", "compact", "default", "default", "compact"):
        run(profile)
