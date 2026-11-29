# Emacs

Build Emacs via the shared Autobuild workflow. Configuration is opt-in; no personal
repository, implicit vault variables or missing mdopen role are required.

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `emacs_state` | str | present; absent/teardown require verified manual removal | present |
| `emacs_debug` | bool | Enable debugging | false |
| `emacs_manage_configuration` | bool | Configure the selected account | false |
| `emacs_manage_nvm` | bool | Optional NVM role | false |
| `emacs_manage_rust` | bool | Optional Rust role | false |
| `emacs_extra_packages` | list | Optional packages, including mdopen only if available from a configured repository | [] |
| `emacs_config_repository` | str | Explicit configuration Git repository | empty |
| `emacs_config_revision` | str | Configuration Git ref | main |
| `emacs_config_dir` | path | Account configuration checkout | ~/.emacs.d |
| `emacs_authinfo_manage` | bool | Replace the selected Authinfo file | false |
| `emacs_authinfo_path` | path | Managed credentials file | ~/.authinfo |
| `emacs_authinfo_entries` | list | machine/login/password dictionaries from encrypted inventory | [] |

Authinfo accepts non-whitespace credential fields only. Never place credentials
in public inventory. Preserve existing credentials unless explicitly opting into
file management. Source removal is deliberately not automatic.
