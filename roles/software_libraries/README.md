# Software libraries

Builds, installs or removes a list of source-built libraries and build tools from this collection. Each listed
role keeps its own settings (`<role>_git_repo`, `<role>_build`, `<role>_pkgs`); this role only passes it the
state, runs the build tools first, and removes in reverse order. Removal goes through
`cookscodeinc.utils.autobuild` (`uninstall.yml`), so every installed version of a library is removed.

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `software_libraries_state` | str | `present` builds and installs the listed libraries; `absent` removes every installed version; `teardown` also deletes their source checkouts and built packages. Choices: `present`, `absent`, `teardown`. | `"present"` |
| `software_libraries_libraries` | list | The library and build-tool roles to manage (below). | `[]` |
| `software_libraries_debug` | bool | Display the requested state and the libraries. | `false` |

Libraries this role can run, in build order:

| Name | Role |
| :--- | :--- |
| `cmake` | `cookscodeinc.source.cmake` |
| `meson_install` | `cookscodeinc.source.meson_install` |
| `libei` | `cookscodeinc.source.libei` |
| `libportal` | `cookscodeinc.source.libportal` |
| `qtbase` | `cookscodeinc.source.qtbase` |
| `tree_sitter` | `cookscodeinc.source.tree_sitter` |

## Example

```yaml
- name: Software libraries
  hosts: workstations
  become: true
  roles:
    - role: cookscodeinc.source.software_libraries
      vars:
        software_libraries_libraries: [meson_install, libei, libportal]
```

## Author Information

Maintained by **Jared W. Cook** as part of Cook's Code, Inc.'s source-build collection.
