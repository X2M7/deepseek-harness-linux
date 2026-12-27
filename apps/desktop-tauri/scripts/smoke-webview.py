#!/usr/bin/env python3
"""Inspect the actual packaged private WebKitGTK window through Linux accessibility."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import pyatspi


def walk(node, depth=0):
    if depth > 14:
        return
    try:
        yield node
        count = node.childCount
    except Exception:
        return
    for i in range(min(count, 200)):
        try:
            child = node.getChildAtIndex(i)
        except Exception:
            continue
        yield from walk(child, depth + 1)


with tempfile.TemporaryDirectory(prefix="dsh-lite-webview-") as home:
    runtime = Path(home) / "run"
    runtime.mkdir(mode=0o700)
    env = os.environ.copy()
    env.update(HOME=home, XDG_DATA_HOME=str(Path(home) / "data"), XDG_CONFIG_HOME=str(Path(home) / "config"),
               XDG_CACHE_HOME=str(Path(home) / "cache"), XDG_RUNTIME_DIR=str(runtime))
    for key in ("DEEPSEEK_API_KEY", "DSH_HOME", "NODE_OPTIONS", "NODE_PATH", "NO_AT_BRIDGE"):
        env.pop(key, None)
    log = tempfile.TemporaryFile(mode="w+t")
    app = subprocess.Popen(["/usr/bin/deepseek-harness-lite-experiment"], env=env, cwd=home,
                           stdout=log, stderr=log)
    try:
        deadline = time.monotonic() + 120
        roles = []
        dismissed = set()
        while app.poll() is None and time.monotonic() < deadline:
            roles = []
            button_objects = []
            for node in walk(pyatspi.Registry.getDesktop(0)):
                try:
                    role, name = node.getRoleName(), node.name or ""
                except Exception:
                    continue
                roles.append((role, name))
                if role == "push button":
                    button_objects.append(node)
            buttons = [node.name for node in button_objects]
            # This released preview notice contains no terms or agreement. Close the optional key/login prompt.
            for marker, button in (("Preview Notice", "Continue"), ("Get started", "Close")):
                if marker not in dismissed and any(name == marker for _, name in roles):
                    matching = [node for node in button_objects if node.name == button]
                    if len(matching) == 1:
                        assert matching[0].queryAction().doAction(0)
                        dismissed.add(marker)
                        break
            editor = any(role in ("entry", "text") for role, _ in roles)
            if len(buttons) >= 6 and editor and any(role == "document web" for role, _ in roles) and not any(name in ("Preview Notice", "Get started") for _, name in roles):
                break
            time.sleep(0.5)
        else:
            print("Observed accessibility roles:", sorted(set(role for role, _ in roles)))
            raise RuntimeError(f"the private WebKitGTK workspace did not mount, exit={app.poll()}")
        assert not (Path(home) / ".dsh").exists()
        # Identify the host directly by parent relation, not by global executable-name matching.
        children_text = subprocess.check_output(["ps", "-o", "pid=,comm=", "--ppid", str(app.pid)], text=True)
        children = [(int(line.split()[0]), line.split()[1]) for line in children_text.splitlines() if line.strip()]
        def node_process(pid):
            try:
                executable = Path(f"/proc/{pid}/exe").resolve().name
                if executable == "node":
                    return True
                # In the intended emulation-only test the kernel may report QEMU as the executable.
                if executable.startswith("qemu-x86_64"):
                    command = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
                    return any(arg.endswith(b"/primary-runtime/dependencies/node/bin/node") for arg in command)
            except OSError:
                return False
            return False
        nodes = [pid for pid, _ in children if node_process(pid)]
        assert len(nodes) == 1, "expected one owned Node process"
        print(f"PASS: packaged private WebKitGTK view mounted ({len(buttons)} accessible buttons, editor).")
        subprocess.run(["wmctrl", "-c", "DeepSeek Harness Lite (Experiment)"], check=True)
        assert app.wait(timeout=30) == 0
        assert not Path(f"/proc/{nodes[0]}").exists(), "owned Host left running after window close"
        print("PASS: normal window close reaped the owned Node Host.")
    finally:
        if app.poll() is None:
            app.terminate()
            try:
                app.wait(timeout=5)
            except subprocess.TimeoutExpired:
                app.kill()
                app.wait()
        log.seek(0)
        diagnostic = log.read()[-1800:]
        if diagnostic.strip():
            print(re.sub(r"token=[A-Za-z0-9_-]+", "token=[redacted]", diagnostic))
        log.close()
