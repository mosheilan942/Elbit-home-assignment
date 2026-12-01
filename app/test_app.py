from types import SimpleNamespace

import docker
from docker.errors import DockerException

from app import app, build_response


def engine_container(name, ports):
    """One item as the Engine list call returns it, with the fields that must not leak."""
    return {
        "Id": "5ffcd8c8c80671939fc2c8941f3b5bccdcdea637440ea14a88f0390cec559ab3",
        "Names": [f"/{name}"],
        "Image": "nginx:alpine",
        "State": "running",
        "Status": "Up 2 minutes",
        "Command": "server --password=hunter2",
        "Labels": {"token": "secret"},
        "Ports": ports,
        "Mounts": [{"Source": "/host/path"}],
    }


def summary(name, private_ports):
    return {
        "id": "5ffcd8c8c806",
        "name": name,
        "image": "nginx:alpine",
        "state": "running",
        "status": "Up 2 minutes",
        "private_ports": private_ports,
    }


def test_no_containers_gives_an_empty_list():
    assert build_response([], {}, "10.0.0.2")["containers"] == []


def test_each_container_is_one_object_with_only_the_selected_fields():
    containers = [
        # The same port published on IPv4 and IPv6 is listed twice.
        engine_container(
            "web",
            [
                {"IP": "0.0.0.0", "PrivatePort": 80, "PublicPort": 8088, "Type": "tcp"},
                {"IP": "::", "PrivatePort": 80, "PublicPort": 8088, "Type": "tcp"},
            ],
        ),
        engine_container("worker", []),
    ]

    result = build_response(containers, {}, "10.0.0.2")

    assert result["containers"] == [summary("web", [80]), summary("worker", [])]


def test_proxy_headers_are_reported_next_to_the_connection_address():
    headers = {
        "X-Real-IP": "192.168.215.1",
        "X-Forwarded-For": "192.168.215.1",
        "Authorization": "Bearer secret",
    }

    result = build_response([], headers, "10.0.0.2")

    assert result["request"] == {
        "client_ip_per_proxy": "192.168.215.1",
        "x_forwarded_for": "192.168.215.1",
        "connection_from": "10.0.0.2",
    }


def test_without_a_proxy_the_client_ip_is_empty():
    result = build_response([], {}, "10.0.0.2")

    assert result["request"] == {
        "client_ip_per_proxy": None,
        "x_forwarded_for": None,
        "connection_from": "10.0.0.2",
    }


def test_get_containers_returns_the_list_and_closes_the_client(monkeypatch):
    closed = []
    fake_client = SimpleNamespace(
        api=SimpleNamespace(containers=lambda: [engine_container("web", [])]),
        close=lambda: closed.append(True),
    )
    monkeypatch.setattr(docker, "from_env", lambda: fake_client)

    response = app.test_client().get("/containers", headers={"x-real-ip": "192.168.215.1"})

    assert response.status_code == 200
    assert response.get_json()["containers"] == [summary("web", [])]
    assert response.get_json()["request"]["client_ip_per_proxy"] == "192.168.215.1"
    assert closed == [True]


def test_returns_503_when_docker_engine_is_unreachable(monkeypatch):
    def unreachable():
        raise DockerException("permission denied")

    monkeypatch.setattr(docker, "from_env", unreachable)

    response = app.test_client().get("/containers")

    assert response.status_code == 503
    assert response.get_json() == {"error": "cannot reach the Docker Engine"}
