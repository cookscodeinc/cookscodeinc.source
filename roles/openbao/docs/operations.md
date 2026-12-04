# OpenBao operations

[OpenBao role and configuration](../README.md)

![OpenBao lifecycle from a sealed deploy through network verification,
custodian unseal, service onboarding, rotation and isolated restore](openbao-lifecycle.svg)

## Deployment checklist

| Stage | Evidence to retain |
| --- | --- |
| Lab acceptance | Verified source artifact, repeat convergence, TLS renewal, allowed and denied service calls, token rotation, audit outage and isolated restore. These checks passed with synthetic data. |
| Operator preparation | Checksum-verified package, dedicated host and machine UUID, TLS name, exact trusted IPv4 addresses, a denied-network probe, and designated GPG custodians. |
| First live run | Verified TLS and seal state, trusted and denied network probes, then Ansible-managed initialization and custodian unseal. |
| Service onboarding | Approval for the exact consumer and KV path, verified read and denial, tested rotation, and a recovery rehearsal before cutover. |

## Accept a new deployment

1. Run the reviewed Ansible installation against the dedicated host. From
   the controller, use the public CA to verify HTTPS hostname and trust.
   Probe the denied network without credentials. Recheck the trusted
   route afterwards so a stopped service cannot be mistaken for a firewall.
2. Use the authorized Ansible operator lifecycle to initialize once and
   direct the encrypted unseal shares and bootstrap token to their
   designated recipients. Custodians submit their own shares through
   that workflow. Keep bootstrap output out of play output, Git and
   application logs. If initialization is interrupted, inspect the
   endpoint and custody record before retrying.
3. Check the managed file audit device is active before configuring
   identities. Verify that the scoped operator identity can read its
   own token metadata and audit status. Revoke the bootstrap root token
   after those checks pass.
4. For each separately approved service, record its exact KV path and
   intended trusted host. Verify its own read, a denied cross-service
   read, a denied list and write, and denied administrative access.
   Deliver bootstrap material through the managed workflow to the
   trusted service only. Prove short-lived access expires and can be
   revoked.

The normal health endpoints for this single-node deployment are as follows.
HTTPS verification still applies to error responses.

| HTTP status from `/v1/sys/health` | Meaning | Operator action |
| --- | --- | --- |
| `501` | Storage has not been initialized. | Initialize once through the approved custody workflow. |
| `503` | The node is sealed. | Check the planned or unexpected restart and unseal with the required custodians. |
| `200` | The active node is unsealed. | Check audit health and the exact service authorization before onboarding. |

## Renew certificates and rotate credentials

Before the certificate expires, select an unused `openbao_tls_revision`
and converge the same role. Ansible generates the replacement key on the
server, signs the request on the controller and verifies the new key pair
and hostname. The service restarts sealed. Recheck TLS with the expected
CA and have custodians unseal it during the planned outage. Verify the
authorized service can read its path again.

Provider credential rotation and OpenBao token rotation are separate.
Where the provider supports overlap, issue the replacement under the
managed provider workflow, write it to the same approved path and verify
that the consumer actually uses it before revoking the old credential.
Issue a new short-lived service session and verify new access before
revoking the old session. A sealed, unreachable or denying OpenBao
endpoint should stop the credential-dependent operation.

## Audit, backup and recovery

The default file audit log is
`/var/lib/cookscodeinc-openbao/audit.jsonl`. Keep it private, monitor
write errors and free space, and verify both a permitted and denied
request appear without exposing credential values. Reopen the file
after log rotation and confirm auditing recovers. Test loss of the
only audit sink without creating an unaudited fallback.

Use the scoped operator workflow to capture a Raft snapshot and encrypt
it to the approved backup recipient before storing it off-host. Record
which origin it belongs to and keep the encryption keys and unseal
custody outside the backup location.

Restore to a newly initialized, isolated instance with its own verified
TLS identity, the same Raft node ID and loopback cluster port, and no
shared Raft route to the source. Use the original custodians to unseal
restored data. Check the snapshot's versioned secret value, the
authorized and denied paths, and audit behavior before enabling any
consumer. Keep the original environment in service until recovery is
independently approved.

The isolated fixture exercised install convergence, renewal, scope denial,
credential and token rotation, audit failure, restart and snapshot recovery
with synthetic data. Live network policy, custodian participation and
each production consumer need their own acceptance.
