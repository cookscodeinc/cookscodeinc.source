# libportal

[libportal](https://github.com/flatpak/libportal) provides GIO-style async APIs for most Flatpak portals. You can find the documentation here.

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `libportal_state` | str | `present` builds and installs; `absent` removes every installed version; `teardown` also deletes the source checkouts and built packages. Choices: `present`, `absent`, `teardown`. | `"present"` |
| `libportal_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "github", "owner": "flatpak", "name": "libportal", "tags": []}` |
| `libportal_build` | dict | Build options passed to Autobuild. | `{"enable": true, "script": "meson-ninja", "checkinstall": true}` |
| `libportal_pkgs` | dict | Build dependency package lists keyed by package manager. | `{"apt": ["meson", "ninja-build", "pkg-config", "gcc", "libglib2.0-dev", "wget"], "dnf": [], "pacman": []}` |
| `libportal_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
