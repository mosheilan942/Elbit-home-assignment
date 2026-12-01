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
