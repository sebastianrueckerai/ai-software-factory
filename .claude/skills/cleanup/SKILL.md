---
name: cleanup
description: Free the disk space this project's work leaves on Sebastian's machine (Go build caches, Docker leftovers, scratch copies, worktrees). Use at the end of a long task, after builds or test sweeps, or when free disk runs low. Deletes only caches and leftovers, never data.
---

# Cleanup

Work on this project fills the disk fast: one night of mutation sweeps grew the Go build cache to 1.1 TB and left the machine with 74 MB free. Clean up after every job, and never let a cache pass its limit.

## While working

- A mutation sweep or any loop of many builds runs with its own cache: `export GOCACHE=/tmp/<job>/gocache`. Delete that folder past 30 GB, and at the end of the job.
- A job deletes its scratch copies under `/tmp/<job>/` when it ends.
- A finished task removes its git worktrees and branches (`git worktree remove`, `git worktree prune`).

## The check

Measure first:

    df -h / | tail -1
    du -sh ~/.cache/go-build ~/.npm ~/.cache/pip /tmp/prune-* 2>/dev/null
    docker system df

Then act on each limit that is passed:

| What | Limit | Action |
| --- | --- | --- |
| Go build cache `~/.cache/go-build` | 50 GB | `go clean -cache` |
| Docker volumes no container uses | any | `docker volume prune -af` |
| Docker images no container uses | unused for 7 days | `docker image prune -af --filter until=168h` |
| Docker build cache | older than 7 days | `docker builder prune -af --filter until=168h` |
| Scratch folders `/tmp/<job>/` | the job ended | `rm -rf` the folder |
| Free disk | below 300 GB | all of the above now, plus `npm cache clean --force` and `pip cache purge`; then tell Sebastian |

Before `docker image prune`, check that no script of this project needs an image only when run. `bases/local/shell` rebuilds `factory-local-tools:1` by itself.

## Never delete

- Sebastian's files and any git repository's work.
- The local factory: the container `factory-local` and `~/factory-local/` (its machine disks and Talos secrets). Past 150 GB, report it and delete nothing.
- Running containers and their volumes (`pg-modules-*`, `factory-local`).
- The Go module cache `~/go/pkg/mod` and `~/.claude/projects`.

## Report

One line: free disk before and after, and what was deleted with its size.
