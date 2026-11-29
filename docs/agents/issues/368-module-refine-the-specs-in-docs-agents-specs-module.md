# Issue: module: refine the specs in docs/agents/specs/module/

## Description
Refine the module specs (parent #364) once #367 has written them under `docs/agents/specs/module/`. Fifteen open questions already have their own issue under #364 (#369–#383). The specs written by #367 also list 23 questions marked `(no issue yet)` in the `README.md` `### Without an issue` table, and state that #368 spawns issues for them. This issue does **not** answer any open question. It covers three parts of the #364 refinement: spawning the missing open-question issues, the exploration and technical checks, and the implementation split.

Depends on #367. The implementation sub-issues it spawns depend on #382 (the shell test harness) and on the open-question issues listed in their own "Depends on". This issue does not wait for those to be resolved.

## Problem
#367 writes the specs from the #364 draft as they stand. Several claims in that draft have not been reproduced. 23 of the specs' open questions have no issue yet, so no one is tracking them. The specs have no implementation sub-issues, and nothing records which open questions block which feature.

## Expected Behavior
- **Missing open-question issues:** spawn the 23 `(no issue yet)` questions as sub-issues of #364, grouped by theme (one issue per group, not one per question). Each issue follows the same template as #369–#383: it changes only the specs, records the alternatives and the reason for the choice, and spawns a separate implementation issue under #364 if the answer needs code. The groups are:

  | Group | Questions (README.md `### Without an issue`) |
  |---|---|
  | Install source and the meaning of "installed" | Source tree layout, Meaning of "installed", Source location |
  | Write-procedure robustness | Interrupted replacement, Failed write, Concurrency, Writability |
  | `install/module.sh` interface | `install/module.sh` interface, Installer helper list |
  | Map reading edge cases | NUL in a map, Field types, Sort locale |
  | CLI surface details | Hub verbs as module names, Exit codes and usage, `tingle module` completion |
  | `list`/`remove` consistency | Names claimed by skipped maps, Source of skip reasons, Invalid-named leftovers, Staging leftovers, Findings with an empty registry, Symlinks after install |
  | Metadata | Metadata file (`module.json`) |
  | Release guard | Release guard |

  Once they are spawned, every `(no issue yet)` marker in `docs/agents/specs/module/` is replaced by a link to its issue: the inline `> **Open question:**` markers and the table rows. The rows move to the `### With an issue` table. The "Minimum `jq`" row stays with #368, because it is a technical check and not a design question.
- **Exploration and technical checks:** reproduce the claims the specs rely on before implementation relies on them. Record each result, including the versions and platform used, in the spec section it affects. Record any departure from #364 in the "Deviations from #364" section.

  Still to reproduce:

  1. **The map reading program on older `jq` versions.** Run every case listed in the README.md "Map reading contract" on **`jq` 1.6, 1.7.1 and 1.8.x**: malformed input, trailing garbage, several documents, an empty file, a non-object top level, `{}`, a non-object command value, and newlines and tabs passed through unchanged. Pay particular attention to the features the program relies on: `-s`, `-j`, `tostring` and the `"\u0000"` escape. The result settles the minimum `jq` version. If 1.6 fails, adapt the program before writing the minimum down. `jq` 1.5 is a stretch goal: record its result, but don't require it to pass.
  2. **Sort and glob order on macOS and on Linux/glibc**, under `C` and `en_US.UTF-8`, with module names that differ only by `-`, digits and length (for example `a-b`, `a`, `a0`, `ab`). macOS and bash 3.2 agree in a quick check, but glibc's UTF-8 collation ignores `-`. This check provides evidence for the sort-locale question (the "Map reading edge cases" issue). It does not answer that question.
  3. **Load-time cost:** count the `jq` processes per hub invocation, today and with the new reader, using a `jq` shim on `PATH`. Add one wall-clock timing before and after for the record. No benchmark is needed: the specs' tests count processes, never time.
  4. **bash 3.2 primitives:** `read -r -d ''` over NUL-terminated fields, and `set -f` around the sort.

  Already recorded, but re-run in the same check run (cheap once the checks are scripted): D1 (the `"\^@"` escape), D2 (`set -u` with empty arrays on bash 3.2), D3 (`[a-z]` under UTF-8 on bash 3.2), D5 (the stricter reader, so far verified only on `jq` 1.8.1) and D20 (glob characters in a vendor file name; the bash version is not stated).

  **Check environment.** Nothing is committed for this. No new image goes under `docker/`, because those are published tool images; a reusable test image, if one is wanted, belongs to #382.

  - **`jq` versions:** the official static release binaries from the jq GitHub releases (`jq-1.5`, `jq-1.6`, `jq-1.7.1`, `jq-1.8.1`, Linux amd64). All versions run on the same OS, so the only variable is the `jq` version. `jq` 1.6 has no macOS arm64 release, so the old versions run in the Linux container, under amd64 emulation where needed.
  - **glibc sort and glob:** a one-off `docker run debian:bookworm` with `locales` installed and `en_US.UTF-8` generated.
  - **bash 3.2:** the macOS `/bin/bash` (3.2.57) is the reference. The official `bash:3.2` image (Alpine/musl) is optional, to get a Linux run. It does not cover the glibc sort.
  - **Timing:** the local native `jq` 1.8.1 only. Emulated runs give no meaningful timing.

  The specs record the exact commands, images and versions used, so the run can be repeated.

  **Recording the results.** The check script is thrown away: it lives outside the repo and is not committed. The specs record a results table (each check against each version and platform), along with the exact commands and images, so the run can be repeated by hand. Lasting coverage comes from the loader's test list, which already includes the D2, D3 and D20 tests and the process count with a `jq` shim. The `jq` version matrix is the only result that no test list covers. #368 leaves a comment on #382 suggesting the reader cases on several `jq` versions as a candidate CI matrix, for the harness discussion to decide on.

  Once the minimum `jq` version is settled, the specs replace the "Minimum `jq`" open question with the result, and the documentation table names the version that `README.md` and `docs/guides/install.md` must state.
- **Implementation split:** once the checks are recorded and the grouped open-question issues are spawned, spawn one implementation sub-issue of #364 per feature spec, plus the cleanup sub-issue. Do not wait for #382 or the other blocking questions to be answered. Each sub-issue links to its feature spec (the normative text) and lists its **Depends on** issues, so the sub-issue body stays stable while the answers land in the specs. Implementation of a sub-issue starts only once its dependencies are resolved. Link each feature spec to its sub-issue, replacing the "#368 spawns it" notes. Use the merge order defined in the specs `README.md` (1 loader → 2 install guard chain → 3 `install` → 4 `list` → 5 `remove`).

  Each sub-issue documents and tests what it ships. Shared work goes to the first sub-issue that needs it:

  | Work | Owner |
  |---|---|
  | `.gitignore` entries `/vendor/` and `/commands/vendor/` (a hand-placed vendor map is live from the loader on) | 1. Loader |
  | Updater and release tests (`tingle update`, `tingle update --check`, `scripts/release_cli.sh build` with hand-placed module files) | 1. Loader |
  | `docs/agents/folder-structure.md`: `commands/` and the vendor folders | 1. Loader |
  | `docs/agents/folder-structure.md`: `install/` and `install/module.sh` | 2. Install guard chain |
  | `docs/agents/architecture.md`: registries, precedence, the `path` rule, the frozen `run` and `complete` contract, completion asking the hub | 1. Loader |
  | `docs/agents/architecture.md`: trust model | 3. `tingle module install` |
  | Minimum `jq` version in `README.md` and `docs/guides/install.md` | 1. Loader |
  | `README.md`: how a module declares its command map, and the reserved module names | 1. Loader |
  | `docs/guides/module.md` (new, indexed by `docs/guides/README.md`), with the trust warning and the downgrade behaviour | created by 3. `install`; extended by 4. `list` and 5. `remove` |
  | Cleanup: remove `docs/agents/specs/module/` and its row in `docs/agents/specs.md`, after checking that the guide and the code cover every normative point | cleanup sub-issue, after 5 |

  The specs `README.md` records this assignment in its "Merge order" section.

  **"Depends on" lists.** A question blocks a sub-issue if its answer could change that sub-issue's behaviour or tests. A question whose answer only adds a feature later does not block: the specs already describe a working first version, and the question's own issue spawns an implementation issue if the answer needs code. Each sub-issue also depends on the one before it in the merge order. Grouped issues are named by their group, as listed under "Missing open-question issues".

  | Sub-issue | Depends on |
  |---|---|
  | 1. Loader | #382; Map reading edge cases |
  | 2. Install guard chain | #382; Install source and the meaning of "installed"; Write-procedure robustness; `install/module.sh` interface; Map reading edge cases (shared reader); CLI surface details (hub verbs as module names, exit codes); `list`/`remove` consistency (names claimed by skipped maps); Metadata (whether `module.json` is validated at install) |
  | 3. `tingle module install` | #382; #381; Install source and the meaning of "installed"; CLI surface details |
  | 4. `tingle module list` | #382; #381; #378; Metadata; `list`/`remove` consistency; CLI surface details |
  | 5. `tingle module remove` | #382; #381; `list`/`remove` consistency; CLI surface details |
  | Cleanup | sub-issues 1–5 |

  Non-blocking, each additive over the first version (local-directory install only): #369, #370, #371, #372, #373, #374, #375, #376, #377, #379, #380, #383 and Release guard. #373 is non-blocking because the whole module tree, including any venv or `node_modules`, lives in `vendor/<name>/` and is staged, replaced and removed as one unit. If its answer puts dependencies outside that folder, it becomes a blocker of the install guard chain and of `install`.

  The loader can start as soon as #382 and Map reading edge cases are resolved. The install guard chain has the most blockers and in practice sets the pace for the rest.

  The specs `README.md` records this map next to the merge order.

### Out of scope
- Any code change.
- Answering the open questions. Those are #369–#383 and the eight grouped issues spawned here.

## Solution
One issue and one PR, in three ordered steps, all ending as edits to `docs/agents/specs/module/`:

1. Spawn the eight grouped open-question issues as sub-issues of #364, and replace every `(no issue yet)` marker with a link to its issue.
2. Run the technical checks, record the results, and leave the `jq` matrix comment on #382. Record the results (versions, platform, commands) in the specs. This settles the minimum `jq` version. If `jq` 1.6 fails, adapt the map reading program in the specs before writing the minimum down.
3. Spawn the five implementation issues and the cleanup issue as sub-issues of #364, each with its "Depends on" list. Assign the shared work as above, and link each feature spec to its sub-issue.

### Alternatives considered
- **Three sub-issues** (spawn questions, checks, split): rejected. It means three PRs and 20 sub-issues on #364, and the split would still wait on the other two.
- **Split off only the checks:** kept as a fallback. If a check turns up something that needs a design discussion, rather than a specs-only adaptation, that becomes a new issue at that point instead of growing #368.

Responsible agent: `product-owner`, with input from `shell` and `cli` on the technical checks.

## Benefits
- Every open question of the module design is tracked by an issue, and the specs link to it.
- The draft's technical claims are reproduced on the versions and platforms tingle supports before code relies on them, and the minimum `jq` version is settled.
- Implementation can start feature by feature as soon as each sub-issue's own dependencies are resolved, without waiting for unrelated design questions.
