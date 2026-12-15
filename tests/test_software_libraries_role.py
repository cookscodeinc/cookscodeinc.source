# SPDX-FileCopyrightText: Copyright © 2026, Jared W. Cook
# SPDX-License-Identifier: AGPL-3.0-or-later
"""software_libraries runs only the listed library roles, build tools first, and removes in reverse order."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ORDER = ("cmake", "meson_install", "libei", "libportal", "qtbase", "tree_sitter")
ROLE = ROOT / "roles" / "software_libraries"


def test_every_listed_name_is_a_library_role_with_a_lifecycle() -> None:
    spec = yaml.safe_load(
        (ROLE / "meta/argument_specs.yml").read_text(encoding="utf-8")
    )
    choices = spec["argument_specs"]["main"]["options"]["software_libraries_libraries"][
        "choices"
    ]
    assert tuple(choices) == ORDER
    for name in ORDER:
        defaults = yaml.safe_load(
            (ROOT / "roles" / name / "defaults/main.yml").read_text(encoding="utf-8")
        )
        assert defaults[f"{name}_state"] == "present", name


def test_build_order_and_reverse_removal() -> None:
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text(encoding="utf-8"))
    includes = [t for t in tasks if "ansible.builtin.include_role" in t]
    names = [
        t["ansible.builtin.include_role"]["name"].rsplit(".", 1)[1] for t in includes
    ]
    assert names == [*ORDER, *reversed(ORDER)]
    for task in includes:
        name = task["ansible.builtin.include_role"]["name"].rsplit(".", 1)[1]
        assert list(task["vars"]) == [f"{name}_state"], task["name"]
        assert f"'{name}' in software_libraries_libraries" in task["when"], task["name"]
