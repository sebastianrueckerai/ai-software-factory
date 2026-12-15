# Plan: run the factory on one machine

Status: decided with Sebastian on 2026-12-15. Nothing is built.

## Goal

Run the factory on Sebastian's main machine without paying for Hetzner servers. Everything above the machines stays the same: the Talos configuration, Cilium, the Flux manifests, the images and the code. Only the layer that makes the three nodes changes. The same split must later carry a home cluster of three older PCs.

## What the factory needs from its base today

Measured from the infra repository and the code repository on 2026-12-15:

| Need | Today on Hetzner | Why it matters for a local base |
| --- | --- | --- |
| Three nodes | 3 × `cpx42` (8 vCPU, 16 GB RAM, 320 GB disk), private net `10.0.1.10` to `.12` | Postgres runs 3 instances and refuses two on one node |
| The operating system | Talos 1.14.1 with the gVisor extension | Every agent pod and CI pod must run under gVisor, and an admission policy refuses any other pod |
| The network | Cilium: network policies by host name, the gateway on ports 80 and 443 of every node, WireGuard, no kube-proxy | factoryd writes Cilium policies at run time |
| Three public names | `git.`, `console.` and `signoz.aisoftwarefactory.world`, in manifests, an admission policy, workflows, Dockerfiles and Go defaults | Images, charts and git all come from `git.aisoftwarefactory.world` |
| Certificates | Let's Encrypt over HTTP on port 80 | A machine at home is not reachable from the internet |
| Object storage | Five buckets at Hetzner: backups, Forgejo's packages (all images and charts), Go modules, SigNoz's cold data, session records | The buckets hold the factory's durable state |
| The Hetzner API | Throwaway build servers for untrusted pull requests, and agent servers | Their firewalls let in the three Hetzner node addresses only |
| The start | A recovery from the backups in 20 manual steps ([reseed runbook](../ai-software-factory-infra/docs/reseed-runbook.md)) | There is no path that starts empty |

No manifest uses a Hetzner storage driver, a Hetzner load balancer or a node name. That is why a swap of the base is possible at all.

## The design

### One factory, several bases, one active at a time

A base is whatever makes three Talos nodes on the network `10.0.1.0/24`. There are three:

- `hetzner`: the OpenTofu code of today.
- `local`: three virtual machines on the main machine.
- `home`: three PCs, later.

The factory is one factory. Its state (the database, the repositories, the packages, the secrets store) lives in the object storage, as today. A switch of base is the reseed that the runbook already describes: stop the active base after a last backup, start the other base, recover from the backups. The local base then keeps its state on its own disks from day to day, and stops and starts in minutes without a reseed.

Two bases must never run at once: both would write the same backups, push the same GitHub mirrors and answer the same Telegram and Discord bots. A marker object in the backups bucket names the active base. The start script refuses when the marker names another base.

Rejected: a second, separate factory for development, with its own names and its own state. It needs the host names made configurable in every manifest, policy, workflow and Dockerfile, and it leaves two factories to keep in step.

### The local base: three Talos machines under KVM

- OpenTofu with the libvirt provider makes one network (`10.0.1.0/24`, outgoing traffic through the host) and three virtual machines with the addresses of today.
- Each machine boots the Talos 1.14.1 image of the same schematic, so the gVisor extension is there.
- The machines get the same generated Talos configuration and the same patches. The disk rule ("the disk above 100 GB"), the volumes and the kubelet reserves stay valid, because each machine gets a 320 GB disk that takes real space only as it fills.
- Size: three machines of 16 GB RAM and 8 vCPU, the Hetzner size. That is 48 GB of the machine's 93 GB while the factory runs. The decided 16 + 8 + 8 GB did not fit when measured: an 8 GB machine has 5.3 GiB allocatable, and the trusted CI runner alone asks for 7 GiB. With no session running, the pods ask for 23 GiB of the 40 GiB allocatable. No manifest names a machine size: the factory measures each node's free room and admits cards by it. The sizes are the variable `NODES` of `bases/local/nodes.sh`.

Rejected:

- Talos in Docker: it cannot load the gVisor extension and has no real disks, so the Talos patches would differ.
- k3d, kind or minikube: not Talos. The API server address, the storage paths, the kernel log feed and the registry mirrors would all need a second version.
- One large node: Postgres with three instances would need a second manifest.

### The names and the certificates

The three names stay. Three readers must resolve them to the local nodes:

- Pods: the CoreDNS rule of today already does it.
- Nodes, for image pulls: the DNS of the local network answers the three names with the node addresses.
- The main machine (browser, git, kubectl): its resolver asks the local network's DNS for `aisoftwarefactory.world` while that network is up. When the Hetzner base is active, the network is down and the public DNS answers.

The certificate is for the machines inside the factory, not for the browser: the nodes pull images, Flux reads charts, CI jobs push and agents clone over HTTPS from `git.aisoftwarefactory.world`. Every one of them trusts the public certificate authorities only, so a private authority would need a change in every image.

Let's Encrypt proves a name over port 80 today. No port opens at home, so every base moves to the proof over DNS: cert-manager writes a text record through the DNS provider's API, and Let's Encrypt reads it from the public DNS. Namecheap's API needs a fixed list of addresses, so the DNS hosting moves to Cloudflare, whose API cert-manager knows without an add-on. The domain stays registered at Namecheap.

- The issuer changes once, for every base: `ClusterIssuer` with the DNS proof and a Cloudflare token from a secret that `seed-secrets.sh` seeds.
- The three names stay plain DNS records at Cloudflare, not proxied, so traffic to the Hetzner base goes straight to its nodes.
- The runbook's step that sets the three addresses changes from Namecheap's dynamic DNS call to one call of Cloudflare's API.
- Until the token exists, the trials run on the certificates that the runbook restores from the backups. They last at most 90 days after their issue.

### The object storage stays at Hetzner

The five buckets stay where they are, at about EUR 5 a month. They are the factory's durable state and the path between the bases. The cost: every image that a node does not hold yet comes from Hetzner over the home line, and so do the backups. A local object store is possible later, when the home cluster exists. It is not part of this plan.

### What changes above the base

By design, three things, each for every base and not for the local one alone:

1. **`cluster-facts` leaves the repository.** The ConfigMap holds the nodes' public addresses, which the firewalls of the Hetzner build servers and agent servers let in. It is a fact of the base, so the base writes it at every start. For the local base the address is the home line's public address.
2. **The off and on scripts split.** The steps that talk to Kubernetes (last backups, wait for open runs, suspend and resume the CronJobs, unseal OpenBao) become shared. The steps that talk to a base (snapshot and delete servers, or shut down and start virtual machines) become one small driver per base.
3. **The certificate issuer** proves the names over DNS (see above).

The reseed also becomes a script. Today it is 20 manual steps, and a switch of base would run them each time.

### What stays on Hetzner by choice

- The throwaway build servers for untrusted pull requests and the agent servers. They cost cents per use. A local replacement is a change of the factory, not of the base.

## Stages

| Stage | Content | Proof |
| --- | --- | --- |
| 0 | Sebastian's part: the DNS hosting at Cloudflare and the token (see below) | The public DNS answers the three names from Cloudflare |
| 1 | Trial: one Talos machine of the right schematic under KVM, with the patches of today | A gVisor pod runs; the volumes of the patches exist |
| 2 | `bases/hetzner` (today's OpenTofu, moved) and `bases/local` (libvirt); the name resolution | `tofu apply` gives three ready Talos nodes; the three names resolve from a node and from the main machine |
| 3 | Shared off and on steps, one driver per base; the marker of the active base; `cluster-facts` from the base | Off and on work on the local base; a start on the wrong base is refused |
| 4 | First local reseed by the runbook, by hand. Every difference from the runbook is logged and then either fixed in the base or named as a shared change | Every Flux Kustomization and HelmRelease is ready; the console opens |
| 5 | The reseed as one script | A second local reseed from zero runs without a manual step |
| 6 | The issuer with the DNS proof; the address step of the runbook on Cloudflare's API | A certificate is issued anew on the local base |
| 7 | Acceptance: a scripted card from intake to merge on the fake provider, a CI run, a roll, a backup, a stop and a start | Each passes; the run costs no model tokens |
| 8 | The way back: one reseed on Hetzner from the backups that the local base wrote | The Hetzner factory comes up with the local state. This costs about one day of servers, EUR 10 |

Stage 1 comes first because it is the cheapest way to find out that the plan is wrong.

## Risks

- **The Hetzner nodes have two network cards, the local ones have one.** A Talos patch may depend on it. Stage 1 shows it.
- **Disk.** Three 320 GB disks are promised against 759 GB free. They fill only with real data: about 112 GiB of volumes plus images and caches. A full host disk would stop all three nodes. The start script checks the free space.
- **The home line.** Image pulls and backups go through Hetzner's storage. The first start pulls every image once.
- **The home address changes.** Then the firewalls of new Hetzner build servers must follow. The start script rewrites `cluster-facts`; a change in the middle of a day breaks untrusted builds until the next start.
- **Memory.** 32 GB go to the factory while it runs. A day with more parallel work needs larger machines and a restart.

## Decided on 2026-12-15

1. One factory that moves between bases. No second factory for development.
2. Certificates by the proof over DNS, with the DNS hosting at Cloudflare. No port opens at home.
3. Machine sizes 16 + 8 + 8 GB. Measured, they do not fit; the base runs three machines of 16 GB.
4. Stage 8, the way back to Hetzner, stays in the plan. It costs about EUR 10, so it starts only on Sebastian's word.

## Sebastian's part

1. Create a Cloudflare account and add the site `aisoftwarefactory.world` on the free plan. Cloudflare reads the existing records.
2. Compare the records it found with the list at Namecheap. Set `git`, `console` and `signoz` to "DNS only" (grey cloud).
3. At Namecheap, set the domain's nameservers to the two that Cloudflare names.
4. Create an API token: permission Zone, DNS, Edit; zone resources: only `aisoftwarefactory.world`.
5. Put the token into `.env.tools` as `CLOUDFLARE_DNS_TOKEN`. Do not paste it into a chat.

## Not in this plan

- The home cluster. It reuses everything except the creation of the machines.
- A local object store.
- Local replacements for the Hetzner build servers and agent servers.
- Access to the local console from outside the home network.
