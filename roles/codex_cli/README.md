# codex_cli

Install a reviewed native Codex release in an already provisioned dedicated
KVM guest. The controller downloads an independently locked AMD64 npm
distribution; the guest does not need internet access, Node.js, or npm.
The role does not provision a VM or change its network, kernel, or sandbox
configuration. No provider credential is read or installed.

## Role Variables

| Variable | Default | Description |
| --- | --- | --- |
| `codex_cli_install_approved` | `false` | Explicit approval for installation and sandbox acceptance. |
| `codex_cli_guest_uuid` | `""` | Independently verified dedicated KVM guest UUID. |
| `codex_cli_version` | `0.169.1` | Exact reviewed native release. |
| `codex_cli_archive_sha512` | Pinned release digest | Independently reviewed archive checksum; must match the chosen version. |
| `codex_cli_controller_cache` | `""` | Private absolute artifact cache on the unprivileged controller. |

The role verifies the guest identity before artifact staging. It uses the
official platform archive, verifies the complete checksum on both sides of
the transfer, refuses unsafe archive members and unexpected existing
runtime contents, and installs only root-owned versioned files. It creates
a dedicated non-login worker account with a private home and no
supplementary groups. Native sandbox acceptance selects the explicit Codex
`:workspace` permission profile and disables network and temporary-directory
write grants. Fixed local test code verifies workspace writes, rejects a write
outside the workspace, and checks loopback denial with a positive control.
Failure does not enable user namespaces, relax sandboxing or invoke
inference. A successful probe is not authorization to run generated code:
outer containment and a bounded inference and dispatch contract must be
accepted separately. No worker is enrolled in Paperclip by this role.

Repeat execution verifies exact installed content and reruns the temporary
sandbox probe without making persistent changes. Interrupted or drifted
runtime directories require review rather than automatic replacement.
