# meson-install

[messon-install](https://github.com/keithbowes/meson-install) is designed to allow for the easy creation of packages from Meson-based projects using checkinstall. It uses regular expressions to convert meson install or muon install output into a format compatible with checkinstall, acting as a substitute for make install in traditional autotools workflows.

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `meson_install_state` | str | `present` builds and installs; `absent` removes every installed version; `teardown` also deletes the source checkouts and built packages. Choices: `present`, `absent`, `teardown`. | `"present"` |
| `meson_install_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "github", "owner": "keithbowes", "name": "meson-install"}` |
| `meson_install_build` | dict | Build options passed to Autobuild. | `{"enable": false, "script": "make", "bashrc": {"enabled": true}, "checkinstall": false}` |
| `meson_install_pkgs` | dict | Build dependency package lists keyed by package manager. | `{"apt": [], "dnf": [], "pacman": []}` |
| `meson_install_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
