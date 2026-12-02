# Issue: module: open question — module compatibility with tingle versions

## Description
Resolve one of the open questions of the module design (parent #364): **compatibility**.

Whether a module declares a minimum tingle version, who validates the declaration, and what happens when it is violated at load time.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the loader (`register_vendor_map`), `tingle module install` and module metadata.

## Expected Behavior
- The question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- The answer needs code. It is implemented by #424 (a sub-issue of #364). This issue changes only the specs: `README.md` (Layout/Metadata, Backward compatibility, Alternatives considered, Open questions → Resolved), `loader.md`, `install-guard.md` (a new guard) and `module-list.md` (new findings).

## Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution

### Context

- The installed tingle knows its own version: `<root>/tingle.json` → `"version"`, written by `install/installer.sh`. It may be `"unknown"` (no `TINGLE_VERSION` at install), and a git checkout has no `tingle.json` at all.
- Unlike runtime dependencies (#374) and Docker images (#375), this is a fact tingle can check reliably. The module contract (map format, flow verbs, `module.json`, the `.tingle-` reserved names) is the thing that grows between releases, and only tingle knows which release it is.

### Declaration

- A module **may** declare a minimum tingle version in `vendor/<name>/module.json` (in the source tree: `module.json` at the root), as an optional key `min_tingle_version`.
- The value is a plain `X.Y.Z` string (`^[0-9]+\.[0-9]+\.[0-9]+$`): no `v` prefix, no range operators, no pre-release or build suffix. This matches the release tag format (`install/bootstrap.sh`).
- **Minimum only.** No maximum and no range: tingle promises backward compatibility of the module contract (see Backward compatibility in the specs), and a maximum would lock users out of `tingle update`. A breaking contract change is handled by release notes and a version bump, as for the core split.
- A module without the key is compatible with every tingle version that can load it. This is the default, and it is never a finding.
- It never goes in the command map (the map holds only command names) or in the integrity record (which holds what tingle observed, not what the author declared).

### Who validates, and when

| Where | Behaviour |
|---|---|
| Install guard chain (`install`, `install --replace`, `--check`) | **Validates.** A new check, run right after `module.json`'s `name` is read and before any write. A violation **refuses** the install (non-zero exit, nothing written); with `--replace`, the installed module stays in place. `--check` reports the same refusal. |
| Loader (`bin/tingle`, every invocation) | **Does not validate.** The loader never reads `module.json`: no extra `jq` call per module per invocation, and the loader keeps its one input (the maps). |
| `tingle module list` | **Reports** a finding, `Requires newer tingle`, when the declared minimum is above the installed version (reachable only by downgrading tingle after the install). Exit status stays 0. Remedy: `tingle update`, or install an older version of the module. |
| `tingle module show` (#415) | Shows the declared minimum, if any. |
| `tingle update` | Does nothing: the updater never reads `vendor/` (Updater interaction). A downgrade that breaks a module shows up in `list`. |
| Catalog (#401) | The authoritative check is on the fetched `module.json`. Whether an index entry also carries `min_tingle_version`, so that `install <name>` can choose the newest compatible version without fetching, is an input to #400 (Index versions), not decided here. |

There is **no override flag**: the remedy for a refusal is `tingle update`. `--force` keeps its single meaning, the drift override.

### Messages

- Install refusal: `<name> requires tingle >= <min>; this is tingle <installed>. Run 'tingle update' first.`
- `list` finding: `! requires newer tingle: <min> (installed: <installed>)`.
- The declared value is untrusted text. It is validated against the pattern before it is printed. An invalid value is never echoed raw: it goes through the untrusted-text rules.

### Edge cases

| Case | Behaviour |
|---|---|
| Declared version equals the installed version | Compatible. |
| Numeric comparison | Per component, as integers (`0.10.0` > `0.9.0`). Done in `jq` (`split(".") \| map(tonumber)`, compared as arrays), which already works with the minimum `jq` 1.6. |
| `min_tingle_version` is not a string, or does not match `X.Y.Z` | Install **refuses** (author error, fail loudly). `list` reports `Invalid min_tingle_version`. |
| Installed version unknown (`"unknown"`, no `tingle.json` as in a git checkout, or an unreadable or corrupt `tingle.json`) | The check is **skipped with a warning** on stderr (`cannot check min_tingle_version of <name>: tingle version unknown`), and the install proceeds. `list` reports no finding. This keeps development checkouts usable. Repairing `tingle.json` is `tingle update`'s job, not `install`'s. |
| No `module.json` (a module placed by hand) | No declaration, so no check and no finding. |
| Downgrade to a module-capable release below the minimum | The loader still registers the module. `list` reports it. The module may fail at run time on its own. |
| Downgrade to a release without module support | Unchanged (Downgrading): module commands disappear. |
| A tingle that predates this check | It ignores the key, as long as #391's validation of `module.json` tolerates unknown keys (see Scope). |

### Scope boundaries

- **#391 (Metadata)** owns the `module.json` schema as a whole. This issue fixes only the `min_tingle_version` key: its name, format and semantics. Constraint handed to #391 (agreed): a module-capable tingle must not refuse a `module.json` because it holds a key that tingle does not know, so that modules can adopt new optional keys.
- **#378 (Version visibility)** owns how a user learns versions (`--version` and others). The messages above print the installed version, so this issue does not need `--version`.
- **#403 (Version enforcement)** owns interpreter and library versions. Not covered here.
- **#400** owns whether the index repeats the field (see the table above).

### Alternatives considered

- **No declaration; the module fails on its own (as in #374).** Rejected: unlike a host tool, the tingle version is known to tingle for certain, and a module that relies on a newer contract feature would otherwise install fine and fail in unclear ways later. The cost of the check is one `jq` read at install.
- **Check in the loader at every invocation, and skip the module on a violation.** Rejected: an extra `module.json` read per module on every call, including completion; it couples the loader to `module.json` (#391); and the only way to reach the state after a validated install is a downgrade, which `list` already reports.
- **Warn only at install.** Rejected: the user would end up with a module that is known to be incompatible. A refusal is clearer, and `tingle update` fixes it.
- **A version range or a maximum.** Rejected: see Declaration.
- **Declare it in the command map, or in the index only.** Rejected: the map holds only command names, and an index-only declaration does not cover `--path` installs.
- **An override flag (`--ignore-version`, or reusing `--force`).** Rejected: it adds surface for a case that `tingle update` fixes, and `--force` keeps a single meaning.

### Backward compatibility

- The key is optional and additive, so no existing module breaks.
- The key only protects users on releases that implement the check. A module-capable release without the check would silently ignore it. Tingle releases the module system only once the whole epic (#364) is done, so the check ships **in the first module-capable release**, and no such release ever lacks it.
- `docs/guides/module.md` (#398) documents the key, and the first release that honours it, as part of the stable module format.

### Testing strategy

Both harness lanes (#421: Debian bash 5, Alpine bash 3.2), as install guard chain and `list` tests:

- no key; key equal to, lower than and higher than the installed version; the `0.10.0` vs `0.9.0` trap;
- invalid values: a non-string, `v1.0.0`, `1.0`, `>=1.0.0`, and a value with control characters (check that the message is sanitized);
- installed version `"unknown"`, `tingle.json` missing, and `tingle.json` corrupt: a warning, then the install proceeds;
- `--check` reports the refusal with the same exit status; `--replace` refused leaves the old module untouched and the lock released;
- the `list` finding after `tingle.json`'s version is lowered by hand (simulates a downgrade);
- the loader ignores the key (no extra output, and a module above the minimum still runs).

### Performance & security

- Zero cost per invocation: the loader never reads the key.
- Install and `list` do one `jq` read of `module.json`, which they already open.
- Security: the value is untrusted. It is pattern-validated before it is compared or printed, and never interpolated into a shell command. The check is not a security boundary: an author can lie about it, and the only effect of a lie is a worse error later.

### Implementation follow-up

The answer needs code: a guard chain check (with `--check`), a `list` finding, a `show` field, guide text and tests. The implementation issue is #424, a sub-issue of #364. It depends on #394, #396, #391 (the schema must accept the key) and #421. It does not block the other sub-issues, but it is part of the epic, so it lands before the epic's release.
