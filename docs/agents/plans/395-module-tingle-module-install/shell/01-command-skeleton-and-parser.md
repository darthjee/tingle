# Command skeleton and install parser

Create `shell/module/main.sh`, following the flow-verb dispatcher of `shell/linux/main.sh` (`set -euo pipefail`, `SCRIPT_DIR`, a header comment with usage and dependencies). `complete` runs `exec completion.sh "$@"`. `run` runs the parser below, which lives in `main.sh` itself as the spec requires ("main.sh … owns all CLI parsing, usage text and usage errors").

Subcommand level (README *Usage errors and help*):

- no argument: `tingle module: missing subcommand`, then the full usage block, on stderr, exit 2;
- `--help` as the first word: the full usage block (one line per subcommand with a short description; only `install` for now) on stdout, exit 0;
- `install`: go to the install parser;
- anything else (including `help`, `list` and `remove` for now): `tingle module: unknown subcommand '<x>'` (sanitized), then the full usage block, on stderr, exit 2.

`install` parser (module-install *Usage*, README *Flag syntax*):

1. First pass: if `--help` appears anywhere before `--`, print the `install` usage lines and one line per flag on stdout, and exit 0. Nothing else is validated.
2. Second pass, left to right. `--check`, `--replace` and `--force` set flags (a repeat is idempotent). `--path <v>` takes the next word as its value, even an empty one or one starting with `-`. With no next word, the error is `missing <dir>`. A second `--path` with a **different** value is `unexpected argument '<v>'`, and the same value again is accepted. `--` ends option parsing. Any other word starting with `--` (before `--`) is `unknown option '<x>'`. Every other word is a positional.
3. Then, in this order: a positional while `--path` is set is `unexpected argument '<x>'`. A positional with no `--path` is `install by name is not supported yet` (a URL included). Two or more positionals with no `--path` give `unexpected argument '<second>'`, which still wins over the name error, so `install a b` matches the spec table. No `--path` and no positional is `missing <dir>`. `--force` without `--replace` is `--force requires --replace`.
4. On a valid call: `exec "$SCRIPT_DIR/executor.sh" install <check> <replace> <force> "<dir>"`.

Every usage error prints `tingle module install: <message>` then the `install` usage lines (`usage: tingle module install [--check] [--replace [--force]] --path <dir>`) on stderr, and exits 2. Add a local `sanitize` function, a copy of `module_sanitize` from `install/module.sh` with a comment saying that the two must stay equal, and pass every echoed word through it. Short flags such as `-x` are not flags: since no short forms exist, treat any word starting with a single `-` as a positional, except `--` and `--*`.

Make `main.sh` executable (mode 755), like the other entrypoints.

## Files to Change
- `shell/module/main.sh` (new): the dispatcher, the usage texts, the subcommand level, the `install` parser and the sanitize helper.
