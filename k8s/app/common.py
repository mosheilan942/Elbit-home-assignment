import os

import pika

QUEUE = "tasks"


def connect():
    """Connect to RabbitMQ and make sure the queue exists. Declaring it again is safe."""
    connection = pika.BlockingConnection(pika.URLParameters(os.environ["AMQP_URL"]))
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE, durable=True)
    return connection, channel
