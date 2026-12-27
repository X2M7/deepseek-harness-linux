#!/usr/bin/env python3
"""Measure PSS of all observed descendants during credential-free first-launch screens."""
import os
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import time
import pyatspi


def descendants(root):
    rows = subprocess.check_output(["ps", "-eo", "pid=,ppid="], text=True)
    pairs = [tuple(map(int, row.split())) for row in rows.splitlines() if row.strip()]
    selected = {root}
    while True:
        new = selected | {pid for pid, parent in pairs if parent in selected}
        if new == selected:
            return selected
        selected = new


def pss(root):
    total, missed = 0, []
    for pid in descendants(root):
        try:
            text = Path(f"/proc/{pid}/smaps_rollup").read_text()
            total += int(re.search(r"^Pss:\s+(\d+) kB", text, re.M).group(1))
        except (OSError, AttributeError):
            missed.append(pid)
    return total, missed


def frame_names(node, depth=0):
    if depth > 4:
        return
    try:
        if node.getRoleName() in ("frame", "dialog", "document web") and node.name:
            yield node.name
        for i in range(min(node.childCount, 50)):
            yield from frame_names(node.getChildAtIndex(i), depth + 1)
    except (RuntimeError, AttributeError):
        return


for name, command in (
    ("Electron", "/usr/bin/deepseek-harness-linux"),
    ("Lite", "/usr/bin/deepseek-harness-lite-experiment"),
):
    with tempfile.TemporaryDirectory(prefix=f"dsh-benchmark-{name}-") as home:
        runtime=Path(home)/"run"
        runtime.mkdir(mode=0o700)
        env=os.environ.copy()
        env.update(HOME=home, XDG_DATA_HOME=str(Path(home)/"data"), XDG_CONFIG_HOME=str(Path(home)/"config"),
                   XDG_CACHE_HOME=str(Path(home)/"cache"), XDG_RUNTIME_DIR=str(runtime),
                   DSH_TELEMETRY_DISABLED="1")
        for key in ("DEEPSEEK_API_KEY", "DSH_HOME", "NODE_OPTIONS", "NODE_PATH"):
            env.pop(key, None)
        log=tempfile.TemporaryFile(mode="w+t")
        start=time.monotonic()
        proc=subprocess.Popen([command], cwd=home, env=env, stdout=log, stderr=log)
        try:
            names=[]
            while proc.poll() is None and time.monotonic()-start < 90:
                names=list(frame_names(pyatspi.Registry.getDesktop(0)))
                if any("DeepSeek" in text or "Harness" in text for text in names):
                    break
                time.sleep(.5)
            if proc.poll() is not None or not names:
                print(f"{name}: first-launch GUI unavailable; exit={proc.poll()}")
                continue
            ready_time=time.monotonic()-start
            time.sleep(5)
            samples=[]
            missing=False
            for _ in range(3):
                value, missed=pss(proc.pid)
                if missed: missing=True
                samples.append(value)
                time.sleep(1)
            print(f"{name}: first visible window {ready_time:.2f}s, "
                  f"median PSS {statistics.median(samples)/1024:.1f} MiB, "
                  f"unreadable descendants={missing}, windows={names!r}")
        finally:
            if proc.poll() is None:
                # End only the test program. The disposable container owns its entire process tree.
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            log.seek(0)
            diagnostic = log.read()[-1200:]
            if diagnostic.strip():
                print(re.sub(r"token=[A-Za-z0-9_-]+", "token=[redacted]", diagnostic))
            log.close()
