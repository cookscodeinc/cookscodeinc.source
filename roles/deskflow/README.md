# Deskflow

[Deskflow](https://github.com/deskflow/deskflow) is a free and open source keyboard and mouse sharing app. Use the keyboard, mouse, or trackpad of one computer to control nearby computers, and work seamlessly between them. It's like a software KVM (but without the video). TLS encryption is enabled by default. Wayland is supported. Clipboard sharing is supported.

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `deskflow_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "github", "owner": "deskflow", "name": "deskflow"}` |
| `deskflow_build` | dict | Build options passed to Autobuild. | `{"enabled": true, "type": "bin", "script": "cmake", "checkinstall": true}` |
| `deskflow_bashrc` | dict | Optional shell initialization settings passed to Autobuild. | `{"enabled": true}` |
| `deskflow_pkgs` | dict | Build dependency package lists keyed by package manager. | See `defaults/main.yml` |
| `deskflow_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
