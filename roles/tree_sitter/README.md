# Tree-sitter

[Tree-sitter](https://github.com/tree-sitter/tree-sitter) is a parser generator tool and an incremental parsing library. It can build a concrete syntax tree for a source file and efficiently update the syntax tree as the source file is edited. Tree-sitter aims to be:

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `tree_sitter_state` | str | `present` builds and installs; `absent` removes every installed version; `teardown` also deletes the source checkouts and built packages. Choices: `present`, `absent`, `teardown`. | `"present"` |
| `tree_sitter_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "github", "owner": "tree-sitter", "name": "tree-sitter", "tags": []}` |
| `tree_sitter_build` | dict | Build options passed to Autobuild. | `{"enable": true, "script": "make", "checkinstall": true, "library": true}` |
| `tree_sitter_pkgs` | dict | Build dependency package lists keyed by package manager. | `{"apt": ["build-essential", "cmake", "git"], "dnf": [], "pacman": []}` |
| `tree_sitter_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
