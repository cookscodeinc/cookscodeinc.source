# libei

[libei](http://gitlab.freedesktop.org/libinput/libei) is a library for Emulated Input, primarily aimed at the Wayland stack. It provides three parts:

* 🥚 EI (Emulated Input) for the client side (libei)
* 🍦 EIS (Emulated Input Server) for the server side (libeis)
* 🚌 oeffis is an optional helper library for DBus communication with the XDG RemoteDesktop portal (liboeffis)

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `libei_state` | str | `present` builds and installs; `absent` removes every installed version; `teardown` also deletes the source checkouts and built packages. Choices: `present`, `absent`, `teardown`. | `"present"` |
| `libei_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "gitlab-freedesktop", "owner": "libinput", "name": "libei", "tags": []}` |
| `libei_build` | dict | Build options passed to Autobuild. | `{"enable": true, "script": "meson-ninja", "checkinstall": true}` |
| `libei_pkgs` | dict | Build dependency package lists keyed by package manager. | See `defaults/main.yml` |
| `libei_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
