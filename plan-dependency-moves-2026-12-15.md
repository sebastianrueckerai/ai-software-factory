# Plan, 2026-12-16: every dependency of the factory is updated regularly

**Your question was:** why did the weekly update not bring a newer gVisor, and how do all dependencies of the factory, the infrastructure included, get updated regularly without ending in a combination that does not work.

**The short answers:**

1. No update could have brought a newer gVisor. The fixed version does not exist yet in any stable release of Talos, the operating system of the nodes. Section 1 has the details.
2. Looking into it showed four real gaps in how the factory updates itself. The largest: one unanswered question to you stops all updates of the cluster, and that is the state right now. Section 3 lists them.
3. Steps 1 and 2 are approved and being built. Step 3 is new after your answer of 2026-12-16: a local agent rebuilds the factory at the new versions beside the stopped old one, checks it, and only then switches. Step 4 rested on a construction you had me delete, and I recommend dropping it. Section 5 has all four.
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

### Step 1: a waiting card holds only its own part. Approved, being built.

The cluster update goes on to the next part while a card waits. A part with an open card is skipped until the card is answered. If a later part needs an earlier one, it waits for that one part and no other.

### Step 2: the dependencies that are on no schedule get on one. Approved, being built.

- The weekly update also updates the Go libraries. They move in families that must stay together, for example the OpenTelemetry libraries as one. The test suite on the pull request is the check. A family that fails is dropped and reported, as images are today. A new major version of a library is not taken automatically, because it changes the code that uses it. The report names it.
- The fake provider's image file joins the weekly update.
- OpenTofu, its plugin, the local base's images and the tools on your machine get lines on the lists. The weekly update then reports when they are behind. Step 3 updates them.
- The models move to step 3. The measure needs Docker and costs model money, so it fits the update round of a local agent better than a job in the cluster.

### Step 3: a local agent rebuilds the factory at the new versions, and switches only when it works

**Your idea works, in this form.** Two full clusters do not fit on your machine at once: it has 93 GB of memory and the factory uses 48. So the old cluster is stopped, not scaled down. Its disks stay as they are. That gives the same safety as running both: the old cluster can start again in minutes, unchanged.

**One update round:**

1. The agent runs `scripts/factory-off local`. This exists today. It takes the backups and stops the old cluster. The disks stay.
2. The agent builds a second cluster from nothing at the new versions: node system, Kubernetes, network, Flux, and every part. It restores the data from the backups of step 1.
3. The agent checks the new cluster: every part reports ready, a test pod under gVisor passes the sandbox's escape tests, and one small card runs from issue to merge against the fake model provider.
4. If the checks pass, the new cluster is the factory. The old disks are deleted after seven days.
5. If a check fails, the agent deletes the new cluster and starts the old one with `scripts/factory-on local`. Nothing was changed on it. The agent writes what failed.

**What this gives that an update in place does not:**

- The new combination of versions runs before the factory depends on it. That is your "no combined incompatible state", proven and not assumed.
- Every update has a way back, also one that changes a database's stored format. The old cluster still holds the old data.
- Each round proves that the factory can be rebuilt from nothing. That is a requirement of [docs/goal.md](docs/goal.md), and today only one rebuild by hand proves it.
- The node system is never upgraded in place. So the trap of 2026-09-26, where an upgraded node lost its sandbox, cannot happen.

**What it costs:**

- The factory is down for the length of the rebuild. It has no users who wait, so this is acceptable. I do not know the length yet. The rebuild by hand on 2026-12-15 took most of a day and found six gaps in the instructions.
- The rebuild must become a program first. Today it is about 1,300 lines of instructions for a human in the infra repository's README. This is the main work of step 3.
- The new cluster must write its database backups under a new name. If it wrote into the old cluster's backup folder, the way back would be damaged.

**Who runs it.** A local agent on your machine, with a skill of this project and the program above. You do not run commands. The keys for the nodes stay on your machine and never enter the cluster.

**How you hear about it.** The factory files one card when the node layer or a dependency outside the cluster is behind, and at most one every 60 days. The card lists what is behind, by how many versions, and since when. It also says when the models were last measured. You tell a local agent to do the round, or you end the card. One exception: a security fault rated critical in a part of the node layer, with a fix released, files the card at once.

**The same round works on Hetzner.** There both clusters can run at once, for a few euros a round.

**The models in the same round.** The agent runs the existing measure, `scripts/model-tiers/measure.py` of the infra repository, and proposes a change to the model map when a newer model does better. You decide on that change.

### Step 4: a check before the merge. I recommend dropping it.

You approved it. It was built on a throwaway Kubernetes API server, the same one that ran the access-rights tests. You had me delete that server on 2026-12-16, and I agree with the reason.

Without it, the step has little left. Its job was to catch objects that Kubernetes refuses. Flux catches the same fault a few minutes later, when it applies the update, and the factory then undoes the update. That undo works since 2026-12-16. The plan already said that step 4 would have caught neither of the two faults of gap 4.

For the node layer, step 3 is the real check before production.

## 6. What stays open after these steps

| | Before production | In production |
|---|---|---|
| The factory's own programs and their libraries | the full test suite, on the exact combination | the health check of the deploy, with an automatic undo |
| A cluster part, updated on Tuesday | nothing | the ten-minute watch, with an automatic undo |
| The node layer, and every part in an update round | step 3: the whole factory runs at the new versions | the old cluster stays for seven days |

A cluster part that the Tuesday update moves is still tried in production first. One part moves at a time, so a fault has one cause. A part whose update changes a database's stored format cannot be undone by the Tuesday update. Such parts are Forgejo, Temporal and LiteLLM. I propose that the Tuesday update leaves a new minor version of these three to the update round of step 3.

## 7. The decisions I need

1. **Step 3: build it?** The first part is the rebuild as a program. Its first real run stops your factory for some hours.
2. **Step 4: drop it?** I recommend yes.
3. **Forgejo, Temporal and LiteLLM:** new minor versions only in the update round of step 3? I recommend yes.

## 8. What is not known

- **How long a rebuild by program takes.** The first run shows it.
- **What Talos 1.15 changes besides gVisor.** It is a release candidate. I did not read its notes.
- **How many library updates fail the test suite at the first try.** The first run of step 2 shows it.
