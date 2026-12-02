# KEDA demo runbook (R4)

KEDA scales the `consumer` Deployment on two signals: the length of the RabbitMQ queue `tasks`, and the consumer's own CPU.
The `producer` turns each HTTP request into one queue message.

```
curl / load.sh ──port-forward──► producer ──► RabbitMQ queue "tasks" ──► consumer (0..10 pods)
                                 1 pod                ▲                       ▲
                                                      │ queue length (http)   │ CPU (metrics-server)
                                                      └──────── KEDA ─────────┘
```

All commands run from the repository root. They use the full `kubectl --context orbstack ...` form, because short aliases such as `k` differ between shells.

## Settings (`k8s/manifests/40-scaledobject.yaml`)
| Setting | Value | Effect |
|---|---|---|
| `pollingInterval` | 10 s | How often KEDA checks the queue (decides 0 ↔ 1) |
| `cooldownPeriod` | 200 s | Time after the last active check before 1 → 0 |
| `minReplicaCount` / `maxReplicaCount` | 0 / 10 | |
| HPA `scaleDown.stabilizationWindowSeconds` | 150 s | The HPA scales down to the highest recommendation of the last 150 s |
| Queue trigger | `QueueLength`, target 5, `protocol: http` | `http` counts ready + unacknowledged messages |
| CPU trigger | `Utilization`, target 100 % | Percent of the consumer's CPU request (`100m`) |

## 1. Set up from scratch (once)
Needs OrbStack with Kubernetes enabled (context `orbstack`), `helm` and `jq`.
```sh
helm upgrade --install metrics-server metrics-server --repo https://kubernetes-sigs.github.io/metrics-server/ --version 3.14.0 -n kube-system --wait
helm upgrade --install keda keda --repo https://kedacore.github.io/charts --version 2.21.1 -n keda --create-namespace --wait

kubectl --context orbstack apply -f k8s/manifests/00-namespace.yaml
bash k8s/scripts/create-rabbitmq-secret.sh           # generates the password; never printed
kubectl --context orbstack apply -f k8s/manifests/10-rabbitmq.yaml
kubectl --context orbstack -n keda-demo rollout status statefulset/rabbitmq --timeout=180s

docker build -t keda-worker:dev k8s/app             # OrbStack's cluster uses the local Docker images
kubectl --context orbstack apply -f k8s/manifests/20-producer.yaml   # declares the queue at startup
kubectl --context orbstack apply -f k8s/manifests/30-consumer.yaml
kubectl --context orbstack apply -f k8s/manifests/40-scaledobject.yaml
```

## 2. Pre-flight checks (read-only)
| Check | Command | Expected |
|---|---|---|
| Cluster | `kubectl config current-context` | `orbstack` |
| KEDA | `kubectl --context orbstack -n keda get pods` | 3 pods `Running` |
| KEDA metrics API | `kubectl --context orbstack get apiservice v1beta1.external.metrics.k8s.io` | `AVAILABLE True` |
| metrics-server | `kubectl --context orbstack -n keda-demo top pods` | CPU and memory values |
| Worker image | `docker image inspect keda-worker:dev --format '{{.Id}}'` | an image ID |
| ScaledObject | `kubectl --context orbstack -n keda-demo get scaledobject consumer` | `READY True`, `ACTIVE False` |

## 3. Terminals
| Terminal | Command | Purpose |
|---|---|---|
| T1 | `kubectl --context orbstack -n keda-demo port-forward svc/producer 18000:8000` | Reach the producer from the Mac |
| T2 | `bash k8s/scripts/watch.sh` | One status line every 3 s |
| T3 | commands below | |

Check T1 without creating a message: `curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:18000/tasks` prints `405` (the producer accepts only POST).

`watch.sh` columns: `READY`/`UNACK` = messages waiting / being processed, `ACTIVE` = KEDA's 0 ↔ 1 decision, `PODS(ready)`, and the value the HPA sees for each trigger next to its target.

Starting state: `0 0 False 0(0) - -`.

## 4. Queue test: 100 light messages
```sh
bash k8s/scripts/load.sh 100 3000 0 20      # COUNT WAIT_MS CPU_MS PARALLEL
```
Rehearsal 2026-12-02 (load sent at about 17:05:33):
| Time | `watch.sh` | Who acted |
|---|---|---|
| 17:05:36 | READY 100, 0 pods | Messages wait; no consumer yet |
| 17:05:46 | ACTIVE True, 1 pod, UNACK 1 | KEDA operator: 0 → 1 |
| 17:05:56 | 5 pods, queue/pod 99 | HPA: wants 20, scale-up limit allows +4 |
| 17:06:13 | 10 pods, queue/pod 18.2 | HPA: wants 19, capped at max 10 |
| 17:06:33 | queue empty | |

Evidence:
```sh
kubectl --context orbstack -n keda-demo describe hpa keda-hpa-consumer          # both metrics + "New size" events
kubectl --context orbstack -n keda-demo get events --field-selector involvedObject.kind=ScaledObject
kubectl --context orbstack -n keda logs deploy/keda-operator --since=10m | grep scaleexecutor
```

## 5. Scale down (about 3.5 minutes after the queue is empty)
| Time | `watch.sh` | Why |
|---|---|---|
| 17:06:47 | ACTIVE False, still 10 pods | Queue trigger inactive; both clocks are running |
| 17:08:56 | 10 → 3 | The last HPA recommendation of 10 (17:06:25) left the 150 s window; the highest left was 3 |
| 17:09:11 | 3 → 1 | The recommendation of 3 (17:06:40) left the window; 1 is the HPA minimum |
| 17:09:55 | 1 → 0 | KEDA: `lastActiveTime` 17:06:33 + 200 s cooldown |

```sh
kubectl --context orbstack -n keda-demo get scaledobject consumer -o jsonpath='{.status.lastActiveTime}{"\n"}'   # UTC
```

## 6. CPU test: 20 heavy messages (start from 0 pods)
```sh
bash k8s/scripts/load.sh 20 0 5000 10
```
Each message uses 5 s of CPU. A pod is limited to `500m`, so it runs at about 500 % of its `100m` request.

Rehearsal 2026-12-02 (load sent at about 18:13:32). The "reason" column is the HPA's own event text:
| Time | `watch.sh` | Who acted, and why |
|---|---|---|
| 18:13:43 | 0 → 1, ACTIVE True | KEDA operator (queue trigger) |
| 18:13:56 | 1 → 4, queue/pod 20, CPU `-` | HPA, `external metric s0-rabbitmq-tasks above target`: 20 / 5 = 4. CPU: "no metrics returned" for the new pods |
| 18:14:11 | 4 → 5, CPU 501 % | HPA, `cpu resource utilization above target`. On scale-up, the HPA counts pods without a CPU reading yet as 0 % |
| 18:14:26 | 5 → 10, CPU 500 % | HPA, CPU: 5 × 500 / 100 = 25, capped by +100 % per 15 s and by max 10 |
| 18:14:38 | queue empty, still 10 pods | Overshoot: CPU describes the recent past, so the last step came when the work was almost done |
| 18:17:11 | 10 → 1 | HPA: the last recommendation of 10 (18:14:41, CPU 416 %) left the 150 s window; the next one was 1 |
| 18:17:53 | 1 → 0 | KEDA: `lastActiveTime` 18:14:33 + 200 s |

On 2026-12-01 the same test went 4 → 8 → 10: the CPU step depends on how many pods already had a CPU reading at the HPA check.

## 7. Reset and recovery
| Situation | Command |
|---|---|
| Port-forward stopped | Run the T1 command again |
| Empty the queue | `kubectl --context orbstack -n keda-demo exec rabbitmq-0 -- rabbitmqctl purge_queue tasks` |
| Start a test from 0 pods | Wait until `watch.sh` shows `0(0)`: about 3.5 min after the queue is empty |
| ScaledObject not `READY` | `kubectl --context orbstack -n keda-demo describe scaledobject consumer` and the operator log |

## 8. Stretch: switch the broker off and on (D20)
A KEDA `cron` trigger on the RabbitMQ StatefulSet: on at :05, :15 … :55, off at :00, :10 … :50 plus the 50 s cooldown (Asia/Jerusalem).
It lives in `k8s/stretch/`, outside the normal setup. Apply it **inside** an on-window (minutes :X5 to :X9): a new ScaledObject outside its window goes to 0 at once.

```sh
# Keep messages in the queue: pause the consumer at 0
kubectl --context orbstack -n keda-demo annotate scaledobject consumer autoscaling.keda.sh/paused-replicas=0 --overwrite
bash k8s/scripts/load.sh 5 1000 0 5
kubectl --context orbstack apply -f k8s/stretch/50-rabbitmq-schedule.yaml

kubectl --context orbstack -n keda-demo get statefulset rabbitmq -w          # 1 -> 0 -> 1
# While it is off:
curl -s -o /dev/null -w '%{http_code}\n' -X POST 'http://127.0.0.1:18000/tasks?wait_ms=1000&cpu_ms=0'   # 503
kubectl --context orbstack -n keda-demo get pvc data-rabbitmq-0              # still Bound
# After it is back:
kubectl --context orbstack -n keda-demo exec rabbitmq-0 -- rabbitmqctl list_queues name messages_ready   # the 5 messages

# Clean up: resume the consumer, delete the schedule (the broker goes back to 1)
kubectl --context orbstack -n keda-demo annotate scaledobject consumer autoscaling.keda.sh/paused-replicas-
kubectl --context orbstack delete -f k8s/stretch/50-rabbitmq-schedule.yaml
```
While the broker is off, `watch.sh` shows `?` in the queue columns.

Tests of 2026-12-02:
| Check | Result |
|---|---|
| Data | While the broker was off, the volume stayed `Bound` and the producer answered 503. After the restart, all 5 messages were still in the queue, and the same producer pod answered 202 without a restart |
| On | 21:05:03 and 21:25:04: the window start plus up to one 10 s check (event `Scaled apps/v1.StatefulSet keda-demo/rabbitmq from 0 to 1, triggered by s0-cron-…`). Ready about 13 s later |
| Off, as designed | Window end 21:30:00: `Active False/ScalerCooldown` at 21:30:09, last active 21:29:59, broker 0 at 21:30:50 (+ 50 s cooldown) |
| Off, late (once) | Window end 21:20:00: broker 0 only at 21:24:44. The KEDA operator logged nothing else in between; the cause was not found. If it happens in the demo, say so and show `kubectl describe scaledobject rabbitmq` |
