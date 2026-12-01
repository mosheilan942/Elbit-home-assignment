"""Web service: each POST /tasks puts one message on the queue."""

import json

import pika
from flask import Flask, jsonify, request

import common

# Upper limits keep one task short. The consumer cannot send heartbeats to
# RabbitMQ while it works, so a long task would get its connection closed.
LIMITS_MS = {"wait_ms": 10_000, "cpu_ms": 5_000}

app = Flask(__name__)


@app.post("/tasks")
def create_task():
    task = {}
    for name, limit in LIMITS_MS.items():
        value = request.args.get(name, "0")
        if not (value.isdecimal() and int(value) <= limit):
            return jsonify(error=f"{name} must be a whole number from 0 to {limit}"), 400
        task[name] = int(value)

    try:
        connection, channel = common.connect()
        try:
            # With confirms on, publish returns only after RabbitMQ has the message.
            channel.confirm_delivery()
            channel.basic_publish(
                exchange="",
                routing_key=common.QUEUE,
                body=json.dumps(task),
                properties=pika.BasicProperties(delivery_mode=pika.DeliveryMode.Persistent),
            )
        finally:
            connection.close()
    except pika.exceptions.AMQPError as exc:
        app.logger.error("could not publish: %r", exc)
        return jsonify(error="cannot publish to the queue"), 503
    return jsonify(task), 202
