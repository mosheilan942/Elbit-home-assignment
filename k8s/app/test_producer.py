import json
from types import SimpleNamespace

import pytest

import common
from producer import app


@pytest.fixture
def broker(monkeypatch):
    """A fake RabbitMQ that records what the producer publishes."""
    record = SimpleNamespace(published=[], closed=False)
    channel = SimpleNamespace(
        confirm_delivery=lambda: None,
        basic_publish=lambda **kwargs: record.published.append(kwargs),
    )
    connection = SimpleNamespace(close=lambda: setattr(record, "closed", True))
    monkeypatch.setattr(common, "connect", lambda: (connection, channel))
    return record


def test_one_request_publishes_one_persistent_message(broker):
    response = app.test_client().post("/tasks?wait_ms=100&cpu_ms=200")

    assert response.status_code == 202
    assert len(broker.published) == 1
    message = broker.published[0]
    assert message["routing_key"] == "tasks"
    assert json.loads(message["body"]) == {"wait_ms": 100, "cpu_ms": 200}
    assert message["properties"].delivery_mode == 2  # saved to disk by the broker
    assert broker.closed


@pytest.mark.parametrize("query", ["wait_ms=abc", "wait_ms=-1", "wait_ms=10001", "cpu_ms=5001"])
def test_invalid_task_size_is_rejected_and_nothing_is_published(broker, query):
    response = app.test_client().post(f"/tasks?{query}")

    assert response.status_code == 400
    assert broker.published == []
