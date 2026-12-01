# Code map: two read tools that show code without its bodies

**Status:** design, not built. Plan: [plans/2026-12-01-code-map.md](plans/2026-12-01-code-map.md).

All code paths are in `ai-software-factory-code` at main `5ec11a11b`.

## 1. Intent

The project agent, the planner and the coder learn a codebase by reading whole files. A planner session read more than 20 whole files into the premium context and ended with no plan ([planner-read-cut-plan-2026-11-02.md](planner-read-cut-plan-2026-11-02.md)). The `digest` tool cut one cost: a small model answers one question about one file. It does not show an agent where to look.

This spec adds two tools that answer the two questions an agent asks before it reads a body:

- `outline`: what is in this file or directory?
- `uses`: who calls this, and what does it call?

Each result line carries a file and a line range. The agent then reads one body with the read tool it already has.

## 2. Where things stand

| Reader | Runs in | Reads code through | Has today |
|---|---|---|---|
| Project agent (chat) | factoryd, no checkout | Forgejo's API as the human | `file`, `tree`, `grep` (`internal/console/chat_reads.go`) |
| Planner steps | opencode in the task's sandbox, clone at `/workspace` | the work tree | `bash`, `glob`, `grep`, `read`, `digest`, a filed repository map |
| Coder steps | the same | the work tree | the planner's tools plus `edit`, `check`, and a card map with one doc line per file |

Facts the design builds on:

- The sandbox takes plugin tools. `check` is one: `opencode-plugin/plugins/check.js` defines it, `internal/prompts/tools/check.md` holds its text, and `prompts.BuiltinTools` lists it. `SessionConfig` denies every `BuiltinTools` entry a profile does not list.
- The `skill` tool is denied in every session (`internal/prompts/session.go:13`).
- The chat's `grep` reads the ref's tarball from Forgejo into memory on each call (`chat_reads.go:864`).
- The code repository holds 1,033 Go files, 24 MB. Go's own parser read 134 MB of Go files in 2.2 s to 2.9 s on the development machine, so the repository parses in about 0.5 s.
- An outline of the 388 Go files without tests measures 20.8% of the source as signatures and 28.6% with the first doc line.
- `internal/agentdoc/calls.go` already walks calls with `go/ast` for the agent map. It answers another question: which functions reach a model transport. It matches calls by short name and argument count and takes more callers than the code has, on purpose, so no model call is missed. `codemap` resolves references to show an agent one declaration, so the two stay apart.
- A pod runs the task's project image. The harness reaches it through the init container's `harnessCopy` (`internal/factoryd/runner.go:3156`), which copies `agent-worker` and opencode into `/factory/bin`.

## 3. Goals, non-goals, anti-goals

Goals:

1. An agent finds the place to work without a whole-file read.
2. Two tools, with the same names and the same result text for the chat, the planner and the coder.
3. Every result is bounded, ranked or ordered, and names the call that gives the rest.
4. The telemetry shows per step how often each tool is called and whether whole-file reads fall.

Non-goals:

- No change to what `read`, `file` or `edit` return. `edit` needs the exact body text.
- No slice tool, no impact tool, no behaviour skeleton, no deduplication of repeated code. The measured repetition is 5.6% of an outline.
- No identifier shortening. Names carry the meaning a reader needs.
- No change to the card map (`factoryd.RepoMap`). The `repo-map` step keeps its Small session and gains `outline` as a tool. Section 9 names the follow-up.
- No change to `internal/agentdoc`.

Anti-goals:

- A tool that costs more tokens than it saves. Published runs show both outcomes: an outline tool cut tokens by 67% on Django and raised them by 39% on Gin, a Go repository ([ast-grep's benchmark](https://ast-grep.github.io/blog/ast-grep-outline.html)). Sourcegraph measured a lower reward with code-intelligence tools under 400,000 lines and a higher one above ([post](https://sourcegraph.com/blog/why-coding-agents-fail-large-codebases)). Section 8 sets the measure that keeps or removes each tool per step.
- An index that goes stale. The coder edits the tree it reads.
- A prompt rule that tells an agent to use the tools.

## 4. Approaches

| Approach | What it is | Why not, or why |
|---|---|---|
| A. Adopt a server: Serena, gopls with its MCP mode, CodeGraph | A long-running process per sandbox, tools over MCP | Serena is GPL-3.0 since 2026-09-06 and brings about 45 tools. gopls needs a type-checked build, takes 17 s to 2 min to load a large workspace, and its MCP mode has no outline tool and no callers tool. None of them can read a ref for the chat, which has no checkout. |
| B. Skills that teach `bash` recipes (`ctags`, `rg`, `ast-grep`) | Text in the prompt, no new tool | Sessions deny `skill`. A recipe is a prompt rule, and the telemetry cannot tell a recipe call from any other `bash` call. universal-ctags gives no references for Go. |
| **C. One Go package on the standard library, two tools** | `internal/codemap` parses Go with `go/parser`, and both readers call it | **Chosen.** One implementation serves the tarball in factoryd and the work tree in the sandbox. It needs no build, no module download and no new dependency. It parses on every call, so it cannot be stale. |

Approach C gives name-based references, not type-checked ones. Section 5.4 states what that costs and what the result shows.

The session asked for a set of skills. The design delivers tools instead, for three reasons: sessions cannot load a skill, a parser cannot run inside a skill, and the project's rule is that no prompt carries what a tool can carry.

## 5. Design

### 5.1 `outline`

Parameters:

| Name | Required | Meaning |
|---|---|---|
| `path` | yes | A Go file or a directory, relative to the repository root. `.` is the root. |
| `detail` | no | `names`, `signatures` (default) or `docs`. |
| `from` | no | The item number to start at (default 1). |
| `ref` | chat only, yes | A branch, tag or commit. |

A file gives every top-level declaration in file order: functions, methods, types, and each `const` or `var` group as one line. Each line starts with the declaration's first and last line.

```text
internal/console/answer.go: 350 lines, 14 declarations
  18-31  type ladder struct  used 6
  44-88  func answerWith(ctx context.Context, c *Chat, in answerIn) (answerOut, error)  used 4
  91-120  func (l *ladder) repair(raw string) (string, bool)  used 2
  ...
A body: read the file with offset at a range's first line. Callers and callees: uses "path:line".
```

A directory gives three parts: one count line, its subdirectories and files with their counts, and the most used functions, methods and types of the whole subtree, most used first.

```text
internal/console/: 41 Go files, 12310 lines, 612 declarations (tests left out)
dirs: forms/ 6 files
files: access.go 9, answer.go 14, chat.go 71, chat_reads.go 38, ...
most used, 1-38 of 498:
  1  used 31  internal/console/chat.go:212-240  func (c *Chat) as(ctx context.Context, s *session, method, path string, out any) error
  2  used 24  internal/console/chat_tools.go:88-97  func str(about string) map[string]any
  ...
Next: outline path "internal/console", from 39.
A body: read the file with offset at a range's first line.
```

Lines carry no column padding: padding costs tokens and adds no fact. The last line is the caller's footer, and it names the caller's own read tool.

The three detail levels are the compression levels:

| `detail` | A line holds | Measured share of source |
|---|---|---|
| `names` | range, kind, name, use count | not measured, below 20.8% |
| `signatures` | range, full signature, use count | 20.8% |
| `docs` | the `signatures` line plus the first line of the doc comment | 28.6% |

### 5.2 `uses`

Parameters:

| Name | Required | Meaning |
|---|---|---|
| `symbol` | yes | A name (`answerWith`, `Chat.turn`, `console.Chat.turn`) or a `path:line` from an outline. |
| `from` | no | The item number to start at (default 1). |
| `ref` | chat only, yes | A branch, tag or commit. |

The result is one level of the graph: the declaration, who refers to it, and what it refers to inside the module. Each line carries the file and range of the other declaration and the line of the reference.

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
~ marks a method matched by name only.
A body: read the file with offset at a range's first line.
```

The agent walks the graph by calling `uses` again on a line it picks. The tool has no depth parameter: the size of a call tree grows with each level, and the agent chooses its branch after each one.

A name that matches several declarations is refused, and the refusal lists each match as a `path:line` the agent can send back.

### 5.3 Bounds and pages

- A result holds at most 6,000 bytes before the caller's footer. A line that does not fit whole is left for the next page.
- Items are numbered across the whole result. `from` takes an item number.
- The header of a list gives the items shown and the total (`1-38 of 498`). A cut result ends with the exact next call.
- A directory outline orders by use count, then path, then line. A file outline keeps file order, because an agent reads a file top to bottom.

Pages follow meaning, not position: page 1 of a directory outline is the most used code.

### 5.4 How references resolve

`codemap` reads syntax only. It resolves a reference in four ways:

| Written as | Resolves to | Marked |
|---|---|---|
| `pkg.Name`, where `pkg` is an import of a package in this module | that package's top-level `Name` | exact |
| `Name`, not a local name by the parser's own scope resolution | the package's top-level `Name` | exact |
| `r.Method`, where `r` is the enclosing method's receiver | that type's `Method` | exact |
| `x.Method` on any other value | every method of that name in the module | `~`, by name |

The use count of a declaration is the number of other declarations outside test files that refer to it. A by-name reference counts only when one type in the module declares that method name. A method named like a standard library method (`Close`, `String`) can count calls that go to the library. The `~` mark and the footer say so in every result that holds one.

Test files are indexed. An outline of a test file works, and `uses` counts test references on their own. They never raise a use count.

Directories named `vendor`, `node_modules` or `testdata`, and every directory whose name starts with a dot, are skipped. The code repository's `.worktrees/` alone holds 4,836 Go files. A file that does not parse is listed with its error and has no declarations.

### 5.5 Refusals

Every refusal names the state and the fitting action:

| State | Result text |
|---|---|
| `path` is not in the tree | `no web/src/ap.ts in the tree. Near: web/src/app.ts, web/src/api.ts.` |
| `path` is a file that is not Go | `outline reads Go files. web/src/app.ts has 412 lines: read it with offset and limit, or grep it.` The chat's text names `file` with `from` and `to`. |
| A directory holds no Go file | the same sentence for the directory, with its file count |
| `symbol` matches nothing | `no declaration named answerWth. Near: answerWith (internal/console/answer.go:44).` |
| `symbol` matches several | each match as `path:line`, and `send one of these as symbol` |
| `from` is past the last item | `612 items, from 700 is past the last.` |

### 5.6 The sandbox tools

- `cmd/codemap` is a binary: `codemap outline [-detail d] [-from n] <path>` and `codemap uses [-from n] <symbol>`. It reads the current directory and prints the result. The sandbox image bakes it next to `agent-worker`, and `harnessCopy` copies it into `/factory/bin`, so a pod on a project image has it on `PATH`.
- `opencode-plugin/plugins/codemap.js` defines the plugin tools `outline` and `uses`. Each runs the binary in the session's directory and returns its output, the same way `check.js` runs the check command.
- `internal/prompts/tools/outline.md` and `uses.md` hold the tool texts. Each states the question the tool answers.
- `prompts.BuiltinTools` gains `outline` and `uses`. These profiles list both: `planner-spec`, `planner-criteria`, `planner-cards`, `planner-replan`, `planner-revert`, `coding`, `coding-card`. `repo-map` lists `outline`.

The tool texts:

> `outline`: What is in this Go file or directory? A file gives each declaration with its line range and no body. A directory gives its most used declarations first. Read a body with `read` at that range.

> `uses`: Who calls this function or uses this type, and what does it call? One level, each with file and lines. `symbol` is a name, or a `path:line` from an outline.

### 5.7 The chat tools

- `outline(ref, path, detail, from)` is a core chat tool. `uses(ref, symbol, from)` is a rare one, behind `tool_schema`. The project agent's tool budget is 2,230 words and a test holds the tools to 90% to 100% of it.
- Both read the ref's tarball the way `grep` does, under the same 100 MiB bound, and pass its Go files to `codemap`.
- Both are member reads in `internal/console/access.go`.
- The footer names the chat's own read: `file` with `from` and `to`.

The tool survey of 2026-10-31 proposed the outline as a third view on `tree`. This spec makes it a tool of its own: it takes `detail` and `from`, a directory outline ranks declarations where `tree` lists files, and one name for all three readers is worth more than one tool fewer.

The chat texts, each within the 20-word cap:

> `outline`: A Go file's declarations with line ranges, or a directory's most used ones. No bodies.

> `uses`: Who calls a function or uses a type, and what it calls, each with file and lines.

### 5.8 How an agent comes to call them

The tools are found through results, not through a rule:

1. A whole-file `read` of a Go file over 300 lines ends with one line: `<path> has N lines. outline gives its declarations with line ranges.` The plugin's `tool.execute.after` hook adds it. The body text above it is unchanged, so `edit` still matches.
2. `readsFinding` (`internal/factoryd/plan.go:3168`) tells the next planner session what the last one read whole. When the step's built-in tools hold `outline`, it names `outline` for the Go files and keeps today's sentence for the others.
3. Every outline ends with the read call for a body and the `uses` call. Every `uses` line is a valid next `symbol`.

The hook of point 1 is verified on the pinned opencode before it is built. If the hook cannot change a result, point 1 is dropped and the spec says so in section 10.

## 6. The package

```go
package codemap

// Build indexes the Go files among files (path, source) and keeps the
// line count of every file.
func Build(files iter.Seq2[string, []byte]) *Index

// Dir yields the regular files under root, for the work tree.
func Dir(root string) iter.Seq2[string, []byte]

type Detail string // "names", "signatures", "docs"

// Outline is the outline of path from item from, at most Limit bytes.
// A *Refusal is an error whose text is the result the agent reads.
func (x *Index) Outline(path string, d Detail, from int) (string, error)
func (x *Index) Uses(symbol string, from int) (string, error)

const Limit = 6000
```

The caller adds the footer that names its own read tool.

## 7. Constraints

- Standard library only. No new module in `go.mod`.
- No cache and no index file. Each call parses the tree. If a call on the code repository takes over 2 s in the sandbox, the builder reports it and stops before adding a cache.
- A result never holds a function body.
- Code, profiles and texts name no model.
- The sandbox tool texts stay within the 90 words the built-in text test allows, and the chat texts within 20.

## 8. The measure that keeps a tool

The build ends with a measurement on the factory's own project, not with the merge.

- `worker.tool.calls` gains a `step` attribute. The session events already hold each call's tool and arguments.
- A session's input tokens are the sum of `ledger.prompt_tokens` over the rows of its `ledger.session`.
- Before the profiles change, the builder records for the last 10 finished sessions of `planner-spec`, `planner-cards` and `coding-card`: whole-file reads of Go files per session, ranged reads per session, and input tokens per session.
- After the profiles change, the builder records the same for the next 10 sessions of each step, plus `outline` and `uses` calls per session.

A tool stays in a step when it is called in at least 3 of the 10 sessions and the median input tokens per session did not rise. Otherwise the profile line goes, and the tool stays for the steps that passed. A tool that passes in no step and is not called by the chat in 14 days is deleted with its code.

Ten sessions is a small sample, and identical runs differ. The table is a reason to keep or remove a profile line, not proof of a saving.

## 9. Left out, with the trigger that brings each back

| Left out | Brought back when |
|---|---|
| TypeScript and other languages | The measure of section 8 passes for the coder. Then `gotreesitter` (MIT, pure Go, built with `gotreesitter_no_copyleft`) reads `.ts` and `.tsx` behind the same two tools. The project template is Go plus a TypeScript `web/`. |
| Type-checked references (`go/types`) in the sandbox | A `~` reference sends an agent to the wrong declaration in a recorded session. |
| A cache keyed by commit in factoryd | A chat turn's outline takes over 3 s. |
| The `repo-map` step's Small session, replaced by a root outline | The measure passes for `planner-spec`. |
| More tools (`slice`, `impact`) | The telemetry shows chains of 5 or more `uses` calls in one session. |

## 10. Not verified

- The plugin package's argument schema for a tool with parameters. `check` takes none and imports nothing. A tool with arguments needs `tool.schema` from `@opencode-ai/plugin`, which the image holds beside `plugins/` and the agent map's bake and the node test harness do not.
- Whether `tool.execute.after` can change a `read` result on the pinned opencode.
- Where a finished session's step is stored for the baseline. The `sessions` table has no step column.
- The share of by-name references in the code repository. The first build prints it in the `codemap` test log.
- No listed FOSS tool was installed. Their licences and limits come from their repositories and docs, read on 2026-12-01.
