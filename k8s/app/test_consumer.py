import json
import threading
from types import SimpleNamespace

import consumer

BODY = json.dumps({"wait_ms": 100, "cpu_ms": 200})


def test_ack_is_sent_only_after_the_work(monkeypatch):
    steps = []
    monkeypatch.setattr(consumer.time, "sleep", lambda seconds: steps.append(("wait", seconds)))
    monkeypatch.setattr(consumer, "burn_cpu", lambda ms: steps.append(("cpu", ms)))
    channel = SimpleNamespace(basic_ack=lambda tag: steps.append(("ack", tag)))

    consumer.handle(channel, 7, BODY)

    assert steps == [("wait", 0.1), ("cpu", 200), ("ack", 7)]


def test_stop_request_finishes_the_current_message_and_takes_no_more(monkeypatch):
    stop = threading.Event()
    acked, cancelled = [], []

    def deliveries(queue, inactivity_timeout):
        for tag in (1, 2):
            yield SimpleNamespace(delivery_tag=tag), None, BODY

    # SIGTERM arrives while the first message is being processed.
    monkeypatch.setattr(consumer.time, "sleep", lambda seconds: stop.set())
    monkeypatch.setattr(consumer, "burn_cpu", lambda ms: None)
    channel = SimpleNamespace(consume=deliveries, basic_ack=acked.append, cancel=lambda: cancelled.append(True))

    consumer.consume(channel, stop)

    assert acked == [1]
    assert cancelled == [True]
