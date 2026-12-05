# Issue: module: open question — release guard

## Description
Resolve one of the open questions of the module design (parent #364): **Release guard**.

Whether the release script actively refuses vendor paths. In the specs, vendor files stay out of the release because `vendor/` is not in the zip allowlist and nothing under `commands/vendor/` is tracked by git.

The question, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| Release guard | Does `scripts/release_cli.sh` gain a guard that refuses any `vendor/` or `commands/vendor/` path? | layout, release tests |

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a spec depends on it.

Depends on #367.

### Out of scope
- Any code change.
- The other open questions, each of which is tracked by its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It blocks no implementation sub-issue: an answer only adds to the first version that the specs describe.

## Expected Behavior
- The question is answered **yes**, and the specs record the alternatives considered and the reasons for the choice (see Solution).
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed (`README.md` → Layout), the "should refuse" wording in `README.md` → Updater and release tests and in `catalog.md` becomes normative, and the `README.md` `## Open questions` → With an issue row is replaced by a Resolved row that links this issue and its outcome.
- A separate implementation issue is spawned under #364 for the `scripts/release_cli.sh` change and its release tests. This issue changes only the specs.

## Solution

**Yes.** `scripts/release_cli.sh build` gains a vendor guard that refuses the build when any packaged path is a vendor or source-cache path. It is non-blocking and additive over the first version. The code goes in a separate implementation issue under #364; this issue changes only the specs.

### Scope of the guard

The guard refuses any path in the packaged file list that starts with one of these root-anchored prefixes, which are the same four entries the specs add to `.gitignore` (see `README.md` → Version control):

- `vendor/`
- `commands/vendor/`
- `sources/vendor/`
- `sources/cache/`

- **Root-anchored only.** A nested directory named `vendor` (e.g. a test or `code_check` fixture) is not refused, the same as with the `.gitignore` entries. Anchoring keeps the guard aligned with the folders of this design and avoids false positives.
- **`sources/vendor/` and `sources/cache/` are included now**, even though `sources` is not in `INCLUDES` yet. `catalog.md` and the release tests already say the guard "should refuse both folders too". Including them now means `sources` can join the allowlist later without having to change the guard.
- **`vendor/` is included** even though it is outside `INCLUDES` today. This keeps the guard independent of the allowlist: if someone widens `INCLUDES` later, the guard still holds.
- Matching is case-sensitive, like the `.gitignore` entries and the `git ls-files` pathspecs that build the list.

### Behaviour

- Implemented the same way as the existing `guard_sensitive_files`: a `VENDOR_PATTERN` (e.g. `^(vendor|commands/vendor|sources/vendor|sources/cache)/`) checked against the output of `resolve_files`, in `cmd_build`, right next to `guard_sensitive_files`.
- It runs before `dist/` is touched. On a match it prints `release_cli.sh: refusing to package vendor paths:` followed by each offending path on stderr, and exits 1. No zip, `.sha256` or `MANIFEST` is produced, and any previous `dist/` artifacts are left untouched.
- It checks the git-tracked file list, not the filesystem. Untracked, git-ignored module, source and cache files in a developer checkout never trigger it; they are already excluded by `git ls-files`.

### Alternatives considered

| Alternative | Verdict | Reason |
|---|---|---|
| Refusing guard (chosen) | ✅ | A tracked vendor file is always a mistake (e.g. `git add -f`, or a widened `INCLUDES`). Failing the build makes the mistake visible and fixable. It mirrors `guard_sensitive_files`. |
| Add the prefixes to `PRUNE_PATTERN` (drop silently) | ❌ | Hides the mistake: the file stays tracked in the repo while the release silently differs from the tree. `tingle update` on a git checkout would also still pull it. |
| No guard: rely on `INCLUDES` plus `.gitignore` | ❌ | `commands` is in `INCLUDES`, and `.gitignore` does not stop `git add -f`. A forced-tracked `commands/vendor/<name>.json` would ship to every user and get loaded as a module. |
| CI-only check (separate job or lint) | ❌ | `release_cli.sh build` already runs in CI (`.circleci/config.yml`). A check inside the script also protects local builds and cannot drift from the packaging logic. |

### Edge cases

- **Forced-tracked file under `commands/vendor/`.** This is the main real risk today: the build is refused and the path is listed.
- **A file (not a directory) named `commands/vendor`** has no trailing `/` and does not match. It is not a vendor path, and other parts of the specs already deal with it.
- **Nested `vendor` directories** such as `shell/<x>/vendor/` are not refused, by design (see Scope).
- **Both guards match.** `guard_sensitive_files` runs first, and either one alone stops the build. No combined report is needed.
- **A core command moved to `vendor/`.** This is already forbidden by the specs (Core split). The guard enforces it mechanically.

### Backward compatibility

- No tracked path today matches any of the four prefixes (checked with `git ls-files`), so the guard cannot break a current or past-tag rebuild.
- Zip contents and the `MANIFEST` format are unchanged. The guard only adds a new failure mode for an already-invalid tree.

### Testing strategy

The release tests run in the shell test harness (`python/tests/shell/`, #421), against a temporary git repository that holds a copy of the script and a minimal tree:

- A forced-tracked `commands/vendor/x.json` makes `build` exit 1, with the path on stderr and no zip or `.sha256` in `dist/`.
- A forced-tracked file under `vendor/` with `INCLUDES` widened to `vendor` gives the same refusal. This tests the guard independently of the allowlist.
- `sources/vendor/` and `sources/cache/`: the same refusal once `sources` is in `INCLUDES`. Until then, these tests widen `INCLUDES` the same way.
- A nested `<included dir>/foo/vendor/x` is **not** refused and is packaged.
- The existing spec'd test still holds: a build in a checkout with modules, sources and a cache installed but untracked succeeds and packages no vendor or cache path.

### Performance & security

- **Security:** stops user-installed modules and private source caches (which may later hold authenticated content, see #400) from leaking into a public release, and stops them from being shipped to every user and loaded as code by the hub.
- **Performance:** one `grep` over the file list. Negligible.

### Spec changes (deliverables of this issue)

- `README.md` → Layout: replace the `> **Open question:**` marker with normative text describing the guard (prefixes, root anchoring, refusal behaviour).
- `README.md` → Updater and release tests: turn "should refuse" into normative refusal tests, as listed above.
- `catalog.md`: turn "The release guard (#392) should refuse both folders too" into normative text.
- `README.md` → Open questions: remove the Release guard row from "With an issue" and add a Resolved row linking #392. Update the "Non-blocking" list under Merge order to reference the implementation issue.
- Spawn the implementation issue under #364. It blocks no other sub-issue, but it must merge no later than any sub-issue that adds `sources` to `INCLUDES`.

## Benefits
- Closes the last gap that lets vendor files reach a release: a file under `commands/vendor/` that someone force-tracks by mistake would otherwise ship and be loaded as a module by every user.
- Keeps user modules and private source caches out of public releases, whatever changes later in `INCLUDES` or `.gitignore`.
- Costs almost nothing, and follows the precedent of the existing `guard_sensitive_files`.
