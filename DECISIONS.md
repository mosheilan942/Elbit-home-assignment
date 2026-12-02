# Decision log

## How this file works

- Every design decision gets one entry.
- The AI writes **Context**, **Options** and **AI recommended**.
- I make the choice. I write **Why** and **Trade-off accepted** in my own words.
- Old entries are not rewritten (only empty fields are filled in). If a decision changes, a new entry says which one it replaces.
- IDs D1–D9 are reserved for open questions listed before the work started. Each one appears here when it is decided. New decisions start at D10.

## Scope and assumptions

- Everything runs locally on macOS with OrbStack (Docker + OrbStack Kubernetes). No cloud.
- The Kubernetes + KEDA requirement (R4) is independent of the Docker + Jenkins job chain (R1–R3). Confirmed by the assignment contact.
- Worst-case deadline assumed: submission on Thursday morning, 2026-12-03.

---

## D10 — Work order

- **Date / phase:** 2026-11-30 / planning
- **Context:** About 3 days until submission. R4 is standalone, so the order of work is free.
- **Options:**
  - A: requirement order (Flask → Nginx → Jenkins → KEDA).
  - B: KEDA early (Flask + Nginx → KEDA → Jenkins).
- **AI recommended:** B
- **Chosen:** B
- **Why:** Because KEDA is new to me, and I think it has more weight in the job compared to Jenkins, and I have basic knowledge.
- **Trade-off accepted:** I will have less time to see the Jenkins job through to the end, but I will have more time to sink into the KEDA business.

---

## D11 — Format of the decision log

- **Date / phase:** 2026-11-30 / 0
- **Context:** Goals for this log: (1) track every decision, (2) be sure I know what I decided and why, (3) show that I work *with* AI and do not replace myself with it.
- **Options:**
  1. One `DECISIONS.md` file, one short section per decision.
  2. `docs/adr/`, one file per decision, in the standard ADR (Architecture Decision Record) format.
  3. One table, one row per decision.
- **AI recommended:** 1
- **Chosen:** 1
- **Why:** I think that, in the long run, it is best to use this file. On the one hand, people don't get tired of reading it. On the other hand, you do get an explanation.
- **Trade-off accepted:** You get a short explanation instead of a long one, and maybe some points get dropped, but you can guarantee, most of the time, that people will read this.

---

## D12 — Should `CLAUDE.md` be in the public repo?

- **Date / phase:** 2026-11-30 / 0
- **Context:** `CLAUDE.md` holds the working rules for the AI (mentor, not decision-maker). It could support goal 3 in D11. It also holds personal working notes.
- **Options:**
  - (a) Commit it as it is.
  - (b) Commit it after removing the personal notes.
  - (c) Keep it out of git.
- **AI recommended:** (a) or (b), because it is strong evidence of how the AI was used.
- **Chosen:** (c), for now. In my words: "We will discuss this again near the end."
- **Status:** deferred. Revisit at the final check.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D13 — Repo layout

- **Date / phase:** 2026-11-30 / 0
- **Context:** The layout should be set before the first code file.
- **Options:** One layout was proposed: one folder per area (`jenkins/`, `jobs/`, `pipelines/`, `app/`, `nginx/`, `k8s/`), with `DECISIONS.md` at the root. A folder is created when its first file is added.
- **AI recommended:** the proposed layout
- **Chosen:** accepted as proposed
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D4 — Image tags and CPU architecture

- **Date / phase:** 2026-12-01 / 1
- **Context:** Images are pushed to Docker Hub. The development machine is arm64; many other computers are amd64.
- **Options, tags** (each also adds `latest`):
  1. Jenkins build number.
  2. Git short commit SHA.
  3. Both, for example `12-a1b2c3d`.
- **Options, CPU architecture:**
  1. arm64 only (native build).
  2. arm64 and amd64, using `buildx`.
- **AI recommended:** tags 3. Architecture 1 for now, and try 2 if all jobs pass.
- **Chosen:** tags 3, architecture 1
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D5 — How the app gets access to the Docker socket

- **Date / phase:** 2026-12-01 / 1
- **Context:** The app lists running containers through `/var/run/docker.sock`. Access to this socket is close to root access on the Docker host, and mounting it read-only does not limit API calls. Checked on this machine: inside a container the socket is `0:0`, mode `660`.
- **Options:**
  - A: run the app as root.
  - B: run as a normal user and add the socket's group at run time (`--group-add`).
  - C: use a `docker-socket-proxy` container that allows only selected API calls.
- **AI recommended:** B, and name C in the README as the better choice for production.
- **Chosen:** B
- **Consequences:** The group is not written into the image, so every run command (including Job 3) must pass `--group-add`. On this machine the value is `0` (the root group). B does not limit what the app can do through the Docker API.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D14 — Response of `GET /containers`

- **Date / phase:** 2026-12-01 / 1
- **Context:** The parsing code was started by hand and then handed to the AI, because writing it was less important to learn. Requirement for the source IP: report the first node in the chain (the original caller), not the proxy.
- **Options, container fields:**
  1. The fields of the first draft, including `Command` and `Labels`.
  2. Leave out `Command` and `Labels`, because they can hold secrets.
- **Source IP:** behind a proxy, the app's connection comes from the proxy, so the caller's address can only arrive in a header. The app returns three values side by side: `X-Real-IP` (as `client_ip_per_proxy`), the raw `X-Forwarded-For`, and the connection address (as `connection_from`).
- **AI recommended:** fields 2, and all three address values.
- **Chosen:** fields 2, and all three address values
- **Open:** what Nginx puts in these headers, and so what counts as the "first node", is decided in the Nginx phase.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D15 — How Nginx gets the app's address

- **Date / phase:** 2026-12-01 / 2
- **Context:** Nginx forwards requests to the app container. The address is needed in the Nginx config.
- **Options:**
  1. Write `app:5000` in the config.
  2. Use `${APP_UPSTREAM}` in a config template, with `app:5000` as the default in the Dockerfile.
- **AI recommended:** 2
- **Chosen:** 2
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D16 — The headers Nginx sends to the app

- **Date / phase:** 2026-12-01 / 2
- **Context:** Closes the open point in D14. Nginx must add the source IP to the request headers (R2). The header lines were written by hand as an exercise.
- **Options for `X-Forwarded-For`:**
  1. Append (`$proxy_add_x_forwarded_for`): keeps what the caller sent and adds the address Nginx sees.
  2. Overwrite (`$remote_addr`): keeps only the address Nginx sees.
- **First version (fill-in):** `Host $host`, `X-Real-IP $remote_addr`, and option 1 for `X-Forwarded-For`. No recommendation was given before it was written.
- **AI recommended (after the test):** 1
- **Chosen:** 1
- **Test result:** the caller sent `X-Forwarded-For: 1.2.3.4` and `X-Real-IP: 6.6.6.6`. The app received `X-Real-IP: 192.168.107.1` (the network gateway) and `X-Forwarded-For: 1.2.3.4, 192.168.107.1`.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D17 — Which Kubernetes cluster runs the KEDA part

- **Date / phase:** 2026-12-01 / 4
- **Context:** Kubernetes runs locally. A kind cluster used for other work already exists on this machine. OrbStack also includes Kubernetes, which was turned off.
- **Options:**
  - A: a new kind cluster only for this assignment.
  - B: reuse the existing kind cluster.
  - C: OrbStack Kubernetes.
- **AI recommended:** A
- **Chosen:** C
- **Why:** I don't think the reviewer is going to copy my work and rebuild it themselves. It's supposed to be on my local machine, and I'm supposed to show the scale up and down with CPU and with queue busyness.
- **Trade-off accepted:** _pending_

---

## D6 — Which queue

- **Date / phase:** 2026-12-01 / 4
- **Context:** The KEDA part needs a third-party queue that KEDA can read. What KEDA counts affects when it treats the work as finished.
- **Options:**
  - RabbitMQ: acknowledgments are built in. With the `http` protocol, KEDA can also count unacknowledged messages.
  - Redis list: simpler. No built-in acknowledgment, and removed items are no longer counted.
  - Kafka: more setup, and the number of active consumers in a group is limited by the number of partitions.
- **AI recommended:** RabbitMQ
- **Chosen:** RabbitMQ, with a time limit. In my words: "let's try RabbitMQ with a limited time window, so we catch on time if we are losing time we don't have."
- **Time limit (accepted):** 90 minutes of work from the start of the installation. Success: RabbitMQ runs in the cluster, KEDA reads the queue, and a consumer scales from 0 to 1 when a message arrives. If it is missed: stop and decide whether to switch to a Redis list.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D7 — What KEDA scales, and on which signals

- **Date / phase:** 2026-12-01 / 4
- **Context:** The assignment says: "Implement KEDA on both containers to control the pods in terms of scale up and down." The containers listed just before are an application and a queue application. The assignment contact was asked, and wants at least two scaling signals: one is the number of messages waiting in the queue; for the second he gave the queue's CPU use as an example and said other options are fine. As reported, he did not say whether the broker itself must be scaled. The official RabbitMQ Cluster Operator docs (v2.23.3) support scaling a RabbitMQ cluster only between 0 and its full size.
- **Options:**
  - A: two apps with one `ScaledObject` each (a producer on CPU, a consumer on queue length).
  - B1: one consumer app with two signals (queue length and its own CPU).
  - B2: B1, plus RabbitMQ switched off and on (0 ↔ 1) through the operator, on a schedule.
  - C: scale the broker between 1 and N.
- **AI recommended:** A at first. After the exact requirement text and the operator docs: B2.
- **Chosen:** B1 first. RabbitMQ off and on is added only if time remains. In my words: "Let's do it with queue length and CPU, and we'll see if we have more time. Then we will do the RabbitMQ off and on."
- **Consequence:** until that part is added, KEDA scales only the application. The README must explain why the broker is not autoscaled.
- **Why:** I think it's better to do B, because this is how I understand what the reviewer said, including scenarios like a CPU spike or a lot of requests to the app.
- **Trade-off accepted:** _pending_

---

## D18 — How RabbitMQ is installed

- **Date / phase:** 2026-12-01 / 4
- **Context:** An earlier recommendation was to install with the RabbitMQ Cluster Operator. A check of its release (v2.23.3) then showed that it also requires `cert-manager`.
- **Options:**
  1. The official image with our own Kubernetes files.
  2. The RabbitMQ Cluster Operator, plus `cert-manager`.
- **AI recommended:** 1. It replaces the earlier operator recommendation.
- **Chosen:** 1
- **Note:** switching a single plain node off and on with KEDA is expected to work, but it has not been tested, and the operator documentation does not cover it.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D9 — How load is created

- **Date / phase:** 2026-12-01 / 4
- **Context:** The tests need many light messages (queue signal) and a few CPU-heavy ones (CPU signal). One goal is to show "a lot of requests".
- **Options:**
  - A: a script on the Mac that publishes to the queue through `port-forward`.
  - B: a Kubernetes Job that publishes messages.
  - C: a producer web service that turns each HTTP request into one message.
- **AI recommended:** B
- **Chosen:** C. In my words: "We can do an app where each request creates a message in the queue."
- **Consequence:** the producer runs as one fixed replica without a `ScaledObject`. KEDA scales the consumer, using the queue length and the consumer's own CPU (see D7).
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D8 — Scaling settings of the consumer

- **Date / phase:** 2026-12-01 / 4
- **Context:** One `ScaledObject` on the consumer with two triggers: the queue length and the consumer's own CPU. The consumer requests `100m` CPU and is limited to `500m`.
- **Chosen values** (written by hand in `k8s/manifests/40-scaledobject.yaml`):
  - `pollingInterval`: 10 s
  - `cooldownPeriod`: 200 s
  - `minReplicaCount`: 0, `maxReplicaCount`: 10
  - HPA scale-down `stabilizationWindowSeconds`: 150 s
  - Queue trigger: `http` protocol, `QueueLength` mode, 5 messages per pod
  - CPU trigger: `Utilization`, 100 (percent of the request)
- **AI recommended:** only for two values. For the CPU target, 100 (the options were 50, 100 and 200). For the protocol, `http`, so that messages being processed are counted. The other values were chosen by hand.
- **First test result:** an idle consumer with an empty queue was scaled to 0 within 3 s of creating the `ScaledObject`, not after the cooldown. With 0 pods and one message, a pod started about 6 s later and the task finished after 8 s.
- **Queue test (100 light messages):** pods went 0 → 1 → 5 → 10 within about 35 s (the default HPA rule adds at most 4 pods or 100% per 15 s). The queue was empty after about 65 s. The pods then went 10 → 9 → 1 about 190 to 200 s after sending, and to 0 at about 263 s, which is the last active time plus the 200 s cooldown. CPU stayed near 1%.
- **CPU test (20 heavy messages, 5 s of CPU each):** the queue trigger asked for 4 pods. The CPU trigger then asked for 8 and 10, with each pod at about 500% of its request. The CPU-driven step came about 30 s after the queue-driven step, because the HPA had no CPU value for the new pods at first, and the last step came after the queue was empty.
- **Why** (my words from the chat, with the final numbers):
  - Polling every 10 seconds: to see the changes quickly, but not so quickly that we couldn't follow them.
  - Cooldown of 200 seconds: waiting about 3 minutes and 20 seconds to see the scale to zero is fine.
  - Minimum 0 and maximum 10: sensible, considering that this runs on my Mac.
  - Queue target of 5 messages per pod: I want to show the effect of scaling up and down quickly, without many messages. With 5 messages per pod we see the impact quickly.
  - CPU: we want to measure both the queue length and the CPU, because it makes sense that the limit is 500% of the request.
  - Scale-down window of 150 seconds: shorter than the cooldown, to see time pass between the scale-down and the cooldown period.
- **Trade-off accepted:** _pending_

---

## D19 — Docker Hub repository names

- **Date / phase:** 2026-12-01 / 3 (preparation)
- **Context:** Jobs 1 and 2 push images to Docker Hub. Docker accepts only lowercase letters in repository names (checked: a name with capital letters gives "must be lowercase"). The first proposed names were `elbitPythonApp` and `elbitJenkinsapp`. The second image is the Nginx proxy, so "jenkins" in its name could confuse a reader.
- **Options for the Nginx image:** keep `elbitjenkinsapp` (lowercase), or rename it to say what it is.
- **AI recommended:** a name that says what the image is, for example `elbitnginxproxy`.
- **Chosen:** Job 1 (Flask app): `elbitpythonapp`. Job 2 (Nginx proxy): `elbitnginxproxyapp`.
- **Checked (2026-12-02, outside Jenkins):** a push with the access token created both repositories. Both are public: an anonymous `docker pull` works, so Job 3 does not need to log in.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D1 — Where and how Jenkins runs

- **Date / phase:** 2026-12-02 / 3
- **Context:** the jobs need the `docker` command and the Job DSL plugin. R3 says the Nginx port must be open only on "the Jenkins machine's localhost". The official Jenkins image has no `docker` command.
- **Options:**
  - A: a custom Jenkins image (Dockerfile) with the Docker CLI, plugins and configuration as code (JCasC). It can be rebuilt, but it takes about 1.5 hours more work and is not required.
  - B: the official Jenkins image with no Dockerfile. Plugins are added by clicks, and the `docker` command is installed by hand inside the container. It is lost if the container is recreated, and the localhost question for Job 3 stays open.
  - C: Jenkins on the Mac, installed with Homebrew. Jobs use the Mac's `docker` command, and "Jenkins machine's localhost" is the Mac's localhost.
- **AI recommended:** first A, then C after you questioned why a Dockerfile was needed.
- **Chosen:** C. Homebrew `jenkins-lts` 2.580.3 (Java 21), run as a `brew services` login agent. It listens only on `127.0.0.1:8080` (checked with `lsof`). Plugins and the Docker Hub credential are set up in the web interface.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D2 — Job DSL script security

- **Date / phase:** 2026-12-02 / 3
- **Context:** Job DSL runs Groovy code with full access to Jenkins. By default, Jenkins script security blocks a DSL script until an administrator approves it.
- **Options:**
  - A: turn script security off for Job DSL (one checkbox). This is the fastest, but any edit to `seed.groovy` runs without review.
  - B: keep it on. An administrator approves `seed.groovy` in "In-process Script Approval". The approval covers the exact text (a hash), so each edit needs a new approval.
  - C: run the DSL in the Groovy sandbox, with the Authorize Project plugin to choose which user the seed job runs as. This is the most correct, and it takes the most setup.
- **AI recommended:** B. It costs one click per edit and keeps the security check.
- **Chosen:** B.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D3 — How the jobs chain

- **Date / phase:** 2026-12-02 / 3
- **Context:** Job 3 needs the images from Jobs 1 and 2. The demo should show the full flow.
- **Options:**
  - A: run each job by hand.
  - B: upstream triggers defined in `seed.groovy`. Job 2 starts when Job 1 succeeds, and Job 3 starts when Job 2 succeeds. Job 3 uses the `latest` tag.
  - C: Job 3 takes the exact image tags as parameters and is started from Jobs 1 and 2 with `build job:`. It tests exactly what was built, but needs more code.
- **AI recommended:** B. One click on Job 1 shows the whole chain.
- **Chosen:** B.
- **Why:** _pending_
- **Trade-off accepted:** _pending_

---

## D20 — Switching the RabbitMQ broker off and on (stretch goal of D7)

- **Date / phase:** 2026-12-02 / 4
- **Context:** The broker can't be woken by its own queue: with 0 broker pods, nobody can read the queue. So the trigger must be something that works while the broker is off. The main KEDA demo was already rehearsed and pushed, so this work had a time limit (until 21:45) and a rollback plan.
- **Options for where it lives:**
  - A: a separate demo file, `k8s/stretch/50-rabbitmq-schedule.yaml`, applied only to show it.
  - B: part of the normal setup in `k8s/manifests/`, always applied, with a schedule that keeps the broker on whenever a demo might happen.
- **AI recommended:** A. The normal setup and the main runbook stay unchanged, and an "office hours" window can't switch the broker off during the interview.
- **Chosen:** A, with a KEDA `cron` trigger on the `rabbitmq` StatefulSet:
  - `start: 5-59/10 * * * *`, `end: "*/10 * * * *"`, `timezone: Asia/Jerusalem`: on at :05, :15 … :55 and off at :00, :10 … :50 (5 minutes on, 5 off). The first value of `end` was `10-59/10`; it was changed after the first test (see below).
  - `desiredReplicas: "1"`, `minReplicaCount: 0`, `maxReplicaCount: 1`
  - `pollingInterval: 10`, `cooldownPeriod: 50`
  - `restoreToOriginalReplicaCount: true`, so deleting the ScaledObject sets the broker back to 1.
- **Learned on the way:**
  - Time zone names are case-sensitive on Linux (`Asia/Jerusalem` exists, `ASIA/JERUSALEM` does not). `start` and `end` must differ.
  - A new ScaledObject applied outside its window goes to the minimum within seconds, so it is applied inside a window.
  - KEDA 2.21.1 (`cron_scaler.go`) is "inside the window" only when the **next end comes before the next start**. With `end: 10-59/10` there was no end at :00, so the start at :55 had no effect, and the broker was off from :50 to :05. With `end: "*/10 …"` the windows alternate evenly.
  - In YAML, a value that starts with `*` is an alias, so `*/10 * * * *` must be quoted. The server dry run caught it.
- **Test (2026-12-02, first schedule):** the consumer was paused at 0 (`autoscaling.keda.sh/paused-replicas: "0"`) and 5 messages were sent. The broker went off (pod gone, volume `Bound`, producer answered 503). At 21:05:03 KEDA started it again (`triggered by s0-cron-Asia-Jerusalem-…`), and it was ready 13 s later. The queue still held all 5 messages, and the same producer pod answered 202 without a restart. After the consumer was resumed, it drained the queue in 11 s. Deleting the ScaledObject left the broker at 1.
- **Test (final schedule):** applied inside the window, the broker stayed on. It started at 21:25:04 (window start plus one check). Window end 21:30:00: KEDA marked it inactive at 21:30:09 and set it to 0 at 21:30:50, as designed. In one earlier run (window end 21:20:00), it went to 0 only at 21:24:44; the cause was not found (no other operator log lines, no restarts).
- **Why:** _pending_
- **Trade-off accepted:** _pending_
