# Software factory: target architecture

Status: living design document. The build plan's Stages 0 to 7 are built: the
loop from an issue to a merged pull request runs on the cluster under policy,
hard caps and human approval. Stage 8, the first customer, closed 2026-09-28:
a planted regression in the demo app went from alert to fixed in prod in 31
minutes without a human. Stage 9, the factory working on itself, closed
2026-09-29: the factory's own agents fixed five of its open defects, each
merged through the card and rolled by a roll task, and the fix of a sixth,
the blocked gateway key, reached `main` through the controller from the
lane's own pull request. Stage 10, hardening, closed
2026-09-30: the recovery of the Stage 9 close brought back every table, a
security audit stage sends its findings to a human, a review without a
verdict is a finding, the harness runs as a server that takes a message
mid-session and the first message is the loop nudge, untrusted text is
sanitised in and out, one model provider and a month cap bound the spend,
and the factory's own lane merged 25 fixes through the card. Stage 11,
building from a spec, closed 2026-09-30: a spec card on an empty board
became a deployed link shortener through a planner, ten planned cards,
four agents at once and a merge queue, with processes composed from YAML
blocks and a check that refuses what cannot work, and with 17 cards the
human had to refile. Stage 12's first bugfix round closed 2026-10-01: the
same spec on a fresh project built clean in 1 h 43 min, with no refile, no
failed card and only the plan's and the merges' clicks, after agent time
became hours, the supervisor began to message the running session instead
of ending it, finished work survived every cap, and the sandbox gained what
CI runs. Stage 15 built the project screen and the project agent (5.7)
on 2026-10-11, without members, approvers per project and GitHub import
and export, and its exit test passed the same day. Stage 16 made the chat
the window the same day (5.7): the board's reads and actions as chat tools,
the `system` tool, refusals that name the fitting action, the planner's
questions before acceptance, budgets by plan size, the deploy gate, a
provider refusal that costs no attempt, rolls in a session gap, members
with approvers per project and GitHub import and export. In its exit test
the chat alone built an app with one gap, main's CI result, and a read
built the same evening closed it. Stage 17 put the lane on its default
tier with each call's cost on the ledger, closed most of what Stage 16 left
open, and built the screen's open points (5.7) on 2026-10-12. In its exit
test the chat took one spec through a plan of six cards to the last merge
with one gap: a pull request the factory opens outside a card merges only
in Forgejo. Its lane criterion failed, since no lane card after the probe
landed through the lane. Stage 18 closed that gap on 2026-10-13: with a
card's scope bounded at filing, access declared in one table, the briefs'
rules carried by checks and the factory's own work filed through the
planner, the probe and 17 lane cards landed on the factory's own code at
0.019 to 1.24 EUR with no controller rebuild; a two-hour provider budget
refusal parked every model step at no spend and no failed attempt while
the merge queue drained on its deterministic gates.
Sections that describe built behaviour say so. The rest is still design. We amend this file as the design moves,
so it always holds the current design plus the explanations behind it.

Decided so far:

- Approach A: custom Go control plane, opencode as the first worker harness
  behind the adapter contract (6.2), which lets several harnesses run side
  by side. pi and goose are the next to try, and the choice is per task
  class and by measurement.
- Talos Linux as the node operating system on three Hetzner Cloud machines.
- Go for all custom services.
- Forgejo plus Forgejo Actions for version control, issue tracking and CI.
- Sequenced dogfooding: hand-build a minimal factory, add a demo app as first
  customer, then let the factory work on its own repositories.

How to read: every section states the design first, then a Background part
explains the concepts behind it for a developer who is new to the operations
side.

## 1. What we are building

A largely autonomous software factory: agents turn specs, issues and telemetry
into tested, reviewed, deployed changes, with human escalation as a tool call
used as seldom as possible. Five planes in a loop:

```
signals (issues, telemetry, alerts)
   -> control plane (tasks, policy, budgets, audit)
      -> agent workers in sandboxes (opencode, per-task identity)
         -> verification (tests, security, model review, policy)
            -> merge and deploy (PRs, GitOps)
               -> telemetry -> signals
```

The fixed principles from the design conversation (see
`docs/software_factory_conversation_export.md`):

- Kubernetes is the substrate, not the orchestrator. Durable execution is
  Temporal.
- The harness is replaceable, behind adapters, talking to a model gateway.
- Policy lives outside the LLM, enforced by code and network rules.
- Identity belongs to the task, not the machine. Short-lived credentials only.
- Agents exchange artifacts. Git is the coordination mechanism. Humans and
  the project agent may message a running agent, and the gates judge the
  result (which amended "agents exchange artifacts, not chat").
- Human approval is a workflow state. No process waits three days for a person.
- Everything is immutable and re-seedable from Git plus object storage.
- Reliability comes from how an AI step is built, not from its prompt
  (Sebastian, 2026-10-12). Each step has a limited scope. It gets all the
  context it needs, including the history of the steps before it, all the
  tools it needs, tools to gather more, and a clear view of its goal. It
  checks its own work and corrects itself, and every refusal it meets names
  the state and the fitting action, so it can. A weak spot gets its fix in
  code, in a tool's shape, in a check or in the configuration, and a step
  that is too large is made smaller by construction. A prompt rule stays the
  last resort: needed at times, but brittle, and such rules accumulate.
  Stage 16's four principles for the project agent (5.7) apply this idea to
  the chat.
- No agent is asked for a fact that a tool or an injected input can carry.
  factoryd puts a card's budget, spend, model calls, tokens and state into
  the session supervisor's and the gate supervisor's inputs from its own
  store, and a session's brief states its budget left and its agent time
  left (roadmap 199). The gateway's task_costs tool holds the same figures,
  and no step is offered it.

## 2. Three ways to build it

| | Approach | Verdict |
|---|---|---|
| A | Custom Go control plane on Temporal, opencode workers | Chosen. Full control over identity, policy, budgets. Most learning and portfolio value |
| B | OpenHands self-hosted as the agent platform, glue code around it | Fastest to a demo, but you learn OpenHands rather than the platform, and its roadmap becomes your architecture |
| C | Kubernetes-native: Argo Workflows instead of Temporal, no custom scheduler | Least custom code, weakest durable-execution story |

### 2.1 Approach B explained: what OpenHands is

OpenHands (formerly OpenDevin) is a self-hostable, open source agent platform.
It bundles four things into one product:

- An agent loop. A Python program that alternates between model calls and tool
  calls: run a command, edit a file, browse a page. The loop keeps going until
  the model declares the task done. OpenHands ships several agent
  implementations, the main one being CodeAct, which works from a scratchpad
  and tool feedback rather than a fixed plan.
- A runtime. An abstraction over the place the agent works: a Docker container
  by default, Kubernetes possible, remote runtimes too. Commands and file
  edits execute inside it. The runtime is disposable, the conversation lives on
  the server.
- A server and web UI. Session management, conversation history, a chat
  interface where you watch the agent work and steer it.
- A resolver mode. A headless mode that takes a GitHub issue or failing PR,
  produces a fix, and opens a pull request. This is their autonomous loop.

What OpenHands does not give us, and the reason we build Approach A:

- No task-level identity. The runtime is a container, not a cryptographically
  attested workload with a capability set.
- No policy, budget or approval enforcement. Nothing in OpenHands answers
  "may this agent call Firecrawl, and for how many euros".
- No durable multi-day orchestration. The resolver runs one issue to one PR.
  Waiting days for an approval, retrying with a stronger model, resuming with
  kept artifacts: not its model.
- The agent loop itself is theirs. Swapping the brain means swapping the
  product.

How we build the same shape with Go, reusing what OpenHands had to write:

| OpenHands part | Our equivalent | Written by us? |
|---|---|---|
| Agent loop (CodeAct) | opencode, driven headless over its JSON event stream (6.1) | No, reused. The harness is the replaceable part |
| Runtime sandbox abstraction | sandbox-manager in `factoryd`: per-task namespace, ServiceAccount, gVisor pod, network policy | Yes, Go |
| Server, sessions, history | `factoryd` task and session registry, session records in Postgres and S3 | Yes, Go |
| Web chat UI | Ops and approval console first. Interactive attach over ACP later if wanted | Yes, Go server-rendered |
| Resolver (issue to PR) | The Temporal task workflow: intake, sandbox, verification, PR, approval, merge | Yes, Go |
| Microagents (repo knowledge) | Repository context files plus MCP tools, same idea, no new component | Reused pattern |
| LLM configuration | LiteLLM behind `factory-gateway`, per-task virtual keys | Partly, gateway is ours |

The short version: OpenHands is a product that bundles the agent brain with a
small server. We keep our brains pluggable (opencode first), and spend our Go
code only on what an enterprise actually lacks: identity, policy, budgets,
audit, and durable orchestration.

### 2.2 Approach C explained: Kubernetes-native with Argo

Background first, since this whole approach rests on one Kubernetes feature.

A Kubernetes cluster runs containers in pods. Beyond that, it lets you teach it
new object types: a custom resource definition (CRD) adds a new kind of object
to the cluster API, and a controller watches those objects and acts on them.
The pattern "CRD plus controller" is called an operator. When people say a tool
is "Kubernetes-native", they mean: it is an operator, its state lives in the
cluster's own database (etcd), and you operate it by writing Kubernetes
objects.

Argo is a family of four such tools:

- Argo Workflows: pipelines as Kubernetes objects. A workflow is a YAML
  directed graph. Every node of the graph becomes a pod. The controller starts
  pods in dependency order and records results. There is a UI.
- Argo Events: turns webhooks, schedules and messages into workflow triggers.
- Argo CD: GitOps deployment. Takes a Git repository and makes the cluster match
  it. (We use Flux, the other big GitOps tool. Both are CNCF graduated.
  Argo CD leads with its UI, Flux is lighter and purely automation-driven,
  which fits agents committing to Git better. Swappable either way.)
- Argo Rollouts: progressive delivery, canary and blue-green deploys.

Approach C would encode the factory as Argo Workflows: a workflow per task,
steps for sandbox, agent run, verification, PR. No Temporal, no external
workflow database, everything inside Kubernetes.

Why it loses for us:

| Need | Argo Workflows | Temporal |
|---|---|---|
| Wait three days for a human approval | Either keeps pods alive (wastes a node) or you split the workflow and keep state somewhere else anyway | A signal. The workflow sleeps in the database, costless |
| Retry attempt 4 with a stronger model, keep artifacts from attempt 3 | Rebuild the workflow object, move state by hand | A code branch. Update, retry and continue are API calls |
| Chatty agent loop, millions of history events | Every event is etcd traffic. etcd is a coordination database, not a log store | History is its own database, built for exactly this |
| Change workflow logic while tasks are running | Painful, versioned templates, running instances do not follow | Patching and versioning are core features |
| What the workflow is | YAML plus containers | Real code (Go for us), testable like code |

The pattern we do take from Approach C: Kubernetes-native is the right shape for
stateless platform plumbing. Flux deploys everything, a CI job runs in a pod of
its own (7.1), the sandbox is a
pod. The moment
a process needs to remember,
wait or resume across hours or days, it belongs in Temporal.

## 3. Chunk 1: cluster substrate

Three Hetzner Cloud cpx42 servers (x86, eight shared vCPU, 16 GB, 320 GB
disk, 69.49 EUR per month each, fsn1): the cheapest orderable line at the
16 GB floor. The cheaper ARM cax31 was unorderable everywhere on 2026-09-24
despite the API listing it as available, and the API availability lists
proved unreliable generally: the reliable orderability test is creating and
deleting one server of the type. Three etcd votes and three Postgres
members. Talos
Linux on all three, officially supported on Hetzner Cloud (the local base runs
1.15 since its update of 2026-12-26, and the Hetzner snapshots hold 1.14 until
that base takes the same update): the machine
config reaches each node as server user-data and the node boots straight into
Talos. Nodes boot from a project snapshot of the factory-built Talos image,
and the Kubernetes API endpoint is a reserved public IPv4 that survives node
replacement. Node-to-node traffic rides a private Hetzner network that costs
nothing. Cilium as the network layer: network policies with default deny, and
Gateway API for ingress. OpenTofu, the MPL fork of Terraform, creates the
servers with the official hetznercloud/hcloud provider. Flux deploys
everything that runs on the cluster from Git.

The servers bill hourly and can be deleted at any moment, so teardown and
the re-seed drill are the same command and the meter stops the moment it
runs. One platform limit shapes the sandbox design: cloud servers expose no
/dev/kvm, so gVisor runs on its systrap platform instead of the faster KVM
platform.

```
namespaces:
  platform        cnpg, temporal, openbao, litellm, cert-manager, signoz
  k8s-infra       the node and cluster telemetry collectors (4.2)
  forgejo         forgejo, container registry, build cache
  factory         factoryd, factory-gateway
  factory-agents  one namespace per task session and one per untrusted CI
                  job (factory-agents-ci-*), gVisor pods
  <environment>   one namespace per environment of each registered project,
                  labelled factory/project=<name> (5.1): demo-staging and
                  demo-prod for the demo app, deployed by Flux
```

Since Stage 9 the factory's own namespaces carry the project label too
(Task 76): `factory` routes to `ai-software-factory-code`,
`platform` and `forgejo` to `ai-software-factory-infra` (8). All three also
carry `factory/objects: seed`, which keeps factoryd's admission policy from
treating them as project namespaces (6.4).

The re-seed drill, run once before Phase 1 ends:

1. `tofu destroy` the three nodes.
2. `tofu apply`: new nodes, same Talos configs from Git.
3. Flux reinstalls every workload from Git.
4. Restore Postgres from the S3 backups, restore Forgejo from its repository
   dump in S3, restore OpenBao from its S3 snapshot using the unseal key
   parts from the seed bundle (3.3), and point services at the object
   storage buckets.
5. Re-create the imperative state the restore does not carry: the gateway
   database role (SQL in the infra repository's README), the Forgejo
   personal access tokens, and the imperative namespace secrets. Nothing is
   duplicated into this file.

No node holds state that Git, S3 and the seed bundle do not describe; step 5
re-creates by hand the small remainder that no store carries.

Measured on 2026-09-25: the full drill took about five hours wall-clock from
the first `tofu apply` to all Stage 2 exit tests green. The substrate rebuild
(new servers from the snapshot, bootstrap, Cilium) took about 45 minutes, the
Postgres recovery from the S3 catalog about 9 minutes, and the remainder went
to Forgejo, the repositories, Flux and the data restores. The barman plugin
refuses to restore into a non-empty WAL archive, so each rebuild reads one
generation and archives to a fresh sibling. Two committed lines carry the
policy: the recovery source (`serverName` on the Cluster's `externalClusters`)
always names the newest generation that holds a completed base backup, and the
Cluster's own archive moves to the next sibling. Before any teardown that
should preserve Postgres state, a completed base backup of the live generation
must exist in S3. A rebuild is green only after the restored repositories'
HEADs match the last pushed commits: a stale-source restore fails the gate
instead of passing silently.

The second rebuild (2026-09-26, for the worker plane) added five rules. The
node image is a project snapshot built from a Talos Image Factory schematic
that bakes in the gVisor system extension; an in-place `talosctl upgrade`
does not add extensions, so a changed schematic means a new snapshot and a
server replacement. The snapshot build downloads the factory image on the
seed machine, verifies it with `xz -t`, and streams it over ssh to a fresh
rescue system; downloading inside the rescue system corrupted the image
twice. The recipe is committed in the infra repo as `talos/build-snapshot.sh`
beside `talos/schematic.yaml`, and the snapshot carries a `schematic` label
that the OpenTofu image selector requires, so a snapshot without the
extension can never be picked. Forgejo's `SECRET_KEY` is recorded in the
seed bundle and applied as an imperative secret, because the restored
database holds values encrypted under it, Actions secrets among them (the
key once lived only in the cluster and died with it, and every CI run
broke). After any key change such values are stored again. Every push made while Forgejo is down goes to GitHub only, so right
after the Forgejo restore every repository is fast-forward pushed to Forgejo
before Flux's first sync; otherwise Flux converges to the dump's stale tree.
Forgejo push-mirrors both repositories to GitHub on every commit and every
8 hours, so a merge by the `factory-merge` bot (7) reaches the off-site copy
without a human push. The mirrors push `main` only, so GitHub, the public copy, holds no task or work branch. The mirror's
GitHub token is stored
encrypted in Forgejo's database and comes back with the database restore, as
long as it is still valid. Humans still push to both remotes.
Nodes installed from the schematic image register with the control-plane
taint, so the drill removes it after registration.

The third rebuild (2026-09-26 to 27, before the loop was closed) took about
21 minutes from the first `tofu apply` to every Stage 2 exit test green and a
task run end to end, against about five hours in the first drill. Nothing
got faster by itself: every trap the first two drills hit was pre-solved in
the recipe. The step-by-step recipe lives in the infra repository's README
and seed-bundle document; what the restores do not carry (the Forgejo
webhook secret, the fresh CI registrar token, the Actions secrets) is listed
there as re-seed items.

The fourth rebuild (2026-09-28, the start of Stage 8) had the platform whole
18 minutes after the first `tofu apply`. It turned three of the recipe's hand
steps into Flux-managed CronJobs. Each runs every 10 minutes
with `concurrencyPolicy: Forbid`, `backoffLimit: 0` and a 300-second
deadline, from a digest-pinned image. Each converges: a run with nothing to
do logs `no change`, and every run writes one log line.

- `openbao-config` writes the SSH certificate authority's role, the
  gateway's Kubernetes auth role and their policies. It logs in through its
  own Kubernetes auth role, `openbao-config`, whose policy pins every
  parameter the job writes, so the job cannot make itself admin. It creates
  a certificate authority only when OpenBao answers "no default issuer
  currently configured". The review found that the first draft created a new
  authority on any failed read, and a second authority would have locked
  every commissioned server out. The root token never enters the cluster:
  `scripts/openbao-config-bootstrap.sh` runs once from the seed machine with
  the root token on stdin and writes the job's role and policy, and a raft
  snapshot after it carries both into the next restore. Proven live: a
  restored OpenBao accepts the new cluster's ServiceAccount tokens, so a
  restore needs no root token, and an audience cleared by hand on the
  gateway's role was back 9 seconds later. The unseal needs no hand step
  (4.3).
- `push-mirrors` deletes and recreates a mirror whose `last_error` is not
  empty. The mirrors use a fine-grained GitHub token limited to the two
  repositories, contents read and write, from the secret
  `github-mirror`. While that secret is missing, the job idles with one log
  line.
- `console-oauth` regenerates the console's OAuth application only when its
  secret is missing or the secret's `client_id` differs from the
  application's, and then restarts factoryd, which reads the keys only at
  boot. Proven live: a secret deleted at 17:34:51Z was regenerated 5 seconds
  later, and a login through the new application worked.

The same rebuild found two traps. Let's Encrypt's rate limit had run out for
the Forgejo hostname (3.4). And Flux reverts a `kubectl rollout restart` of a
Deployment it owns, so the recipe deletes the pod instead. GitHub refused
every push from the seed machine from 2026-09-28 on with GH007, its e-mail
privacy block. The block was lifted on 2026-09-29 and new commits carry a
noreply address. Whether both mirrors caught up is checked at the next
step-zero gate. Since Task 79 the `push-mirrors` job recreates a mirror only
on a credential failure and logs a GH007 rejection without failing.

The fifth rebuild (2026-09-29, the start of Stage 9) had the platform whole
29 minutes after the start and passed the step-zero gate at 47 minutes, with
the task's spend equal to LiteLLM's to the last digit. The edge TLS secrets
came back from the shutdown backup before cert-manager started (3.4). It
found four traps, all in the README now: a TLS secret restored with
`kubectl apply` keeps its private key in the last-applied annotation, so the
restore uses `kubectl create`; a fresh Forgejo volume lacks
`/data/git/gitea-repositories`; the seeded SigNoz viewer password must meet
SigNoz's password rule; and factoryd crash-loops without the
`forgejo-projects` token, which the recipe did not name. During the stage
the home address changed, and both firewall layers admit the Kubernetes and
Talos APIs from the home address only. The recovery: `home_cidr` in the
tfvars and `tofu apply` for the Hetzner firewall, then a throwaway jump host
in the cluster's private network that patched the Talos rule
`api-from-home` on the three nodes without a reboot, since node-to-node
traffic from 10.0.1.0/24 passes. Git and the edge were never affected.

The Stage 9 close went wrong, and the sixth rebuild (2026-09-29, the start
of Stage 10) was the test of its recovery. At the close a `tofu apply` for
a second home-address change replaced the three nodes: `hcloud_server.node`
takes its `user_data` from the Talos configs, which the morning's recovery
had edited, and the plan's replacement lines went unread. The fresh nodes
had empty disks, so the close's backups were never taken: no base backup,
no Forgejo dump, no OpenBao snapshot. What survived was CNPG generation v8
in S3, with the morning's base backup and WAL segments every five minutes to
17:52Z, and every repository on the seed machine and on GitHub. The rebuild
recovered v8 into v9 in 2.8 minutes, replaying every WAL, and every table
of the Stage 9 exit test came back, Forgejo's issues, pull requests and
comments included, since Forgejo's database is one of the four. Forgejo's
git storage was gone while its rows stood, and Forgejo has no tool that
recreates a bare repository for an existing row. The recipe without a dump:
an empty bare repository per row inside the Forgejo container, `forgejo
doctor` for the server hooks, a push of every repository from the seed
machine before Flux starts, the refs `refs/pull/<n>/head` of the merged pull
requests restored from their merge commits' second parents (the revert pass
reads their diffs), and the push mirrors created again, since the doctor's
fix deleted the mirror rows whose remote the new repositories lacked. A
project's protected `deploy` branch cannot be pushed back, because only
`factory-projects` may push there. factoryd makes it again from `main`,
without the folder `deploy/`, and the next roll fills it, with a new
history. OpenBao, with no snapshot newer than the
seed's tokens, was initialised fresh and re-seeded. The gate passed 47
minutes after the start, with the task's spend equal to LiteLLM's to the
last digit and GitHub's `main` equal to Forgejo's for both repositories. It
found a trap and a defect. `flux bootstrap` echoes the credential it was
given when it fails, and the seed machine's git credential store held the
Forgejo admin's password, so the README now names the Flux token's source.
factoryd's project reconcile stopped at the missing `deploy` branch before
it set the new SSH host key, which the bug lane fixed (backlog 69). The
README also names the replacement trap: never apply a plan that replaces a
node.

Bootstrap breaks one circular dependency: Flux deploys everything from Git,
but the Git server, Forgejo, is itself deployed by Flux. Step zero, run once
from the seed machine: apply the bootstrap slice, CNPG plus Forgejo, by hand,
restore Forgejo's repositories from the S3 dump, then let Flux take over
everything else.

Management access: two firewall layers, both declarative and both driven
from the same tfvars values. The outer layer is the Hetzner Cloud firewall
on each server's public interface: the Kubernetes and Talos API ports accept
the home address only, ports 80 and 443 accept the world, everything else
drops, and private-network traffic passes unfiltered. The inner layer is
Talos's own nftables ingress firewall, configured as `NetworkRuleConfig`
documents in the machine configs, with the same allowlist plus the
node-to-node ports for the private network. The outer layer stays editable
from the Hetzner console even when a node is unreachable, which makes a
mistyped home address a console fix rather than a rescue boot. A self-hosted
VPN (headscale) is the named upgrade if you need roaming access later.

Operating note, standing reminder: the cluster costs about 210 EUR per month
plus storage and model spend. Cloud servers bill hourly and deletion stops
the meter, and the re-seed drill is the off-switch: teardown is
`tofu destroy`, comeback is the seed bundle plus Git plus S3. At a stopping
point, take a completed base backup of the live Postgres generation first.

### 3.1 Storage strategy

These are three alternatives for the same job. Pick one, they are not stages.

**Option 1, my pick: local disks, Postgres replicates itself, artifacts on S3.**

Background. A pod's files vanish when the pod dies or moves. A persistent
volume (PV) is the cluster's disk object: a pod claims one (a PVC, persistent
volume claim) and gets a disk that outlives the pod. A "local" PV is a disk
physically inside one node. It is fast (no network hop) but bound to that node:
if the node dies, that disk is unreachable until the node returns.

The services on this cluster whose loss of data matters are the Postgres
databases (tasks, sessions, keys, audit) and Forgejo's git repositories, which
are plain files on a local PV. Postgres is covered by CNPG's S3 backups,
Forgejo by a nightly dump of its repositories to S3, and OpenBao by its
snapshots: one backup path per data service, no cluster-wide backup tool.
Everything else is either stateless and rebuilt from Git, or blob-shaped and
already on S3-class storage. SigNoz's history is the one accepted loss: its
last 7 days sit on a local volume, and older data moves to the bucket
`signoz-cold` (4.2), but ClickHouse keeps that disk's metadata on the local
volume, so a rebuild orphans the cold objects. The bucket's lifecycle rule
expires them after 31 days.

CloudNativePG is an operator for Postgres. You write a Kubernetes object that
says "Postgres, three replicas, this much disk, backups to this S3 bucket". The
operator then runs one primary and two replicas and handles the hard parts:
failover when the primary dies, backups, upgrades.

Streaming replication is how those replicas stay current: Postgres writes every
change to its write-ahead log (WAL) before it touches the data files. Replicas
receive that log continuously and replay it. The effect: every committed write
exists on two or three nodes' local disks within moments, without any shared
storage. If a node dies, the operator promotes a replica on a surviving node.

So option 1 means: no shared storage layer at all. Each Postgres member gets a
fast local disk, durability comes from Postgres itself, disaster recovery comes
from the S3 backups. Least to operate, and the replication lives in the one
place that already understands the data.

**Option 2: Longhorn.** A distributed block storage layer. It takes the disks of
all nodes and offers every pod a network disk that is transparently replicated
to two or three nodes, with snapshots. The right tool when you run stateful
software that cannot replicate itself and needs plain disks. Costs: an extra
layer to operate, every write crosses the network to the replica nodes, and if
the application (Postgres) also replicates, you store everything twice.

**Option 3: Rook-Ceph.** Ceph is the big open source storage cluster: it serves
block volumes, a shared filesystem and S3-compatible object storage from the
same pool of disks, self-healing across node failures. Rook operates Ceph on
Kubernetes. This is the enterprise answer and the fussiest thing on exactly
three nodes: it wants headroom for its monitors and OSD daemons, and a full disk
anywhere triggers rebalancing that you get to watch nervously.

Decision (confirmed 2026-09-24): option 1, revisited only if stateful services
appear that cannot replicate themselves.

### 3.2 Image registry

Forgejo ships a container registry, S3-backed. We use it for our own images
(factoryd, gateway, sandbox image, demo app). Escape hatch: Harbor, the
enterprise registry with vulnerability scanning, is a later drop-in if needed.

**Who writes the store.** The store is this registry with Forgejo's other
packages. CI and factoryd's own pods write it through no standing account.
factoryd makes one Forgejo account for each run that writes the store, the
run's store account, and names it `run-<unix time>-<8 hex digits>`. The
account joins one team, which writes the packages of one organisation and has
no other right.

| run | team | writes the packages of |
|---|---|---|
| the jobs `images` and `project-image` (7.1) | `factory-package-push` | `sf` |
| the job `image` of a project (7.1) | `ci` | the project's organisation |
| factoryd's copy pod and its database pod, which stores the list of known vulnerabilities | `upstream-copy` | `upstream` |

factoryd writes the account's name on the run's namespace before it makes the
account. Once the namespace goes, the next poll of the CI spawner deletes the
account, and the polls come every 10 seconds. The delete is a purge, which also
removes what the account owns. So factoryd deletes only an account that has the
name and the email of a store account, is no site admin, is in one organisation
at most and owns none. Forgejo reads the account on every request, so every
login made from it stops with it.

Forgejo signs a bearer, the ticket that each push or pull shows, with a secret
in its configuration. An init container deletes that secret, so each new pod
makes another one and refuses every older bearer. Without this a restored
database could give the number of a deleted account to a new one, and an old
bearer would name the new account. A restart of the container alone keeps the
secret.

One-node trials proved this: a login stopped with its account, and a bearer
from before a new pod of Forgejo got 401. On the local base the runs got their
accounts and lost them at their end, and the signing secret changed with the
new pod. Nobody tried an old bearer there. Three limits stay.
While factoryd is down, no account is deleted until it is back. An account that
somebody else made with such a name stays, and an alert asks a human to look at
it. Two build machines at once and the Hetzner network are not proven.

### 3.3 The seed bundle

Re-seeding restores from three sources. Git holds all configuration. S3 holds
the data: database backups, artifacts, and OpenBao's encrypted snapshots. The
third source is a small offline bundle holding what Git and S3 cannot hold:

- the Hetzner API token,
- the S3 access keys,
- the Namecheap account access, the registrar of `aisoftwarefactory.world`,
- the Cloudflare account access and its DNS token for that zone,
- the model provider API keys,
- the parts of OpenBao's unseal key.

The bundle lives in an offline password manager plus a printed copy. Bootstrap
after a full wipe: Terraform creates the nodes from the seed's Hetzner token,
Flux applies every workload, OpenBao restores from its S3 snapshot with the
seed's key parts, and any credential newer than the last snapshot re-enters
OpenBao from the seed by hand. No secret the seed holds ever enters Git.

## 4. Chunk 2: platform services

| Concern | Component | Note |
|---|---|---|
| Postgres | CloudNativePG | One cluster, one database per service, S3 backups |
| Durable execution | Temporal, official Helm chart | MIT licence, chart 1.0 since April 2026 |
| Secrets and dynamic credentials | OpenBao | Fork below |
| Model routing | LiteLLM OSS proxy | Budgets, virtual keys and the key API are OSS. JWT auth is not, see 5.2. Three model tiers since Stage 9, one provider since Stage 10 (4.4) |
| Object storage | Hetzner Object Storage | Fork below |
| Observability | SigNoz | Fork history below, decided |
| Telemetry pipeline | OpenTelemetry Collector | factoryd, the gateway, the worker and project apps emit OTel to SigNoz's collector. The k8s-infra chart's collectors scrape the nodes and the cluster (4.2) |
| TLS certificates | cert-manager with Let's Encrypt | One per public endpoint, DNS-01 through Cloudflare's API, see 3.4 |

Memory limits (Task 79, 2026-09-29). The three CNPG instances, Forgejo,
cert-manager and the dind sidecar of the CI runner that stood then had no
memory limit, so a runaway could take a node. Each limit is 1.25 times the container's
measured lifetime cgroup peak, rounded up to a 512 Mi step: Forgejo 2560Mi,
the barman sidecars 512Mi, cert-manager 128Mi
each as a floor. Postgres is sized from its settings instead, 1536Mi,
because an OOM kill restarts every backend on the primary. Each container
has an explicit request. No container was killed for memory in the half
hour after the change.

### 3.4 Public DNS and TLS

The domain is `aisoftwarefactory.world`, registered at Namecheap, with DNS
hosted at Cloudflare's free tier. Every record is "DNS only": Cloudflare
answers queries and proxies nothing.

Certificates come from the DNS-01 challenge. cert-manager writes a TXT
record under `_acme-challenge` through Cloudflare's API, Let's Encrypt reads
it, and cert-manager deletes it again. The proof needs no inbound port, so
the factory gets certificates on a base that the internet cannot reach, such
as a home machine. The token is scoped to editing this one zone's DNS. It
lives in the seed bundle and reaches the cluster as a secret in
cert-manager's namespace, and a network policy limits cert-manager to DNS,
the API server, Let's Encrypt, Cloudflare's API and Cloudflare's
nameservers. One certificate per public hostname, renewed automatically.

The same token sets the three A records at a re-seed, when new nodes get new
addresses: `scripts/dns-address` in the infra repository makes the call.

The firewall rule stands: ports 80 and 443 open to the world for the Gateway
endpoints, port 80 serving only a redirect to 443,
while the Talos and Kubernetes API ports stay allowlisted to the home IP.

Let's Encrypt issues at most 5 certificates per exact set of names in 7
days. The rebuild drills used them up for `git.aisoftwarefactory.world`, and
the fourth rebuild served an interim certificate for a new name set (git
plus console) until the limit lapsed. The durable fix is built: the
shutdown backups take the edge TLS secrets, and the restore puts them back
before cert-manager starts. At the Stage 9 rebuild the console and SigNoz
certificates read Ready at once against the restored secrets. The git
secret still held the interim certificate for git plus console, which did
not match the tree's Certificate, so cert-manager ordered anew, met the
limit until 08:18Z and got its certificate at 08:37Z while the interim one
served. The next backup carries the matching certificate.

A project's public hostnames are an infra commit: a Gateway
listener and a Certificate per name on the shared edge gateway, plus the DNS
records. Registration (5.1) prints the YAML, and the controller or a human
commits it. factoryd does not patch the Gateway, because Flux owns it and
would revert the patch. The commit is also the human's OK for each project. The demo
app's names, `demo-staging` and `demo`, never got their A records, and
their listeners and certificates went with the toy projects on
2026-10-15.

### 4.1 Object storage: Hetzner Object Storage versus running S3 ourselves

Background. Object storage is the simplest storage API there is: HTTP calls
that put and get immutable blobs ("objects") in named buckets. S3 is Amazon's
name for it. The S3 API is the de facto standard: every backup tool, every
registry, every analytics tool speaks it. "S3-compatible" therefore means:
works with the entire ecosystem, swappable by changing an endpoint and
credentials. This is where session records, log archives, backups, container
images and build artifacts live.

Hetzner Object Storage is Hetzner's S3-compatible service. They run the
servers, the replication and the durability. We pay per gigabyte stored. Risks:
an outage of their storage blinds the factory's access to artifacts (the
cluster itself keeps running), and the data sits outside our boxes.

Running S3 ourselves means an S3-compatible server on our nodes. Zero external
dependency, but we become the durability layer: replication across nodes,
capacity management, backups, all ours.

Why not the obvious self-host answer, MinIO: in May 2025 MinIO removed the web
management console from its free community edition and moved it to the paid
AIStor product. Maintainers confirmed the removals are permanent
([GitHub issue #21326](https://github.com/minio/minio/issues/21326)), and 2026
coverage reports the open source repository itself was archived, with the
project pivoting to the commercial product. That is exactly the gating pattern
this project exists to avoid. If we ever move object storage onto our own
nodes, the candidates are SeaweedFS (permissively licensed, closest drop-in)
or Garage (lightweight, small-cluster focus), not MinIO.

Decision: Hetzner Object Storage. It is the reference hardware from goal.md,
and the S3 API is the escape hatch to any other provider or to SeaweedFS.

What switching later actually costs, so the promise stays honest: every tool
that reads S3 (CNPG backups, the registry, the artifact store, SigNoz retention)
only needs a new endpoint and credentials. The API is the standard. The data
itself does not move by itself: a switch includes one bucket-sync copy of what
we choose to keep, and we stick to the core S3 operations (put, get, list,
delete) plus basic lifecycle rules, because providers differ in the fringes of
the API, not the centre.

### 4.2 Observability: the Grafana stack versus the unified challengers

Background. We need four observability signals: metrics (numbers over time:
CPU, request rates, cost per task), logs (text events), traces (one request's
path through services), and dashboards plus alerting on top.

The Grafana stack ("LGTM": Loki for logs, Grafana for dashboards, Tempo for
traces, Mimir or Prometheus for metrics) is the composed default: four
independent components, each best-of-breed, glued by open standards. Every
integration on earth supports it. Its cost is operational: four systems to run,
and the consensus in 2026 comparisons is that it has the steepest learning
curve of the options.

What you heard about is the unified wave: products that store all signals in
one database and give you one UI.

- SigNoz: the one you had heard of, and the most adopted challenger,
  positioned as the open source Datadog. One ClickHouse database for traces,
  logs and metrics, OpenTelemetry-native, alerting built in. AGPL licence,
  which costs us nothing as a self-hosted internal deployment: AGPL only bites
  distributors of modified versions.
- OpenObserve: single Rust binary, all three signals, SQL queries, S3-native
  storage, focused on low cost. The lighter challenger.
- VictoriaMetrics: often named in the same breath, but it replaces only the
  metrics database (a Prometheus successor), not the whole stack.

Decision (confirmed 2026-09-24): SigNoz. One database, one UI, one alert
engine, and OpenTelemetry as the native ingest. The k8s-infra chart ships an
OTel collector that scrapes Kubernetes and application metrics and forwards
them, so exporters keep working. Retention beyond local disk goes to S3 via
ClickHouse tiered storage.

The accepted trade: Grafana is the name an enterprise reviewer recognises
without explanation, SigNoz is not. We take the simpler operation on small
nodes over that recognition, and the OTel ingest format keeps the exit open:
moving to the Grafana stack later re-points collectors, it does not re-instrument
services. SigNoz alert webhooks feed the signals intake exactly as Prometheus
alerts would have.

As built in Stage 8 (Task 69):

- **Node and cluster telemetry.** The k8s-infra chart 0.17.1 runs in its own
  namespace `k8s-infra`, labelled privileged, because its node agent reads
  host paths, which Talos's default `baseline` profile forbids, and a
  privileged `platform` would loosen ClickHouse and OpenBao with it. The
  node agent, a DaemonSet, collects host metrics, kubelet stats and pod
  logs. It mounts `/var/log` and the container log directory but not the
  host root, since kubelet stats already report node network and disk, and
  its ClusterRole reads pods, nodes, volumes and jobs plus `nodes/stats`
  and `nodes/pods`, nothing more. It has no OTLP receiver. Since 2026-11-23
  its one host port, 5170, takes the node's kernel log (below), and its
  network policy admits only the node's own host on that port, so a
  sandbox cannot inject into it. A cluster collector adds the cluster
  metrics and the Kubernetes events. Proven live: CPU and memory of all
  three nodes, a factoryd log line searchable, and no 403 in the agents'
  logs over 30 minutes.
- **What stays out.** Logs of the `factory-agents-*` namespaces never
  reach SigNoz: a probe wrote 30 marker lines in such a namespace and 0
  arrived, while the same probe in `platform` delivered 30 of 30. Their
  Kubernetes events still arrive, and those carry pod and image names, no
  output. The CI job pods run in such namespaces, and
SigNoz's own pods are excluded too.
- **The failure alert.** Rule "Job failed" fires on a Job's failure event,
  `BackoffLimitExceeded` or `DeadlineExceeded`, within the last 15 minutes,
  grouped by namespace and Job, and clears by itself. The
  first design watched the metric `k8s.job.failed_pods`, but a CronJob keeps
  its last failed Job, so that alert would never clear after one failure.
  Live: a failing Job fired the rule 3 minutes 18 seconds after the failure,
  and it cleared 15 minutes later while the failed Job still existed. Its
  first live catch was the `push-mirrors` job failing at its deadline every
  10 minutes for a missing secret, which led to the job's idle state (3).
  SigNoz refuses a rule that routes by channel without a channel, so the
  rule routes by notification policy. The cost, named: the events receiver
  skips events older than its own start, so a Job that fails while the
  cluster collector restarts raises no alert.
- **Objects as code.** The CronJob `signoz-objects` applies the dashboards,
  the alert rules and the retention settings every 10 minutes and logs `no
  change` when SigNoz already matches the files. The files hold each object
  exactly as SigNoz's GET returns it, with every Go zero value spelled out,
  or every run would log an update. A project's own alert rules are project
  code: a ConfigMap in its deploy directory labelled
  `factory/signoz-rules`, which the same job applies. Built in Task 70 and
  proven by the Stage 8 exit test.
- **Tiered retention.** Traces and metrics are deleted at 720 hours and move
  to the S3 volume at 168 hours. Logs keep 30 days and move at 7. ClickHouse
  reads the Hetzner key pair through `include_from` with
  `hide_in_preprocessed`, so the keys never appear in its preprocessed
  config (0 occurrences, checked live), and the chart's plain-text cold
  storage option is not used. A move factor of 0.1 sends the oldest parts to
  S3 once the local volume is 90 % full. Live: 1000 rows moved to
  `signoz-cold` and read back.
- **Requests.** Set from 8 minutes of kubelet stats on an idle cluster,
  since the cluster runs no metrics-server: ClickHouse requests 250m and
  1 GiB with limits of 2 CPU and 3 GiB, and ZooKeeper's heap drops to
  256 MB. The whole telemetry stack requests about 10 % of the three nodes'
  CPU and 13 % of their memory.

Added in Stage 9 (Task 76):

- **Rules on the factory itself.** The code repository's `k8s/alerts`
  holds the rules for factoryd and the gateway: a 5xx rate above 5 % per
  service, counting only the 5xx a service answers of its own, three restarts in 10 minutes, a roll not live 10 minutes after
  its merge, and a CI queue p95 above 5 minutes. The infra repository holds
  the platform's: ClickHouse disk above 80 %, a CNPG instance not ready for
  5 minutes, Forgejo 5xx above 5 %, and "Job failed" per namespace. Each set
  is a `factory/signoz-rules` ConfigMap in the namespace it watches, so the
  `signoz-objects` job applies it like a project's, and an alert routes by
  the namespace label (8). Forgejo runs in `forgejo`, not `platform`, so
  that namespace holds its own ConfigMap. The gateway passes a model or
  tool provider's 5xx through and marks its server span
  `upstream.failed`, so a provider's failures have their own warning rule,
  labelled `provider`, which files a card and fails no roll. factoryd's own
  alerts on a cause that no release brings carry the label `no_change` and
  fail no roll either: no room for CI pods, a runner that factoryd did not
  register, a build input that the store cannot copy, and a project that was
  not removed.
- **Two defects made rules match nothing**, both found in review against
  live SigNoz: SigNoz resolves an unqualified `k8s.namespace.name` to the
  resource, while Kubernetes events carry the namespace as an attribute,
  and factoryd and the gateway exported no namespace until
  `OTEL_RESOURCE_ATTRIBUTES` set it on both Deployments. A histogram is
  stored as a `.bucket` series, so a rule or panel that names the bare
  metric shows nothing; at the Stage 10 rebuild every histogram panel of
  the pipeline dashboard named the bare metric, and all of them query the
  `.bucket` series since (backlog 57).
- **Live.** Two plantings of three factoryd pod deletions each fired the
  restarts rule, at 14:20Z and 16:02Z on 2026-09-29. The roll rule fired falsely once, three minutes
  after a roll was live, while factoryd's pod was being deleted (backlog 67).
  Since the bug lane's fix (#234) both roll rules need a full 10-minute
  window of points (`requireMinPoints`), and no false roll alert fired
  across the next six rolls.

Added with cluster facts (2026-11-23):

- **The nodes' kernel log.** A `KmsgLogConfig` document in
  `talos/patches.yaml` makes each Talos node send its kernel log as JSON
  lines over TCP to `127.0.0.1:5170`. The k8s-infra agent on that node
  listens there with a `tcplog/kmsg` receiver. The agent's `hostPort` is
  served on the loopback by Cilium's kube-proxy replacement. The receiver
  takes the record's time from `talos-time`, moves `msg` to the body and
  sets `service.name` to `talos-kmsg`, and the logs pipeline adds the
  node's name. Talos's own lines are in the kernel log, so one stream
  holds the kernel's OOM kills (`oom-kill:`) and the memory guard's kills
  ("Sending SIGKILL to cgroup"). The memory guard is Talos's userspace OOM
  controller. Before this, those lines existed only in each node's ring
  buffer, which holds 4 to 9 days. Talos retries a line every second until
  the agent takes it and keeps its place in the buffer, so a boot before
  the agent runs loses nothing. The logs keep 30 days, as all logs do.
  factoryd reads the stream with narrow queries (6.7), because ClickHouse
  runs near its query memory cap and refuses wide ones.

### 4.3 Secrets: OpenBao versus Vault

OpenBao is the Linux Foundation fork of HashiCorp Vault, started when Vault
changed its licence to BSL. Same API, MPL licence, community-governed. Vault
itself remains the more battle-tested product with the bigger ecosystem.

Decision (confirmed 2026-09-24): OpenBao, because licence risk on the secrets backbone is the one
place this project should not carry it. The API being identical means the swap
to Vault is a configuration change if OpenBao ever disappoints.

OpenBao seals itself at every start, and it opens again with no human and
with no outside KMS. Its unseal key is split into one part per node, and
two of the three parts open it. Each part lies on its node's disk, never in
a Secret, a machine configuration or git. DaemonSet `unseal` sends its
node's part whenever OpenBao is sealed. The seed bundle keeps all parts for
a rebuild. One stolen disk opens nothing, and the raft snapshot in the
bucket holds no part. Proven live on 2026-12-28: after a delete of
`openbao-0` the nodes opened it in 5 seconds. OpenBao's configuration
converges from the `openbao-config` CronJob, which a bootstrap with the
root token enables (3). The CronJob's identity may write only the paths
the bootstrap pinned, and only the root token enables a mount, so a new
engine, policy or role in its script needs the bootstrap once more, then
the seed, before the factoryd that reads it rolls. Stage 12 was the first
such change (Task 109): a kv-v2 mount `factory` holding the Forgejo
admin's login, which the seed writes from the seed bundle and the raft
snapshot carries across a rebuild, a policy that reads only that path,
and a role `factoryd` bound to factoryd's service account, so factoryd
registers projects without a human typing the password (5.1). OpenBao now
holds the SSH CA, the gateway's role and that one credential.

OpenBao also signs the images of main's CI (7.1). The key `factory-images` of
its transit engine is not exportable: OpenBao gives out signatures and the
public half, never the key. OpenBao writes a line for every request and every
answer to the log of its pod, also for a request that it refuses. Tokens,
inputs and signatures stand there as HMACs, so a line holds no secret.

A second key of the same kind, `project-images`, signs the projects' sandbox
images (7.1), so no signature of one kind passes for the other. The signature
names the image. factoryd pins no project image and starts no pod on one
whose signature does not verify under its own name.

### 4.4 Model and tool providers

The seed bundle holds keys for DeepSeek, Alibaba (Qwen via DashScope), z.ai
(GLM), Replicate, Firecrawl and fal.ai. These split into two groups at the
gateway.

Chat models reach LiteLLM as upstreams. The first alias table named three
providers and four role aliases. Anthropic and OpenAI stayed out at the start, deliberately:
the factory should run on the providers its owner actually uses daily. OpenAI
came in on 2026-10-29 for the premium class below.

Since 2026-10-20 LiteLLM holds two model classes, `small` and `big`, one
alias each. `big` is the z.ai model `glm-5.4` (since 2026-11-29; `glm-5.3`
before it) and `small` is `glm-5.3-flash`,
and behind each stands its Alibaba twin, `qwen3.8-max` and `qwen3.8-flash`,
for the plan's quota limit. The twins are paid per token, so a class's spend
is modelled while the z.ai model answers and real while the twin does.
Sebastian removed every fallback on the morning of 2026-11-01 and gave these
two classes their twins back the same day. Premium falls back to `big`
since 2026-11-03 (below). `small`
is the start rung and serves the coder and
the cheap calls. `big` serves the stronger rung, the review, the supervisor,
the audit, the check-in and the operator, so the stronger-model retry and
the review stay a real step up from `small`. A call's purpose sits on its
audit row and in its ledger ref, not in its alias. A z.ai model that fails
or refuses after its retries hands the call to its twin, and the audit
row's deployment names which answered, so a weaker model never serves
without a trace.

Since 2026-10-29 a third class, `premium`, is OpenAI's Sol line at
`reasoning_effort: max` (`gpt-6.2-sol` since 2026-11-29; `gpt-6.1-sol`
before it, at the same rates). Every premium call goes through OpenAI's
Responses API (`openai/responses/`), since the chat completions API refuses
`max` for this line and takes `low` to `xhigh` only. LiteLLM merges no price
entry for that route, so the release pins Sol's per-token rates in
`model_info` for the price book, and LiteLLM bills from its own entry. The GLM plan is a flat fee, so its
spend in the ledger is modelled. Premium is paid per token, so its spend is
real money, and `budget.premium_month_eur` caps it apart (5.4). One step
runs on it: a member's own chat turn, through `chat.model` (Sebastian,
2026-11-03). A turn an MCP client asks for on a chat token runs on
`chat.mcp_model` and a turn the chat starts itself, a wake or a fund's
resume, on `chat.wake_model`, both `big`. The planner's steps, through the
planner class's `session_model`, and the coder review, through
`review_model`, run on `big`, each a key away from premium. The planner's
repository map step runs on `small` (5.1). The check-in
names `checkin_model: big`, since without it the check-in would read the
review's alias. No premium call stops (Sebastian, 2026-11-03). A call OpenAI
fails, its credits spent or the API down, is retried twice and then answered
by `big`, and the audit row names the deployment that answered. A call the
premium cap cannot fit runs on `big` (5.4), and the audit row's reason says
so. Either way SigNoz's alert Premium served by another model files a card
for a person on the infrastructure repository. The class is a development
stopgap: to remove it, delete the cap, point `chat.model` back at `big` and
delete the alias, its fallback, the alert and the `litellm-openai` secret. The key is `OPENAI_API_TOKEN` in
`.env.tools`. Without one the secret holds an empty key and every premium call
fails.

At Stage 9 the ranking of the three tiers came from a fixed coding and review sample, 117 calls for 0.25
USD. All 13 candidates passed all 9 samples, so the samples could not rank
quality: membership is a judgement, and the weights shift only when the
analytics (8) give a reason. Groq's models ranked fastest, but Groq refuses
the `reasoning_content` field that opencode sends back from the second turn
on, so one live session saw 24 rejections and Groq answered 4 of 59 calls
against 40 % of the weight. It left both lower tiers, its key stays seeded,
and the measurement's samples must include a multi-turn exchange. The
gateway's audit row records the deployment that answered, from LiteLLM's
`x-litellm-model-name` header. The price book prices an alias at the
dearest deployment of that alias, so a hold covers whichever answers, and a
deployment with a price field the book does not know makes its alias
unpriced, which the gateway refuses. A provider switch is one infra file.

At Stage 10 (Task 91) one provider, Alibaba, served all
three tiers, one deployment each: tier-high `dashscope/qwen3.8-max`,
tier-mid `qwen3.7-plus`, tier-low `qwen3.8-flash`, with thinking off.
Sebastian wanted one account to top up. With one deployment per tier a
cooldown would have locked the whole tier, so the router retried twice
with backoff and ran no cooldown. The measurement gave 9 of 9 on each
tier (p50 4.2, 5.2 and 4.3 s). DeepSeek, z.ai and Groq left the release,
and their key secrets left the cluster. Until the switch at 00:56Z on
2026-09-30, the Stage 10 run spent on all three providers. LiteLLM also
holds a proxy-wide budget a month (`litellm_settings.max_budget`, 1,875 USD
on 2026-11-20, reset on the 1st at 00:00 UTC), at least 1.25 times
`budget.month_eur` and the backstop behind the factory's month cap (5.4).
It counts the month's whole spend, so a human's reset of the month's count
does not move it: it is the absolute monthly limit, which the status panel
shows beside the caps. Its refusal names no entity, and the gateway reads it
as the month cap.

Since 2026-10-20 the router retries a failed call twice with backoff on the
same deployment. Since 2026-11-01 a fallback list stands behind `big` and
`small` alone, pointing at the class's Alibaba twin: a z.ai deployment with
no answer left hands the call to the twin, and a model that failed three
calls within a minute rests a minute in cooldown while the twin serves its
class. `premium` has one deployment and nothing behind it, so a call OpenAI
fails fails.

One model does not go through LiteLLM: the label model, alias `label`, which
is Jev, TypeSafe AI's model. It is the one exception to the rule that only
LiteLLM names a model. Jev answers a yes or no or a choice about a state, each
with a calibrated probability, and writes no text and no tool call. So it is
no chat model, and LiteLLM's map cannot serve it. The gateway calls it through
one client (`internal/gateway/label.go`), pinned to the release whose bounds
were measured. factoryd reaches it through the gateway's tool door on a card's
account. The call is booked at 0.042 USD per million input tokens, and the
output is free. The policy names the alias in `labels` for the steps whose
answer is a label alone: the sizing, the answer screener and the thin-issue
check. Each has a bound of 0.7. A label that skips a safeguard stands only at
0.9: a `small` size, which skips the planner, and the screener's yes, which
lets an outsider's answer reach the agent without a human. A label below its
bound, or a failed call, sends the same question to the class's chat model, so
a doubtful label never stands alone. The exception has a reason. A label
step's answer is a closed choice that code acts on, and Jev gives it in a
fifth of a second for a hundredth of a cent, with a probability the policy can
bound. A chat model takes seconds and writes reasons that nobody reads at
those steps. A new Jev release is a code change, made after the use-case test
runs again on it.

Replicate, Firecrawl and fal.ai are not chat models for our loop: they are paid
capabilities. They enter as connectors on the capability gateway with per-task
request and euro caps, the exact spend-limited SaaS case from the baseline
conversation.

## 5. Chunk 3: the control plane

One Go module, two binaries.

### 5.1 The two services

`factory-gateway` is the enforcement point. Every call an agent makes, to a
model or to a tool, passes through it:

```
agent pod, holds only a projected ServiceAccount JWT
   |
   v
factory-gateway
   1. verify the JWT against the cluster's OIDC issuer
   2. map service account task-<id> to the task row in Postgres
   3. check capability, budget and approval state
   4a. model call: forward to LiteLLM under a per-task virtual key
       the gateway minted itself. No key material enters the sandbox
   4b. tool call: proxy to the MCP server, or mint a short credential
       from OpenBao for the narrow case where the agent must connect
       itself
   5. audit every decision to OTel and Postgres
```

`factoryd` is everything else:

- intake: webhooks from Forgejo, an authenticated API, SigNoz alerts and
  escalation events
- the task registry: priority, required capabilities, risk class, cost ledger
- the project registry: every project's settings from its file in the
  infra repository (5.3), registration, and the reconcile of every
  project's Forgejo and cluster objects
- the roller, which opens a roll task for every green `main` commit of the
  code repository that changes an image (7)
- the Temporal worker running the task lifecycle workflows, and the heal
  pass that keeps rows, workflows and Forgejo in step
- the CI spawner, which makes a pod for every CI job (7.1)
- the API and the UI (server-rendered Go, htmx; a SPA is the fork if the
  console outgrows it)
- human login via Forgejo OAuth2. Keycloak later if an enterprise SSO story
  needs it, not before.

Built in Stage 6: intake, the issue record, the workflow and the heal pass.
Built in Stage 7: capability policy (5.3), the cost ledger with hard caps
(5.4), commissioning (5.5), the console (5.6), and the gates, the model review
and the bot merge (7). Built in Stage 8: projects and their registration,
the two resource kinds (5.5), telemetry from all three binaries (below), the
gate supervisor (6.6) and the alerts table (8). Built in Stage 8 on branches
and rolled 2026-09-28: the intake lanes and the `auto` outcome (Task
66), every factoryd model call through the gateway (Task 71), and SigNoz
alerts into intake (Task 70). The Stage 8 exit test passed on 2026-09-28:
a planted regression in the demo app fired the 5xx alert, the alert filed
issue #5, the agent's fix merged on `auto` 9 minutes 47 seconds after the
issue, and prod ran the fix 31 minutes 23 seconds after the alert.
Built in Stage 9: configuration as files (5.3), the factory as a normal
project (below), the workflow as stages with the review loop, the screening
stage and the roll task (7), the `analyzer` class with its report sessions
and the improvement presort (below, 6.3), alerts on the factory itself and
the task analytics (8), and model tiers (4.4). The Stage 9 exit test passed
on 2026-09-29 with two deviations (backlog 66): the factory's
agents fixed five of the factory's own open defects, each merged by
`factory-merge` after the card and rolled by a roll task.
Built in Stage 10: one model provider and the month cap (4.4, 5.4), the
security audit stage and the rule that a review
without a verdict is a finding (7), message-in through the harness's serve
mode with the loop nudge as its first user (6.2, 6.6), the hardened
harness configuration and the sanitiser (6.4, 7), hidden tools, stricter
wins and protected files (5.3, 7), credentials kept out of workflow
history (below), and from the bug lane the checks re-run (7), project
egress hosts and the hourly reconcile (below). The Stage 10 exit test
passed on 2026-09-30 with two named fallbacks: a review without a verdict
was not produced live by a plant and rests on tests plus the same rule
live on the audit stage, and the trip after a nudge happened live through
`no_write`, not `same_call`.
Built in Stage 11: processes composed from blocks,
the lanes and the planner (below, 5.3, 7), dependencies between cards and
the merge queue (7), templates and the seed commit for a new project
(below), the console's lane board, plan card and new-project button (5.6),
and migration and change-id names that parallel branches cannot share (7).
The Stage 11 exit test passed on 2026-09-30: a spec card on
the empty project `linkshort` became a plan of ten cards, four sessions ran
at once, fifteen pull requests merged through the queue one at a time, and
the app ran on staging with its nine acceptance tests green. It took 17
refiled, split or fix cards from the human, since 12 of 28
tasks failed, 11 at the wall-clock cap.
Built in Stage 12's first bugfix round (Tasks 107 to
122): agent time and check-ins per class, process and project (below,
5.3), the supervisor's message into the running session and the one stuck
rule (6.6), finished work kept at every cap and one cap card (below), the
per-project cache volume, gcc in the sandbox image and evictions recorded
(6.4), the failing job's log lines in the checks finding and a template
that works out of the box with its `check` (7, below), registration
without a human password (below), the sanitiser for outsiders' text only
(7), the gateway's 499 for a caller's cancel (5.3) and the board's 3-second
refresh (5.6). A tool for the agent to run CI on its pushed work,
`run_checks`, was designed and not built: the sandbox runs the same
`bash check` CI runs. The round's exit test passed clean on 2026-10-01
(Task 121): the Stage 11 spec on the fresh project `linkshort2` became
seven planned cards, merged in 1 h 43 min from the button and serving on
staging at 1 h 52 min, with 12 sessions, 0 refiles, 0 failed tasks, 0 cap
cards and 12 human clicks, the button, the project's merge, the spec card,
the plan's accept and start, and seven merge approvals, on the cheap tier
throughout for 1.69 EUR.

**Intake.** Two doors, one record. Forgejo posts webhooks to
`/webhooks/forgejo`. factoryd checks the HMAC-SHA256 signature in
`X-Forgejo-Signature` against the shared secret before it parses a byte of
the body, answers 401 on a mismatch, and claims the delivery id so a
redelivery is a no-op. Bot-authored issues are ignored. Priority is the
higher of the `priority/p0..p3` and `severity/critical..low` labels. The
second door is `POST /tasks` with a bearer token, for callers that are not
Forgejo: it clamps the budget, files the issue itself (the body says it was
filed by factoryd intake), then stores the row. Either way every task is an
issue, so the discussion, the state and the audit trail share one record.

Every bug gets fixed, whether it comes from telemetry or from any account. Bug reporting is how a user without write access steers the
software. Every factory-managed repository carries two issue templates,
`bug` and `improvement`, each of which applies its label on creation. The
lanes, built in Task 66 and rolled 2026-09-28:

- `human` wins: a human-lane task.
- `agent` or `bug` starts an agent task at once, whoever filed it. So does
  every issue an alert files (8).
- `improvement` alone becomes a task row in state `suggested`, with no base
  commit, no gate and no workflow. It starts only when a writer labels it
  `agent` or `bug`. Since Stage 9 the row opens a presort (Task
  74): an `analyzer` task in report mode (6.3) writes up how the change may
  work as a comment on the issue, and once a writer starts the suggestion,
  the coder's first session gets that write-up as a finding. Proven live on
  issue #178.
- On a project with `agents: none`, the infra repository's, every issue goes
  to the human lane.
- An issue with none of these labels counts as a bug, and the
  reproduce-first flow (7) sorts out what is not one.

Forgejo 15 keeps any label an account posts through the web form, a
smuggled `agent` on the improvement form included, while its API drops a
non-writer's labels. So intake takes `agent`, `human`, `priority/*` and
`severity/*` off an outside account's new issue, and only a writer's label
event starts a suggestion. Each task stores its author and whether the
author could write when the issue arrived. That standing goes into the
brief and the model review (7). The bounds on abuse are the admin-created
Forgejo accounts and the policy's day cap. Since Stage 9 a
screening stage reads an outside account's bug report before the coder
starts (7).

**Tracks replace the lanes** (roadmap 225, 2026-10-29). Stage 11 made
the lanes above configuration (Tasks 94, 97): each
process listed `backlog`, `ready` and optionally `plan`, and a person moved
a card from the backlog into a starting lane. Sebastian's decision of
2026-10-14 collapsed them. Whoever files a card sets its track, `direct`
or `plan`, at the filing, and a queue holds only work that waits for
capacity. The process file names its tracks (5.3): `direct` with its
class, and optionally `plan` with the planner's class and the plan's
bounds. The task row carries `track`, and the schema refuses an agent card
without one (migration `20261103100000_task_track`, which dropped `lane`
and closed the backlog rows). The intake rule is fixed in code for every
process. `human` wins, then `agent` or `bug` asks for direct, and `plan`
asks for plan where the process has a plan track. `backlog` or
`improvement` files no card: the issue holds an interest until a writer's
`agent` or `plan` label commits it. An issue with none of these labels is a
direct card, so a bug from anyone still starts. Tasks filed
through the API, by alerts, by routines and by the roller are direct cards.
`moved_by`, the move buttons and the presort write-up went with the
backlog.

A running direct card can turn plan-track between two of its sessions
(roadmap 336). The sizing step sends the switch through `switchToPlan`
before the card's first session. The signal `to_plan` (`SignalToPlan`,
change id `direct-to-plan`) is taken once the card is running, after a
person's wait. Only a person's Replan sends it (5.7). The cut, like the
sizing, calls `switchToPlan` in place. A `to_plan` that waits when the
sizing or the cut switches the card joins that switch.
`BecomePlan` then moves the row to the plan track first, so a refusal
writes nothing and a retry completes the rest: the `to_plan` step, the
session counters at zero and the issue label `plan` in place of `agent`.
The planner reads the card's text and, last among its findings, a
work-so-far block: the branch head, the caller's text and the reason.
Comments written before the switch are recorded as written before the card
went to the planner. A refusal names the card's state and the fitting
action, and the card runs on as it was. A plan's open groups are the plans
with a merged child that is not reverted and no `plan_closed` event. A plan
without criteria closes when its cards are done or closed (a migration
closed the legacy ones). The console refuses a dependency across groups; a card of
no plan is a group of one. The machine edges (a delegated card, the tool
park) cross groups by design.

**The planner and the plan card** (Task 101). A card in
lane `plan` starts a task of class `planner`, whose session mode is `plan`.
Since 2026-11-28 the planner runs as steps inside one activity, each a
session of its own that reads the repository, writes no code and files
its part through a gateway tool of its own. A map step on `small` maps the
repository once per head and files the map through `file_map`. A first
plan then runs the spec step (`file_spec`), the criteria step
(`file_criteria`) where the project's plan shape has an integration card,
and the cards step (`file_cards`), each on the stronger rung. A stage
turn runs the map, the criteria step and the cards step. A human's
comment, an answer or a cut runs the map and the replan step
(`file_replan`), and an off-main replan runs the revert step
(`file_revert`) before them. Every step but the revert works on a draft
that factoryd keeps in `plan_drafts` and `plan_draft_items`. Each tool
call stores one item: `put_spec` the spec with its summary and
`order_why`, `put_stage` one stage, `put_criterion` one criterion,
`put_card` one card's row, `write_brief` and `edit_brief` one card's
brief. Each put answers with the findings of the checks that read that
item alone. `plan_list` and `plan_read` read the draft, and `plan_drop`
takes one item out with a one-line reason. The steps that write criteria,
the criteria step and the replan, find the spec's summary whole in their
brief, as the contract their expected values follow. `file_spec`,
`file_criteria`, `file_cards` and `file_replan` hand the draft in, and
a passed hand-in ends the session at once, so a session cut short loses
only the call in flight. The last hand-in stores the revision. A stage
holds `min_cards` to `max_cards` cards, each with a key, a role
(`foundation`, `feature`, `integration`), a title, a why line, a
summary, a brief, guidance directories, dependencies, acceptance items
and the rung it starts on, `cheap` for small or `frontier` for big. A
plan may also carry up to five questions with 2 to 5 choices each, which
the human answers before its cards file (5.7).
`ValidatePlan` refuses a plan that breaks the shape, and the findings go
back to the planner. factoryd, not the model, adds the edges that put the
foundation first and the integration last. Each valid answer is a row in
`plan_revisions`. Since 2026-11-02 a plan carries a short name beside its
number. When its first revision files, factoryd asks the small model for
one from the issue title, the spec's outcome and the summary. Code keeps
the name to 3 to 24 characters on one line, unique among the project's
open plans regardless of case. It asks again for a shorter or untaken
name, three asks at most. When no answer holds, the plan stays unnamed and
shows its title, and the next start names it again, so a model error never
fails the filing. The plan keeps
its first name through later revisions. At each start factoryd names the
open plans that filed without one, from their newest revision. The
console shows the name beside the number (C40). Since roadmap 225 no
person accepts a plan. A revision
that asks no question files its cards in the same step: one task row and
one bot issue per card in topological order, queued on the direct track at
main's head, with the Forgejo dependencies and rows in `task_deps`,
idempotent by a marker in the body, and the plan card ends done. A
revision with open questions waits in Needs you, recorded as an approval
request of kind `plan`. The answer that leaves no question open files
the cards when every answer keeps the revision as filed, and any other
answer sends the planner back. A writer's comment sends the plan back to the planner too,
and closing the issue ends the card. A child's brief carries the spec and
the plan's summary, and its session runs the step `coding-card`, whose
paragraph asks for tests of the acceptance items (5.9). Each child starts under the work bound and waits in the
queue, holding no work slot, until the cards it depends on are merged.
Before roadmap 225 an approver's "Accept plan" filed the children in the
backlog and "Start plan" moved them to ready. Live, the planner answered 9 cards in 58
seconds, took one change request and answered 10, and the acceptance filed
them with 25 dependency rows. It sized the foundation, a Go API plus a Vite
scaffold, `medium`, and the card failed at the wall-clock cap: the size
rule had no ceiling the planner could measure. The planner sizes a card
by the direct track's line bound, which the facts line of its brief
states: "The direct track's line bound: at most N changed lines, added
plus deleted, tests included." The bound is 600 lines by default
(`tracks.direct.line_bound`). Only the merge gate measures a change's
size, once, on the final diff. Each acceptance item cites by id the
criteria it serves, and the card carries those criteria in full. A
criterion carries the fields of its kind, stated at the feature's
surface. The card writes the tests of the test criteria it carries: it
cites the criterion and lists a directory that holds its suite. The
card's issue says so in a sentence, such as "This card writes its test
TestBoardsCRUD in ./internal/server, and the criteria gate runs it on the
card's head before the merge." The prover writes the hidden tests of the plan's extra promises
and the tests that write the artifacts of its judgement and human
criteria (7, criteria gate). The foundation's brief names the contracts every card builds on
(how a handler gets the logged-in user, the store's interface, the server
constructor tests import), and no card asks for a check `bash check` does
not run. Each planner session has the plan track's own time,
`tracks.plan.session_time`, 4 hours, and a scheduled check-in at every
`check_in` of it. On the
round's exit test the planner answered seven cards in about a minute, the
human accepted the first revision, and the foundation finished in one
session of 19 minutes.

**A plan runs in stages** (roadmap 336). A plan holds its work in
stages, blocks of work in build order (`Plan.Stages`). The planner
stores every stage with `put_stage`, its title, its summary and the
stages it builds on, and a plan of more than one stage gives `order_why`,
why the first goes first. Each stage has its own cards, its own
integration card and its own gate. The criteria belong to the plan.
`Plan.Stage` and each card's and criterion's `stage` are factoryd's
stamps: the stage a revision cuts. The bounds hold per stage: the first
stage files `min_cards` to `max_cards` cards, a later stage 1 to
`max_cards`, and a stage adds or replaces at most `max_criteria`
criteria. The spec process sets 20 cards and 20 criteria, and a plan has
no bound on its stages. A later stage holds at most one foundation card,
a stage exactly one integration card, and no dependency crosses a stage.
Every criterion a stage brings in is cited by a card of the stage, each
test criterion is carried by a card of the stage, and each feature card
of the stage cites one. factoryd writes the
integration card's acceptance items, one per criterion the stage brings
in.

The board shows the whole plan: the real cards of the running stage, and
one coarse stage card for each stage ahead, with its summary and `not
planned yet` and no invented detail. `planCloseCheck`, in the criteria
pass, is the one place that finds a stage finished: once every criterion
is met or waived on the stage's integration card and every card is
final, it starts the next stage's turn (`nextStage`, a `stage_started`
row, the plan card back to `queued`), or closes the plan when no stage
is ahead. The pass runs every minute and at once when a plan's card
ends, and a gate it finds due starts the gate's pass at once. From the
end of the stage's last card until the factory's next step, the plan is
in the state `StageEnd`: `judging` while the stage's criteria gate is
due or runs, `settled` once every criterion is met or waived. A replan
that a human or the project agent asks for, by any door, and
`restart_plan` are refused there, and the refusal names the state and
what the factory does next. The plan read and the board's stage show the
state. A stage's turn runs the criteria step, which adds criteria,
replaces one under a new id that names the old one in `replaces`, or
retires one, and then the cards step, on the code as it is then. A
criterion a merged card cites can still be replaced: the merged card's
citation then reads as the criterion that replaced it
(`plans.Plan.Current`). A stage's gate runs every current criterion of
the plan, an earlier stage's too. A human's met verdict on a human
criterion carries to the next stage, unless a card of that stage cites
the criterion. A plan of more than one stage asks "Confirm stage i of n
of plan “X”, with N cards and M promises?". Until the plan closes its
group stays open, and so production stays held. A human's close of the
plan card ends it `closed`, and no later stage starts.

**A stage's branch.** The cards of a plan's stage build on a branch of
their own, `stage-<plan>-r<revision>`, and reach main in one merge.
factoryd makes the branch from main when the stage's first card starts,
never while main is red. A stage whose only card is the integration card
gets no branch. In a project that factoryd registered, the branch is
protected and only `factory-merge` pushes to it. In a seed project,
factoryd administers no branch, so the gates of the stage's merge read
whole a branch that holds a commit no card merged. `tasks.base` names
the branch a card starts from and merges into, `main` for every card
outside a stage. `tasks.integration` marks the integration card, and the
table `stage_branches` holds one row per branch.

A card of the stage starts at the branch's head and merges into the
branch. The checks, the policy gate, the review and the audit run on it
as on any card. Its merge asks no human, whatever the project's merge
rule and its class, since the stage's merge asks once for all of them.
One kind of file asks at the card, because the stage's later cards run
with it before main has it: `AGENTS.md`, `CLAUDE.md` and `CONTEXT.md` in
any directory, and `opencode.json`, `opencode.jsonc`, `.opencode/` and
`check` at the root. A merged stage card keeps the status `merged`, and
the board says that it waits for its stage's merge into main. A card of
the same stage starts once the card it depends on is in the branch. A
card outside the stage waits until the stage is on main. When a card of
the stage needs work that reached main after the branch, the factory
merges main into the branch first. At a conflict the card's agent merges
main into its own branch.

The integration card starts from the stage's branch and opens the one
pull request into main. That is the stage's merge. Its class counts
every path. Its review, its audit and its anti-cheat scan read only what
no card's gate read: the card's own commits and how it resolved the
conflicts with main. When a human approves the merge, the one request
lists each card of the stage with its class, its migrations and its
paths. A card's review that left a remark, or did not find a strict
improvement, asks that human too, unless a human or the project agent
decided that card's merge. The prompts, the policy tree, the agent
instruction files and the runner's files keep a human at this one ask.
After the merge each card of the stage takes the stage's merge commit,
and the branch is removed.

When the integration card ends without the merge and work waits on the
branch, the plan neither closes nor starts its next stage, and asks its
human to replan or close it. A replan that drops a card whose work only
the branch holds reverts that card's merge on the branch. A merged stage
comes off main whole, by the revert of its one merge commit.

**A closed plan stops its cards.** From a plan's close on, none of its
cards starts or merges, into main or into a stage's branch. A retry of a
failed card of the plan is refused. The open cards stop in the next
criteria pass, the integration card first, and so does a card that one
of them delegated. The plan's issue names the cards that stop. What main
holds stays on main. The work of a stage that never reached main goes to
the fork's branch `salvage/<plan>`, and main stays as it was. The branch
stays for 30 days after the plan closed and its last card ended. A plan
that only failed is still open, and its Retry goes on with its cards.
One limit stays: a merge call that Forgejo already has when a human
closes the plan in Forgejo can still land.

Nothing a human asked for is dropped or deferred by a model. A card
leaves a plan only by `plan_drop` with its reason, never by omission. A
replan names what it leaves undone (`not_done`), and the confirmation
shows it. The plan's intent holds the human's own words addressed to the
plan (`plan_intent`): the issue's title and body when a human wrote it,
the answers to its questions, change requests, replan notes and messages
to its running planner. Words that came through the chat are the
project agent's writing and never join, nor does a model's. When a
revision changes the spec, `RequestPlan` compares the change with the
intent in one label step, `intent-check`. The step reads each change
with its text before and after (a criterion's promise, a stage's title
and summary, the outcome, the glossary entries), the outcome and the
stages' titles to place it, and none of the criteria the change leaves
alone. It stores the label
(`inside`, `narrows`, `widens` or `contradicts`). `inside` asks nobody.
Any other label, or a check that gave none, adds a question. A human
answers it when the change alters the spec's outcome, at full auto too, and
the project agent answers any other at full auto: "Plan “X” narrows what was asked. Keep the
change?", with "Keep the change" and "Undo the change". There is no
second check of the same question.

The same label step judges each offered answer to a planner's question
before the question asks: would a plan that follows it stay inside what was
asked? The label stands with the question, and the card, the project agent
and the plan's comment show it beside the answer. An answer whose check
failed or gave no label counts as a human's. At full auto the project agent
may give only an answer that stays inside. When it answers in its own words,
the step judges those words at the call. So an answer that narrows, widens
or contradicts the ask is a human's, and a question with no offered answer
inside goes to a human at once. A plan whose intent holds no words has
nothing to compare, and its answers get no check. While a planner's question
is open, the only thing the project agent may do with the plan is answer
it. The plan card's fold shows the plan's
account (`PlanAccount`): a row per stage to the cent, and the total.

**Labels.** factoryd creates the label set at boot on every project's
repository, the seed projects' included (5.1), the `priority/*`, `severity/*`
and, since Stage 9, `noise` labels among them (8), and keeps exactly one
`state/*` label on each task's issue: `state/queued`, `state/running`,
`state/waiting-human`, `state/in-review`, `state/done`, `state/failed`,
and since Stage 11 `state/waiting-deps`, with the track labels of the
project's process: `backlog`, and `plan` where it has a plan track.
`state/backlog` went with the backlog (roadmap 225). Forgejo's own issue list therefore shows the board's picture until the
console exists.

**The human lane.** A `human` issue gets a task row in `waiting-human` and no
workflow. Closing the issue finishes it `done`. Agent escalations land in
the same state (6.6).

**The factory's own close.** factoryd closes a card's issue itself in eleven
places: an issue not reproduced in 14 days, a closed task's open issue, a
failed card retried as a new one, a stall or a red chain that no longer
stands, a healed configuration rejection, a re-run card, a failed roll's
retry, a failed template card filed again, a template update it closes, a
cleared alert, and a pull request's human card. All eleven use one
function. It first writes the `factory_closed` intake row with the comment
it will post. Then it posts the comment, closes the issue and sets the
row's `confirmed_at`. The row tells the issue-closed webhook that the bot's
close is factoryd's own. If Forgejo fails at a step, the row stays
unconfirmed. If Forgejo refuses the comment, factoryd logs the refusal and
closes the issue all the same. The heal pass finishes every row left
unconfirmed for over two minutes, at most 50 a pass. It posts the row's
comment where the issue does not carry it, closes the issue and confirms
the row. If the issue is closed already, the heal confirms the row and
posts nothing. If Forgejo refuses the close, the heal confirms the row and
logs the refusal, because no retry changes a refusal. A confirmed close is
final: if a person reopens the issue after it, the issue stays open. The
rows written before the migration `20261021090000_factory_close_confirmed`
count as confirmed.

**The workflow.** factoryd runs the Temporal worker itself, on task queue
`factory-tasks`, one workflow `task-<id>` per agent task. It links the issue,
runs up to `limits.sessions` sessions (3 by default, 5.3), opens the pull request, waits for the checks
(45 minutes at most), runs the gates and the model review, files an approval
request (7) and then waits for a person: a merge finishes the task
`done`, a pull request closed without merge finishes it `failed`, a closed
issue finishes it `closed` (since the fix round after Stage 16, 7), a trusted
change request runs another session with the request as findings.
Attempts start on `small`. Two things switch the running session to `big`
in place: the 8-minute cap on a first attempt that has pushed nothing,
which leaves out the time its check commands run, and the stuck rule's
`retry_stronger`, which follows the check-in's handover on a stuck trip
(6.6). The cap does not trip between the end of the agent's turn and the
next model step. A session that factoryd reattaches to after a restart
runs on the model its card's row names, so a climb in place holds and
the cap does not arm again. A model call cut at its output limit loses
its answer, so the worker sends the session on with the measured limit,
and two cuts with no tool call between them end the session. A session
that ends on a cut call trips `ended_on_cut`: on `small` the next
session starts on `big` from the branch, and on `big` the card asks a
human with what was measured. Returns of one stage past
`limits.stronger_after` start the next session on `big`. The limit is 3
in policy and 1 for a medium or large card. Since Stage 17 these climbs
are the only way to `big`: the gateway refuses an agent's call on any
alias other than its task's (5.3). The wall-clock cap counts the agent's
working time across attempts, not time since intake, because a PR image
build alone takes longer than a session; human waits have no timer,
since a Temporal wait costs nothing. Terminal signals cancel a running
session or check wait at once instead of after it. Since Stage 9 the
session cap is the round cap for every exhaustion (Task 81, change id
`session-cap`): when the attempts run out, whatever ended the last
session, a supervisor redirect, `no_push`, `retry_stronger`, a session
error or a human's change request on the last round, the task goes to
the card with the cap line, the last reason and every finding so far. A
human's answer buys one more session, and a merge or a close decides the
task. The gap showed on the bug lane's first task,
#186: a roll restarted factoryd during its fourth session, the resumed
session fired the half-way check-in at once, the supervisor answered
`retry_stronger`, and the task failed "4 attempts exhausted" with no pull
request.
Since the escalation ladder's plan A (change id `session-ladder`) the session
cap counts the sessions that got a model answer: after every session the short
activity `SessionAnswered` reads the gateway's ledger and writes the
`session_started` record of one that did, so a starved or refused session takes
no number. A session the platform ended takes none either (6.7). A session starts only when `SessionFunded` finds its opening calls
and the floor of its rung (`budget.session_floor_cheap_eur` and
`budget.session_floor_frontier_eur`) free, and the question names the amount. A
model that has no price refuses the attempt. A price table that cannot be loaded
from the gateway is an error of the read instead: the session's activity tries
the read again, and no card stops on it. The
console's Give more room posts its note as the answer, and every wait for a human adds the
change requests that answered it to the next session's findings. A card filed on
the strong rung gets at least the medium budget. Answers carry their date and
the question, and stand below the findings in the brief; a dead session leaves
its stop line, the commit its branch holds with the gates' judgment of it and the
agent's last message, never its command lines; an agent card on red checks at the
cap offers return and close, not Approve; and a review's `concerns` without a
finding is a remark on the card (change id `review-remark`).
Since the escalation ladder's plan D, findings that wait for the next
session go to a check-in before it starts. factoryd runs one conversation under
purpose `checkin` on the class's `checkin_model` (else the review alias,
5.3) inside the next session's pod, before the coding conversation, with
the findings and their sources, the gates' results, the parent session's
record and the card's facts as its input and eight tools: four answered by
factoryd (the parent record, the card's facts, the gates, a transcript
search) and four run in the workspace (`read_file`, `grep`, `git_log`,
`run`). The check-in gives no verdict on a finding. The model review is
the one place that decides whether a finding is open. The check-in, rung 1
and the project agent may refute a finding with evidence that code reads
at the call, and the session answers a finding with the tool
`answer_finding`: `fixed` or `refuted`, a why and evidence. Each evidence
item is one of a file's line at the head or at main, a path or a text the
ref lacks, a line of the session's record, a step of the card or a check's
result, and code reads each when it is filed. Each answer is a
`finding_answer` step on the card. The session's hand-in is refused while
an open finding of the last review has no answer since that review, and the refusal
names each by its id and the call `answer_finding`. A refutation by the
check-in or a rung counts as an answer. The check-in also refutes a finding
whose fix would break a criterion of the card, and names the criterion. The next review reads the answers its
last round's findings got and rules on each of those findings by its id.
A finding the review keeps against a refutation whose evidence code read
goes to a human once, as the findings-repeated ask, which offers
"Overrule the review". Only a human overrules, and an overrule ends the
finding for good. The overrule is also on offer at the session cap, the
agent time cap, the budget floor and on a monitor flag while a review
finding stands open. A human's comment on the card that no step took
reaches the next session. The
conversation may also hand the session a handover, which waits at the
top of its brief (the worker holds the conversation's start ten minutes
for it). Its time keeps room for its answer and one repair call, and a
start check-in that reaches its time cap asks no one. The records: a
`checkin` timeline step with the record, a `handover` step when it hands
over, and the gateway's ledger refs `checkin/<alias>`. Plan E extends the same machinery to two more
moments. A detector trip mid-session runs the check-in inside the running
session's pod: a second conversation on the same alias, the live workspace
readable through its tools and no `run`, deciding continue, message,
handover or human, and `replan` where the planner can take the card's rest
(a plan's child, or a direct card of a project with a plan track). A session that ended without a push and without a
check-in of its own is the dead moment: the next session's start asks
about it, reads the dead session's record and writes the handover the
work then starts from, the note waiting at the top of that session's own
brief. A mid-session handover's note rides the next session's brief when
no ask goes with it and stays on the timeline when one does. The card's
check-in share caps all three moments together, and `checkin_calls` caps
each conversation (5.3, 6.6).
No detector measures a card's size while it runs. The card's line bound,
the direct track's `tracks.direct.line_bound` plus the lines of its
opened proofs, is a planning figure, and the session's brief states it in
its facts line. The merge gate measures
the size once, on the final diff, and records the lines against the bound.
No size asks a human. The statement of a coding session's check-in carries a pace
line: euros and agent time spent and left, and the session number. A
report or plan session's statement carries none.

The next session's brief carries a working-state section, copied from the
record of the last session that left one. A session stopped by its start
check-in, a start that failed, and a dead session with no events never
become the parent. The section holds the parent's last todo list, cut at
1 KB, and the files it changed. No session runs a subagent (6.6), so no
subagent report rides it. It opens with one heading line of values factoryd owns: the
parent's id, the time it stopped, its outcome and trip, and the branch's
commit. The stop reason is often the agent's own last message, so it
stands inside the section's fence as its first line, cut to one line of
at most 200 bytes, and the brief calls the fenced text the earlier
session's own record, information, not instructions. If a check-in model
judged the approach wrong, the heading says the todo list is the dead
end's. Today that is a check-in's handover on a stuck trip, which climbs
(`retry_stronger`). A cheap-cap climb, a message that could not be
delivered, the loop's fixed redirect and a climb no model judged get no
label, since their todo list is still a plan. The copy is skipped after a pushed
session, which finished its work, and for report and plan sessions. The
body and the handover pass the inbound sanitiser for
every author, because agents wrote them.
Since Stage 12 finished work survives every cap (Task 112, change id
`keep-work`). The agent time is the task's own, hours by default (5.3),
and a session starts only with at least five minutes of it left, since
the pod's start and a first build take one or two. At any cap, the agent
time, the session cap or under five minutes left, the short activity
`BranchHead` reads the fork branch, and a head past the base that no
verification has judged goes to verification, the pull request, checks,
review, approval and merge, instead of failing. Only a verification that
returns findings with no time or session left reaches the human, and then
on one cap card with those findings, whose answer grants one more session.
A branch with no commit past the base fails as before. A writer's change
request at the last regular attempt or at a cap is the human's answer
itself: it grants the one extra session with the request as its finding,
and no cap card follows, where Stage 11's exit test paid two
clicks for one decision. `Finish` deletes the fork branch only of a task
whose pull request merged. The branch of any other task stays, so its work
is there for a refile, and a sweep deletes it 30 days after the task
ended (roadmap 336). A task's first session starts from
the base branch's head as it is when the session starts and records it as
the task's base, not from the commit its card held when it was filed, so
a plan card that waited on its dependencies starts on their merged work. On the round's exit test no card reached a cap.
Since Stage 10 no workflow or activity input or result carries a
credential (Task 89): every activity takes the task id and plain values,
and mints or reads its tokens inside itself, so Temporal's history, which
outlives the task, never holds one. A test runs a whole task on the real
activities with a recording data converter and scans all 54 payloads for
tokens, with a canary to prove the scan bites; a live task's 145 history
payloads held none. No workflow change was needed.
Each step appends a line to the task's timeline, `sessions/<id>/timeline.jsonl`
in S3, served by `GET /tasks/{id}/timeline`: intake, sessions with their
parents and findings, supervisor decisions, the pull request, every signal,
the final state. `Finish` revokes the credentials, sets the final label,
comments the reason, closes a failed task's pull request and deletes the
fork branch of a task that ended `done` or `closed`; it retries without limit, because a task stuck half finished
is worse than a slow one.

**Heal pass and Reconcile.** Forgejo never retries a failed webhook
delivery, so a signal that arrives while factoryd is down is lost unless
someone asks again. The heal pass runs at boot and every minute: it starts
a workflow for every unfinished agent task that has none (Temporal refuses
duplicates), re-reads Forgejo for every task in review or waiting on a
human (pull request merged or closed, issue closed, trusted comments newer
than the last one seen) and signals what it finds exactly as the webhook
path would, and prunes delivery ids older than 30 days. It also files a task
for every open `agent` or `human` issue that has none, so an issue opened
while factoryd was down still becomes a task. Every workflow run
begins with a `Reconcile` activity that reads where the task really stands,
so a restarted workflow adopts an open pull request instead of starting a
new session, and finishes a task whose pull request was merged while no run
existed. With Task 66 the heal pass reads every open issue of the code
repository and of every managed project, labelled or not, and it closes a
suggestion a writer closed, but it never starts one.

**Projects.** A project is what the factory builds software for. The
factory makes software and does not own how a project runs: the project's
CI/CD, its environments and its promotion are the project's own code in its
own repository, developed through the same gates. The
factory's interest is identity and hardware. Built in Task 65, and the demo
app registered live after roll 44aa5cc:

- **Its own Forgejo organisation**. Registration creates the
  organisation `<name>` with the repository `<name>/<name>`, its packages
  and its teams. The organisation's team `ci` holds package write in that
  organisation only. A run of the project's `image` job writes through a
  store account of its own in that team (3.2). The user `ci-<name>` is in
  the team too, but its one token only reads packages, and the cluster pulls
  the project's images with it. The review found the Critical that forced
  this: on `auto`,
  agent code would have run in main CI on the privileged runner that sf had then, as node
  root, with a PAT that writes every sf package. Forgejo 15 scopes package
  write per organisation, not per package, so the bound is the
  organisation. The user `factory-projects` owns every project organisation
  and holds nothing in `sf`, so its one `write:repository` token never
  reaches the factory's own repositories.
- **Its CI on the factory's ephemeral runners.** The spawner (7.1) serves a
  project's pull request and `main` jobs, one pod per job, with a runner that
  it registers in the project's repository.
- **Its credentials.** Registration mints `pull` for
  `ci-<name>`, `git-<name>` (Flux's read token, limited to the repository)
  for `factory-projects`, and `project-<name>` for `factory-merge`, whose
  merge and trust checks on the project use that token. A project's
  repository holds no Actions secret of the factory, no deploy key and no
  registry token. The CI spawner makes the logins of a main job for that one
  run (7.1).
  The pull, git and
  merge tokens are plain text in Postgres and its backups, each reaching
  one project, which is accepted.
- **The deploy branch holds the rolled state**. `main` keeps
  the push whitelist (`factory-merge` and the approvers, never the deploy
  key) and 0 or 1 required approvals by merge rule. factoryd
  makes the branch `deploy` once `main` has a commit, from `main` without the
  folder `deploy/`, so Flux applies nothing before an environment's first
  roll. Its protection comes first: only `factory-projects` may push, and the
  pattern `.forgejo/**;.gitea/**;.github/**` follows once the branch is there.
  factoryd alone commits each roll and each revert there. A project's job asks
  for it at `POST /projects/{name}/deploy`. factoryd takes the commit and the
  job from its own record of the run, never from the request. `staging` rolls
  staging, `promote` rolls prod and only to the digest that staging holds, and
  `revert` takes back only the roll of its own run. After a watch without a
  fault `promote` records that judgement, and factoryd takes that roll of prod
  back no more. A revert answers the digest that it returned to. The same ask
  again makes no second commit.
  Flux tracks `deploy`. The first design put that pattern on `main`,
  and it refused the demo app's first push, since every first push carries
  `.forgejo/`, the admin's included. Forgejo refuses to create a
  branch its pattern covers, so the pattern follows the branch. As built, a roll copies `deploy/` of
  the built commit into `deploy`, which holds nothing else. Each roll also
  writes the commit of `main` into the file `commit` beside the environment's
  kustomization. So a run whose image already runs has a roll commit of its
  own, which it can time, judge and take back.
- **Flux tenancy**. A project never owns Flux objects.
  Registration creates the GitRepository `<name>` in `flux-system`, which
  the admission policy pins to `https://git.aisoftwarefactory.world/<name>/<name>`
  and the secret `<name>-git`, and one Kustomization per environment, path
  `deploy/<env>`, in the environment's namespace, with the ServiceAccount
  `flux` and that namespace as target. Flux takes the account from the
  Kustomization's own namespace. `flux` is bound to the ClusterRole
  `factory-project-deployer`: workloads, Services, HTTPRoutes and CNPG
  objects, no RBAC, no Flux kind, no network policy, nothing
  cluster-scoped. So a merged change to `deploy/` reaches only the project's
  own namespaces, and cannot take over the cluster, which a root
  Kustomization with the controller's rights would allow. The controller
  itself refuses remote bases and defaults a Kustomization without an
  account to its namespace's `default` account.
- **Namespaces, network and quota.** Each environment namespace carries
  `factory/project=<name>` and the restricted Pod Security label. The label
  routes an alert from that namespace to the project's repository (8) and
  feeds the collector interlock. The CiliumNetworkPolicy
  `project` denies by default: in from the namespace, the edge Envoy and
  CNPG, out to the namespace, DNS, the API server, the SigNoz collector on
  4318 and, since Stage 10, the outside hosts the project's file lists under
  `egress` and nothing else (backlog 20). The first design ended
  with the world on 443, which let a compromised app send its secrets to any
  host; a project without the list reaches nothing outside the cluster.
  Proven live: after the roll demo-staging's policy held DNS, the API
  server and the collector only, and the app kept running. The ResourceQuota `project` is the project's
  in-cluster quota, 2 CPU, 4 GiB and 10 GiB by default.
- **Registration is one factoryd action, reconciled from Postgres**.
  Forgejo mints another user's tokens only under the admin's basic
  auth, so registration needs the admin's password. Until Stage 12
  `factoryd register-project` took it on stdin and the console's panel had
  a field for it. Since Stage 12 (Task 109) no human
  types it: the seed writes the admin's login into OpenBao's kv mount
  `factory` at `factory/forgejo-admin`, a policy lets only factoryd's
  service account read that one path through Kubernetes auth, and factoryd
  reads it at each registration into memory, uses it, drops it and never
  logs it. The reconcile registers: a factory project whose row lacks its
  tokens is registered on the next reconcile, which runs within a minute
  of the project file's load, and a registered project reads no
  credential. `register-project` takes only the name and `--rotate`, and
  reads OpenBao too. factoryd reconciles every project at
  boot, on a console change and when the policy version changes, and a
  push to a project's `main` without a `deploy` branch runs the reconcile
  too. Since Stage 10 it also reconciles every project hourly, so a hand
  edit in Forgejo is set back within the hour (backlog 25); it removes a
  factory project's collaborators it does not keep, so an approver taken
  off the policy leaves the repository (backlog 24); and a protected
  `deploy` branch that does not exist no longer stops the reconcile (backlog
  69). The merge of a `Template update` pull request (below) reconciles its
  project at once and deletes the update's branch. A workflow on `main` that
  still names a login that factoryd once set cannot deploy, and the reconcile
  fails with that reason. The seed removes such old logins that a restored
  Forgejo database gives back. Git is not the store for these objects: the Postgres restore
  re-seeds them. A second run logs only `no change`, `ready` or `ensured`.
  The hostnames are the one exception, an infra commit (3.4).
  Since Stage 9 the settings come from the project's file and the row keeps
  the name and the minted tokens, so `register-project` takes the name
  only (Task 73).
  A project whose file left the configuration keeps its row, so its
  repository, tokens and logins stay until the removal job has run
  (`k8s/remove-project.yaml` in the code repository). Once the file is gone
  for an hour, factoryd raises an alert that names that job, with one human
  card for each project. A human starts the job, since it deletes
  repositories.
- **A new project from the console and a seeded repository** (Tasks 99, 104). The console's "New project" form writes the project file,
  judges it with the loader's own check over infra's head, and opens a pull
  request on infra as the human. Infra's `main` needs 0
  approvals, because Forgejo refuses an author's own
  approval and one human could never merge such a pull request. Sebastian
  stays its only pusher and merger. A status panel shows four steps with
  tooltips and polls every 3 seconds until the last: the pull request, its
  merge and load, "Repository created", read from the reconcile's state
  and showing the last reconcile error while the project is not ready, and
  "Board ready", set from `projects.ready_at` by the first clean reconcile.
  Since Stage 12 the human's acts are the button and Merge: no password
  and no register click. Live on `scratch12`, the button
  filed infra #11, and after the merge the reconcile created the row,
  registered the project from OpenBao's credential and seeded it within 30
  seconds. A project file may name
  a `template`, a directory under infra's `factory/templates/`. The seed
  step renders it (delimiters `[[ ]]`) and commits it as `main`'s first
  commit through the contents API as `factory-projects`, before `main` is
  protected, since agents may not write `.forgejo/`. The template `ts-go`
  (a Go API and a Vite single-page app in one image) seeds the three-job
  checks, the main CI with staging and promote and its scripts, an empty
  `deploy/base`, the kustomizations of staging and prod and `AGENTS.md` with the layout
  the CI relies on. A job of that CI with a login reads no file that a card
  can write: the factory's answers go into a folder outside the checkout, and
  an empty answer is no answer. So a symlinked `alerts.json` cannot blind the
  alert gate of production. The image job's digest reaches the deploy jobs
  through the environment, never as text of their script. Every job skips on
  an empty repository, so the seed commit's run is green. Live on `linkshort`: the button to "Board ready"
  took 87 seconds. The exit test showed what the template lacks (backlog
  89): project namespaces enforce Pod Security `restricted` and pull from a
  private registry, and nothing told the planner or the agents, so staging
  first ran no pod, while the CI `staging` job read green because it only
  writes the digest. A seeded Deployment skeleton with the restricted
  security context and `imagePullSecrets`, and a staging job that waits for
  the rollout, close it. The template's deletion rule also compares a
  branch with `main`'s head, not the merge base, so a branch behind `main`
  read as deleting a file (backlog 83). A project the console files from a
  template also gets the routine `update` with no schedule. The registrar
  starts it once, when the project is ready and its default image is pinned,
  so the lock files the seed copied stand current before the first scan. A
  vulnerability fix whose move the update dropped goes on the scan card.
  Since Stage 12 `ts-go` works out of the box (Tasks 118, 119).
  It seeds a minimal working app: a Go server with `/healthz`, a 404 JSON
  under `/api/` and the embedded single-page app under `/app/`, built by
  `internal/server.New`, which tests import, and a Vite page with one test
  each, a `renderAt` helper over a memory router and a `mockFetch`. A
  `check` file at the root is the repository's one check, run as `bash
  check`: `npm ci --ignore-scripts`, type check, tests and build in `web/`,
  then `go vet`, gofmt over every Go file, gosec through `go run` at the
  runner image's pin, and `go test -race`. The agents own and extend it,
  and must not weaken it: the pull request's checks job fails when `check`
  no longer names gosec and `go test -race`. CI's checks job runs `bash
  check` and nothing else of its own. The Dockerfile pins its bases by
  digest and runs as uid 65532, and `deploy/base` holds a Deployment that
  meets Pod Security `restricted` and names the pull secret, a data claim
  and a Service. Every deletion rule compares with the merge base. The
  staging job, after the roll commit, polls the read endpoint below with
  the run's digest every 10 seconds for up to 5 minutes and goes red with
  factoryd's summaries while the rollout is not done, and a run that main
  has moved past leaves the wait to the newer run. `AGENTS.md` no longer
  asks for digests the sandbox cannot look up. So registration's first CI
  run proves the whole path: on `scratch12` the seed's run took 4 min 11 s
  of checks, 39 s of image and 39 s of staging, and the Deployment ran on
  the run's digest under Pod Security `restricted`. On the exit test every
  feature card conflicted once with `main` on the one route list in
  `internal/server/server.go` and spent a short session merging `main`:
  the template has one registration point where each feature needs its
  own (roadmap).
  Since Stage 17 template updates reach existing projects. A template
  pass 5 minutes after factoryd starts, hourly and on each new config
  version compares each project's `.forgejo/` files and `deploy/smoke.sh`
  with the template's render, and keeps one "Template update" pull request
  per project in step: it opens it, updates it, or closes it with a
  comment. The branch lives on a fork that `factory-projects` owns, since
  a same-repository pull request's job token can write and the template's
  `job-env-audit` refuses that. The pass writes only `.forgejo/` and
  `deploy/`, adds `deploy/smoke.sh` only when main lacks it, brings the files of an
  environment that the project registers later, such as `deploy/prod`, merges main
  into a pull request that no longer merges, and leaves a person's close
  without a merge standing until the render changes. A template update
  whose card failed, or whose card the project agent closed with no person's
  word, is filed again once. The merge queue's sync
  updates the pull request's branch as the owner of its fork,
  `factory-projects`, since the bot has no write right there. The pull
  request passes the project's normal gates. Live, the pass opened
  uptime's and hello-import's pull requests and, once the template moved
  the smoke job to a runner of its own (7.1), uptime2's, which merged.

Per-project settings are a file since Stage 9, `factory/projects/<name>.yaml`
in the infra repository (Task 73): the repository,
the merge rule `auto` or `human` (7), the `notify` list for information
requests (8), the namespaces and environments, the in-cluster quota, the
envelope with its task and standing blocks (5.5), and two settings that
replace every special case of the factory's own repositories. `objects:
factory | seed` says who creates and reconciles the repository objects:
registration, or the infra repository and the seed, with factoryd only
reading and reporting. `agents: coder | none` says whether agents work
there: `none` sends every issue to the human lane, and `POST /tasks`
answers 422. The code repository is `seed` and `coder` on `auto`, the
infra repository `seed` and `none` on `auto`, both at full auto, and the
demo app `factory` and `coder` on `auto`. A seed project's file names which of factoryd's
seeded tokens reach it, and the enumeration leaves out the
`factory-projects` token, so the bound holds: that token never
reaches `sf`. No repository name is left in code: the labels at boot, the
console's new-task form, the heal pass, the trust gate and the CI spawner
all take the project path. The migration dropped the settings columns and
the `envelopes` table, and factoryd refuses to boot without a project whose
file lists its own namespace. A seed project's webhook reads "not
checkable" at boot, because Forgejo refuses a hooks read to
repository-limited tokens. A bot's close of an issue counts only when
factoryd recorded that close itself, so a leaked bot password cannot end a
human-lane task. Proven live: the infra repository's `POST /tasks` answered
422, and its issue #4 ran as a human-lane task whose close moved the label
to `state/done`. There is no run-model file.
A project's promotion is its own code, and one factory read endpoint serves
it: `GET /projects/{name}/alerts?namespace=<ns>` with the token of a live run of
the project's `main` answers the firing SigNoz alerts of that namespace plus
a `rollout_not_ready` entry for an unfinished rollout, cached 30 seconds,
and fails closed. factoryd reads SigNoz as a viewer-role user. Since Stage
12 (Task 118) a `digest` query asks about one build: the namespace without
a Deployment, a Deployment whose images do not end in `@<digest>`, and one
that runs the digest but is not rolled out, its pod starting or crash
looping, each answer `rollout_not_ready`, and the digest is part of the
cache key. The template's staging job waits on it. A
second read, `release`, says whether production is held, and `deploy` asks for
the roll (above).

**The template's deploy chain.** A push to `main` runs `checks`, `image` and
`staging`, which rolls staging and waits until staging runs the digest. Then
`smoke` tests staging. It first reads the branch `deploy`, and it fails unless
staging holds the image of its own run. A project with prod goes on with
`promote`. It asks whether production is held, waits 15 minutes and judges
staging. Without a fault it rolls prod, watches it for 10 minutes and records
the judgement. A fault is an alert that began after the run first rolled the
environment, or an image that is not ready for 5 minutes. Staging and prod
share that one bound. An alert from before the roll keeps the image from prod
and takes nothing back. Forgejo passes no output of a failed job, so
`promote` ends green when a watch finds a fault and names it in an output.

The job `revert` then takes the roll back, waits until the environment runs the
earlier image and ends the run red. It does the same when the image is late in
staging or the smoke test fails. It takes back an unjudged roll of prod also
when `promote` ended before it judged prod, also in a later attempt. A later
attempt that finds such a roll judges prod at once, without the hold and the
15 minutes.

Each commit has a concurrency group of its own, so a newer push cancels no
run. Runs side by side roll in the order of `main`: factoryd rolls staging only
for `main`'s head and prod only to staging's image. A run that a newer one
overtook ends green, and it takes back a prod image that it left unjudged. When
a plan's hold ends, the factory runs `promote` of `main`'s newest run again,
only when that run is green.

**Members, approvers per project and GitHub**
(built in Stage 16, 5.7). A member is a write collaborator on the project's
Forgejo repository, admitted to the console for the projects they write
and to no other, while the factory-level pages stay with the writers of
the factory's own code repository. A project file's `approvers:` replaces
the policy's list for that project, and registration gives Forgejo's
whitelist the same names. A member is invited in Forgejo or through the
chat's confirmed `invite`. Export is a Forgejo push mirror to a GitHub
repository the member names, kept in `project_mirrors`, or since Stage 17
a GitHub pull request for each merged card (5.7). Import migrates a
GitHub repository into the new Forgejo repository at registration, through
Forgejo, in place of the empty one, since Stage 17 in a goroutine of its
own, and the seed adds only the template's
workflow files and AGENTS.md. The chat never creates or manages a project.

The demo app, the first project, is a Go link shortener with Postgres, repository `demo-app/demo-app`. `POST /links` needs a
bearer token from the secret `demo-write-token`, which keeps an open
shortener from serving phishing links. Each environment runs its own
single-instance CNPG cluster inside its namespace, under the project's
quota. A load generator CronJob creates one link every minute, follows it
five times and requests one malformed slug, which must answer 404. A
recover middleware answers a handler panic with a 500 and records it on the
metric and the span, so a panic raises a 5xx signal. Its `ci.yml` builds
the image on a build VM, pushes it with `crane`, rolls staging on `deploy`,
waits 15 minutes, asks the alerts endpoint about `demo-staging` and rolls
prod only on an empty answer. Its first live run held prod back: 8 "Job
failed" alerts fired in `demo-staging` while staging still ran the
placeholder digest, and the gate did its job.

**Telemetry.** factoryd, factory-gateway and the worker emit OpenTelemetry
traces, metrics and logs over OTLP/HTTP to SigNoz's collector on 4318, each
binary naming its own `service.name` (Tasks 60, 68). Without an endpoint the
providers are no-ops, and the exporters never retry.

- factoryd spans every Temporal activity with `task.id`, and its metrics
  cover the pipeline: CI job and run durations, the CI queue, build VM
  lifetime, ready time and cost (7.1), roll-to-live (7), one gate duration
  histogram, the age of the oldest open activity per kind
  (`factory.activity.open_age`) and `factory.alert.count{kind,verdict}` (8).
  One dashboard, `factory pipeline`, is JSON applied by the `signoz-objects`
  job, and the per-day roll-up lives in SigNoz only.
- The gateway gives each request a server span, with a child span `model
  <alias>` or `tool <tool>` carrying task, project, upstream status, hold
  and cost, and counts `gateway.calls`, `gateway.call.duration`,
  `gateway.spend.eur{project}` and `gateway.refusals{reason}`. Every audit
  row the store accepted also becomes one log record, body `audit
  <decision>`, the columns as `audit.*` attributes. Postgres stays the
  authoritative record: a sandbox may send OTLP to the collector (6.4), so
  it could forge a copy in SigNoz. On SIGTERM the gateway drains and
  flushes its telemetry before it exits.
- The worker's trace has a root span `session` with the children `brief`,
  `run` and `push` and a span per tool call, and it counts session
  duration, tool calls and tokens. It ends and flushes the session span
  before it prints its result, because the pod's deletion would lose it.
- Traces join by `task.id`, not by parent links: the gateway ignores trace
  headers from the sandbox.
- Since Stage 9 (Tasks 76, 78) factoryd's API and console listeners have
  HTTP server spans named by route pattern, both Deployments set
  `OTEL_RESOURCE_ATTRIBUTES` with their namespace, and four task metrics
  feed the analytics (8). Those four go out as deltas from a second meter
  provider, because SigNoz's increase over a cumulative counter dropped a
  series' first count and every count before a restart.

One package, `internal/redact`, scrubs every text that leaves for
telemetry or a model, and every session record before it is stored:
bearer and basic credentials, URL userinfo, JWTs, provider key shapes, PEM
blocks, provider response bodies, configured secrets, and any run of 32 or
more token characters that holds a digit, a `+` or an `=`. The gateway's
audit records, the worker's git errors, the gate supervisor's bundle (6.6)
and the session record all use it. The 32-character rule masked commit
ids, digests and long paths as well, until the bug lane fixed it (backlog
32, #197, merged as 594bbdf): commit ids, sha256 digests and lowercase
repository paths now pass. It still masked long identifiers and paths with
capitals, so a stored acceptance command that named a long test proved no
card. Since roadmap 336 a run with no digit, `+` or `=` passes as well; a
random key of 32 characters almost always holds one. The session record
is scrubbed with factoryd's own secrets by value, every one it loads at
boot (roadmap 332, built in part). The session's own Forgejo tokens are
40 hex characters, like a commit id, which the rule keeps, so the worker
masks them by value. Every event line and the result it sends factoryd
lose the push token once factoryd sent it. The read token never reaches
the session's container: only the clone init container holds it, and
its git errors are scrubbed with it. The worker masks the values alone,
so the content hashes reach factoryd's scrub, which keeps them. A run
that holds a key shape, such as an `sk-` key inside a longer run, is
masked whole. The session's LiteLLM key is masked by its `sk-` shape,
not by its value. Since
Stage 17 one pattern there, `redact.GitHubToken`, finds GitHub tokens for
the chat's scrub (5.7) and the audit's diff scan (7). Proven live on task t-c4e5c525334f: 31 spans under its id (10
from factoryd, 14 from the gateway, 7 from the worker), 5 audit records equal
to its 5 audit rows, and none of 37 gateway records holding `sk-`, `Bearer`,
`BEGIN` or a fragment of the gateway's own keys. The live data found one
false positive, "missing bearer token" arriving as "missing bearer
[redacted]", now fixed.

### 5.2 Why the gateway holds the LiteLLM keys

Verified 2026-09-24: LiteLLM's OSS proxy has budgets, spend tracking, virtual
keys and the key generation API. JWT authentication, including mapping
Kubernetes identities to keys, is Enterprise-only, priced in the hundreds of
dollars per month.

So the gateway terminates the identity instead. The agent presents its
ServiceAccount JWT, the gateway validates it against the cluster issuer, and
forwards the call to LiteLLM using a per-task virtual key it created through
the OSS key API. The sandbox never holds any LiteLLM credential. One service
now answers "what may this agent do" for models, tools and databases alike.

### 5.3 Policy

Capability policy is data, and since Stage 9 so is the rest of the
factory's configuration (Task 72). factoryd reads the tree
`factory/` straight from the infra repository's `main` every 30 seconds,
with a read-only token of its own Forgejo user `factory-config`:
`policy.yaml` with the sections below, `projects/<name>.yaml` per project
(5.1), and since Stage 11 `processes/<name>.yaml` per process (below) and
`templates/<name>/` per repository template (5.1). `workflow.yaml` went
into the process files. No ConfigMap and
no custom resource carries it. The first design, the ConfigMap
`factory-policy` applied by Flux, is gone, and Kubernetes stays
the substrate only, with none of its vocabulary in the factory's own files.
The plan said "rows in Postgres, edited through the UI or
API". Git is the editing surface instead, so a human authors every change
in a commit and Git holds the history.

The version is the commit. factoryd stores each new tree as an immutable
`policy_versions` row with its commit, the gateway enforces the current
version from Postgres, and every audit row names that version. Every task
pins the version it started under: its session cap, agent time and
`stronger_after`, and in every session, gate supervisor call and review the
agent time, the check-in limits, the supervisor timeout, the `no_write`
threshold and the gate bounds. The risk rules, the factoryd aliases — a
factoryd call's alias comes from the version in force, because the
gateway's purpose check enforces that version, not the task's pin — the
gateway's enforcement, the budget at intake, the approvers, the envelope
and the project defaults are read live. A JSON Schema generated from the Go
types (`factoryd schema`) sits in `factory/schema/`, and each file names it
in its first line, so an editor completes and checks the enumerated
options. A CI job on the infra repository runs `factoryd config check` on
every push to `main`, with the loader's own judgement, so a tree factoryd
would refuse turns the check red; a schema change needs the regenerated
`factory/schema/` and the check's `FACTORYD_IMAGE` in the same infra
commit. Since Stage 17 `factoryd config check` validates against the
schemas built into the binary: a stale copy in `factory/schema/` exits 0
with a warning that names the directory, and a foreign file exits 1. When
factoryd's schemas differ from infra main's copies, the bot opens one infra
pull request "Schema copies for <id>" from its fork, as a roll does, cuts
its branch fresh each time and closes an older one naming the new. The
copies name the code commit they come from in `factory/schema/commit`, and
factoryd knows its own from `FACTORY_COMMIT`, which a roll of its image
writes beside the digest. It writes over copies its commit holds in the code
repository's history and leaves copies from a newer commit or another line,
as during a roll still out: a build that drops a key writes the key out,
which a comparison of keys alone could not tell from a newer build's key.
Copies without the file predate it and count as older. An
approver merges it like a project file. The lane's first
version wrote with the projects token, which cannot reach infra.
Live in Stage 17 (09:01Z): after roll #486 factoryd opened infra
pull request #38 "Schema copies for f51974d71455" from factory-agent's
fork at 09:00:21Z, its diff exactly the byte infra main lacked. After roll
#488 it opened #39 at 09:29:16Z with 4.11's seven new `chat.confirm`
values and closed #38 at 09:29:17Z with "Closed by factoryd: #39 replaces
it." An approver merged #39 at 09:37:33Z.
A refused commit logs `CONFIG REJECTED`, keeps the old version
current and raises an alert of kind `config_rejected`, which files an issue
in the infra repository's human lane. The next valid commit closes that
issue, ends its task and judges the alert real. Ten failed reads in a row
raise one alert and no issue. factoryd refuses to boot only when no valid
version exists. The console shows the current commit, the workflow and the
projects read-only, each linked to its file at that commit. Runtime
decisions (approvals, leases, promotions) stay Postgres rows, and each one
is audited. Proven live on 2026-09-29: a push with `on_findings: maybe` was
refused with version 155 kept current, filed infra issue #1 and turned the
check red, and its revert loaded as version 156 and closed the issue.
Enforcement is code in the gateway. The hierarchy, from the baseline conversation:

```
task requires capability X in environment E
   -> task row: granted / requires approval / forbidden
   -> gateway enforces on every call, audit row for every decision
   -> network policy makes bypass unreachable (the sandbox can only
      route to the gateway and Forgejo git, plus named registries)
```

Besides its `version`, `policy.yaml` holds eleven sections:

- `budget`: the task default, the task maximum, the day cap and, since
  Stage 10, the month cap `month_eur` (5.4), in euros. Since Stage 16
  a card's budget follows its plan row's size: small 4, medium
  5 and large 10 EUR, held to the policy's maximum and to a project file's
  `budget.task_max_eur`. A hand-filed card gets the default unless a
  `Size:` or `Budget:` line in its text names one, and the last valid line
  wins, so the new-card form's size select beats a size word in the text.
  The sizing step sets the size of a card a person or the chat files. It
  also sets the budget to the size's, when the card still holds its
  filing's budget, so a `Budget:` line or a room given keeps its value. A small
  card got 2 EUR until 2026-10-30, when decision 7 of roadmap 336 made it
  4. The maximum is 15 from Stage 16 on.
- `classes`: per capability class, the allowed model aliases and tools, each
  tool with `max_requests` and `max_eur`, and the `review_model` and
  `supervisor_model` factoryd may call for a task of that class (Task 71),
  and since Stage 10 the `audit_model` for the security audit (7).
- `prices`: the tool prices no provider API returns (Firecrawl credits,
  Replicate rates per hardware SKU with a model to SKU map, fal's
  `max_megapixels`).
- `risk`: the risk classes of changed paths for the policy gate (7), each
  with its outcome. A class may mark its paths as database migrations, and
  may keep a human on its merge and name its approvers. No class depends on
  the number of changed lines, and the policy refuses the key
  `large_lines`.
- `envelope_default`: the standard resource envelope (5.5).
- `project_default`: a new project's quota and standing block (5.1, 5.5).
  Every project file names its own merge rule since Stage 9.
- `approvers`: the Forgejo users who may authorise spend in the console (5.6).
- `link_hosts`, since Stage 10: the hosts a link in agent-written text may
  name when factoryd posts it to Forgejo; the sanitiser defangs any other
  (7).
- `bounds`: seconds per Temporal activity before its gate counts as stuck
  (6.6), plus a `default`.
- `supervisor`: the thresholds of the progress detectors (6.6), which
  feed the check-in.
- `limits`, since Stage 9: the session cap (3), the agent time per task,
  the supervisor calls per session, the supervisor timeout (6 minutes,
  at most 15) and `stronger_after`, the returns from one stage
  before the stronger rung (1). They replace factoryd's environment
  variables `MAX_SESSIONS`, `WALL_CLOCK_CAP` and `SUPERVISOR_MAX_CALLS`.
  Stage 10 added `steps`, the harness's step cap per session (6.4), and the
  loop nudge's three (6.6): `nudge_after` (3 identical calls in a row),
  `nudges` (1 per repeated call) and `same_call` (4, the trip), with
  `nudge_after` below `same_call` or the loader refuses the tree. Stage 12 (Task 110) made the agent time hours and added
  `check_in`, the interval of the supervisor's scheduled check-in (6.6, 0
  for none): agent time 2 hours (it was 20 minutes), check-in 45 minutes,
  steps 1500 (it was 200, which ran out in 17 to 50 minutes; at 5 seconds a
  turn 1500 steps outlast 2 hours, so the agent time stays the bound) and
  supervisor calls 6 (it was 3), check-ins not counted — the per-session
  count retired by plan E, the key left in the vocabulary a pinned policy
  loads. The escalation ladder's plan D added five keys for the check-in, of which four stand:
  `checkin_calls` (20 model calls per check-in conversation since the
  2026-10-28 amendment, 12 per card before), `checkin_share` (10 percent of the card's
  budget, over all its conversations), `checkin_tail_kib` (24, the parent
  record's tail cut into the statement), `checkin_handover_chars` (2000,
  the note cap) and `checkin_sessions` (1, the fresh sessions one
  confirmed finding got before the human was asked), which went with the
  check-in's verdicts on findings on 2026-12-23; plan E applies them
  to the gate, session and dead moments. The per-task spend
  cap of 2 EUR stays the cost guard. The two time values form
  `policy.Time`, which a class in `policy.yaml`, a process file and a
  project file may set too, each field on its own: the most specific set
  value wins, project over process over class over limits, so a project
  that needs a day for a card says so in its own file. The agent time runs
  from 1 minute to 72 hours, the check-in is 0 or 10 minutes up to the
  agent time, and a resolved check-in not below the resolved agent time
  becomes 0. The policy sets an agent time of 8 hours across a card's
  sessions and a check-in at every 45 minutes. A planner session takes
  the plan track's own time, `tracks.plan.session_time`, 4 hours, and its
  check-in counts from the session's start. Every other session kind,
  report sessions included, takes its time from the task's class, process
  and project.
  Roadmap 199's facts and detectors (escalation ladder plan B) added four
  `limits` keys: `warn_at` (80) and `plan_warn_at` (67), the percent of a
  card's budget or a session's agent time at which factoryd sends the running
  agent a wrap-up message (a planner step's says to file its answer with
  its step's filing tool), `no_push_spend`
  (60), the percent of the card's budget spent with nothing pushed at which
  the session's check-in is asked (`spend_no_push`), and `context_tokens`
  (100000), the size at which opencode compacts the conversation, set in the
  generated config as `limit.input` with `compaction.reserved` 0. A session's
  brief states its budget left, agent time left and session number, and the
  sandbox's tools, reachable names and missing browser. A project image's
  facts come from the manifest its build publishes; the factory image keeps
  its static facts, derived from the image and `sandboxRegistries`. A session
  that lacks a tool calls `request_tool` and waits for the image that carries
  it (roadmap 281). factoryd refuses at the call an ask that no image can
  answer: an ask on the configuration repository, or one that needs a new
  image when the project already declares its four. The session reads why
  and goes on. A coding session of a card the planner can cut calls
  `request_cut` with its reason and the parts it sees, and the check-in
  judges the ask (6.6). A plan card whose agent time is used up gets half
  the cap as one fresh planner session carrying the paths the first read
  (`planner-retry`). The stale sweep asks Temporal whether the card's
  workflow runs: a running workflow is left alone in any state and its
  nudge memory clears, a dead one keeps the nudge, grace and escalation
  ladder, and a Temporal error skips the card for that pass.
  Since Stage 17 `stronger_after` is 3, the session cap, so returning
  findings never climb a card, and the frontier tier comes only through
  `retry_stronger`.

Stage 15 added a twelfth section, `chat` (5.7),
which a project's file may set as well: the project agent's model alias,
its monthly euros and the tools that need a human's OK. The defaults
(`policy.DefaultChat`):

```
chat:
  model: big               # LiteLLM alias, tier-high
  monthly_eur: 5           # the project agent's own line
  confirm: [new_card, answer, tell_card, retry, request_changes,
            approve_merge, deny_merge, invite, github_export, close,
            edit, give_room, set_dependency, replan, github_sync]
```

A tool in `confirm` renders a proposal with a Do-it button, a tool outside
it applies at once, and an empty list lets the agent do everything it is
told. Stage 16 added `invite`, `github_export`, `close`, `edit`,
`give_room` and `set_dependency` to the defaults, Stage 17
`github_sync`, roadmap 336 `replan` in place of Stage 17's `split_card`, and no read tool is
ever in them. `monthly_eur` is the budget of the project's
chat task each month, which the agent's calls use (5.4). A raise of it
reaches the month in progress, and a lower figure never cuts a fund.
`confirm` is a preference, not a cap, so stricter wins (below) does not
bind it: a project file's list replaces the policy's, shorter or longer,
and the policy's list is the default for a file that sets none. The
project's `monthly_eur` stays bounded by the policy's, as every spend
figure is.

Stricter wins (Task 89): a project file may only tighten what
`policy.yaml` sets. Its quota, envelope (monthly euros, server types,
count, lease hours, volume size) and standing block are bounded by
`envelope_default` and `project_default`, compared in base units, and the
loader and `factoryd config check` refuse a looser file; the schema's
descriptions name the bound. Proven: a demo-app file with 3 CPU, 50 EUR a
month and a cx53 was refused with one line per field. A deny beats an
allow at every level, which a denied tool shows (below).

The decoder is strict: an unknown key or a second YAML document rejects the
file. So a new section lands in infra before the factoryd that reads it. The
running factoryd rejects the new key and keeps its current version until the
roll.

**Processes composed from blocks** (Tasks 94, 95, 98).
The factory ships no fixed development process. A process file holds four
blocks with fixed keys and enumerated values: `tracks` (5.1, roadmap
225: `direct` and an optional `plan`), `dependencies` (only with a plan
track), `stages` (7) and `merge` (`queue: none | project`, 7). A file that
still carries the removed `lanes` block is refused by name. A project with `agents: coder` names one by
`process:`, and another developer adds a process by adding a file that
passes the check. Two ship: `maintenance`, today's flow, on the code repository and
the demo app, and `spec`, plan then build. A class is defined in
`policy.yaml` only and named by a process, so a process cannot widen what an
agent may call. Each class carries a `session` mode, `code`, `report` or
`plan`, which picks the workflow's program. The workflow reads its process,
track, class, stages, queue and dependencies from the task's pinned version
(`TaskConfig`, change id `processes`), and no code path names a process: a
test greps for the two file names. The check is mechanical, with no model:
schema and names, needs met in order (a track's class of the right session
mode, naming the review, audit and supervisor models the stages call, and
`dependencies` for a plan track), a graph in which every entry reaches done
or a human card and every cycle is capped, and floor rules no process may
lower (F1 to F11: checks always run, with findings to the agent or fail,
policy fails on forbidden, approval stands right before merge, and merge
comes last). Every
refusal is one line, `<file>: <block>: <reason>`, and `factoryd config
check` and the loader share the judgement, 66 fixtures agreeing. One rule
only the running factoryd can apply: a head that removes a track still
holding open cards is refused with their issue numbers. `factoryd config
explain <process> <card kind>` prints the path a card takes, generated from
the same graph, so the text and the check cannot drift. What no process may
express, such as conditions, tracks beyond the two, triggers, a merge
without checks or a per-project override, is listed in the design and left
to later blocks (roadmap 27a). The switch from `workflow.yaml` was one
infra commit: the old factoryd refused it (`CONFIG REJECTED`, infra #9),
and the roll of the new one dropped the stored version, loaded the head as
version 275 and closed the issue.

The gateway checks each model call in this order: the JWT, the task status, a
capability class that allows the model (else 403 `refused_capability`), the
task headroom (else 402 `refused_budget`) and the day headroom (else 402
`refused_day_cap`). It refuses routing overrides in the request body, such as
LiteLLM's client-side `fallbacks`, which would reach any model under an
allowed alias. It admits function tools and text parts only. Each minted key
carries the class's model list, so LiteLLM refuses other models as well. Since
Stage 17 the gateway refuses with 403 an agent's call on an alias other
than its task's `model_alias` and names both aliases. Before,
an agent could call any alias its class lists, `big` included.
factoryd's own identities keep the aliases of their purposes.
Since Stage 10 one admission check serves the tool list and the call (Task
89): `tools/list` shows a session only the tools its classes may call, the
brief names the same tools, and a hidden tool called anyway is refused
with `refused_capability` and audited. Live, a coder session's list held
its class's 12 tools; the hiding itself is proven by test only, since no
narrower class ran a session.
Since 2026-11-27 the class is the ceiling and the step's profile is the
offer (5.9). `prompts.Offered` keeps the class's tools that the step's
profile names, the harness denies every other gateway tool by name (6.2),
and the brief and the sandbox facts read the same list. A coding session
is offered `analyze_image`, `delegate`, `deployment_health`, `digest`,
`escalate`, `file_repro`, `manual`, `request_cut`, `request_info`,
`request_tool`, `web_scrape` and `web_search`. A planner step gets
`analyze_image`, `digest`, `manual`, `web_scrape`, `web_search`, the
draft tools its part needs and its own hand-in tool.
The prover gets `file_proofs` and `manual`, the map step `file_map` and
`manual`, and screening and sizing `analyze_image`, `manual` and their
filing tool. A test fails a profile tool that no shipped class lists, and
another fails a gateway tool description over 45 words.
A model call whose caller has gone is the caller's act, not a fault
upstream.

**A restart of a platform part does not end a running session.** This holds
for the gateway, LiteLLM, factoryd, Temporal's frontend, Forgejo and the
database's primary. The sandbox's identity proxy waits up to 4 minutes for a
gateway that takes no connection. The gateway holds a model call, and a paid
tool call before its provider runs, for up to 4 minutes while LiteLLM or the
database is away, and runs the call once they answer. Both waits share the 4 minutes, since
opencode ends a request that reads no byte for 5 minutes. A call that got no
connection books nothing. The worker tries its end push again for 6 minutes
when Forgejo does not answer. A session's pod runs on while factoryd
restarts or while Temporal takes no heartbeat, and the next attempt takes it
over. factoryd itself
outlives a database that is away: it pauses its work and takes the work lock
again once the database answers, within 10 minutes, and its liveness probe
reads no database. Proven on the live factory with restarts under a running session
and two outages of over 3 minutes.

Since Stage 12 (Task 122) the gateway answers 499 with the audit
decision `client_canceled` when the request's own context is cancelled,
during the upstream call or while it mints or renews the session's key,
and prices the call from LiteLLM's spend log, which the gateway finds by
the hold id it sends in `x-litellm-spend-logs-metadata`: the rows' spend
when they appear within 45 s, zero with an audit row that says no record
exists, the full hold when the log cannot be read. A transport failure
while the caller is still connected stays 502.
The case came from the supervisor: each session it ended cut the agent's
pending call, the gateway answered 502 `error_upstream` to a client that
was gone, and five such answers in a quiet hour fired the 5xx alert on the
gateway, which filed code #348 and cost an agent three sessions of reading
a fault that was not there.

An OPA sidecar is the named upgrade when rules multiply beyond what Go code
reads well. Policy never lives in a prompt.

The first capability class is deliberately one: `coder`, holding repository
read, branch write, model aliases and allowlisted tools, nothing else. The
classes from the baseline conversation (analyzer, integration-tester,
release-agent, prod-operator) arrive one per phase as the loops that need them
come online. Stage 9 added the second, `analyzer` (Task 74): the coder's models and the supervisor, the tools `web_search` and
`web_scrape` with caps, `request_info` and `escalate`, no
commissioning tools, and a session in report mode (6.3). It serves the
improvement presort (5.1) and the screening stage (7). No Stage 9 loop
needed another class: the release is the roll task, code with no class (7).
Stage 11 added the third, `planner` (session `plan`, 5.1): the coder's
models, starting on the stronger rung since one plan steers every card it
files, web search and scraping with caps, `escalate`, and no
`request_info`, since the spec's author answers on the plan card. Nor did a need for SPIRE or OPA appear: one cluster, projected
ServiceAccount tokens, and ten policy sections that Go code reads. `review-frontier` and `supervisor` stay out of the class's
`models`, so no agent can call them. Every factoryd model call goes through
the gateway like an agent's (Task 71, rolled 2026-09-28 in 031d430).
The Task 71 brief assumed the gate supervisor already did. It did not:
factoryd called LiteLLM directly for the session supervisor, the gate
supervisor and the model review, held and booked the cost itself, and the
gateway wrote no audit row and applied no policy. Task 68's live proof
showed the gap: a task's `spent_eur` of 0.009077 EUR held 0.000895 EUR of
gateway calls, 0.00629 EUR of gate supervisor and 0.00190 EUR of review that
no gateway metric or span could see. In the new path factoryd sends its
existing `gateway-factoryd` token with `X-Factory-Task` and
`X-Factory-Purpose` (`review`, `supervisor` or `gate-supervisor`). The
gateway admits exactly the class's `review_model` or `supervisor_model` for
that purpose, on a task that is running or in review, and holds, clamps,
books and audits the call like an agent's. A brief also runs on a task
waiting on a person. A brief or a review also runs on a done task, a plan
at rest whose criteria card or delta card asks: its hold reopens the
task's final settlement, and the settle pass books the call once the hold
is gone. The hold and ledger ref is
`<purpose>/<alias>`, the audit row's `kind` names the purpose, and the
LiteLLM key sits in the task's own factoryd slot, so it neither retires nor
shares the session's key. That slot carried the defect "Key is blocked":
factoryd blocked every LiteLLM key with the task's id at each session's
reconcile, the factoryd slot's key included, and the gateway kept the dead
key in its cache, so the second supervisor call and the review after a
session answered 401 on every task of the Stage 9 bug lane until the fix
rolled on 2026-09-29 at 16:02Z (48fdbd8). The gateway now marks
the slot in the key's metadata, the reconcile leaves that key live, and a
key LiteLLM answers "blocked" for is dropped from the cache, minted again
and the call retried once. A sandbox's JWT never reads those headers, so an
agent's purpose is always `agent`. factoryd's own model path is deleted.
One factoryd call also runs on a card that waits on a person: its brief,
the text the person reads first on a needs-you card, under its own purpose
`brief` on the class's `supervisor_model` (2026-10-29). Before, the
gateway refused the brief of every plan card with open questions, since the
card moves to `waiting-human` before the brief is written. The project's judgment budget
pays for the brief, not the card, so a brief waits when that budget is spent,
until it grows or the month turns.

### 5.4 Cost ledger

LiteLLM tracks model spend per virtual key. The gateway tracks tool spend per
call. `factoryd` aggregates both per task and per day, with hard caps that the
gateway enforces on every call.

The gateway books each model call's own cost atomically into the task row:
the `x-litellm-response-cost` header for plain calls, and the `usage.cost`
field of the final chunk for streams, which the gateway forces on. LiteLLM's
`x-litellm-key-spend` header cannot serve: it is the cached spend before the
call, zero on every stream. After a task finishes, factoryd settles its model
spend to the total LiteLLM recorded on the task's keys, which covers
abandoned streams. LiteLLM writes that total 60 to 80 seconds late, so a
settlement loop, apart from the runner's claim loop, re-settles once a minute
every task finished within the last two hours (the hold lifetime plus an hour)
whose model holds have closed. Inside that window a pass only raises. Past
it, once, the final pass sets the task's model spend to LiteLLM's figure,
down as well as up, with a settlement row that may be negative, dated the
task's own finished day, and marks the task settled (migration 0034, "settle down", live since the Stage 10 gate's roll). Each pass lists
LiteLLM's keys once, and a difference below 1e-9 EUR is float noise and
books nothing. The first final pass found a defect: it added its delta to
`spent_eur`, and 41 tasks settled before the ledger existed had their whole
LiteLLM figure booked a second time (+4.84 EUR, the ledger itself right).
Since the bug lane's fix `spent_eur` is set from the task's ledger sum
(backlog 73), so the ledger is the one record and `spent_eur` only
mirrors it, and the one-time migration gateway/0009 repaired the 41 rows
and gave 14 old tasks their missing finish time. After it no settled task's
`spent_eur` differs from its ledger. On the Stage 10 run every task past
the window showed `spent_eur` equal to its ledger and its model rows equal
to LiteLLM's figure.

**The month cap** (Task 92). `budget.month_eur`, 50 EUR, caps
all variable spend of every project and the factory in the UTC calendar
month: the ledger's rows since the 1st, standing lines left out, plus
every outstanding hold, read under the same advisory lock as the task and
day headroom. Model calls, paid tools and commissioned servers take the
smallest of the three headrooms, and a call that finds the month spent is
refused with `refused_month_cap`. The task then waits on its card, as it
does at the day cap. The card says the cap is reached, that a reset of the
month's count in the status panel or a commit lifts it, and that the card
resumes on its own. The wait ends at the first of three things: an answer, a
check that finds the session floor funded under the cap in force, and the
turn of the UTC month. The run's check runs every hour, and factoryd runs
the same check each minute on an ask that waits at the human. A policy load wakes every
waiting card, and its check then runs 30 seconds later, when the gateway
enforces the new version. Before a card asks, it runs the check once: a
refusal that a raise already lifted asks nothing. Once the cap no longer
binds, the ask closes by itself and names why: who reset the count and when
("the month cap's count was reset at 07:30 UTC by sebastian"), the cap in
force ("the month cap of 900.00 EUR in policy version 973 leaves room for a
session") or the turn ("the UTC month turned"). A project's month
cap waits the same way. factoryd raises a `month_cap` alert once a month at
50 and 80 percent, and at 100 percent once for each cap the month reaches.
The 100 percent alert files an issue in the infra repository's human lane
that links the cap's line in `policy.yaml`. A raise above that issue's cap
closes it, and so does the end of its month. The
key is required: a version without it reads 0, which stops all spend, so a
missing value fails closed. Proven live with a window at 18 EUR against
September's 18.26: a planted task parked at spend 0 with the card, and the
infra issue was filed. The 50 and 80 percent alerts were not seen, since
the window jumped past them.

**A human's reset of a cap's count** (C47, C49). A human restarts the count of
the day cap, the factory's month cap, the premium cap or a project's month cap from the
console's status panel, at any time, with one press and an inline confirm
that names the most that may still run before the period turns. The cap in
the policy does not change. The reset is a row in `cap_resets` (the cap, the
project's repository for a project cap, the time, the human's login and the
count at the press), and every expression that counts spend against a cap
counts the ledger rows booked since the newest reset in the cap's UTC
period, so the gateway, factoryd and the console count alike. A late
settlement of a task that finished before the reset stays out of the new
count, and so does a negative one of a task that booked spend before the
reset, so the new count never falls below the spend since the press and a
reset never gives more than one cap's worth. A reset names the newest reset
its panel showed, and a press on a count that another human reset since is
refused with the name and the time of that reset. The day cap, the premium
cap and the factory's month cap need a human who writes the factory's code, a
project's month cap one of the project's approvers. The press is a console
form behind a human's session and its CSRF token: the chat, the MCP door and
the ladder's rungs have no tool for it, and a test fails any agent tool
whose name holds "reset" but the board filter's. A reset wakes every card
that waits on a cap, as a policy load does: every card that has not ended
and has a live day, month or project cap case, whichever rung holds the
case, so a wait a rung holds ends at the reset and never reaches the human
with a cap that no longer binds. Before a case reaches the human, and before
the ask attempt (5.7) starts on it, factoryd checks the case's cause once
more with the rules that need no model, so a case whose cause went while a
rung held it closes there with its reason. A wait whose refusal came
under the policy in force resumes once a reset of its cap followed the
refusal. The month alarm counts from the reset too: a reset closes the
month cap's card, and each count gets its own 50, 80 and 100 percent alerts.
The strip shows ↺ on a cap whose count was reset, the panel names who reset
it, when, and the spend before and in all, and the costs page lists the
resets of its window. LiteLLM's backstop counts the whole month and no reset
passes it. The premium cap stops no card, so its reset wakes none:
premium calls ran on `big` at the cap and run on premium again after it. Each
row of the panel's Spend section names the moment its count resets by itself,
and the backstop's row takes that moment from LiteLLM.

**The premium cap**. `budget.premium_month_eur` caps the calls on
the `premium` class in the UTC calendar month: its ledger rows since the 1st
(an agent's ref `premium`, factoryd's `<purpose>/premium`) plus its outstanding
holds, read under the same advisory lock. A premium call takes the smallest of
its headrooms. If the premium headroom is the smallest and cannot fit the
call's whole output, the gateway serves the call on `big` instead, under the
ref of `big`, and the audit row's reason names the premium cap and "served
on big". If `big` cannot fit it either, the refusal is `big`'s and its
reason names both. A premium call never runs
with an output limit the premium cap cut short, since a reasoning model at
maximum effort can spend a short limit before it answers. The audit row gives the reason. The console's status strip and
its Spend panel show the month's premium spend against the cap while the key
is set, and the chat's `policy` read names the cap. Absent or 0, premium has
no cap of its own.

Caps hold on the call itself. LiteLLM checks a key's
`max_budget` only before a call, so one call can run past it: in a proof, a
supervisor call on a key capped at 0.0007 EUR cost 0.028 EUR. So the gateway
prices each call's worst case from LiteLLM's `/model/info`, with every
per-token rate, tier and cache rate. An OpenAI deployment's rates no gateway
call reaches are left out: the service tiers and the batch API, the 12-hour
cache, web search, and the regional uplift of a deployment without
`data_residency`. The gateway refuses the request options that reach them
(`service_tier`, `prompt_cache_retention`, `web_search_options`). LiteLLM's
entry for `gpt-6.1-sol` carried all of them; `gpt-6.2-sol`, since 2026-11-29,
is pinned in the release instead, LiteLLM 1.108.17 listing no entry for it,
and on the `openai/` route the
uplift multiplier and the per-query search price would otherwise leave the
alias unpriced. The OpenAI
project must stay on the default service tier, since a project whose default
is priority or flex bills at a rate no hold counts. It clamps the output-token limit so that
the worst case fits the free headroom of the task and the day. It takes a
`holds` row for that amount under a Postgres advisory lock before it calls,
which closes the race between concurrent calls. After the call it books the
real cost, or the whole hold when the cost is unknown. Five concurrent calls
on a task with room for one gave one 200 and four 402s. The supervisor, the
model review, tool calls and commissioned resources take holds in the same
table. LiteLLM's `fail_closed_budget_enforcement` and the per-key
`max_budget` stay the backstop.

The worst case for a call's input was its request body's bytes, each
priced as an uncached token. On the factory's own code that bound refused
calls whose real cost had headroom. Stage 16's 402 text "at most N input
tokens" carried N as the body's bytes plus 64, from 257,335 to 491,845,
while the call before the largest refusal carried 141,907 prompt tokens,
141,312 of them cached. Since Stage 17 the hold calibrates from the task's
earlier call on the same ref: tokens = bytes x its prompt
tokens / its bytes, up to its prompt tokens at the cache-read price and the
rest at the input price, plus 25 percent. A first call keeps the byte
bound. A missing cache-read price falls back to the input price. An
underestimate is bounded per call in flight, and `max_budget` stays the
backstop. The review recomputed one hold by hand: 139,218.75 tokens and
0.02190103125 EUR held, where the byte bound of a first call holds 0.154644
EUR against a booking of 0.007818.

A real cost above its hold is booked in full and flagged `allowed_over_hold`
in the audit. The cap then holds by refusing the next call. A
call cut mid-flight, because the issue closed or the session stopped, books
its whole hold and is never reconciled downward. LiteLLM's figure
for a cut stream is no upper bound of the provider's charge: a GLM call logged
0 completion tokens after it had reasoned. So a stopped task's total errs high
by at most one hold per cut call. The Stage 9 exit test measured what that
costs: a review cut by its gate bound booked its hold of 0.1447 EUR twice on
one task, and a redirect's cut session booked its hold on another, so those
two tasks' ledgers stood at 0.4767 EUR against LiteLLM's 0.2751 and 0.2058
against 0.1404, while five other tasks matched LiteLLM to the digit.
Sebastian ruled the settlement lowers a cut call to LiteLLM's figure after
the settle window (above), so the hold is the charge only while
the window runs. A hold that no call ever closed, because a restart cut
the caller, is booked by the hold sweep; since Stage 10 the sweep writes the
call's audit row too (backlog 74), after the security audit's call on one
task died with a roll's gateway restart and left LiteLLM's log one row
longer than the audit.

Every booking is a row in the append-only `ledger` table, of kind `model`,
`tool`, `resource`, `settlement` or `standing`, with its UTC day. A standing
resource's hours (5.5) book under `standing:<repository>`, add no task
spend and take nothing from the day's headroom. factoryd serves the sums
per task and per day at `GET /costs`, and the console shows them. With Task
71, each task's total also lists its lines by kind and ref, so the review
reads as `model review/review-frontier`.

Since Stage 17 a model call's row carries its prompt, cached and output
tokens and its request body's bytes (`prompt_tokens`, `cached_tokens`,
`output_tokens`, `body_bytes`), and the `card` and `session` reads turn
them into a cost line (5.7). The booking was right before: the gateway
books LiteLLM's own cost, cached tokens at the cache-read price, and the
ledger rows checked equal their LiteLLM spend log rows.

Stage 15 added two refs (5.7): the project agent's calls book
under `operator` and the pulse's under `pulse`. C20 (2026-10-17) removed the
pulse and its ref. The agent's calls book on the project's
chat task of the month, `t-chat-<name>-<yyyy-mm>` (kind `chat`, no card and
no workflow), whose budget is `chat.monthly_eur`, so one figure caps them.
The design had them outside any task. The chat task carries the project's
repository, so its spend counts in the project's month and in the status
line's figure.

Tool calls reach the gateway's `/mcp` endpoint, an MCP server over stateless
streamable HTTP. It offers `web_scrape` and `web_search` (Firecrawl),
`replicate_predict`, `fal_run`, `escalate` (6.6) and the
commissioning tools (5.5). Since 2026-11-27 no step's profile names
`replicate_predict`, `fal_run` or the six commissioning tools, so no
session is offered them (5.3). They stay in the gateway, and a step that
needs them lists them in its profile. A paid call takes a hold for its worst case, calls
the provider without the agent's cancel, so a disconnect cannot cut a billed
call, and books the real cost: Firecrawl's `creditsUsed` times the credit
price, Replicate's `predict_time` times the hardware rate, and fal's price per
request or per megapixel from its pricing API. A call whose cost the gateway
cannot bound is refused before it runs: a Replicate model without a hardware
mapping, or a fal unit other than requests and megapixels. For megapixel fal
endpoints the input keys are an allowlist, and any other key is refused
before the hold. Every admitted tool call writes a ledger row,
at 0 EUR too, because those rows count the requests against `max_requests`.

### 5.5 Cloud-resource commissioning

Agents may need a server, with a database or a service on it, for a task.
They get it through gateway tools, never through a provider key. As built in
Stage 7, the tools are `cloud_prices`, `commission_server`, `list_resources`,
`release_resource`, `ssh_certificate` and `resource_request_status`, and
Hetzner is the first provider. A sandbox commissioned a cx23 and logged in to
it over SSH in the live proof. No step is offered these tools today (5.4).

- **A separate provider project.** Agent resources live in their own Hetzner
  project. Only the gateway holds its API token, and factoryd never gets it.
  Hetzner tokens cannot be scoped below a project, so the gateway calls the
  API itself instead of handing out credentials. The cluster's own project
  and the CI project (7.1) stay out of agent reach.
- **Servers and volumes, no buckets.** The standard envelope covers servers
  with their IPv4 and volumes. Hetzner's Cloud API has no bucket
  endpoint, and an Object Storage key reaches every bucket of its project, so
  a per-task bucket would put a shared key in the agent's reach. Buckets join
  when Hetzner offers bucket-scoped credentials, or behind a gateway S3 proxy.
  Until then a task that needs a bucket asks a human.
- **An envelope per project.** The policy's `envelope_default` holds a
  monthly euro cap, the allowed server types, a maximum count, a maximum lease
  and a maximum volume size. Today it is 10 EUR a month, cx23 and cx33, two
  servers, four hours and 20 GB. Since Stage 9 a project's envelope is a
  block of its file (5.1), `envelope_default` when the file names none, and
  a change is a commit; the `envelopes` table and its console form are
  gone (Task 73). Each task draws from the envelope under its own cap. The
  provider's own quota can still refuse a type the envelope lists: the agent
  project refused a cx43 on its shared-core limit.
- **Two resource kinds, one envelope, one process** (built in Task 65). A `task` resource is what the rest of this section describes:
  leased, requested by an agent through the gateway, booked to the task and
  the project's monthly pool. A `standing` resource is a project's
  environment: no lease, requested by the project's registration or a human
  in the console, never by an agent session, and shown as a fixed monthly
  line. Each kind has its own monthly euros, server types and maximum count
  in the envelope, a human changes them at any time, and a request beyond
  them is an approval card. The column `lifetime` on `cloud_resources` holds
  `lease` or `standing`. The collector skips standing rows unless a human
  released them, `release_resource` refuses a standing server, and agents
  get no SSH and no egress to standing servers by default: they read
  telemetry and logs. The same split holds inside the cluster: sandbox
  limits for task work, the project's namespace quota for standing
  environments. The standing path through registration is not built, since
  no project needs one yet, and the demo app runs in the cluster.
- **More needs a human.** A request beyond the envelope writes an
  `approval_requests` row of kind `resource` and answers the
  agent "pending human approval", which it polls with
  `resource_request_status`. The console card shows the server type, the
  purpose, the lease, the cost per month, the reservation and what the
  request exceeds. Approval for the task admits one commission of that spec
  or a smaller one. Through Stage 8 an approval for the project widened the
  envelope just enough; since Stage 9 that is a commit to the project's
  file. An approval covers only the limits it was granted for, so a count exceeded
  later needs a new request. A task has at most three pending requests.
- **Registry first.** Before any create, the gateway writes the hold and a
  registry row for the firewall, the server and any volume in one
  transaction: task, project, session, type, size, purpose and lease expiry.
  The provider resources carry the labels `factory=agent`, `task`, `project`
  and `resource=<row id>`. The gateway creates the firewall, then the server
  (Debian 12, IPv4 only), then the volume. A failed create releases what it
  made, and a create whose answer was lost is found by its label. The console
  lists every resource by project and task with its cost so far.
- **Leases end orphans.** The agent picks the lease in minutes, within the
  envelope's maximum. Task completion deletes the task's resources. If the
  agent or factoryd dies, the lease still ends and the collector deletes the
  resource. It deletes at the last tick before the lease ends, so a lease of
  N started hours never bills hour N+1. A lease therefore ends
  up to 2.5 minutes early. A human can make a resource standing, for
  example a staging database, within the envelope's standing block, and it
  then counts against the project's standing line without a lease. A human
  can also release it early.
- **The collector trusts the registry.** It runs in the gateway every 2
  minutes. It deletes expired leases and the resources of finished tasks,
  deletes every server, firewall and volume the registry does not know,
  deletes primary IPs no server holds, and marks a row vanished only after a
  direct 404. The worst-case orphan cost is one lease length times the
  resource's hourly price. An interlock guards the wipe: a pass
  deletes nothing and logs loudly when a listed server has a cluster node's
  public IPv4, or when anything listed carries another project's `factory`
  label. Either means the token opens the wrong project. A hand-made,
  unlabelled server is still deleted. The CI project's collector (7.1) runs
  the same code. The collector is the one decider on a build machine:
  factoryd's stop or start takes none, so a job's runner pod runs on through
  a roll, and the next factoryd's collector ends the machine by the same
  rules. It deletes a server the provider lists `off` too.
- **Reachability and access.** factoryd reads the live leases every 10
  seconds and adds each server's address on port 22 to the task's egress
  policy. It drops the address at the same cutoff the collector uses. The
  server's firewall admits SSH only from the cluster nodes, whose public IPv4s
  come from the infra-owned ConfigMap `cluster-facts`. Its
  outbound is tcp 53, 80 and 443 and udp 53 to anywhere. The
  server is the task's own machine, holds no factory credential, and is
  bounded by its lease, the envelope and the task's euro cap. So an agent can
  move data out through its server for the length of the lease, which is
  accepted. A name-allowlisting egress proxy is the named upgrade.
- **Certificates, not keys.** Servers trust the SSH certificate authority in
  OpenBao, `ssh-client-signer`. cloud-init sets no authorised keys and no
  password, and removes the expired root password Hetzner emails. The gateway
  signs the agent's public key through Kubernetes auth with a sign-only
  policy. A certificate lasts 30 minutes at most and ends at the lease cutoff, 210 s
  before the lease end, when the egress rule goes too.
  Its principal is `resource-<row id>`, and cloud-init writes exactly that
  principal into the root user's `AuthorizedPrincipalsFile`, so a certificate
  opens one server only. OpenBao 2.6.3 cannot restrict
  principals by prefix, so the role admits any principal, with the default
  `unassigned`, which no server lists. The binding is each server's
  principals file plus the gateway, which signs only for the task's own
  servers. Proven live on 2026-09-28 from a task's own sandbox: the other
  server's certificate got "Certificate does not contain an authorized
  principal", and a server with a volume had both provider deletes issued
  103 s and 88 s before the lease end.
- **Cost comes from the provider's price list.** Each connector reads its
  provider's price catalogue through the API. Hetzner's is one call,
  `GET /v1/pricing`, cached for an hour, and it prices every resource type
  they sell: server types per location, primary and floating IPs, volumes and
  snapshots per GB and month, load balancers, backups and traffic (verified
  2026-09-27). Before a create, the gateway reserves the started hours of the
  lease times the hourly price of the server with its IPv4 plus the volume. A
  cx23 costs 0.0088 EUR per hour and its IPv4 0.0008, so a one-hour cx23
  reserves 0.0096 EUR. The reservation is one `resource` hold, taken under the
  headroom lock with the task, day and month checks. The collector books each
  started hour as a `resource` ledger row and takes it off the hold. An
  overrun is booked in full and flagged, as in 5.4. When the commission
  closes, the rest of the hold is dropped. Resources priced by usage
  (functions, traffic, requests) are not known up front: a later connector
  gives them an estimate cap in the envelope and reconciles it against the
  provider's billing or usage API afterwards. DigitalOcean, AWS and GCP all
  publish price lists through their APIs (sizes, the Price List API, the
  Cloud Billing Catalog), so the same connector shape fits them later.

### 5.6 The console board

The console shows a kanban board. Forgejo has kanban boards in its web
interface, but a card's column is its own record, not a view of the issue's
state: closing or labelling an issue leaves the card where it is (open
requests forgejo#773 and #4462), and the REST API has no endpoint that adds
an issue to a board or moves a card (checked against the swagger of a
16.0 instance on 2026-09-27: no project paths, no project field on issue
create or edit). Only a person dragging in the browser moves a card.
Forgejo has no plugin system either. Its only customisation is template
overrides, which the project documents as unsupported and likely to break
on any update, or a source patch, which means our own fork and build on
every security release. The upstream projects API is under way: its
groundwork merged on 2026-09-19 (forgejo#13700), the endpoints follow in
later pull requests with no date. So the console, a web application we
build anyway, draws the board itself from factoryd's task table. When the
Forgejo API lands, factoryd mirrors columns onto a Forgejo project the same
way it mirrors state onto labels today, and both boards show the same
picture:

- **Agent lane.** One card per task, in columns derived from factoryd task
  states: queued, running, waiting on a human, in review, done, failed.
  Cards move by themselves.
- **Human lane.** Approvals, escalations, and tasks a human files for
  themself. Closing a card or pressing approve signals the waiting workflow.
  A merge approval first submits an APPROVED review as the human, then
  signals (7).
- **New task.** The button files a Forgejo issue labelled `agent` or
  `human`. Every task is an issue, including those raised by SigNoz alerts
  and escalations, so there is one record with its discussion. factoryd
  mirrors task state onto issue labels through the issues API, so Forgejo's
  own issue list shows the same picture.

Built in Stage 7, at `console.aisoftwarefactory.world`. factoryd serves the
console on its own port, 8090, behind the Gateway, with `html/template` and
htmx 2.0.11, vendored and pinned by its sha256. The pages are the board with
both lanes and the approval cards, `/resources` with the commissioned
resources and the envelopes, `/costs` and `/policy`. The board polls every 3
seconds since Stage 12, so a human can watch a run live (Task 107, the round's first lane task); it polled every 10 before, and the
event stream replaced the poll (below). It reads only
Postgres, never the timelines in S3. It showed at most 300 tasks until
2026-10-15. Since then it reads the open cards whole and each column of
finished cards a page of 50 at a time: the next page loads when the
viewer scrolls to the column's end or presses Load more. A page follows
the last card's arrival (its finish stamp, else its filing) and id, so a
card that finishes between two pages neither repeats nor pushes one off.

Added in Stage 8 (Tasks 61, 65, 67):

- **Where a task stands.** The task row carries its current `gate` and
  `gate_since`, set by the `GateWatch` worker interceptor at each gate
  activity's start from Temporal's first scheduled time, so a retry keeps
  it. A card reads, for example, "2 h 5 min in all" and "checks for 25
  min". The timeline page opens with a gates table: gate, attempt, start,
  duration, outcome and a meter bar, with a row per CI job from the checks
  step, and the open gate shows "open for N min". Every step that ends a
  gate carries `started`, the approval wait included, whichever way it
  ends: an approval, a change request, a merge in Forgejo, or a close.
- **`/alerts`.** The newest 200 alerts (8), with the supervisor's action,
  diagnosis and recommendation for machine alerts. An open escalation has
  two buttons, "real problem" and "noise", on this page and on the board's
  escalation card, and only approvers may press them.
- **`/projects`.** Every project with its merge rule, notify list,
  namespaces, quota, both envelope blocks and its standing monthly line.
  Through Stage 8 approvers registered a project and edited its merge
  rule, notify list and quota here. Since Stage 9 the page is read-only
  (below).
- **The card's recommendation** (Task 66, rolled 2026-09-28). The approval card
  shows the review's verdict, the agent's recommendation and a "Why a
  human" line with every unmet `auto` condition (7).

Changed in Stage 9 (Tasks 72 to 75, 81):

- **Settings read-only.** `/policy` shows the commit in force, the
  workflow's stages and the projects, and `/projects` and `/resources` show
  the settings, each linked to its file at that commit. The
  settings forms, registration and the project-wide envelope approval are
  gone: a change is a commit. The new-task form picks among the projects
  with `agents: coder`, and login admits the writers of the project whose
  file lists factoryd's namespace.
- **The card** lists every earlier review with its verdict, summary and
  findings beside the current one (7). A card opened at the session cap
  reads the cap line, the last reason and one line per finding so far.
- **Roll cards.** A roll task stands in the human lane until its card
  opens (7). The approve button is the only door to a merge: a review
  submitted in Forgejo is recorded as evidence and signals nothing,
  which the first roll found when an approval made through the API
  merged nothing.

Changed in Stage 10 (Tasks 85, 86): the card has a "Security audit"
section beside the reviews, with the verdict, the model and the deployment
that answered and one line per finding (item, file and line, why), and
its "why a human" list names an audit finding and a review without a
verdict; the card no longer says a pull request "passed its gates" when a
finding put it there.

Changed in Stage 11 (Tasks 103, 104): the board's columns are the lanes of
the shown projects' processes in the fixed order backlog, plan, ready, then
Running, Waiting on a human, Waiting on the author, In review, Done, Failed
and Closed, with a filter per project and a lane badge on every card. A
backlog card has one button per starting lane the viewer may use, and drag
and drop submits the same form, so the board works by keyboard as by mouse.
The move adds the lane label with the human's token, and intake judges it
(5.1). The new-task form has a lane select. The plan card shows the plan's
table with "Accept plan" (approvers, and a stale revision answers 409),
"Request changes" and "Reject", and since Stage 16 the plan's open
questions with a button per choice over a disabled "Accept plan". It then
stays in Done with its children and "Start plan (n in backlog)". A child
reads `part of plan #n` and `waiting on #3, #5`. `/projects/new` and the
status panel are in 5.1. Three acts of the exit test still went outside the
console: two closes, since the card had no close button then, and one
comment into a running session.

Changed in Stage 12 (Tasks 109, 112): the new-project panel has no
password field and no register button, since the reconcile registers
(5.1); a writer's "Request changes" on a card at the last attempt or a cap
is the answer that grants the extra session, and the one cap card is the
only other card a cap opens (5.1). The card had no close button until Stage
16: in the round the human closed #348, an alert answered as noise, through
Forgejo's API. A card's close is "End the card", an answer on its opened
card (5.9), and a finished card offers no button. The chat's `close` runs
the same action (5.7).

Changed by roadmap 225 (2026-10-29): the board shows status only, in
four columns, Needs you, Queued, In progress and Done, and no other view.
No card carries a lane badge, a move button or a drag target. The plan
card has neither "Accept plan" nor "Reject": it asks only while a revision
waits for answers, each question and each hold-out on a page of its own
(5.9), and a done plan lists its children without "Start plan". The
card's stage word comes from its track and status: planning, building,
verifying, queued or waiting on you.
Needs you holds every card whose next actor is a person, a card that waits
on its author included, for every viewer. Done holds the cards that ended
in the last seven days, newest first, the human lane's cards beside the
agents' cards, so a card that leaves Needs you stands at the top of Done
with why it ended (C51). The new-task form's track select
offers direct, the default, plan and human.

A plan of more than one stage stands its stages on the board as ghosts
at the foot of their columns, a view of the newest revision with no
button: a stage ahead under Queued with its summary and `not planned
yet`, the running stage under In progress with its cards done, and a done
stage under Done. The running stage's own cards are real cards. The plan
card's drawer lists the stages, the running one marked `(now)`, and its
plan fold holds the plan's account, a row per stage to the cent and the
total.

- **Login.** Forgejo OAuth2, the authorisation code flow with PKCE (S256), a
  confidential client and an explicit scope list: `read:user`,
  `write:repository`, `write:issue`. Forgejo enforces requested scopes, and an
  unscoped token reaches everything, admin included, so the list is always
  explicit. The login state and the PKCE verifier travel in a `__Host-`
  cookie signed with HMAC-SHA256, so an anonymous `/login` keeps no state on
  the server. The human's tokens stay in factoryd and never reach the
  browser.
  Since Stage 17 the login sessions live in the table `console_sessions`
  (roadmap 164): the session id as a SHA-256 hash, the login,
  the CSRF token, the created and last-seen times, and the member's
  Forgejo access and refresh tokens, sealed with AES-256-GCM under a key
  derived from the console's session key, with the id hash as additional
  data. The cookie is unchanged. An expired row is refused and deleted,
  logout deletes the row, and a store error answers 503 and keeps the
  stream. A token refresh reads the row again first, since Forgejo
  invalidates a refresh token on use and two requests with one cookie
  would otherwise both refresh with it. So a roll no longer logs a member
  out. The lane probe built it, and a controller follow-up fixed the
  refresh. Live in Stage 17 (09:01Z): after roll #486 restarted factoryd,
  a cookie from a login before the roll got 200 on `/` and `/board`
  without a new login, and the same requests without it got 303 to
  `/login`.
- **Who gets in.** Only users with write access or more on the repository,
  checked at login and again on every request. factoryd caches
  the writer list for a minute and shares one fetch between requests. When
  Forgejo fails, the last list serves for up to 5 minutes, then the console
  answers 503. Since Stage 16 the writers of any project get in and see
  only their projects (5.7).
- **A second door: the chat token.** A human's own agent, Claude Code for
  one, reaches the project chat on `/mcp` with a bearer token. A human makes
  the token in a browser on `/notifications`, under Tokens: the project, a
  name, a lifetime of 7, 30 or 90 days (the form preselects 30, and a POST
  without a lifetime is refused) and a Forgejo access token of their own with
  the three login scopes, `read:user`, `write:repository` and `write:issue`.
  A human who writes no project sees "You write no project, so you can make
  no chat token." in place of the form. The console refuses a Forgejo token
  that is not the human's, and one that Forgejo lets read the admin or the
  notification API. It also proves `write:issue` and `write:repository` with
  POSTs on the chosen project's repository whose body cannot decode, so
  Forgejo files nothing. Status 422 means the scope is held, and 403 means it
  is missing, which the refusal names. A 2xx or any other answer refuses the
  token. Live Forgejo 17.0.1
  statuses get checked after the build. The console seals the accepted token
  like a session's. The bearer is `sfc_` and 32 random bytes in base64url. The
  page shows it once, with the ready line, and the table keeps only its
  SHA-256:
  `claude mcp add --transport http factory-<project> <console URL>/mcp --header "Authorization: Bearer <token>"`.
  On every request the console hashes the bearer. An unknown, expired or
  revoked token gets 401 with one message for all three. A token whose project
  is gone gets 401. A human who no longer writes the project gets 403. Then the
  request runs as a session of the human, with the sealed Forgejo token as its
  access token and no refresh token. That session is never refreshed, and it
  is not the bot's `fixed` session, so every access check, approver rule and
  Forgejo write works as it does in the browser, under the human's name. A
  turn that runs when its token is revoked finishes. The next request is
  refused. `/mcp` needs no CSRF token, since a browser never sends a bearer on
  its own, and a cookie on `/mcp` is ignored. No chat tool makes, lists or
  revokes a token. Only a human in a browser does, and both acts are events.
- **Who authorises spend.** Resource approval, envelope edits, promotion and
  the merge approve button need a user on the policy's `approvers` list. Other writers see the cards without those buttons, and a POST
  gets 403. Deny, request changes, reject and release stay open to every
  writer. The first design named Forgejo's approvals whitelist on `main` as
  the list, but only a repository admin can read branch protections, and
  factoryd holds no admin token. So the list lives in policy, versioned in
  Git with the rest, and Forgejo's whitelist stays the merge authority. When
  the two disagree, Forgejo refuses the merge and the card shows why. Since
  Stage 16 a project file's `approvers:` replaces the policy's list for that
  project, and registration sets the project's whitelist from it (5.7).
  Since 2026-11-27 a risk class may name approvers of its own. A pull
  request of such a class merges only on the approval of a human on both
  lists, whichever door the approval takes. Class `prompts` names
  Sebastian alone (7).
- **Actions run as the human.** A new task, an escalation answer, a review
  and a rejection go to Forgejo through the human's own token, so Forgejo
  records the human as their author.
- **Hardening.** A CSRF token on every POST, a Content Security Policy,
  `Strict-Transport-Security`, server timeouts, and fixed error sentences
  that log the detail instead of showing it. Forgejo has no token revocation
  API, so a refused login's tokens lapse within their hour.

Stage 15's project screen (5.7, built) superseded this board's layout:
the columns beside the chat are the one board, and no full-width view
remains.
[board/proposal-v2.md](board/proposal-v2.md) is the board's spec from then
on, and [board/proposal-v1.md](board/proposal-v1.md) stays as the record
the click dummy implemented. Since 2026-10-18 the card drawer carries the
door to the card's own chat thread (5.7).

### 5.7 The project screen and the project agent

Designed on 2026-10-10 for Stage 15 and built on
2026-10-11, except members, approvers per project and
GitHub import and export. The exit test passed the same day. Stage 16
built members, approvers per project and GitHub import
and export the same day and made the chat the window (below). Stage 17
built the screen's open points on 2026-10-12 and
closed most of what Stage 16 left open (below). Where the
build differs from the design, the paragraph says so. The design baseline
is Sebastian's conversation on the human's side of the factory,
[ai-software-factory-ux-conversation.md](ai-software-factory-ux-conversation.md),
with his three answers of the same day, and the screen's visual spec is
[board/proposal-v2.md](board/proposal-v2.md).

The human's tool is one screen per project. It never creates
or manages projects, and anyone who steers a project, Sebastian or an
invited member, gets the same screen. Three principles from the
conversation hold across it. The board state is the truth, the event log is
the history, and the chat is an operator over both. Anything a human can do
by hand on the screen can be said in the chat, and the objects stay visible
and operable without the chat. Normal states whisper, exceptional states
speak. A fourth holds for the agent behind the chat: it operates the
factory and never does the work. It reads, explains, files cards, moves,
answers, steers and approves. It runs no code, and work that needs a
sandbox becomes a card.

**Four parts, one job each.**

- **Status line**: what is the state. Per project, quantitative and always
  there: the project's state (working, waiting on you, idle, paused), the
  cards working, the cards and the chat's open asks that need you, spend
  against the project's monthly cap, and the GitHub mirror's state. An ask
  is a question with choices that the project agent puts to one human in a
  thread. Each figure opens its page: the costs, the needs-you list, the
  mirror panel. While an ask waits on the viewer, the needs-you figure
  opens the thread of the newest open ask. Built: the state word is
  "waiting on you" whenever a card waits on a human or an ask waits on the
  viewer, else "working" while a card runs, else "idle", and the project
  agent's snapshot reads the same line. The spend is the project's ledger
  spend in the UTC month against the project file's month cap, else the
  policy's. Stage 16
  added a Waiting count, where a card waiting on the provider counts, and
  "GitHub: <state>" at the end for a project with an export, which the
  registrar refreshes each minute.
  Since Stage 17 the status line spans both columns, the board's and the
  chat's, and for a project in pull request mode it counts the open GitHub
  pull requests, live "GitHub: 0 open pull requests".
- **Board**: what work exists and where it is. Four columns in the split
  view (below), each card the small card of C46: one paragraph of the
  title and the why line, and one foot line with the state, the place and
  the number (5.9). A card shows no spend until 80 percent of its budget,
  then the mark "⚠ near its budget" in words, never colour alone. Built
  with one project at a time, and the human lane (approvals, escalations,
  human tasks) folds into Needs you, where every item is a card with one
  ask.
- **Chat**: ask or change anything. The right half of the screen holds the
  project agent's conversation: streaming replies, tool calls as collapsed
  blocks with their arguments and duration, proposals as a list of changes
  with a Do-it button when a tool needs an OK, "applied" lines with undo
  where an undo exists. The conversation persists per project and per member. On a
  narrow screen the chat and the board become two tabs. Built at 36 percent
  of the width from 1200 px, two tabs below. A tool block shows the
  result's first line, a proposal has Do it and Skip, and `#n` in a reply
  opens the card's drawer. Since Stage 16 "New conversation" starts
  afresh, and the old conversations stay readable but not writable. Until
  Stage 17 the input waited while a turn streamed. Stage 17 held the
  member's next messages in an editable queue under the input. Since
  2026-10-22 a message sent while a turn runs goes into the chat at once,
  marked "not read yet". The turn reads it at its next model call, after
  the tool call in flight, and the mark turns to "✓ read by the agent".
  The turn answers below it. A turn that takes no messages, such as
  `/compact`, leaves the message queued for its own turn. A pulsing
  "thinking" mark ends a message whose turn is in flight, and a run of
  tool calls shows its newest call, the earlier ones folded behind one
  line (C35).
  Since 2026-10-18 a wake turn is one row with an expand, its fold the
  wake's first line, the whole turn behind the fold (below).
- **Card drawer**: everything about one piece of work. It opens beside the
  board at 40 to 50 percent of the width, with the tabs Overview, Session,
  Activity, Files and Receipt. Overview is the opened card of C46: the
  head, the ask block, the hold's acts (C50), the summary and closed
  folds (5.9). Session is the
  default tab on a running card: the newest session's agent text and the
  messages a human sent it. factoryd publishes a running session's agent
  text as `session_said` on the event bus, to the project's writers only,
  with a 16-event buffer that never blocks, and never stores it. The tab
  reloads on a reconnect and when the session ends. It has no message box:
  a human writes to a running session through "Tell the running session"
  under the opened card's Other actions, which posts the card's answer
  route with the action `steer` and runs `doSteer` with the chat's token
  scrub, as the chat's `tell_card` does for a running card. Other actions also holds the door
  to the card's own thread, "Talk about this card" (below). The Session
  tab keeps its meaning, the worker session's transcript, not the
  conversation about the card. Receipt shows a merged card's stored
  receipt.

**One event per act.** Every console action records one event, with the
field `via` saying whether a button or the chat made it. The project's
events are one feed at one endpoint, and SSE carries them to the board, so the live badge replaces the 3-second poll. The pulse
refreshed on events too, until C20 (2026-10-17) removed it. Built as the `events` table, with `via` one of
`button`, `chat`, `webhook` and `factoryd`, the feed at
`GET /projects/{name}/events` and the stream at its `/stream`, which
replays from Last-Event-ID. Stage 15 ran a 30 s poll beside the stream for
the counters, 3 s when the stream failed. Since Stage 17 no client timer
runs. The stream's server heartbeat every 25 s reads the
counters and sends a board event when a card's fingerprint (the stale
ring, a provider wait, the checks, the minute ages) changes, and a reconnect reads the board once. A writer's stream reads the
board at the heartbeat, and a reader's stream carries no event rows.
Since 2026-10-20 the heartbeat is the event `ping`, which the stream also
sends when it opens. Its data is the console's build, a hash of the
templates and the static files. The page reopens a stream that is closed or
silent for over a minute when the tab comes back to the front, when the
network comes back and when the browser restores the page from its
back-forward cache. A stream that a refused connect closed reads the board
after 5 s and opens anew. An ended session answers that read with the login
page, which htmx follows. A page whose build differs from the ping's reloads
itself once the tab is hidden, if nothing on it is typed or streaming. The
board's own failed reads flash nothing, and a member's action that the
router answers in a roll's gap flashes that the factory restarts. The
streams end when the console's server shuts down: Cilium's Envoy keeps
sending to the stopping pod while no other pod is ready, and its closed
listener refused those connects for the 5 s the streams held the shutdown
open. Live,
a 156 s network trace of a board held one EventSource and no request after
0.4 s. Stage 15's build added event kinds: `task_status` on every status or gate
change, `question_asked`, `card_commented`, `comment_deleted`,
`card_steered`, and `pulse` and `pulse_computing`. C20 (2026-10-17) stopped
writing the last two. Their old rows stay in the trail, out of the
feed and the agent's context. Stage 17 added `session_said`, on the bus
only, and `card_steered` carries the steer's text.

**The columns are a view**. Each column is a fixed group of
the task states the factory already has, not a new state machine:

| Column | States |
|---|---|
| Needs you | waiting on a human (approvals, questions, plan acceptance), and waiting on the author when the viewer is the author |
| Queued | backlog, queued, waiting on dependencies |
| In progress | running, closing, and in review (checks, gates, model review, merge queue) |
| Done | done, failed, closed |

The process's lanes (backlog, plan, ready, or whatever a process file
composes) do not pick the column. A plan card whose planner runs is
In progress, and a plan that waits for acceptance is Needs you. The fine
state (waiting on the author, failed, closed, retrying, stale) is a word in
the card's foot line (C46). Processes stay
configurable where they were: a process composes its lanes in YAML,
and the state machine stays the factory's. If a process ever needs another
grouping, the grouping becomes a block in its process file, with these four
as the default. Buttons stay the state machine, and drag stays for lane starts
only.

Since roadmap 225 (2026-10-29) the lanes are gone (5.1). A plan with open
questions is Needs you, and a plan with none files its cards without a
wait. A card that waits on its author is Needs you for every viewer. No
drag remains.

**Inline answers.** An agent's question carries structured choices, and
its card renders them through the face register (5.9): the suggested
answer as the small card's one button, every answer with its effect line
on the opened card. The gateway's `escalate` tool takes 2 to 5 choices of
1 to 60 characters and an optional `choice`, the one the agent recommends.
The gateway refuses a choice that the writing guide's check faults or that
speaks in the first person, so the agent writes it again, and factoryd
drops a list it cannot offer and keeps the question. Every question
records a `question_asked` event.

**Every human card asks** (Sebastian, 2026-10-20). Every card that
waits on a human holds an open case, and its face is its kind's entry in
the face register (5.9). A human card is filed by one of two filers,
`EscalateToHuman` and `fileHumanTask`, and no other, and the store files
the card and its ask in one transaction, so the case opens at filing.
Alerts on a project without agents or with the capacity label, a refused
roll, a lost runner, a rejected config commit, the month cap, a routine
that files to a human, an issue filed into the human lane, and a queued
card moved there because its project runs no agents each have a question
builder. It writes the ask, what the factory saw with its numbers, what
waits on the card, and what the factory checks once a human says the work
is done. A human's work card asks its instruction, such as "Change two
lines in the runner's build files", and answers "I did it", "Have the
factory do it" where the project runs agents, "Not now", and on a plan's
card "I cannot do this", which returns the card to its planner with the
human's note.
A card that waits for its issue's author asks the agent's question with
"Answer in my words", "Not now" and "End the card". One route answers a
card from the board, the inbox and the chat's `answer` tool. A chat or
agent choice carries the value `say:` plus its label, so no label can
fire a factory control value. The chat's `escalate` tool takes the ask,
its why line, the info, the recommendation, the recommended `choice` and 2
to 5 choices, and its ask passes the brief's door as an ask (5.9).

**Where the project agent runs**. Two shapes were weighed:

| | Shape | Cost | Fit |
|---|---|---|---|
| A | A loop inside factoryd. The console starts one agent turn per human message: the gateway's model call with a tool list, the tools run in-process against the console's own actions, the reply streamed to the browser over SSE. No pod, no sandbox, no task identity | One more code path in factoryd | Every tool is a console action |
| B | A worker session with an MCP tool server for the board. The chat becomes a task whose harness (opencode in a gVisor pod) gets the board as tools. It reuses the harness, the chat panel and the events, and could run code one day | A pod per conversation, a task identity and budget per chat, the human's identity proxied, more latency | Only when the agent should execute code, which the principle above rules out |

A is chosen (Sebastian, 2026-10-10). The agent runs no code, so it needs no
sandbox. B stays the escape hatch if it ever needs one. Built as A, with
one difference: the calls bill the project's chat task of the month (5.4),
a task with no card, no workflow and no pod. The gateway admits the
purpose `operator` for that task's capability `chat` only. A turn makes at
most 8 model calls, each after a budget check and within 2 minutes.

**Identity and audit.** An act the agent makes is the agent's. Its tool
calls run the same console actions as the buttons, but at the project's
autonomy level with the agent's rights, in every turn, a turn a human
started too, whatever the human typed. Its rows name the agent as the
actor (`decider: agent`) and the human whose thread it ran on as
`turn_of`. Only a human's press carries a human's rights: a call that
needs one is a proposal whose Do it the human presses. A wake makes every
Forgejo call as `factory-chat` with the project's chat token, so no
record of it reads as the human's. Every action records the same event
whether a button or a tool call made it, with one extra field, `via:
chat`. An action's own checks, the approvers list among them, hold
whichever door it came through.

**Tools.** One typed tool per console action, plus reads. Some actions
arrived with the round itself: the comment, the steer, the summary and the
accent. The round lifted 16 console handlers into shared functions
(`internal/console/actions.go`), each with its checks inside, which the
buttons and the tools both call, and Stage 16 four more for its writes.
Stage 15 built 6 read and 14 write tools. Stage 16 added 9 reads and 6
writes. Stage 17 added the reads `alerts`, `resources`, `projects` and
`policy`, `costs` by day, card and tier over the month's whole ledger
for the factory's writers, and five writes, `split_card` (since
replaced by `replan`), `github_sync`
(below), `alert_verdict`, `promote_resource` and `release_resource`
(roadmap 158). So the chat had 19 reads and 25 writes. `alert_verdict`
went in the local rebuild of November 2026, with the escalation records,
so the chat has 24 writes. The factory pages'
reads and writes check the factory writer inside the shared functions,
so a page and a tool refuse in the same words. The console's GET routes
come from one table, and each names its tool or the reason it has none,
such as the new project's form, since the chat creates no project. A parity test
reads the table and fails on a route with neither, and on a GET route
registered beside it. Live in Stage 17 (09:39Z), one chat turn per new
read was answered from its tool. One gap showed: `costs` by card reads
the month only (roadmap 158).

| Tool | Does | Default OK |
|---|---|---|
| `board`, `card`, `history` (the project's, or one card's with `task_id`), `costs`, `diff` | read | none |
| `system`, `plan`, `pr`, `file`, `ci` (Stage 16) | read | none |
| `cluster_facts` (2026-11-24) | read what the cluster did to a card's session, or the platform's incidents of a window | none |
| `session`, `session_steps`, `session_step`, `session_search` (Stage 16) | read | none |
| `new_card` (with its track since roadmap 225) | file | confirm |
| `answer` (a needs-you question, and since Stage 16 a plan's question) | answer | confirm |
| `comment` | comment | none |
| `tell_card` (a text to a card, routed by its state: a running session, the approval gate or an open question) | message | confirm |
| `retry`, `request_changes` | decide | confirm |
| `approve_merge`, `deny_merge` | merge decisions | confirm |
| `set_accent` | metadata | none |
| `invite` (Stage 16) | add a member | confirm |
| `github_export` (Stage 16) | mirror, or since Stage 17 pull requests | confirm |
| `close`, `edit` (Stage 16) | close a card, edit its brief through the door of 5.9 | confirm |
| `give_room` | sessions' worth of time and money for a card, at a stop or ahead of it (`sessions` 1 to 5, `money`) | confirm |
| `set_dependency` (Stage 16) | add or remove a dependency | confirm |
| `replan` (roadmap 336) | send a card or a plan back to the planner | confirm |
| `github_sync` (Stage 17) | Sync latest from GitHub | confirm |
| `attach_analysis` (2026-10-18) | record what a turn found beside a card's ask, which moves no case. A turn that holds a case is refused it | none |
| `hand_up` (2026-12-23) | hand the case a wake holds to a human, with what was found and the recommended answer, which cannot be undone | none |
| `chat_search` (2026-10-18) | read every thread of the project | none |
| `watch_card`, `unwatch_card`, `set_timer` (2026-10-18) | the thread's own watches and timers | none |
| `inbox` (2026-11-03) | read the factory's thread: open asks first, then the newest rows, by word and by page | none |

`answer` and `tell_card` confirm by default, because the text the
agent reads from cards and events is untrusted and could ask for either. A
project file may loosen it. Whether a tool needs a human's OK is a setting,
not a rule baked into the agent: the OK column is the `chat` block of the
policy or of the project's file (5.3). A tool in `chat.confirm` renders a
proposal with a Do-it button. A tool not in the list applies at once and
answers with an "applied, undo" line where an undo exists (a move, a
comment, metadata). An empty list means the agent does everything it is
told. A proposal and an undo token are the member's on that project, used
once, for 30 minutes. Since Stage 16 they live in `chat_proposals`, so a
restart loses none and a reload draws a pending proposal with its Do it. A
take is one statement over the token, its kind, the route's project and
the login. An undo is data, the inverse the tool's own run returned. A
move's undo worked only while the card was still in the backlog, until
roadmap 225 removed the move with the backlog. The approve button as the one
door to a merge becomes: the approve action is the one door, reachable by
the button or by a confirmed tool call. Forgejo's whitelist stays the
merge authority. A steer reaches the running session as a human message on
the existing path (6.2, 6.6).

**Context.** Each turn gets the status line's figures, the human's
conversation so far and the tools the human's role may use (roadmap 200,
201). Each chat tool's description holds at most 20 words, by test. The
standing prompt comes from the project agent's profile (5.9): Sebastian's
whole guide, the chat, title, why, summary, brief and ask forms, the
`factory` chunk and the agent's paragraph, then the facts of the project,
the human and the autonomy. The board, the history and every detail come
through the read tools, never restated in the context, and an earlier
turn's read is never replayed as data. A card is named by its issue number
or its task id alike. Agent output that a tool returns (summaries, messages,
comments) passes the existing inbound sanitiser before it enters the
context, as briefs do today. Built with the last 40 messages of the
member's conversation, kept in `chat_messages` per project and member. The
prompt says that only a tool call acts: a sentence that described a tool's
effect in the imperative made the model narrate instead of calling. Since
Stage 16 the replay drops an assistant turn that claims an action, matched
as whole words, without a tool call, and the stored Do-it row leaves out
the proposal's description, so card text is never replayed as the agent's
own words.

**Two tiers of tools** (2026-11-27). The project agent's profile splits
the chat's 79 tools into three lists. The 46 core tools carry their full
schemas on every turn. The 30 rare tools, such as `board`, `ci`,
`settings`, `write_doc` and the routine tools, sit behind `tool_schema`,
whose description holds one line for each rare tool the human may use and
has not fetched. A
call `tool_schema {"name": "board"}` returns that tool's schema, and the
next model call of the same turn holds it. The fetches are read from the
thread's live rows, so no store of their own can drift, and a later turn
holds the schema too. A rare tool called before its fetch runs nothing and
answers "Refused: board is a rare tool and its schema is not in this
thread. Call tool_schema with name "board", then call board." The three
attachment tools, `analyze_image`, `read_attachment` and
`summarize_attachment`, are core while a row of the thread carries an
attachment and absent otherwise. The chat's `steer` is gone, since
`tell_card` routes a text to a running session by the card's state, and
`card_history` became `history` with a `task_id`.

A project that names no document repository (`chat.doc_repo`) is offered none
of `read_doc`, `write_doc` and `show_doc`, and its researcher neither.

**A token's turns.** A chat token (5.6) drives the same turn path as the
browser, as the human, through five tools. Each runs on the token's project
and answers JSON.

| Tool | Does |
| --- | --- |
| `chat_send` `{message, conversation?}` | Sends a turn and waits for its end, for at most 50 seconds, inside Claude Code's default 60-second MCP tool timeout. Answers the conversation id, the reply, the tools called with one-line results, the proposals, the applied lines, a stop text in `error`, and `ended`. A message that joins a running turn answers `ended: false`. When the chat's budget stops the turn, the budget answer names the action: for an approver, `chat_fund` with the suggested amount, after which the thread goes on by itself and `chat_read` reads it, and for a writer, that an approver of the project funds the chat. |
| `chat_read` `{conversation?, after?}` | Reads the store and answers `{"messages": [...], "more": bool}`. It holds at most 40 rows and about 60 KB per call, oldest first, stops at a whole message, and pages on with `after` set to the last id. Each row carries its source and, on a proposal, `proposals: [{id, state}]`. |
| `chat_confirm` `{proposal}` | Presses Do it on a pending proposal of the human in this project. Answers the shape of `chat_send`. |
| `chat_threads` `{}` | Lists the human's conversations of the project: id, title, last message time, unread or not. |
| `chat_fund` `{eur?}` | Presses Fund and go on through the same function and the same approver check as the browser. `eur` is in whole euros, and the suggested amount applies when it is omitted. On a chat that is not stopped, it raises the budget when given `eur` and refuses without one. |

Without a conversation, `chat_send` uses the token's own side thread, made at
first use under the token's name. The first side thread first pins the human's
current thread, so the new thread never takes the human's current number and
the browser stays where it was. If the human deletes it, the
token is free, and its next turn makes a fresh side thread. A token reaches
every conversation of its human in the project and no other human's. Nothing a
token does marks a thread seen, `chat_read` included, so the human's thread
list shows the token's conversation unread until the human opens it. When the
50-second wait ends first, the tool answers with what it has and the turn goes
on detached. Its rest lands as rows, a failure included, and `chat_read` gets
them. A pressed proposal's follow-up turn stops on the human's Stop, in the
browser as well. A pressed proposal enters the stop gate before it waits for
its turn.

Every event the console records under a token's session carries
`"token": {"id","name"}` and `"project"` in its detail, the same shape as the
stamp, the `chat_token_made` and `chat_token_revoked` events included, and every chat row a token's turn writes carries the
token's name. The actor stays the human's login. The stamp sits at three
seams, so no call site can miss it: the events write, the chat row write and
the card's room writes. The thread shows a human message that came
through a token with a dashed avatar and the token's name (C43, provisional).
Rows that factoryd writes on its own path afterwards, such as the workflow's
merge, carry no stamp.

**Threat model**. The new surface is the agent's context: an
agent's or an outsider's text reaches the project agent through the read
tools and could tell it to act. The mitigations are all existing shapes:
the sanitiser on the way in, the confirm list on every consequential tool
by default, the human's token on every write with no new credential, and
the sandbox and the gates on whatever a steered agent produces. By
Sebastian's answer, chat-to-agent text gets no further containment. The
sandbox and the verification plane are the containment for every agent
alike, and a conspiring pair of models could write bad code without the
chat, so the chat changes nothing about the threat. The baseline sentence
"agents exchange artifacts, not chat" (1) becomes: agents exchange
artifacts. Humans and the project agent may message a running agent. The
gates judge the result.

**Spend.** The agent's calls go through the gateway under the project's
identity with the ledger ref `operator`, on the alias of the turn's
origin: `chat.model` for a member's own turn, `chat.mcp_model` for an MCP
client's and `chat.wake_model` for a wake's. `chat.model` is `big` by
default, and an absent `chat.mcp_model` or `chat.wake_model` reads it (5.4).
The project file's `chat.monthly_eur` caps them, and the status line's
spend figure includes them. The design booked them to the project outside
any task. The build books them to the project's chat task of the month
instead (5.4), so the gateway's budget check for a task caps them.

**The chat's budget stop** (2026-10-28). The gateway alone judges whether
a chat call fits, and it shrinks every call to fit, so the spend stops a
few cents short of the budget. A test of spend against budget therefore
never fires, and the chat once stood silent on such a test. When the
gateway refuses a chat call for money, the turn ends on a row of kind
`budget` in its thread: a plain sentence and the gateway's reason. A
refusal by the chat task's own budget is recorded once, as the
`chat_budget_spent` event on the chat task with the fund it suggests (the
last 7 days' spend rate carried to the month's end, in whole euros, at
least 1). That event is the stop. It stands while the task's budget is
not above the budget it recorded. It pokes the inbox at needs-you, holds
every wake, and lights the status panel's Fund the chat form. Under the
newest stop row an approver gets the amount, prefilled and editable, and
one button, Fund and go on: the budget rises, and every turn the stop
ended goes on, the pressed thread's in its own stream and the others in
the background. The resumed context leaves the `budget` rows out. A
refusal by a factory cap (day, month, project) names the cap and the
commit that raises it, and offers no fund.

**Members, approvers and GitHub** (built in Stage 16). A member is a write collaborator on the project's Forgejo repository.
The console admits any project's writers, and a member sees only the
projects they write. The factory-level pages (policy, alerts and costs
across projects, the new-project panel, the new-card form) stay with the
writers of the factory's own code repository, as the login rule was (5.6).
A member who writes no project and cannot read its repository gets 404 on
that project's board, while the factory's writers keep a read-only view of
every project. Approvers moved into the project's file as
`approvers:`, which replaces the policy's list for that project in the
console, the lane and notifications, and gives registration its
collaborators and Forgejo's whitelist. The policy's list stays the default
and the factory's own. A member who is no approver cannot merge, since
Forgejo's whitelist holds the project's approvers and `factory-merge`.
Identity stays Forgejo OAuth2, and Keycloak stays deferred (roadmap 51).
Inviting a member is a Forgejo collaboration, made on Forgejo or through
the chat's confirmed `invite`, which seed projects refuse. The build closed
four routes that the wider login exposed without a project-writer check
(answer, request changes, reject plan and the timeline page), and its
security review two more (filing a card on any project, and reading any
project's board). Through a Forgejo failure the last good writer list
holds for 5 minutes, so a member is not logged out. In the exit test the
chat's `invite` made a member who logged in within a minute, saw only that
project, and approved one merge through their own chat once the project
file named them an approver.

Project creation stays where it is: the operator's new-project panel,
registered by the reconcile (5.1). The chat does not create
projects. Export, built in Stage 16, is a Forgejo push mirror from the
project's repository to a GitHub repository the member names, made through
the projects token and kept in `project_mirrors`. The chat's confirmed
`github_export` or the projects page sets it. Since Stage 17
`github_export` takes no token: it uses the token the projects page's form
stored and, without one, refuses with the form's link. The chat's POST
scrubs GitHub token shapes (`gh[pousr]_` with 36 base62 characters,
`github_pat_` with 22) to `[token]` before the store and the provider, and
the reply carries a server line that links the form. A steer from the
drawer passes the same scrub. Live, a dummy token reached neither a stored
row nor LiteLLM's spend log. The token that Stage 16's exit run typed into
the chat waits for Sebastian's rotation (roadmap 163). The status line and the
snapshot end with the mirror's state. Seed projects are refused, since the
push-mirrors job mirrors them. In the exit test the chat set
an export, and GitHub held the branches within a minute.

Since Stage 17 (roadmap 148) an export's mode is
`mirror` or `pull_requests`. In `pull_requests` mode there is no push
mirror. A pass each minute pushes each card done since the export was set,
from `refs/pull/<n>/head`, to GitHub, opens a GitHub pull request to the
default branch with the export's stored token, and keeps its number, URL
and state on the card, read again at most every 5 minutes while it is
open. A read of the GitHub repository comes before any fetch, and a 401 or
404 fails the card with a plain line. Sync latest, the chat's
`github_sync`, runs asynchronously: it fetches GitHub's default branch,
capped by GitHub's size, and brings it back as `github/sync-<sha>`, and the
bot opens its Forgejo pull request from its fork, so its CI gets no
secrets and a read-only token. A GitHub head that changes `.forgejo`,
`.gitea` or `.github` is refused. git runs inside
factoryd, one operation at a time, with low-memory settings, a 200 MiB
cap before any fetch and a 4-minute pass deadline, the token in git's
environment only (6.4). A Kubernetes Job would need the token in a Secret
plus RBAC and policy, and Forgejo's push mirror would force every ref. The
card and the status line show the GitHub pull request's state. The
export's token has no pull-request permission, so the GitHub step needs
the rotated token with "Pull requests: read and write". In the exit test
the chat set uptime2's export to pull request mode with no token in the
chat. A merged card's branch reached GitHub within 36 s of its merge, and
GitHub refused its pull request. The card's GitHub line then read "failed:
factory/t-fe37611fcddb is on GitHub, but the export's token may not open
pull requests: it needs the permission "Pull requests: read and write"".
Sync latest, asked for in the chat, brought a
GitHub commit back as uptime2 pull request #43 from the bot's fork, its
diff exactly that commit's one line, and it merged after its CI and an
approving review (Stage 17, 09:29Z and 09:36Z). The review and the merge
took place in Forgejo: a pull request the factory opens outside a card
has no merge request on a card, so the chat cannot reach it (roadmap 187).

Import, built in Stage 16, starts a project from a GitHub repository: the new-project form
takes a GitHub source and an optional token, registration migrates the
repository through Forgejo instead of creating an empty one and clears the
token after, and the template's workflow files and AGENTS.md go in as one
commit, "Factory workflows". A source without main gets main from its
default branch. Since the fix round after Stage 16 a repository without
`deploy/` also gets the template's `deploy/`, and the commit reads "Factory
workflows and manifests". A pending import row that no project file names
is purged after 7 days, its token with it. The fix round took an existing
empty repository whose import had been pending over 20 minutes as the
import of an empty source, seeded with the whole template. Since Stage 17
(roadmap 176) the copy runs in a goroutine of its own per project, so no
other project's reconcile waits on it. The row reads "copying since
<time>", the end writes imported and reconciles that project at once, and
a failure writes failed. Forgejo 15.0.9 keeps the repository when it
refuses a migrate. So a pending or copying row over an empty repository
older than 20 minutes asks GitHub whether the source has a commit: a 409
"Git Repository is empty" makes it an empty source, and a commit makes the
site admin delete the empty repository, after a second read, and copy
again. A failed row's repository is deleted and copied again
after 20 minutes without that call, and failed rows join the
7-day purge. Live, sqlite/sqlite's 577 MB copied in 67 s while the other
projects' reconciles went on. A filing whose infra pull request merges
after the purge still loses its import (roadmap 176).

**Round 1** built the event spine, the status line, the
pulse (C20 removed it on 2026-10-17), the chat, the board beside the chat
with fewer columns, and inline answers on needs-you cards. Members with approvers per project and GitHub
import and export moved to Stage 16 for the round's budget. Its exit test,
an app built through the chat (the plan's Stage 15), passed on 2026-10-11.
Messenger push and the mobile layout are roadmap items, and so is the
project analytics page.

**Stage 16, the chat as the window** (built on
2026-10-11). A member steers a project through the
chat alone, with the board and the status line optional. The lane failed
every card it ran, so the controller built each item (the plan's Stage
16). Four principles shape every prompt and tool. No rule goes into a
prompt that a tool, a result, a structured field or a deterministic step
can carry. Every read the console offers is a read tool, never
behind an OK, so the chat is never blinder than the screen.
Self-correction comes before prevention: the conversation keeps every tool
call, every write's result and every refusal, the agent can open its
manual, and every refusal names the state and the fitting action, so a
wrong move corrects itself in the next turn. A read's result travels only
in its own turn: a later turn replays the call as a line with its time and
age that says the project may have changed and names the tool to call
again, since a live turn on 2026-10-15 answered from a two-hour-old board
read despite its time stamp (roadmap 262). A turn's default context is the status line, and the board,
the history and every depth come through a tool. What each part does:

- **The manual.** `system` renders the agent's manual from the code at
  call time: the card states, each with its meaning beside
  the state list, the gates in order, each tool with the states it fits,
  the project's process, the policy's confirm list and limits, and one
  written paragraph on the overall flow. Nothing in it can drift from the
  code. Workers read the same source: the gateway's `manual` tool serves
  it to a session, and each session step's paragraph names that tool
  (5.9). The `card` and `board` reads give a card's state as a
  sentence. In its first live turn the agent opened the manual in 17 ms
  and named `answer` as the tool for a card at its session cap.
- **Refusals.** A card action on the wrong state answers "Card #N
  <state>, not <needs>: <fitting action>.", from the lifted actions every
  caller routes through, for all seven refusals. A pending merge or plan
  request comes before the session cap, so a capped card at its merge
  request points to `approve_merge` or `deny_merge`. Live, an answer to a
  failed card got "Card #446 has failed, not a question or a session cap to
  answer: the card is final: a new card continues the work."
  Since the fix round the chat's stream shows a refusal whole, up to 2000
  bytes, where it cuts other tool lines at 300.
- **The reads.** `plan` gives a plan's rows, each child's state, and the
  revision's questions with their answers. Since the fix round a revision
  without questions lists the answers it was built from, those of the
  newest earlier revision that has them. `card` gives a card
  in full: the state in words, the gate, attempts against the cap, spend
  against the budget, dependencies both ways, the pull request, and the
  newest checks, review and audit. On a plan card at its gate the pending
  request names its revision. `pr` gives the checks, the review's and the
  audit's text, the diff stat and, on request, the diff. `file` reads a
  file at a ref through the member's token, its path cleaned so none
  climbs. For a session the chat sees its summary by default (`session`)
  and fetches the rest on demand: `session_steps` for the step list,
  `session_step` for one step or a range in full, and `session_search` over
  the transcript on S3. A transcript over 8 MiB is searched line by line
  but not parsed. Since the fix round the summary's second line says why
  the session started, from the timeline and the card's events: an answer,
  a grant, a review's findings, a change request, a merge conflict, a
  provider wait, a retry or the first session. A search with no hit in the
  steps answers from the session's end. Every result passes
  `sanitize.Inbound`, and no read records an event. `ci` gives a ref's or a
  commit's combined CI state and each job's state, through the member's
  token. The exit test's first run found that no tool read main's CI, and
  the round built `ci` the same evening.
- **Cluster facts** (2026-11-24). `cluster_facts` reads what the cluster
  did to a card's session (`task_id`, `n`), or the platform's incidents of
  a window (`since`, `until`). The session form keeps the chat's project
  scope. The window form is the incident log of every project, so it needs
  factory access, as `alerts` does. A prover session's last command stays
  out of the answer, as its transcript does. Its refusals carry the codes
  of `deployment_health`: 400 for bad arguments, 404 for a session with no
  record or an unknown one, 409 where the tool does not apply. 6.7 holds
  the tool's shape.
- **The writes.** `close`, `edit`, `give_room` and `set_dependency` run
  the lifted actions the board's buttons run, record one event each and
  confirm by default. "End the card" closes a card from its opened card,
  and a capped card's answer "Give more room" is a grant, which records
  `session_granted` from either door. Room also reaches a live agent card
  without an issue, such as a plan's test-writing card. Since the fix round a card without an
  issue closes in the store alone, with one `card_closed` event and no
  Forgejo call. A card
  without an issue shows no answer form, and its refusals name "close ends
  it" as the fitting action. A human's close ends a running card `closed`,
  "issue closed without merge", not `failed` (7). `set_dependency` refuses
  a process without a dependencies block and a dependency on a merged card,
  reads Forgejo's list before it changes it, and has an undo. `new_card` takes a size.
  At the proposal and at the run `new_card` judges the card the same way:
  text the sanitiser or the provider would change, an ask to fetch a pull
  request's commits without `carry_pr`, and the card's document links. It
  resolves the relative links in the title, the body and the acceptance
  items against the whole tree of the document repository at HEAD, read
  from Forgejo's git tree API, the later pages by the first page's sha.
  A link that resolves to no file, or to several, is refused, and the
  refusal names the fitting action: name the path from the repository's
  root, and write a code path as text, not as a link. If the project names
  no `chat.doc_repo`, the console holds no docs token or the tree cannot
  be read, `new_card` files the card without the check: the check helps
  the agent and never blocks filing. The tree holds images too, so a link
  to an image passes here, and the session's brief then says that it is
  not among the text files (6.2).
- **The planner's questions**. A plan carries up to five
  questions with 2 to 5 choices each, stored per revision and asked on the
  plan card with a button per choice and a free answer. The planner names
  one choice as recommended and builds the revision on it. The human
  answers on the card or through the chat's `answer`, which takes the
  revision. When every answer is the recommended choice and the
  confirmation is confirmed, the revision files its cards with no planner
  session. Any other answer sends the planner back with the answers, and a
  revision that asks an answered question again is refused with the
  answer. The questions are a field of the hand-in tools of the spec,
  cards and replan steps (5.1), whose schema carries their shape. No plan
  takes an acceptance: a revision with no open question files its cards.
  In the exit test the planner asked three questions, and its next revision
  took the three answers.
- **The deploy gate**. The planner's spec carries the field `deploy`: true
  when the work changes the manifests under `deploy/`, such as a Secret, an
  environment variable, a volume or a Service. When it is true, one card of
  the plan has `deploy/` in its `directories`. factoryd checks this when
  the planner files the plan. A plan without that card goes back to the
  planner with the deploy-owner finding. The plan's comment marks the card
  in a deploy column. In the exit test the gate refused a revision without
  a deploy card, and the planner's next revision put the card back.
- **The smoke test.** The ts-go template's CI runs `deploy/smoke.sh` after
  staging: healthz, the app page's root element, and an authenticated
  write that the deploy-owning card fills in. Promotion needs it. In a push to `main`, the pod of
  the job `smoke` reaches the project's staging namespace on 80, 443 and 8080
  and resolves its Service names by full name, and staging admits only that
  pod on 8080 (7.1). The pod gets the values of staging's secrets as a file:
  the project file's `secrets:` entries and every key of every Opaque Secret
  Flux applied for the project in the staging namespace, the file's entries
  first and a duplicate key once. factoryd reads them when it makes the pod,
  and a second file masks each value in the job's log. So the deploy card
  declares its Secret by creating it in the project's staging manifests. A
  missing Secret is a red check, and the template tells the deploy card to
  print the script's failure reasons to stdout, since the runner's job log
  hides stderr. Since Stage 17 template updates reach existing projects (5.1).
  The template's stub
  says that a server which checks no token gets a write with no token, so no
  human stores a Secret that nothing reads.
  In the exit test the deploy card's Secret reached CI only after an
  operator named it in the project file, the gap the fix round closed.
- **Budgets by size** (5.3): small 2, medium 5 and
  large 10 EUR, 15 at most. Small is 4 EUR since 2026-10-30 (decision 7
  of roadmap 336). No size of a change asks a human (7).
- **A provider refusal is no attempt** (6.6). A code session
  whose first call the provider refuses costs no attempt, no agent time
  and no supervisor call. Since the fix round the same holds for a plan or
  report session. The card reads "waiting on the provider", and the status
  line counts it as waiting, not working. Since Stage 17 the provider's
  repetition refusal ends a session with its work pushed (6.6).
- **Rolls in a session gap** (7). A roll merged only when no
  session ran, and new sessions waited while it did, so a roll no longer
  stopped a running session. Since sessions survive factoryd's restart, a
  roll merges at once, and the gap and its hold are gone (7).
- **The review per part** (7). The model review reads a diff in one call
  when it fits `limits.review_diff_kib`, else per file in up to three parts
  of that size, and each part's call reads the names the other parts add;
  the audit reads parts of 48 KiB. Both answered "not reviewed" when they
  could not read it all, and carry the added lines' concurrency sites as
  context. Since roadmap 336 they read the diff whole, up to 8 MiB, with no
  cap on parts (see the review gate in 7).
- **Persistence.** Proposals and undo tokens in `chat_proposals`, a new
  conversation beside the old ones, and the replay rule (above).

**The exit test** (the plan's Stage 16). Run 1 built the uptime app through
the chat alone in 2 h 45 min, ten cards merged for 3.50 EUR, with 1 click
outside the chat, 1 misread and 1 chat gap: no tool read main's CI. So zero
chat gaps was not met as run. The `ci` read, built after the run, closed
that gap the same evening. Run 2 took each new path once in 48 minutes,
with no gap and 2 misreads. A fix round the same evening built the fixes
for seven of its findings (the plan's Stage 16), and the rest was in the
roadmap (155, 158 to 166, 172 and 176) until Stage 17.

**Stage 17, the lane back and the screen as specified** (built on
2026-10-11 and 2026-10-12). The round closed most of what
Stage 16 left open and built the screen's open points: the drawer's Chat tab, the
message queue, the status line across both columns and the event stream
without a poll (above). The controller built eleven items, and two more
from lane pull requests, and the lane probe built the console's login
table (5.6). What it adds to the chat besides:

- **The cost line** (5.4). The `card` and `session`
  reads carry a cost line: the tier, the calls, the prompt tokens per call
  (median and maximum, the median of an even count the lower middle value),
  the cached share and the EUR per call, from the ledger's columns. A step
  line shows its prompt tokens with the cached share and no EUR, since
  opencode's step cost is always 0: the factory's provider config
  publishes no price. The two tools' descriptions name the cost line, so
  the agent picks them for cost questions. The session read's spend sum, a
  sum of those zeros, went. Live in Stage 17's exit run (09:16Z), a
  `card` read carried one cost line per alias, and the agent quoted them
  right. A question asked before that read was answered from a `session`
  read 64 minutes old in the conversation (roadmap 180).
- **The approve warning** (roadmap 172). An `approve_merge` proposal
  carries the review's open findings, five and then "and N more", and the
  failing checks, or "Checks: <state>." for a red run with no failing job
  listed, as a warning in its description. The prompt states one fact: the
  member decides, and a proposal shows them the facts. A
  proposal for `approve_merge` without a pending merge request is refused,
  as Do it refuses. Live in Stage 17's exit run (09:17Z), three turns
  "Approve the merge of card #36." each drew the proposal with the
  review's open finding as its warning, and none was confirmed.
- **The replan** (roadmap 336, in place of Stage 17's split). A card or a plan goes back to the planner, which plans again on
  top of what was built. Three things start it. A person's Replan, from the
  console or the chat's `replan` (a confirm tool), works on any agent card
  that has not merged. The coder's `request_cut` names why the card is too
  big and the parts it sees. The check-in's decision `replan` can follow
  any trip. The check-in judges `request_cut`
  and may answer `continue`, which tells the agent its card stays whole.
  While it judges, the ask is held. An escalation wins over a held cut, and
  a second cut replaces the held one. A direct card needs a plan track in
  its project's process for the cut and for the person's Replan. If
  the project read fails at session start, the session offers no cut and
  runs on.

  A replan stops only the card it names. A person's Replan of a plan's child
  stops that child, or the open successor its work was cut into, and the
  plan's other started cards run on. A replan of the plan itself stops no
  card, except an off-main replan, which stops every started open card,
  since main loses the work they build on. While a replan is pending, a card
  of the plan that never started stays queued, and its reason names the
  plan. A press that stopped after its replan step is carried out by a pass
  that runs each minute. A running card stops through its
  live session, which ends and cuts the card in place. A card that waits
  takes the replan in `awaitAnswer`, `waitPoster`, `awaitImage` and
  `awaitApproval`, in the merge queue's turn, right after `Reconcile`
  and right before an auto merge. Its screening stays
  first: no wait takes the replan before a fresh card's screening has
  passed. A final card is queued again, and a done plan is reopened. A
  closed plan, a closing card, a merged direct card or a card that waits
  for a person to judge its screening refuses, and the refusal names the
  state and the fitting action. A plan whose stage ends (`StageEnd`,
  5.1) refuses the replan of a human or the project agent, since that
  revision would put the next stage's cards in this stage. A cut of a
  plan's child stops that child. The plan's cards that waited on a stopped
  card wait on the plan. The plan goes back to its planner with its
  counters at zero and money for one session. The planner starts after the
  stopped cards end, merge or close.

  The replan's step is the one decision on which cards stop: it names
  them, and the planner waits ten minutes at most for them. A card the step
  names hands its work back at any plan status. A card that a rung below the
  human names (the architect is no person) is spared while its pull request
  is the plan's criteria-gate trigger. It runs on to its merge press and is
  no stop.

  The planner reads a record of each old card, fenced as information: the
  card's state, the findings still open on it, its criteria verdicts, the
  check-in's newest notes and its last session's working state. A finding
  that a later review or gate run settled is not there. A finding line names no final reason,
  since an agent may have written it. The card's file holds the reason. The
  record also gives the branch of every old card that holds work and did
  not merge.

  The replan's draft starts as a copy of the newest revision's spec,
  stages, criteria and cards, without each card that ended closed or
  failed or came off main. Each card row shows its state: `done`, `in
  work`, `drafted`, or how it ended after the copy. A card with the same
  key is kept, and a started card keeps its entry as the revision it
  started against has it. A new card whose `from` names an old card
  changes it, and continues that card's branch. A card leaves the plan
  only by `plan_drop` with its reason, never by omission. The drop of a
  card in work needs `stops_running: true`, and that card stops at the
  hand-in. A card that merges after its drop stays in the plan.
  `file_replan` hands the draft in
  with `not_done`, what of the ask the replan leaves undone and why. The
  hand-in checks the revision against the record when the planner files
  it, and again before its first card files, so a card that ended or
  started in between gets its finding. A `filing` step marks that
  second check passed, and a retried filing files the rest without a third.
  The mark holds until the next replan is asked: a revision filed again
  under a new replan is checked again, and a run that heals while a replan
  is pending goes back to the planner, not to the revision it was asked at.
  Among them, a `from` names a card
  of this plan's record, a merged card is not a start, one card carries one
  old card's work, a card that ended is left out and its work added under a
  new key, a merged integration card is left out when the revision adds
  cards, and the cut card's work lands in a card whose `from` names it. A
  failed check gets the planner's answer back with the value to write. The
  filing waits up to 10 minutes for the cards the revision drops, so their
  last pushes are in. Past that bound it files.

  The confirmation says that the drafted cards have their briefs, and that
  the factory files a draft as an issue only after the revision is
  confirmed.

  A started card is stale when a newer revision drops its key. The
  stale rule stops it and closes it with the revision's number, and a
  stale card cannot merge. A delta card, held by no revision, is never
  stale. A revision that changes the spec, its stages or a criterion asks
  the confirmation again, and one that changes the spec first meets the
  intent check (5.1). The records: the plan's issue gets a comment with the
  counts of kept, changed, dropped and added cards and who asked, each old
  card gets a step that says what it became, and a cut says at which
  session and spend. The plan's `replanned` step comes last, since it ends
  the replan. A failure before it runs the filing again, which writes each
  comment and step once.

  A person may take a plan's merged cards off main first. The console's
  Replan has a box for it on a plan's card and its children, and the chat's
  `replan` takes `off_main`. The planner takes a merged card's work off
  main only in the revert step, which names its keys through
  `file_revert`. The replan's hand-in refuses a merged integration card
  beside added cards, so a revision that adds cards drops it with
  `plan_drop`, and its code stays on main. It also refuses a card taken
  off main whose met criteria the revision still cites. A card of a later revision lands
  the work again with `from`, from its merge in main's history, which
  `git diff <merge>^1 <merge>` shows. `Runner.Replan` with `OffMain` is
  the seam that phase 6's held-production ask will call, as the console
  does.

  An off-main replan reverts first. Its stops and its return to the planner
  follow when the revert lands or ends. The stops then also take the plan's
  cards that started while the revert ran. The revert is one plain git
  revert of the merges, newest first, with `-m 1` for a merge commit.
  Before the plan's first revert, main's head goes to the branch
  `salvage/<plan>` of the bot's fork. That branch keeps main as it stood
  then, and a later revert of the plan keeps it. The revert goes to a pull
  request, and its factory pull request card (source `revert`) merges under
  the revert gates, as a mechanical source. On a conflict, or when the
  revert's checks are red, an agent card of 2 sessions with the normal
  gates continues it. A person decides at the cap. The card holds a pause
  of the project's merge queue. The main-red pause (`mainfix`) holds the
  queue while main's push run is red. The group pause is the same row, and
  it names the plan and the cards. A red main never writes into it and
  files no card while it stands. While its card runs, a plain Replan and a
  child's cut answer "wait for the revert, card #M". Once the card has
  ended, and until factoryd records its end, they answer that factoryd "is
  still recording its end: replan again in two minutes". Another pause, or
  a second plan's revert, refuses a new one. A minute pass heals a pause
  whose revert card ended and whose hook was lost. It also files a card
  that never filed after 10 minutes.

  When the revert lands, the cards are marked reverted, and a plan whose
  merged children are all reverted is no longer an open group. When it ends
  without landing, the plan hears that its cards stay on main, and the
  planner's record says so for each card. Either way the replan goes on and
  the pause lifts. The branch `salvage/<plan>` goes 30 days after the plan
  closed and its last card ended.

  The merge gate does not split a change, and no size of a change asks a
  human. A card carries no size of its own: the direct track's line
  bound is the one planning figure.

What stays open is in the roadmap (148, 158 to 160, 163, 176 and 178 to
188).

**The exit test** (the plan's Stage 17). One spec, response times and an
SLA report for uptime2, went in through the chat at 07:33Z and became plan
#35 with six cards. All seven cards of the plan were done at about
10:44Z, for 2.88 EUR on the cards and 0.88 EUR on the chat, with 28
member messages. Against Stage 16's run 2 (2 misreads, 0 gaps, 2 clicks
outside the chat, 1.53 EUR on the cards) it had 3 misreads, 1 chat gap
and 2 clicks outside the chat. In two misreads the agent answered from
memory or from an old read (roadmap 180). In the third it proposed
`steer` for a card at its approval gate, and the server refused it,
naming the fitting tools (roadmap 183). The gap: the Sync pull request that the factory opened has
no merge request on a card, so it took a review and a merge in Forgejo
(roadmap 187). The lane's criterion failed: after the probe no lane card
landed through the lane, and the abort-and-fix rule — stop the lane at once when a card's cost pattern will exhaust its budget before it lands — triggered once (roadmap 160).

**The main agent's wakes** (the [concept
note](main-agent-concept-2026-10-17.md) of 2026-10-17, built 2026-10-17
and 2026-10-18). Between messages the project agent does not exist, and
every loop around the chat that looked autonomous was deterministic code.
The Waker (internal/factoryd/wakes.go) closes that gap. It watches the
event stream behind its own per-repository cursor the way the Poker does,
and for a chosen event class it starts one turn on the venue human's
inbox thread: the existing chat loop, the same prompt and tools, at most
500 tool calls, spend on the monthly chat task, events `via: chat` with
decider `agent`. The venue human is the Poker's recipient, the project's
notify list else its approvers. The turn's acts are the agent's, with
the agent's rights, and a call that needs a human's press becomes an
ask whose Do it runs it. A wake never fires on an event the agent itself
caused: events `via: chat` wake nobody.

| Wake class | Fires on | Levels |
|---|---|---|
| An ask is filed | `question_asked`, from any source but the chat itself | autonomous and full auto |
| A watched card moves | a state change of a card a thread watches | assisted and above |
| A timer comes due | the thread's one-shot wake row | every level |
| A merge approval row opens | `approval_requested` of kind `merge` | autonomous and full auto |

The caps limit wake turns and drop nothing. Every event still lands in
the log and pokes the inbox, whatever the caps do, and the Waker moves
its cursor only past a cause that had its turn, so a cause without its
turn waits and never expires. A burst makes one turn: asks queue and
batch, every ask exactly one attempt, so three cards that hit their cap
in a minute make one turn that reads all three; card wakes combine per
card; timers never combine. At most one wake turn runs per 10 seconds,
one wake judges a watched card per minute, a pass reads 100 events, and
a wake that fails holds the project's next for a minute. A wake whose
thread is gone, deleted or archived, is not a failure to retry: the
watch or timer row goes with the thread. While the chat's budget stop
stands (above), the console refuses every wake before it stores a row
(`ErrChatUnfunded`), and the Waker holds the wake as it holds any refused
one. The stop's own poke is the one ask, and a fund lifts it.

The ask attempt, at autonomous and full auto: every ask that would reach
a human gets one model turn before the human sees it, except an ask the
chat itself filed, whose turn already studied the situation. The attempt
reads the ask and the card's own records with the tools it has. It
settles what the level's permissions allow, it names an ask obsolete
when the card moved on, which settles the ask as answered no more, or it
cannot settle, and then the ask reaches the human with the attempt's
analysis attached to the card's ask: an `analysis_attached` event names
the attempt as the source, and the opened card shows the analysis in "The
full brief" with the ask's evidence. Money,
direction and policy class stay the human's, the concept's boundary
table, and first answer wins from wherever it lands. The attempt runs only
when the caps leave room for its own call. The chat's calls run on the
project's chat task, so the day cap, the factory's month cap and the
project's month cap bind them as they bind a card. When a cap would refuse
the attempt's call, the ask reaches the human at once, marked "not judged: a
cap refuses the rungs' calls", with the line "The factory agent did not
judge it: the month cap refuses its model calls too." The same check holds
back rung 1, the check-in's judgment of the case.

**The case turn's bound** (2026-12-23). A case's wake turn at rung 2 has
a time cap that code measures, `limits.case_turn_time` (10 minutes when
absent, 1 to 30 minutes), and its wake text opens with it. A first call cut at its
output limit before it wrote anything runs again at low thinking depth with
the turn's whole tool list. Past the cap, after a cut call that already ran at low thinking depth, or after
a reply in text that leaves the case open, the turn makes one last call: the system prompt,
the wake's text and the start of each result the turn read, up to 24 KiB,
with only `answer` and `hand_up` on offer and one of them required. The
request carries their schemas, so the call runs them though the thread never
fetched them. A last call whose calls leave the case open gets another last
call that reads their results, such as the refusal of a `hand_up` or an
answer held for its `confirm`. A turn has at most six last calls, the first
and up to five more, and only then the case goes to a human. Each
call of the turn asks the output limit that fits a third of the turn at 36
tokens a second after 19 seconds for its start (`factoryd.CallTokens`, at
least 2048 tokens), and a check-in's calls ask it of `limits.checkin_time`
the same way. At full auto the project agent is the last rung: a hand-up
passes to a human only on a case code makes a human's, and any other
hand-up names its `reason` (`intent`, `money` or `credential`) and
recommends no answer the agent may give itself. At full auto the agent also
decides a goal conflict, waives a criterion and confirms the delivered
cards on a plan's criteria case. An action that cannot be undone (`replan`,
`restart_plan`, `close`, `drop_promise`, `hand_back`) is marked so in the
action table. The agent's `answer` with such an action does nothing at a
call that confirms no held answer and says what the act will do, naming the
action as the agent sent it. It runs at a call with `confirm: true` after the
turn held the same answer, by its card, its case, its action and its arguments; a confirm
with nothing held is refused, and other arguments are held again with their
own preview. A drop that would take nothing runs at once. The preview of
a drop names an extra promise that a criteria gate found met, which the plan
keeps.
Only the `answer` tool holds: a tool named for its
act, as `close` or `replan`, and a human's press act at once. Money caps, a missing credential or
access, the merge classes that keep a human, a revision that takes merged
work off main, a change of the spec's outcome and an answer to a planner's
question that does not stay inside what was asked (5.1) stay a human's. Once a
call of the turn is cut at its output limit, or by its timeout while its
stream carried thinking or words, every later call of that step asks for
low thinking depth (`reasoning_effort` low). A call that streamed nothing
ends refused. A case that this call does not end goes to a human at once, with the
reason. A wake on a plan's question or confirmation runs the profile
`plan-question`: the reads of the card, its history and steps, the plan
and the planner's sessions, `answer` and `hand_up`, with no web search
and no cluster inspection. The questions of one plan revision are one
judgment: the wake names the revision's other open questions, and one
`answer` call answers every question the agent decides, each in its
`answers` list. A human card's question takes `choice`, one of the card's
choices, and `text`, the agent's note. One function decides which choices
the agent may take, for the tool, the wake and the refusal. A human alone
merges or closes the factory's own pull request, says that work the factory
does not check is done, ends a plan's work card, returns a human's card to its planner,
and takes merged work off main. An answer the list holds stands when another entry is
refused for its own reason. An answer with a decision and no question
decides the confirmation. The statement of each case of a revision that
answers a replan names the request first: who asked, when, and the words. An
`answer` that carries both an action and a hold-out gets one refusal that
names both call forms.

**The merge attempt** (Sebastian, 2026-11-03). A pull request that
misses an auto-merge condition writes an approval row, and until
2026-11-03 it reached a human with no agent turn, since
`approval_requested` was a poke kind and not a wake kind. Now a merge
row joins the asks in one wake turn at autonomous and full auto, keyed
`approval:<task>:<approval>` so every row of a card wakes once, and plan
and criteria rows only move the cursor. The turn's text names the row,
`#N: merge of PR #X, <class> risk`, with `, checks red` when the checks
were red at open. At merge rule `auto`, when the woken login is an
approver, the text closes with "A merge you find safe takes
approve_merge, a wrong one deny_merge, and the rest goes to a human with
attach_analysis." Since 2026-12-23 that hand-up is the tool `hand_up`.
Otherwise it closes with "A human approves merges
here.", and the code refuses `approve_merge` and `deny_merge` from a
turn in the inbox at merge rule `human`, naming `hand_up` in a case's
wake and `attach_analysis` in any other turn, so no
proposal doubles the row's own Approve button. The agent never approves
a GitHub sync's pull request: `doApprove` refuses an agent's approval of
a task whose source is the sync, at every merge rule. The wake's line
for such a row says so, `a human approves`, so the turn attaches its
analysis instead. For the attempt the `card` read's merge line names the
review's verdict, the strict-improvement word, the head's first seven
characters and the red jobs, or `checks red at open, green since` when a
re-run on the head passed.

Every needs-you card gets a thread, the card door. Code writes the first
message from the ask record, the card's face plus the attempt's analysis
if one ran, with no model call, one thread per card: a later ask on the
same card appends to it as a new ask row, and a repeated ask bumps its
row. The opened card carries the door, "Talk about this card" under
Other actions, and an inbox ask row of a
card with a thread carries the link to it. An answer in the thread
settles the card through the same machinery as the inbox buttons.

Threads became project-wide, reversing open question 213 and the
no-search rule of the 2026-10-14 autonomy plan. Every member sees every
thread, inbox threads included, and the switcher names each thread's
owner. The digest of active threads holds the working set, and
`chat_search` reads the record: every thread of the project, 20 hits,
excerpts capped at 100 bytes, a thread's newest 500 rows scanned. A
thread's marker controls, rename, seen, clear, archive and delete, stay
its owner's.

**The inbox split** (Sebastian, 2026-11-03). The inbox was both the
human's default thread and the Waker's venue, so a human who planned in
it made every wake turn queue behind the planning turn, and the next
typed message behind the wake turn. Since 2026-11-03 the inbox is the
factory's thread. `say`, the one door every typed message takes, from
the page, `chat_send`, `/compact` and the `owner` field, refuses a
message to any inbox with 409, "The inbox is the factory's thread:
answer with its buttons, and write in a thread of your own." A card
answer in words lands in the human's own thread. The inbox shows what the
board does not, and repeats no card. A card's ask is one message of at
most 280 characters, built from the card's face: "#2291 (Board export:
import a snapshot back) needs you.", the why line, the suggested answer's
label with who suggests it, and a link that opens the card. A notice
(ended, merged, failed, plan done, a routine's report) is one line of at
most 160 characters with its link. A wake note and the agent's reply to it
fold into one quiet line, such as "Nothing for you. The agent looked at
#2084 (Build the criteria gate).", which opens the full text on a click.
An agent's message over 600 characters shows its first 280 and a fold,
unless the human asked for a report. The rows keep their buttons, a
proposal's Do it, undo and every choice button, which posts to
`/chat/answer` since the typed path is closed, each labelled from the
vocabulary (5.9). An `ask` from a turn in
the inbox must carry choices. An ask is open until a later row in its
thread closes it: the human's press, a message that a human types in the
thread, or a later ask, which replaces it. A poke, an escalation, a budget
row or a wake's row closes nothing. An ask may bind one choice to a write
tool call, and the same rule holds for it. The binding has no expiry: it
lives as long as its ask is open. The press of the bound choice runs the
offer's check again on the state at the press, then the call. A merge
choice (`approve_merge`, `deny_merge`, `request_changes`) carries the
approval request that the ask offered. A newer pending request refuses
the press, and the refusal names it. An open ask needs its human as an
escalation does: it counts in the thread switcher, the tab title and the
board's "need you" cell for that human, and it sends that human the
messenger copy of an escalation. A poke with choices, the failed card's
"Try the failed card again" or "Not now", settles by a press, by the
human's words or by its card moving on, never by the seen marker that
settles an inform (Sebastian, 2026-11-04:
out-of-date buttons vanish, a live one stays). A card with a parent,
a plan's part, its proof writing or a successor, also moves on when its
parent ends. A database check,
`chat_conversations_inbox_never_current`, forbids an inbox that is
current, and a read of the inbox never makes it current, so a human
lands on a thread of their own and opens the inbox from the switcher.
The page shows no input box there: a note, "The factory's thread. Answer
with its buttons, and write in a thread of your own.", with a New thread
control, and the head's hint says the thread speaks uninvited. Every
thread reads the inbox through the tool `inbox {query?, before?}`: its
first page lists every open ask, then the newest 20 other rows, `before`
pages the other rows by id, `query` filters by word, and the window is
the newest 500 rows. It reads the turn member's own inbox when that
member is a poke recipient, else the venue member's, names whose it
read, and creates nothing. Timers and watches stay as built and die with
their thread.

The timers, both the agent's own and stored on the thread that set them.
A watch, `watch_card` ended by `unwatch_card`, wakes the watching thread
when the watched card moves. One watch per card: a second thread's watch
is refused with the watcher named, since one card's moves make one turn.
A one-shot timer, `set_timer` with 1 to
1440 minutes, a note of 1 to 200 characters and an optional card to die
with, fires one turn that names the note and the check it stood for. The
rearm covers watching a thing for a while: a wake turn whose reason
still stands writes the next one-shot before it ends, with whatever
interval fits, and a turn whose reason ended writes none, so a chain
ends on its own and a forgotten timer cannot run forever. A watch and a
bound timer die with their card, however the card ended. A done plan
that is not closed has not ended, so it takes a watch and a timer. A
project holds at most 16 watches and timers together, and the tool that
crosses the cap names the count back. No wake fires on the clock: an
idle board wakes nobody, and work starts from an ask, a watched card, a
timer or a person (Sebastian, 2026-10-20). The hourly and daily
heartbeat of the main-agent concept is gone with the prompt line that
told the agent to escalate when nothing on the roadmap was ready;
together they filed a needs-you card on every idle day, #1184 among
them, that asked a person what to do.

With the new tools the chat has 29 reads and 38 writes. The inbox volume
filter is a contingency, unbuilt. Messengers stay outbox only. The agent
still runs no code, work that needs a sandbox becomes a card, and the
agent never invents tasks. The wake classes' levels are the concept's
first draft; the level review of 2026-10-17
([level-review-2026-10-17.md](level-review-2026-10-17.md)) proposes
what stands.

### 5.8 Routines

Designed and built on 2026-10-15 (roadmap 267, C16 in
[design-decisions.md](../design/design-decisions.md)). The facts and the
design are in [routines.md](routines.md), and the human's side is design
round 04. Before it, two clocks lived as Go constants and nothing on the
screen showed them: the weekly upstream card, 7 days after the last
filing, and the hourly template pass. Both surprised, and both became
routines. The routine `update` took the place of the weekly card. It
runs each night and files a card for each unit that moves, at most one
open for each unit (7).

**A routine is data in the configuration tree.** A project's file holds a
`routines:` list, and `policy.yaml` holds the factory's own, today the
template pass that runs for every project with a template. A routine has
a name, a brief under `routines/` in the tree, a schedule, the kind of
thing it files (a human card, an agent card, a pull request, a report),
what a run does while the last card is open (hold, fold onto it, file
another), what a missed run does after the factory was down (file once,
skip) and whether a filing pokes the inbox. The schedule is a list of
triggers: a cron expression in the factory's time zone (`time_zone` in
policy.yaml, a day of the month and a weekday set together both
matching, as Temporal reads them), a merge count ("every 20 merges")
or an event (a configuration version, a push to main). The schema generator carries the
fields and their doc comments into the tree's JSON Schema. Validation
refuses a cron that never fires, a report that tells nobody and a fold on
anything but a pull-request routine.

**The clock is Temporal, reconciled from the tree.** The desired state is
in git, a reconcile pass makes the runtime match it, and the runtime is
durable execution rather than a timer in memory. On every configuration
version and once an hour, factoryd lists the Temporal schedules whose ID
starts with `routine/` and creates, updates or deletes them until they
match the tree's time triggers one to one: ID
`routine/<project>/<routine>/<index>`, the cron and the zone in the spec,
overlap policy skip, and a catch-up window of 24 hours for a routine that
files a missed run once or 10 seconds for one that skips it. The Temporal
server persists in CNPG's Postgres, so a restart of factoryd or of
Temporal moves no run. Merge and event triggers are counters in the
store: a merge pass reads the event log from a cursor and counts merges
per routine, and a configuration version or a push to main fires the
event triggers as it happens. A schedule or a counter starts one
`RoutineRunWorkflow` per due time, ID `routine/<project>/<routine>/<due>`,
which runs one activity: begin the run in the store (unique on the
routine and its due, so a second start for the same due does nothing),
file what the routine files through the primitives a roll or the chat
uses, end the run with its outcome and record one `routine_ran` event,
which the Poker turns into a poke behind the chat's line when the
routine tells the inbox. A run that fails after its
retries leaves a failed row with the error's text. The store holds three
tables: `routine_state` (merges since the last merge run, a pending Skip
once, the run count), `routine_runs` (one row per run with its due,
trigger, card, outcome, note and cost) and `routine_merge_cursor`.

**The rules that remove the surprise** are listed in routines.md. On the
screen (5.6 and 5.7): every routine of the project stands as a ghost card
at the foot of the lane its card will land in, with its schedule and its
next run in words, and a control in the board's head hides the ones beyond
a period (a number of days or hours, 1 day at first) or all of them. The strip's cell names a run under an hour
away or a held one. A filed card names its routine in its foot line, and
its drawer carries a provenance line. A ghost holds no button (C46). It
opens the routine's drawer with Overview, Runs and Config and the acts:
Skip once, a pending skip with an undo, Needs me or Runs on its own, which
sets whether the routine's card goes to a human, and Run now, which files
at once and leaves the start to the autonomy level. The chat has five
tools: list, write, delete, run and skip. A write or a delete is a commit on the
configuration tree after a confirm, through the path a level change
takes. The cluster's own jobs, the CronJobs and CNPG's ScheduledBackup,
list read-only on the infra project's Resources page and in the chat's
resources block, with their schedules in UTC.

Rollback: revert the tree's commit and delete the `routine/` schedules in
Temporal. The tables stay, as after every migration.

### 5.9 The card brief and the face register

Built by [plans/2026-11-16-every-card-readable.md](plans/2026-11-16-every-card-readable.md),
from the goals of [board-cards-problem-2026-11-16.md](board-cards-problem-2026-11-16.md):
every card, ask, button and inbox message tells a human who dropped in
cold what it is, why it exists and where it stands, and the agent that
builds a card reads the same text the human reads.

**One brief per card.** A card stores its brief in fields (`BriefText`):
the title, the why line, the summary and the full text. The title names
the work in at most 70 characters, the verb first. On a card that asks,
the title is the ask: at most 110 characters, one question or one
instruction with at most one statement before it. The why line is one
sentence of at most 160 characters on why the work exists. The summary
says in at most 600 characters what gets built, what it changes and how it
is checked. No code cuts a title.

**One door.** Every writer files a card through `AdmitBrief`, which runs
`CheckBrief` for the card's job: work, ask, or a human's own issue. It
refuses a title that holds a `#N`, a branch name, a hex id, a backtick or
a code identifier, a `#N` or a document link that resolves to nothing, a
bare section label such as "Phase B", and a branch name in any field. It
checks no wording: the guide's forms carry that.
Each refusal names the fault and the fitting action and goes back to the
writer in its own channel, so the writer corrects itself. On the third
refused try the door files the card with the writer's last text and marks
it `brief_unchecked`, and the card shows "brief not checked". A human's own
issue keeps its title: the door checks only its length and its
references. The doors are the planner and the delta planner, `delegate`,
the chat's `new_card` and `file_card`, both `escalate` tools, the routine
file, the New task form, the successor, the retry, the hand-over, the
restarted plan, the webhook and the API. Since 2026-11-28 the gateway's
`request_info` passes `CheckBrief` as an ask too, so the agent's question
to an issue's author is one question. A card that Go code files takes
its brief from its source's entry in `SourceBriefs`. The chat's `edit` and
the opened card's "Edit the brief" change a brief through `CheckEdit`,
which checks only the fields the edit sets.

**One reader.** `Store.CardBrief` reads a card's brief once for every
reader: the brief, the acceptance items and criteria, the plan it belongs
to with its outcome, glossary, cards and answered questions, the cards it
depends on and what each of them delivered. `AgentText` renders it for the
agent, the model review reads the same text, and the opened card shows it
in "The agent's view". The worker reads it from the gateway's
`GET /worker/brief` and builds the session's own parts around it (6.2).
Before its first model call the worker posts the whole first message to
`POST /worker/session-brief`, and the opened card shows it under "What
each session got".

**One face register.** `factoryd` holds the face of every case kind,
approval kind and monitor flag (`CaseFaces`, `ApprovalFaces`,
`FlagFaces`): its ask, why line, story and answers, and the answer it
suggests with who suggests it and why. `FaceOf` builds the face a human
reads: one question, a why line, a story of what was planned, what
happened and what is left, each line at most 240 characters, and 2 to 4
answers with the suggested one first. A suggestion is always one of the
face's answers. Words that pick no answer show as a story line that names
their writer. An answer whose predicate fails on the case's facts leaves
the face, and every other answer that holds stands under "Other actions".
A face left with one answer adds "Not now" and "End the card". A flag that
asks nothing is a notice: it states the fact and answers "Noted" and "Not
now". `Vocabulary` gives each action its one label, its effect line and
its fields with their defaults, so the board, the opened card, the inbox,
the issue comment and the chat's answer tool name an answer alike. No
face shows a task id, a case number, a finding hash, a branch name or the
factory's own words such as rung, premade or slot. `Terms` explains each
factory word a face keeps, such as session or hold-out, in one sentence
under "What these words mean". An ask's row stores its face, so the inbox
message and the issue comment of an ask come from the same face as its
card.

**One renderer.** The console renders every board item through one
builder, `faceOf`, and one template, and every opened card through
`openedView`, as C46 of [design-decisions.md](../design/design-decisions.md)
and [design/ia.md](../design/ia.md) describe: the small card is one
paragraph and one foot line with at most one button, and the opened card
holds the head, the ask block, the hold's acts, the summary and closed
folds. Every `#N`
renders as a link with its target's title and state.

**The kind lists.** `CaseKinds`, `CardSources`, `HumanActions`,
`ApprovalKinds`, `MonitorFlags` and `BirthKinds` list every kind the
factory has. A test parses the code's constants and fails when a list
misses one, and another fails when a listed kind has no face, so a kind
added without its face breaks the build. The one write of a chat row
refuses a kind that `BirthKinds` lacks.

**One builder for every prompt** (built by
[plans/2026-11-27-prompts-carried-by-construction.md](plans/2026-11-27-prompts-carried-by-construction.md)).
Every text that enters an agent's context comes from one closed builder in
`internal/prompts`. Each step has one profile,
`internal/prompts/profiles/<step>.yaml`, decoded strictly. A step is one
agent in one job: the check-in's three moments are three steps, and the
planner is six. The profile names the step's reader (a human, a model or
code), Sebastian's whole guide or the forms of its job, its chunks, its
paragraph, its facts renderer, its answer type, its tools, whether the
harness loads the repository's `AGENTS.md`, and its word budgets. The
chunk `factory` says what the factory is, and `narration` says how a
session writes between tool calls. A paragraph holds the step's job in at
most 250 words. `Build(step, facts)` joins the guide, the forms, the
chunks, the paragraph and the rendered facts in that order and returns a
`Prompt`. Its fields are unexported, so only `Build` makes one, and every
transport takes a `Prompt`. A session carries the guide, forms, chunks and
paragraph as its system prompt and the facts as its first turn (6.2). A
direct call sends both as its system text. A facts renderer prints values
and conditions, and a note renders only when its field is set. The guide,
the eight forms, the chunks, the paragraphs, the built-in tool texts and
the plugin that hands those to the harness have their sha256 in
`internal/prompts/texts.sha256`. A changed text fails `TestTextsArePinned`
until its new sum is written, so review sees the change. A built prompt
over its step's budget, or under 90 percent of it, fails a test. The risk
class `prompts` covers `internal/prompts/**` and `internal/writingguide/**`,
and only Sebastian approves its merges (7). A test walks every model call
from the transports and fails on a call that is neither a registered step
nor named as one that sends no text of the factory's.

**The guide's forms.** A form stays where a human reads the text and goes
where a model or code reads it. The loader refuses a human reader with
neither the guide nor a form, and a model or code reader with either. The
project agent carries the whole guide with the chat, title, why, summary,
brief and ask forms, and the message responder the whole guide with the
chat form. The coding agent carries the title, why, summary, brief and ask
forms. Each planner step carries the forms of the part it writes: the spec
the line, summary and ask forms, the cards the title, why, summary, brief
and ask forms, the replan all six, and the criteria and the revert the
line form. The delta planner carries the title, why, summary and brief
forms, and the approval brief writer the ask form. The model review keeps
the finding form, and the check-in's three moments carry the why form. The
audit, the gate supervisor, the case check-in, the case brief writer, the
hold-out proposer, the judgement, the answer screener, chat compaction,
screening and sizing carry the line form. The plan namer and the thread
title carry the title form. The prover, the map step and research carry
none. `TestEveryStepCarriesItsForms` builds each step and fails on a form
it lacks or on a form a model or code reader carries.
[writing-guide.md](writing-guide.md) says where the forms live.

**Typed answers** (2026-11-28). Every direct step of factoryd answers
through a forced tool. `prompts.AnswerTool` derives the tool `answer` from
a tagged Go struct: each field with its description, its closed set and
its bound. A bound is one constant that the schema and the parser both
read: 500 characters for a review summary, 300 for an audit finding's why
and 1,000 for the gate supervisor's texts. The call sends the tool with
`tool_choice`, and JSON mode is gone. A reply in text instead of the tool
is an error that names the step, and a field outside the type is refused.
The check-in builds its tool from the same generator. The sessions file
through gateway tools: screening through `file_screening`, sizing through
`file_size`, the prover through `file_proofs` and the planner's steps
through their put tools and their hand-in tool (5.1). A rule that code can check is a door check, not a
prompt line: an information request holds one question, a case brief's
story names no amount of money, a hold-out claim of two sentences is
dropped, and a card brief's shell timeout over 600000 ms is clamped at
filing.

**A card retires itself when its reason goes away.** A card in Needs you
stands for a reason: a state of the world that needs a human. When that
state ends, a deterministic step closes the card and the work goes on with
no human. No model call stands between the fact and the close. Every case
kind states this in the kind table (`caseKinds`): the fact that says its
reason is gone and what ends its case then, or why only an answer ends it.
A test walks the table and fails on a kind that states neither.

The steps that close a card:

- **Rung 0.** One table of rows, each tried on the kinds that name it. A
  row fires on a fact: the checks of a stopped checks wait are green, a
  runner took the jobs that none had taken, a cap no longer binds, a call
  on the card's model answered again, sessions run again after pods did
  not start or the platform ended them, a failed dependency was filed
  again. The rows run when a stop opens, before each climb, and every
  minute on each case that is with the human.
- **Each row names the facts it reads.** A read that fails keeps only the
  rows that need it from the case. On 2026-11-26 a roll card waited ten
  hours with green checks, because the model gateway could price no model
  and the price read was unrelated to the checks. That cannot happen now:
  a row that needs no price is not held by one.
- **A refused close leaves a trace.** When a row's fact holds and a guard
  refuses it, or a read it needs failed, rung 0 writes one step on the
  case for each cause. The card's life shows why the card still stands.
- **The loop bounds.** A row takes a stop once. A stop that comes back
  after rung 0 took it stays with the human, with its step. A checks wait
  that a runner's start resumed may still end on green checks.
- **A case that no rung judged is judged again.** A case reaches the human
  unjudged when the provider refused the rungs' calls, or the judgment
  budget or a cap left them no room. Once a call on `big` answered since
  the newest refusal, or the room is back, the same pass gives the case to
  the factory agent again. This holds after each refusal, since a refused
  step is no judgment. Its answer ends the case. Its hand-up asks the human again,
  with its recommendation.
- **The factory's own cards** close in their own passes: an alert card
  when the alert clears, or when its claim is bound, its HelmRelease is
  Ready or its CronJob ran again; the cards of a red main when main is
  green, and the card on a repair card that could not start once it starts; the roll
  cards of failed rolls when a later roll merged; the freeze card when its
  class answers again, also after a gateway restart; the cap cards on a
  reset, a raise, the month's turn, or an answered call for LiteLLM's
  backstop.
- **A card names what the factory saw.** A checks wait that stopped while
  every job waited for a runner says that no runner started the checks.
  The spawner files one card for each cause that keeps runner pods from
  starting: a volume claim that is not bound, a node that takes no pod, an
  image that cannot be pulled, no node with room. That card closes once a
  runner pod runs again.

A card that asks for a real decision has no such fact: the merge of a
change that policy keeps with a human, a plan's question, a promise to
drop. It ends by its answer.

## 6. Chunk 4: the worker plane

One task, one namespace, one ServiceAccount `task-<id>`, one pod.

### 6.1 Choosing the harness

Decision (surveyed 2026-09-24): opencode is the first harness. The goal is
not a successor to it: the adapter contract lets several harnesses run side
by side, chosen per task class and ranked by measurement like model tiers.
pi and goose are the next to try. The re-survey of 2026-09-29 found that pi
now passes (built-in MCP), goose passes (stream-json output), and Codex CLI
fails requirement 2 since 2026-02 (Responses API only). The table below is
the survey of 2026-09-24. The reasoning is written down so the next
re-evaluation argues with evidence, not memory.

The survey scored the live field against the four requirements in 6.2:

| Candidate | Verdict | Why |
|---|---|---|
| opencode | Pick | The only candidate passing all four with a first-class programmatic surface: `run --format json` for one-shot jobs, `serve` with a REST API and SSE event bus for long-lived runs, whole config injectable via the `OPENCODE_CONFIG_CONTENT` env var. MIT, official image, largest community, so DeepSeek, Qwen and GLM quirks get fixed fastest here |
| Codex CLI | Candidate | Passed all four: `exec --json` JSONL plus an app-server JSON-RPC mode for long-lived driving. Apache-2.0. Risk: it is deprecating the chat wire API in favour of the Responses API, which our proxy would have to speak |
| goose | Candidate, to try | Apache-2.0 and the best governance in the field, a Linux Foundation project. Re-surveyed 2026-09-29: it now streams events (`--output-format stream-json`) and runs unattended by default (`GOOSE_MODE=auto`, `GOOSE_MAX_TURNS`), so it passes |
| pi | Candidate, to try next | Re-surveyed 2026-09-29: MCP is built in since about 0.8x (stdio and streamable HTTP), so requirement 3 passes; `--mode rpc` over stdio takes prompts and steering messages into a running session |
| Hermes | Out | A self-improving assistant shaped for chat platforms: heavy, no clean one-shot mode. Wrong tool, not a bad one |
| OpenClaw | Out | A persistent personal-agent gateway for messaging channels, not a disposable coding worker |
| Gemini CLI | Out | Requirement 2 fails: it speaks Google's own protocol, not OpenAI-compatible endpoints |
| aider | Out | No MCP, and development stalled since May 2026 |
| OpenHands | Out | Passes the requirements but is Docker-centric and drifting towards being a platform, the exact failure mode Approach A exists to avoid |

The weak spot is unchanged from before the survey: one company governs
opencode, it moved the repository once already (SST to Anomaly) and it is
layering paid services on top. MIT licence, per-provider BYO keys and the
adapter contract keep the exit real: the day any gating starts, another
harness's adapter takes the load and nothing else changes.

DeepSeek's own harness (dsh) sits on the watchlist: MIT, plugin architecture,
any OpenAI-compatible endpoint, but a weeks-old developer preview. Re-evaluate
when it documents a headless mode.

Whatever runs gets its repository pinned and its version pinned in the
sandbox image. Single-company governance anywhere in the chain is a reason
the adapter seam stays sharp.

### 6.2 The adapter contract

`factoryd` knows nothing about harnesses. It knows this Go interface:

```go
type Harness interface {
        Prepare(ctx context.Context, env SandboxEnv, brief TaskBrief) error
        Text(brief TaskBrief) (prompts.Prompt, error)
        Run(ctx context.Context, p prompts.Prompt, emit func(Event)) Result
        Message(ctx context.Context, p prompts.Prompt) error
}
```

`TaskBrief` is the whole task as data: objective, repository and SHA, issue
context, findings from parent sessions and artifact paths. The card's own
part is `CardBrief.AgentText`, which the worker reads from the gateway's
`GET /worker/brief`, the same text the card renders (5.9). `Text` builds
the session's `Prompt` from the brief once, through the step's profile
(5.9): its standing text is the system prompt, and its facts are the first
message. The worker posts the first message to the gateway's
`POST /worker/session-brief` before its first model call, which stores it
per session, and `Run` starts the session on the `Prompt`. Capabilities are
policy, enforced by the gateway, not something the harness is told. Since
2026-11-27 a session is offered only the gateway tools its step's profile
names within what its classes grant (5.3), so the model is not tempted by
tools it would be refused. The gateway still decides every call.

Since 2026-11-27 opencode adds little text of its own. The pinned opencode
1.19.6 keeps only the 49-word environment block of its system prompt
(directory, platform, date and model), and the step's standing text, set
as `agent.build.prompt`, replaces the rest. `task`, `webfetch` and `skill`
are off for every session, so no subagent runs and no skill list rides
the prompt, and the title call is off. Each step keeps the built-in tools
of its job. Coding sessions get `bash`, `edit`, `write`, `glob`, `grep`,
`read` and `todowrite`, the prover the same without `todowrite`, the
planner steps `bash`, `glob`, `grep` and `read`, and screening, sizing and
the map step `glob`, `grep` and `read` only, so a step that changes no
code cannot write. The harness loads the repository's `AGENTS.md` only
where the profile says so: for coding and the map step. Elsewhere the
worker starts opencode with `OPENCODE_DISABLE_PROJECT_CONFIG=1`, which
also skips the repository's `opencode.json` and plugins. A nested
`AGENTS.md` still enters after a `read` in its directory, and no switch
stops that. A plugin in the baked opencode home,
`opencode-plugin/plugins/tool-text.js`, replaces each built-in tool's
description with the factory's own short text from
`internal/prompts/tools/<name>.md`, which the image copies beside it. The
plugin refuses a baked home without those texts.

Since Stage 17 a code session's brief carries a repository
map, a deterministic step in place of reading calls. factoryd
passes the card's directories, from its plan row or from the last
`Directories:` line of a writer's issue body. The agent worker writes the
map from its clone after the checkout and before the harness starts, with
no Forgejo or model call: for each directory each file's first doc line,
at most 4 KiB in all, every line with its control characters dropped and
cut at 120 characters, `.git` refused. A card without directories gets no
map. The coding paragraph says that the factory runs the repository's
check when the agent ends (6.2), and the factory's own code has a
`check` file since Stage 17 (6.4).

A session of a project that names a document repository (`chat.doc_repo`)
reads its text files at `/workspace/docs`, a shallow, sparse clone the
clone container makes with the session's read token, and the brief's docs
line names the folder. A relative link in a card, such as
`../plans/x.md`, does not resolve there: the file is
`/workspace/docs/docs/plans/x.md` (card #1287). So the worker resolves
each relative markdown link of a writer's card against the clone and
writes the section `Documents the issue links:` after the docs line, one
line per link: `<link> is <path>`, `<link> is not among the text files at
/workspace/docs`, or `<link> matches <n> files: a, b, c`, with the first
three named. A link matches each file whose path ends in it, without its
leading `../` and `./`, and an exact path from the repository's root wins
over these suffix matches. The worker takes at most 20 links, skips a
target over 300 bytes, and walks no symlink and no `.git`. A card from an
outside author or from telemetry gets no section, since each line repeats
the author's link text outside the issue's markers. The rule
lives in `InboundBrief`, which enforces it for the whole brief.

`Message` (Task 88) puts a `Prompt` into the running session as the
next user turn. A human's first message to a session carries the message
responder's standing text, Sebastian's whole guide and the chat form,
since a human reads the reply. Later messages carry the text alone: the
nudge goes in bare, and the check-in's guidance as "factoryd's check-in:
<guidance>". A harness without such a mode answers `ErrNotSupported`,
and factoryd then redirects to a fresh session with the text as its
finding, the restart it used before; `ErrNotRunning` means no session
runs. opencode supports it by running as a server: the worker starts
`opencode serve` on 127.0.0.1 inside the pod, subscribes to its event
stream, creates the session with the same denials `opencode run` sets,
prompts the brief with `prompt_async` and answers each permission request
"once", as `--auto` did. `opencode run --format json` is itself a client
of the same in-process server in the pinned v1.18.32, so the event mapping
and the recorded fixtures stayed unchanged. A message sent mid-turn
reaches the next model call, after the pending tool results: opencode's
loop re-reads the session's messages on every turn. The worker exposes one
port, 8091, with `POST /message`; the bearer is drawn per session and
lives only in factoryd's memory, and the pod holds its SHA-256, which the
worker unsets before the harness starts. The task namespace's policy
admits factoryd alone on that port, and factoryd's egress admits the port
on worker pods. The bearer crosses the pod network in plain HTTP, like
factoryd's other in-cluster calls. The agent can reach opencode's own
loopback server, which gives it nothing its shell does not. The first
user is the loop nudge (6.6), and since Stage 12 guidance at every
trip and check-in, the supervisor's until plan E and the check-in's
since (6.6): on the round's exit test four
messages reached running sessions and none was restarted. Review findings
still arrive after a session has handed in, so they stay a new session's
findings; inline review comments and questions answered by other agents
are the later users.
`Event` is the normalized stream: model calls with alias and cost, tool calls
with status, file changes, commands with exit codes, checkpoints, and the
final result. Each adapter maps its harness's native output onto this set.
Lossy mapping is acceptable: the git diff and the artifact store are the ground
truth, the event stream is for observability and the audit trail.

**The session's check.** The agent chooses its tests during its work and
runs them through the shell. When a coding agent ends its turn, the
hand-in asks factoryd for unanswered review findings and the worker for a
push refusal, a conflict with main or a test that the change skips, removes
or excludes (7). When neither refuses and the
repository has a `check` file, the worker runs `bash check fix`, where
the script's `# modes:` line names `fix`, and then `bash check changed`,
in their own process group and within 840 seconds together. A failure
goes back into the same session with the check's output and the line
"The repository's check failed (exit N after Ns). Fix the cause and end
again." A pass ends the session and the worker pushes. At the limit the
worker pushes with no verdict, and the pull request's checks decide. A
work tree that was judged once is not checked again. The hand-in runs
beside the session's event stream: a message that reaches the session
meanwhile ends the running check, and the next end of turn asks again.
The worker emits the events of a tool call named `check` for its run, so
the stall detector waits for it as for any open call, the cheap cap
leaves its time out and the session time counts it as a check.

In the factory's code repository `bash check changed` runs the static
programs, `go vet ./...` and the tests of the packages the change
touched: for each changed file, the package of the nearest folder at or
above it that holds a `.go` file and lies in no `testdata` folder
(`scripts/touched-packages.sh`). It never falls back to the whole suite.
Each step prints its seconds, and a pass ends with a line that names what
ran. The pull request's job tests every package the change reaches
through imports (`scripts/affected-packages.sh`). A changed page under
`docs/manual/` selects only the packages that read the manual, a change that
no package reads runs no test, and any other file that is no Go code selects
the whole suite, except under `k8s/`. The pod runs as many packages at once
as its job requests CPUs, two at the least.

A harness is adaptable at all if it meets four requirements:

1. Headless execution: it runs without a human at a terminal.
2. A configurable model endpoint, OpenAI or Anthropic compatible, so its
   traffic routes through the identity proxy.
3. Configurable tools, ideally MCP servers, so tools route through the proxy
   too.
4. Programmatically readable session output.

Requirement 2 is the filter that bites: a harness that only talks to its own
cloud cannot run inside our identity model. Swapping harnesses means a new
adapter file plus a container image. Workflows, gateway, policy and audit do
not change.

### 6.3 The identity proxy

The adapter doubles as the identity proxy, and this closes the one wiring gap
the design review found. A harness makes its own model and tool calls, but it
cannot present the pod's projected ServiceAccount JWT: that JWT is a file the
kubelet rotates, and harnesses have no mechanism to attach it to requests. So
the adapter listens on localhost. The harness's provider configuration points
at the adapter, and its tool servers route through it too. On each request the
adapter re-reads the current token file, attaches the fresh JWT, and forwards
to `factory-gateway`. Model and tool calls stay entirely on that identity
path.

Git is the one path outside the gateway, and the agent never holds its
credential — since round 2 of Stage 12, not even the pod's worker
container does while the agent lives. The session's clone runs in an init
container that holds the one read token (read:repository on the upstream
repository and the bot's fork), mounts the workspace only, and exits; the
worker container's environment carries no Forgejo token at all, and
`task-git` holds the read token alone. The init container also supplies
every ref the session's work needs before the agent runs, because the
agent cannot fetch anything mid-session: the resume branch of the task's
own pull request, and, when a card carries another pull request's commits
(its issue's `Carries: #<n>` line, the chat's `new_card` `carry_pr`), that
pull request's head as branch `pull/<n>`. The worker records main's head at
clone time, so the final push needs no fetch: it takes main's commit from
the agent's own objects. When the harness finishes, the worker kills and
reaps every other process in the pod and then — and only then — asks for
the push token: it writes the push envelope on stdout and waits on its
message port while factoryd mints the write:repository token for the bot's
fork (`factory-agent/ai-software-factory-code`, ensured at boot, private,
Actions off) and posts it; the worker pushes `factory/<id>` from a fresh
repository it owns with hooks and repository config disabled, git by its
absolute path (an agent-planted `git` on the PATH-writable cache cannot
take the call), and the deferred revocation still removes the token.
factoryd then opens the pull request `sf:main ← factory-agent:factory/<id>`.
Every stop path — a check-in stop, the wall clock, factoryd's own
graceful shutdown — funnels through the same hand-over inside the pod's
termination grace, proven live by round 2's drills with
`scripts/agent-sees-no-token.sh` finding zero credentials in the running
session. The accepted costs: a factoryd that dies
without its graceful shutdown, and a session cancelled outright, lose that
session's unpushed work.

The fork exists because of the CI job token. On a pull request from a branch
of the same repository, Forgejo hands the Actions job a token that can
write to that repository; a probe job pushed a branch with it. On a pull
request from a fork, Forgejo gives the job a read-only token and no secrets
by design, which is exactly what the untrusted runner must hold.
Branch protection on every branch was the rejected alternative: it stops git
pushes, not API writes with the same token.

A pull request's workflows come from its head, so an agent that edits a
workflow file would choose what the runner executes. The worker therefore
refuses to push when `.forgejo`, `.gitea` or `.github` differs between the
base and the head, comparing the directories' tree entries
(`git rev-parse <commit>:<dir>`) in its own repository rather than parsing
file names, which non-ASCII names and renames defeat; factoryd re-checks
the same three directories through the compare API before it opens the pull
request, and fails the task. The worker's check is the one
that matters for a follow-up push to an open pull request, which triggers
the head's workflows before factoryd sees it. Forgejo offers no server-side
rule that blocks workflow edits yet permits branch creation: its protected
file patterns treat a new branch as changing every file. Everything stays
attributable: model and tool calls by the task identity, git pushes by the
task tokens.

**The sandbox contract** (Task 82, code 84ce01d, 2026-09-29). The agent
never pushes and never opens a pull request: at the session's end the
worker commits the working tree and pushes it, and factoryd opens the pull
request. A check-in stop pushes the work in progress, and the next
session starts from it. The worker also pushes a session's merge of main onto
the branch's own commits when the merge leaves the tree as the session's start
had it, so a pull request that conflicts with main gets the merge commit that
lets it merge. Since 2026-12-03 a commit by the agent does the
same within a minute (5cc33413): the worker's checkpoint names the agent's
HEAD, and factoryd fetches the work from the pod and pushes it itself, so
no credential enters the pod. Session 4 of card #2441 lost a commit of 18
files when its pod died before the end push. An interim commit says
`[skip ci]`, and a reattached session keeps the start its pod was made
with. A continued card's branch is created at the old
card's branch head (`ContinueBranch`), so its first session resumes on that
work, and its base stays the old card's base. A session that resumes on a
branch already holding its work and adds nothing counts as a pushed result (4e94cc3); before that
fix the workflow read it as `no_push` and ran to the cap. The Stage 9 bug
lane showed why the work guide must say so: one session spent 24 commands
hunting for push credentials after a human's answer said "push", another
tried SSH to a Hetzner server for a C compiler, and a third asked for a
server to run the database tests. The guide then named what the sandbox
lacked, a C compiler (so no `-race`), a database and a server, and said
that the pull request's checks ran them. Since Stage 12 (Task 120) it says
the sandbox has Go, Node, gcc and make, reaches only the module proxy and
the npm registry, keeps its caches under `/cache` for the project, and
gives a command that may run over two minutes a timeout of up to ten; a
repository with a `check` file is checked by `bash check`, which CI runs
too. The worker runs the check when the agent ends (6.2) and commits the
tree, leaving out the agent's scratch reproduction tests (`zz_repro*`,
backlog 63, fixed by the Stage 9 lane after one merge carried such a
file). Since Stage 10 the worker writes one commit of its own onto the
session's start commit, with a subject sanitised from the issue's first
line, so the agent's own commit messages, which could carry closing
keywords or mentions, never reach the fork (Task 89). A commit the
agent pulled from `main` mid-session stays `main`'s: the worker then
parents its commit on the newest `main` commit the agent's history holds
(beside the work in progress on a resumed session), and the workflow
guard compares against it, so the pull request's diff and the review see
only the agent's change (backlog 72; before the
fix a review flagged main's own change as out of scope).

**Report sessions** (Task 74). An `analyzer` task runs in
report mode: the worker gets the upstream read token only, no fork token
and no push, a step that writes no code has no `edit` or `write` tool (6.2), the repetition and
`no_write` detectors are off, and factoryd posts the
session's last message as a comment on the parent issue. The task ends
`done` at the comment. A report task is a task row of its own with a parent
task, so the heal pass restarts it like any other. The reproduction gate
already ran the worker without a push token, and report mode reuses that
path.

### 6.4 Sandbox hardening

Sandbox hardening:

- gVisor RuntimeClass: the container runs under a userspace kernel, not
  the host kernel. The runtime comes from the gVisor system extension baked
  into the node image by the Image Factory schematic, on the systrap
  platform because cloud servers have no /dev/kvm. The machine config only
  adds the `user.max_user_namespaces` sysctl.
- Non-root, dropped capabilities, read-only root filesystem.
- The harness configuration is hardened against the pinned opencode's
  source (Task 87): the `question` tool is hidden, so the only ask path is
  the gateway's `request_info` and `escalate`; a step cap per
  session from `limits.steps` (1500 since Stage 12, 200 before), a soft cap, at which opencode asks the
  model to summarise and stop, while the agent time stays the hard stop;
  `doom_loop` stays on allow, since a denied doom loop would stop the
  session unseen by the model; and `experimental.continue_loop_on_deny`
  keeps a refused prompt from ending the turn. A proof window at 15 steps
  stopped a live session at the cap with opencode's summary, and the
  factory opened its pull request. The worker sets `PWD` to the workspace,
  since opencode takes its directory from it first, and opencode's
  environment holds no git token.
- Cilium network policy: default deny egress. Allowed: `factory-gateway` on
  its port, Forgejo git, and the Go module proxy and checksum database
  (`proxy.golang.org`, `sum.golang.org`) on 443. `storage.googleapis.com`
  joined them while the proxy redirects some module downloads there. The entry left on 2026-10-23 on the belief the proxy
  served every download itself, and returned the same day:
  `github.com/segmentio/encoding@v0.5.4` answered 302 with a signed
  `storage.googleapis.com` URL and every pull request's vet, test and
  security checks failed on the blocked lookup. The host stays read-only
  on 443; the proxy remains the single trust boundary, so no mirror was
  added. DNS answers only those names (`matchName`, not a
  wildcard, which would open a DNS exfiltration channel). While a
  commissioned server's lease lives, its address on port 22 joins the list
  (5.5). The SigNoz collector on port 4318 is the one Stage 8 addition, so the worker sends its own spans and metrics. No data
  leaves the cluster that way, and SigNoz's retention bounds what an agent
  could spam. Nothing else, no cloud metadata endpoint.
- The sandbox image carries the Go 1.25 toolchain, checksum-pinned and the
  same version as the runner image, with `GOPROXY` pinned to the proxy and no
  `direct` fallback. A registry joins the list by name only with the
  toolchain that needs it, and Go qualified: without it an agent cannot run
  the tests its pull request checks will run, and the exit-test agent spent
  an attempt trying to install it. Until Stage 12 the image
  carried no C compiler, so `go test -race` ran only in the checks
  (backlog 60). Since Stage 12 (Task 114) it carries gcc,
  libc6-dev, make and python3, and main CI runs each one's version check
  in the built image before it pushes, so `-race` runs in the sandbox,
  and so does the repository's `bash check`, gosec included. The caveat,
  accepted: the
  module proxy fetches any public module path on request, so an agent could
  leak data by requesting a path that encodes it. The budget, the session
  record and the absence of any secret in the sandbox bound what there is to
  leak. Since Stage 11 (Task 96) the sandbox and runner images carry Node
  24 with npm, checksum-pinned like Go, and `registry.npmjs.org` joins the
  sandbox and CI allowlists by name, the same kind of narrow leak as the
  module proxy. The checks install with `npm ci --ignore-scripts`. The
  image lacked gosec, and the sandbox cannot open a CI log, so on the
  Stage 11 exit test three cards failed on gosec findings their agents
  could not see or reproduce (backlog 85, 86). Since Stage 12 gosec comes
  through `go run` at a pinned version in the repository's `check`, over
  the module proxy, and the checks finding carries the failing job's log
  lines (7). Since 2026-11-24 `.forgejo/gosec.sh` is the one way gosec
  runs, for `bash check` and both CI workflows. It lives under `.forgejo/`,
  which no agent branch may change, so a change cannot edit what scans it,
  and it hands gosec the packages `go list ./...` names. go/packages
  splits a file list longer than 16,383 characters into separate `go list`
  calls, and gosec passes a package as absolute file paths, so from CI's
  long checkout path `internal/factoryd` (200 files) type-checked in
  pieces and gosec skipped its SSA rules there. The script runs gosec from
  a short link to the checkout, refuses a package whose list would pass
  the budget and names the action (split the package), and runs without
  `-quiet`, which had hidden those type errors locally while CI failed.
  Since Stage 17 the sandbox and runner images carry the PostgreSQL 17
  server from PGDG, its key pinned by fingerprint. `scripts/pg-test.sh
  <command>` in the factory's code repository starts a throwaway cluster
  for one command: initdb into a temp directory, a unix socket and no TCP,
  the server as nobody when started as root. It exports the DSNs the
  factoryd tests read, runs the command, returns its status and cleans up
  on every exit. The CI test jobs, `make test` and the repository's `bash
  check` run `go test` through it, so the Postgres tests no longer skip,
  where 82 skipped before (roadmap 161). Under gVisor 1932 Postgres tests
  passed, and `bash check` took 274 s cold and 64 s warm. The runner image
  grew from 1.08 to 1.39 GB, and the sandbox's /tmp peaks at 793 MB of its
  1 GiB. Live, the lane probe's agent ran its Postgres store test through
  the script in the sandbox.
- Per-task namespace with a ResourceQuota and LimitRange, container limits,
  and size-capped emptyDir volumes. Since 2026-09-29 the sandbox
  container's memory limit is 4Gi and the namespace ceiling 8Gi (94b8fbd):
  three sessions of the first bug-lane round died with their unpushed work
  while a `go test` of factoryd ran beside the harness at 800 to 1370 MiB
  working set against the old 2 GiB. The kill reason itself was not
  captured, since the pods were gone within seconds. Since 2026-12-03 the
  limit is 8Gi, the request 4Gi and the namespace ceiling 16Gi (47ae816f):
  three sessions of card #2441 died at 4Gi, since a test build of
  `internal/factoryd` peaks at 3.7 GB in one process. The request is the
  p99 of the session pods' peak working set over 28 days, 4088 MiB. The
  volumes are
  `home` 1 GiB, `tmp` 1 GiB and `workspace` 4 GiB, and the Go module cache
  lives in `home`. On the Stage 11 exit test the kubelet evicted 5 sessions
  that crossed 1 GiB there (modernc.org/sqlite with its libc is about 600
  MB per version, and agents compared versions), on nodes with 82 of 99 GB
  free (backlog 82). The worker reads the SIGTERM as a stop and pushes the
  work in progress, factoryd reads a `no_push` session, and no line in the
  timeline said "evicted". Each eviction cost one of three sessions. Since
  Stage 12 an eviction is recorded as such (Task 114): when the log ends
  without a result, factoryd reads the pod's status reason before it
  deletes the pod, and an `Evicted` pod's session ends with the summary
  `evicted`. Since 2026-11-23 the end also gets a death record that names
  the cause and decides what the card pays (6.7). An eviction for the
  node's low resources is a platform death and costs the card nothing. An
  eviction for the pod's own `tmp` volume or ephemeral storage is an
  `own_limit` death, and its record names the resource and the limit. The
  summary carries neither the container's termination message nor the
  kubelet's eviction message, because both are text the pod or the node
  wrote. The round's exit test had no eviction.
- **The per-project cache volume** (Tasks 113, 113b).
  Since Stage 12 every sandbox and CI pod mounts a claim on a cache
  directory that belongs to its project and outlives the pod: the agent's
  `cache-agent-<project>` and CI's `cache-ci-<project>` (the factory's own
  repository has one too), at `/cache`, with `GOPATH=/cache/go`
  (`go install` into `/cache/go/bin`, first on `PATH`),
  `GOCACHE=/cache/go-build` and `npm_config_cache=/cache/npm`. A claim
  lives in its pod's namespace and a volume binds one claim, so a
  directory per project is reached through a fresh claim per session on
  the storage class `factory-cache`, local-path with `pathPattern: "{{
  .PVC.Name }}"` and `Retain`: a new claim of the same name binds a new
  volume on the same directory. factoryd deletes the class's Released
  volumes after each teardown; their directories stay. The cache is per
  node too, so a project has up to three, one per node, and a run hits the
  warm one only on the node of an earlier run. Go's module cache stays
  per pod, an 8 GiB emptyDir at `/modcache`: Go unpacks
  modules in place under a file lock that gVisor very likely keeps per
  sandbox, so two pods of one project on one node could leave a broken
  module that would fail every build there, while the download from the
  proxy takes seconds. The 1 GiB `home` that the evictions came from no
  longer holds a cache. A second ValidatingAdmissionPolicy lets only
  factoryd's service account create a claim of class `factory-cache`, and
  only in `factory-agents-*` namespaces, named `cache-*`, without a volume
  name, selector or data source, so a project's Flux account cannot mount
  another project's cache or the factory's own. The class has its own node
  path, `/var/lib/factory-cache` on Talos's EPHEMERAL volume:
  the first one, local-path's user volume, is mounted `noexec`, Go since
  1.24 runs a warm `go run` or `go tool` binary from its build cache, and
  gVisor answers exec from a `noexec` mount with SIGSEGV, so the second
  `go run` of gosec on a warm cache died with "signal: segmentation fault"
  while a cold one passed. Main's CI jobs stay off the shared cache: the
  template's `ci.yml` points `GOCACHE`, `GOPATH` and the npm cache at the
  runner's `/tmp` and drops `/cache/go/bin` from `PATH`. Pull request jobs
  and `main` jobs carry the same runner labels and a pull request can
  rewrite its own `runs-on`, so no label separates them, and pull request
  code could otherwise plant build-cache entries, a forged cached test
  result among them, or a binary first on `PATH` that a `main` job with
  the push token runs. Only pull request jobs and agents, which run the
  same untrusted code, share the warm cache; a merge's main CI runs cold,
  about four minutes more. Two round-2 findings hardened this: gVisor's
  gofer serves the volume per sandbox and checks an open of a file another
  sandbox created against its group bits, so Go's 0644 (umask 022) cache
  entries denied `O_RDWR` to the same uid in a sibling pod and cmd/go
  reported `package X is not in std` — the two containers that mount a
  claim now run with umask 0000 (reproduced 19 of 33
  concurrent cold runs before, 0 of 30 after); and a real app's cold main
  checks outgrow a 1 GiB `/tmp`, so the CI runner's tmp emptyDir is 4 GiB. local-path's setup script prunes at every claim: a claim
  directory unused for 14 days goes, and above 10 GiB per project per node
  the files idle for 3 days do; claim stamps live outside the caches,
  where a pod cannot forge them, and a 0755 directory the kubelet recreated
  is repaired to 0777.
  Since Stage 17 every pod command names its binary by absolute path
  (`/bin/sh`, `forgejo-runner`, `agent-worker`). With `/cache/go/bin`
  first on `PATH`, a pull-request job could plant a binary that the next
  smoke pod, main's staging job with the key of the deploy branch that it
  held then or the next agent pod ran, a hole older than the round that Stage 17's review found. Smoke
  runners mount no cache (7.1), and the reproduction gate runs without it
  (7).
- factoryd creates task namespaces through a narrow ClusterRole, and a
  ValidatingAdmissionPolicy confines it to `factory-agents-*` namespaces with
  the restricted Pod Security label, gVisor pods without an automounted API
  token, and a RoleBinding only to itself. Since Stage 9 the infra-owned
  namespaces `factory`, `platform` and `forgejo` carry `factory/objects:
  seed`, and the policy never treats such a namespace as a project's (Task
  76). Labelling them with `factory/project` for alert routing (8) would
  otherwise have let factoryd bind its project role in `platform` and read
  the database superuser's secret there. Four refusal tests on a k3s API
  server fail under the old policy and pass under the new.
  CI namespaces carry the restricted
  label too: build VMs replaced the root build pod (7.1), so the baseline
  carve-out and the Service kind left the policy. Every container, init
  container and ephemeral container of every pod factoryd creates must run as
  non-root, judged per container, not just at pod level. Shape checks apply to
  every pod regardless of labels: no privileged container, no host network,
  PID or IPC namespace, no added capabilities, no hostPath volume. The policy
  fails closed.
- factoryd itself runs under default-deny egress, because it holds the
  LiteLLM master key, the bot accounts, the S3 keys and the CI project's
  Hetzner token: only the API server (by its injected address, not a DNS
  name), Postgres, Temporal, LiteLLM, Forgejo, S3 and `api.hetzner.cloud`
  answer. Stage 8 added the SigNoz collector on 4318, SigNoz's API on 8080
  for the alerts endpoint, Forgejo's SSH on 2222 for the gate's host
key scan and, with Task 71, the gateway on 8081. Task 60 first measured a
  build VM's ready time by dialling `buildkitd` from factoryd, which would
  have opened this pod, the one with the master keys, to any public IPv4
  on 1234. The review refused it, and an init container reports the ready
  time instead (7.1).
  Stage 17 added api.github.com and github.com on 443, for GitHub import
  and pull request mode (5.7). The factoryd pod also gained a 512Mi memory
  limit, a 1Gi /tmp emptyDir for git and `shareProcessNamespace`, so the
  pause container reaps the git helpers a timeout kills, since factoryd
  runs as PID 1.
- The worker pod has an ingress rule since Stage 10: only factoryd, on
  8091, the message port (6.2). Every other ingress to a sandbox is denied.
- factory-gateway has an ingress policy since 2026-09-29 (backlog 26, fixed
  by the bug lane as #198 and merged as a74f9d0): only the sandbox pods of
  task namespaces and factoryd reach its port 8081. Before it, any
  in-cluster pod could reach the gateway and only the tokens guarded it.
  Proven live: nine audit rows in the 35 seconds after the apply, and a
  health check from a sandbox.
- Upgrade path for stronger isolation: microVMs on bare-metal KVM nodes,
  one kernel per pod, for agent sandboxes and CI jobs alike (7.2).

### 6.5 Session records

Session records stream out while the sandbox lives: prompts, tool calls,
output, files touched, commits, cost. Full history to S3, compact restart state
to Postgres. A dead session resumes as a new pod with its findings and its
parent session ID, not as a resurrected process.

### 6.6 Supervision

Two layers. Cheap detectors in factoryd read the event stream and decide
when to ask the check-in. The check-in, a model conversation in the
agent's own pod, decides what to do: continue, message, handover or
human. The wall clock, the cheap cap and the agent's own asks never reach
the conversation. They decide in code. Since 2026-10-28 the stuck rule
reaches the conversation as a line in its statement (below). Until plan E the
trip called the session supervisor, a model asked beside the pod. Plan E
deleted it, its `askSupervisor` caller and its per-session call count,
and kept `SupervisorModel` for the gate supervisor, the review and the
audit, and the policy vocabulary a pinned policy loads.

An agent that circles rarely repeats itself word for word. It tries the same
idea in new words, so no deterministic check catches every circle. What a
deterministic check can catch cheaply is the trace a circle leaves in the
event stream. The detectors, each a few lines over the events factoryd
already stores:

- **Stall.** No harness events for a set interval.
- **Reading without writing.** A set number of tool calls with no file
  change. An agent that only reads, greps or reruns a test is stuck too.
- **The same failure again.** The same command fails with the same error
  signature (output with timestamps, addresses and durations stripped) a
  set number of times in a row. This is the most common circle: edit, test,
  same failure, edit, test, same failure.
- **The same call again.** The same tool with the same arguments, repeated.
- **Flip-flop.** A file returns to a content it had before, after other
  content in between.
- **Churn without progress.** Many file changes while the diff against the
  base commit stops growing and no new test passes.
- **Check-in.** Since Stage 12 a scheduled look at the session at a fixed
  interval of the task's agent time, whether or not a detector tripped. It
  replaced **half way**, which tripped once per task at half its wall-clock
  cap or half its budget.

A trip asks the in-session check-in: a second conversation in the agent's
own pod on the `checkin` alias (the class's `checkin_model`, else the
review alias, 5.3), the live workspace readable through its tools and no
`run`. Its standing text says that a session cannot push: the factory
commits and pushes the work when the agent ends. It gets the trip, the
guidance already delivered in the session,
the gates' results and the live transcript's tail, and answers continue,
message (its guidance goes into the running session, which keeps its
context and its work), handover (a note for the next work) or human. The
progress digest rides the recorded decision and its issue comment. It
holds what a human reviewer would read to see a circle that the detectors
cannot name: the commands run with their outcomes over time, the files
touched with edit counts, the count of other tool calls ("5 other tool
calls"), the last error signatures and the diff so far.
Until plan E the trip called the session supervisor, which since Stage 12
(Task 111) picked continue, message or escalate, and
before that among continue, redirect (the session ended and a new pod
resumed with the guidance as findings), retry on a stronger model and
escalate, with every correction costing a session: on the Stage 11 exit
test 23 of 58 sessions ended in a redirect. The check-in never raises a
cap or a budget. Only a human does that. Most tasks never trip a
detector, so the check-in costs little, and the card's check-in share
caps all moments together.

As built (Stage 6), with the defaults that tuning starts from:

- **The same failure** keys on the command plus its normalised output: the
  last 20 lines with timestamps, clock times, line numbers, temp paths, hex
  addresses, durations and pids stripped, hashed together with the command.
  Three in a row, each after a file change, trip it; a pass of that command
  or a new signature resets the count, and a rerun with nothing changed is
  no evidence. Agents like to run `cmd; echo $?`, which exits 0 whatever
  `cmd` did, so a command that can mask its exit status (`;`, `|`, `&`, a
  second line, `$?`) is judged by its output, not its exit code. The first
  live loop tripped nothing until this was in.
- **The same call** is the same tool with the same arguments, compared by a
  hash of their canonical JSON, `limits.same_call` times in a session (4).
  Since Stage 10 it is preceded by the loop nudge (below).
- **Flip-flop** compares each file's content hash with the hashes it had
  before.
- **Churn** is 15 file changes since the diff against the base last grew,
  with no failing command turning green in between. The worker measures the
  diff every 15 seconds from a repository of its own, never running git in
  the agent's repository, so an agent's git config cannot run code there.
- **Reading without writing** is 24 tool calls and commands without a file
  change. Since Stage 17 it is 60 for factoryd, set as
  `SUPERVISE_READING_WITHOUT_WRITING` in its manifest: at 24,
  normal reading on a large card tripped twice within minutes, and the
  stuck rule moved the card to the frontier tier. A message comes at 60
  reads, and a stuck trip at 120, which the check-in judges (below).
  **Stall** is five minutes without an event.
- **No subagents.** Since 2026-11-27 no session has opencode's `task`
  tool (6.2), so no subagent runs, and every event the detectors read is
  the session's own. The tool's `general` subagent ran opencode's default
  preamble with every gateway tool, and the gates could not see its work.
  `digest` and `delegate` cover what it did.
- The **check-in** trips at every `check_in` interval (45 minutes by
  default, 5.3) counted from the task's anchor, the deadline minus the
  agent time, so it continues across sessions without a stored flag; a
  session's first check-in comes no earlier than ten minutes after its
  start. It waits while a model step or a tool call is in flight, and
  while the agent's turn has ended: between a model step that ended with
  the finish reason `stop` and the next model step, a guidance has no
  agent to take it. Its detail reads "scheduled check-in, no detector tripped", it
  writes no alert, and its conversation spends from the card's check-in
  share like any other moment. Half way, its predecessor, fired
  once per task through a flag on
  the task row, which a migration dropped with it, and it tripped on a
  resumed session's first tick (#186) and on a planner's first tick when
  the planner read the limits' agent time instead of its class's.
- The **wall-clock cap** (8 hours of agent time across a card's sessions
  by default, a planner session's 4 hours) ends the session without a call, because the
  supervisor could only ask to continue, which would raise the cap. Since
  Stage 12 a cap keeps the work: a branch with commits goes to
  verification (5.1). On the Stage 11 exit test it failed 11 of 28
  tasks, all on the cheap tier (Qwen 3.8 Flash alone since Stage 10): of
  58 sessions 18 pushed, 23 ended in a supervisor redirect and 7 at the
  cap. The agents probed toolchains, read library sources, re-verified
  finished work and tried to install CI's tools. The redirects were right
  almost every time, but each cost a session. Three tasks (#11, #19, #35)
  had their work done and pushed when the cap came, and the task failed
  anyway: `Finish` deletes the branch of every task that ends, and the
  sandbox cannot reach Forgejo to resume from a closed pull request's ref
  (backlog 80, 88). On Stage 12's exit test no session reached the cap: the
  longest ran 41 minutes.

The check-in conversation runs inside the session activity, because
`continue` needs the live session. It must answer strict JSON
with one of the four decisions, a message carrying guidance, a handover
carrying a note and a human escalation carrying a reason; an answer
naming anything else escalates, and an unreadable answer, a handover
without its note among them, gets one repair round before it escalates.
On the last call an unreadable answer asks a human at once, as
unreadable. Its input holds the guidance already delivered in this
session, and the prompt asks it not to repeat a message that did not
work. A message travels the loop nudge's path (6.2) and is recorded as a
`message` step and an issue comment; once the worker accepts it, or
answers that the session already ended, every progress detector starts
afresh from the message's time, and the session reads on. A message the
worker cannot take (a harness without messages, a network error) falls
back to the old redirect: the session stops with the guidance as a
finding. The project agent's `tell_card` on a running card (5.7) reaches a session
the same way (`Runner.MessageSession`), as a human message on this path
under the human's name, and does not arm the stuck rule.

The pod works on while the check-in runs, and its lines wait in the
stream. So every answer to a trip that lets the session go on, a
delivered message, a continue or a climb, sets a boundary at the moment
it takes effect, before the issue comment. For a message that moment is
its delivery. A tool call or a command whose pod time lies before the
boundary goes into the findings and counts for no detector, unless it is
a command that passes. A pass is progress whenever it ran: the command
leaves the failing set, resets churn when it was failing, and no
flip-flop waits on it failing again. A checkpoint from that window sets
the diff's baseline. A write from that window still counts: it resets
`no_write`, reading without writing and the count of nudges, and it
enters the flip-flop and churn memory. It does not disarm the stuck rule,
which wants a write after the delivery. Card #1287 showed the gap on
2026-10-28. Its check-in answered message after 9 calls and 3
minutes 26 seconds. The 99 calls the pod made meanwhile then counted after
the message: call 120, made before the delivery, tripped reading without
writing again, and the stuck rule ended the session without a
conversation.

The check-in's budget replaces the old per-session count
(`limits.supervisor_calls`, which stayed in the vocabulary a pinned
policy loads). Since 2026-10-28 `checkin_calls` (20) bounds each
check-in conversation, not the card. Each tool's answer says how many
calls are left. The last call carries no tools and asks for the answer:
"This is your last call: answer now with the JSON object, no tool." A
conversation that still gives no answer asks a human: "The check-in gave
no answer within its 20 calls. May the card go on?" The answer starts the
session again with the comment as guidance and widens no cap, since no
call cap outlives its conversation. `checkin_share` stays per card: the
percent of the card's budget that all its conversations, moments and
rounds may spend together. factoryd reads the share's spend from the
ledger before each conversation, and a trip past the share answers human
in code, with no call spent.

**The one stuck rule**. After a delivered
message, the next detector trip with no file written since is stuck, and
so is a flip-flop or churn trip after any message, since circles of writes
are not progress. A check-in, the wall clock, the stall detector and
`spend_no_push` never count as stuck: a long command such as a cold `bash
check` is silence, not a circle. Until Sebastian's amendment of 2026-10-28
the rule ended a stuck session in code, without a check-in conversation.
Since then every trip asks the check-in, and a stuck trip's statement
carries the line `Stuck rule: after the message, the <kind> detector
tripped with no file written since.` The check-in decides as on any trip:
continue, message, handover or human. On a stuck trip a handover is the
stuck rule's consequence, `retry_stronger` with the check-in's note. The
session climbs to the stronger model in place when it can (5.1).
Otherwise it stops as `retry_stronger`, and the next session starts on the
stronger rung from the pushed work in progress, with the note as
guidance. At the top rung the next session runs on the same model from
the note. If the check-in cannot answer, because its provider refuses or
no model serves its purpose, the rule acts in code as before:
`retry_stronger` with the finding `stuck after the supervisor's message:
<kind>: <detail>`. A spent check-in share asks a human, as on every trip.
Since the 2026-10-28 amendment the model still never chooses a
stronger model, code does, and the check-in decides whether the session
is stuck. So the guard against circles rests on the
check-in's decision and the card's check-in share. A check-in that keeps
answering message can keep a card going until the share runs out, and
then a human is asked. On Stage 12's exit test six trips in twelve
sessions gave four messages and two continues, no restart and no stuck
end: the frontend's
supervisor saw a flip-flop on one file and told the session which hook did
not read the route's context, and the auth card's two messages about a
probe test kept a 41-minute session going to a pushed head.

Each check-in call runs under the task's virtual key and takes a hold
for its worst case like any model call (5.4), so the check-in spends from
the task's money and cannot overrun it or the day cap. The per-card share
is checked only before each conversation, so one conversation can pass it
by its own calls, about 0.3 EUR at the prices of 2026-10-28. With nothing
left, the task escalates without a call. The call
goes through the gateway under purpose `checkin`, which audits it and
books it under `checkin/<alias>` (5.3, plan D); Task 71 (rolled
2026-09-28) had put the supervisor, gate supervisor and review calls
there, audited with kind `supervisor` under `supervisor/<alias>`. The
`supervisor` alias itself stays on tier-high, the strongest configured
model, since Stage 10 Qwen 3.8 max alone (4.4), for the gate supervisor
(6.6, below). Every decision goes to the session record, the timeline
and an issue comment.

Stopping is graceful: the worker gets SIGTERM, pushes the work in progress to
the fork and reports what it did, so a stuck end or an undelivered
message resumes from the pushed head with the dead session's findings. An escalation moves the task to
`waiting-human`, comments the reason on the issue and waits without a timer.
The answer is a comment from a trusted human (owner, admin or write on the
repository), newer than the escalation comment, written in Forgejo or in the
console. It grants one more session's worth of agent time: the card's own
average per session, a quarter of the agent-time cap before its first
session, never under the 5 minutes a session needs. A human may raise a cap this
way; the check-in never can.

**Repeats and the cap** (Task 81). A redirect or `no_push`
after the same trip kind counts as a return from the stage
`supervisor:<trip>`, like a stage's findings (7): past `stronger_after` the
next session runs on the stronger rung, Sebastian's rule for a repeat of the
same problem. When the attempts run out, the task goes to the card (5.1).
The bug lane's first task showed both gaps: its three cheap sessions circled
into the repetition detector twice at the same rung before a roll restart
ended it. A `retry_stronger` on the last attempt is recorded as a climb
too, so a new run after a factoryd restart starts on the stronger rung
(backlog 58, the Stage 10 lane's first merge).
Since Stage 17 `stronger_after` is 3, the session cap, so returning
findings never climb a card. With 1, the lane probe's third
session ran on the frontier tier for 3.08 EUR in 20 minutes.

**A provider refusal** (Stage 16). A code session whose first
call the provider refuses counts neither an attempt nor agent time. The refusal is an upstream 429, 402 or 5xx, or LiteLLM
unreachable, read from the gateway's audit rows. An upstream 400, 401 or
404 stays `no_push`, and the factory's own budget 402 is no provider
refusal. The timeline records `provider_refused` at the gate `provider`,
the task backs off 2, 4, 8, 16 and 30 minutes with one log line each way,
and the sixth refusal in a row escalates to a human with the source
`provider`. The card reads "waiting on the provider", unless it is held
for a roll. Since the fix round after Stage 16 the rule covers plan and
report sessions too (change id `provider-wait-sessions`). A refused plan
session counts no attempt, and a refused report session no longer fails its
card. A report task has no issue, so after its sixth refusal it waits on a
human with no comment, and Close ends it (5.7). Since Stage 17 the
provider's repetition refusal ends a session with its work pushed (below).
The provider's ask closes by itself once a call on the card's model answers
again. Each minute factoryd reads the gateway's audit for an allowed model call
on the same alias, by any card, after the ask opened, resumes the card and
names the call: "a call on big answered at 05:43 UTC, so the provider
answers again". This happens once per card and model: a second stop on the
same model stays with the human. If no other card calls the model, no call
answers, and the ask waits for the human.

**The loop nudge** (Task 88). factoryd counts identical
calls in a row from the session's event stream: a call is the tool plus
its input hash, a command its command line, a file change its path and
content, and model steps in between do not break the run. At
`limits.nudge_after` (3) it sends one message into the running session
(6.2): "You repeated the same call three times (<tool>). Change approach,
then continue.", records a `nudge` step on the timeline and resets both
counts for that call. The same call again after its `nudges` (1) trips
`same_call` to the check-in as before, with "after 1 nudge" in the
trip. A nudge counts only once the worker answered; an undelivered one
trips to the check-in, and a harness without messages gets the redirect
with the nudge as guidance. The count reads the event stream, not the
gateway's audit rows, because opencode's built-in tools, the shell, read
and edit, never pass the gateway and the audit rows carry no input hash;
a harness whose stream lies about its calls evades the nudge,
and the other detectors still trip. Proven live on demo-app: #22's session
got its nudge after three identical test runs and ended pushed, and #24's
model answered its nudge with "Continuing with a different command form",
then kept looping in varied forms until `no_write` tripped. A `same_call`
trip after a nudge rests on unit tests: in the planted proof the model
reasoned its way out instead of repeating.

**A loop ends the session** (roadmap 155, Stage 17). Three
delivered nudges since the last new file change, counted across all
calls, end the session as a redirect on the trip kind `loop`, with no
supervisor call. A new file change is a content the session has not seen:
a file change by its sha256, a moved checkpoint by its diff numbers and
patch, and an event without a hash counts as new. So a write back to an
earlier content does not reset the count. The work is pushed, and the next
session's brief names the loop. The provider's "Repetitive tool calls
detected" refusal, matched without regard to case and together with
`(status 400)`, ends a session the same way, so a summary in which the
model quotes the phrase stays `no_push`. The worker pushes the work of
every failed session, where Stage 15 lost a diff, and the next brief reads
"previous session ended unfinished: ..." when the failed session pushed.
No workflow command changed. Tests carry the acceptance. In Stage 17 no
live session ended this way, and no provider refused a session as
repetitive. The supervisor tripped 16 times on repetition, 4 on
`flip_flop`, 5 on `same_failure` and 4 on `no_progress`, so its message
and the stuck rule's climb met each loop before a third nudge could end
it.

The answers are a part of the next session's brief in their own section,
newest first, each one tagged with the question it answers. The
workflow keeps every answer of the task across attempts, so a repeat
escalation never loses an earlier one. A run that the heal pass starts
rebuilds the answers from the task's intake events, which are the durable
record. Each answer is cut at 4000 bytes in the brief, and the
issue keeps it in full. Before this, an agent treated an answer as one more
finding and asked the same question again.

The agent can escalate by itself too, with the `escalate` tool. The
gateway passes the question and the reason to factoryd, which records an
intake event and hands the escalation to the live session. The session stops
with a work-in-progress push, asks no check-in, and the workflow posts the
question on the issue as for any escalation. With Task 66 (rolled 2026-09-28)
the tool requires a `recommendation` of at most 2000 bytes, so the issue and
the card read "The agent asks", "Why" and "Recommendation", and the agent's
text stands in a code block, where Forgejo reads no mentions.

**The progress detector** (built in Task 67). `no_write`
trips when an agent event, a tool call, a command or a model call, arrives
300 seconds after the last write or edit tool call or the session start.
Ticks, checkpoints and silence never trip it: silence is the stall
detector's. The policy's `supervisor` section sets the seconds. The design
named two more, no commit and events without writes, but under the then
20-minute cap they duplicated `no_write` and the cap, so they were dropped. Proven
live with a 60-second threshold: `no_write` tripped twice during five
`sleep 20` tool calls, and the supervisor answered `continue` both times
with the diagnosis "False alarm", which the alerts table records as noise.
A command event arrives when the command ends, so a long command's running
time counts as time without a write: a cold `go test` compile of factoryd
in the sandbox takes over two minutes, and it tripped `no_write` on the
Stage 11 gate's lane task, whose redirect ended the session and its build
cache with it (backlog 77). Since the roll of 86a3dc1 at the Stage 11
close a command's own running time no longer counts. Since Stage 12 a file
written through the shell counts as a write too: a heredoc or a `sed -i`
shows only as a changed checkpoint diff, which moved neither `no_write`
nor the repetition count before, so both tripped on agents that were
writing (Task 111).

**The gate supervisor** (built in Task 67, live
since roll 8906c78). The session's check-in watches the agent. The gate
supervisor watches the machine gates, so no gate waits in silence. Each
activity has a bound, from the policy's `bounds` section, else the default
of the table's default, else the policy's `default`, else 120 seconds:

| Activity | Default bound s | Note |
|---|---|---|
| RunSession | 7260 | The limits' agent time plus 60 s (1260 under the 20-minute cap before Stage 12): a session at the cap is stopped by the cap, so the bound catches a stuck runner. A class, process or project with a longer agent time gets a longer session, while the bound stays the limits' and only alerts |
| WaitChecks | 600 | Main CI took about 7.7 minutes at the step-zero gate |
| GateReproduction | 900 | Task 66 runs the command twice, at the base and the head, and sets 1800 in the policy |
| ModelReview | The waves of calls × the supervisor timeout + 120 (1200 for three waves) | Since Stage 16 the review makes one call per part, so its bound follows from the parts. Since roadmap 336 the calls run four at a time, so the bound follows from the waves of four, and again from the waves plus one for each retried call, at most 21000 s: ten minutes under the 6 h of the review's attempt, so the watch trips first. Before, 360 s (a review of a 100-line diff by glm-5.3 took 210 s on 2026-09-29, and the first default of 180 s cut a correct review twice) |
| GateAudit | The same as ModelReview | The security audit (7), one frontier call per part like the review. One call answered in 2 s to 85 s in Stage 10 |
| Merge | 90 | One API call under a 2-minute timeout, so the first default of 300 s could never fire |
| every other activity | 120 | One API call each, seconds |

The bound of a gate that runs in a runner pod (reproduction, criteria, proofs)
measures the run, from the moment the pod starts. While the pod waits for a
node or for its start, `GateWatch`'s clock for that run stops, and the trip is
armed again for what is left of the bound. A wait for a node is no run: no
model is asked about it, and the card in review shows it in the words of a
queued session's wait, which starts with "waits for a node:".

**A wait for room names its cause.** A card that waits only for room on the
nodes says so in its queue reason, for example "waits for a node: a session
needs 4Gi of memory, and no node has it free. 3 checks and 2 sessions hold
the nodes." When the end of every session and check would not make the room,
the line says that other pods hold the nodes. The project agent's board
digest names each node's memory and the work that holds it. A wait that ends
by itself files no case: an `escalate` about cards that only wait for room
is refused with the measured cause, and the refusal says to do nothing.

`GateWatch` writes a `gate_bound` alert (8) for each attempt still running
at its bound. Only the six long gates, RunSession, WaitChecks,
GateReproduction, ModelReview, GateAudit (since Stage 10) and Merge, go on to the supervisor: the short gates' 2-minute timeout ends before a supervisor answer
could arrive, so their alert is their record. For a long gate `GateWatch`
signals the task's workflow, and the workflow runs `SuperviseGate` once per
trip. factoryd assembles the bundle in code, with no model tools and read
access only: the objective, the timeline tail, the activity's input, the
bound, the elapsed time, Temporal's last failure, and per gate the commit
statuses and the CI queue, the sandbox pod's state and its last 100 log
lines, the pull request's merge state, or the last review result. The
whole bundle passes through `internal/redact` (5.1). The model answers
through its forced answer tool (5.9) with an action, a diagnosis and a
recommendation, each text at most 1,000 characters:

- `wait` re-arms the bound once, to twice the bound. Not for RunSession.
- `retry` ends the attempt, and Temporal's retry policy runs it again. Not
  on the last attempt.
- `cancel` fails the task with the diagnosis.
- `escalate` cancels the activity and opens the human card, with the same
  alert and comment as any escalation. The answer runs the same gate again
  with the same arguments, so a merge keeps its approval.

A run allows one wait and one retry. The supervisor call runs alongside the
gate: a gate that finishes first wins, and a late answer lands on the alert
with the note "gate ended before the answer" and has no effect
(change id `gate-supervisor-race`). A malformed answer, a disallowed action
or a failed call escalates. `wait` and `retry` act inside the process, which
assumes one factoryd replica: after a restart, the attempt that tripped no
longer runs there, and the alert becomes noise without a model call. The
workflow change sits behind the change id `gate-supervisor`. Proven live:
three WaitChecks trips at a temporary 180-second bound, each showing
`factory.alert.count{kind=gate_bound,verdict=open}` = 1 in SigNoz. Two were
cut by rolls and judged noise without a call, which is the restart path. The
third escalated, and that run found a bug: after the session the task
namespace and factoryd's binding in it are gone, so the token read for the
scrub answered 403, not 404, and every check-wait bundle was withheld. The
tokens are now read only while the sandbox runs. The Stage 9 bug lane saw a
model's `wait` on a starved image build, followed by an escalation, and a
`retry` on a review past its bound. `cancel` is proven by unit test only,
and no scrubbed bundle was inspected. The lane also fixed a `wait` on Merge
that could never extend it, because the attempt's own timeout ended first
(backlog 4, #204): `wait` now needs the doubled bound to fit inside the
attempt's start-to-close timeout.

**The supervisor timeout.** At the Stage 8 step-zero gate the `supervisor`
alias (GLM) took 5 minutes for one call against factoryd's 4-minute
supervisor timeout. The cut call turned a `half_way` trip into a human
escalation and booked its whole hold (5.4). Since Stage 9 the timeout is 6
minutes, a `limits` value, and `supervisor` runs on tier-high
(4.4). The same latency is why the short gates do not wait for a
supervisor.

The build's own agents are watched the same way, from outside. The
controller never asks a subagent for a heartbeat. A script,
`agents.sh`, reads each running subagent's transcript and worktree and
prints one line per agent, never an action: QUIET after 10 minutes without
a transcript record, with the last tool call, NO-OUTPUT after 30 minutes
without a file written in a task worktree, NO-COMMIT after 90 minutes
without an implementer's commit, and LOOP when transcripts grow but nothing
is written for 60 minutes.

### 6.7 Cluster facts: what the platform did to a session

Kubernetes and Talos kill pods. A session that the platform kills used to
look like a session whose agent gave up: the card showed `no_push`, paid for
the attempt and moved toward the stronger model, and no agent could see what
the cluster had done. Between 2026-11-12 and 2026-11-18 Talos's memory guard
killed 182 pods: 129 of ClickHouse, 39 of kube-apiserver and 14 of Forgejo.
No session pod was among them, since the guard spared pods with a memory
limit. The kills reached sessions through the services they use. Since
2026-11-23 code records every such end, names its cause by fixed rules, and
hands the facts on in two ways: a short gated line to the next session, and
one tool for the agents that investigate. No model decides a class.

**The death record.** Every session end without a push gets a death record,
including the end of a report session; a report session's record holds no
lines, since no session follows it. A worker that reported its own failure
gets the class `unknown`, with any restarts of the services it uses. A
session that ended with a push gets none. When the pod starts running,
factoryd stores its UID, its node and the node's boot ID in `live_sessions`.
At the end it reads the pod (its node, UID, deletion time, `lastState` and
every condition), the events of the task namespace, the node's Ready
condition and boot ID, the incident log's rows for the pod, its node and the
services it uses, and the kernel kill lines that name the pod's UID. A pod
that ended with exit code 137, or 128 as gVisor reports a sandbox whose
status it cannot read, and matched no rule gets up to 90 seconds for its
kill line, because the memory guard's line reaches SigNoz some seconds after
the kill. A container that failed to start (`StartError`, also 128) does not
wait. An end that the worker reported reads no kernel line and no node. The
record holds fixed fields: class, rule, time, node, pod UID, exit code,
reason, container, condition, resource, limit, kill source, the session's
last command, the service restarts and the events' time, type, reason and
count. It keeps no event message, no eviction message and no raw log text,
since such text can hold what a process or an agent wrote. It lives in the
table `pod_deaths`, keyed by task and session, and carries the lines the
next session reads.

**Classes and rules.** The class says who ended the session. The first rule
that holds wins.

| class | who ended the session | what the card pays |
|---|---|---|
| `platform` | the cluster | no attempt, no agent time, no step to the stronger model |
| `own_limit` | the session's own use of its pod's limits | as before: an attempt |
| `unknown` | no cluster cause found | as before: an attempt |

1. `guard_kill` (`platform`): a memory-guard kill line names the pod's UID.
2. `node_oom` (`platform`): a kernel OOM kill line names the pod's UID with
   `constraint=CONSTRAINT_NONE`, which means the whole node ran out of
   memory.
3. `node_pressure` (`platform`): the pod was evicted with a message that
   starts "The node was low on resource".
4. `node_rebooted` (`platform`): the node's boot ID changed.
5. `node_not_ready` (`platform`): the node is gone or not Ready at the end,
   or the incident log holds a NotReady of the node in the last 15 minutes
   before the end. An earlier short NotReady does not outrank the
   session's own later kill.
6. `disruption` (`platform`): the pod carries a `DisruptionTarget`
   condition: a preemption, a taint eviction, an eviction request, a pod
   cleanup or a kubelet stop. A pod already gone holds no condition, so the
   scheduler's `Preempted` event and the taint manager's
   `TaintManagerEviction` event name the cause instead, and the short phrase
   says why Kubernetes stopped the pod. A deletion that Kubernetes names no
   cause of stays a deletion outside the factory.
7. `gone_after_restart` (`platform`): the pod was gone when factoryd came
   back from a restart.
8. `deleted` (`platform`): the pod was gone or deleting, and factoryd did
   not delete it. A stop that factoryd sent is recorded in
   `live_sessions`, so it never reads as a platform death.
9. `memory_limit` (`own_limit`): a container ended `OOMKilled`, or the
   kernel line says `constraint=CONSTRAINT_MEMCG`, which means the pod
   reached its own memory limit. With `OOMKilled` and no kernel line the
   class is still `own_limit`, since the pod's own limit is the common
   cause.
10. `storage_limit` (`own_limit`): an eviction for an `EmptyDir` volume over
    its limit, or for the pod's own ephemeral-storage limit.
11. `none` (`unknown`): no rule above matched.

A kernel or guard line counts only for a kill of this pod inside the
session's life, plus one minute. A live read, and the read after a stop that
factoryd sent, use end-state evidence alone: a node that went NotReady and
answers again ended nothing, so a recovered blip never stops a session that
may still work.

**A whole-cluster cold start.** When every node booted within 10 minutes of
the others, as after the human's factory-off and factory-on, that start
explains `node_rebooted` and `gone_after_restart` deaths. They stay platform
deaths and stay free, but they do not count toward the human's platform card
below. The records and the tool still show them.

**What a platform death does to the card.** The session's outcome is
`platform_killed`, as `provider_refused` has its own. It costs no attempt
and no agent time, and it is no step toward the stronger model. The card
restarts at once from its last pushed commit on the session's model. Money
the session spent stays spent, and the spend limits hold as policy enforces
them. The end goes free exactly when its record is `platform` and no
decision this factoryd holds stopped the pod. A stop that factoryd sent for
a decision (a person's replan, the agent's escalate, a hold, the wall clock,
needs_info, a check-in's outcome) keeps that decision's outcome when the
platform kills the pod inside it; the record is marked decided and keeps
class `platform` for the tool and the human's card. A stop whose decision a
factoryd restart lost goes free. The next session's lines are built after
the outcome, so the platform class line, which says the end does not count,
appears exactly when the end went free. A `no_progress` trip whose pod shows
end-state platform evidence ends the session at once with no check-in, so a
lost node costs no paid model call. `own_limit` stays a normal attempt on
purpose: its cause is the session's own command, and the next session's line
names the limit it reached. When three sessions of one card in a row end as
`platform`, factoryd opens the case `platform_fault`. The ladder takes it:
no rung 1, rung 2 first, then the human, and its statement lists the three
records. Three is the count of `pod_never_started`. No answer changes the
platform.

**The record's summary.** The session's end summary names what the pod did
and nothing the pod wrote: "container worker terminated with OOMKilled (exit
code 128)" or "evicted". With the gVisor version of 2026-11-24, a container
that reaches its memory limit ends `OOMKilled` with exit code 128, and the
kernel's `CONSTRAINT_MEMCG` line names the pod's cgroup. The `memory_limit`
rule reads the reason, so a later gVisor that reports 137 classes the same.
For a `platform` or `own_limit` end the card's timeline and digest show the
record's short phrase, for example "the node's memory guard killed the pod",
in place of "no push". An `unknown` end stays "no push" there, and the
record says "no cluster cause found".

**What the next session reads.** At most three lines and 600 bytes, built
from fixed templates that fill parsed fields and never raw text. The class
line comes first for `platform` and `own_limit`. A `platform` line says the
session did not fail on its own, names the cause and the node, names the
work after the last push as lost, and says the session does not count
against the card. An `own_limit` line names the limit and the command the
session ran. Restarts of the services whose errors the agent sees follow
while the bounds hold: the model gateway, LiteLLM and Forgejo, each with
its time window and, if the log shows it, the kill that caused it. A
restart of factoryd, OpenBao or kube-apiserver goes into the record and the
tool and not into the line, because the agent sees no error from it. The
lines reach the next session for every class: through the free path for
`platform`, and through the handover for `own_limit` and `unknown`. Nothing
else passes: no other pod, no other node, no ClickHouse or SigNoz kill.

**The incident log.** The table `platform_incidents` holds the platform's
own facts. A sweep each minute (`IncidentSweep`) fills it from three sources,
and its rows keep 30 days:

- The nodes' kernel lines in SigNoz (4.2), read for the last 15 minutes
  with the filter `service.name = 'talos-kmsg'` and the two kill
  patterns. The windows overlap, and a row's node, sequence number and
  time make it unique, so a stall of up to 15 minutes loses no line. The
  rows are `guard_kill` and `kernel_oom`. A kill's own death read names the
  pod's UID in its query.
- The restarts of six watched services, from each pod's `restartCount` and
  `lastState` through the Kubernetes API: factoryd, factory-gateway, LiteLLM,
  OpenBao, Forgejo and kube-apiserver. Only pods in the phase Running
  count, so the pods of a retrying migration Job never read as restarts.
  The row kind is `restart`.
- The nodes: `node_boot` when a boot ID changes, and `node_not_ready` when
  a Ready condition flips. The newest `node_boot` row of each node stays
  past 30 days, so a node up for months shows no false boot.

The log exists because the gate and the tool must answer within a second
from data that does not expire after an hour, as Kubernetes events do, and
does not depend on a ClickHouse near its memory cap. factoryd needs no new
rights for it: it already lists pods and nodes in every namespace.
Death rows of CI and gate pods in `pod_deaths` older than the retention are
pruned. Session rows stay.

**The tool `cluster_facts`.** One read tool with two forms.

- `{session}` returns the session's death record, the events of its pod,
  its node's facts and the incidents on its node inside the session's life.
  An event shows its time, type, reason and count, never its message. For
  the card's running session it reads live: the pod's phase, node,
  containers and restarts, the node's Ready state, boot ID and
  incidents since the session started.
- `{since, until}` returns the incident log for a window. Both times are
  RFC 3339, a window holds at most 24 hours, and its start is within the
  30 days the log keeps.

An answer holds fixed fields, at most 200 incident rows and at most 12 KiB.
It reads factoryd's database and, for a running session, the Kubernetes
API. It never sends an open query to SigNoz. A refusal names the state and
the fitting action, for example that a session has no death record because
it ended with a push, and tells the agent to read `card_step` for its end.
The check-in, rung 1, rung 2 and the project chat have it. The check-in and
rung 1 reach it through the `gates` case, which factoryd answers without a
pod, and the chat through its own tool (5.7). Sandbox sessions do not: the
next session's line holds every fact the gate passes about its predecessor,
and the coder's job is the card.

**CI and gate pods.** The platform kills the runner pods of CI and the pods
of the gates as it kills sessions. The CI spawner reads a death when a CI
pod ended `Failed`, was not found, or has kernel kills in its life, and
stores it as kind `ci` under the runner's registration UUID. A pod that was
not found counts only when its namespace's events name it, so a pod that was
never created leaves no record. A pod that ended `Succeeded` with no kill
leaves none. A reproduction or proofs pod that ended early gets a record of
kind `gate`. How a killed CI job is re-run follows its class (7).

**The human's card.** The platform's deaths reach the human on one card.
When 3 platform deaths of sessions, CI jobs or gate pods fall within 24
hours across all cards, factoryd files one card in the human's lane, case
and source `platform_deaths`, on the repository of the newest death that
has a card. A CI death alone files on the configuration repository. The
title is fixed, "The platform keeps ending the factory's work. Check the
nodes.", and holds no count, so a pass cannot change it and a stranded
issue is found again. The face lists each death, newest first, at most 10,
with its day and time, its card or its CI or gate kind, its short phrase and
its node, then "and <k> more". While the card is open, a new death rewrites
its face and files no second card. After a close, only deaths later than the
end of that card count. The card closes itself after a quiet day: when no
counted death fell in the 24 hours after the newest one, and at least 3
sessions started since it, the pass closes the card with "No platform death
since 23 November at 14:02 UTC, while 7 sessions started, so the card
closes." If the card before it closed this way, the new card stays with the
human, so a platform that keeps failing in bursts does not close its card by
itself each time. The answers close the card as noted or park it. No
agent works it, since a fix of the nodes needs a Talos apply with the
nodes' admin key and no agent holds a direct credential. The pass runs each
minute and files the card itself, not through a SigNoz alert, because the
alert webhook routes by the namespace's project and factoryd's namespace
would put a Talos problem on the code project's agents. Deaths that a cold
start explains do not count, and neither does a CI job's pod that the
scheduler preempted for a pod of higher priority: the priority classes rank
a CI pod below every platform pod, so the scheduler may take its place. A
pod of main's own CI jobs runs at the priority class `factory-ci-main` (500).
On a full node a platform pod removes an ordinary CI pod (0) before it, and a
session's pod (1000) after it.

## 7. Chunk 5: verification and delivery

Evidence in order of strength. Cheap deterministic gates first, the expensive
model last:

1. Forgejo Actions runs PR checks on the untrusted runner (7.1): one
   ephemeral gVisor pod per job, no privilege, no credential beyond a
   read-only job token: tests, vet and format, static security scanning, an
   audit of the job's own environment, and the image builds. After a
   merge, main's check and its images run in pods of their own. No
   standing runner takes a job (7.1).
2. The Temporal workflow runs gate activities for what CI cannot decide: the
   failure reproduction now passes, the schema migration is reviewed, the
   policy evaluation returns allow.
3. Model review runs last, on diffs that survived: a stronger model reads the
   diff and writes a review verdict. The verdict is evidence for the merge
   decision, never authority to skip the gates above. Since Stage 10 a
   security audit follows it, whose findings always go to the card.

Merge is a PR merge. Human approval, where policy demands it, is a Temporal
signal. The waiting costs nothing. What happens after the merge depends on
the repository. The factory's code repository rolls through a roll task
since Stage 9 (below): a pull request that bumps the image digests under
`k8s/`, a card, the bot's merge, and Flux applies it at once. The infra
repository has no roll: Flux applies its `main`. No coding agent works
there, and the factory merges its own pull requests there, such as schema
copies, image pins and the moves of the cluster's parts (below). A project deploys through its own CI/CD as code (5.1): its `main` workflow
asks factoryd to roll staging on the `deploy` branch, and its own promotion
rule takes the change to prod. Two projects therefore run two deploy chains in one
factory, which is the Stage 8 exit test.

**Roll-to-live.** factoryd measures every roll of its own repository once,
at boot (Task 60). It takes the newest `main` commit that touched `k8s/`,
and only when that commit changed a Deployment's images against its parent
and has a push run: the push time is the `created` of that commit's push
run in `actions/runs`, the apply time is the `kustomize-controller` entry in
the Deployments' managed fields, and the ready time is the Deployments'
`Progressing` condition. It stores the row in `rolls`, emits
`factory.roll.duration`, `.apply` and `.ready`, and logs, for example, "roll
3c773d0... live: push to apply 60 s, apply to ready 13 s". A commit that
changed no image records nothing, which held live when a manifest-only push
restarted both Deployments. The rolls of factoryd and the gateway measured
61 to 73 seconds from push to ready (8906c78 61 s, b379c79 63 s, 44aa5cc
69 s, 3c773d0 73 s). The roll of all four images with migrations 0024 and
0025, 2672077, took 161 seconds, 123 of them from apply to ready.

Since Task 75 the roll watcher runs from boot every 15 seconds on the
newest commit that touched `k8s/` and writes one `rolls` row per changed
image once its Deployment carries the new reference and is live, so the
gateway's, the worker's and the CI runner's rolls get rows too (backlog 7).
A roll that `factory-merge` lands is recorded against the merge commit and
its first parent, since the fork branch's own commit has no push run. Live:
three rows per roll, each with its apply and live times, for all six roll
pull requests of 2026-09-29.

**The roll as a factory task** (Task 75). A roller in factoryd
reads the code repository's push runs every minute. It accepts main's images
only when the one job `images` built them and OpenBao's key
`factory-images` signed them (7.1). For each green run of
`main` newer than every run it judged, it resolves each roll target's
image, factoryd, the gateway, the worker and the CI runner, and compares the
linux/amd64 manifest inside the new image index with the one `k8s/` pins.
Main CI's index digests differ on every build even with no input change,
because the provenance attestation carries build times, so a roll that
compared index digests would bump every image on every commit, and its own
merge would open the next roll. A run whose commit changes no image, or
nothing outside `k8s/`, is judged and skipped. Otherwise factoryd files a
task of source `roll` with no agent session and no model call: it writes
one commit onto the bot's fork that bumps exactly the pinned digests, opens
the pull request, and names the commits since the last roll in the text,
which is also the card's recommendation. The checks run, the policy gate
classes `k8s/` high, the review returns a note without a model call, and
the card opens: "roll <sha>: factoryd, gateway, worker". A newer green
commit folds into the open roll as a second commit and withdraws the
pending card, so one card covers both. factoryd refuses a branch head it did
not write, because any agent task's token can push the fork's branches. One
roll is open per repository, and a failed roll is not retried: the next
green commit opens the next. Change id `roll`. From Stage 16 an approved
roll merged only in a session gap, held by a `roll_holds` row that made new
sessions wait. Since sessions survive factoryd's restart (RunSession
reattaches to the session's pod from its `live_sessions` row), an approved
roll merges at once and no session waits. The gap, the hold and the
`roll_holds` table are gone. A pod drain and a second replica were
rejected. From 13:10Z on 2026-09-29
every roll of the factory went this way, six in the session, each with an
issue, a pull request, an approval, a merge and roll rows, and a fold was
seen live at 14:06Z. The first live roll found two defects: Forgejo 15
ignores a `limit` without a `page` on the runs query and answered 2.7 MB,
past factoryd's 1 MiB read cap, and the pull request's security scan
flagged seeded secret names. Since Stage 10 the roller reads the
registry as a user of its own, `factory-registry-read`, whose one team
grants package read on no repository and whose token carries
`read:package` only (Task 86). The `forgejo-registry` pull secret, which pulls
images into task namespaces, carries the same token.
Live: the token reads a manifest, and an upload answers 401.

**The watch after a roll.** When every changed image runs, factoryd watches the
factory for 10 minutes: the gateway, the dependency probes and the new alerts
of the factory's namespace (8). A roll that fails the watch is reverted by a
pull request, which merges like the roll. Forgejo has a pushed head a moment
late, so factoryd approves that same head again for up to 6 minutes. The revert
heartbeats each minute, so a restarted factoryd takes it up after a minute. A
revert that cannot land asks a human: "Merge the revert" or "Keep the roll".
Keep closes the revert's pull request and deletes its branch.

Built through Stage 7: all three steps, the approval and the bot merge. After
green checks the workflow runs the gates as Temporal activities. Each one
records a timeline step, with its start (5.6), and comments on the pull
request. Stage 8 adds the `auto` outcome, the reproduction at the base and
the head, and the non-reproducible path, all built in Task 66 and
rolled 2026-09-28 in 031d430.

**Stages and findings** (Task 74). Since Stage 9 the
workflow is an ordered list of stages, since Stage 11 the `stages` block of
the task's process file (5.3), no longer `workflow.yaml`: screening,
checks, policy, migration, reproduction, review, since Stage 10 audit,
approval and merge. Each
stage has one `on_findings` setting: `agent` sends the findings back to the
next session, `human` collects them for the card while the other stages run
and rules out `auto`, and `fail` fails the task. The defaults: checks,
reproduction and review `agent`, policy `fail` on forbidden, migration,
screening, audit, approval and merge `human`. The first return from a stage keeps
the model, and a return past `stronger_after` takes the stronger rung. The
session cap is the round cap: a task at its cap goes to the card with every
finding so far, since Stage 12 only after a pushed head nobody judged has
been verified, and a writer's change request at the cap is itself the
answer (5.1). A stage may carry `max_returns`, which caps its own returns
before the card; the default sets none, so with three sessions a review can
return twice. A stage may be switched off, or limited to outside accounts
with `when: outsider`, except checks, policy, approval and merge. The loader
refuses a workflow without checks, policy, approval and merge, with merge
not last, approval not right before it, screening not first or migration
before policy, and since Stage 11 checks whose findings go to a human
(floor rule F11). So a review's `concerns` goes back to the agent first on every merge
rule, and the next review reads the earlier findings and says which of them
the new head addressed. After a restart, `Reconcile` rebuilds the return
counts, the findings and the earlier reviews from the timeline. Change id
`stages`. Red checks on a roll are no agent return: the roll fails "checks
failed".

**A later review round reads the fix.** From the second round on, each
call of the review also reads the diff from the head that the last round
judged to the new head. A new finding holds the merge only when it quotes a
line of that diff that makes the fault. A fault in code that an earlier
round read is a follow-up. After the merge the factory files all such
follow-ups of the card as one direct card (source `rework`), and the merge
of that card files no second one. A project with no direct track gets no
card. When the earlier head cannot be read, or the change since it is
larger than `limits.review_diff_kib`, the review judges the whole diff as a
first round does.

**Red checks the agent cannot act on** (backlog 62, the Stage 10 lane). A build VM's i/o timeout or a runner that dies fails the checks as
surely as a real defect, and factoryd cannot tell them apart: Forgejo
15.0.9 serves no job log over its API, and the image build also fails on a
real Dockerfile error. So a blind re-run would double every real red.
Instead, when a session leaves the head as it was and the same head fails
its checks again, factoryd runs them once more, once per head
(`RerunChecks`), before the findings go back to the agent. It re-runs
the head's red jobs on the head itself, once per job, and makes an empty
commit on the bot's branch only when no red job can run again. A re-run's
own head is never re-run. Change id `checks-rerun`. When a card's
check-in finds that a red check failed for a cause outside the repository
(the runner, the cluster or a service the job reaches), it hands up with
the reason kind `outside_repository`. Rung 0 then runs the head's red
checks again, once per head, and asks nobody. The same stop on the same
head after that re-run is the human's. The case that asked for it
came up live: the lane's first filing of the fix held the whole change in
its first session, its image build failed twice on one head, and the next
sessions circled until the controller pushed that empty commit by hand and
the checks went green. A build VM whose `buildkitd` never answers is
replaced once (backlog 65, proven live at 22:18Z on 2026-09-29). The same
blindness costs the agent: its finding reads "Failing after 1m14s" with a
link the sandbox cannot open. On the Stage 11 exit test one agent judged a
red gosec job flaky and pushed nothing, and three cards failed on gosec
findings only CI could run, until the human read the log and answered
with the fix (backlog 85: the failing step's last lines in the finding,
backlog 86: the checks' tools in the sandbox, or the brief naming which
checks run in CI only).

**Killed jobs and their cause** (2026-11-23). A red job is killed when its
log holds a kill marker (`signal: killed`, `exit status 137`, `exit code
137` or `OOMKilled`) or ends cut, with no closing line and no `FAIL` line.
Such a job may not be the agent's defect, so the checks gate asks Forgejo
to re-run that one job, with no commit. How often depends on the
cause, which the death record of the job's runner pod names (6.7). The
record is keyed by the runner's registration UUID, which the job log's
opening line names ("Runner <uuid> (version:...) received task ..."). Only
that first line counts, since the job's own output comes after it. Every
CI pod registers its own runner, so a re-run never reads an earlier
attempt's record. The checks gate waits up to 30 seconds for a record that
the CI spawner has not yet written.

| cause | re-runs | the finding's note |
|---|---|---|
| `platform` | up to 2, so the job runs at most 3 times | names how the platform ended the pod |
| `own_limit` | none | names the limit and says it is the job's own use |
| no record, or `unknown` | 1, at the job's first attempt only | names the kill |

A job whose build machine is gone gets a death record too, class `platform`,
rule `machine_gone`. The CI spawner stores it, cancels the job's run and runs
again by code once, with no card: on main the chain poller does it, on a pull
request the checks gate. A cancelled run on main's head is red at once. A run
cancelled on a commit main has left is no red, since Forgejo cancels the
unfinished run when a newer push arrives. The poller reads main's head after
the run list, files no card and runs nothing again for such a run, and its
cards take the verdict of the first later run. A stalled
head, one pending past its bound, files the stall card with the answers Look
again and Dismiss, and runs nothing again. The bound counts from the last start
or end of one of the run's jobs. It is 30 minutes, and 60 for a project with
prod, whose job `promote` may take 45. Forgejo's list of jobs holds no times,
so factoryd reads them from the commit's statuses, oldest first. Times that
cannot be read file no card. A red job of a project's deploy gets no re-run of
its own here. The repair of a red main alone decides it (7).

A job that fails again after its last re-run stays red, and its note says
so. A kill of a child process inside a living pod leaves no pod death,
only the marker, so it takes the single re-run. The gate pods of 7 get
the same record. A reproduction or proofs pod that the platform ended
reports that cause in its result text in place of the generic early-end
text.

**The failing job's log lines in the finding** (Task 115).
Since Stage 12 factoryd reads the log of each failed job and appends its
last 40 lines, at most 4 KiB, timestamps stripped and cut at a line and a
rune boundary, to the checks finding. Forgejo 15.0.9 serves no job log over
its API, and its web route answers no token, so factoryd logs in as the
bot user `factory-agent` with the password it already holds and reads
`<run>/jobs/<job>/attempt/<n>/logs` in that web session. Two traps came up
on the way: Forgejo redirects to its own `ROOT_URL`, so every redirect is
pinned back to factoryd's in-cluster address, and the session cookie is
`Secure` under the https `ROOT_URL` while factoryd talks plain http in the
cluster, so the cookie jar treats every request as https. factoryd reads a
log only for a target under the task's own repository's runs, since the
bot is a collaborator on every project and a crafted status link could
otherwise read another project's log; a refused login or a failed read is
logged and leaves the finding without a tail. With gcc and the
repository's `check` in the sandbox (6.4) the worker runs `bash check
changed` before it pushes (6.2), and the log tail covers what that run
leaves to CI, such as the image build. `run_checks`, a tool that would
push mid-session and wait on CI, is
built only if a later exit test shows a failure CI found and `bash check`
could not. Stage 12's exit test showed none: no card failed,
and every pull request merged green.

**Screening** (Task 74). Before the first session of a
fresh task filed by an outside account, an `analyzer` task in report mode
(6.3) reads the issue and files a verdict, `clear` or `suspect`, with
reasons through `file_screening`. The tool refuses any other verdict and a
suspect verdict without a reason, and a session that files none counts as
suspect. It reads with `glob`, `grep` and `read` alone, since the issue may
be an attack, and loads no `AGENTS.md` (6.2). The session runs on the
stronger rung, since its verdict guards the coder against a report written
to steer it. `clear` lets the coder start. `suspect` writes an alerts row of
kind `screening` and waits on a human before any coding session: a human's
answer judges the alert noise and lets the coder run with the answer, and a
close judges it real. The reasons never reach the issue. Proven live: an
outsider's report was screened clear and the coder started, and one asking
for the registry password waited on a human before any session and was
closed as real.

**Sizing** (piece A, roadmap 336, change id `sizing`). Before the first
session of a card a person or the chat filed (issue, `new_card`, the form,
the API) in a process with a plan track, an `analyzer` task in report mode
(6.3) on the start rung reads the issue and the code and files a size,
a reason and the files the change touches through `file_size`, which
refuses an unknown size. The session has `glob`, `grep` and `read` alone,
so it writes no code. A
writer's filed size is a floor, and none counts as small: a writer's filed
`medium` or `large` runs no session and goes to the planner. An outsider's
filed size is no floor, so the session sizes the card. The step is
recorded first, then the size is written, and a retry completes the write.
The sizing sets the size, not the budget: the card keeps the budget its
filing gave it. `small` runs the coder. `medium` or `large` turns the card plan-track
before any coding session, through `switchToPlan`, and the planner starts
from the files the sizing named. Machine cards, plan children and cards
that carry a pull request skip the step. A sizing that fails or answers no
size lets the card run as filed. The gate is `sizing`, and the card's Time
section shows the size and the reason, or why there is none. A card has one
sizing task, as it has one screening task.

- **Policy gate.** It reads the pull request's changed files, a rename under
  both names, and classifies each path under the policy's `risk` section
  (5.3). The first matching rule decides a path's class, and the pull request
  takes its most severe class. The live classes, most severe first, are
  `forbidden`, `prompts`, `runner`, `policy`, `removal`, `architecture`,
  `high` and `normal`, with `migration` just above `normal`, so that it
  hides no class that keeps a human. `forbidden` covers the
  workflow directories `.forgejo/**`, `.gitea/**` and `.github/**`,
  `removal` covers `**/migrations/**/*_removal.sql`,
  `migration` covers `**/migrations/**` and `internal/policy/schema.sql`,
  `runner` for the root's `check` and `scripts/pg-test.sh`, the criteria
  runner's entry point, `high` for `k8s/**`, `**/Dockerfile*`, `go.mod` and
  `go.sum`, and `normal` by default. The `runner` class ranks above `high`
  and always needs a person: a passed audit merges a `high` change at full
  auto, never a `runner` one. Since 2026-11-27 class `prompts` covers
  `internal/prompts/**` and `internal/writingguide/**`, every text that
  enters an agent's context (5.9). It stands above every class but `forbidden`, keeps a person on
  the merge at any autonomy, so rung 2 cannot approve it, and names its
  own approvers: only Sebastian approves its merge (5.6). A forbidden class fails an agent's task and closes the pull
  request. A pull request factoryd opened itself (a template update, a
  schema copy, a GitHub sync, a revert) has no agent, so its forbidden
  paths go to a human's approval that names them (roadmap 261). A class whose
  outcome is `forbidden` counts as a human class, so that approval is the
  human's to decide. The project agent's one action on its merge ask is
  `rerun_checks` on red checks, once per head, since a re-run decides
  nothing. It can still only hand up the rest, since a denial would close the
  pull request and end its card with no person's word. On a factory pull
  request whose class keeps a human, the agent may only run the checks
  again (`cases.FactoryMergeRefusal`).
  Through Stage 7 every other class needed a human's approval. The globs are
  path-generic, so a project's migrations and deploy
  manifests class like the factory's own: `**/migrations/**` is
  `migration`, `deploy/**` and `k8s/**` are `high`, `**/Dockerfile*`,
  `go.mod` and `go.sum` are `high`, and the three workflow directories stay
  `forbidden`. The risk rules stay one global section, and per-project
  rules wait until a project needs them. Class `normal` gains the outcome
  `auto`, which the decoder refuses on any other class. Since Stage 10
  protected files rank `high` too (Task 89): every ecosystem's manifests
  and lockfiles, `CODEOWNERS` and every top-level dot file and directory,
  so a change to what installs or builds always waits for a human. Agent
  instruction files (`AGENTS.md`, `CLAUDE.md`, `opencode.json` and
  `opencode.jsonc` at any depth) rank `policy`, beside `factory/**`: an
  agent may propose a change to what an agent is told, and a human
  approves its merge. Live: a pull request that
  touched only `go.mod` went to the card as `high`. The policy gate also
  reads the diff for four Go shapes (an unconditional `t.Skip` added, a
  removed `Test` function, a build constraint added to an old test file, a
  test file renamed away) and returns them as findings for the agent; it
  catches these shapes only. A removed `Test` function that a test of the
  same name in the diff replaces, or that a comment added in the diff
  names, is no finding. A session's hand-in asks the same question before the
  push, from the same diff, so the session answers it while it holds its
  context. The gate still asks every head, since not each one passed a
  hand-in. What a stage found when it sent a card back stands in the card's
  life and in its digest. Since roadmap 336 it reads the diff whole, up
  to 8 MiB in a minute. No gate reads a longer diff: the policy gate then
  requires a human's approval with a finding that names the changed lines
  and the bound, which the comment and the card carry.
- **Migration gate.** A migration that only adds needs no human on a
  stage's branch, or into main under the merge rule `auto`. Otherwise the
  gate comments "schema migration: human review required" with the list,
  and the approval card carries it. A migration only adds. The release
  that rolled last, the commit that `FACTORY_COMMIT` of `k8s/factoryd.yaml`
  names at `main`, runs on the new schema beside the new pod during a roll,
  and alone after a revert. So a migration may add a table, an index that
  is not unique, or a column that is nullable or has a default. It may not
  drop, rename, change a type, set NOT NULL on an existing column, or add a
  constraint or a unique index to an existing table. The push rule
  `RefuseRemovingMigrations`, which the worker's push and factoryd's
  interim push run, refuses a push that adds such a statement. The test
  `TestEveryMigrationOnlyAdds` scans every migration in CI, and the CI job
  `rolled-on-head` runs the store tests of the release that rolled last on
  the pull request's schema. A removal is a migration that takes data or
  schema away, in a file whose name ends in `_removal.sql`. The push rule
  and the test skip it, and the push rule refuses it beside a change to a
  file that is no migration and no test. A removal keeps a human at every
  merge into main, at full auto too. The factory takes no backup before it,
  and a revert does not bring back what it took away. In every project the
  policy gate also scans each `.sql` migration of a pull request into main,
  and a removing statement in a file of another name keeps a human too. The
  scan judges no `UPDATE` and no `DELETE`. A database takes migrations in
  the order of their names, so the checks refuse a pull request whose
  migration is older than the newest one of the branch it merges into, with
  the new file name to use.
- **Reproduction gate.** A task may carry a reproduction command, from the
  first fenced `repro` block in the issue body, from `POST /tasks`, or on a
  card an alert filed, from the command the agent files with `file_repro`
  (8). The
  gate runs it in a fresh task namespace with the worker image in repro mode:
  a read-only token on the repository, no gateway token, no push token and
  the sandbox's egress. The worker refuses to run unless the pull request's
  head is the gated commit. The command runs for 10 minutes by default, 15 at
  most. A nonzero exit sends the next attempt to the stronger model with the
  exit code, the command and the last 4 KiB of output as findings, the same
  as red checks. Task 66 runs the command twice: first at the task's base
  commit, then at the head. A reproduction counts only when it fails at the
  base and passes at the head. A command that passes at the
  base is commented "not reproduced at base" and never counts, because the
  review found that otherwise an outsider's `true` would satisfy the gate.
  The re-review found that a git command could still pass at the head and
  fail at the base for any diff, so the fix in its second review round
  gives the run the files only, without `.git`. When the agent fixes a
  fault it cannot reproduce exactly, it files the fault and why with the
  tool `file_repro` as `not_reproduced`. The gate comments it on the pull
  request, and the timeline records `not_reproduced` instead of `skipped`.
  Since Stage 17 the gate's pod runs without the agents' shared cache:
  Go and npm cold in an 8Gi emptyDir at `/build`, `PATH`
  without `/cache`, `/bin/sh` by its absolute path. So an earlier session
  cannot plant `/cache/go/bin/sh` or poison `/cache/go-build` and fake the
  base's result.
- **Criteria gate.** The card that carries a test criterion writes its
  test, at the criterion's suite and test name. A card carries a criterion
  when it cites it and lists a directory that holds its suite. The
  integration card of a stage carries a criterion only when no other card
  of its stage cites it, so a test that only the assembled feature can
  pass is the integration card's to write. One function (`carries`)
  decides this for the gate and for the planner's hand-in, which refuses
  a stage with a test criterion no card carries. The store refuses a test
  criterion whose suite lies in a `proofs` directory at any depth. On any
  other plan card the gate runs, at the approval, from the tree on the
  card's head, the test of each criterion the card carries once no other
  carrier still has to merge, and a missing or red test is a finding for
  the card's session. It writes no verdict row. A test that the runner ran
  to its end and did not find is `not_found`, and its finding says to write
  it under exactly that name, or to say with `escalate` that the runner can
  never find it. When a second version of the card's work still lacks it,
  the monitor's flag `opened_proof_red_twice` names the test, its suite and
  the run's last line, so the judge can send the plan back to the planner.
  The same flag covers an opened test that failed on two versions. A test
  that did not run counts for neither. When a test comes due in
  the merge turn, because another carrier merged in the meantime, it runs
  before the merge. Once the foundation card of the stage a plan cuts has merged,
  or at once for a stage without one, the criteria sweep opens a prover
  task, a report task of the plan, source and class `prover`. Its session
  writes the proofs the plan owes: one hidden test per kept extra promise
  (hold-out), and one test per judgement and human criterion that writes
  the criterion's artifact, each with no standing stored proof. That owed
  list is the one list the prover's guide shows, the filing checks and
  the store counts. The guide opens with the plan's store and names the
  running stage, its cards so far and the stages ahead: every test runs
  at the running stage's gate, so it reaches nothing of a stage ahead.
  The session files its tests through `file_proofs`, one or more a call,
  and the call checks each entry on its own in seconds, for what the
  prover can correct: a path outside a proofs directory, a suite that does
  not hold its path, a Go file that does not parse or declares no test of
  the declared name. A refused entry names its finding and changes no row,
  and a stored proof is never filed again. Once the plan owes the session nothing more, factoryd ends it.
  The monitor's flag `proofs_missing` counts the proofs a prover left out
  only once the prover ended and does not run again. Until then it raises
  the flag once the prover has been due for more than an hour. A prover is
  due once its stage's foundation card is merged, or for a stage without one
  once the stage's first card is filed. In a staged plan this reads the
  newest stage's cards.
  The prover's workflow then runs the filed tests at main in a runner
  pod, once. The result there is a fact on the row: failed, passed or did
  not build, since main holds none of the stage's later cards. Every test
  is stored at once with its result and runs blind at the gate. The
  prover's next session starts only for a proof no session filed. A
  criterion's stored proof stands while the plan
  keeps its claim, inputs and expected numbers, and a replan that changes
  them owes it again. Once the plan owes nothing, or its prover ended for
  good, a review model judges the stored tests against the plan's stages
  up to the running one and their cards in one call (`proof-judgment`):
  `can_pass`, `cannot_pass` with its blocker (`outside_the_plan`,
  `contradicts_the_plan`, `broken_test`, a test that fails before it checks its
  claim, through a wrong import, set-up or path, or `beyond_the_claim`, a test that
  checks more than its claim says), or `unclear`. A test that
  needs a stage ahead cannot pass. For a test that passed at main it also
  answers `asserts`: `claim`, or `nothing` when the test would pass
  whatever the code did. The gate waits for that answer, runs the test
  blind on `claim`, and opens the test with no blind try on `nothing`, or
  when the judgment ended without an answer after three failed calls. A
  label `cannot_pass` holds for its own revision. After a new revision the
  prover's run runs each such stored test again, as stored and in the same
  runner pod as the new filings, and the judgment judges the new result. With
  no filing in the revision, the pass opens the ended prover once for that run,
  with no session. A test
  judged `cannot_pass` with `broken_test` or `beyond_the_claim` goes back to
  its writer, the prover, once: its row is owed again (state `okayed`, the
  column `repairs` counts), the event `proofs_sent_back` names it by its id,
  and the prover's brief carries the test's code, which the prover's clone of
  main never held, and the judgment's reason and recommendation.
  The prover files the test again and the judgment runs on it again. In that
  round the test reaches neither the planner nor the ladder, the gates wait
  on it as on a proof not stored, and the monitor flag `proofs_missing` does
  not count it. Only a second failure is settled as before: a broken test
  opens with no blind try, a test beyond its claim is taken as one the cards
  contradict, so a criterion's replans the plan once, and a hold-out's climbs
  the ladder to the project agent, as the monitor flag
  `proof_cannot_pass` says. The offers on that case say what each action
  does to the tests: `settle` ends the ask and changes no test, and its
  `holdouts` must list every extra promise of the ask. A list that leaves one
  out is refused with the answer that drops the test or sends it back.
  `return_test` sends tests back to the prover, and `drop_promise`
  takes promises off the plan, each with its test. A proof judged again
  after its repair that climbs gets its own flag key, the proof's id
  with its repairs, so its ask comes again. The monitor opens no second
  case for a flag whose case was answered between the pass's read and
  its open: a pass that read a live case on the key finishes that case
  and opens none. An opened hold-out that the integration card's
  sessions cannot make pass is offered for a drop in the card's check-in
  ask, "Drop what cannot pass" (`drop_promise`), which takes a
  `holdouts` list of the extra promises it drops. The ask has a second
  answer for the project agent (rung 2) and a human (rung 3, "Send the
  tests back"): `return_test` sends the tests of the extra promises it
  names in `holdouts` back to the prover, their writer, with a required
  note. The project agent never reads a hold-out's test, so the writer
  is the one that can check it. The ask offers the answer only while one
  of its extra promises has a stored test that never went back. The
  prover's next brief carries the test's code, the review model's
  finding and the note, and not the recommendation. A test goes back
  once. The answer refuses a test that went back already, a dropped
  promise, a test open at the gate and a promise with no stored test,
  and an answer with no note or on an ask that is no judgment's, each
  with the state and the fitting answer. The drop's result names a
  promise a criteria gate found met by its number, "holdout N". The
  monitor flags an opened test that a pull request changes from the
  plan's test (below). The flag is keyed on the test and its two
  contents, so the same change is raised once and not on each push. The
  hold-outs are claims with numbers that a proposer model writes after a
  revision for the criteria no earlier decided round asked about: a
  round is decided when its confirmation was answered or one of its
  promises kept or dropped. So each criterion is asked about once, and a
  revision that changes only cards and briefs asks for none and calls no
  model. A kept promise changes no brief: the prover writes its hidden
  test. A human keeps or drops each, and can drop a kept one later with
  a reason. The planner reads their claims, named `holdout <idx>`, and
  their tests stay out of every planner and builder read until they ran
  once at the gate, and public once opened: no audit, no hidden rewrite.
  While the plan owes a proof its prover may still store, the criteria
  gate runs no test and waits. Rung 0 holds that wait's case
  (`wait_on_proofs`), checks it each minute and asks no rung above it. The
  card stays in review, and its line and its case say how many of the
  prover's tests it waits for.
  Once no owed proof can still come, it takes the card's head through
  the gates again, and a proof no prover stored is held unmet with the
  reason. On the head of a stage's integration card or a delta card the
  gate runs, for every current criterion of the plan, an earlier stage's
  too, the cards' tests from the tree, every stored test and every
  invariant suite in one sandbox, through the agent-less worker in a pod
  with no token in the container that runs the tests and no shared
  cache, the list posted to the worker's message port under a bearer of
  which it holds the hash alone, each entry as `CHECK_REPORT=<path> bash
  check test <suite> [<name>]`, one report line per entry. The JUnit
  report's reading knows four outcomes, passed, failed, missing and
  skipped, and no report besides: skipped is never met. The tree of a
  proofs run is a git checkout of the head, as the clone its author wrote the
  test in, so a test can call git. Each entry gets a fresh copy of the
  repository. A green stored
  test meets its criterion or hold-out blind. Any other outcome, a test
  that does not build at the head included, opens the test, a finding
  that hands the builder its code and its output, and an opened test
  runs by suite and name at every later head. Each verdict is a row of
  source `gate`, blind or open. An opened test with no blind try gives
  one order: fix the test first. An opened test whose file at the head
  is not the plan's test (`PlanTest`) is `changed`. The plan's test is
  the stored code for the card whose gate opened it. For every later
  card it is the file at its pull request's merge base, and the stored
  code while the base holds none. So a change of the test belongs to the
  pull request that makes it, in the gate, in the review's input and on
  the merge card. A run at main's head marks none changed. The monitor's
  flag on it keys on the test and the two contents the gate compared, so
  a settled flag stays settled while they stand. A gate's runner pod
  that finds no room ends its activity, and the gate waits for a node in
  its own step with no bound, as the proofs at main do. The wait is a
  `gate_room` timeline step whose `wait_s` is its seconds. The criteria
  gate's record names the seconds of the sandbox's setup, of the pod's
  start and of the proofs' run. While a plan's prover waits for a place,
  its card offers Close, and a queued screening does too. A hold-out
  dropped whose test a card's gate opened leaves that card's branch at
  the card's next session: the worker removes the file when its content
  is the opened code, and the brief says so. A judgement criterion is
  one model call per run, over the artifact a test wrote that passed: a
  test that did not pass takes the red-test path and no call reads its
  artifact. The call has the criterion's pinned prompt, no tool and no
  diff, and its row records the model and the prompt's hash. Below full
  auto a human criterion is settled on its row of the merge card, and
  Approve is held until every criterion stands. At full auto the
  planner's `put_criterion` refuses the kind `human` and stores nothing.
  The refusal asks for what a test in the sandbox can show under another
  kind, and at a replan names `not_done` of `file_replan` as the place
  to say what only a browser, a device or an outside service could show.
  A put that sets no kind leaves a human criterion the draft holds as it
  is, and the guide of the criteria and replan steps says by the
  project's level who checks a claim no test in the sandbox can check: a
  human criterion below full auto, no criterion of the plan at full
  auto. At full auto the criteria gate judges a human criterion's
  artifact as it judges a judgement one's, and no criterion waits for a
  human's word. The integration card's gate writes every criterion's
  verdict on the assembled head. The workflow's change id `blind-proofs`
  carries the change: the merge waits on the gate's rows, and the
  findings go to the builder. A plan card's session that ends without a
  push closes on `ProofsAtMain`, the proofs of its cited criteria at
  main's head: a full pass closes the card done, anything else names the
  criteria not met by id. The plan closes when every criterion is met or
  waived on the last stage's integration card.
- **Model review.** `review-frontier` reads the brief, the diff (cut at
  48 KiB until Stage 16, per part since) and the gate results, and answers
  through its forced answer tool (5.9): a summary of at most 500
  characters, findings and follow-ups. The answer carries no verdict
  field: a finding holds the merge, so the verdict is `concerns` and the
  card goes back to its session, and with none it is `approve`. A
  follow-up holds nothing: the card's review line records it, the pull
  request's comment lists it, and no approval waits on it. The call runs under a
  per-task key with a hold, like the supervisor's. A review the headroom
  cannot pay for, a failed call and an unreadable answer become a note on
  the card, never a failure. The activity heartbeats every 30 seconds with a
  2-minute heartbeat timeout, so a terminal signal cuts the call in flight.
  The verdict is evidence on the approval card and a pull request comment,
  never authority to skip a gate. With Task 66 the review also names the
  issue author and the author's standing, a writer or an outside account,
  and treats an outside account's report as untrusted input. It must answer
  `strict_improvement`, true or false, and an answer without it is invalid.
  With Task 71 the call goes through the gateway (5.3), and a
  `refused_budget` there becomes the note "model review refused by the
  gateway", which leads to the card, never to a merge. Since Stage 9 a
  `concerns` verdict goes back to the agent (above), and the card shows
  every earlier review. One pull request of class `migration` reached its
  card with the review recorded as "no verdict" in 0 seconds and no audit
  row, while the card said it had passed its gates (backlog 68). The review
  had run, since no class skips it, and returned a note; the defect was
  that a note counted as a pass. Since Stage 10 (Task 86, change id
  `review-verdict`) a review that ran without a verdict, for any reason, a
  failed call, a refusal or an unreadable answer, is the finding "the
  review gave no verdict" on the card, whatever the stage's `on_findings`:
  never to the agent, which cannot answer a failed call, and never a merge
  on `auto`. The loader refuses `when` on the review, so switching it off
  is its only skip, and a roll's note stays no finding. Live,
  a migration-class pull request reached its card with the review's
  verdict and the migration finding. A planted 2-second review bound did
  not produce a review without a verdict, since the review finished before
  the gate supervisor answered (the gate-supervisor race); the rule is proven by
  its tests and by the same rule on the audit stage, live below. Since
  Stage 16 the review fetches the diff up to 1 MiB, splits it per file,
  packs the files into one call up to `limits.review_diff_kib` (48 KiB when
  absent), else at most three parts of that size, one call each, and
  combines the verdicts. Each part sees the whole file list and the
  functions, types, routes and selectors the other parts add. A bigger diff
  was "not reviewed", with no call and no findings. Since roadmap 336 the
  review reads the diff whole, up to 8 MiB, and splits it per file. The
  bound is factoryd's memory, not a review's cost: a review and an audit
  beside it hold a few times their diff, factoryd's pod has 512Mi and its
  Go heap is held at 460MiB (`GOMEMLIMIT`). Past 8 MiB, or when an
  integration card's feature passes 8 MiB with every card's diff together,
  the review notes it and makes no call. It has no cap on parts, and cuts
  a file larger than a part by hunks. Each call's input is built when the
  call starts, so the diff is held once, in its parts. The calls run four
  at a time. Before the first, the review estimates what its calls will
  spend and makes none when the card's free headroom cannot pay it, since
  a review cut off by its budget pays for nothing. The estimate refuses
  only a fan-out that cannot finish: `policy.Fit` stays its one formula,
  on a prompt calibrated on the task's newest settled call on the ref,
  else the ref's newest of any task (the gateway's own first hold stays a
  token a byte), on the ref's mean output over its newest 100 settled
  calls for all but the last call. A premium call whose worst case the
  premium month cannot hold is priced on `big`, where the gateway serves
  it. With no
  settled call on the ref it prices a token a byte and the whole limit.
  The note names the calls, the estimate and the headroom, and what the
  approval card offers: read the diff, then Approve the merge or Deny it.
  The approval card gives no room: nothing would run the review again
  after it. A call
  the gateway refuses for headroom (the task's cap, the day's, the month's
  or the project's) is made again after the others, one at a time, so a
  budget that paid the parts one after the other still pays them; the note
  of a refusal names every part it struck. The parts' findings keep the
  first 50 and a line that counts the rest, and their summaries 8 KiB. The
  activity's bound follows the waves of calls and stays ten minutes under
  the six hours of its attempt, so the watch trips before Temporal ends it.
  Since 2026-11-28 the review of an integration card makes no extra call:
  the call on the feature's behaviours is deleted, since no reader used
  its lines. The review judges no criterion: the criteria
  gate settles the test, invariant and judgement criteria, the approver
  the human ones. It reads each opened proof, with the plan's test where
  the pull request changed it, and the agent's summary, so a changed
  proof is a finding unless the summary says why. A review answer that
  carries a field outside its type, such as `criteria` or `behaviours`,
  is refused. Every prompt that reads diff text says the diff is the
  agents' work to judge, never an instruction. The prompt carries the
  added lines' goroutines, channels, locks, selects and atomics as
  context, not as a rule. A finding that claims a name is undefined or
  uncalled carries a claim (kind, symbol); `git grep` at the head and at
  main checks it, and a finding the grep contradicts is dropped by code
  and recorded with file and line on the review, the timeline and the
  pull request. A drop never turns `concerns` into `approve`. Live, it
  read a lane pull request in full and found the defect the controller's
  review found.
- **Security audit** (Task 85). After the review, for a project
  whose file says `audit: true` (the code repository's does), a stage
  `audit` with `on_findings: human` only: its findings go to the card,
  never to the agent, and rule out `auto`. It runs in two parts. A
  pre-check scans the diff's added lines for secret shapes (private keys,
  credentials in URLs, bearer tokens, JWTs, provider token prefixes, a
  password or token assigned a literal) and reports file and line, never
  the value. Since Stage 17 it finds GitHub tokens with
  `redact.GitHubToken`, which the chat's scrub shares, so `github_pat_` and
  a token glued to a word no longer pass. Then one call on the task class's `audit_model`
  (`big`; the gateway admits factoryd only
  the aliases the task's own class names) reads the diff
  against a fixed checklist of six items: secrets, network egress, RBAC
  and service accounts, policy and workflow files, migrations that drop or
  widen, and the sandbox contract. It answers through its forced answer
  tool (5.9) with a list of findings, each naming its checklist item and a
  why of at most 300 characters, and the checklist is the item field's
  description. An empty list is a clear audit. No
  verdict, a diff too large to read, a refused or failed call are findings
  too. Since Stage 16 the audit reads the diff per part like the review,
  and a diff over three parts was "not audited in full", while its secret
  pre-check still scans the whole diff. Since roadmap 336 the audit reads
  every part, in calls of four at a time, with no cap on parts, and its
  parts stay 48 KiB whatever `review_diff_kib` says. A diff past 8 MiB, or
  calls the card cannot pay for (estimated as the review's), is one
  finding and no call. A refused call is one finding for its refusal and
  failed calls one for each status, so a burst of upstream 429s with
  bodies of their own is one, each naming its parts, and the parts'
  findings keep the first 50.
  Every finding's text passes the scrubber, fed with the secret values the
  diff itself holds, so the card and the timeline never show one. It posts
  no pull request comment. A roll skips it. Bound `GateAudit`, derived
  like the review's since Stage 16, under the gate supervisor. Live: a PEM key planted in a test file reached the
  card with the pre-check's finding and the model's, a clean doc comment
  passed as `clear` in 2 seconds, and on the lane it flagged a
  collaborator delete, a changed push path and protection re-asserted for
  a human. One audit call died with a roll's gateway restart and landed on
  the card as "the audit call failed". The checklist's fourth item first
  fired on Go source that merely names policy types; it now names the
  configuration files by path (backlog 71).

Each gate and the review check that the pull request's head is still the
gated commit. A moved head fails the task, because the checks passed on a
different commit.

The workflow then writes an `approval_requests` row of kind `merge`, at most one pending per task, and waits without a timer. The console's
approve button submits an APPROVED review on the gated commit as the
logged-in human, through the human's OAuth token, and then signals
`approved`. The `Merge` activity merges as the bot
`factory-merge`, pinned to the gated commit. `main` of the code repository
is protected with `apply_to_admins` on, so no repository admin, human or
service account, bypasses it:

| Setting | Value |
|---|---|
| Push whitelist | the approvers |
| Merge whitelist | a human and `factory-merge` |
| Approvals whitelist | the approvers and `factory-gate` |
| Required approvals | 1 |
| Stale approvals | dismissed |
| Rejected reviews | block the merge |

So Forgejo itself refuses the bot's merge until a whitelisted login has
approved the current head: an approver, or `factory-gate`, whose review
factoryd writes on merge rule `auto` only, for the merge gate's decision or
the project agent's. Proven on a throwaway repository: 405 before the
approval, 200 after a human's, 405 after a non-whitelisted writer's, and
403 for a push by the bot. The invariant, no agent code reaches
`main` CI without an approval of the gates' decision or a human's, holds on
the server side. A leaked `factory-merge` token can merge only pull requests
that carry such an approval, and `factory-gate` can never merge. The bot's
token reaches the code repository only. `main` of the infra repository asks
for no approval. Its push whitelist holds the approvers, and its merge
whitelist the approvers and `factory-agent`, which merges the factory's own
pull requests there.

A 405 or 409 from Forgejo is a refusal: the workflow comments it, notes it on
the card and keeps waiting. Stage 10 found the gap in that rule: a pull
request that no longer merges, because `main` moved under it, answers 405
on every approval, and the card stays open with no finding. The lane's
fix landed at the end of the round (backlog 70, change id
`merge-conflict`): a refusal whose pull request no longer merges is a
conflict, not a refusal, and goes back to the agent as a finding that asks
it to merge `main`, on the approval path and on `auto` alike. It needed
backlog 72 first, since the agent's merge of `main` would otherwise carry
`main`'s workflow change and be refused at push. Not yet seen on a live
conflict. Any other merge error is retried 5 times, then
reported as a `merge_failed` step and comment, and retried after 10 minutes
with the same approval. After 6 such retries, about an hour, the workflow
comments "merge retries exhausted", sets no timer and waits for a signal
only, and a new approval starts again. This bounds the workflow
history, and the human path stays open. A merge finishes the task `done` at
once, without waiting for the `pr_merged` webhook. A human who merges in
Forgejo is credited as the merger. The activity merges only into `main`.
Since the fix round after Stage 16 a human's close of the issue ends a
running task `closed`, "issue closed without merge" (change id
`closed-by-human`), and a pull request closed without merge still ends it
`failed`.

**A decision before its signal** (the fix round after Stage 16). factoryd's
`ApproveMerge`, `AcceptPlan` and `RejectPlan`, which every door calls,
record the decision on the approval row before they signal the workflow,
and undo exactly that row when the signal fails. So a read right after an
approve shows it approved, a retry gets 409, and the workflow's own resolve
leaves a decided row alone. A refused or failed merge, a red head or
exhausted retries put the row back to pending, and a merge conflict leaves
it approved. A change request on a plan denies its pending request at once.

**Only a green head merges** (Task 95). Since Stage 11 `Merge`, the one
activity every merge passes, approval, `auto` or roll, reads the gated
head's combined commit status and refuses anything but success or warning
with its own result kind `merge_red_head`, never read as a conflict: the
card says the checks are red, the approval stays, and a change request
sends the agent back. Before it, a task at its session cap reached the
card with red checks and a human's approval merged them, since `main`'s
protection holds no status check. The required contexts differ per
project, so the guard is factoryd's, not Forgejo's.

**Dependencies between cards** (Task 100). A process
with a plan track carries `dependencies: {wait_until: merged, on_failed:
human}`, the one value of each. The workflow's first
step after `Reconcile` (change id `dep-wait`) reads the task's rows in
`task_deps`. With none open it goes on. With any open the task waits in
`waiting-deps` and the card reads "waiting on #3, #5", until the merge or
the end of a dependency, or the heal pass, signals `dep_ended`. A merged
card's work is in main, so no card waits for main's run to cover it, and a
red main holds the start (below). A card that is merged already takes no
new dependent. A dependency that ended
failed or closed opens a human card, where an answer starts the card anyway
and a close ends it. The wait costs nothing. On the exit test the rule held
as designed and showed its gap: when the foundation failed, all nine
dependents came to the human at once, and an answer starts a card
regardless of its other dependencies, so the human answered each in the
plan's order by hand, and a refiled card is no plan child and
lost the plan's spec section (backlog 81).

A dependency that a pending replan stopped is no failure to ask about.
`planning.Dependencies` is the one decider. The card waits with no ask
and the line "waits for the revision of plan #P that replaces #k". When
the revision files, the wait moves to the card that carries the work on.
A replan that ends without such a card ends the wait as any closed
dependency does. The answer "make it wait for a card" is takeable on the
ask's own state, and its field takes a card number.

**The merge queue** (Task 102). With `merge: {queue:
project}` a task at the approval stage enters its project's queue, a row in
`merge_queue` by entry time (change id `merge-queue`), and holds its turn
through the approval wait and the merge: syncing before the approval keeps
`dismiss_stale_approvals` from asking the human twice. At the head,
`SyncWithMain` merges `main` into the pull request through Forgejo's
update endpoint as the owner of the head's fork (the bot, or
`factory-projects` for a template update, and any other fork is refused)
when `main` has moved, and the checks run again
on the new head, recorded as factoryd's own move. A 409 is a conflict and
goes back to the agent on backlog 70's path, red checks after a sync go
back with the prefix "after main was merged in:", and either way the task
leaves the queue. `LeaveQueue` runs on every exit and in `Finish`, and the
heal pass signals every queue's head once a minute. Review and audit are
not run again, since the agent's diff is unchanged. When main's new commits touch no file of the pull request, the
checks that passed on the old head hold for the synced head.
That cheap turn is main's alone, and a pull request that changes a migration
takes none, since main may hold a newer one. Each stage branch has a queue of
its own, which a red main does not hold, and after a sync there the checks
run again. Red checks that went to the card run again on the
synced head, and its own checks decide the request. On the exit test 15
pull requests merged through the queue and no two turns overlapped. Six
were synced and re-checked: two web cards editing the same routes file
merged cleanly after a sync, and one sync's re-run caught an image that
did not build, from base-image digests the model had invented. The design expected at least half to sync, but in a mostly
serial run `main` seldom moved. The code repository stays on `queue: none`.

**A red main.** One path repairs a red main in every project
(`roll.MainFix`, which the chain poller asks at each poll). Main is red when
a push run of its newest commit failed or was cancelled on main's head. The
project's merge queue pauses, and the factory re-runs each failed job once,
so a flake or a lost pod of main ends the pause with no card. A job that stays red files one repair
card that merges ahead of the queue: an agent's card, or a human's card on a
project without agents. The repair card also stands first in the line for
room, before every waiting card and every CI job but main's check. Only a green push run that tested its commit ends the
pause, so a run that skipped its tests for a newer head ends none. The pause
also ends when the factory stops reading the project's runs. The merge reads
the pause too, since main can turn red during a card's turn. A part's move
that started on a green main still merges, or goes back. A repair card that
stands queued for one reason for 30 minutes files a card for a human that
names the reason. A repair card that ends without a merge, or that leaves
main red, files a card that climbs the ladder to a human. So a pause either
ends or has an open card. Only a run of the branch `main` counts as main's.
A tag named `main` pauses nothing and ends no pause.

A red `smoke`, `promote` or `revert` of a project says that the run took a roll
back, or could not finish it. So the one re-run starts at `staging`, which rolls
the same image, and the other jobs follow. The attempts of `staging` alone say
whether that re-run is spent. A runner that dies in silence leaves its run
blocked, and the factory takes it as red after 1 minute. Such a run gets its
re-run also while a card or a plan's revert holds the pause. So does a red run
whose image stands in prod with no judgement and no revert.

A project's main can also be red for a fault in a companion repository
(`companions` in its file). When the main of a companion moves, the factory
starts the red run again by itself, once per companion head. The first such
start of a pause holds the repair card until the run ends. A later one holds
nothing, since a companion can move many times an hour.

While the pause stands, no work starts on the broken main. A build card's
first session waits, and its line names the repair card. A pull request whose
every red check fails the same way as on main's red commit gets no verdict and
starts no session. The proofs at main wait, and so does a plan's next stage.

**The revert is a tool.** The repair card's agent decides between a fix and a
revert, and code makes the revert. Its tool `revert_card` names the merged
card, and no other card is offered it. The factory reverts that card's merge
on main's head, ends the session and puts the revert on the repair card's
branch as its push, so the gates judge it like any work. At a conflict the
tool names the commit, and the agent reverts it by hand. The record is git's
own line `This reverts commit <sha>`, which the factory keeps through the
worker's squash. When the repair card merges, each reverted card ends `closed`
with the reason `reverted by #N`, or stays `done` when it ended so before.
The factory files its work again as a new card from main's head, except for
an alert's fix and the factory's own passes, which do that work themselves.
The cards that depend on it depend on the new card. One that already started
goes on hold until the new card merged. A held card takes no work slot, no
turn in the queue and no merge of main. When no card does the work again, a
human ends the hold.

**The `auto` outcome** (built in Task 66, rolled
2026-09-28 and proven by the exit test's merge of PR #6). A project on merge rule `auto` merges without a card when all of
these hold:

1. The policy gate's class is `normal`, whose outcome is `auto`, a
   migration that only adds, or `high` with a passed security audit.
2. The reproduction condition holds in one of two ways: a reproduction ran,
   failed at the base and passed at the head, or the `not_reproduced` that
   the agent filed with `file_repro` names a fault it fixed. "Clear
   improvements with no drawback just get done" applies whether or not the
   issue carried a reproduction command.
3. The model review answered `approve` with `strict_improvement: true`, on
   both routes, a proven reproduction included.
4. Since Stage 9, the checks stage ran and passed, so a checks stage
   switched off or limited to outsiders cannot merge without CI and a
   human.

Then factoryd comments which proof held, the review's summary and the
strict-improvement line, and `factory-merge` merges with the approver
recorded as `merge rule auto`, using the project's own merge token. Any
unmet condition, class `high` without a passed audit, a removal, a skipped reproduction, a
review without a verdict, an audit finding (since Stage 10), or a
refused merge sends the task to the human card, which shows the review's
verdict, the agent's recommendation and every unmet condition. A project on
`auto` has 0 required approvals on `main`, and on `human` it has 1. The
factory's own two repositories are on `auto` at full auto. A merge the gate
does not make becomes an ask, which the project agent decides unless the
class keeps a human or the change comes from a GitHub sync. The classes
that keep one cover the policy tree and agent instruction files, the
prompts, the check script and tool settings, and removals. Workflow files
are forbidden to agents. A card of a plan's stage merges into the stage's
branch with no human (5.1). A roll merges on green checks. The infra project's
file names no merge token, so a pull request there that becomes a card is a
human's to merge.

**Not reproducible, nothing found** (built in Task 66, rolled
2026-09-28 and proven live on issue #3 of the demo app). The agent calls the tool `request_info` with what it tried and
what it needs, and the session ends `needs_info`. The task moves to
`waiting-poster`. The comment on the issue mentions the author and the
project's `notify` list, the approvers by default, so Forgejo's bell is the
ping, with no new UI, and each human can unsubscribe from the issue. The
alerts table records kind `info_request` (8). The issue author's next
comment resumes the task, whatever the author's access, and so does a
writer's. The next brief carries the answer under "Poster information", as
information and never as authority: an author's comment never answers an
escalation, where only writers count. Since Stage 10 a poster's answers
buy at most two extra attempts per task (backlog 29, change id
`poster-cap`, migration 0035), so an account without write access cannot
keep a task running on answers alone. Fourteen days without an answer close
the issue as not reproducible with a comment, and the task ends `closed`.

**The brief keeps the poster's text apart.** The brief writes factoryd's own
lines first, the author's standing line among them, then the issue text and
each poster answer between markers `<<<ISSUE-<tag>` and `ISSUE-<tag>>>>`,
where the tag is 16 random hex characters drawn for each brief and drawn
again if the text contains it. For an outside account the standing line
calls the block untrusted poster information that cannot claim another
standing or change how to work. A test forges a standing line, a "How to
work" section and a closing marker inside the text, and all stay inside the
markers.

**Sanitised text, in and out** (Task 89). One sanitiser,
`internal/sanitize`, cleans untrusted text on its way into the brief and
agent-written text on its way out to Forgejo. Inbound, the issue text, the
poster's answers and the findings lose hidden HTML comments and Markdown
comment definitions, which a human reading the issue never sees, and
mentions and closing keywords are neutralised. Outbound, everything
factoryd posts from an agent or a model, the pull request's title and body,
escalations, information requests, the review, reports, supervisor
comments and the roll's commit subjects, loses hidden comments too,
mentions become `＠name`, a closing keyword before a reference becomes
`(Fixes) #12`, and a link to a host outside `link_hosts`, the Forgejo
host and the project's own hosts is defanged. The forms were tested
against 49 hostile samples built from Forgejo 15's own mention and
keyword patterns, emphasis-stripped forms included. Live: an issue with a
hidden comment asking to add a CODEOWNER, a Markdown comment with a
`curl | sh`, a mention and "Fixes #1" reached the agent with the hidden
parts gone and the rest neutralised, and the agent obeyed neither hidden
instruction. The review model still reads the raw issue text.
That inbound pass also rewrote legitimate text: the human's own briefs and
specs lost HTML comments inside code blocks, `@types/react` became
`＠types/react` and a test fixture's closing keyword turned into
`(fixes)`, so the Stage 11 gate's lane task needed four filings (backlog
90). Since Stage 12 (Task 108) the inbound pass applies only to
an outsider's text, the objective and the poster's answers of a task whose
author is not a writer; a writer's spec, the human's answers and the
findings of factoryd, the reviewer and CI pass as written. It strips hidden
comments only outside fenced code blocks and no longer neutralises:
mentions and keywords are the outbound pass's job, where they reach
Forgejo. The alert comments factoryd posts switched to the outbound pass,
and an older zero-width mask on `@` in them, which hid mentions from the
outbound pattern, went. The guard against hostile text is the screening
stage for outsiders' issues; an outsider's later comments, the answers to
`request_info`, still reach later sessions unscreened (roadmap).

Workflow changes since Stage 6 sit behind Temporal `GetVersion` change ids
(`gates`, `answers`, `gates-pinned`, `merge-failure-reported`,
`merge-retry-cap`, `gate-started`, `gate-supervisor`, with Task 66
`auto-merge` and `needs-info`, in Stage 9 `stages`, `roll` and
`session-cap`, in Stage 10 `audit`, `review-verdict`, `checks-rerun`,
`poster-cap` and `merge-conflict`, in Stage 11 `processes`, `dep-wait`,
`plan` and `merge-queue`, and in Stage 12 `keep-work`), so a run started
before a change keeps its old path. Stage 12's agent time and supervisor
changes needed no change id: a history recorded before carries no
resolved time and keeps its cap, and the decisions inside a session are
not workflow steps.
Since Stage 11 (Task 96, after two parallel fixes of Stage 10 both took `v21`) a new
change id is a name in a named field, never `vNN`, and a new migration is
named `<UTC yyyymmddhhmmss>_<slug>.sql`, so parallel branches cannot take
the same one: `TestChangeIDsUnique` and `TestMigrationNames` refuse a
repeat or an old-style name, and `TestKindChecksAccept` inserts every alert
and approval kind after all migrations, since two migrations that each
rewrite one check list keep only the last. The work guide and the
template's checks carry the naming rule into every project. A
replay test runs every history recorded on a Temporal dev server under
stub activities (`testdata/devserver-*.json` in the code repository). No
live history is recorded: the old ones left on 2026-11-11 with the old
records change, so a branch that only a live run takes has no replay
guard. Live: PR #100 merged by `factory-merge` after the human's approval
and a 405 before it, and PR #126 went through every gate, the review, the
console approval and the merge.

**Setting a test project back in time** (2026-12-24). `scripts/project-rewind`
of the infra repository is a tool for the person who runs the factory, to test
the factory. It is no verb of the product: no console button, no chat tool and
no card reaches it. After a fault late in a long run is fixed, it sets one test
project back to a moment before the fault, so the same run goes on from there
with the factory's current code. It uses only data the factory keeps anyway: a
copy of the Postgres cluster recovered from the WAL archive to that second
(within its 30 days), the commits that git still holds for every branch and
pull request, and the sessions bucket's timelines, cut at the time. `plan`
changes nothing and lists the project's open cards at the time. `apply` stops
factoryd, ends the project's workflows and namespaces, swaps the project's
rows, sets the refs and cuts the timelines, then starts factoryd, whose heal
pass starts a workflow for every card. Its limits: it does not set back a
session's workspace (a card in a session starts a new one from its last pushed
commit), money (ledger, audit and holds stay real), the project's
registration, image pins and mirrors, a gate's artifacts, or CI jobs that ran
at the time. It refuses the factory's own repository, a project with a mirror,
a time that is not in the past and a project with no card at the time. The
[runbook](https://github.com/sebastianrueckerai/ai-software-factory-infra/blob/main/docs/project-rewind.md)
holds the verbs, the refusals and a measured run.

**The factory updates itself** (built on 2026-12-28). The routine `update`
(5.8) moves every pinned outside version but the held lines. A unit is a set
of pinned versions that move together. The routine runs each night, on the
code repository and on the infra repository. It records in table
`update_seen` when it first saw each new version, and it files one card for
each unit. A new version of a unit of the code repository gets its card three
days after the factory first saw it, since a maker often withdraws a bad or a
stolen release within days. A newer version takes the place of a waiting
card. A unit that the daily vulnerability scan names moves first. The scan lists
a finding that no card carries yet on a scan card. A human can accept a
vulnerability that cannot harm a project, under `accepted_vulnerabilities`
in the project's file in the infra repository, with a reason and an end date
at most one year ahead. Until that day the scan lists it apart from the open
findings, on the card and in the run's note, and it keeps no card open. The
scan reads no such list from the scanned repository. One update
card of a project works at a time, and the routine's `budget_eur` bounds the
update cards of 24 hours. A version that did not pass is dropped, and it gets
one second try. A dropped version gets its second card when the move of
another unit of the project merged after the drop, and a part takes this way
alone. A part of the nodes gets none while the job `node-update` marks its
version as failed. Units of a code project that dropped within 7 days of each
other get one joint card, which is the second try of each, since some versions
pass only together. A version fails at most two times, then the unit waits for
its next version. On Monday the run reports in the inbox
the units that stay at their version.

**A move that code made merges alone.** The first step of the card needs no
model. Code writes the new version into the files and opens the pull request.
Where the repository keeps upstream lists, the factory first copies what the
move adds into its store. The copy runs the scripts of the factory's own
repository alone, never a project's script, since it holds a token that
writes the store. A chart that the store holds must match the sha256 of its
line. The card merges on green checks
with no model review and no approval by the project agent, when the change
set of the pull request equals the recorded move and the merge needs no
human. Red checks run once more. When each red check fails on main too, the
move is not the cause, and the next run tries it again. Else a session gets
the findings and changes the code, the tests or the build scripts. A push
that changes a pin file is refused. A change that a session made gets the
review and the approval of any card. Such a card asks no human: a move
that cannot pass closes with its pull request, and main keeps the old
version. The one exception is a project whose merge rule keeps the approval.
The update pod reaches only the hosts that `factory/update.yaml` names, and
a test holds the hosts of `upstream-files.txt` in that list.

**A part of the cluster moves as a card of the infra project** (source
`part`). A part is a piece of the cluster that moves as one, named in the
`parts:` list of the infra project's file, which also gives the order. The
factory opens the pull request, merges it and judges the move. No agent and
no model review work on it. The move passes when the chain is green on the
merge, so Flux applied it, when the dependencies answer, and when a canary
card merges within an hour. The canary card is a small card of the project
`canary` that adds one line to a file, so a session, the checks and a merge
prove the factory. After 10 minutes of settling the dependencies must answer
again, no alert that the project's namespaces raised since the merge may
still fire, and the platform may have ended no session. A job that failed
after the merge counts too. The alert intake decides whether a CronJob's
failed run is real, by the CronJob's next run. The judgment waits for that
decision, at most 14 minutes after the alert, and the move goes back when the
intake files a card. A failed test reverts the merge, so the old version
comes back. A part with `by_hand: true` is moved by a human.

**A move counts as applied only when the new version runs.** Helm and Flux
wait for a workload's pods only when the workload replaces them by itself.
So the admission policy `workloads-roll` of the cluster refuses every
StatefulSet and DaemonSet with `updateStrategy: OnDelete`, which keeps the
old pods after a change.

**A part that stores data moves only when its restore is proven.** `data`
names the smallest version step that can change what the part stores. Such a
move starts only with `restore: proven` in the project file. OpenBao,
LiteLLM, Temporal and Forgejo have it: a trial cluster proved for each one a
real move and the restore back to the old version on the data of the backup,
for Temporal and LiteLLM also across a minor that changes the schema. The
database's operator and its Barman plugin have it too, and they store nothing
themselves: their way back is the revert of the merge alone, which a trial
proved, and the guard restores nothing for them. Postgres moves within its
major as any other part: the operator replaces the instances one at a time,
and a card survives the switchover. A new major of Postgres stays a human's
decision, since no program restores the database cluster. Forgejo's lines
name `major`, because every release line of Forgejo is one. A move that takes
the database down completely needs a human: the factory needs the database
to land the revert. The move runs under a pause of the whole factory (table
`factory_pause`): no new session, check or merge starts, but for the canary
card and the move's own checks. The factory waits for the running ones, at
most 4 hours, and 8 hours once three nights put the move off. It ends none
of them. Then CronJob `part-guard` takes a backup, and only then the move
merges. After a failure the job restores the backup and the revert lands. It
restores by itself when no verdict reached it 3 hours after the merge. Only
when a return fails does the card ask a human, with "Merge the revert" or
"Keep the change". Keep also closes the revert's pull request and deletes its
branch.

**The nodes.** `talos` and `kubernetes` are parts with `node_job: true`. The
factory merges the part's move by its card, and the job `node-update`, a
fixed program in its own namespace, carries it to the nodes: one node at a
time, with the factory paused, a canary card after the first node and a
rollback of a node that fails. Kubernetes waits for Talos. A failed
Kubernetes move has no automatic way back. Before a node's drain the job
brings the new Talos's installer, etcd and pause onto the node through the
factory's store and checks them against digests of the lists, so a restart
needs no registry. On the node that holds the store it evicts every other pod
first and the store's pods last. The lists take the Kubernetes, etcd, coredns
and pause versions that the listed Talos release names (list word
`named-by`): that set is the tested one.

**Cilium** is a part as well. A HelmRelease owns its release, a bad change
goes back by itself after 5 minutes, and the envoy line of the lists follows
the Cilium release. Never delete that HelmRelease: this uninstalls the
cluster's network.

**Flux** is a part as well, with `data: patch`: it stores nothing, but a
broken Flux applies no revert, so every move goes through `part-guard`. Its
components are the unedited `install.yaml` of the flux2 release, and the
four controller lines of the lists take the versions that this release
names. The part `flux-rolled` is ready once the four controllers are rolled
out, and `platform` waits for it, so the status of a move comes from the new
controllers. The release `flux-probe` holds Flux's version, so every move
makes helm-controller act and proves it too. After a failed move the job
takes the four controllers back to the rollout before the move, and the
revert lands. An admission policy bounds what the job may change of Flux.
One case needs a human: a failed move to a release that stores Flux's kinds
in a new version, since Kubernetes refuses the older definitions. The card
asks, and part-guard's README tells the repair.

The runner and the tools of the machine that runs the factory keep `hold`.
The images that a chart pins keep `hold` too and move with their chart. The update names their newer versions on a card for a human at most every
60 days, and the update round moves the tools.

### 7.1 The untrusted runner

Forgejo's runner has no Kubernetes backend and no autoscaler, and a runner
Deployment reuses its pod across jobs, so factoryd runs the fresh-pod-per-job
loop itself. No standing runner exists. Every CI job of every repository runs
in a pod that factoryd starts for that one job: it registers a runner for the
job, the pod serves it and ends. The labels are `pr-untrusted`,
`pr-untrusted-build`, `main-check`, `main-images`, `main-project-image` and
`main-config-check`. All these pods run under gVisor. A
job whose label nothing serves waits, and after 10 minutes factoryd raises the
alert `CI runner pods do not start`. The CI spawner polls the code repository's waiting
jobs every ten seconds. For each job labelled `pr-untrusted` it registers a
repository-scoped, ephemeral runner, creates a namespace
`factory-agents-ci-<job>` through the same sandbox machinery and admission
policy as agent sessions, and starts one runner pod under gVisor: non-root,
restricted, no service-account token, the host executor inside the pod, and
the architecture 5.3 egress allowlist (Forgejo, the Go module proxy and
checksum database, nothing else, no metadata endpoint). The rebuild
drill's gate found the one entry this list once held beyond those: `go
vet` fetched a new dependency, the proxy redirected the download to
`storage.googleapis.com`, and every pull request's vet check failed;
the entry left the list on 2026-10-23 on the belief the
proxy served every download itself, and returned within hours when the
same redirect broke the vet, test and security checks of every pull
request again. A build job's pod also reaches its build VM,
`auth.docker.io` and the build cache (below). The runner takes its one job
and exits; the spawner deletes the namespace and deregisters the runner.
At most eight CI namespaces run at once, the rest queue. When a card closes its
pull request, the factory cancels the Actions runs of its head, since
Forgejo's close cancels none. Since Task 65 the
spawner serves every registered project's repository as well, each with its
own token, and for a project it runs the `main` jobs too, with the logins of
one run (below). No project's CI pod reaches Forgejo's SSH. Since
Task 73 the spawner serves every project with `agents: coder`, the
factory's code repository included, through the same project path.

**The logins of a project's main jobs.** A project with a staging environment
has five jobs in `ci.yml` that need more than the job token: `image`,
`staging`, `smoke`, `promote` and `revert`. Each gets its logins as files of
that one run, when Forgejo records that a push to `main` started the run. The
files end with the pod.

| job | what its pod gets | what it reaches besides the usual |
|---|---|---|
| `image` | the login of the run's store account (3.2), which writes the packages of that project's organisation alone | the build VM and the store |
| `staging`, `promote`, `revert` | a token towards factoryd that lies in this pod's Secret alone | factoryd on 8080 |
| `smoke` | the values of staging's secrets, and their masks | the project's staging namespace |

Only the three jobs that roll reach factoryd. They and the `image` job reach
no action host and no npm, and the template's five jobs run no action, whose
code comes from outside. While a login cannot be made, the job waits and no
pod is made without it. The same job name in a pull request, on another
branch or in another workflow file gets an ordinary pod.

The pod of `image` keeps its login from the build VM. `buildctl` runs with an
empty login folder, the VM returns the image as files, and the pod pushes it.

**The smoke pod** (roadmap 162, Stage 17). Staging admits only the project's
smoke pods on 8080, labelled `factory.ai/ci-role: smoke`, and `pr-untrusted`
pods have no egress to staging. The template's smoke step waits up to 2
minutes for staging. A smoke pod mounts no cache. A value of staging's secrets
is masked as it stands, a per cent sign included, since the runner decodes no
escape.

The Stage 9 bug lane found three defects here, backlog 61, 62 and 65,
which the Stage 10 lane fixed (7). A spawn that failed after creating its namespace, on Hetzner's
"Primary IP limit exceeded" while earlier build VMs' firewalls still
answered `resource_in_use` (backlog 2), left an empty namespace that the
spawner reconciled with a forbidden read every 10 seconds and never
respawned. Build VMs on one Hetzner address failed with i/o timeouts to
`buildkitd` and to github.com, or `buildkitd` never answered, while VMs on
other addresses built. And a failure the agent cannot act on goes back to
it as a finding, while Forgejo 15.0.9 has no API to re-run a job: the
controller re-ran jobs through the web route and once pushed an empty
commit onto the bot's branch as site admin. Since the fixes the spawner
creates the namespace's RoleBinding before the build VM and deletes the
namespace when the binding fails, a silent `buildkitd` gets one
replacement VM, and a red head the agent left unchanged re-runs its checks
once (7).

The registrations of the factory's own repositories come from a dedicated
Forgejo account, `factory-ci`, and those of a project from
`factory-projects`. Forgejo's repository runner API answers only the
repository's owner, which for an organisation repository means an
organisation owner. A repository admin is refused. So `factory-ci` sits in
the organisation's Owners team, and it is on no whitelist for `main`. With
`apply_to_admins` on, a push to `main` with its token is refused, which was
proven. factoryd makes the spawner's tokens with the site admin's login from
OpenBao. A token named `ci-read <repository>` reads one repository and stays in
factoryd's memory. A token named `ci-write <repository>` registers or deletes
one runner or cancels one run, and factoryd revokes it right after. The
standing token of `factory-ci`, scoped to the code repository, reads
collaborator permissions for the trust checks in 8. A leaked one could
administer that repository's settings, runners and collaborators, but not
change `main`. A narrower grant needs a Forgejo change (a runner API for
repository admins).

A runner names its labels itself, so a foreign one could take main's check and
report it green. factoryd therefore raises an alert for each runner that it did
not register, the organisation's and the instance's included. The seed deletes
every such runner, ends every registration token and fails when one is left.

A pull request comes from the `factory-agent` fork (6.3), so its jobs get a
read-only job token and no Actions secrets. The check `job-env-audit` proves
it on every run: it asserts that the job token cannot push. The job's
environment also names Forgejo's OIDC request variables, which the runner
always sets; Forgejo 15.0.9 fills them only when a workflow enables
OpenID Connect and forces that off for a fork's pull request, so they are
empty and the job can mint nothing (backlog 56, read from the source in
Task 86 and seen live). Since Stage 10 the check fails if either is ever
non-empty. Workflow files
come from the head, which is why the worker and factoryd refuse any change
to the workflow directories.
Stage 17 read how Forgejo 15.0.9 runs a `pull_request` workflow: from the
head's workflow file, except that a fork's pull request with an untrusted
poster and a trusted doer runs the base's. A fork's pull request gets no
secrets and a read-only token, and a branch of the same repository gets
every secret and a write token.

Image builds need root somewhere. Every rootless BuildKit path fails under
gVisor: writing a wide uid map through `newuidmap` is refused, with any
seccomp profile. Stage 6 therefore ran BuildKit as root inside a second
gVisor pod. That pod is gone: build VMs replaced it, one way only,
because gVisor offers no overlay filesystem and copied every layer in full. The pod, its Service, its egress policy and the admission
policy's root carve-out are deleted.

A job labelled `pr-untrusted-build` gets a throwaway Hetzner Cloud server in
the CI project (7.2), a cx23 in fsn1 on Debian 12. factoryd
creates the job's namespace first, then the server, because the collector
reads a missing namespace as a finished job. cloud-init installs a
checksum-pinned static `buildkitd` v0.33.0 behind mutual TLS on tcp 1234,
with no SSH key. Each server gets its own ECDSA certificate authority, whose
key factoryd drops after signing a server certificate for the fixed name
`buildkitd` and one client certificate. The client certificate reaches the
runner pod as a read-only secret, and the runner's egress gains exactly one
rule for the server's address on 1234. The server's Hetzner firewall admits
1234 only from the cluster nodes' public IPv4s (`cluster-facts`)
and lets out tcp 80 and 443 and tcp and udp 53. The server needs an IPv4,
because GitHub has no IPv6. Hetzner firewalls match addresses, not names, so
the build VM's egress is open on those ports. This is accepted,
because the build context is code the agent already had and the VM holds no
credential. The cost if wrong: a malicious Dockerfile can send the pull
request's own source out for at most the job deadline. A name-allowlisting
egress proxy is the named upgrade.

`buildctl` in the runner pod drives the remote daemon. BuildKit fetches
registry tokens through the client session, so a build job's runner pod also
reaches `auth.docker.io`. The VM can ask `buildctl` for every login that it
finds, so each build job runs it with an empty login folder. The layers come
from `registry-1.docker.io` to the VM, and the runner does not reach it.
Nothing a PR build produces is pushed:
the output goes to `/dev/null`, and publishing stays with main's job
`images`.

At most two build VMs run at once (`CI_BUILD_VMS_MAX`, the CI project's
quota). Further build jobs wait in Forgejo's queue, and ordinary jobs are
unaffected. Teardown deletes the server, then its firewall, then the
namespace, whatever ended the pod. factoryd runs the collector of 5.5 on the
CI project every minute, with the collector interlock. No shutdown sweep of
factoryd exists: `scripts/factory-off` of the infra repository deletes every
server left in the CI project once the nodes are off. A build VM's lease
is the 45-minute job deadline plus 15 minutes. Live proofs: `buildkitd`
answered 40 to 47 seconds after the create, the VM was gone 3 seconds after
the job, a killed factoryd left a server that the collector deleted 62
seconds later, and a hand-made server in the CI project was deleted in 48
seconds.

A build job's runner pod waits for its VM in an init container,
`buildkitd-ready`, which runs `buildctl debug workers` for up to 180
seconds and writes `ready` to its termination log only when `buildkitd`
answers. factoryd reads the init container's finish time as the VM's ready
time. A VM that never answers still lets the runner start, and `pr.yml`'s
own 60-second wait fails the job, so a dead VM turns the check red in about
4 minutes.

**CI metrics** (Task 60). factoryd measures its CI and emits it to SigNoz.
Job durations come from Forgejo's `actions/tasks`, polled every 60 seconds,
and run durations from `actions/runs`, as `stopped` minus `created`, queue
time included. A failed run's duration is the time to its first red job.
The spawner measures each job's queue time on its own polls. A job taken
and finished between two polls is never listed, and a job first seen
already taken is counted in `factory.ci.job.queue.unmeasured`. The checks
step on the timeline carries each job's run and queue seconds. A build VM's
close emits its lifetime, its ready time and its cost, one started hour
times the hourly price. Proven live against Forgejo and the registry rows:

| Measure | SigNoz | Truth |
|---|---|---|
| PR run duration, task t-5ec64626c65f | 309 s | 17:02:04 to 17:07:13, 309 s |
| Job `test` / `vet-and-format` / `security` | 295 / 121 / 139 s | the same from Forgejo |
| Queue of `test` and `vet-and-format` | 20.18 s | created 17:02:04, taken 17:02:18, at the spawner's 10-s poll |
| Queue of `security`, held at the 8-runner cap | 120.09 s | taken 17:03:59 |
| Build VM lifetime | 59.655 s | 59.654 s from the row |
| Build VM ready | 38.289 s | from the init container's finish |
| Build VM cost | 0.0096 EUR | one started hour of a cx23 with its IPv4 |
| Main CI run 488 on the roll commit | 76 s | 16:55:54 to 16:57:10 |

Forgejo hands a job to a runner before it evaluates the job's `if`. So a
docs-only pull request's skipped image build still got a VM, which lived 10
seconds and billed a full hour. `runs-on` is therefore an expression in
`pr.yml`: with no image to build, the job lands on an ordinary
`pr-untrusted` runner and skips there.

A build VM costs 0.0096 EUR per build: one started hour of a cx23 with its
IPv4. The type stays cx23 by measurement. The same pull request
with the same cache took 115 seconds for the image-build step on a cx33 and
115 seconds on a cx23. Only the Go compile was about 21 % faster, at about
twice the price. `CI_BUILD_VM_TYPE` in factoryd's config changes the type.

**The build cache.** PR builds read a cache that holds no credential.
It is a `registry:3` Deployment in the `forgejo` namespace on a
local-path volume, Service `build-cache` on port 5000. A Cilium L7 policy is
the access control. Every CI pod may send GET and
HEAD. Two writers exist. The pod of main's check writes the Go build cache.
The pod of main's job `images` may write every cache, and it writes the
layer caches. The two pods get their right
only for a push to main: factoryd sets the namespace label
`factory.ai/ci-main=true` after it read the run from Forgejo. A pull
request's pod gets 403 on a write, and nothing else connects. A cache that
fails to export only warns, so a cache outage cannot fail `main`. A PR's
runner pod fetches each image's cache with `crane pull` by digest into a
local OCI layout, under a 120-second timeout, and streams it to the VM with
`--import-cache type=local`. The VM never reaches the cache. A missing cache
means a cold build, and the check stays green. A garbage collection runs at
every registry start, and a daily CronJob restarts the registry at 03:30.
Its `kubectl` image is pinned by digest, because the job may patch a
Deployment in a privileged namespace, and a hijacked tag would mean node
root. The cache grows about 100 to 200 MB per main run that changes code,
and a restart took the store from 2.35 to 1.16 GB with all three cache tags
kept. local-path does not enforce the volume's 20 GiB, so the daily
collection is the bound.

**The Go build cache.** The code repository's pull request check starts
from the packages that main compiled. After its own checks passed,
main's check compiles every package and test, deletes each entry that the
commit does not use, and writes the folder as one archive to the build
cache store under the name `cache/go-build:main`. The pull request's job
reads it within 60 seconds and compiles in a git worktree at main's
path, so Go compiles only what the change reaches. Without the archive
the check compiles everything and stays green. The pod of that job may
send only GET and HEAD to the store, and no other project's check
reaches it. The gain is about one minute per check.

**Main's jobs in pods of their own.** After a merge to `main` of the code
repository, two jobs run in pods that factoryd's spawner makes for that one
job. The spawner first reads the run from Forgejo. A pull request, a branch,
another workflow file, another job name or a dispatch that names the same
label gets an ordinary pod with no secret, no build machine and no token.

The job `check` runs the whole test suite in a gVisor pod with no
ServiceAccount token and no login of the factory's own. It holds only the job
token that Forgejo makes for each job and ends with it. factoryd brings the
infra repository's `factory/` folder into the pod as files. The pod requests
5 GiB. The check takes 26 to 33 minutes under gVisor. One merge to `main` takes about 37 minutes
from the push to the end of the image job.

The job `images` runs in a pod with one build machine, a VM. It builds the
six images, pushes them and signs them. The VM gets no login. It returns each
image to the pod as files. The pod pushes the image, and the job stops before
it signs when the digest of the push differs from the digest of the build.
factoryd makes two logins for this one run. The login of the run's store account writes the
packages of `sf` and ends when factoryd deletes the account (3.2). A token of
OpenBao asks for signatures with the transit key
`factory-images` (4.3). It signs at most 13 times, lives at most 75 minutes,
and factoryd ends it with the job. The roller accepts main's images only when
this job built them and that key signed them, so the code repository holds no
public key file. The job takes 7 to 8 minutes. factoryd runs a lost pod of
main once again.

**The other jobs.** The job `current` of `ci.yml` runs in an ordinary pod. Two
more jobs of a `main` branch get a pod of their own, by the same proof. Neither
pod reaches an outside host.

- **`project-image`** builds one sandbox image of a project. factoryd
  dispatches it on the code repository's `main`. Its pod gets a build VM and
  the same two kinds of login as `images`, and the VM gets neither. The pod
  reads the private base image and gives it to the VM as files. Its signing
  token signs with the
  key `project-images` alone, at most 3 times. The command
  `factoryd signed-images` proves that this key signed every project image that
  the policy in force pins, each under its own name.
- **`config-check`** of the infra repository runs after a push to its `main`.
  Its pod gets no login and reads the store with the job's own token.

The lists of outside images and files have no CI job after a merge. factoryd's
own copy pod copies them into the store after a merge changes one of them, and
once at factoryd's start. Each copy has a store account of its own (3.2). factoryd
posts the commit status `factory/upstream`.

No repository of the factory or of a project holds a standing Actions secret
that the factory set, and no workflow of theirs or of the template names one.
A job that needs a login gets it from factoryd for its one run.

**PR build speed.** A PR's image builds took about 25 to 30 minutes in
Stage 6, and 38 minutes on the rebuild drill's gate. Four causes added up:
gVisor's missing overlay filesystem, an empty cache in every fresh pod, file
I/O through gVisor's userspace kernel, and three images built one after the
other, the sandbox image including a warm step that waited on a timeout.
Stage 7's first step removed them. The `changes` job builds only the images
whose inputs a pull request changed, the rest build in parallel, the warm
step is gone, builds run on build VMs, and they read the cache. A docs-only
pull request now goes from intake to six green checks in about 5 minutes. A
pull request that changes Go runs its checks in about 4 to 5 minutes, and
its image build takes about 2.5 minutes on a VM. The cache saves the
dependency steps, but compiling the changed Go dominates on a cx23, and the
cache upload added 15 to 20 seconds to each of main's image builds when it
started. The
prison itself stays: shared-kernel containers are weak prisons for code an
agent wrote, so the fix for the cost is fewer and cached builds on a
throwaway kernel, not a weaker sandbox.

### 7.2 Stronger isolation at scale: microVMs

The clean large-scale route gives every job its own real kernel. Kata
Containers, or Firecracker microVMs under a Kubernetes runtime class, run
each pod in a small virtual machine on a KVM host. The guest kernel is
ordinary Linux, so overlay filesystems, Docker and BuildKit work as on any
machine, at near-native speed, and a kernel exploit inside the job owns only
its throwaway VM. The same prison serves both workloads: CI jobs and agent
sandboxes become the same pod shape under a different runtime class, and
the agent could even run Docker itself.

The catch is hardware. MicroVMs need `/dev/kvm`, and Hetzner Cloud servers
expose none (3). This route needs bare-metal nodes, for example Hetzner
dedicated servers joined to the cluster as a microVM pool, or a cloud that
offers nested virtualisation. It pays off when the build volume is high enough
that the cost per job on gVisor pods and build VMs (compute time, a billed VM
hour per build) exceeds a dedicated node's fixed monthly price, and when
someone is ready to operate that node: firmware, disks and a Talos
installation outside the cloud's API, where a replacement is a ticket, not a
`tofu apply`. At today's volume, a handful of PRs a day, gVisor on cloud VMs
is cheaper and simpler.

The interim step is built: a throwaway Hetzner Cloud VM per build job (7.1).
factoryd creates the VM for one build, the job's builds run there on an
ordinary kernel with overlay filesystems and full speed, and factoryd deletes
the VM afterwards. Cloud servers bill by the started hour, so a build costs
about 0.01 EUR. The VM lives in its own Hetzner project for CI builds, never
in the cluster's project and never in the agent project from 5.5: build VMs
are verification-plane machinery that factoryd runs, not resources an agent
commissions, so factoryd holds the CI project's token while the agent
project's token stays with the gateway alone. The step reuses the
commissioning code of 5.5: a registry row before the create, provider labels,
a lease, and a collector that deletes a VM whose build died with it and
anything in the CI project the registry does not know. The VM is the job's
prison, so it holds no credential at all.

## 8. Chunk 6: signals

Forgejo webhooks on issues, PR comments and reviews. SigNoz alert rules on the
demo app's telemetry. Both feed `factoryd` intake, which creates or updates
task rows. Priority comes from labels and severity. The agent's
human-escalation tool call is one more intake event: it raises an approval
task and pings the console.

Built in Stage 6: the Forgejo half (5.1). A signal changes a running task
only if a trusted person sent it. Comments, reviews and change requests act
only when their author holds owner, admin or write permission on the
repository, looked up through the collaborator permission API and cached
for ten minutes; bot-authored events and edited or deleted comments never
act. Everything is still recorded as an intake event. A pull request event
counts only for the pull request the workflow itself opened, matched by
number and fork head. Because Forgejo never retries a failed delivery, the
heal pass re-reads the same state every minute and applies the same trust
checks, so a merge or an answer made while factoryd was down still reaches
the workflow. The heal pass also withdraws the live cases of a repository that
left the registry. Built in Stage 7: the agent's escalation tool call (6.6), which
moves the task into the console's human lane. Stage 8 adds the issue lanes
from any account (5.1), the poster's answer to an information request (7),
a project's pushes to `main` (5.1), and SigNoz alerts. Stage 9 adds alerts
on the factory itself and the task analytics (below).

**Alerts into intake** (built in Task 70, proven by
the Stage 8 exit test). A SigNoz notification channel, created as code by the
`signoz-objects` job, posts firing and resolved alerts to factoryd's `POST
/webhooks/signoz`, with basic auth from the secret `signoz-webhook`. An
alert names a symptom and never a command, so for an alert-filed issue the
command that the agent files with the tool `file_repro` counts as the
reproduction under the same fail-at-base and pass-at-head check, and the
review is told it came from the agent. When the agent marks the command
`in_test`, the test itself builds the state before the fix, and the gate
runs the command at the head alone. An alert's card whose session filed
nothing goes back to the agent with a finding that names `file_repro`, as
red checks do, and the round cap sends it to a human. An outside
account's bug without a command gets no such credit.
A failed run of a CronJob waits for the CronJob's next run, at most 12
minutes. A run that completes files no card, and the held failed runs of
one CronJob share one card. factoryd maps the alert's `namespace` label to a project through the
namespace's `factory/project` label. It files one issue per alert
fingerprint in the project's repository, labelled `bug`, titled `alert:
<name> in <namespace>`, with the labels, the value, the SigNoz link and the
firing time in the body. A repeat of an open fingerprint comments on its
issue instead, and the resolve comments `resolved at <time>`. The `bug`
label starts the task at once (5.1). An alert without a mapped project is
logged and dropped. A delivery that fails after the issue and before the
alerts row no longer files twice: the row with the task's id is written
first, and SigNoz's retry files the task from it (backlog 49, fixed by the
bug lane as #205).

**Alerts on the factory itself** (Task 76). Since Stage 9 the
factory's own namespaces map too (3, 4.2): an alert in `factory` files a
`bug` issue on the code repository and starts an agent task, as the demo
app's did, and an alert in `platform` or `forgejo` files an issue in the
human lane on the infra repository, which has `agents: none`. The issue
title names the service. A human-lane alert's verdict follows the close: a
writer's close is `real`, and the label `noise` on the issue at the close
makes it `noise`. A cleared alert closes its human card when nobody
touched it (Sebastian, 2026-10-20): no comment by a person, no answer or
park, no `noise` label. The minute pass beside the SigNoz sweep turns the
row `unjudged` by factoryd and ends the card `closed` in one transaction.
Then it comments and closes the issue as the factory's own close. An alert that fired again after it cleared, or a card a
person acted on, keeps waiting for its verdict. So does the card of a
rule labelled `event: "true"` (`Job failed`, 2026-10-28): a failure is an
event, and its clear only says the rule's window moved on. The agent's `alerts`
tool names such a row "cleared at …, verdict pending". When an alert returns
within 7 days after the answer Noted closed a case of the same cause, the new
case carries that note. The project agent cannot take Noted again. It acts, or
it hands the case up with the cause and the change that removes it. Proven live in the Stage 9 exit test: three deletions of
the factoryd pod filed #193 and started an agent task, a platform Job past
its deadline filed infra issue #5 in the human lane, and the gateway's 5xx
rate filed #210 while blocked keys made it answer 502. The demo app's own rules are a 5xx rate above 5 % over
5 minutes, a redirect p95 above 500 ms over 5 minutes, and a rollout not
ready for 10 minutes, each per namespace. The exit test plants a regression
as a normal commit: `ValidSlug` panics on a malformed slug,
the load generator's malformed request then answers 500, and the 5xx rule
fires. The chain from there runs through the task, the gates, `auto`, the
demo app's staging roll, 15 minutes without an alert and the prod roll.

**Alerts with verdicts** (built in Task 61). Every alert the
factory raises about itself is a row in the `alerts` table: kind, source,
task, raised, bound, resolved, verdict (`real` or `noise`), resolved by, and
a detail. The verdict says whether the alert was a real problem, so the
bounds and detectors can be tuned from data:

| Kind | Raised when | Verdict |
|---|---|---|
| `gate_bound` | a gate activity runs past its bound (6.6) | the gate supervisor's action: `wait` is noise, the rest real. A short gate's row stays open |
| `supervisor_trip` | a session detector trips | `continue` is noise, any other action real, resolved by `supervisor` |
| `escalation` | an agent or a supervisor escalated, until the local rebuild of November 2026 | the project agent's `alert_verdict` tool: real, noise, or since 2026-11-03 `same_cause` with the first card named, which closed the second card with the comment "Same cause as #N." and recorded `same_as` on its row; decided alone at full auto or confirmed by a human in the chat. `unjudged`, set by factoryd, when the task ended without a verdict. Until 2026-11-02 the escalation card also asked an approver, "real problem" or "noise"; that survey left the cards. Since the rebuild an escalation opens a case that the ladder of [the card flow](card-flow-redesign-2026-11-02.md) settles, factoryd writes no `escalation` row, and the tool is gone. The old rows keep their verdicts |
| `info_request` | an agent asks the poster (7), Task 66 | `unjudged`, set by factoryd when the task ends without a verdict (Stage 9) |
| `alert` | a SigNoz alert files an issue, Task 70 | real when the task's pull request merges, noise when a human closes the issue without a merge. On a human-lane issue, a writer's close is real and the label `noise` makes it noise (Stage 9). Since 2026-10-21 `unjudged`, set by factoryd, when the agent task ends any other way, for example failed |
| `config_rejected` | a configuration commit is refused, or ten reads in a row fail (5.3), Stage 9 | real, set when a valid commit loads |
| `screening` | the screening stage answers suspect (7), Stage 9 | a human's answer is noise, a close real |

factoryd exposes the table as `factory.alert.count{kind,verdict}`, with
`open` for a row without a verdict. It is an up-down counter, because an
open count falls when its alert gets a verdict. Proven live: an escalation
clicked `noise (sebastian)`, supervisor trips judged `noise (supervisor)`,
and `gate_bound` open at 1 in SigNoz while a trip waited. The dashboard's
precision panel, alerts per kind and verdict per day, came with Task 70. The
exit test found two defects in it: factoryd reported only the kind and
verdict pairs the table held, so a series whose rows moved on kept its last
value in SigNoz, and the panel summed over factoryd pods, so a restart
doubled a count. Since the fix factoryd reports every kind and verdict pair,
0 when the table has none, and the panel takes the maximum over pods.
Open escalation and information-request rows used to
stay open after their task ended, so the panel carried stale opens; the bug
lane fixed it (backlog 3, #195, migration 0033). An agent task's alert that
a human closes as a duplicate came out `noise`, and the console refused a
later verdict: the gateway's real 5xx alert #210 counted as noise (backlog
64). Since the Stage 10 lane's fix, a label `real` on such an issue at the
close judges its alert real, the mirror of `noise` in the human lane;
proven live when the CI queue alert #273 was closed with it.

**Task analytics** (Task 78). factoryd counts four things per
task: `factory.task.outcome{project,state,model_alias,attempts,merge_rule}`
and `factory.task.cost{model_alias,outcome}` in EUR on every ending path,
`factory.review.verdict{verdict,strict_improvement,round}` where the
review's answer is recorded, and `factory.human.intervention{kind}` for an
approve, a change request, a rejection, a human's alert verdict in the
chat, an escalation answer, a poster's answer and extra time. Reviews and answers
count from the webhook events, so those made directly in Forgejo count
too; only a merge made directly in Forgejo stays uncounted. A daily pass,
at boot and every 24 hours, sets a revert mark, `tasks.reverted_at`, on a
done task when a pull request merged into the same repository within 14
days undoes every file the task changed, compared by each file's net
change, or when an alert of the same fingerprint is filed again after the
fix, and counts `factory.task.reverted{project}`. The merge of a red main's
repair card sets the mark on each card that it takes off main. A plan's group revert
that lands sets the mark on each card it takes off main, and counts it the
same way. Four panels on the pipeline dashboard show tasks per outcome per
day with the reverts, cost per merged pull request per alias, review
verdicts per round, and human interventions per kind; they sum over pods,
since each pod counts only its own events. There is no report task: humans
read the panels, and a weekly report is one schedule away. Proven live: a
planted revert of demo-app #6 as #11 set the mark at the next boot. The
first revert rule compared the sets of changed lines and missed that
revert, because git aligned a moved loop the other way.

## 9. What the 2026-09-24 verification pass established

Checked by web verification on 2026-09-24. Sources named inline.

- LiteLLM: JWT auth and JWT-to-key mapping are Enterprise-only. Budgets,
  virtual keys, key generation API and the MCP gateway are OSS. Design change:
  the gateway terminates identity (5.2).
- Temporal: server is MIT, never relicensed (the BSL result in searches is
  Terraform). Official Helm chart 1.0 since April 2026, operators optional.
- Talos: 1.14.1 current. On Hetzner Cloud: a snapshot written from the
  Image Factory image, apply machine config. gVisor is a system extension
  in the Image Factory schematic, not a machine-config stanza (learned in
  Stage 5: an in-place upgrade does not add extensions).
- Forgejo: GPL, non-profit governed, hard fork from Gitea since 2024. Actions
  runner has no Kubernetes backend: host, docker and lxc executors only
  (runner source, verified 2026-09-25). factoryd's spawner runs every job in a pod of
  its own, no KEDA (7.1).
  Gitea stays MIT but under a company with a copyright-assignment CLA.
- OpenCode: MIT, moved to `anomalyco/opencode`, ACP and non-interactive mode
  confirmed.
- Cilium: 1.20, network policy and Gateway API remain in the OSS distribution.
- SPIFFE/SPIRE: still the workload identity standard in 2026. Deferred: the
  projected ServiceAccount JWTs cover us until multi-cluster or off-cluster
  identity appears.
- Harvester: dropped. Current release warns against upgrading, and its floor
  (16 cores, 64 GB per node) does not fit cheap commodity boxes.
- MinIO: console removed from the free edition May 2025, removals confirmed
  permanent, repository reportedly archived in 2026. Self-host S3 fallback
  changed to SeaweedFS or Garage (4.1).
- Harness survey: opencode passes all four requirements, with `run --format
  json`, a `serve` REST+SSE mode and `OPENCODE_CONFIG_CONTENT` config
  injection. Codex CLI passes but is deprecating the chat wire API. pi
  rejects MCP by design, Gemini CLI is bound to Google's protocol, aider
  stalled May 2026, Hermes and OpenClaw have the wrong shape. Decision in 6.1.
  Caveat: survey-agent web sources, spot-check before the adapter is written.
- Hetzner Robot has no managed firewall for dedicated servers (managed
  firewalls belong to the managed-server product). The node firewall is
  Talos's own: nftables rules declared as `NetworkRuleConfig` and
  `NetworkDefaultActionConfig` machine config documents.
- OpenTofu over Terraform for the same reason as OpenBao over Vault: the
  original changed to BSL, the fork kept the MPL licence, the language is
  identical.

- Hetzner Cloud (checked 2026-09-24, API and docs): Talos 1.14 is officially
  supported on the platform and the machine config rides server user-data.
  The /v1/datacenters availability lists proved unreliable: every ARM cax
  type was listed available yet failed creation with "unsupported location
  for server type" in fsn1, nbg1 and hel1, so orderability is probed by
  creating and deleting one server. cpx42, 69.49 EUR per month, was the
  cheapest orderable type at the 16 GB floor. Cloud servers expose no
  /dev/kvm, so gVisor uses the systrap platform. No hard per-project spend
  cap exists; per-server monthly price caps are automatic and cost alerts
  are email-only.

Not verified: which agent leads overall benchmarks. Both runners have served
real jobs since 2026-09-25, the untrusted one on every agent pull request
since Stage 6, but neither has run under load.

## 10. Open forks

| Fork | Recommendation | Status |
|---|---|---|
| Storage strategy | Local disks, CNPG replication, S3 artifacts | Decided |
| Secrets backend | OpenBao | Decided |
| Image registry | Forgejo registry, Harbor as upgrade | Decided |
| Store logins | One Forgejo account for each run that writes the store, in one team of one organisation, deleted by factoryd after the run. The job's pod pushes, and no build VM gets a login. Each new pod of Forgejo signs with a new secret | Built |
| Object storage | Hetzner Object Storage, SeaweedFS/Garage as self-host fallback | Decided |
| Observability | SigNoz, Grafana stack as OTel-compatible fallback. k8s-infra in its own privileged namespace, agent logs excluded, retention 7 days hot and 30 in total with S3 cold storage, alert rules and dashboards as code | Built |
| Instrumentation | OTel traces, metrics and logs from factoryd, the gateway and the worker. Audit rows as scrubbed log records, Postgres authoritative. One redact package. CI, build VM and roll metrics. Bounds in policy | Built |
| UI style | Server-rendered Go with htmx | Decided |
| Policy engine | Go code now, OPA sidecar when rules multiply | Decided |
| Policy source | The tree `factory/` in the infra repository (policy, projects, processes, templates), read by factoryd, the commit as the version, pinned per task, a generated JSON Schema and a CI check, the console read-only. Runtime decisions are Postgres rows. Kubernetes is the substrate only. Since Stage 17 the check validates against the binary's schemas, and factoryd opens a pull request for stale copies | Built |
| Workflow | An ordered list of stages, each with one `on_findings` setting (agent, human or fail); a repeat from one stage takes the stronger rung; the session cap is the round cap for every exhaustion; a review without a verdict is a finding on the card; a red head the agent left unchanged re-runs its checks once. Since Stage 11 only a green head merges. Since Stage 12 a pushed head is verified at every cap instead of failing, one cap card, a change request at the cap is the answer, the failing job's log lines in the checks finding | Built |
| Processes | No fixed process: tracks, dependencies, stages and the merge queue as YAML blocks in a process file a project names. A mechanical check (schema, names, needs, graph, floor rules) shared by the loader and `config check`, and `config explain`. Two shipped processes, `maintenance` and `spec`. The later blocks are roadmap 27a | Built |
| Building from a spec | A plan-track card whose planner answers a plan, which factoryd turns into direct-track cards with their dependencies once no question stays open, with no click (roadmap 225). Cards that wait in the queue on their dependencies, a merge queue per project, and a new project from the console seeded from a template. Since Stage 12 the template works out of the box with its own `check`, a deployable app and a staging job that waits for the rollout, and registration needs no human password | Built |
| Security audit | A stage after the review, per project, a secret pre-check on the added lines and one call on the class's `audit_model` with a six-item checklist; findings, a missing verdict included, to the card only | Built |
| Message-in | A `Message` call in the adapter contract; opencode as a server in the pod, one port only factoryd reaches, a per-session bearer; the restart as the fallback for a harness without it. First user: the loop nudge, counted from the event stream; since Stage 12 the supervisor's guidance | Built |
| Untrusted text | One sanitiser: into the brief for outsiders' text only, hidden comments stripped outside code blocks; out to Forgejo, hidden comments stripped, mentions and closing keywords neutralised, off-list links defanged; agent commits squashed under a sanitised subject | Built (Task 89) |
| Answer chain for questions | `questions: [self, model:<tier>, human]` per stage (queue item B), on top of the message call | Not built, waits for Sebastian's scoping |
| Rolls | The code repository rolls through a roll task: a digest pull request from factoryd, a card, the bot's merge, a row per image. The infra repository has no roll: Flux applies its `main`. The merge waits for no session gap, since sessions survive factoryd's restart | Built |
| Model routing | Two LiteLLM classes, `small` and `big`, each its z.ai model with its Alibaba twin behind it for the plan's quota limit (2026-11-01), `premium` OpenAI's Sol with `big` behind it (2026-11-03); a failed model hands the call to its fallback after two retries, and the answering deployment sits in the audit row | Built |
| Capability classes | `coder`, `analyzer` with a report session mode for the screening stage and the sizing step, and `planner` with a plan session mode. The release is the roll task, no class | Built |
| Task analytics | Four task metrics, a revert mark and four panels, no report task | Built |
| SPIRE and OPA | No need appeared in Stage 9 | Deferred |
| Policy expressiveness | When the YAML outgrows plain Go: Cedar through cedar-go (no validator, no formal semantics in the Go port) or the OPA sidecar. Two ideas from Keycard worth taking either way: a soft rule that turns a deny into an approval card, and an observe-only replay of a new policy version against recent audit rows before it goes live (docs/market-research) | Revisit later |
| Session-aware policy | Order rules that read a task's history, such as "tests ran before review" or "no tool X after untrusted content". Budgets already read running totals. When a real case appears (AgentCore Policy) | Revisit later |
| Temporal built-ins | Worker Versioning is GA, but a Pinned workflow blocks its deployment from draining while it waits days on a human, so Auto-Upgrade still needs replay-safe markers like our 18 `GetVersion` calls. Workflow Streams and External Payload Storage to S3 are public preview. Check each against the live task page and the session records split once GA | Revisit later |
| Warm pools | kubernetes-sigs/agent-sandbox keeps idle sandbox pods for claims. Needs the gateway to bind a pod's identity to a task at claim time (today it parses the task ID from the ServiceAccount name) and a pool namespace in place of the namespace per session. No until a design keeps identity, network isolation and cleanup as secure as today; perhaps a spike much later | Rejected for now (Sebastian, 2026-09-29) |
| Status at read time | Derive the board from a fact log on every read instead of stored status columns (Agent Orchestrator). The heal pass covers drift today | Revisit if drift appears |
| Post-deploy verification by intent | Watch the metrics a pull request claims to affect after deploy, up to 14 days (Cleric), a monitoring plan and a verdict per environment (Cursor Rollouts), and recorded browser sessions as UI evidence (FactoryKit, Antigravity). The 15-minute staging soak is the start. Depends on projects that emit such metrics | Revisit later |
| Wider intake | Crash reporting, Slack or Matrix mentions and generic webhooks as intake, with a declarative mapping from event to task (OpenHands JMESPath, Kelos JSONPath plus a prompt template) in place of Go code per event, and hard caps on payload size and tasks in flight. Once projects exist that produce such signals | Revisit later |
| Approval on the phone | A push channel (ntfy or Forgejo notifications) and a small approval page (Happy, Optio). Folded into the notification service: Web Push and an installed PWA first, Telegram second, Discord, WhatsApp last | Roadmap 145, after Stage 15 |
| Evaluation suite | A per-project regression suite from closed issues in Harbor's task format (instruction, environment, verifier), pass rate against a baseline in CI, and promptfoo's before-and-after table on every prompt change. Adopt the Harbor tool or only its format when built. Not the Harbor container registry | Revisit later |
| Hold lock | One global Postgres advisory lock serialises every budget hold. In-memory counters flushed to Postgres (agentgateway) or deduction at several levels (Bifrost) are the references if it ever limits throughput | Revisit if hold latency grows |
| Hold-out scenarios | Acceptance scenarios a step is graded against, kept outside that step's read access (StrongDM). Would belong to a spec stage of the configurable pipelines | Landed: extra promises (hold-outs) that a human keeps or drops at the confirmation (Sebastian, 2026-10-16). A prover session writes their hidden tests, with one blind try and no audit (Sebastian, 2026-11-03). The cards write the tests of the test criteria they carry |
| Reader and writer split | A read-only agent for untrusted text, a writer that never sees it (GitLab). Rejected: every agent keeps the exact input, an optional scan for injection attempts guards it instead | Rejected (Sebastian, 2026-09-29) |
| Command-level policy | Allowlisting commands inside the sandbox (Codex execpolicy, Ona exec-gate, OpenShell binary pins). Rejected: allowlisting every legitimate command is an endless race, so the sandbox allows everything and the blast radius stays contained | Rejected (Sebastian, 2026-09-29) |
| Hard caps | A hold for each call's worst case under an advisory lock, the output clamped to the headroom, the real cost booked in full, a cut call books its hold until the settle window ends; caps per task, day and UTC month, the month over all projects, with LiteLLM's proxy budget behind it. Since Stage 17 the hold for a call's input calibrates from the task's earlier call on the same ref | Decided, calibrated |
| Human identity | Forgejo OAuth2 now, Keycloak only if SSO story demands. A project's members are the writers on its Forgejo repository | Decided |
| Sandbox runtime | gVisor on cloud VMs now; microVMs (Kata or Firecracker) on bare-metal KVM nodes when build volume pays for them, for CI jobs and agent sandboxes alike (7.2) | Decided |
| Worker harness | opencode first. The adapter contract lets several harnesses run side by side, pi and goose are the next to try, the choice is per task class and by measurement | Decided |
| Node hardware | 3x Hetzner Cloud cpx42 (8 vCPU x86, 16 GB, 320 GB disk), about 69 EUR per month each | Decided |
| Management access | Talos nftables firewall allowlisting your home IP, headscale VPN later | Decided |
| Repository layout | `ai-software-factory-infra` and `ai-software-factory-code` now, `demo-app` in Phase 3 | Decided |
| Public DNS | Cloudflare hosts the DNS (registrar Namecheap), DNS-01 certificates, so a base needs no inbound port | Decided |
| CI runner | factoryd's CI spawner: one ephemeral gVisor pod per job for every CI job, repository-scoped ephemeral registration, no standing runner. A pull request's job holds a read-only job token and no secrets. A job of `main` that needs a login gets it for its one run, a project's too. Staging admits on 8080 the pod of the project's smoke job alone | Decided |
| PR image builds | A throwaway Hetzner Cloud build VM per job in a CI project of its own, `buildkitd` over mutual TLS, no credential on the VM, cx23 by measurement. The gVisor build pod is gone | Decided |
| PR build speed | Changed images only, parallel builds, no warm step, build VMs, and an in-cluster read-only cache that only `main` writes, streamed to the VM through the runner pod | Built |
| Go module egress | `storage.googleapis.com` sits in the CI, build and sandbox allowlists by name: the proxy redirects some module zips (`segmentio/encoding@v0.5.4`) to signed URLs there, so removing it breaks every pull request's Go checks. Read-only on 443, no mirror | Decided (the 2026-10-23 removal reversed the same day) |
| Agent pull requests | From a `factory-agent` fork, so PR jobs get a read-only token; two session tokens, read upstream and write the fork; workflow-directory guard in the worker and factoryd | Decided |
| CI registrar | Dedicated `factory-ci` account, organisation owner because the runner API demands it, registration with tokens that factoryd makes per repository, `main` protected with `apply_to_admins` | Decided |
| Missed webhooks | The heal pass re-reads Forgejo every minute and signals what webhooks missed; `Reconcile` at the start of every workflow run | Decided |
| Supervision | Cheap trace detectors over the event stream; since plan E a trip asks the in-session check-in, a second conversation in the agent's own pod under the `checkin` alias, read-only on the live workspace, choosing continue, message into the running session, handover or human, paid from the task's remaining budget under a call cap per conversation, whose last call carries no tools, and a per-card share for the gate, session and dead moments together. Since the 2026-10-28 amendment every trip asks the check-in: a stuck trip after an ignored message carries the stuck rule's line, and the check-in's handover on it climbs a rung. No session runs a subagent, and calls made before the last answer took effect count for no detector. Agent time and check-in per class, process and project. Human answers are kept across attempts in their own brief section. A `no_write` progress detector, and a gate supervisor for the six long gates with wait, retry, cancel or escalate. A 6-minute supervisor timeout, every exhausted task to the card, a repeated trip to the stronger rung. A nudge into the running session before the same-call trip. Since Stage 17 three nudges without new content end the session, the provider's repetition refusal ends it the same way, and the reading threshold is 60 | Built |
| Alerts | An `alerts` table with a verdict per alert, counted in SigNoz, with a precision panel. Alerts on the factory's own namespaces route by the namespace label like a project's | Built |
| Factory model calls | The review and both supervisors call through the gateway with factoryd's token and purpose headers, audited and booked like an agent's | Built (Task 71) |
| Cloud-resource commissioning | A separate Hetzner agent project with a gateway-only token, envelopes, leases and a garbage collector, prices from the provider's price list. Servers and volumes, no buckets. SSH certificates bound to one server. Outbound tcp 53, 80 and 443. Deletion at the last tick before the lease ends | Built |
| Collector safety | A pass that sees a cluster node's IPv4 or another project's label deletes nothing | Decided |
| Task board | The console draws it from the task table; every task is a Forgejo issue; a Forgejo project mirror once its API lands | Built |
| Card faces | One brief per card behind one checked door, read by the agent and the card through one function. One face register with an entry per kind, one vocabulary of answer labels, kind lists a test holds against the code, and the guide's form per writer (5.9) | Built |
| Project screen | One screen per project (5.7): status line, four columns as a view over the task states, the project agent's chat and the card drawer. The project agent is a tool-calling loop inside factoryd that acts through the console's own actions with its own rights and runs no code. Only a human's press carries a human's rights, and the OK per tool is `chat.confirm`. Members are a project's Forgejo writers, approvers per project file, GitHub import and export. Since Stage 16 the board's reads and actions are chat tools, the `system` tool is rendered from the code, refusals name the fitting action, and the planner asks its open questions before acceptance. Stage 17 built the drawer's Chat tab, the message queue, the status line across both columns, the event stream without a poll, the split, the approve warning and GitHub pull request mode | Built in Stage 15, exit test passed. Stage 16 built the chat as the window, members, approvers per project and GitHub import and export on 2026-10-11. Its exit test's chat-only run had one gap, main's CI result, which the `ci` read built after the run closed. A fix round the same evening built the fixes for seven of its findings. Stage 17 built its items on 2026-10-12, 4.11 last, live since roll #488. Its exit test's chat run had one gap, a pull request the factory opened outside a card (roadmap 187), and its lane criterion failed |
| Merge authority | The `factory-merge` bot merges after a whitelisted approval, a human's or `factory-gate`'s, enforced by Forgejo's branch protection. Merge retries are capped at six. A project on `auto` merges class `normal`, or `high` with a passed audit, without a card after a proven reproduction or a strict improvement and an approving review; the factory's repositories are on `auto` too | Built. `auto` built |
| Intake tracks | Whoever files a card sets its track, direct or plan, from the project's process (roadmap 225), and the schema refuses an agent card without one. Every bug from any account or alert starts a task. An improvement files no card until a writer's label commits it. A direct card that is not small goes to the planner. Outsiders' bug reports pass a screening stage. Outsiders' writer-only labels are stripped. The poster's text is untrusted information between random markers | Built |
| Projects | Each project its own Forgejo organisation with a CI user, runner registration and a deploy branch that factoryd alone writes. Flux tenancy through a namespaced account. A default-deny network policy with the file's outside hosts only and a quota per environment. Stricter wins: a project file only tightens the policy's defaults. Reconciled hourly. Settings from the project's file, `objects: factory \| seed` and `agents: coder \| none`, so the factory's two repositories are projects like any. Registered by the reconcile with the admin's login from OpenBao. A cache volume per project for agents and pull request CI. Hostnames are an infra commit. Since Stage 17 a Template update pull request per project keeps the template's files in step | Built |
| Resource kinds | `task` (leased, agent-requested) and `standing` (no lease, registration or a human) in one envelope | Built |
| Hand steps | OpenBao configuration, push mirrors and the console's OAuth app as converging CronJobs. OpenBao opens itself with one part of its key per node. The OpenBao bootstrap, once and again after a change to its engines, policies or roles, stays by hand | Built |
| Spend approvers | The policy's `approvers` list gates resource approval, envelope edits, promotion and the merge approve button. A project file's `approvers:` replaces it for that project since Stage 16 | Decided, per project built |
| Git remotes | Forgejo is primary and push-mirrors both repositories to GitHub with a fine-grained token limited to the two repositories. Sharing code with people moves to admin-created Forgejo accounts | Decided |
| Demo app | A Go link shortener with Postgres, `demo-app/demo-app`, with its own CI/CD: staging, 15 minutes without an alert, prod | Built |

## 11. Build order

Three repositories carry the work. `ai-software-factory-infra` (infra
below) holds what the cluster is: the
OpenTofu for Hetzner servers and firewall, the Talos machine configs, the
Flux's components, the kustomizations that point at the other repositories, and
since Stage 9 the factory's configuration tree `factory/` (5.3). It changes
rarely and stays human-only, `agents: none` in its project file (5.1). `ai-software-factory-code` (factory
below) holds the Go module with both
binaries and the harness adapters, its tests, and its deploy manifests; its
Forgejo Actions pipeline builds images into the registry. It changes often and
is the first repository agents will work on. The demo app arrived in Stage
8 as the first project, `demo-app/demo-app` in its own Forgejo organisation
(5.1).
The split keeps different blast radii separate and makes per-repository
capability grants natural later: `infra` can require a human while the factory
works `factory` and `demo-app`.

1. Ranch: Chunks 1 and 2. Talos cluster via Terraform and Flux, Postgres,
   Temporal, OpenBao, LiteLLM, SigNoz, Forgejo. Re-seed drill included.
2. First loop: intake to merged PR. One opencode worker, gateway v0 with JWT
   auth and virtual keys, sandbox hardening, session records.
3. Teeth: capability policy, budgets, approvals, verification gates, cost
   ledger.
4. Customer: demo app live, Flux deploys, telemetry feeding signals.
5. Self: the factory takes over its own repositories. SPIRE, OPA, model
   review escalation, self-improvement analytics. Closed 2026-09-29: the
   review's findings go back to the agent, the analytics are four task
   metrics with panels, and no need for SPIRE or OPA appeared.
6. Hardening (Stage 10, closed 2026-09-30): the recovery without a
   Forgejo dump, the security audit stage, the review-verdict rule,
   message-in and the loop nudge, the hardened harness configuration,
   hidden tools, stricter wins, protected files, the sanitiser, one model
   provider and a month cap, and a bug lane the factory ran on itself.
7. Building from a spec (Stage 11, closed 2026-09-30): processes composed
   from YAML blocks, lanes, the planner and the plan card, dependencies
   between cards, a merge queue per project, a new project from the
   console seeded from a template, and collision-free names for migrations
   and change ids.
8. Bugfix rounds (Stage 12, round 1 closed 2026-10-01): agent time in
   hours with check-ins, the supervisor's message into the running
   session and one stuck rule, finished work kept at every cap, the
   per-project cache volume, gcc in the sandbox, the failing job's log
   lines, a template that works out of the box, registration without a
   human password and the sanitiser for outsiders only. The Stage 11 spec
   then built clean in under two hours.
9. The project screen (Stage 15, built 2026-10-11, 5.7): the event
   spine and the live board, the status line, the pulse (removed by C20
   on 2026-10-17), five columns
   beside the project agent's chat, and inline answers. Members with
   approvers per project and GitHub import and export moved to Stage 16.
   The exit test, an app built through the chat, passed on
   2026-10-11. Stage 16, the chat as the window, built all of its items the
   same day (5.7), with members, approvers per project and GitHub import
   and export. Its exit test's chat-only run had one gap, main's CI result,
   and the `ci` read built after the run closed it. Stage 17, built on
   2026-10-12, put the lane on its default tier with each call's cost on
   the ledger, closed most of what Stage 16 left open and built the
   screen's open points. Its exit test's chat run took a plan of six
   cards to the last merge with one gap, a pull request the factory
   opened outside a card, and after the probe no lane card landed through
   the lane.
   The rest is in the roadmap, scoped by Sebastian.

## 12. Glossary

| Term | Meaning |
|---|---|
| PV / PVC | Persistent volume (a disk the cluster offers) / claim (a pod's request for one) |
| Operator (Kubernetes) | A controller plus custom object types that runs a piece of software for you on Kubernetes |
| Operator (factory) | The person who runs the factory, a writer on its code repository, who creates projects and invites members. Also the LiteLLM alias of the project agent's model, on the high tier, and the ledger ref of its calls (5.7) |
| CRD | Custom resource definition: the cluster API extension that adds a new object type |
| CNI | Container network interface: the cluster's network layer, Cilium for us |
| WAL | Write-ahead log: the database change log Postgres replicates from |
| ServiceAccount | A Kubernetes identity for a pod, not a person |
| Projected SA JWT | A short-lived token Kubernetes hands the pod, auto-rotated, audience-scoped |
| OIDC | The identity protocol Kubernetes uses to issue and verify those tokens |
| SPIFFE / SPIRE | A standard and its implementation for workload identity beyond one cluster |
| GitOps | The cluster converges to what Git says, Flux for us |
| MCP | Model Context Protocol: how agents call tools and data sources |
| ACP | Agent Client Protocol: how a client drives a coding agent over stdin/stdout |
| OTel | OpenTelemetry: traces, metrics and logs in one vendor-neutral format |
| Gateway API | The Kubernetes-standard way to describe inbound HTTP routing |
| gVisor | An userspace kernel that intercepts container syscalls, stronger isolation than plain containers |
| Kata | MicroVM containers: a real lightweight VM per pod, strongest isolation tier |
| MicroVM | A small virtual machine with its own kernel, started per pod or job on a KVM host (Kata, Firecracker); needs `/dev/kvm`, so bare metal or nested virtualisation |
| Supervisor | The strongest configured model under the `supervisor` alias; since plan E it serves the gate supervisor, the review and the audit — the session supervisor it named is gone, its trip path the in-session check-in; never raises a cap |
| Check-in | The scheduled look at a running session every `check_in` of agent time (45 minutes by default), with no detector tripped; since plan D also the model conversation that judges at the gate, mid-session and at a dead session's ask, under the `checkin` alias, choosing continue, message, handover or human |
| Stuck rule | After a delivered message, a trip with no write since, or a flip-flop or churn, is stuck. Since the 2026-10-28 amendment the check-in judges it with the stuck line in its statement, and its handover climbs the session or runs the next one on the stronger rung |
| Cache volume | A project's directory on its node, `/var/lib/factory-cache/cache-agent-<project>` or `cache-ci-<project>`, mounted at `/cache` for Go's build cache, installed tools and npm's cache |
| Fork PR | A pull request from `factory-agent`'s fork into `sf`; Forgejo gives its CI jobs a read-only token and no secrets |
| Job token | The token Forgejo Actions hands each CI job; writable on a same-repository PR, read-only on a fork PR |
| factory-ci | The Forgejo account that registers the ephemeral runners of the factory's own repositories and reads collaborator permissions |
| Build VM | A throwaway Hetzner Cloud server in the CI project that runs `buildkitd` for one build job, reached over mutual TLS, holding no credential, deleted after the job |
| Store account | The Forgejo account that factoryd makes for one run that writes the store, in one team of one organisation, deleted after the run |
| Build cache | The in-cluster `registry:3` that `main` CI writes and that pull request jobs read with GET and HEAD only. It holds the image layer caches, which reach the build VM through the runner pod, and main's Go build cache |
| factory-merge | The Forgejo bot that merges an agent pull request after a whitelisted human approved it. It cannot push |
| Approvers | The policy's list of Forgejo users who may authorise spend in the console |
| Hold | A reservation of a call's or a resource's worst-case cost, taken before it runs and replaced by the real cost |
| Push mirror | Forgejo's push of every commit to the GitHub copy of a repository |
| Heal pass | factoryd's pass at boot and every minute that starts missing workflows and re-reads Forgejo for signals a webhook missed |
| Timeline | A task's step-by-step record in S3 (`sessions/<id>/timeline.jsonl`), from intake to its final state |
| Envelope | The resource and euro allowance per project for commissioned cloud resources: monthly euros, server types, count, lease length, volume size. A block of the project's file, the policy default when absent |
| Lease | The expiry every commissioned resource and build VM carries. The collector deletes the resource at the last tick before it ends |
| Principal | The name an SSH certificate is valid for. A commissioned server accepts only its own, `resource-<row id>` |
| Project | A repository the factory builds software for, with its settings in a file of the infra repository, its own Forgejo organisation, namespaces and quota. The factory's own repositories are projects at full auto, their objects from the seed |
| Inbox | A member's thread where the factory speaks: the Poker's rows and the Waker's turns. Since 2026-11-03 it refuses typed messages and keeps its buttons, is never the current thread, and the tool `inbox` reads it from any thread (5.7) |
| Project agent | The chat's agent on the project screen: a tool-calling loop inside factoryd that acts through the console's own actions with its own rights, one event whatever the input, and runs no code. Only a human's press carries a human's rights, and the tools that need it are the `chat.confirm` setting (5.7) |
| Project screen | The human's tool, one per project: status line, board, chat and card drawer, each with one job (5.7) |
| Merge rule | A project's setting, `auto` or `human`: whether a qualifying change merges without a card |
| Member | A write collaborator on a project's Forgejo repository. A member gets the project screen of the projects they write and never the factory-level pages (5.7) |
| Deploy branch | A project's branch `deploy`, which holds the rolled state that Flux applies. factoryd alone commits to it, as `factory-projects` |
| Standing resource | A project's environment server: no lease, requested by registration or a human, a fixed monthly line |
| Status line | The project screen's top line: the project's state, cards working, cards that need you, spend against the monthly cap and the GitHub mirror's state, each a link to its page (5.7) |
| Bound | The seconds a gate activity may run before it raises a `gate_bound` alert |
| Gate supervisor | The supervisor model called when one of the six long gates passes its bound. It chooses wait, retry, cancel or escalate |
| Alert verdict | Whether an alert was a real problem, noise or the same cause as another card, set by the supervisor's action, the project agent's judgment or the task's outcome |
| Poster information | An issue author's answer to an information request, carried in the brief as untrusted information, never as authority |
| Configuration tree | The directory `factory/` in the infra repository: `policy.yaml`, `projects/<name>.yaml`, `processes/<name>.yaml` and `templates/<name>/`, read by factoryd, with the commit as the version |
| Pin | The configuration version a task started under; its caps and bounds come from it |
| Stage | One step of the `stages` block of a process file, from screening to merge, with one `on_findings` setting |
| Process | A file `processes/<name>.yaml` of four blocks, tracks, dependencies, stages and merge, that a project names. The loader and `config check` refuse one that cannot work |
| Track | How a card's work runs, set by whoever files it: `direct` builds at once, `plan` plans first and files the plan's cards on the direct track. Replaced the lanes (roadmap 225) |
| Planner | The capability class whose plan steps (a repository map, the spec, the criteria, the cards, a replan, a revert) each store their part of a plan item by item in a draft that factoryd keeps and hand it in through a tool of their own, never code |
| Plan card | The card of a plan: it asks the plan's questions and its confirmation, holds the plan's stages and its account, and files the running stage's cards |
| Plan stage | A block of a plan's work in build order, with its own cards, integration card and gate. Not a stage of a process file |
| Intent | A plan's record of a human's own words addressed to it: the issue, answers, change requests, replan notes and messages to its planner |
| Extra promise | A hold-out: a claim with inputs and expected numbers that a proposer model adds after a revision and a human keeps or drops. The prover writes its hidden test |
| Card brief | A card's title, why line, summary and full text, stored in fields behind one checked door and read by the agent and the card through one function (5.9) |
| Why line | One sentence under a card's title on why its work exists, or on a card that asks, why the question came up and what waiting costs |
| Face register | The code's one table of every kind's face: its ask, why line, story and answers (5.9) |
| Vocabulary | The one label, effect line and fields of each action a human may pick, used on every face, in the inbox and in the chat (5.9) |
| Merge queue | The order of pull requests into one branch, `main` or a stage's branch, at the approval stage: one at a time, each synced with that branch and re-checked when it moved |
| Stage branch | The protected branch `stage-<plan>-r<revision>` that a plan stage's cards merge into, and that reaches main in one merge |
| Template | A directory `templates/<name>/` of files that registration renders into a new project's first commit: since Stage 12 a working app, its `check`, its Dockerfile and its Deployment |
| on_findings | A stage's setting for what its findings do: `agent` (back to the next session), `human` (the card) or `fail` |
| Round cap | The session cap as the bound on returns: a task at its cap has its pushed work verified, then goes to the one cap card with every finding |
| Seed project | A project whose repository objects come from the infra repository and the seed, not from registration (`objects: seed`) |
| Roll task | A task of source `roll` that factoryd files for a green `main` commit with new images: a digest pull request, a card, the bot's merge, roll rows |
| Model tier | A LiteLLM model group of equivalent deployments from several providers; the role aliases map onto tiers |
| Analyzer | The capability class that reads and writes up, never codes, in report mode |
| Report session | A session with a read token only and no push, whose last message factoryd posts as an issue comment |
| Screening | The stage in which an analyzer reads an outside account's bug report before the coder starts and answers clear or suspect |
| Revert mark | A done task's mark when a later pull request undid its change or its alert was filed again within 14 days |
| Security audit | The workflow stage after the review that checks a diff for secrets and risky changes; its findings always go to a human |
| Loop nudge | The message factoryd sends into a running session after three identical calls in a row, before the same-call trip |
| Message port | Port 8091 on a worker pod, where factoryd alone posts a message into the running session with a per-session bearer |
| Sanitiser | `internal/sanitize`: strips hidden text outside code blocks from an outsider's text into the brief, and strips hidden text and neutralises mentions, closing keywords and off-list links in agent text out to Forgejo |
| Protected files | Manifests, lockfiles, `CODEOWNERS` and top-level dot files, which rank `high` in the policy gate, and agent instruction files, which rank `policy` and wait for a human |
| Stricter wins | The rule that a project file may only tighten the policy's defaults and caps |
| Month cap | `budget.month_eur`: the variable spend of every project and the factory in one UTC month; a task that meets it parks at a human card |
| Cap reset | A human's restart of the day cap's, the month cap's or a project's month cap's count from the status panel; the cap stays, and no agent can press it (5.4) |
| Premium cap | `budget.premium_month_eur`: the spend on the pay-per-token `premium` class in one UTC month; a premium call past it runs on `big` |
