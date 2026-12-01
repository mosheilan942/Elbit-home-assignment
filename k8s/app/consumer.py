"""Worker: takes one message at a time and acknowledges it after the work."""

import json
import logging
import signal
import threading
import time

import common

log = logging.getLogger("consumer")


def burn_cpu(milliseconds):
    """Use this much CPU time. With a CPU limit it takes longer on the clock."""
    end = time.process_time() + milliseconds / 1000
    while time.process_time() < end:
        pass


def handle(channel, delivery_tag, body):
    task = json.loads(body)
    log.info("start %s", task)
    time.sleep(task["wait_ms"] / 1000)
    burn_cpu(task["cpu_ms"])
    # Only now. If the pod dies before this line, RabbitMQ delivers the message again.
    channel.basic_ack(delivery_tag)
    log.info("done  %s", task)


def consume(channel, stop):
    # inactivity_timeout lets the loop check `stop` while the queue is empty.
    for method, _, body in channel.consume(common.QUEUE, inactivity_timeout=1):
        if stop.is_set():
            break
        if method is not None:
            handle(channel, method.delivery_tag, body)
        if stop.is_set():
            break
    channel.cancel()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("pika").setLevel(logging.WARNING)

    # Kubernetes sends SIGTERM before it removes a pod. The current message is
    # finished first, so no work is thrown away.
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    connection, channel = common.connect()
    # One unacknowledged message per pod, so waiting messages stay available to new pods.
    channel.basic_qos(prefetch_count=1)
    log.info("waiting for messages")
    consume(channel, stop)
    connection.close()
    log.info("stopped")


if __name__ == "__main__":
    main()
