# Plan, 2026-12-16: every dependency of the factory is updated regularly

**Your question was:** why did the weekly update not bring a newer gVisor, and how do all dependencies of the factory, the infrastructure included, get updated regularly without ending in a combination that does not work.

**The short answers:**

1. No update could have brought a newer gVisor. The fixed version does not exist yet in any stable release of Talos, the operating system of the nodes. Section 1 has the details.
2. Looking into it showed four real gaps in how the factory updates itself. The largest: one unanswered question to you stops all updates of the cluster, and that is the state right now. Section 3 lists them.
3. This plan closes the gaps in four steps. It keeps your decision of 2026-11-25 that the node layer is updated by a human. It makes that update one command, on a dated reminder that cannot be missed.
4. One thing this plan does not give: a proof, before production, that a new combination of versions works. Only a second cluster to try updates on can give that. Section 6 says what it would cost and why I would decide it later.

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

**What waits for you:** the card "The follow move of part k8s-infra failed. Try it again?". While it waits, the cluster update does nothing. I checked the new chart: it is applied and healthy, all its pods run, and no alert came from it. So the right answer is **End the card**. The undo pull request, #459 in the infra repository, should then be closed without merging. "Try it again" would do nothing useful, because the chart is already at the new version.

## 5. The plan

### Step 1: a waiting card holds only its own part

The cluster update goes on to the next part while a card waits. A part with an open card is skipped until the card is answered. If a later part needs an earlier one, for example Postgres needs its operator first, it waits for that one part and no other.

This is a change to one file of the factory's code, with tests.

### Step 2: the dependencies that are on no schedule get on one

- The weekly update also updates the Go libraries. They move in families that must stay together, for example the twelve OpenTelemetry libraries as one. The test suite on the pull request is the check, and a family that fails is dropped and reported, as images are today. A new major version of a library is not taken automatically, because it changes the code that uses it. The report names it.
- The fake provider's image file joins the weekly update.
- OpenTofu, its plugin, the local base's images and the tools on your machine get lines on the lists. The weekly update then reports when they are behind. They are still updated by a human, because they run outside the cluster.
- The models: the measuring script becomes a scheduled job that runs once a month and files a card when a newer model does better on the measure. A human picks.

### Step 3: the node layer gets a dated card and one command

Your decision stays: a human updates the node layer. What changes is that it cannot be forgotten and cannot be done wrong.

- When a list line of the node layer is behind, the factory files a card. The card names the part, the running version, the newest version in the same minor line, and how many days it has been behind. It stays on the board until the update is done.
- The factory copies the new installer into the store, so the update needs no internet.
- The card carries one command. It is a script in the infra repository that takes the version and the installer image from the lists, so the image is always the one with gVisor. It updates one node, waits until the whole factory is healthy again, and then starts a test pod under gVisor on that node. The pod runs the sandbox's escape tests, with the symlink test of 2026-12-15 as the first. Only then does the script go on to the next node.
- You run the command on your machine, with your own key. No key for the nodes enters the cluster.
- The same change updates what a rebuild reads: the node image, the version in the rebuild instructions, the local base's image. Otherwise a rebuild would bring the old version back.
- A new minor version, for example Talos 1.15, is never proposed by itself. The card says that one exists. You decide when.

Before this step, one trial on one node of the local base must explain the result of 2026-09-26. If an upgrade through the installer really loses the extension, the script must rebuild the node from a new image, which takes longer and needs a different procedure.

### Step 4: a check before the merge

The pull request of a cluster update gets one check before anyone merges it. A throwaway Kubernetes API server is started, the same construction that now runs the access-rights tests on every run. The chart is rendered to plain Kubernetes objects and applied to that server. This catches objects that Kubernetes refuses and rules that the factory's own admission policies refuse.

It does not catch a fault in how the new version behaves. It would have caught neither of the two faults in gap 4.

## 6. What this plan does not give, and the decision behind it

You asked for "no combined incompatible state". After steps 1 to 4, the truth is this:

| | Before production | In production |
|---|---|---|
| The factory's own programs and their libraries | the full test suite, on the exact combination | the roll's health check, with an automatic undo |
| A cluster part | step 4: the objects are valid | the ten-minute watch, with an automatic undo where one exists |
| The node layer | nothing | the script's checks after each node |

So a cluster part and the node layer are still tried in production first. Updating one part at a time means that a fault has one cause. It does not mean the new combination ran before.

Some updates also have no undo. An update that changes a database's stored format, as Forgejo, Temporal and LiteLLM sometimes do, cannot be taken back by putting the old version in. For those, the only way back is the backup.

**The only thing that closes this** is a second cluster: built from the same instructions, restored from the backup, updated first, checked, then thrown away. Since 2026-12-15 the rebuild is proven by hand. I would not build this now, for three reasons:

- The rebuild by hand took most of a day and found six gaps. It must become a program first.
- A cluster restored from the production backup holds production's identities: the mirror to GitHub, the DNS records, the model provider keys. It needs its own design so that it cannot act as production.
- Your machine has 93 GB of memory and the factory uses 48. A second cluster does not fit beside it. It would run on Hetzner, at a few euros per trial.

**My recommendation:** do steps 1 to 4, run two node-layer updates with the script, and then decide on the second cluster with that experience.

## 7. The decision I need

**Approve steps 1 to 4, or change them.** Two points inside them are yours to change:

- **Step 2, Go libraries:** I propose that the factory merges library updates by itself when the test suite passes, as it does for images today. The other way is a card per family.
- **Step 3, the node layer:** I propose that you run the command. The other way is that the factory runs it. That needs a key for the nodes inside the cluster, and such a key can read the cluster's root certificates. It also cannot work today for a second reason: the secrets store needs a human to unlock it after every node restart.

## 8. What is not known

- **Whether an upgrade through the installer keeps gVisor.** Talos' documentation says yes. The trial of 2026-09-26 says no. Step 3 starts with a new trial.
- **What Talos 1.15 changes besides gVisor.** It is a release candidate. I did not read its notes.
- **How many library updates fail the test suite at the first try.** The first run of step 2 shows it.
