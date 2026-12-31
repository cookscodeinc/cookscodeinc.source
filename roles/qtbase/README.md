# qtbase

[Qt Base](https://github.com/qt/qtbase) (Core, Gui, Widgets, Network, ...)

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `qtbase_state` | str | `present` builds and installs; `absent` removes every installed version; `teardown` also deletes the source checkouts and built packages. Choices: `present`, `absent`, `teardown`. | `"present"` |
| `qtbase_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "github", "owner": "qt", "name": "qtbase", "tags": ["v6.7.3"]}` |
| `qtbase_build` | dict | Build options passed to Autobuild. | `{"enable": true, "script": "cmake", "checkinstall": true}` |
| `qtbase_pkgs` | dict | Build dependency package lists keyed by package manager. | See `defaults/main.yml` |
| `qtbase_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
