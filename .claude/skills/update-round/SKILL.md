---
name: update-round
description: Update the parts of the factory that it never moves by itself (Talos, Kubernetes, Cilium, and the tools of this machine), first on a throwaway trial cluster, then on the live local factory with a saved copy as the way back. Use when the factory's card "held lines are behind" arrives, or when Sebastian asks for the update round.
---

# Update round

The factory's nightly routine `update` moves every dependency but the lines that keep `hold`: the nodes' own images (Talos, Kubernetes, Cilium, Flux) and the tools of the machine that runs this round. A part of the cluster that stores data moves by its own card once its restore is proven. A fault in a held line breaks the factory's own way to undo a change, so a local agent moves these lines, with a trial first. This skill stays the way for the held lines until the job `node-update` is switched on. The factory files one card at most every 60 days when a held line is behind. That card starts this skill.

One program does the work: `bases/local/base` of the infra repository (`~/repos/ai-software-factory-infra`). Read `bases/local/README.md`, section "The round", before the first step.

## Rules

- The round is the only heavy job on the machine. Stop builds and test runs first. Never run a trial beside one.
- Never edit a version or a digest by hand. `upstream-bump -held apply` writes them.
- The live step runs only when the trial's round ended with exit 0.
- Run the live step while no card runs and outside 02:00 to 03:00 UTC: the database's daily backup and Forgejo's dump run then.
- The trial must be down at the end, whatever happened: `bases/local/base trial down`.
- Sebastian's home address, keys and names never enter a repository, a commit or a report.

## Steps

1. **Find what is behind.** In a fresh worktree of the code repository at `origin/main`:

       go run ./cmd/upstream-bump list 2>/dev/null | grep '"held":true'; git checkout -- .

   `list` writes into the tree, so the checkout is needed. Set `TALOS` to the `to` value of the `factory.talos.dev/installer/...` line and `CILIUM` to that of `quay.io/cilium/cilium`. If neither is behind, the node layer has nothing to do: go to step 8.

2. **Read the versions the new Talos names.**

       mkdir -p ~/.cache/update-round && curl -fsSLo ~/.cache/update-round/talosctl https://github.com/siderolabs/talos/releases/download/$TALOS/talosctl-linux-amd64 && chmod +x ~/.cache/update-round/talosctl && ~/.cache/update-round/talosctl images default

   Set `K8S` (the kube-apiserver tag), `ETCD`, `COREDNS` and `PAUSE` from the output. A newer patch of the same Kubernetes minor is also valid.

3. **Read the envoy tag Cilium's chart pins.**

       ENVOY=$(helm show values cilium --repo https://helm.cilium.io --version ${CILIUM#v} | grep -A1 'repository: "quay.io/cilium/cilium-envoy"' | sed -n 's/ *tag: "\(.*\)"/\1/p' | head -1)

4. **Move the lines.** `SCHEMATIC` is the hex name in the installer line of `upstream-images.txt`.

       go run ./cmd/upstream-bump -held apply factory.talos.dev/installer/$SCHEMATIC:$TALOS registry.k8s.io/kube-apiserver:$K8S registry.k8s.io/etcd:$ETCD registry.k8s.io/coredns/coredns:$COREDNS registry.k8s.io/pause:$PAUSE quay.io/cilium/cilium:$CILIUM quay.io/cilium/cilium-envoy:$ENVOY

   Exit 1 wrote nothing: read the "Not resolved" line, correct the name, run it again. The last output line, `round <TALOS> <K8S>`, holds the round's arguments. `git diff --stat` must show `upstream-images.txt` alone.

5. **Try it on the trial.** In a fresh worktree of the infra repository at `origin/main`:

       bases/local/base trial up
       cp <code worktree>/upstream-images.txt <code worktree>/upstream-files.txt .
       cp ~/.local/bin/talosctl ~/.cache/update-round/talosctl.before
       install ~/.cache/update-round/talosctl ~/.local/bin/talosctl
       bases/local/base trial round $TALOS $K8S
       bases/local/base trial down

   `up` must run before the copy and before the new `talosctl`, so the trial starts at the versions the live factory runs. The round refuses unless `talosctl` is at `$TALOS`: an older one does not know the new Talos's upgrade paths. `up` refuses when memory is short: free memory, do not force it. The round takes about 14 minutes. It saves the trial, upgrades it, checks it and runs one card from issue to merge. On a failed step it restores the trial and exits 1 with one line that names the step. On exit 1: run `down`, put the old tool back (`install ~/.cache/update-round/talosctl.before ~/.local/bin/talosctl`), report the line to Sebastian, and stop. Never go on to the live factory.

6. **Update the live factory.** Check first: no disruption budget but OpenBao's and a database primary's allows 0 (`kubectl get pdb -A`: such a pod holds its node's drain until the round gives up), no agent session runs (`kubectl get pods -A | grep factory-agents- | grep -v factory-agents-gate-` prints nothing: each project's gate pod always runs), and the time is outside 02:00 to 03:00 UTC. Tell Sebastian that the factory is away for 40 to 60 minutes. Then, from the same infra worktree:

       bases/local/base local round $TALOS $K8S

   On exit 0 it prints the versions before and after. On exit 1 it has restored the saved state: put the old `talosctl` back as in step 5, report the line and stop. If it says that the restore failed too, stop and ask Sebastian. Do not try a repair alone.

7. **Land the lists.** Commit `upstream-images.txt` in the code worktree and merge it by a pull request to the code repository's `main`. Do not commit the lists in the infra repository: after the deploy the factory opens that pull request itself. `kubectl` on this machine (`/usr/local/bin/kubectl`) should match the new Kubernetes minor.

8. **The other held lines**, only when step 1 listed them. Each needs a hand pin in the infra repository as well, so do one at a time and run the infra repository's `scripts/config-check` after each:
   - `tofu`, `helm`: `-held apply tofu helm`, then install the binaries.
   - `terraform-provider-hcloud`: `-held apply` its name, then `versions.tf` and `tofu init -upgrade`.
   - `docker.io/library/debian:trixie-slim`: `-held apply` it, then the `FROM` digest in `bases/local/Dockerfile` and `bases/local/Dockerfile.tools`.
   - Forgejo, Temporal, LiteLLM (lines marked `round`, behind by a newer minor): one part per round. Read the new minor's release notes for a change of stored data. Take a saved copy first: `bases/local/base local save`. Then `-held apply` the part's names, such as `code.forgejo.org/forgejo/forgejo code.forgejo.org/forgejo-helm/forgejo`, and land the lists as in step 7. They need no hand pin: the infra project's routine `update` moves the cluster to the lists by a card of the part, and the factory judges the move and takes a failed one back. A newer minor of these parts counts as a change of stored data, so the card waits until the infra project's file says `restore: proven` for the part. If the part does not come back healthy and the factory cannot take it back, run `bases/local/base local restore` and report. The trial cannot try these parts yet: it starts them from the infra repository's pins, and no step moves those pins on the trial.
   - Flux: the controller lines with the tags of the flux2 release, the `flux` line, then `clusters/sf/flux-system/gotk-components.yaml` from `flux install --export`. Flux applies every change of the cluster, so try it on the trial first, as in step 5.

9. **The models.** `scripts/model-tiers/measure.py` of the infra repository measures the candidates of `candidates.json` on three fixed samples through the model gateway. It costs model money, so tell Sebastian the number of calls first and wait for his yes. `measure.py table` ranks the candidates of each tier, and a candidate needs 7 of 9 passes to count. Propose a change to the model map only when a candidate ranks above the model in use. Sebastian decides on it. The map lives in LiteLLM's configuration of the infra repository, and only there.

10. **Report and clean up.** Report: the versions before and after, the time the factory was away, and each step that failed. Remove both worktrees and `~/.cache/update-round`. Run the `cleanup` skill.

## What the trial does not prove

The trial is one node with empty data. Unproven on the live factory until its first round: the database's switch of its primary away from a node that restarts, and a clean stop within 300 seconds under load. The saved copy is the way back for both. A restore brings back the disks and moves the database's archive in the bucket back to the save. It does not take back mirrored commits and comments on GitHub. After a restore, check that both database replicas stream: `select application_name, state from pg_stat_replication` on the primary.
