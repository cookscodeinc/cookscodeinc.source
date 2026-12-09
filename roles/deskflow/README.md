# Deskflow

[Deskflow](https://github.com/deskflow/deskflow) is a free and open source keyboard and mouse sharing app (formerly
Synergy Community Edition). This role builds it from source with `cookscodeinc.utils.autobuild`, runs it as a system
service on the display manager's X display, so it works on the login screen and after login, and pairs the server
with its clients without the fingerprint prompt.

## What it does

- **Dependency chain.** Deskflow 1.27 needs cmake 3.24, Qt 6.7, libportal 0.9.1 and libei 1.3; Ubuntu 22.04 ships
  cmake 3.22, Qt 6.2 and libportal 0.6, and no libei. With `deskflow_build_dependencies` (default) the role builds
  cmake 3.30.6, Qt 6.8.3 (qtbase with xcb, GTK theme, fontconfig and OpenSSL; qtsvg; qttools for the translation
  tools), libei 1.3.0 and libportal 0.9.1 into `/opt/deskflow-deps`. Deskflow is linked with a run path to that prefix,
  so it always loads that Qt and its plugins, never the system Qt. On a release that already has these versions, set
  `deskflow_build_dependencies: false` and adjust `deskflow_pkgs`.
- **Packages.** Every piece is a Checkinstall package (`deskflow-deps-<name>-<version>`, `deskflow-<version>`), so
  removal is clean and a repeat run skips anything already installed instead of rebuilding it. An older package
  that owns Deskflow's files (the earlier Checkinstall build was named `deskflow`) is removed first.
- **Pre-login service.** With `deskflow_mode` set to `server` or `client`, `deskflow-core` runs as the root service
  `deskflow` on `deskflow_display` with `deskflow_xauthority` (lightdm's defaults). It waits for the X server, starts
  on the login screen and keeps running after login.
- **Pairing.** Each host gets its own certificate in `/etc/deskflow/tls`. The playbook runs the hosts together and
  writes the server's fingerprint into each client's `trusted-servers` and each client's into the server's
  `trusted-clients`, so neither side asks. The server layout comes from `deskflow_screens` and `deskflow_links`.

Do not also start the Deskflow window's own server or client on these hosts: the service already uses the port.

## Lifecycle

| State | Result |
| :--- | :--- |
| `present` | Builds and installs; with `deskflow_mode`, configures, pairs and starts the service. |
| `absent` | Stops and removes the service and uninstalls Deskflow. |
| `teardown` | Also removes `/etc/deskflow` (key and trusted fingerprints) and the dependency chain packages. |

## Role Variables

| Variable | Type | Description | Default |
| :--- | :--- | :--- | :--- |
| `deskflow_state` | str | `present`, `absent` or `teardown`. | `present` |
| `deskflow_debug` | bool | Display the role settings. | `false` |
| `deskflow_version` | str | Deskflow release tag to build. | `v1.27.0` |
| `deskflow_git_repo` | dict | Repository passed to Autobuild; tags follow `deskflow_version`. | `deskflow/deskflow` on GitHub |
| `deskflow_install_prefix` | path | Installation prefix of the Deskflow package. | `/usr/local` |
| `deskflow_build_dependencies` | bool | Build the dependency chain into `deskflow_deps_prefix`. | `true` |
| `deskflow_deps_prefix` | path | Private prefix for the dependency chain. | `/opt/deskflow-deps` |
| `deskflow_build_user` | str | Non-root account that compiles; empty uses the sudo account. | `""` |
| `deskflow_build_jobs` | int | Parallel compile jobs (Qt needs about 1.5 GB RAM per job); 0 lets the tool decide. | `0` |
| `deskflow_source_urls` | dict | Clone URL overrides by name, for example local mirrors. | `{}` |
| `deskflow_cc` | str | C compiler for Deskflow; 1.27 needs GCC 12+ (Ubuntu 22.04 defaults to 11). | `gcc-12` |
| `deskflow_cxx` | str | C++ compiler for Deskflow, matching `deskflow_cc`. | `g++-12` |
| `deskflow_replace_packages` | list | Older packages owning Deskflow's files, removed first. | `["deskflow"]` |
| `deskflow_pkgs` | dict | Build dependency packages (apt). | Ubuntu 22.04 list |
| `deskflow_mode` | str | `server`, `client`, or empty to install only. | `""` |
| `deskflow_screen_name` | str | This host's screen name. | short inventory name |
| `deskflow_server_address` | str | Client: server address(es), comma separated. | `""` |
| `deskflow_port` | int | Server port. | `24800` |
| `deskflow_display` | str | Display manager's X display. | `:0` |
| `deskflow_xauthority` | path | Display manager's X authority file. | `/var/run/lightdm/root/:0` |
| `deskflow_config_dir` | path | Service settings, layout, certificate and trusted fingerprints. | `/etc/deskflow` |
| `deskflow_service_name` | str | systemd service name. | `deskflow` |
| `deskflow_tls_enabled` | bool | Encrypt and accept only paired hosts. | `true` |
| `deskflow_tls_key_size` | int | RSA key size of the generated certificate. | `2048` |
| `deskflow_screens` | list | Server: screen names in the layout, written to the settings file as `[computer_<name>]` groups. | `[]` |
| `deskflow_links` | dict | Server: link lines per screen. | `{}` |
| `deskflow_peers` | list | Hosts to pair with; the playbook passes the other hosts in the play. | `[]` |
| `deskflow_manage_ufw` | bool | Open the port with ufw on the server when ufw is active. | `true` |

## Example

```yaml
# group_vars/deskflow_hosts.yml
deskflow_screens: [second-chance, stone]
deskflow_links:
  second-chance: ["up(50,100) = stone"]
  stone: ["down = second-chance(50,100)"]

# host_vars
second-chance: {deskflow_mode: server}
stone: {deskflow_mode: client, deskflow_server_address: 10.0.0.25}
```

```shell
ansible-playbook cookscodeinc.source.deskflow -K
```

The first run compiles Qt and takes a long time (hours on a small machine); later runs skip what is installed.

## Author Information

Maintained by **Jared W. Cook** as part of the core infrastructure and container management ecosystem.
