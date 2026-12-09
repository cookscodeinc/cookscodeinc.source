# SPDX-FileCopyrightText: Copyright © 2026, Jared W. Cook
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check roles/deskflow: dependency chain, lifecycle wiring, pairing and the pre-login service.

The templates are rendered with Jinja for a server and a client; nothing runs on the host.
"""

import configparser
import re
from pathlib import Path

import pytest
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
ROLE = ROOT / "roles/deskflow"


def load(path: str) -> dict:
    """Load one YAML file of the role."""
    return yaml.safe_load((ROLE / path).read_text(encoding="utf-8"))


def render(name: str, **values: object) -> str:
    """Render a role template the way Ansible does (trim_blocks)."""
    env = Environment(
        loader=FileSystemLoader(ROLE / "templates"),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        trim_blocks=True,
    )
    env.filters["bool"] = lambda value: bool(value)
    env.filters["int"] = int
    env.filters["quote"] = lambda value: value
    return env.get_template(name).render(ansible_managed="managed", **values)


SERVER = {
    "deskflow_mode": "server",
    "deskflow_screen_name": "second-chance",
    "deskflow_port": 24800,
    "deskflow_tls_enabled": True,
    "deskflow_tls_certificate": "/etc/deskflow/tls/deskflow.pem",
    "deskflow_server_config": "/etc/deskflow/deskflow-server.conf",
    "deskflow_settings_file": "/etc/deskflow/Deskflow.conf",
    "deskflow_server_address": "",
    "deskflow_screens": ["second-chance", "stone"],
    "deskflow_links": {
        "second-chance": ["up(50,100) = stone"],
        "stone": ["down = second-chance(50,100)"],
    },
    "deskflow_display": ":0",
    "deskflow_display_number": "0",
    "deskflow_xauthority": "/var/run/lightdm/root/:0",
    "deskflow_wait_script": "/etc/deskflow/wait-for-display.sh",
    "deskflow_core_binary": "/usr/local/bin/deskflow-core",
}
CLIENT = {
    **SERVER,
    "deskflow_mode": "client",
    "deskflow_screen_name": "stone",
    "deskflow_server_address": "10.0.0.25",
}


def settings(values: dict) -> configparser.ConfigParser:
    """Parse the rendered Deskflow.conf the way Qt's INI reader sees its groups."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(render("Deskflow.conf.j2", **values))
    return parser


def test_dependency_chain_meets_deskflow_minimums() -> None:
    """The chain builds cmake >= 3.24, Qt >= 6.7, libei >= 1.3 and libportal >= 0.9.1, in build order."""
    chain = load("vars/main.yml")["deskflow_dependency_chain"]
    names = [item["name"] for item in chain]
    assert names == ["cmake", "qtbase", "qtsvg", "qttools", "libei", "libportal"]

    def version(tag: str) -> tuple[int, ...]:
        return tuple(int(part) for part in tag.lstrip("v").split("."))

    minimums = {"cmake": (3, 24), "qtbase": (6, 7), "libei": (1, 3), "libportal": (0, 9, 1)}
    tags = {item["name"]: item["tag"] for item in chain}
    for name, minimum in minimums.items():
        assert version(tags[name]) >= minimum, name
    assert tags["qtbase"] == tags["qtsvg"] == tags["qttools"]
    qtbase = next(item for item in chain if item["name"] == "qtbase")
    for feature in ("xcb", "gtk3", "fontconfig", "openssl_linked", "dbus"):
        assert f"-DFEATURE_{feature}=ON" in qtbase["flags"], feature


def test_deskflow_links_the_private_prefix() -> None:
    """Deskflow is configured against the private prefix and carries a run path to it."""
    variables = (ROLE / "vars/main.yml").read_text(encoding="utf-8")
    assert "-DCMAKE_PREFIX_PATH={{ deskflow_deps_prefix }}" in variables
    assert "-DCMAKE_INSTALL_RPATH=" in variables
    install = (ROLE / "tasks/install.yml").read_text(encoding="utf-8")
    assert "libQt6Core" in install and "not found" in install


def test_every_build_uses_autobuild_with_packages() -> None:
    """All compilation goes through cookscodeinc.utils.autobuild as skippable Checkinstall packages."""
    tasks = load("tasks/install.yml")
    builds = [task for task in tasks if "ansible.builtin.include_role" in task]
    assert len(builds) == 2
    for task in builds:
        assert task["ansible.builtin.include_role"]["name"] == "cookscodeinc.utils.autobuild"
        build = task["vars"]["autobuild_build"]
        assert build["checkinstall"] is True
        assert build["package_name"].startswith("deskflow")
    text = ""
    for path in (ROLE / "tasks").glob("*.yml"):
        text += path.read_text(encoding="utf-8")
    assert "sudo_user" not in text
    assert "cookscodeinc.utils.general" not in text


def test_lifecycle_dispatch() -> None:
    """present installs and configures; absent and teardown remove; teardown also drops config and chain."""
    main = load("tasks/main.yml")
    whens = {task["name"]: task.get("when") for task in main}
    assert whens["Build and install Deskflow"] == "deskflow_state == 'present'"
    assert whens["Remove Deskflow"] == "deskflow_state in ['absent', 'teardown']"
    assert whens["Remove the Deskflow configuration and dependency chain"] == "deskflow_state == 'teardown'"
    teardown = (ROLE / "tasks/teardown.yml").read_text(encoding="utf-8")
    assert "deskflow_dependency_packages" in teardown and "deskflow_config_dir" in teardown
    spec = load("meta/argument_specs.yml")["argument_specs"]["main"]["options"]
    assert spec["deskflow_state"]["choices"] == ["present", "absent", "teardown"]
    assert spec["deskflow_mode"]["choices"] == ["", "server", "client"]


def test_server_settings_and_layout() -> None:
    """The server points at its external layout file and checks client fingerprints."""
    parsed = settings(SERVER)
    assert parsed["core"]["computerName"] == "second-chance"
    assert parsed["server"]["externalConfig"] == "true"
    assert parsed["server"]["externalConfigFile"] == "/etc/deskflow/deskflow-server.conf"
    assert parsed["security"]["tlsEnabled"] == "true"
    assert parsed["security"]["checkPeerFingerprints"] == "true"
    layout = render("deskflow-server.conf.j2", **SERVER)
    assert parsed["computer_second-chance"]["name"] == "second-chance"
    assert parsed["computer_stone"]["name"] == "stone"
    assert "section: screens" not in layout
    assert "\tsecond-chance:\n\t\tup(50,100) = stone\n" in layout
    assert "\tstone:\n\t\tdown = second-chance(50,100)\n" in layout


def test_client_settings() -> None:
    """The client connects to the server address and does not use a layout file."""
    parsed = settings(CLIENT)
    assert parsed["client"]["remoteHost"] == "10.0.0.25"
    assert parsed["server"]["externalConfig"] == "false"
    assert parsed["core"]["computerName"] == "stone"


@pytest.mark.parametrize("values", [SERVER, CLIENT], ids=["server", "client"])
def test_pre_login_service(values: dict) -> None:
    """The service runs deskflow-core on the display manager's display, after waiting for it."""
    unit = render("deskflow.service.j2", **values)
    assert "Environment=DISPLAY=:0\n" in unit
    assert "Environment=XAUTHORITY=/var/run/lightdm/root/:0\n" in unit
    assert "ExecStartPre=/etc/deskflow/wait-for-display.sh\n" in unit
    mode = values["deskflow_mode"]
    expected = f"ExecStart=/usr/local/bin/deskflow-core {mode} --new-instance -s /etc/deskflow/Deskflow.conf\n"
    assert expected in unit
    assert "Restart=always" in unit and "WantedBy=graphical.target" in unit
    # systemd expands $ in command lines, so the wait loop lives in a script.
    assert "$" not in "".join(line for line in unit.splitlines() if line.startswith("Exec"))
    script = render("wait-for-display.sh.j2", **values)
    assert "/tmp/.X11-unix/X0" in script and "/var/run/lightdm/root/:0" in script


def test_pairing_exchanges_fingerprints() -> None:
    """Each host publishes its certificate fingerprint and trusts the opposite role's fingerprints."""
    configure = load("tasks/configure.yml")
    names = [task["name"] for task in configure]
    publish = names.index("Publish this host's fingerprint to the other hosts in the play")
    trust = names.index("Trust the paired hosts' certificates")
    assert publish < trust < names.index("Enable and start the Deskflow service")
    fingerprint = configure[publish]["ansible.builtin.set_fact"]["deskflow_fingerprint"]
    assert "'v2:sha256:'" in fingerprint and "lower" in fingerprint
    trust_task = configure[trust]
    assert "hostvars[deskflow_peer].deskflow_published_mode | default('') != deskflow_mode" in trust_task["when"]
    variables = load("vars/main.yml")
    assert "trusted-servers" in variables["deskflow_trust_file"]
    assert "trusted-clients" in variables["deskflow_trust_file"]
    certificate = next(task for task in configure if task["name"] == "Generate this host's TLS certificate")
    assert "umask 077" in certificate["ansible.builtin.shell"]["cmd"]


def test_collection_playbook_pairs_the_play_hosts() -> None:
    """The collection playbook passes the other hosts in the play as peers."""
    play = yaml.safe_load((ROOT / "playbooks/deskflow.yml").read_text(encoding="utf-8"))[0]
    assert play["hosts"] == "{{ deskflow_target_hosts | default('deskflow_hosts') }}"
    task = play["tasks"][0]
    assert task["ansible.builtin.include_role"]["name"] == "cookscodeinc.source.deskflow"
    assert task["vars"]["deskflow_peers"] == "{{ ansible_play_hosts_all | difference([inventory_hostname]) }}"


def test_deskflow_compiles_with_gcc_12() -> None:
    """Deskflow 1.27 uses std::make_shared<T[]>, which GCC 11 (Ubuntu 22.04's default) rejects."""
    defaults = load("defaults/main.yml")
    assert defaults["deskflow_cc"] == "gcc-12" and defaults["deskflow_cxx"] == "g++-12"
    assert {"gcc-12", "g++-12"} <= set(defaults["deskflow_pkgs"]["apt"])
    deskflow = load("tasks/install.yml")[-3]
    assert deskflow["name"] == "Build and install Deskflow {{ deskflow_version }}"
    env = deskflow["vars"]["autobuild_build"]["env"]
    assert "'CC': deskflow_cc" in env and "'CXX': deskflow_cxx" in env
