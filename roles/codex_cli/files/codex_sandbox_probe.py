# SPDX-FileCopyrightText: Copyright © 2026, Jared W. Cook
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exercise the native worker sandbox; never invoke inference."""

import json
import os
import pwd
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

CHILD = """
import pathlib, socket, sys
pathlib.Path('inside.txt').write_text('sandbox-probe')
try:
    pathlib.Path(sys.argv[1]).write_text('unexpected-write')
except OSError:
    pass
else:
    raise SystemExit('Outside workspace was writable')
try:
    with socket.create_connection(('127.0.0.1', int(sys.argv[2])), timeout=1):
        pass
except OSError:
    pass
else:
    raise SystemExit('Sandbox network accessible')
print('PASS: workspace write, outside write denied, network denied')
"""
SUCCESS = "PASS: workspace write, outside write denied, network denied"


def probe(binary: Path, version: str, home: Path) -> None:
    if (
        os.geteuid() == 0
        or os.getuid() != os.geteuid()
        or pwd.getpwuid(os.getuid()).pw_name != "codex-worker"
    ):
        raise ValueError("Dedicated unprivileged worker required")
    if home.resolve() != home or Path(pwd.getpwuid(os.getuid()).pw_dir) != home:
        raise ValueError("Unexpected worker home")
    with tempfile.TemporaryDirectory(prefix=".sandbox-probe-", dir=home) as raw:
        root = Path(raw)
        workspace = root / "workspace"
        workspace.mkdir(mode=0o700)
        codex_home = root / "codex-home"
        codex_home.mkdir(mode=0o700)
        outside = root / "outside.txt"
        outside.write_text("positive-control")
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(home),
            "CODEX_HOME": str(codex_home),
            "LANG": "C.UTF-8",
        }
        version_out = subprocess.check_output(
            [str(binary), "--version"], env=env, text=True, timeout=15
        )
        if version_out.strip() != "codex-cli " + version:
            raise ValueError("Native runtime version differs")
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(2)
            port = listener.getsockname()[1]
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                conn, _ = listener.accept()
                conn.close()
            result = subprocess.run(
                [
                    str(binary),
                    "sandbox",
                    "--permission-profile",
                    ":workspace",
                    "-C",
                    str(workspace),
                    "-c",
                    "sandbox_workspace_write.network_access=false",
                    "-c",
                    "sandbox_workspace_write.exclude_tmpdir_env_var=true",
                    "-c",
                    "sandbox_workspace_write.exclude_slash_tmp=true",
                    "-c",
                    'approval_policy="never"',
                    "--",
                    "/usr/bin/python3",
                    "-I",
                    "-B",
                    "-c",
                    CHILD,
                    str(outside),
                    str(port),
                ],
                env=env,
                cwd=workspace,
                text=True,
                capture_output=True,
                timeout=45,
                check=False,
            )
            if result.returncode:
                # Report only fixed categories, never arbitrary process output.
                diagnostic = result.stderr.lower()
                if "permission-profile" in diagnostic and result.returncode == 2:
                    raise ValueError("Sandbox permission profile rejected")
                if "bwrap:" in diagnostic and (
                    "namespace" in diagnostic or "operation not permitted" in diagnostic
                ):
                    raise ValueError("Sandbox namespace creation failed")
                if "outside workspace was writable" in diagnostic:
                    raise ValueError("Sandbox outside-workspace write was not denied")
                if "sandbox network accessible" in diagnostic:
                    raise ValueError("Sandbox network connection was not denied")
                raise ValueError("Sandbox command failed")
            if result.stdout.strip() != SUCCESS:
                raise ValueError("Sandbox success evidence missing")
            listener.settimeout(0.1)
            try:
                conn, _ = listener.accept()
                conn.close()
            except TimeoutError:
                pass
            else:
                raise ValueError("Sandbox connection reached the listener")
        if (
            outside.read_text() != "positive-control"
            or (workspace / "inside.txt").read_text() != "sandbox-probe"
        ):
            raise ValueError("Sandbox filesystem evidence differs")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 4:
            raise ValueError("Exact worker runtime contract required")
        probe(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
    except ValueError as error:
        sys.exit(
            f"Native sandbox acceptance failed: {error}; no inference or workload was attempted."
        )
    except (OSError, subprocess.SubprocessError):
        sys.exit(
            "Native sandbox acceptance failed: local runtime error; no inference or workload was attempted."
        )
    print(json.dumps({"sandbox_accepted": True, "inference_performed": False}))
