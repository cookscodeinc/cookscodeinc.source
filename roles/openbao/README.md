# OpenBao

`cookscodeinc.source.openbao` installs OpenBao 2.7.3 as a native systemd
service on a dedicated Ubuntu 22.04 AMD64 host. It uses a private HTTPS
listener, integrated Raft storage and declarative file auditing. The
single-node deployment seals after a restart and has no failover.

![OpenBao trust boundaries and integration with source review, Ansible, trusted
services, backups, and disposable workers](docs/openbao-architecture.svg)

## How it fits into the stack

Review the role, the intended target, and the release digests through the
normal Git and CI workflow. Ansible installs the pinned binary and manages
TLS and systemd. The signing key stays on the controller. The server creates
its own key and sends only the certificate signing request to the controller.
The OpenBao service reads the key through a systemd credential.

OpenBao is a private store for approved runtime credentials. A trusted
service receives a dedicated AppRole that reads one named KV v2 path.
The service uses the credential on the server side and exposes only
approved operations to its clients. Workers and general-purpose agents
have no direct OpenBao route and receive no secrets, bearer tokens or
permission to browse paths. A gateway or a management dashboard does not
gain access by being installed on the stack.

Ansible Vault remains available for bootstrap and recovery. Unseal shares
and the bootstrap root token go to separate operator-controlled GPG
recipients. Off-host Raft backups remain separate from unseal custody.

## Before you deploy

- Select a dedicated host, confirm the target in your inventory, and allow
  only the controller and approved service addresses to reach the API.
  Apply the site firewall or network isolation as well as the role's
  systemd IP restrictions.
- Use the exact offline archive and validate it against the accepted
  upstream signature and checksums. The role independently verifies the
  archive and installed binary.
- Use an Ansible-managed, dedicated signing key and public CA certificate
  on the controller. Distribute only the public CA to approved clients.
  Designate separate custodians and an off-host encrypted backup location.
- Schedule manual operator unseal after restarts. A reachable, sealed
  process cannot serve credentials.

## Role inputs

| Input | Purpose |
| --- | --- |
| `openbao_archive` | Absolute path to the verified release archive. |
| `openbao_archive_remote` | Use a root-owned, mode `0600` target cache instead of copying the controller artifact. Defaults to `false`. |
| `openbao_bind_ip` | Exact private IPv4 address assigned to the server or `127.0.0.1` for local-only operation. |
| `openbao_tls_name` | Exact DNS name in the server certificate and client URL. |
| `openbao_trusted_ipv4` | Individual private IPv4 addresses of the operator and approved services. CIDRs and public IPs are refused. |
| `openbao_ca_certificate` | Absolute path to the public CA certificate on the controller. |
| `openbao_ca_key` | Absolute path to the mode `0600` signing key in controller custody. |
| `openbao_tls_revision` | Initial revision `v1`. Supply the next unused revision to renew the identity. |
| `openbao_port` | Private HTTPS API port. Defaults to `8200`. |
| `openbao_cluster_port` | Loopback Raft port. Defaults to `8201`. Preserve it for a single-node restore. |
| `openbao_enabled` | Enable the unit at boot. Defaults to `true`. |
| `openbao_instance` | Defaults to `cookscodeinc-openbao`. The other supported names are reserved for disposable tests. |

For a controller on the same trusted host, set both `openbao_bind_ip` and
`openbao_tls_name` to `127.0.0.1` and set `openbao_trusted_ipv4: []`. The
certificate uses an IP SAN. The API and Raft bind to loopback only.
The controller can pass a scoped secret to a local service through
Ansible. Host-network containers and processes on the host share the
controller's network boundary. Keep untrusted workloads out of that
boundary. Separate OpenBao policies and credentials still apply.

The following values are illustrative. The CA paths refer to files already
managed on the Ansible controller.

```yaml
---
- name: Install the dedicated OpenBao instance
  hosts: openbao_servers
  become: true
  roles:
    - role: cookscodeinc.source.openbao
      vars:
        openbao_archive: /srv/automation/artifacts/openbao_2.7.3_linux_amd64.tar.gz
        openbao_bind_ip: "10.50.20.10"
        openbao_tls_name: "openbao.example"
        openbao_trusted_ipv4:
          - "10.50.20.20"
          - "10.50.20.30"
        openbao_ca_certificate: /srv/automation/pki/openbao/ca.crt
        openbao_ca_key: /srv/automation/pki/openbao/ca.key
```

Check syntax and the selected hosts before running the approved play. The
role converges a server in its existing seal state. It does not initialize
storage, onboard identities, move production credentials or delete state.

## Operations

Use the [operations guide](docs/operations.md) for initialization, renewal,
credential rotation, audit checks, backup and recovery.
