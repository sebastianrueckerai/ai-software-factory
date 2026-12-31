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

## Memory and CPU

Two times a full test run beside three helpers and the local factory's machines took so much memory and CPU that the desktop froze and Sebastian had to cut the power. So every build, test run and sweep starts through `capped`, the script beside this file:

    .claude/skills/cleanup/capped go test -race ./internal/roll/

All commands started this way share one limit: 20 GB of memory and 8 of the 16 cores. Past the memory limit the kernel kills the command and the machine stays usable. The system's memory guard (systemd-oomd) watches this group too, and ends a command in it when the group stands at 30 % memory pressure. Without that, work near the limit raised the pressure of the whole login, and the guard killed the editor. A run that ends with `signal: killed` hit the limit: run fewer things at once, or a full run with `go test -p 4`. Never raise the limit and never start a heavy command without `capped`.

## The check

Measure first:

    df -h / | tail -1
    du -sh ~/.cache/* ~/.npm ~/go/pkg/mod /tmp/prune-* 2>/dev/null | sort -h | tail
    docker system df

Then act on each limit that is passed:

| What | Limit | Action |
| --- | --- | --- |
| Go build cache `~/.cache/go-build` | 50 GB | `go clean -cache` |
| Docker volumes no container uses | any | `docker volume prune -af` |
| Docker images no container uses | unused for 7 days | `docker image prune -af --filter until=168h` |
| Docker build cache | any, while no `docker build` runs | `docker builder prune -af` |
| Scratch folders `/tmp/<job>/` | the job ended | `rm -rf` the folder |
| Scratch in `~/tmp`: binaries, build folders and copies of a release that is live | any | `rm -rf` each. Keep the scripts and the briefs. |
| The local factory's saved copy `~/factory-local.saved` | older than one day, and the factory answers | `bases/local/base local forget` in the infra repository |
| staticcheck cache `~/.cache/staticcheck` | 5 GB, while no check runs | `rm -rf ~/.cache/staticcheck` |
| Tool caches: npm, pip, yarn, uv, pnpm, Playwright and Puppeteer browsers | any | `npm cache clean --force; pip cache purge; rm -rf ~/.npm/_npx ~/.cache/{yarn,uv,pnpm,ms-playwright,puppeteer}` |
| Go module cache `~/go/pkg/mod` | no build runs | `go clean -modcache` |
| The local base's disk files `~/factory-local/disks` | past 250 GB | `.claude/skills/cleanup/trim-base` (the nodes free space by themselves, and only a trim gives it back to this machine) |
| Free disk | below 300 GB | all of the above now; then tell Sebastian |

Before `docker image prune`, check that no script of this project needs an image only when run. `bases/local/shell` rebuilds `factory-local-tools:2` by itself.

## Never delete

- Sebastian's files and any git repository's work.
- The local factory: the container `factory-local` and `~/factory-local/` (its machine disks and Talos secrets). Past 350 GB after a trim, report it and delete nothing.
  Its saved copy `~/factory-local.saved` is not data. `bases/local/base local save` writes it before an update round or a risky step, as the way back. One day later a restore would throw away the work since, so the table deletes it.
- Running containers and their volumes (`pg-modules-*`, `factory-local`).
- `~/.claude/projects`.
- The caches of a running program, such as a browser or the editor.

## Report

One line: free disk before and after, and what was deleted with its size.
