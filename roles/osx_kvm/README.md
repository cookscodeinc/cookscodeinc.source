# [OSX-KVM](https://github.com/kholia/OSX-KVM)

Run macOS on QEMU/KVM. With OpenCore + Monterey + Ventura + Sonoma support now! Only commercial (paid) support is available now to avoid spammy issues. No Mac system is required.

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `osx_kvm_state` | str | Role lifecycle state.; choices: present, absent, teardown | `"present"` |
| `osx_kvm_debug` | bool | Display non-sensitive role settings. | `false` |
| `osx_kvm_repository` | str | Upstream source repository. | `"https://github.com/kholia/OSX-KVM.git"` |
| `osx_kvm_revision` | str | Explicit Git revision, tag or commit. | `""` |
| `osx_kvm_checkout_dir` | path | Absolute dedicated source checkout directory. | `""` |
| `osx_kvm_checkout_user` | str | Explicit non-root account that owns the source checkout. | `""` |
| `osx_kvm_update` | bool | Allow updating an existing Git checkout. | `false` |

Checks out upstream source under an explicitly selected non-root account. The parent directory must already be writable by that account. This does not download macOS, create virtual disks, configure libvirt, install QEMU, or start a virtual machine. Absent/teardown fail safely rather than risking deletion of user-owned VM disks.
