# Plan, 2026-12-16: every dependency of the factory is updated regularly

**Your question was:** why did the weekly update not bring a newer gVisor, and how do all dependencies of the factory, the infrastructure included, get updated regularly without ending in a combination that does not work.

**The short answers:**

1. No update could have brought a newer gVisor. The fixed version does not exist yet in any stable release of Talos, the operating system of the nodes. Section 1 has the details.
2. Looking into it showed four real gaps in how the factory updates itself. The largest: one unanswered question to you stops all updates of the cluster, and that is the state right now. Section 3 lists them.
3. Steps 1 and 2 are built and running. Step 3 follows your idea of 2026-12-16: a tiny one-node trial cluster beside the live factory tries the update first, and then the same program updates the live factory. Step 4 rested on a construction you had me delete, and I recommend dropping it. Section 5 has all four.
4. You hear about the node layer at most once every two months, on one card. Section 5, step 3, says what the card holds.

**What I ask you to approve:** steps 1 to 4 of section 5.

## Words used here

- **Dependency:** software the factory uses and did not write: container images, Helm charts, Go libraries, command-line tools, the operating system of the nodes.
- **The lists:** two files in the code repository, `upstream-images.txt` and `upstream-files.txt`. Each line names one dependency with its version and its checksum.
- **The store:** the factory's own copy of every dependency on the lists. Builds and the cluster read the store, not the internet.
- **Update:** to change a dependency to a newer version.
- **Undo:** to change it back.
- **Cluster part:** one piece of the running cluster that is updated as a unit, for example "forgejo" (its chart and its image) or "talos".
- **Card:** a question the factory puts to you on the project screen, with buttons.
- **Hold:** a word on a list line that says "never update this line".
- **The node layer:** Talos, Kubernetes, the network plugin Cilium, and Flux, the tool that applies the infra repository to the cluster.

## 1. Why gVisor was not newer

gVisor is the sandbox that agents and CI jobs run in. On the nodes it is not installed by itself. It comes as an extension of Talos, and each Talos release carries one fixed gVisor version.

I asked Talos' own image service on 2026-12-16 which gVisor each release carries:

| Talos release | Kind | gVisor it carries |
|---|---|---|
| 1.14.1, which the nodes run | stable | 20260831.0 |
| 1.14.8, the newest 1.14 | stable | 20260831.0 |
| 1.15.0-rc.0 | release candidate | 20261207.1 |

The symlink fault of 2026-12-15 shows under 20260831.0 and not under 20261207.1. So the fix comes with Talos 1.15, which is not released as stable. Updating to the newest stable Talos would have changed nothing.

The fault itself is closed in the factory's code since 2026-12-15, by a check that holds on every kernel. The factory does not depend on the newer gVisor.

## 2. How updates work today

Two scheduled jobs do the work.

**The weekly update, Sunday 06:00.** It looks up the newest version of every line on the lists and copies new versions into the store. It opens one pull request in the code repository that changes the lists and the files that depend on them. The full test suite runs on that pull request. If it fails, the job tries each dependency alone and drops the ones that fail. This covers what the factory's own programs are built from.

**The cluster update, Tuesday 05:00.** It takes one cluster part whose version in the infra repository is behind the lists and opens a pull request that updates it. What happens next depends on the part's lane:

| Lane | Who merges | Parts |
|---|---|---|
| alone | the factory | 7 parts, for example LiteLLM and the Go module cache |
| human | you, on a card with Merge and Reject | 8 parts, for example Forgejo, Postgres and Temporal |
| hand | nobody: the job opens no pull request | 6 parts: Talos, Kubernetes, Cilium, Flux, the CI runner, the Gateway API definitions |

After a merge the factory watches the cluster for ten minutes. It checks that Forgejo, Postgres, Temporal and the secrets store answer, and it makes one model call. If a check fails, the factory undoes the merge and files a card.

## 3. The gaps

### Gap 1: one unanswered card stops every cluster update

The cluster update handles one part at a time, and it starts no new update while one is open. An update in the human lane waits for your answer for up to 14 days.

So one card that you do not answer stops all 15 parts that the job could update. This happened from 2026-11-26 to 2026-12-08: the SigNoz update waited on a card for twelve days, and nothing else moved. Several images are behind for that reason today. LiteLLM runs 1.108.17, and the list has 1.108.27.

It is also the state right now. Section 4 has that case.

### Gap 2: the node layer has a reminder nobody reads

You decided on 2026-11-25 that Talos, Kubernetes, Cilium and Flux are updated by a human. The reasons are written down, and they still hold: if one of these breaks, the factory's own way to undo a change is broken with it.

The design gave you a reminder: a line in the text of the weekly update's pull request that says "held at X, newest Y". The factory merges that pull request by itself. So nobody reads the line. Talos is at 1.14.1 while 1.14.8 exists, and there is no date by which anyone would notice.

There is also a trap in doing it by hand. The Talos upgrade command, run without naming the installer image, takes a default image that has no gVisor. The nodes would come back without the sandbox. And a trial on 2026-09-26, recorded in the build notes, ended with an upgraded node that had lost its extensions and its identity. Nobody found out why. So a hand update of Talos is today a risky act with no written procedure.

### Gap 3: some dependencies are on no schedule at all

| Dependency | Why nothing updates it |
|---|---|
| The Go libraries of the factory's own code, 34 of them | The weekly update changes the Go compiler version and not the libraries. The Temporal library last moved on 2026-10-23. |
| The image of the fake model provider used in tests | Its file is missing from the weekly update's list of files. It is already one version behind. |
| OpenTofu and its Hetzner plugin | They are on no list. |
| The images of the local base, and the tools on your machine (`talosctl`, `flux`, `cilium`) | They are on no list. |
| The models behind `small`, `big`, `premium`, `vision` | They are chosen by hand with a measuring script. No job runs it. |

### Gap 4: "works together" is checked only after the fact, and only for ten minutes

Nothing checks an update of a cluster part before it is merged. The infra repository runs no check on a pull request. The proof is the ten-minute watch in production.

Two faults got through it. An update of LiteLLM made every model call fail for eleven hours. An update of the storage plugin blocked CI for ten hours. Both broke a path that nobody used during the ten minutes.

The lists also have no way to say "A needs B". A group on the lists means only "these lines have the same version number and move together". Postgres and its operator have different version numbers, so no group can hold them, and nothing stops a new Postgres from arriving before the operator that supports it.

## 4. What happened on 2026-12-15, and what waits for you now

On Tuesday 2026-12-15 at 05:00 the cluster update merged a new version of the telemetry collector's chart. It then judged the update as failed. The cause was not the chart. Two outside services, the object store and the Hetzner API, did not answer for a minute, because my test runs had overloaded your machine at that hour.

The factory then tried to undo the update, for the first time ever in production. It could not, because of two faults in its own code:

- **The undo asks for an approval that nobody needs.** The undo is a pull request. The code that merges it first asks for an approval by the factory's reviewing identity. The code repository's main branch needs that approval. The infra repository's main branch does not, and the factory has no reviewing identity there. So the factory refused its own undo. No update of the infra repository could ever have been undone.
- **A check marks every infra pull request as failed.** A job that copies new build inputs into the store looks at every open pull request. In the infra repository it looks for files that only the code repository has, finds none, and sets a failed status. A merge that reads that status is refused.

A third fault is in the judgement. The ten-minute watch blames the update for whatever is wrong at that moment. It does not look at whether the same check already failed before the update.

All three are being fixed now, each with a test. They are faults, so they do not wait for this plan.

**The card is answered.** I ended it on 2026-12-16 and closed the undo pull request #459 in the infra repository without a merge. The new chart is installed and healthy. The three faults are fixed and deployed.

## 5. The plan

### Step 1: a waiting card holds only its own part. Built and running.

The cluster update goes on to the next part while a card waits. A part with an open card is skipped until the card is answered. If a later part needs an earlier one, it waits for that one part and no other.

### Step 2: the dependencies that are on no schedule get on one. Built and running.

- The weekly update also updates the Go libraries. They move in families that must stay together, for example the OpenTelemetry libraries as one. The test suite on the pull request is the check. A family that fails is dropped and reported, as images are today. A new major version of a library is not taken automatically, because it changes the code that uses it. The report names it.
- The fake provider's image file joins the weekly update.
- OpenTofu, its plugin, the local base's images and the tools on your machine get lines on the lists. The weekly update then reports when they are behind. Step 3 updates them.
- The models move to step 3. The measure needs Docker and costs model money, so it fits the update round of a local agent better than a job in the cluster.

### Step 3: a tiny trial cluster tries the update first, then the same program updates the factory

This is your idea of 2026-12-16. Stages 1 and 2 are built and ran on 2026-12-16. The live factory was only read.

**The program.** `bases/local/base` of the infra repository builds, checks, upgrades and removes an instance. The instance `trial` is one node with 12 GB beside the live factory. Its ports are open on this machine only.

**Stage 1: the node layer alone. Passed.** The program built a one-node cluster from nothing in 4 minutes, at the versions the factory runs today. It upgraded the node in place in 5 minutes:

| Part | Before | After |
|---|---|---|
| Talos | v1.14.1 | v1.14.8 |
| Kubernetes | v1.37.0 | v1.37.4 |
| Cilium | 1.20.0 | 1.20.5 |

The gVisor sandbox stayed, and a pod ran under it after each step. This answers the open question of 2026-09-26.

**Stage 2: the factory's parts on the trial node. Passed.** The trial got Postgres, Forgejo, OpenBao, Temporal, the model gateway, the fake model provider and the engine, each as one small copy with empty data. One card ran from issue to merge with no human, in 2 minutes. Then the node was upgraded with the factory on it, and a second card ran from issue to merge.

| Measure | Value |
|---|---|
| Memory in use, all parts idle | 4.9 GB |
| Memory in use, peak of a card after the upgrade | 6.4 GB |
| Upgrade with the factory on the node | 4 min 52 s |

The trial holds no real key. Every provider key is a dummy, and the program refuses to go on when it finds another value. The trial has its own storage server and its own certificates. Its copy of the image store is read from the live store, and nothing is written back.

Two facts the trial showed for the live update:

- **OpenBao, the secret store, is sealed after every restart of its node.** The upgrade must unseal it. The trial's upgrade does that now.
- **A lone node cannot move its pods elsewhere.** The trial's upgrade therefore removes them without waiting. The live factory has three nodes and waits for each pod to move.

**What the trial does not prove.** Three nodes working together, the real data, the backups, the telemetry store, real models and real storage. One run of the exact final program from start to end is also missing: the machine had too little free memory for it at the end. The last full run used the program before three small changes, and each of the three was tried alone.

**The update of the live factory. Built, proven on trials, not yet run on the live factory.** One command, `bases/local/base local round TALOS K8S`, does the whole update. It stops the factory, copies the disk files of its machines, starts it, upgrades node by node, and checks. If a step fails, it puts the copies back and says in one line which step failed. The copy also covers an update that changes a database's stored format.

Proven on the one-node trial: a card merged, the save, the upgrade, a card merged, the restore to the old versions, a card merged again. A round that I made fail on purpose restored the trial by itself. Proven on a trial with three small nodes: the order of the nodes, the wait for a pod that may not be stopped yet, and three database members of the cluster after each node.

The trials found two faults that would have hit the live factory, and both are fixed: the upgrade would have waited without end on the secret store, and the first node would not have come back into service.

Expected time on the live factory: 40 to 60 minutes, of which 10 to 20 are a full stop.

**Who runs it.** A local agent on your machine, with the skill `update-round` of this project. You run no commands. A new command, `upstream-bump -held apply`, writes the new versions and their checksums into the lists, so the agent types none of them.

**How you hear about it. Built and running.** The weekly update files one card when a part it never moves is behind, at most one every 60 days. The card lists each part with the version it holds and the newest. I did not build the exception for a critical security fault: the factory has no source that rates faults, and a rule on a number nobody measures is worse than none.

**The models in the same round.** The skill's step 9 runs the existing measure, `scripts/model-tiers/measure.py` of the infra repository. It costs model money, so the agent names the number of calls and waits for your yes. You decide on a change to the model map.

**What is not proven until the first round on the live factory:**

- The database moves its primary away from a node that restarts. The trials have no such database.
- The factory stops cleanly within 300 seconds under load.
- A restore brings back the disks. It does not take back what the factory sent out before: backups in the bucket, mirrored commits, comments on GitHub. So the round runs while no card runs and outside 02:00 to 03:00 UTC.

### Step 4: a check before the merge. Dropped.

You approved it. It was built on a throwaway Kubernetes API server, the same one that ran the access-rights tests. You had me delete that server on 2026-12-16, and I agree with the reason.

Without it, the step has little left. Its job was to catch objects that Kubernetes refuses. Flux catches the same fault a few minutes later, when it applies the update, and the factory then undoes the update. That undo works since 2026-12-16. The plan already said that step 4 would have caught neither of the two faults of gap 4.

For the node layer, step 3 is the real check before production.

## 6. What stays open after these steps

| | Before production | In production |
|---|---|---|
| The factory's own programs and their libraries | the full test suite, on the exact combination | the health check of the deploy, with an automatic undo |
| A cluster part, updated on Tuesday | nothing | the ten-minute watch, with an automatic undo |
| The node layer | the trial: the upgrade runs on a one-node copy first | the disk copies are the way back |

A cluster part that the Tuesday update moves is still tried in production first. One part moves at a time, so a fault has one cause. A part whose update changes a database's stored format cannot be undone by the Tuesday update. Such parts are Forgejo, Temporal and LiteLLM. I propose that the Tuesday update leaves a new minor version of these three to the update round of step 3, where stage 2 tries them first.

The trial has one node and empty data. A fault that shows only with three nodes or with the real data is not found by it. The disk copies are the answer to that.

## 7. Your decisions of 2026-12-17, and what came of them

1. **Step 4 is dropped.** It rested on the throwaway API server that you had me delete.
2. **Forgejo, Temporal and LiteLLM get a new minor version only in the update round. Built and running.** Their lines in the lists carry a new rule word, `round`. The weekly update keeps such a line inside its minor version. The update round's command may move it to a newer minor of the same major, and the 60-day card names it when it is behind. One gap is left: the trial cannot try such a move yet, so the skill moves these parts behind a saved copy of the live disks.
3. **The first update round on the live factory ran on 2026-12-17 and passed.** Talos went from v1.14.1 to v1.14.8, Kubernetes from v1.37.0 to v1.37.4 and Cilium from v1.20.0 to v1.20.5. The round took 28 minutes, and the factory was fully stopped for 10 of them. The three points that only the live factory could prove held: the database moved its primary away from the node that restarted, the secret store was unsealed with the live key, and the stop was clean, in 38 seconds.

Not moved in that round, because each needs its own trial or a newer Talos: Flux, OpenTofu with its Hetzner plugin, helm, and Kubernetes v1.38. The models were not measured.

## 8. What is not known

- **What Talos 1.15 changes besides gVisor.** It is a release candidate. I did not read its notes.
- **How many library updates fail the test suite at the first try.** The first run of step 2 shows it.
