# Project checks: a concept

Written 2026-12-02. Status: concept. Nothing here is built. This file says how a project on the factory gets static analysis, linters and a deploy chain, without the factory knowing any language or any linter. It lists what the three repositories of the factory itself lack today, what a trial of each tool found, and the order to build in.

## 1. The answer in short

The factory holds a contract, and the project holds the tools. The contract already exists and has three parts. The gaps are in the projects' own files, not in the factory.

| Part of the contract | File in the project's repository | What the factory knows |
|---|---|---|
| The checks | `check` | It runs as `bash check`, and exit code 0 means passed. |
| The tools | `factory/images.yaml` | The factory builds the sandbox image from it. |
| The chain | `.forgejo/workflows/pr.yml`, `ci.yml` and `deploy/` | The pull request's check names, and that `main` rolls what `deploy/` holds. |

A template under `factory/templates/<name>/` in the infra repository fills these files when a project is registered. A template is one stack: one set of languages and one deploy chain. Today one template exists, `ts-go`.

So the proposal has two halves:

1. Keep the factory as it is: no linter name, no rule set and no language test enters `factoryd`, the gateway or the worker.
2. Close the gaps inside `check`, in the three repositories and in the template, with one tool per kind of defect.

## 2. What exists today

```mermaid
flowchart LR
    agent["The agent in its sandbox"] -->|"the check tool runs bash check"| check["check, the project's file"]
    pr["CI on the pull request"] -->|"bash check changed"| check
    main["CI on main"] -->|"bash check"| check
    images["factory/images.yaml"] -->|"the tools check calls"| agent
    main -->|"image, then roll"| deploy["deploy/staging, deploy/prod"]
```

- `bash check` is the one list of a project's checks. The agent's `check` tool runs it, and CI runs it on the pull request and on `main`. An agent that fails a check reads the output and corrects its work in the same session.
- `bash check changed` tests only what the change reaches. `bash check test <suite>` runs one suite and writes a JUnit report. The code repository also has `bash check static`, which stops before the tests. The template does not have it.
- The template's CI builds an image only if the repository has a `Dockerfile`, and rolls to prod only if `deploy/prod/kustomization.yaml` exists. So a project with no deploy chain is already possible: it leaves these files out.

What the checks hold today:

| Repository | Static checks in `check` |
|---|---|
| Code | `go vet`, `gofmt`, `gosec`, `govulncheck` |
| Template `ts-go` | `tsc --noEmit`, `go vet`, `gofmt`, `gosec` |
| Infra | No `check` file. CI runs `factoryd config check`, `factoryd follow check` and the budget check. |

## 3. The gaps, as a trial measured them

I ran each candidate tool on `main` of 2026-12-02. The numbers are findings with the tool's default rules.

| Gap | Tool | Trial result |
|---|---|---|
| Go defects that `go vet` does not find | `staticcheck` | 44 findings: 26 of unused code, 10 of a value that is set and never read, 2 of a deprecated call, 6 of style. 37 of the 44 are in test files. |
| JavaScript of the console and the plugins | Biome | 33 files in 124 ms. 12 uses of `==`, 11 redeclared names, 29 unused variables, 1 global `eval`, 17 accessibility errors. Also 906 findings of pure style (arrow functions, template strings). |
| OpenTofu format | `tofu fmt -check` | No finding. |
| OpenTofu validity | `tofu validate` | Not run: it needs the providers. |
| Kubernetes manifests (55 files) | `kubeconform` | Not run: not installed here. |
| Shell scripts (9 in code, 25 in infra) | `shellcheck` | Not run: not installed here. |
| A secret in a commit | `gitleaks` | Not run: not installed here. |

One of the two deprecated calls shows what the tool is for: `Parser.SetTimeoutMicros` in the code map leaves the tree-sitter library in its next release. `go vet` and the tests are silent about it.

## 4. The rules for a tool

A tool joins a project's `check` only if it passes all five rules. They keep the chain short.

1. **It finds a kind of defect that nothing else finds.** The compiler, the tests and the tools already in `check` do not find it. A second tool for the same kind is refused.
2. **It runs in the sandbox.** `factory/images.yaml` holds it, pinned by version and checksum, as it holds Go and Node today. A check that only CI can run sends the agent's work back after the session ended, and the agent cannot correct itself.
3. **It starts at zero findings.** The card that adds the tool also repairs every finding. No baseline file lists old findings to ignore.
4. **Rules about taste are off.** A rule stays on only if a finding is a defect or a risk. Biome's 906 style findings are the example: the groups `style` and `complexity` are off.
5. **Each finding names the file, the line and the rule.** The agent reads the output of `check` and needs these three to act.

One more rule holds for the static part of `check` as a whole: it runs every tool and then fails, so the agent sees all findings in one run and not one tool per run.

## 5. The tools per stack

**Go: add `staticcheck`.** It is the one missing analyser. `golangci-lint` is refused by rule 1: it is a runner for about a hundred linters with its own configuration file. Its default set is `govet`, `staticcheck`, `unused`, `ineffassign` and `errcheck`. `check` has the first, `staticcheck` holds the next three, and `gosec` reports an unhandled error.

**JavaScript without a build step (the console, the opencode plugins): add Biome.** It is one static binary under the MIT licence, so it adds no npm tree to a Go repository. ESLint is refused for this stack because it brings Node packages into the sandbox image for one job. The groups `correctness`, `suspicious`, `security` and `a11y` are on.

**TypeScript with a build step (the template's `web/`): keep `tsc --noEmit`, add Biome with the same groups.** The type checker finds type errors. It does not find `==`, an unused variable or a missing accessibility attribute.

**OpenTofu: `tofu fmt -check` and `tofu validate`.**

**Kubernetes manifests: `kustomize build` of each directory Flux applies, piped into `kubeconform`.** It finds a manifest that the API server would refuse, before Flux tries it. It needs the schemas of the custom resources in the repository or in the image, because the sandbox has no open network.

**Shell: `shellcheck`.** The roll script, the check script and the CI helpers are shell, and no test covers most of them.

**Every repository: `gitleaks` on the commits of the change.** Both repositories are mirrored to a public host. Agents hold no credentials, so the risk is a human's commit.

Not proposed, with the reason:

| Tool or check | Reason |
|---|---|
| A misconfiguration scanner for manifests (Trivy, Checkov) | Open, not refused. The cluster has no admission policy engine, so such a scanner would be the only check of a manifest's security settings. Decide after `kubeconform` runs, on a trial of its findings. |
| A workflow linter (`actionlint`) | Agents cannot edit `.forgejo/`. A human edits it a few times a month. |
| A container image scanner | Images are built from pinned upstream inputs, and the upstream routine follows their releases. |
| Coverage thresholds, complexity limits | A number to satisfy, not a defect. The blind proofs judge whether the tests cover the criteria. |

## 6. How another language or another deploy chain joins

A new stack is a new template directory. Nothing in the factory's code changes.

| The project differs in | What changes |
|---|---|
| Language (Python, Rust) | A new template with its own `check`, its own `factory/images.yaml` and its own starter code. |
| Deploy chain (a library with no deploy, a static site, a job) | The template's `ci.yml` and `deploy/`. A library has no `Dockerfile` and no `deploy/`. |
| Rule set of one project | The tool's own configuration file in that project's repository (`staticcheck.conf`, `biome.json`). |
| One more tool for one project | One line in that project's `check` and one entry in its `factory/images.yaml`. |

No key in the project's policy file names a linter. The reason is the design principle for every AI step: a check is carried by a file the agent can run and read, in the repository it works in.

Two properties of this model are costs, and both are accepted:

- **A template is copied once.** A project owns its files after registration. A better `check` in the template does not reach the projects that exist. The template routine already opens a pull request per project when the template moves, and that is the path for such a change.
- **`check` is a shell script.** It has no plug-in format and no list of stages in YAML. A script of 60 lines is the smallest thing that the agent, CI and a human run the same way.

## 7. What to standardise in `check`

Three modes are the contract every template follows. The first is new in the template.

| Call | What it runs | Who calls it |
|---|---|---|
| `bash check static` | Format, analysers, linters, secrets. No test. | The agent, early and often. CI as its own job. |
| `bash check changed` | `static`, then the tests the change reaches. | The agent before it ends. CI on the pull request. |
| `bash check` | `static`, then every test, with the race detector where the language has one. | CI on `main` and nightly. |

The code repository's `pr.yml` lists `go vet`, `gofmt` and `gosec` as steps of its own, next to `check`. They become one call of `bash check static`, so the list of tools exists once.

## 8. Order of the build

Each step is one card of the factory and can run on the factory itself.

1. **Code repository: `staticcheck`.** Repair the 44 findings, add the tool to `check static` and to both images.
2. **Code repository: Biome.** Repair the errors of the four groups, add the tool.
3. **Code repository: `pr.yml` calls `bash check static`.**
4. **Infra repository: a `check` file.** `tofu fmt`, `tofu validate`, `kustomize build` with `kubeconform`, and the three factory checks that CI runs today. CI calls `bash check`.
5. **Both repositories: `shellcheck`, then `gitleaks`.**
6. **Template `ts-go`: the `static` mode, `staticcheck` and Biome.** The template routine carries it to the projects.

## 9. Not verified

- The run time of `staticcheck` on the CI runner. Here it took about four minutes with a cold build cache.
- The findings of `tofu validate`, `kubeconform`, `shellcheck` and `gitleaks`.
- Whether `kubeconform` has schemas for every custom resource in `k8s/` without the network.
- Whether Biome reads the console's files as they are served, or needs a configuration for the globals they share.
