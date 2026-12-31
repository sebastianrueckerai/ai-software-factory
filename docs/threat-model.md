# Threat model

The factory's security in one page: what the sandbox stops, what it does not stop, and the two holes we know about and accept. A named hole says more than a claim of safety. Written 21 October 2026, from the code as it stands. Paths are relative to ai-software-factory-code unless they start with `infra:`.

## The attacker we model

The agent is the adversary. Its output is untrusted: wrong code, malicious code, or behaviour injected through the signals plane, where issue text, alerts, roadmaps and scraped pages enter. Anyone who compromises a sandbox pod stands in the same place. A compromised control plane (factoryd, the gateway, Postgres, the cluster) sits outside this model. That is cluster security, and no audit trail inside the cluster survives it.

## What the sandbox stops

- One throwaway pod per session in a namespace of its own: gVisor runtime class, restricted pod security, uid 1000, no capabilities, read-only root filesystem, emptyDir volumes, a quota of two pods. The namespace is deleted when the task ends and a boot sweep deletes orphans. `internal/factoryd/runner.go` (`sandboxPodSpec`).
- No credential reaches the agent. The read token lives only in the clone init container. The write token is minted after the agent process is dead, used once for the push and revoked. The gateway identity is a projected service account token that expires after one hour. The message bearer reaches the pod only as a hash. `internal/factoryd/forgejo.go`, `internal/factoryd/message.go`, `internal/factoryd/completion.go`.
- The network is closed. A Cilium network policy denies all egress and allows by name: the model gateway, Forgejo in the cluster, the Go module proxy, the Go checksum database, the Go module storage and the npm registry on port 443, DNS for exactly those names, and a leased server as one address on port 22. The cloud metadata address is denied outright. `internal/factoryd/runner.go` (`workerEgressSpec`).
- The closed network is proven before every session. The worker probes the gateway, a canary name, the metadata address, a direct public IP and an off-list DNS name. Any open path fails the start and escalates. `cmd/agent-worker/egress.go`.
- The gateway dials out, not the agent. It resolves a name once, refuses non-public addresses and dials the address it checked, so DNS rebinding cannot redirect a call. `internal/gateway/egress.go`.
- Policy is code outside the model. Risk classes follow file paths and forbidden paths fail the task. A migration that removes data, the prompts, the policy tree, the agent instruction files, the runner's files and every approval keep a human at every autonomy level. The cards of a plan's stage merge into the stage's branch with no human, nothing on that branch reaches a running system, and the one merge into main asks for all of them. A file that steers later sessions asks a human at the card itself. A closed plan's cards neither start nor merge, and a floor of four gate stages holds that no project file may lower. A tool that takes merged work off main, `revert_card`, is offered to the repair card of a red main alone. The agent only names the card, and code makes the revert, which passes the gates like any work. `internal/policy/risk.go`, `internal/policy/process.go`, `internal/policy/policy.go`, `internal/factoryd/roll_takeback.go`.
- Every model call holds its worst-case cost under a database lock before it runs, at the task, day, month and project caps. A missing cap reads as zero and stops all spend. `internal/policy/holds.go`, `internal/gateway/server.go`.
- Every gateway decision, admit or refuse, is audited with the policy version and the cost. Known secrets are scrubbed before anything leaves the pod. `internal/gateway/store.go`, `internal/redact`.

## What it does not stop

- An agent working inside its permissions. It reads the repository it works on, spends to its caps and writes to humans. The gates judge the result. They prove the output, not the intent.
- Prompt injection that survives screening. It changes what the agent does inside those permissions. The bound on the damage is the sandbox, the fork and the budget.
- A bad release from an outside maker. The factory's own move of a pinned version merges on green checks with no model review. The bounds are the wait of three days for a new version of the code repository, the daily vulnerability scan, the human approval that the policy keeps on its paths, and the test of a part's move, which reverts a failed one (`internal/upkeep/bumppass.go`, `internal/factoryd/gates.go`, `internal/taskflow/part.go`).
- Audit without tamper evidence. The audit trail is database rows and object storage, not a signed log.
- gVisor, not a microVM. The kernel attack surface shrinks, hardware isolation is absent. The tradeoff keeps the factory on cheap commodity servers. [architecture.md](architecture.md) section 7.2 holds the stronger-isolation fork.
- A chat token. It is a full delegate of its human in one project, merges and spend included. Two paths lead there. A leaked token, from a laptop, a shell history or a CI log. Injected text in the agent's context: Claude Code reads card text in the chat's replies, and text that passes the inbound sanitiser can still steer it. The bounds are one project per token, a lifetime of at most 90 days, revoke on the human's page with the last use shown, the writer check on every request, the token's name on every message and event it causes, the spend caps (task, day, month, project) and the gates, and no direct use at Forgejo. See [architecture.md](architecture.md) sections 5.6 and 5.7.
- Accepted risks, tracked in [roadmap-risks-and-rejections.md](roadmap-risks-and-rejections.md) items 86 to 106: Forgejo tokens sit in plaintext in Postgres and its backups (88), the node agent runs as root (93), the SigNoz webhook password can file tasks (94), a sandbox can forge telemetry records (104), and Forgejo offers only an ssh-rsa host key (106).

## The jobs that hold more

Two jobs of the cluster hold rights that no other part of the factory holds. A small fixed program runs in each, and no model takes part.

The namespace `node-update` holds the Talos role `os:admin`, so whoever holds it holds every node. The walls: the namespace is a Flux part of its own and admits workloads from that part alone, a check refuses a change of it from any other file, a human approves every change of the paths that decide this, and every pod outside the namespace is cut off from the nodes' admin port. The exception to the approval is the files with the wanted versions, which the job and the admission policy hold to real releases. What stays open: the credential is a Secret, and CNPG's operator, its barman plugin, cert-manager and Flux may read the Secrets of every namespace. CNPG's operator may also create pods in namespaces that admit the host's network, and such a pod reaches the port. Flux's controllers are cluster admins. Whoever takes over one of these holds the nodes (`infra:talos/README.md`).

The namespace `part-guard` backs up and restores the parts that store data. It reads every Secret of `platform` and `forgejo`, runs commands in every pod of both and creates Jobs there, so whoever controls it controls the platform. A human approves every change of its directory but the image of the job (`infra:k8s/platform/part-guard/README.md`). To take back a move of Flux it may also suspend Flux's sync and patch the four Deployments of Flux's controllers. Flux's controllers are cluster admins, so the admission policy `part-guard-flux` bounds these patches. A template holds only the maker's own image by its digest, runs no command, mounts and reads nothing new and keeps the lockdown of kustomize-controller (`infra:k8s/platform/part-guard/admission.yaml`).

## The CI after a merge

Merged code runs in CI. Every CI job runs in a gVisor pod that factoryd starts for that one job, and no standing runner exists. So no CI job runs beside a privileged Docker daemon that holds its node, and no repository of the factory or of a project holds a standing Actions secret that the factory set, so a workflow on a branch finds none. A job of `main` gets more than an ordinary pod only after factoryd read from Forgejo which push or dispatch on `main` started which job of which workflow. A pull request, a branch, another workflow file or another job name gets an ordinary pod with no secret, no build machine and no login (`internal/chain/chain_ci.go`). A project's `main` jobs get their logins the same way, for the one run (`internal/chain/chain_logins.go`).

- The check pod has no ServiceAccount token and no login of the factory's own. It holds the job token that Forgejo makes for each job, which can write the repository except where a branch protection refuses it. It writes the Go build cache of pull request checks, so merged code can plant a compiled package that later checks take. The images pod may write that cache too.
- The images pod and the project image pod each hold two logins made for one run: a token of the store that writes the packages of `sf`, and a token of OpenBao that signs with one key, at most 13 times for main's images and 3 times for a project image, within 75 minutes. The keys never leave OpenBao and are not exportable. The store accepts a revoked token for up to 24 hours more, and the build machine holds a bearer of the store in memory that writes all of `sf` for as long. So the rights of the account are the bound. A signature says that this job built the image, not that the merged code is good (`internal/chain/chain_logins.go`, `infra:k8s/platform/openbao/config.sh`). OpenBao records every request in its pod's log.
- A project's image job holds a store token that writes the packages of that project's organisation alone. Its jobs that roll hold a token towards factoryd that ends with the pod, and factoryd takes the commit and the job from its own record. Its smoke job holds the values of staging's secrets and runs the project's merged test script.
- factoryd alone commits to each project's `deploy` branch. So one program holds the write to every project's deploys, and a deploy needs a running factoryd.
- A project's own images carry no signature. The job that would sign is the job that names the digest.
- A secret that a human sets by hand in a project's repository stays readable to a workflow of any branch. factoryd neither makes nor removes it.
- An account that writes the code repository can dispatch the project image job. It can get a signed image of Debian packages and files of the store, under a key that factoryd never asks for.
- A runner names its labels itself, so a foreign one could take main's check and report it green. The seed deletes every runner that factoryd did not register and ends every registration token. An owner of an organisation or a repository can still fetch a new registration token, with a token that only reads, and the factory holds such a token (`forgejo-ci-org-read`). The guard is an alert for each runner that factoryd did not register (`infra:README.md`, "The logins of CI's jobs").
- Every CI job, a pull request's too, needs OpenBao unsealed and Forgejo's answer. Without them no job gets a pod.
- The account that copies outside files can also replace a Helm chart archive in the store (`infra:README.md`, "The logins of CI's jobs"). The factory's copy runs its own scripts alone, never a project's, and refuses a chart that the store holds with other bytes.

## The unseal key on the nodes

OpenBao opens itself after a start. Its unseal key is split into one part per node, and two of the three parts open it. Each part is a file on its node's disk, never in a Secret or in git. One stolen disk opens nothing. A human approves every change of the files that hold and send the parts. Copies of two nodes' disks open OpenBao, so a copy of a disk needs the same guard as the disk. Whoever holds the role `os:admin` can read every node's disk. On the local base one machine holds all three disks and the seed file, so the split protects nothing against that machine (`infra:README.md`, "OpenBao opens itself").

## The two known holes

### Hosted model APIs see the code

Every session, review, audit and supervisor call sends briefs, diffs and repository excerpts to the model providers behind the gateway, today Z.ai and Alibaba (`infra:k8s/platform/litellm/helmrelease.yaml`). The channel is wide: a review diff is cut at 48 KiB and a request body may reach 16 MiB. The gateway filters fields, not content. It keeps the chat fields, function tools and text parts, refuses provider tools, images, audio and files, and `internal/redact` scrubs known credentials. Nothing else reads what a prompt carries. The tool providers Firecrawl, Replicate and Fal see agent-chosen arguments the same way.

Accepted because model APIs are a commodity, like the provider that runs your servers and so holds your data (launch decision 5). The swap point is built: a self-hosted model sits behind the same gateway. None is configured today.

### The Go module proxy is a covert channel

The DNS allowlist names four public hosts, the price of a usable toolchain. A `go get` of an invented module path carries that path to proxy.golang.org, so an agent can leak a few hundred bytes per request (the code repository's README). The npm registry and the Go module storage carry the same class of channel, bounded the same way. Wider egress was rejected for this reason: it would widen the bound (roadmap item 281).

Read with this: [architecture.md](architecture.md) sections 6.3 and 6.4 and [evidence.md](evidence.md).
