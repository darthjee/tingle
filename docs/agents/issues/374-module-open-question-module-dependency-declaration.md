# Issue: module: open question — module dependency declaration

## Description
Resolve one of the open questions of the module design (parent #364): **dependency declaration**. The question is whether a module declares its runtime dependencies for tingle to resolve, or fails on its own when they are missing.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section. They also mark it inline with `> **Open question:**` in three places: `README.md` (`## Runtime dependencies`), `module-install.md` and `module-list.md`.

Context from earlier decisions:
- #373 (closed): tingle never runs `pip`, `npm` or any other package manager. A module is self-contained inside `vendor/<name>/` and runs with the host's `python3`/`node` from `PATH`. A missing interpreter fails at run time with its own error. This already answers the "tingle resolves the dependencies" half of the question: **no**.
- #375 (closed): tingle ignores Docker images, and the entry point owns its Docker preflight. Whether a module may *declare* its images was deferred to #374 and #391.

What remains is whether a module declares its dependencies at all, and if it does, who reads that declaration.

Scope boundaries:
- **#374 owns:** whether a module declares its runtime dependencies (host interpreters, host CLI tools such as `git`, `kubectl` or `docker`, Docker images, other modules), and whether tingle reads that declaration anywhere (`install`, `list`, loader, run time).
- **#391 owns:** the `module.json` schema.
- **#403 owns:** interpreter and library *version* requirements and their enforcement. #374 covers only the *presence* of a dependency. A checked version field added by #403 (for example `requires.python`) does not contradict this issue.
- **#376 owns:** the minimum tingle version.
- **#379 owns:** whether a module may invoke another through `tingle <cmd>`.
- **#375 stays settled:** only its "may a module declare its images" bullet is answered here.

Depends on #367.

Out of scope:
- Any code change.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled: the optional `vendor/<name>/module.json` metadata, what `tingle module list` shows, and what `tingle module install` checks. The Docker image rules (#375) also leave the declaration question pointing at this issue.

## Expected Behavior
- The question is answered as below, with the alternatives considered and the reason for each choice recorded.
- `docs/agents/specs/module/` is updated:
  - `README.md` `## Runtime dependencies`: add normative bullets for the dependency table and the failure convention (see Solution). Remove the `#374` marker.
  - `README.md` `### Docker images` ("What tingle does"): answer the "whether a module may declare its images" bullet: not in the first version (deferred, #374).
  - `README.md` sub-issue dependency notes ("questions whose answer only adds a feature later"): drop #374 from the list of unresolved questions and state that it is resolved and adds no work.
  - `README.md` `## Open questions`: replace the dependency-declaration row with a link to #374 and its outcome. Record the alternatives in the alternatives section, next to the #375 ones.
  - `README.md` `docs/guides/module.md` row (documentation plan): extend the module-author guidance with the host-tool preflight convention, next to the existing Docker preflight guidance.
  - `module-install.md`: remove the marker. State that `install` reads no dependency declaration and checks no host tool.
  - `module-list.md`: remove the marker. State that `list` shows no runtime dependencies, and update the Docker-image paragraph to match.
- The answer for the declaration itself is "not now", so the specs record it as **explicitly deferred**, with a link to this issue, rather than leaving it open.
- No implementation issue is spawned, because the answer needs no code. This issue changes only the specs.

## Solution

### Outcome
- tingle neither resolves nor checks a module's runtime dependencies: not at install, `list`, load or run time.
- A module does not declare its dependencies in the first version (deferred). Its own guide documents them, and its entry point fails on its own, following the failure convention below.
- No dependency between modules is declared or resolved. Run-time calls between modules stay with #379.

### What counts as a dependency
| Kind | Outcome |
|---|---|
| Bundled pure-Python or pure-JS libraries | The module's own concern (#373). Never declared to tingle. |
| Host interpreter (`python3`, `node`) | Presence: the module's own concern, failing at run time (#373). Version: #403. |
| Host CLI tools (`git`, `kubectl`, `docker`, …) | The module's own concern. The entry point checks for them. |
| Docker images | The module's own concern (#375). |
| Other tingle modules | **No declared dependency between modules.** Nothing a module needs lives outside `vendor/<name>/` (#373), and `install`, `remove` and replace treat each module as one independent unit, never installing or protecting another module. Whether a module may invoke another through `tingle <cmd>` at run time stays with #379 (Inter-module calls). |

### Alternatives
- **tingle resolves dependencies** (installs packages or tools, or pulls images). **Rejected:** #373 and #375 rule it out.
- **A declaration with checks** (warn or refuse at install, or check at run time before `exec`). **Rejected:**
  - A declaration does not bind what the entry point actually runs, so a check proves nothing. This is the same reason image checks were rejected in #375.
  - A check at install is wrong, because the user may install the tool later.
  - A check at run time duplicates the module's own preflight and adds latency to every command.
- **The module fails on its own.** **Chosen.**
- **An optional, informational declaration** (for example a `requires` list in `module.json`, shown by `list` and never checked). **Deferred:**
  - The first version needs none, because each module's guide documents its dependencies.
  - It can be added later as optional metadata without breaking any module.
- **An optional field that tingle never reads.** **Rejected:** the module's guide already serves human readers, and a field nothing reads only adds surface to #391's schema.

### Failure convention (module-author guidance in `docs/guides/module.md`, not checked by tingle)
- Check each host tool right before the code path that needs it, not at startup. A tool used by only one subcommand then does not break the others. Use `command -v <tool>` in shell and `shutil.which` in Python.
- When a tool is missing, print a message to stderr that names the tool and the module, and exit non-zero.
- No exit code is reserved for "missing dependency". tingle's own exit codes belong to #389.

### Edge cases
- **A dependency needed by only some subcommands:** checked lazily (see above).
- **A declaration that drifts from what the code runs:** this is why no declaration is ever checked.
- **A tool installed after the module:** works without reinstalling, because nothing is checked at install.

### Backward compatibility, security and testing
- **Backward compatibility:** `module.json` still requires only a string `name` (#385). Nothing new is added to it.
- **Security:** nothing is run or fetched because of a dependency declaration.
- **Testing:** this issue changes only the specs. No behaviour is added, so there is nothing new to test.
