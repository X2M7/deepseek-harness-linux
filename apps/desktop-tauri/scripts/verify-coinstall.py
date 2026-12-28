#!/usr/bin/env python3
"""Verify the experiment and released Debian package own no common non-directory files."""
import subprocess
import sys
import tarfile


def files(path):
    with subprocess.Popen(["dpkg-deb", "--fsys-tarfile", path], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            result = {entry.name.removeprefix("./") for entry in tar if not entry.isdir()}
        assert proc.wait() == 0
    return result


baseline, lite = map(files, sys.argv[1:])
overlap = baseline & lite
assert not overlap, f"conflicting paths: {sorted(overlap)[:10]}"
assert {"usr/bin/deepseek-harness-lite-experiment", "usr/bin/dsh-lite-experiment",
        "usr/bin/deepseek-harness-lite", "usr/bin/dsh-lite"} <= lite
assert "usr/bin/deepseek-harness-linux" not in lite
assert not any(name.endswith(("/chrome-sandbox", "/app.asar", "/chrome_crashpad_handler")) for name in lite)
print(f"PASS: {len(lite)} experimental files, no conflicting paths or bundled Electron shell")
