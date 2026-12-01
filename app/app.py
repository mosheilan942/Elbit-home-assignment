from collections.abc import Mapping

import docker
from docker.errors import DockerException
from flask import Flask, jsonify, request

app = Flask(__name__)


def build_response(containers: list[dict], headers: Mapping[str, str], remote_addr: str | None) -> dict:
    """Shape the JSON returned by GET /containers.

    containers:  raw items from the Engine "list containers" call (like `docker ps`).
    headers:     headers of the HTTP request this app received.
    remote_addr: IP address that opened the connection to this app.
    """
    return {
        # Fields are picked one by one: "Command" and "Labels" can hold secrets,
        # and "Mounts" shows host paths.
        "containers": [
            {
                "id": container["Id"][:12],
                "name": container["Names"][0].lstrip("/"),
                "image": container["Image"],
                "state": container["State"],
                "status": container["Status"],
                # A set, because a port published on IPv4 and IPv6 is listed twice.
                "private_ports": sorted({port["PrivatePort"] for port in container["Ports"]}),
            }
            for container in containers
        ],
        "request": {
            # Behind a proxy, connection_from is the proxy. The caller's address
            # arrives only in the headers the proxy adds.
            "client_ip_per_proxy": headers.get("X-Real-IP"),
            "x_forwarded_for": headers.get("X-Forwarded-For"),
            "connection_from": remote_addr,
        },
    }


@app.get("/containers")
def list_containers():
    try:
        # Created per request, so a missing socket gives a 503 instead of a crash at startup.
        client = docker.from_env()
        try:
            # Low-level call on purpose: client.containers.list() also inspects each
            # container, which returns its environment variables.
            running = client.api.containers()
        finally:
            client.close()
    except DockerException as exc:
        app.logger.error("Docker Engine request failed: %s", exc)
        return jsonify(error="cannot reach the Docker Engine"), 503
    return jsonify(build_response(running, request.headers, request.remote_addr))
