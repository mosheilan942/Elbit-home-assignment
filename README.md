# DevOps home assignment: Jenkins Job DSL, Docker, Nginx, Kubernetes with KEDA

Everything runs locally on macOS with [OrbStack](https://orbstack.dev) (Docker engine and a one-node Kubernetes cluster).
Every design decision, with the options and the reasons, is in [DECISIONS.md](DECISIONS.md).

| # | Requirement | Where | Evidence |
|---|---|---|---|
| R0 | One Job DSL Groovy file creates the jobs | [`jobs/seed.groovy`](jobs/seed.groovy) | The seed job's console lists the 3 generated jobs |
| R1 | Job 1 builds the Flask app (lists running containers) and pushes it to Docker Hub | [`app/`](app), [`pipelines/Jenkinsfile.app`](pipelines/Jenkinsfile.app) | Docker Hub `mosheilan/elbitpythonapp`, tags `<build#>-<sha7>` and `latest` |
| R2 | Job 2 builds Nginx that proxies to the app and adds the source IP, and pushes it | [`nginx/`](nginx), [`pipelines/Jenkinsfile.nginx`](pipelines/Jenkinsfile.nginx) | Docker Hub `mosheilan/elbitnginxproxyapp` |
| R3 | Job 3 runs both, publishes Nginx on localhost only, sends a request and verifies it | [`pipelines/Jenkinsfile.e2e`](pipelines/Jenkinsfile.e2e) | Job 3 console: the response and 5 passing checks |
| R4 | Kubernetes with an app, a third-party queue and KEDA scaling up and down | [`k8s/`](k8s), runbook [`k8s/DEMO.md`](k8s/DEMO.md) | `watch.sh` timelines, HPA and KEDA events |
| R5 | Everything in GitHub | this repository | |

## Architecture

### Part 1: Jenkins pipeline (R0–R3)
```
seed job ──Job DSL──► job1-build-python-app ──on success──► job2-build-nginx-proxy ──on success──► job3-e2e-test
                       docker build + push                  docker build + push                   docker pull, run, curl, verify
                       elbitpythonapp                        elbitnginxproxyapp

Job 3 on the Mac:   curl 127.0.0.1:8088 ──► e2e-proxy (Nginx) ──e2e-net──► e2e-app (Flask) ──/var/run/docker.sock──► Docker engine
```
- **Flask app** (`app/`): `GET /containers` returns the running containers and the request headers the app received.
  It runs Gunicorn as a non-root user (UID 10001) and reads the Docker socket. See [Security notes](#security-notes-and-trade-offs).
- **Nginx proxy** (`nginx/`): the official `nginx:1.30.8` image plus one config template.
  It sends requests to `app:5000` (changeable with `APP_UPSTREAM`), and sets `X-Real-IP` and `X-Forwarded-For`.
- **Jobs 1 and 2** tag each image `<build number>-<7-char commit>` and `latest` (arm64 only, see D4), log in to Docker Hub with a per-build login folder, push, and delete the login.
- **Job 3** pulls both `latest` images, starts the app first (Nginx resolves `app` once, at startup), then Nginx with `-p 127.0.0.1:8088:80`. It retries until HTTP 200 (Nginx answers 502 until the app is ready), and checks:
  1. `client_ip_per_proxy` (the `X-Real-IP` Nginx set) is present;
  2. both containers appear in the list;
  3. `docker port` shows `127.0.0.1:8088` only;
  4. a request to the Mac's LAN address on port 8088 is refused.

  It removes the containers and the network at the end, even when a check fails.

Observed in Job 3: `client_ip_per_proxy` is `192.168.107.1`, the gateway of the `e2e-net` network, not `127.0.0.1`.
The request goes from the Mac through OrbStack's port forwarder into the Linux VM, and Docker's port publishing delivers it through the network gateway.
`connection_from` is the Nginx container (`192.168.107.3`): behind a proxy, the app only sees the proxy. That is why the header exists.

### Part 2: KEDA (R4)
```
curl / load.sh ──port-forward──► producer ──► RabbitMQ queue "tasks" ──► consumer (0..10 pods)
                                 1 pod                ▲                       ▲
                                                      │ queue length (http)   │ CPU (metrics-server)
                                                      └──────── KEDA ─────────┘
```
- **Producer** (Flask): each `POST /tasks?wait_ms=…&cpu_ms=…` becomes one saved message in the queue `tasks`.
- **RabbitMQ** `4.4.1-management` (official image): one node, a StatefulSet with a 1 Gi volume. The password is generated into a Kubernetes Secret and never printed.
- **Consumer**: takes one message at a time (`prefetch_count=1`), waits and/or uses CPU, and acknowledges the message only after the work. On `SIGTERM` it finishes the current message first.
- **KEDA 2.21.1**: one `ScaledObject` on the consumer with two triggers.
  - **Queue length**: target 5 messages per pod. It uses the `http` protocol, so messages being processed are counted too.
  - **CPU**: target 100 % of the `100m` request.
  - KEDA itself scales 0 ↔ 1, from the queue only, because CPU can't wake an app with no pods. The HPA it creates (`keda-hpa-consumer`) scales 1 ↔ 10, taking the higher of the two signals.

The full runbook, with commands, expected output and rehearsal timings, is in [`k8s/DEMO.md`](k8s/DEMO.md).

#### Why the broker is not autoscaled
RabbitMQ is not autoscaled, for two reasons:
1. **It holds state.** Adding pods (horizontal scaling) only helps if the pods share the work. A second plain RabbitMQ pod would be a separate broker with its own queues: messages would be split between two brokers, and KEDA would read only one of them. Scaling the broker out needs RabbitMQ clustering with replicated (quorum) queues. Without that, the only option is vertical scaling: more CPU and memory for the one pod.
2. **Scaling it to zero is a catch-22.** With 0 broker pods, the producer can't publish (it returns 503), and KEDA's queue trigger can't read the queue, so no queue signal could ever wake the system up again. The broker would need a different trigger, such as a time schedule (KEDA `cron`).

Instead, KEDA scales the consumer on two signals, queue length and CPU, as the assignment contact asked. The broker gets a time schedule, kept in a separate demo file that is not part of the normal setup ([`k8s/stretch/50-rabbitmq-schedule.yaml`](k8s/stretch/50-rabbitmq-schedule.yaml), D20). A KEDA `cron` trigger switches it off and on. Messages saved before the shutdown are still in the queue after it, because the queue is durable, the messages are persistent and the volume stays. While it is off, the producer answers 503. See section 8 of [`k8s/DEMO.md`](k8s/DEMO.md).

## Repository layout
```
app/                Flask app (R1): app.py, tests, Dockerfile
nginx/              Nginx image (R2): Dockerfile, templates/default.conf.template
jobs/seed.groovy    Job DSL seed (R0)
pipelines/          Jenkinsfile.app (R1), Jenkinsfile.nginx (R2), Jenkinsfile.e2e (R3)
k8s/app/            producer and consumer (one image, two commands), tests, Dockerfile
k8s/manifests/      namespace, RabbitMQ, producer, consumer, ScaledObject (applied in file order)
k8s/scripts/        create-rabbitmq-secret.sh, load.sh, watch.sh
k8s/stretch/        broker off/on schedule (KEDA cron), applied only for the demo
k8s/DEMO.md         KEDA runbook
DECISIONS.md        decision log
```

## Running it

### Prerequisites
- macOS on Apple silicon with OrbStack (Docker, and Kubernetes for R4), Homebrew, `jq`.
- A Docker Hub account and a personal access token with **Read & Write** permission.

### Jenkins (R0–R3)
Jenkins runs directly on the Mac (D1). It is set up once in the web interface; there is no configuration as code.
1. `brew install jenkins-lts && brew services start jenkins-lts`. Jenkins listens on `127.0.0.1:8080` only.
2. Open http://localhost:8080, unlock it with `~/.jenkins/secrets/initialAdminPassword`, choose **Install suggested plugins**, and create the admin user.
3. **Manage Jenkins → Plugins**: install **Job DSL**.
4. **Manage Jenkins → Credentials → Global → Add**: kind *Username with password*, your Docker Hub user and token, **ID `dockerhub`**.
5. **New Item → `seed` (Freestyle)**:
   - Git: this repository, branch `*/main`.
   - Build step **Process Job DSLs → Look on Filesystem → `jobs/seed.groovy`**.
6. Run `seed`. The first run fails with `script not yet approved for use` (D2). Approve it in **Manage Jenkins → In-process Script Approval**, then run `seed` again. It creates the three jobs.
7. Run **`job1-build-python-app`**. Jobs 2 and 3 start by themselves when the job before them succeeds (D3).

The Homebrew service starts Jenkins with a minimal `PATH`, so each Jenkinsfile adds `/opt/homebrew/bin` (for `docker` and `jq`).

### KEDA (R4)
See [`k8s/DEMO.md`](k8s/DEMO.md): setup from scratch, pre-flight checks, the queue test and the CPU test.

### Tests
```sh
(cd app && uv run --no-project --python 3.14 --with-requirements requirements.txt --with pytest python -m pytest -q)
(cd k8s/app && uv run --no-project --python 3.14 --with-requirements requirements.txt --with pytest python -m pytest -q)
```
6 and 7 tests pass.

## Security notes and trade-offs
- **The Docker socket is root-level access.** The Flask app and Jenkins both talk to the Docker engine through `/var/run/docker.sock`. Whoever can use the socket can start a privileged container, so this equals root on the Docker host.
  - The app runs as a non-root user, gets only the socket's group (`--group-add 0` on OrbStack, D5), and only lists containers. The socket still allows any API call.
  - In production: a read-only Docker API proxy, or a different design that doesn't need the socket.
- **Nginx is published on `127.0.0.1` only.** A port published without an IP listens on all interfaces (`0.0.0.0`), and on Linux Docker's iptables rules bypass host firewalls such as ufw. Job 3 checks the binding, and checks that the LAN address is refused.
- **Headers.** `X-Real-IP` is *overwritten* by Nginx, so a client can't fake it. `X-Forwarded-For` is *appended to*, so its first entries can come from the client. Only the last entry was added by this proxy.
- **Nginx runs its master process as root** (official image, needed for port 80); its workers run as the `nginx` user. An unprivileged image on a high port would avoid this.
- **Docker Hub token.**
  - It is stored as a Jenkins credential (encrypted in `JENKINS_HOME`) and bound only in the push stage with `withCredentials`. Jenkins masks it in logs.
  - It is passed to `docker login --password-stdin` from a single-quoted shell step, so Groovy never puts it into the command text.
  - Each build uses its own login folder (`DOCKER_CONFIG`), deleted after the push. The job `PATH` leaves out `/usr/local/bin`, so `docker-credential-osxkeychain` can't move the token into the macOS keychain.
- **Job DSL script security stays on** (D2). An administrator approves `seed.groovy`, and each edit needs a new approval. The Jenkinsfiles run in the Groovy sandbox.
- **Jenkins listens on `127.0.0.1` only.**
- **RabbitMQ credentials.** They are generated by `k8s/scripts/create-rabbitmq-secret.sh` straight into a Secret (password from `openssl rand`, sent to `kubectl` on stdin). KEDA reads them through a `TriggerAuthentication`, and no manifest contains them.
- **Images are public** on Docker Hub. They contain no secrets.

## Assumptions and limits
- Local only: macOS with OrbStack, arm64 images only (D4).
- R4 is independent of R1–R3, as confirmed with the assignment contact.
- Jenkins is configured by hand in the web interface (D1). The steps above are the documentation.
- Job 3 reads the Docker Hub account name from its Jenkinsfile (`HUB_USER`), because the repositories are public and it needs no token.
- Job 3's LAN check uses `ipconfig getifaddr en0` (Wi-Fi). On a Mac with no address on `en0`, this check would not test anything.
- RabbitMQ is one node without high availability.
