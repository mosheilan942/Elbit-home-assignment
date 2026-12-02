#!/usr/bin/env bash
# Demo status view: one line every few seconds with the queue, KEDA's active flag,
# the consumer pods and the value the HPA sees for each trigger.
# Read-only: it runs only `kubectl get` and `rabbitmqctl list_queues`.
# Usage: watch.sh [SECONDS]   (default 3; stop with Ctrl-C)
set -uo pipefail

CONTEXT="${KUBE_CONTEXT:-orbstack}"
NAMESPACE=keda-demo
interval=${1:-3}

kc() { kubectl --context "$CONTEXT" -n "$NAMESPACE" "$@"; }

printf '%-9s %6s %6s  %-7s %-11s %-15s %s\n' TIME READY UNACK ACTIVE "PODS(ready)" "QUEUE/POD(5)" "CPU%(100)"
while true; do
  queue=$(kc exec rabbitmq-0 -- rabbitmqctl list_queues --quiet --no-table-headers name messages_ready messages_unacknowledged 2>/dev/null \
    | awk '$1=="tasks"{print $2, $3}')
  # One call for the Deployment, the ScaledObject and the HPA that KEDA created.
  state=$(kc get deploy/consumer scaledobject/consumer hpa/keda-hpa-consumer -o json 2>/dev/null | jq -r '
    def item(k): .items[] | select(.kind == k);
    def metric(t): (item("HorizontalPodAutoscaler").status.currentMetrics // []) | map(select(.type == t)) | .[0];
    def qty: if . == null then "-" elif test("m$") then (rtrimstr("m") | tonumber / 1000 | tostring) else . end;
    [ (item("ScaledObject").status.conditions[] | select(.type == "Active") | .status),
      "\(item("Deployment").spec.replicas // 0)(\(item("Deployment").status.readyReplicas // 0))",
      (metric("External").external.current.averageValue | qty),
      (metric("Resource").resource.current.averageUtilization // "-") ] | @tsv')
  read -r ready unacked <<<"${queue:-? ?}"
  IFS=$'\t' read -r active pods per_pod cpu <<<"${state:-?	?	?	?}"
  printf '%-9s %6s %6s  %-7s %-11s %-15s %s\n' "$(date +%T)" "$ready" "$unacked" "$active" "$pods" "$per_pod" "$cpu"
  sleep "$interval"
done
