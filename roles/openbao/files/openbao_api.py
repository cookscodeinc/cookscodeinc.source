"""HTTPS OpenBao API used by the Ansible-managed lifecycle."""

import json
import re
import ssl
from urllib import error, parse, request


class OpenBaoError(RuntimeError):
    """A bounded failure that never includes an HTTP response or credentials."""


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(  # noqa: PLR0913, PLR0917
        self, req, fp, code, msg, headers, newurl
    ):
        # urllib defines this callback signature.
        return None


class OpenBao:
    def __init__(self, address, ca_file, token=None):
        url = parse.urlsplit(address)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username
            or url.password
            or url.path
            or url.query
            or url.fragment
        ):
            raise OpenBaoError("An exact HTTPS origin is required")
        self.address = address
        self.token = token
        tls = ssl.create_default_context(cafile=ca_file)
        tls.minimum_version = ssl.TLSVersion.TLSv1_2
        self.opener = request.build_opener(
            request.ProxyHandler({}), NoRedirect(), request.HTTPSHandler(context=tls)
        )

    def call(  # noqa: PLR0913
        self,
        method,
        path,
        payload=None,
        *,
        expected=(200, 204),
        binary=False,
        wrap=None,
        timeout=8,
    ):
        if not path.startswith("/v1/"):
            raise OpenBaoError("Invalid OpenBao API path")
        data = payload
        headers = {"Accept": "application/json"}
        if isinstance(payload, dict):
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        elif isinstance(payload, bytes):
            headers["Content-Type"] = "application/octet-stream"
        if self.token:
            headers["X-Vault-Token"] = self.token
        if wrap:
            headers["X-Vault-Wrap-TTL"] = wrap
        req = request.Request(
            self.address + path, data=data, headers=headers, method=method
        )
        try:
            response = self.opener.open(req, timeout=timeout)
        except error.HTTPError as exc:
            response = exc
        except (error.URLError, TimeoutError, OSError):
            raise OpenBaoError("OpenBao TLS or transport unavailable") from None
        with response:
            status = response.status
            if status not in expected:
                raise OpenBaoError(
                    f"Unexpected OpenBao HTTP {status} during {method} {path}"
                )
            limit = 64 * 1024 * 1024 if binary else 2 * 1024 * 1024
            body = response.read(limit + 1)
        if len(body) > limit:
            raise OpenBaoError("OpenBao response exceeded its size limit")
        if binary:
            return status, body
        try:
            return status, json.loads(body) if body else {}
        except (ValueError, UnicodeError):
            raise OpenBaoError("OpenBao returned invalid data") from None

    def data(self, method, path, payload=None, **kwargs):
        return self.call(method, path, payload, **kwargs)[1]


def identity_name(name):
    if not isinstance(name, str) or re.fullmatch(r"[a-z][a-z0-9-]{0,34}", name) is None:
        raise OpenBaoError("Invalid OpenBao identity name")
    return name


def health(client):
    return client.data("GET", "/v1/sys/health", expected=(200, 429, 472, 473, 501, 503))


def initialize(client, config):
    state = health(client)
    if state["initialized"] or not state["sealed"]:
        raise OpenBaoError("OpenBao already initialized or in an unexpected state")
    return client.data("PUT", "/v1/sys/init", config, timeout=45)


def unseal(client, share):
    if not share or not health(client)["sealed"]:
        raise OpenBaoError("OpenBao is already unsealed or the share is absent")
    return client.data("PUT", "/v1/sys/unseal", {"key": share}, timeout=45)


def configure_audit(client, audit_file):
    devices = client.data("GET", "/v1/sys/audit")["data"]
    present = devices.get("managed-file/")
    if (
        set(devices) != {"managed-file/"}
        or not present
        or present["type"] != "file"
        or present["options"]["file_path"] != audit_file
    ):
        raise OpenBaoError("The declarative audit sink is absent or has drifted")


def ensure_backend(client, route, name, config):
    entries = client.data("GET", route)["data"]
    present = entries.get(name + "/")
    if present is None:
        client.data("POST", route + "/" + name, config)
    elif present["type"] != config["type"] or (
        "options" in config and present.get("options") != config["options"]
    ):
        raise OpenBaoError("An existing OpenBao mount has unexpected configuration")


def configure_service(client, name, ttl, max_ttl):
    name = identity_name(name)
    client.data(
        "PUT",
        f"/v1/sys/policies/acl/{name}",
        {"policy": f'path "services/data/{name}" {{ capabilities = ["read"] }}'},
    )
    client.data(
        "POST",
        f"/v1/auth/approle/role/{name}",
        {
            "token_policies": [name],
            "token_no_default_policy": True,
            "token_ttl": ttl,
            "token_max_ttl": max_ttl,
            "secret_id_num_uses": 1,
            "secret_id_ttl": "15m",
        },
    )


def configure_backends(client, audit_file):
    configure_audit(client, audit_file)
    ensure_backend(
        client,
        "/v1/sys/mounts",
        "services",
        {"type": "kv", "options": {"version": "2"}},
    )
    ensure_backend(client, "/v1/sys/auth", "approle", {"type": "approle"})
    ensure_backend(client, "/v1/sys/auth", "userpass", {"type": "userpass"})


def login_operator(client, name, password):
    name = identity_name(name)
    return client.data(
        "POST", f"/v1/auth/userpass/login/{name}", {"password": password}
    )["auth"]


def configure_operator(client, name, password, services):
    name = identity_name(name)
    grants = {
        "auth/token/revoke-accessor": ["update"],
        "auth/token/lookup-self": ["read"],
        "auth/token/revoke-self": ["update"],
        "sys/audit": ["read", "sudo"],
        "sys/storage/raft/snapshot": ["read", "sudo"],
    }
    for entry in services:
        service = identity_name(entry)
        grants[f"services/data/{service}"] = ["read", "create", "update"]
        grants[f"auth/approle/role/{service}/role-id"] = ["read"]
        grants[f"auth/approle/role/{service}/secret-id"] = ["update"]
    rules = "\n".join(
        f"path {json.dumps(path)} {{ capabilities = {json.dumps(rights)} }}"
        for path, rights in grants.items()
    )
    client.data(
        "PUT", "/v1/sys/policies/acl/openbao-lifecycle-admin", {"policy": rules}
    )
    # Update the password only through the explicit operator lifecycle action.
    client.data(
        "POST",
        f"/v1/auth/userpass/users/{name}",
        {
            "password": password,
            "token_policies": ["openbao-lifecycle-admin"],
            "token_no_default_policy": True,
            "token_ttl": "15m",
            "token_max_ttl": "30m",
        },
    )


def put_secret(client, name, values):
    return client.data(
        "POST", f"/v1/services/data/{identity_name(name)}", {"data": values}
    )


def issue_service(client, name, wrap=None):
    name = identity_name(name)
    role = client.data("GET", f"/v1/auth/approle/role/{name}/role-id")["data"][
        "role_id"
    ]
    result = client.data(
        "POST", f"/v1/auth/approle/role/{name}/secret-id", {}, wrap=wrap
    )
    return role, result["wrap_info"] if wrap else result["data"]


def service_login(client, role_id, secret_id):
    return client.data(
        "POST", "/v1/auth/approle/login", {"role_id": role_id, "secret_id": secret_id}
    )["auth"]


def snapshot(client):
    content = client.call(
        "GET", "/v1/sys/storage/raft/snapshot", binary=True, timeout=45
    )[1]
    if not content.startswith(b"\x1f\x8b"):
        raise OpenBaoError("OpenBao did not return a Raft snapshot")
    return content


def restore(client, content, *, force=False):
    route = (
        "/v1/sys/storage/raft/snapshot-force"
        if force
        else "/v1/sys/storage/raft/snapshot"
    )
    if not content.startswith(b"\x1f\x8b"):
        raise OpenBaoError("Invalid OpenBao snapshot")
    client.data("POST", route, content, timeout=45)
