

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `cmake_state` | str | `present` builds and installs; `absent` removes every installed version; `teardown` also deletes the source checkouts and built packages. Choices: `present`, `absent`, `teardown`. | `"present"` |
| `cmake_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "github", "owner": "Kitware", "name": "CMake", "tags": ["v3.30.6"]}` |
| `cmake_build` | dict | Build options passed to Autobuild. | `{"enable": true, "script": "cmake", "checkinstall": true}` |
| `cmake_pkgs` | dict | Build dependency package lists keyed by package manager. | `{"apt": ["build-essential", "cmake", "git"], "dnf": [], "pacman": []}` |
| `cmake_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
