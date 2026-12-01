import common


def on_starting(server):
    # KEDA asks RabbitMQ about the queue by name, even when no consumer is running,
    # so the producer creates it when it starts. If RabbitMQ is not ready, this
    # fails and Kubernetes restarts the pod.
    connection, _ = common.connect()
    connection.close()
