# SPDX-FileCopyrightText: Copyright © 2026, Jared W. Cook
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Install only a digest-locked native Codex distribution; never execute it."""

import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import IO

PLATFORM = "vendor/x86_64-unknown-linux-musl"
REQUIRED = {
    "package.json",
    f"{PLATFORM}/bin/codex",
    f"{PLATFORM}/bin/codex-code-mode-host",
    f"{PLATFORM}/codex-path/rg",
    f"{PLATFORM}/codex-resources/bwrap",
    f"{PLATFORM}/codex-package.json",
}


def require(ok: bool, msg: str) -> None:
    if not ok:
        raise ValueError(msg)


def digest(stream: IO[bytes], algorithm: str = "sha256") -> str:
    h = hashlib.new(algorithm)
    for data in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(data)
    return h.hexdigest()


def check_entry(path: Path, directory: bool, mode: int) -> None:
    info = path.lstat()
    require(
        path.resolve() == path
        and info.st_uid == os.geteuid()
        and (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
        and stat.S_IMODE(info.st_mode) == mode
        and (directory or info.st_nlink == 1),
        "Unexpected installation metadata",
    )


def members(archive: tarfile.TarFile) -> dict[str, tarfile.TarInfo]:
    result = {}
    total = 0
    entries = archive.getmembers()
    require(0 < len(entries) <= 128, "Unexpected archive cardinality")
    seen = set()
    for item in entries:
        path = PurePosixPath(item.name)
        require(
            not path.is_absolute()
            and path.parts[0:1] == ("package",)
            and all(x not in (".", "..") for x in path.parts)
            and item.name == path.as_posix()
            and item.name not in seen
            and (item.isfile() or item.isdir()),
            "Unsafe archive member",
        )
        seen.add(item.name)
        if item.isdir():
            continue
        name = path.relative_to("package").as_posix()
        require(
            name != "." and 0 <= item.size <= 400 * 1024**2, "Unexpected member size"
        )
        total += item.size
        require(total <= 512 * 1024**2, "Archive expansion exceeds bound")
        result[name] = item
    require(REQUIRED <= result.keys(), "Native worker components missing")
    return result


def metadata(archive: tarfile.TarFile, item: tarfile.TarInfo) -> dict[str, str]:
    require(item.size <= 65536, "Package metadata exceeds bound")
    stream = archive.extractfile(item)
    assert stream is not None
    with stream:
        data = json.load(stream)
    require(isinstance(data, dict), "Invalid package metadata")
    return {"name": str(data["name"]), "version": str(data["version"])}


def file_mode(item: tarfile.TarInfo) -> int:
    return 0o755 if item.mode & 0o111 else 0o644


def verify_tree(target: Path, expected: dict[str, tuple[str, int]]) -> None:
    check_entry(target, True, 0o755)
    directories = {
        str(parent)
        for name in expected
        for parent in PurePosixPath(name).parents
        if str(parent) != "."
    }
    actual_files = set()
    actual_dirs = set()
    for entry in target.rglob("*"):
        name = entry.relative_to(target).as_posix()
        if name in directories:
            check_entry(entry, True, 0o755)
            actual_dirs.add(name)
        else:
            require(name in expected, "Unexpected installed entry")
            checksum, mode = expected[name]
            check_entry(entry, False, mode)
            with entry.open("rb") as stream:
                require(
                    digest(stream) == checksum, "Installed binary or resource drift"
                )
            actual_files.add(name)
    require(
        actual_files == set(expected) and actual_dirs == directories,
        "Partial installed runtime",
    )


def install(archive_path: Path, sha512: str, target: Path, version: str) -> bool:
    require(
        bool(re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", version))
        and bool(re.fullmatch(r"[a-f0-9]{128}", sha512)),
        "Exact artifact lock required",
    )
    check_entry(archive_path, False, 0o600)
    check_entry(target.parent, True, 0o755)
    require(
        target.name == version and archive_path.stat().st_size <= 256 * 1024**2,
        "Unexpected installation target or archive size",
    )
    with archive_path.open("rb") as stream:
        require(digest(stream, "sha512") == sha512, "Archive digest mismatch")
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:gz") as archive:
            files = members(archive)
            require(
                metadata(archive, files["package.json"])
                == {"name": "@openai/codex", "version": version + "-linux-x64"},
                "Unexpected package identity",
            )
            expected = {}
            for name, item in files.items():
                data = archive.extractfile(item)
                assert data is not None
                with data:
                    expected[name] = (digest(data), file_mode(item))
            if target.exists() or target.is_symlink():
                verify_tree(target, expected)
                return False
            with tempfile.TemporaryDirectory(
                prefix=".codex-", dir=target.parent
            ) as temporary:
                stage = Path(temporary) / version
                stage.mkdir(mode=0o755)
                stage.chmod(0o755)
                for name, item in files.items():
                    dest = stage / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    for parent in dest.parents:
                        if parent == stage:
                            break
                        parent.chmod(0o755)
                    data = archive.extractfile(item)
                    assert data is not None
                    with data, dest.open("xb") as output:
                        shutil.copyfileobj(data, output, 1024 * 1024)
                    dest.chmod(file_mode(item))
                verify_tree(stage, expected)
                require(
                    not target.exists() and not target.is_symlink(),
                    "Concurrent installation detected",
                )
                os.rename(stage, target)
    return True


if __name__ == "__main__":
    os.umask(0o077)
    require(
        os.geteuid() == 0 and len(sys.argv) == 5,
        "Root and exact installation contract required",
    )
    path, sha, target_dir, release = sys.argv[1:]
    print(json.dumps({"changed": install(Path(path), sha, Path(target_dir), release)}))
