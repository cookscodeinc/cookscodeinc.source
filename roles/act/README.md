# [act](https://github.com/nektos/act?tab=readme-ov-file)

Run your GitHub Actions locally! Why would you want to do this? Two reasons:

* Fast Feedback - Rather than having to commit/push every time you want to test out the changes you are making to your .github/workflows/ files (or for any changes to embedded GitHub actions), you can use act to run the actions locally. The environment variables and filesystem are all configured to match what GitHub provides.
* Local Task Runner - I love make. However, I also hate repeating myself. With act, you can use the GitHub Actions defined in your .github/workflows/ to replace your Makefile!

## Role Variables

| Variable | Type | Description / Choices | Default |
| :--- | :--- | :--- | :--- |
| `act_git_repo` | dict | Upstream repository selection and requested source revisions passed to Autobuild. | `{"provider": "github", "owner": "nektos", "name": "act"}` |
| `act_build` | dict | Build options passed to Autobuild. | `{"enable": true, "flags": "", "script": "make", "checkinstall": true}` |
| `act_bashrc` | dict | Optional shell initialization settings passed to Autobuild. | `{"enabled": true, "name": "{{ act_git_repo.name }}", "marker": "# {mark} Ansible - {{ act_git_repo.name }}"}` |
| `act_pkgs` | dict | Build dependency package lists keyed by package manager. | `{"apt": ["build-essential", "git"], "dnf": [], "pacman": []}` |
| `act_debug` | bool | Display the requested role state without exposing configuration secrets. | `false` |

Build settings use normal role-default precedence. The existing source build entrypoints remain available.
