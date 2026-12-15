# SPDX-FileCopyrightText: Copyright © 2026, Jared W. Cook
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The library and build-tool roles route present to install and absent or teardown to autobuild's removal."""

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("libei", "libportal", "qtbase", "tree_sitter", "cmake", "meson_install")


def load(path: Path) -> object:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("role", ROLES)
def test_state_is_declared_and_dispatched(role: str) -> None:
    base = ROOT / "roles" / role
    assert load(base / "defaults/main.yml")[f"{role}_state"] == "present"
    option = load(base / "meta/argument_specs.yml")["argument_specs"]["main"][
        "options"
    ][f"{role}_state"]
    assert (
        option["choices"] == ["present", "absent", "teardown"]
        and option["default"] == "present"
    )
    assert f"`{role}_state`" in (base / "README.md").read_text(encoding="utf-8")
    main = (base / "tasks/main.yml").read_text(encoding="utf-8")
    assert f"{role}_state | default('present') == 'present'" in main
    assert f"{role}_state | default('present') in ['absent', 'teardown']" in main


@pytest.mark.parametrize("role", ROLES)
def test_removal_uses_autobuild_with_the_install_settings(role: str) -> None:
    tasks = load(ROOT / "roles" / role / "tasks/uninstall.yml")
    (removal,) = [
        t
        for t in tasks
        if t.get("ansible.builtin.include_role", {}).get("tasks_from")
        == "uninstall.yml"
    ]
    assert (
        removal["ansible.builtin.include_role"]["name"]
        == "cookscodeinc.utils.autobuild"
    )
    settings = removal["vars"]
    assert settings["autobuild_git_repo"] == f"{{{{ {role}_git_repo }}}}"
    assert settings["autobuild_build"] == f"{{{{ {role}_build }}}}"
    assert (
        settings["autobuild_remove_sources"] == f"{{{{ {role}_state == 'teardown' }}}}"
    )
