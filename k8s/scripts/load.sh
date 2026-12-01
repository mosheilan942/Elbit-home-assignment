#!/usr/bin/env bash
# Sends many requests to the producer. Each request creates one queue message.
# Needs, in another terminal:
#   kubectl --context orbstack -n keda-demo port-forward svc/producer 18000:8000
set -euo pipefail

usage="usage: load.sh COUNT [WAIT_MS] [CPU_MS] [PARALLEL]"
count=${1:?$usage}
wait_ms=${2:-1000}
cpu_ms=${3:-0}
parallel=${4:-10}
url="${PRODUCER_URL:-http://127.0.0.1:18000}/tasks?wait_ms=${wait_ms}&cpu_ms=${cpu_ms}"

echo "sending $count requests: wait_ms=$wait_ms cpu_ms=$cpu_ms, $parallel in parallel"
# Prints how many requests got each HTTP status (202 = message queued).
seq "$count" | xargs -P "$parallel" -I{} curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$url" | sort | uniq -c
