#!/usr/bin/env bash
# Creates the RabbitMQ credentials as a Kubernetes Secret.
# The password is generated here. It is never printed, written to a file, or
# passed as a command argument (it goes to kubectl through stdin).
set -euo pipefail

CONTEXT="${KUBE_CONTEXT:-orbstack}"
NAMESPACE=keda-demo
SECRET=rabbitmq-credentials

k() { kubectl --context "$CONTEXT" -n "$NAMESPACE" "$@"; }

if k get secret "$SECRET" >/dev/null 2>&1; then
  echo "secret $SECRET already exists, left unchanged"
  exit 0
fi

user=demo
password=$(openssl rand -hex 24)
host="rabbitmq.$NAMESPACE.svc.cluster.local"

# amqp-url: used by the application. http-url: used by KEDA.
k create secret generic "$SECRET" --from-env-file=/dev/stdin <<EOF
username=$user
password=$password
amqp-url=amqp://$user:$password@$host:5672/%2F
http-url=http://$user:$password@$host:15672/
EOF
