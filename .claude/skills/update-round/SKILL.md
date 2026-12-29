---
name: update-round
description: Update the lines that the factory never moves by itself (the tools of this machine: tofu, helm, the flux command, the Hetzner provider, the local base's Debian image, talosctl and kubectl) and measure the model map. Use when the factory's card "Start the update round" arrives, or when Sebastian asks for the update round.
---

# Update round

The factory's nightly routine `update` moves every dependency by a card: libraries and images, the parts of the cluster, the parts that store data, the nodes (Talos and Kubernetes, by the job `node-update`), Cilium and Flux. Only the lines that keep the word `hold` in the code repository's lists stay. Most of them are tools of the machine that runs the factory's scripts: they run outside the cluster, so no card can move them. The factory files one card at most every 60 days when a held line is behind. That card starts this skill.

## Rules

- Never edit a version or a digest in a list by hand. `upstream-bump -held apply` writes them.
- Move one tool at a time, and run the infra repository's `scripts/config-check` after each.
- Sebastian's home address, keys and names never enter a repository, a commit or a report.

## Steps

1. **Find what is behind.** In a fresh worktree of the code repository at `origin/main`:

       go run ./cmd/upstream-bump list 2>/dev/null | grep '"held":true'; git checkout -- .

   `list` writes into the tree, so the checkout is needed. Each line names a held line, its version and the newest one. A line that a chart pins (SigNoz, its ClickHouse and collector images) moves with the card of its chart: leave it. The runner's three lines (`forgejo/runner`, `catthehacker/ubuntu`, `library/docker`) have no step here: report them to Sebastian.

2. **Move the tools**, only those that step 1 listed. Each has a hand pin in a fresh worktree of the infra repository (`~/repos/ai-software-factory-infra`) at `origin/main` as well:
   - `tofu`, `helm`, `flux`: `go run ./cmd/upstream-bump -held apply tofu helm flux`, then install the binaries on this machine. `flux` is the command of this machine. The cluster's Flux is the line `flux2`, which the factory moves.
   - `terraform-provider-hcloud`: `-held apply` its name, then `versions.tf` and `tofu init -upgrade`.
   - `docker.io/library/debian:trixie-slim`: `-held apply` it, then the `FROM` digest in `bases/local/Dockerfile` and `bases/local/Dockerfile.tools`.

   Exit 1 wrote nothing: read the "Not resolved" line, correct the name, run it again.

3. **Match talosctl and kubectl to the cluster.** The factory moves the nodes, and these two tools of this machine follow by hand. `talosctl version --client` must name the version of the line `ghcr.io/siderolabs/talosctl` in `upstream-images.txt`, and `kubectl version --client` the minor of the line `registry.k8s.io/kube-apiserver`. Install the release's binary when one is behind:

       curl -fsSLo /tmp/talosctl https://github.com/siderolabs/talos/releases/download/$TALOS/talosctl-linux-amd64 && install /tmp/talosctl ~/.local/bin/talosctl && rm /tmp/talosctl

4. **Land the changes.** Commit the lists in the code worktree and merge them by a pull request to the code repository's `main`. Commit the hand pins in the infra worktree and merge them by a pull request to its `main`. Do not commit the lists in the infra repository: the factory copies them there itself.

5. **The models.** `scripts/model-tiers/measure.py` of the infra repository measures the candidates of `candidates.json` on three fixed samples through the model gateway. It costs model money, so tell Sebastian the number of calls first and wait for his yes. `measure.py table` ranks the candidates of each tier, and a candidate needs 7 of 9 passes to count. Propose a change to the model map only when a candidate ranks above the model in use. Sebastian decides on it. The map lives in LiteLLM's configuration of the infra repository, and only there.

6. **Report and clean up.** Report: each tool's version before and after, and each step that failed. Remove both worktrees. Run the `cleanup` skill.
