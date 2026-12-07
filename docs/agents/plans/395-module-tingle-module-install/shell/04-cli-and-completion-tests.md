# CLI and completion tests

Add tests in the shell harness (`python/tests/shell/`, both lanes), using `run_tingle` and the existing `tingle_env` layout fixtures, and `support/completion.py`'s `complete` for completion.

`test_module_cli.py`:

- One test per row of README *Usage errors and help* that applies in this version: no subcommand, an unknown subcommand (`help` and `list` included), an unknown option, a missing `<dir>` (no argument and `--path` with no value), an unexpected argument (`install a b`, `install --path d a`, `--path` repeated with two different values), `--force` without `--replace`, and a bare name or URL (`install by name is not supported yet`). Each asserts status 2, the exact first stderr line, the usage lines after it, empty stdout, nothing written under the root (`tree_state` before and after), and **no lock directory created**.
- `install/module.sh` is never sourced on a usage error. Use a copied root where `install/module.sh` is replaced by a file that writes a marker and exits 1, and assert the marker is absent.
- `--help` cases: `tingle module --help` and `tingle module install --help` print on stdout and exit 0. `--help` combined with an unknown flag, with a missing argument, or after other flags still prints help with exit 0. `install -- --help` is a bare name, so exit 2.
- A control character in an unknown subcommand and in an unknown option is printed as `?`.
- Repeated flags (`--replace --replace`) and the same `--path` value twice are accepted (no usage error).
- `tingle --help module` prints the hub's `long_help` (the hub's behaviour is unchanged).

`test_module_completion.py`: each row of the completion table in [03](03-completion.md) (no committed word; after `install`; `--force` only after `--replace`; no repeated flag; `__tingle_files__` after `--path`; nothing after `--` and at any other position), and exit 0 in every case.

Update existing tests that hard-code the core command list or the `tingle --help` output now that `module` is a core command (see shell.md Notes), and extend `support/install.py` with the usage texts.

## Files to Change
- `python/tests/shell/test_module_cli.py` (new): parsing, usage errors and help.
- `python/tests/shell/test_module_completion.py` (new): completion rows.
- `python/tests/shell/support/install.py`: the usage lines and usage-error helpers.
- `python/tests/shell/test_completion.py`, `python/tests/shell/test_loader_surface.py` (only if they hard-code the core list or the help output): `module` added.
