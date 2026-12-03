# Code map: two read tools that show code in any language without its bodies

**Changed on 2026-12-03:** factoryd, the gateway and the worker build on the Debian `golang` image, and no build uses an alpine image.

**Status:** built on 2026-12-02 in the code repository, without the measure of section 8. Section 11 holds what the build changed, and it wins where an earlier section differs. Plan: [plans/2026-12-01-code-map.md](plans/2026-12-01-code-map.md).

**Date:** 2026-12-01. Measured against the code repository at `5ec11a11b`.

## 1. Intent

The project agent, the planner and the coder learn a codebase by reading whole files. A planner session read more than 20 whole files into the premium context and ended with no plan ([planner-read-cut-plan-2026-11-02.md](planner-read-cut-plan-2026-11-02.md)). The `digest` tool cut one cost: a small model answers one question about one file. It does not show an agent where to look.

Two questions come before any body is read:

1. What is in this file or directory, and which parts does the rest of the code use most?
2. What calls this function, and what does it call?

This spec adds one tool for each question, for every language the factory builds in. Both answer with declarations, counts and `path:first-last` line ranges. The agent then reads one body with the read tool it already has. A fourth detail level shows a body in compact form when the agent needs behaviour and not the exact text.

The spec also adds one skill, a short text of `grep` and `read` recipes for the same two questions. It costs one file. The measure in section 8 compares the tools, the skill and both on real sessions, and keeps what wins per step.

## 2. Where things stand

- **The chat** runs in factoryd and reads a ref through Forgejo. It has no checkout. `file`, `tree` and `grep` are its code reads (`internal/console/chat_reads.go`). `grep` reads the ref's tarball into memory, at most 100 MiB.
- **The planner steps and the coder** run opencode in a sandbox pod with a clone at `/workspace`. Their built-in tools are `bash`, `glob`, `grep`, `read`, and for the coder `edit`, `check` and `todowrite`.
- **Plugin tools.** The sandbox takes them. `check` is one: `opencode-plugin/plugins/check.js` defines it, `internal/prompts/tools/check.md` holds its text, and `prompts.BuiltinTools` lists it. `SessionConfig` denies every `BuiltinTools` entry a profile does not list.
- **Skills.** The `skill` tool is denied in every session (`internal/prompts/session.go:13`). [plans/2026-11-28-skills-and-context-per-agent.md](plans/2026-11-28-skills-and-context-per-agent.md) plans a `skills` list per profile with files under `internal/prompts/skills/`. That directory does not exist yet.
- **The harness in a pod.** A pod runs the task's project image. The harness reaches it through the init container's `harnessCopy` (`internal/factoryd/runner.go:3156`), which copies `agent-worker` and opencode into `/factory/bin`.
- **Builds.** factoryd, the gateway and the worker build with `CGO_ENABLED=0` on `golang:1.26.11-alpine`. The tests run with `-race`, so the test runners already hold a C compiler.
- **Languages.** The code repository is Go, with SQL and 12 JavaScript files. A new project starts from the `ts-go` template, a Go server with a TypeScript `web/`. The sandbox image holds Go, Node, gcc and Python.
- **Telemetry.** `worker.tool.calls` counts by tool and status, with no step.

## 3. Goals, non-goals, anti-goals

**Goals**

- An agent finds the place to work without a whole-file read.
- The same two tool names and the same result format for the chat, the planner and the coder, in every supported language.
- Every result line that names code carries `path:first-last`.
- Every result is bounded, and a cut result ends with the exact next call.
- Go, TypeScript, TSX, JavaScript and Python in the first build. One more language costs one grammar module, one query file, one table row and one fixture.
- The tools and the skill are measured against each other, and a step keeps only what the measure supports.

**Non-goals**

- No type checking. References are resolved by the rules of section 5.4, and a match by name alone is marked.
- No index on disk and no cache. Every call parses what it needs.
- No model in the tools.
- No change to the card map (`factoryd.RepoMap`) or to `internal/agentdoc`.

**Anti-goals**

- A result that needs a prompt rule to be read right.
- A compact form that an agent can take for the source text. `edit` needs the exact body.
- A third and a fourth tool before the telemetry shows the two are used.

## 4. Approaches

Which parser serves every language inside the factory's constraints? The official C tree-sitter, in one static binary.

| Parser | Measured on the code repository's 1,033 Go files (24 MB) | Verdict |
|---|---|---|
| Official tree-sitter (`github.com/tree-sitter/go-tree-sitter`, MIT, C through cgo) | 3.4 s on one core, 33 MB of memory, a 7 MB static binary with five grammars | Taken |
| Pure-Go tree-sitter (`github.com/odvcencio/gotreesitter`, MIT) | 32 s on one core and 1.1 GB. On 32 cores with default settings it returned empty trees with no error. It read `plan.go` (4,459 lines, valid Go) as one error and lost 165 of 224 declarations. | Too slow, and wrong on valid files |
| `go/parser` for Go and tree-sitter for the rest | Go in 0.5 s | Two parsers and two sets of rules for one result format |
| A language server per language (gopls, Serena) | Not measured | Needs a build that type-checks, and cannot read a ref for the chat. Serena is GPL-3.0 since 2026-09. |

cgo stays out of factoryd, the gateway and the worker. One binary, `codemap`, links the parser. The sandbox runs it on the work tree. factoryd runs it as a child process and sends it the ref's tarball.

How do the two questions reach the agent? As tools, with the skill as the second arm.

| Carrier | Holds | Limit |
|---|---|---|
| Two tools (`outline`, `uses`) | Parsed declarations, resolved references, counts, ranges | New names the model has not seen |
| A skill of `grep` and `read` recipes | Text only, no new tool | Matches by text. No use count, no ranking, and the chat has no `bash`. |

Published results differ. An outline tool cut tokens by 67% on Django and raised them by 39% on Gin, a Go repository ([ast-grep](https://ast-grep.github.io/blog/ast-grep-outline.html)). Sourcegraph measured a lower reward with code-intelligence tools under 400,000 lines ([post](https://sourcegraph.com/blog/why-coding-agents-fail-large-codebases)). So section 8 decides, not this table.

## 5. Design

### 5.1 `outline`

`outline(path, detail, from)`. Only `path` is required.

| `path` is | Result |
|---|---|
| A file | Every declaration of the file in file order, each with its range |
| A directory | Its subdirectories, its files, its imports, and the most used declarations of the subtree |
| `file:line` | The one declaration that holds the line |

A file:

```text
internal/console/answer.go: 350 lines, 14 declarations
  18-31  type ladder struct  used 6
  44-88  func answerWith(ctx context.Context, c *Chat, in answerIn) (answerOut, error)  used 4
  91-120  func (l *ladder) repair(raw string) (string, bool)  used 2
  ...
A body: read the file with offset at a range's first line. Callers and callees: uses "path:line".
```

A class's methods are declarations of their own, named `App.title`.

A directory:

```text
internal/console/: 41 files (41 Go), 12310 lines, 612 declarations (tests left out)
dirs: forms/ 6 files
files: access.go 9, answer.go 14, chat.go 71, chat_reads.go 38, ...
links:
  forms/ -> internal/console/
imports: internal/policy/, internal/prompts/, internal/textutil/
imported by: cmd/factoryd/
most used, 1-38 of 498:
  1  used 31  internal/console/chat.go:212-240  func (c *Chat) as(ctx context.Context, s *session, method, path string, out any) error
  2  used 24  internal/console/chat_tools.go:88-97  func str(about string) map[string]any
  ...
Next: outline path "internal/console", from 39.
A body: read the file with offset at a range's first line.
```

Three parts are the dependency map at directory level:

- `links` holds one line per direct subdirectory that imports another part of this directory: the subdirectory, `->`, and the direct subdirectories it imports. Files directly in the directory count as the directory itself. The outline of the root is therefore the map of the repository's top level, and the outline of a subdirectory is the map one level down.
- `imports` names the directories outside the subtree that its files import.
- `imported by` names the directories outside the subtree that import it.

`links` holds at most 20 lines, the subdirectories with the most links first, and then `  and N more: outline a subdirectory.` A part with nothing to show is left out.

Lines carry no column padding. The last line is the caller's footer, and it names the caller's own read tool.

### 5.2 Detail levels

Which level costs what? Measured on the code repository's Go files without tests, as a share of the source bytes.

| `detail` | Shows | Share of source |
|---|---|---|
| `names` | Kind and name | under 20.8% |
| `signatures` (default) | The declaration up to its body | 20.8% |
| `docs` | `signatures` and the first line of the doc comment | 28.6% |
| `code` | The bodies in compact form | about 70% |

`code` is for behaviour. It keeps every statement and removes only what carries no behaviour:

- Comments and blank lines are out.
- Each line keeps its indentation and starts with its line number in the file.
- A guard is folded onto one line: an `if` with no `else` whose block is one `return`, `continue`, `break`, `throw` or `raise`, when the joined line holds at most 120 bytes. The line starts with the range it replaces.

```text
a/a.go:16-22  func (s *Store) Add(v string) error  used 1
16	func (s *Store) Add(v string) error {
17-19		if len(s.items) >= Max { return b.Full(v) }
20		s.items = append(s.items, v)
21		return s.check()
22	}
Compact form: comments and blank lines are out, and a guard is on one line. Read the range before an edit.
```

The code repository's Go bodies hold `if err != nil {` 3,531 times, so the fold turns about 7,000 lines into none.

`code` on a file pages at declaration borders. A single declaration over the limit is cut at a line, and the result ends with the `read` call for the rest.

### 5.3 `uses`

`uses(symbol, depth, from)`. Only `symbol` is required. A symbol is `path:line`, as every outline line gives it, or a name: `answerWith`, `Chat.turn`, `console.answerWith`.

```text
func answerWith(ctx context.Context, c *Chat, in answerIn) (answerOut, error)
internal/console/answer.go:44-88
used by 4, and 2 tests:
  1  internal/console/chat.go:1340-1420  func (c *Chat) turn  at 1392
  2  internal/console/chat_sessions.go:280-330  func (c *Chat) replay  at 301
  ...
uses 7:
  7  internal/console/answer.go:91-120  func (l *ladder) repair  at 61
  8 ~  internal/gateway/client.go:40-77  func (f *Factory) Call  at 70
  ...
~ marks a match by name only.
A body: read the file with offset at a range's first line.
```

`depth` is 1 by default and at most 3. With a depth over 1 both lists are trees, and a child sits two spaces under its parent:

```text
uses 4, depth 2:
  1  a/a.go:27-27  func New  at 11
    2  a/a.go:8-8  type Store  at 27
  3 ~  a/a.go:16-22  func (s *Store) Add  at 12
```

Three rules keep a tree small and right:

- The header counts the direct lines.
- A `~` line is shown and not expanded. A wrong match by name would bring a whole wrong subtree.
- A declaration appears once in a tree, at its first place.
- A tree that does not fit the limit drops its deepest level whole, and the header says so: `depth 3 did not fit, shown to depth 2`. `from` pages depth 1 only.

A name with several matches is refused with each match as `path:line` and the line `send one of these as symbol.`

### 5.4 Languages, declarations and references

One table row describes a language. The first build holds five rows: Go, TypeScript, TSX, JavaScript and Python.

| Field of a row | Example for Go | Example for Python |
|---|---|---|
| File endings | `.go` | `.py` |
| Grammar | `tree-sitter-go` | `tree-sitter-python` |
| Query file | `queries/go.scm` | `queries/python.scm` |
| Test file | `_test.go` ending | `test_` start or `_test.py` ending |
| Doc comment | Comment lines above | First string of the body |
| Own-type names | The receiver's name | `self`, `cls` |
| Directory is one scope | Yes | No |

A query file starts from the grammar's own `tags.scm` and uses these captures: `@def.func`, `@def.method`, `@def.type`, `@def.const`, `@def.var` on the whole declaration, `@name`, `@body`, `@ref.call`, `@ref.type`, `@qualifier`, `@import`, `@comment`, `@guard`.

**Declaration text.** The source from the declaration's first byte to the first byte of its `@body`, with each run of white space as one space. A declaration with no body shows whole. A text over 200 bytes is cut to 197 bytes and `...`. A group with several names shows as `const (Max, min)`.

**References** are calls and type names. A reference inside a declaration points to the first rule that gives a target:

1. Its qualifier is an own-type name of the row (`s.check()`, `this.clean()`, `self.run()`): the member of the enclosing type with that name.
2. Its qualifier is an import of the file (`b.Full`), or its name is imported by name (`import { fmtName } from "./util"`): the declaration with that name in the imported directory or file.
3. It has no qualifier: the declaration with that name in the same file, then in the same directory when the row says a directory is one scope.
4. Exactly one declaration in the tree has that name: that declaration, marked `~`.

Everything else has no target: a builtin, an import from outside the tree, a name that several declarations share.

**Use count.** The number of distinct other declarations outside test files that refer to a declaration. A method's own type is not a reference to that type. Functions, methods and types carry a count. Constants and variables do not, because a plain name cannot be told from a local one without type checking.

**Files.** Directories named `vendor`, `node_modules` or `testdata`, and every directory whose name starts with a dot, are skipped. The code repository's `.worktrees/` alone holds 4,836 Go files. A file over 1 MiB is skipped. Tree-sitter reads a file with syntax errors, so a half-made edit keeps its other declarations, and the file's header says `syntax errors at line N`.

### 5.5 Paging

- A result holds at most 6,000 bytes before the caller's footer. A line that does not fit whole is left for the next page.
- Lists are ranked or in file order, so page 1 is the most useful page.
- The header of a list gives the items shown and the total (`1-38 of 498`). A cut result ends with the exact next call.

### 5.6 Refusals

Every refusal names the state and the fitting action.

- `no internal/console/anwser.go in the tree. Near: internal/console/answer.go.`
- `outline reads Go, TypeScript, JavaScript and Python. db/schema.sql has 412 lines: read it with offset and limit, or grep it.` The chat's text names `file` with `from` and `to`.
- `2 declarations named New:` with each as `path:line`, then `send one of these as symbol.`
- `no declaration named Nw. Near: New (a/a.go:27).`
- `a/a.go:3 is in no declaration. Nearest: a/a.go:8 type Store.`
- `498 items, from 600 is past the last.`
- `detail is names, signatures, docs or code.`
- `depth is 1, 2 or 3.`

### 5.7 Where the code runs

One Go package, `internal/codemap`, holds everything. One binary, `cmd/codemap`, links it with cgo and is built static. No other binary imports the package, and a test holds that.

| Caller | Source of the files | How |
|---|---|---|
| Sandbox sessions | The work tree | The plugin tools `outline` and `uses` in `opencode-plugin/plugins/codemap.js` run `codemap` in `/workspace`. `harnessCopy` puts the binary into `/factory/bin`. |
| The chat | A ref's tarball from Forgejo | factoryd runs `codemap -tar` as a child process and writes the tarball to its input. The factoryd image holds the binary. |

A file outline parses one file. A directory outline and `uses` parse the tree, on every core the process has. The chat's tools take a `ref` beside the other parameters.

### 5.8 Steps that get the tools

| Profile | `outline` | `uses` |
|---|---|---|
| `project-agent` (chat, core tier) | yes | yes |
| `planner-spec`, `planner-cards`, `planner-replan`, `planner-revert`, `delta-planner` | yes | yes |
| `planner-criteria` | no | no |
| `coding`, `coding-card` | yes | yes |
| `repo-map` | yes | no |

### 5.9 How an agent comes to call them

1. A whole-file `read` of a supported file over 300 lines ends with one line: `<path> has N lines. outline gives its declarations with line ranges.` The plugin's `tool.execute.after` hook adds it. The text above it is unchanged, so `edit` still matches.
2. `readsFinding` (`internal/factoryd/plan.go:3168`) tells the next planner session what the last one read whole. When the step holds `outline`, it names `outline` for the supported files.
3. Every result ends with the next call.

Tool texts:

- `outline`: "What is in a file or directory, without the bodies: each declaration with its line range, the most used first for a directory. Send a path. detail: names, signatures, docs, or code for a compact body. Then read a range."
- `uses`: "Who calls a function or uses a type, and what it calls. Send path:line from an outline, or a name. depth 2 or 3 gives a tree."

### 5.10 The skill

`internal/prompts/skills/code-reading.md` holds at most 150 words: how to answer the two questions with `grep`, `read` and `wc`. A profile lists it under `skills`, and the session builder adds a listed skill's text to the step's standing prompt. The skill names no tool the step lacks: it has one paragraph for steps with `outline` and one for steps without.

```text
Before a whole-file read:
- Size: wc -l <file>. Over 300 lines, do not read it whole.
- Declarations: grep -n with the language's start words
  (Go: ^func |^type ; TypeScript: function |class |interface |const ; Python: def |class ).
- Callers: grep -rn "Name(" over the source directories.
- Body: read with offset and limit at the line grep gave.
```

## 6. The package

```go
package codemap

// Build indexes the supported files among files (path, source) and
// keeps the line count of every file.
func Build(files iter.Seq2[string, []byte]) *Index

// Dir yields the regular files under root. Tar yields those of a
// gzip tarball without its top directory.
func Dir(root string) iter.Seq2[string, []byte]
func Tar(r io.Reader) iter.Seq2[string, []byte]

type Detail string // "names", "signatures", "docs", "code"

// A *Refusal is an error whose text is the result the agent reads.
func (x *Index) Outline(path string, d Detail, from int) (string, error)
func (x *Index) Uses(symbol string, depth, from int) (string, error)

const Limit = 6000
```

The caller adds the footer, because the footer names the caller's own read tool.

## 7. Constraints

- MIT and BSD modules only: `go-tree-sitter` and the five grammar modules are MIT.
- factoryd, the gateway and the worker keep `CGO_ENABLED=0`.
- No model is named. No tool calls a model.
- A result never holds an unnumbered body line.
- The sandbox tool texts stay within 90 words, the chat texts within 20.
- A session profile's `budget_tool_words` stays 0.

## 8. The measure that decides

The build ends with a measurement on the factory's own project, 10 finished sessions per arm and step, for `planner-spec`, `planner-cards` and `coding-card`.

| Arm | Profile holds |
|---|---|
| Before | Neither |
| Tools | `outline`, `uses` |
| Skill | `code-reading` |
| Both | All three |

Per session: whole-file reads of supported files, ranged reads, `outline` and `uses` calls with their `detail` and `depth`, input tokens, and whether the session's result passed its gate.

A step keeps the arm with the lowest median input tokens among the arms whose pass count is not below that of "Before". If two arms are within 5%, the step keeps the one with fewer parts. The chat has no `bash`, so it has the "Tools" arm only, and keeps a tool that is called in at least 3 of 10 turns that read code.

The same table decides three smaller questions: whether `code` is called and followed by fewer `read` calls, whether `depth` over 1 is called, and whether a step calls `uses` five times or more in one session, which is the trigger for a wider tree.

## 9. Left out, with the trigger that brings each back

| Left out | Reason | Trigger |
|---|---|---|
| A dictionary of repeated lines | Measured: 6.3% of body bytes with 946 entries, 2.5% with 20. Most entries are two tokens long, as long as their reference. | None. The guard fold takes the largest entry. |
| Operator and keyword rewrites, log removal | Measured: under 2 points together. A log line often says what the code does. | None |
| A cache per commit | A parse of the code repository takes 3.4 s on one core | A `uses` call over 5 s at the 95th percentile |
| Type-checked references | Needs a build per language | `~` lines over 30% of `uses` lines in the measure |
| More languages | One row each | A project in that language |
| A dedicated map tool with the whole graph at every depth | The directory outline gives one level per call, in the call a planner makes first | Sessions that outline three or more directories in a row, or a chat that must explain the whole structure |
| The card map built from `outline` | The card map works | The measure passes for the coder |

## 10. Not verified

- The measure of section 8. No session of a planner step exists in production yet, and no column stores a session's step.
- The image builds against the store, and the chat's child process inside factoryd's pod under its 500m CPU limit.
- The read hint inside `opencode serve` with the factory's whole configuration. It ran with `opencode run` on the pinned binary.
- The plugin's arguments are a plain schema object, which the pinned opencode takes through a branch its documentation does not name. Check it at every opencode version change.
- The agent map does not list `outline` and `uses` until it is generated again from the merged commit.

## 11. What the build changed

**Use counts.** A count shows exact and by-name uses apart: `used 3 ~132` means 3 declarations refer to it by rules 1 to 3 and 132 more by name only. The ranked list orders by the exact count, then the by-name count. By-name matches alone had put `Draw.IsZero` at 132 uses, all from calls on `time.Time`.

**Rule 4.** It matches methods only, and code outside tests never resolves to a declaration in a test file. A call through a value could otherwise reach a top-level function of the same name.

**Declaration texts.** A const or var with no body shows whole and is cut at 80 bytes. A function, method or type is cut at 200 bytes. In JavaScript and TypeScript each declarator is its own declaration.

**Input.** Both tools take `path:first-last`, the form their own lines print. An echoed path or symbol is quoted and cut at 200 bytes.

**Pagination.** A `Next:` line carries the detail when it is not `signatures`: `Next: outline path "big.go", detail "code", from 183.` The chat's footers end with `Send the same ref.`

**Bounds.** For any input the binary ends within about 20 s and under 300 MB at one core, with a result or a refusal that names the limit and the action. It runs inside factoryd's memory limit for the chat, so no input may pass these limits:

| Limit | Value | Past it |
|---|---|---|
| Code in the tree | 32 MiB and 20,000 files | Refusal |
| Declarations and references | 250,000 and 1,000,000 | Refusal |
| The whole run | 20 s | Refusal |
| One code file | 512 KiB, and 2 s to parse and query | The file is left out, and its outline says why |
| A path | 4,096 bytes, 100 elements, no control character | The file is skipped |

The code repository holds 24,322 declarations and 115,829 references, and its largest code file has 355 KB. A 3 MB tarball of 3,000 files of 1 MiB each took 3.9 GB before the bounds, and takes 0.08 s and 15 MB with them. The slowest crafted input measured ends at 20.07 s and the largest at 295 MB. An index of a subtree for larger trees is left out until a project passes a limit.

**`code`.** It keeps comment lines that carry behaviour, such as `//go:embed`. It keeps blank lines inside string literals. On `plan.go` it prints 78.6% of the file's bytes with 203 folded guards. The code repository holds 9,443 guards, all in Go.

**Build.** `codemap` is built in a stage on the pinned Debian Go image, which holds gcc, with `-tags osusergo` and static linking. No Alpine package is fetched. The build runs at most 8 parsers. A whole-tree call on the code repository (1,477 files, 24.7 MB of code) takes 3 to 4 s and 158 to 173 MB at one core. The chat runs one child at a time with one core, a 30 s limit and the tarball fetched after it holds its turn.

**Measured on the code repository.** The index builds in 0.74 s on 32 cores. 10.7% of 115,398 references are by name. 4 files show syntax errors, because the Go grammar does not know the Go 1.26 form `new(expr)`. Their other declarations are listed.

**Profiles.** Seven profiles changed. `delta-planner` has no built-in tools and got none.

**The skill.** The code repository already delivers skills through the gateway tool `guide`, from `internal/prompts/skills/<agent>/<name>.md`. The skill is built there as `coding/code-reading.md` and `planner/code-reading.md`, 118 words, and no profile lists it. To switch it on for the coder, the `guide` text must stay within its 45 words. For the planner steps, the policy's planner class needs `guide`, and a profile needs two skills or the one-skill rule changed.

**The read hint.** It treats `offset` 0 or 1 with no `limit` as a whole read, and names the path from the session directory.

**Limits found.**

- Declarations are found at the top level and as members of top-level classes. A function inside a closure is not listed: `console.js` has 1,858 lines and 14 declarations.
- A reference more than 256 levels deep in the syntax tree is not seen.
- A local variable named like an import or a function still resolves by its name.
