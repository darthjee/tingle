# Shell Plan: module: refine the specs in docs/agents/specs/module/

Main plan: [plan.md](plan.md)

## Shared contracts

Produce the results file described in [plan.md](plan.md#shared-contracts): one block per check (`R`, `S`, `P`, `B`, `D1`, `D2`, `D3`, `D5`, `D20`) and the `MIN_JQ=` line. Write nothing into the repo.

## Implementation Steps

### Step 1 — Set up the check environment
- **`jq` binaries:** download the official static release binaries `jq-1.5`, `jq-1.6`, `jq-1.7.1` and `jq-1.8.1` (`jq-linux64` / `jq-linux-amd64`) from `https://github.com/jqlang/jq/releases` into a scratch folder outside the repo. Run them in a one-off `docker run --rm --platform linux/amd64 -v <scratch>:/w debian:bookworm`.
- **glibc locale:** in the same container, `apt-get install -y locales` and generate `en_US.UTF-8`.
- **bash 3.2:** the macOS `/bin/bash` (3.2.57) is the reference. Optionally run the bash cases in `bash:3.2` (Alpine/musl) as well. That image does not cover the glibc sort.
- **Timing:** only the local native `jq` 1.8.1. Emulated runs give no meaningful timing.
- Copy `JQ_MAP_PROGRAM` and `read_command_map` verbatim from `docs/agents/specs/module/README.md` ("Map reading contract"), and the loader snippets from `docs/agents/specs/module/loader.md`.

### Step 2 — Run the checks
- **R (reader matrix):** on each `jq` version, run `read_command_map` against fixture maps: malformed JSON, trailing garbage, two documents, an empty file, `[]`, a top-level string, `{}`, a command whose value is a string, a number or an array, fields holding a newline or a tab, and a valid two-command map. Expected: no output (not even `ok`) for every invalid case; only `ok\0` for `{}`; three empty fields for a non-object value; fields passed through unchanged. Check `-s`, `-j`, `tostring` and `"\u0000"` specifically. If 1.6 fails, propose and verify an adapted program. Record 1.5 without requiring it to pass.
- **S (sort and glob):** in a folder holding `a-b.json a.json a0.json ab.json b.json`, compare `printf … | sort` and the glob `*.json` under `LC_ALL=C` and `LC_ALL=en_US.UTF-8`, on macOS (bash 3.2) and on `debian:bookworm` (glibc). Report the orders only. The decision belongs to the *Map reading edge cases* issue.
- **P (process count):** put a `jq` shim on `PATH` that logs one line per call, then run `bin/tingle --help` and one `bin/tingle <cmd>` dispatch on today's hub. Compare with the specs' new-reader loader, which should use one `jq` per map. Add one wall-clock timing of each with the native `jq` 1.8.1.
- **B (bash primitives, `/bin/bash` 3.2):** `read -r -d ''` over a NUL-terminated `jq -j` stream, under `set -u`; and `set -f` around the sort with a file named `a*.json` present.
- **Re-runs:** D1 (`"\^@"` does not compile on each `jq`), D2 (`set -u` plus an empty array on bash 3.2), D3 (`[a-z]` under `en_US.UTF-8` on bash 3.2, compared with the `local LC_ALL=C` reference functions), D5 (the stricter reader on every `jq` version), and D20 (a glob-character file name, now with the bash version stated).

## Files to Change
- None in the repo. The scratch results file is handed to `product-owner`.

## Notes
- No `docker/` image and no committed script: the issue rules out any code change. A reusable harness belongs to #382.
- Old `jq` versions run under amd64 emulation on Apple silicon, which is fine for behaviour but not for timing.
- If a check shows something that needs a design discussion, not just a specs-only adaptation, report it as a `DEVIATION`. The issue's fallback then applies: it becomes a new issue instead of growing #368.
