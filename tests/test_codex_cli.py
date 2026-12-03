# SPDX-FileCopyrightText: Copyright © 2026, Jared W. Cook
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Native distribution validation and fail-closed sandbox contract."""

import hashlib
import io
import json
import runpy
import tarfile
from pathlib import Path

import pytest
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/codex_cli"
HELPER = runpy.run_path(str(ROLE / "files/codex_archive.py"))
VERSION = "0.169.1"


def archive(root: Path, kind: str = "valid") -> tuple[Path, str]:
    path = root / "codex.tgz"
    files: dict[str, bytes] = dict.fromkeys(HELPER["REQUIRED"], b"synthetic fixture")
    files["package.json"] = json.dumps(
        {"name": "@openai/codex", "version": VERSION + "-linux-x64"}
    ).encode()
    if kind == "missing":
        del files[HELPER["PLATFORM"] + "/bin/codex"]
    elif kind == "wrong-version":
        files["package.json"] = b'{"name":"@openai/codex","version":"0.0.0-linux-x64"}'
    elif kind == "traversal":
        files["../escape"] = b"outside"
    with tarfile.open(path, "w:gz") as out:
        for name, raw in files.items():
            entry = tarfile.TarInfo("package/" + name)
            entry.size = len(raw)
            entry.mode = 0o755 if name.endswith("/codex") else 0o644
            out.addfile(entry, io.BytesIO(raw))
        if kind == "symlink":
            entry = tarfile.TarInfo("package/link")
            entry.type = tarfile.SYMTYPE
            entry.linkname = "/tmp/unexpected"
            out.addfile(entry)
    path.chmod(0o600)
    return path, hashlib.sha512(path.read_bytes()).hexdigest()


def test_archive_install_and_repeat(tmp_path: Path) -> None:
    path, checksum = archive(tmp_path)
    parent = tmp_path / "native"
    parent.mkdir(mode=0o755)
    parent.chmod(0o755)
    target = parent / VERSION
    assert HELPER["install"](path, checksum, target, VERSION) is True
    assert HELPER["install"](path, checksum, target, VERSION) is False
    binary = target / HELPER["PLATFORM"] / "bin/codex"
    assert binary.read_bytes() == b"synthetic fixture"
    assert binary.stat().st_mode & 0o777 == 0o755


@pytest.mark.parametrize(
    "kind", ["missing", "wrong-version", "traversal", "symlink", "bad-hash"]
)
def test_invalid_archive_rejected(tmp_path: Path, kind: str) -> None:
    path, checksum = archive(tmp_path, kind)
    if kind == "bad-hash":
        checksum = "0" * 128
    parent = tmp_path / "native"
    parent.mkdir(mode=0o755)
    parent.chmod(0o755)
    target = parent / VERSION
    with pytest.raises(ValueError):
        HELPER["install"](path, checksum, target, VERSION)
    assert not target.exists()


@pytest.mark.parametrize(
    "kind", ["modified", "missing", "extra", "symlink", "permissions"]
)
def test_existing_drift_not_repaired(tmp_path: Path, kind: str) -> None:
    path, checksum = archive(tmp_path)
    parent = tmp_path / "native"
    parent.mkdir(mode=0o755)
    parent.chmod(0o755)
    target = parent / VERSION
    assert HELPER["install"](path, checksum, target, VERSION)
    binary = target / HELPER["PLATFORM"] / "bin/codex"
    if kind == "modified":
        binary.write_bytes(b"altered")
    elif kind == "missing":
        binary.unlink()
    elif kind == "extra":
        (target / "unexpected").write_bytes(b"unexpected")
    elif kind == "symlink":
        binary.unlink()
        binary.symlink_to(target / "package.json")
    else:
        binary.chmod(0o777)
    with pytest.raises(ValueError):
        HELPER["install"](path, checksum, target, VERSION)


def test_explicit_guest_and_sandbox_gates() -> None:
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
    assert (
        "codex_cli_install_approved | bool"
        in tasks[0]["ansible.builtin.assert"]["that"]
    )
    assert "kvm" in str(tasks[3])
    sandbox = runpy.run_path(str(ROLE / "files/codex_sandbox_probe.py"))
    assert sandbox["SUCCESS"].startswith("PASS")
    code = (ROLE / "files/codex_sandbox_probe.py").read_text()
    assert '"--permission-profile"' in code
    assert '":workspace"' in code
    assert "sandbox_mode=" not in code
    assert "exclude_tmpdir_env_var=true" in code
    assert "exclude_slash_tmp=true" in code
    assert "Sandbox namespace creation failed" in code
    assert "network_access=false" in code
    assert "dangerously" not in code
    assert "codex-worker" in code
