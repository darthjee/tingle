# Issue: module: open question — CLI surface details

## Description
Resolve a group of related open questions of the module design (parent #364): **CLI surface details**.

The remaining details of the command-line surface: hub verbs used as module names, exit statuses and usage output, and completion for `tingle module`. What `tingle module` offers beyond `list`, `install` and `remove` is a separate question (#381).

The questions, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| Hub verbs as module names | Is a module name that equals a hub verb (`help`, `resolve`, `commands`) refused at install? | naming, install guard chain |
| Exit codes and usage | Which non-zero statuses do `tingle module` and the install guard chain use, and what are the output and status of a missing argument, an unknown subcommand, no subcommand and `--help`? | exit codes, `list`, `install`, `remove` |
| `tingle module` completion | Does `tingle module` ship a `completion.sh`, and what does it suggest? | `list`, `install`, `remove` |

The specs written by #367 under `docs/agents/specs/module/` list these questions as unresolved in the `README.md` `## Open questions` section, and mark them inline with `> **Open question:**` wherever a spec depends on them.

Depends on #367.

## Problem
Until these questions are answered, the parts of the specs that depend on them stay unsettled. They block the implementation of the install guard chain, `tingle module install`, `tingle module list` and `tingle module remove`.

## Expected Behavior
- Each question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: each answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and its `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If an answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If an answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

## Solution

Each answer below becomes normative text in `docs/agents/specs/module/`. The
alternatives considered and the reason for each choice are recorded so the
spec update can carry them.

### 1. Hub verbs as module names

**Refused at install.** Check 3 ("Reserved module name") becomes: the module
name is a core command name **or a hub verb** (`help`, `resolve`, `commands`).

- The hub verbs are a fixed list, as in `command_name_is_valid`. The core set
  stays runtime-derived.
- Install-only, like the core-name rule today. The loader does not skip a
  vendor map whose file name is a hub verb. Such a map can only appear when
  placed by hand, and its command names are still checked.
- Same refusal text family as check 3: `module name '<name>' is reserved`.

| Alternative | Why not |
|---|---|
| Allow it | No dispatch conflict, because module names are not dispatched. But `tingle module show help` next to `tingle help` reads as an alias, and a module conventionally ships a command of its own name, which `command_name_is_valid` would then refuse anyway. |
| Encode it in `module_name_is_valid` | The pattern check would then hold a word list, and the loader would start skipping such maps, which is a new loader rule for no gain. |

### 2. Exit statuses

| Status | Meaning |
|---|---|
| 0 | Success, `--help`, and every case the exit-code table already lists as 0. |
| 1 | Any refusal or failure: every guard-chain check (0 to 11 and 2a), the drift guard, the lock being held, an unknown or invalid name for `remove`, `check` and `show`, drift found by `check`, a failed fetch, a failed write. |
| 2 | Usage error, detected by `shell/module/main.sh` before anything else runs (see §3). |

- `module_install_main` and `module_remove_main` exit only 0 or 1. Usage errors
  never reach them.
- `--check` keeps returning the status the real run would have had: 0 or 1,
  or 2 for a usage error.
- `tingle module check` uses one non-zero status (1) for drift, a missing or
  corrupt record and an unknown name alike.

| Alternative | Why not |
|---|---|
| 1 for everything, as `tingle update` and `tingle linux` do | Scripts could not tell "I called it wrong" from "tingle refused". `tingle module` is the first command designed for scripted use (`--replace` idempotent, no prompts), so the distinction matters. |
| Distinct codes per refusal (drift, lock, collision, …) | No consumer needs them. `--check` and the stderr text already say which check failed. The codes would become a frozen contract for every future check. Deferred, not reserved. |

Status 2 for usage errors matches the argparse-based Python commands and the
POSIX convention. `tingle update` and `tingle linux` keep their current 1 (see
§7).

### 3. Usage output

All parsing and usage text live in `shell/module/main.sh` (it already owns
"CLI parsing, usage text and its messages", install-guard.md). Messages follow
`tingle update`'s form: `tingle module[ <sub>]: <message>`, then the relevant
`usage:` lines, all on stderr.

| Invocation | Output | Status |
|---|---|---|
| `tingle module` (no subcommand) | `tingle module: missing subcommand`, then the full usage block, on stderr | 2 |
| `tingle module <unknown>` | `tingle module: unknown subcommand '<x>'`, then the full usage block, on stderr | 2 |
| `tingle module <sub> --<unknown>` | `tingle module <sub>: unknown option '<x>'`, then `<sub>`'s usage lines, on stderr | 2 |
| Missing required argument (`remove`, `show`, `install` with neither `--path` nor a name, `--path` with no value) | `tingle module <sub>: missing <what>`, then `<sub>`'s usage lines, on stderr | 2 |
| Unexpected extra positional (`list x`, `remove a b`, `show a b`, `install a b`, `install --path d a`) | `tingle module <sub>: unexpected argument '<x>'`, then `<sub>`'s usage lines, on stderr | 2 |
| Invalid flag combination (`install --force` without `--replace`) | `tingle module install: --force requires --replace`, then usage, on stderr | 2 |
| First version: `install <name>` before catalog support | `install by name is not supported yet` on stderr | 2 |
| `tingle module --help` | Full usage block, one line per subcommand with a short description, on stdout | 0 |
| `tingle module <sub> --help` | `<sub>`'s usage lines and one line per flag, on stdout | 0 |
| `tingle --help module` | The hub's `long_help` for `module`, unchanged hub behaviour | 0 |

- `--help` wins: if it appears anywhere before `--`, help is printed and nothing
  else is validated or run. After `--` it is a positional argument.
- `tingle module help` is **not** a subcommand. It is an unknown subcommand
  (status 2), because the surface allows no aliases (#381).
- An invalid module name given to `remove`, `check` or `show` is a refusal (1),
  not a usage error: the argument is well-formed CLI-wise. This is unchanged
  from the exit-code table.
- Any user-supplied word echoed in a message (`<x>`) has its control characters
  replaced with `?`, per
  [Untrusted text on the terminal](../specs/module/README.md#untrusted-text-on-the-terminal).
- The exact wording of help descriptions is left to the implementation. The
  stream, status and structure above are normative.

| Alternative | Why not |
|---|---|
| Bare `tingle module` prints help and exits 0, like bare `tingle` | A script with an empty variable (`tingle module $action`) would succeed silently. The hub is the interactive entry point, and `tingle module` is a management command. |
| `tingle module help` as a synonym of `--help` | Contradicts the no-aliases rule of #381. |

### 4. `tingle module` completion

**Ships `shell/module/completion.sh`**, following the `complete` flow verb
protocol of `shell/linux/completion.sh`: only committed words are inspected, no
strict parsing, always exit 0.

| Position | Suggestions |
|---|---|
| No committed word | the subcommands: `list install remove check show refresh source` |
| `install` | `--check`, `--replace`, `--path`, and `--force` only once `--replace` is committed. A flag already committed is not offered again. No module names. |
| `install … --path` | `__tingle_files__` (native file and folder completion) |
| `remove` | `--check`, `--force` (not repeated), and installed module names |
| `check` | installed module names, minus those already committed |
| `show` | installed module names |
| `source` | `list add remove` |
| `list`, `refresh`, after `--`, any other position | nothing |

**Installed module names** come from the file names of
`commands/vendor/*.json` and the folder names of `vendor/*/`. Their union
covers orphan halves, which `remove` cleans. Each name is kept only if it
passes `module_name_is_valid`, which excludes `.tingle-*` staging entries and
any control character, and the list is sorted with `LC_ALL=C`. No file is read
or parsed.

- Catalog names for `install` and `show`, and source names for `refresh`, are
  **explicitly deferred**: the catalog and source formats belong to
  #400 and #401, and the existing rule that completion never reads `sources/`
  or the cache stands. #400 and #401 may extend `completion.sh` when they land.
- `--help` is not offered, as in `linux`'s completion.

| Alternative | Why not |
|---|---|
| No `completion.sh` (native file completion everywhere) | `tingle module <TAB>` would list files of the current folder, which is wrong at every position except after `--path`. |
| Read each map with `jq` to list names | Slower, runs `jq` on hand-placeable files at every TAB, and still could not offer more than the file name gives. |

### 5. Scope boundaries

- This issue changes only `docs/agents/specs/module/`, as stated.
- **No new implementation issue is spawned.** Every answer lands in work an
  existing sub-issue of #364 already owns, through the spec it implements:
  - check 3's hub-verb rule: `install-guard.md` → #395;
  - `shell/module/main.sh` parsing, usage text, the exit statuses, and the
    creation of `completion.sh` with the subcommand level and the `install`
    rows: `module-install.md` → #395, which creates the `module` command tree;
  - each later subcommand adds its own usage lines, help line and completion
    row: `list` #396, `remove` #397, `check` #414, `show` #415, `refresh` #401,
    `source` #400.
- Spec files touched: `README.md` (Naming, Exit codes, Flag syntax, Open
  questions → Resolved), `install-guard.md` (check 3), `module-install.md`,
  `module-list.md`, `module-remove.md` (Usage and Completion sections, open
  question markers removed). The `check` and `show` sections of `README.md`
  get their completion rows.

### 6. Edge cases

Covered in §3 and §4. In addition:

- `--` ends option parsing for parsing and completion alike. `remove -- --x`
  is a refusal (1, invalid name), not a usage error.
- Repeated flags stay accepted and idempotent (#381). A repeated `--path` with
  two different values is an unexpected argument (2).
- `--help` combined with an unknown flag or a missing argument still prints
  help and exits 0.
- Completion with an absent `commands/vendor/` or `vendor/` offers no names, and
  prints no error.

### 7. Backward compatibility

- `tingle module` is new, so nothing existing changes. The hub, `tingle update`,
  `tingle linux` and the Python commands keep their statuses.
- Usage status 2 makes `tingle module` differ from `tingle update` and
  `tingle linux` (1). That is accepted, and those commands are not changed here.
  Aligning them would be a separate, user-visible change, not part of #364.
- The new check 3 rule refuses no module that exists today: none is installable
  yet.

### 8. Testing strategy

All tests use the shell test harness (pytest driving bash,
`python/tests/shell/`, #382/#421), in both the bash 5 and bash 3.2 lanes:

- one test per row of the §3 table, asserting status, stream and the first
  line of the message;
- `--help` precedence, and `--help` after `--`;
- check 3 refuses `help`, `resolve` and `commands` as module names (with
  `--check` too);
- completion: each §4 row, called as `main.sh complete <words…> <cur>`,
  including orphan halves, `.tingle-*` entries hidden, invalid names hidden,
  missing vendor folders, and exit 0 in every case;
- a control character in an unknown subcommand or option is printed as `?`.

### 9. Performance and security

- Completion only globs two folders: no `jq`, no hashing, no lock, no network,
  no catalog or `sources/` read, and no module code run. It stays within the
  "completion never runs module code" rule of the loader spec.
- Names offered by completion pass `module_name_is_valid`, so no control
  character from a hand-made file name reaches the terminal.
- Usage messages sanitise echoed user input (§3).
- Usage errors are detected before `install/module.sh` is sourced, so a
  malformed call never takes the lock or touches the install root.

### Out of scope
- Any code change.
- The other open questions, each of which is tracked by its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.
