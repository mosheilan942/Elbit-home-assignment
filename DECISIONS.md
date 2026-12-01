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
