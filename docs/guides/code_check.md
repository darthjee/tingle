# `tingle code_check`

Code evaluation checks, grouped as subcommands.

## What it does

`tingle code_check` groups tools that look at a codebase and report on it.
Each check is a subcommand with its own options and its own guide. The
subcommands share one configuration file and one exit-code convention, so
they behave the same way in scripts and CI jobs.

## Usage

```
tingle code_check <subcommand> [options]
```

The subcommand comes first; its options follow it.

## Subcommands

| Subcommand | Description |
|---|---|
| [`file_size`](code_check/file_size.md) | Token efficiency triage: file size analysis. |
| [`rubycritic`](code_check/rubycritic.md) | Ruby code complexity via RubyCritic (Docker). |
| [`js_complexity`](code_check/js_complexity.md) | JavaScript/TypeScript code complexity via FTA (Docker). |
| [`php_complexity`](code_check/php_complexity.md) | PHP code complexity via PDepend (Docker). |

Subcommand names are exact: `file_size`, `rubycritic`, `js_complexity` and
`php_complexity` work, `file-size`, `FILE_SIZE`, `RubyCritic`,
`js-complexity` and `php-complexity` do not.

## Help

| Command | What it shows |
|---|---|
| `tingle code_check` | The list of subcommands. |
| `tingle code_check -h` or `tingle code_check --help` | The list of subcommands. |
| `tingle code_check -h <subcommand>` | The help of that subcommand. |
| `tingle code_check <subcommand> --help` | The help of that subcommand. |

These all exit with status `0`.

An unknown subcommand is an error, and so is an option given before the
subcommand. In both cases tingle prints an error and the list of
subcommands, then exits with status `1`:

```
$ tingle code_check nope
Error: unknown subcommand 'nope'

$ tingle code_check --top 5 file_size .
Error: expected a subcommand before options (got '--top')
```

## Configuration file

The `file_size`, `rubycritic`, `js_complexity` and `php_complexity`
subcommands read defaults from the same file:

```
~/.tingle/code_check/config.json
```

The file holds a JSON object with one top-level section per subcommand.
Each subcommand reads only its own section and ignores the others. The keys
of each section are documented on the subcommand's page.

| Subcommand | Section | Keys |
|---|---|---|
| `file_size` | `file_size` | [Configuration file](code_check/file_size.md#configuration-file) |
| `rubycritic` | `rubycritic` | [Configuration file](code_check/rubycritic.md#configuration-file) |
| `js_complexity` | `js_complexity` | [Configuration file](code_check/js_complexity.md#configuration-file) |
| `php_complexity` | `php_complexity` | [Configuration file](code_check/php_complexity.md#configuration-file) |

For example:

```json
{
  "file_size": {
    "warn": 200,
    "fail_on": "error"
  },
  "rubycritic": {
    "top": 20,
    "fail_on": "error"
  },
  "js_complexity": {
    "warn": 40,
    "exclude": ["generated"],
    "fail_on": "error"
  },
  "php_complexity": {
    "warn": 25,
    "ignore": ["tests/**"],
    "fail_on": "error"
  }
}
```

Options given on the command line win over the config file. Each
subcommand also accepts `--no-config` to ignore the file for one run.

## Exit status

Every subcommand uses the same exit codes:

| Status | Meaning |
|---|---|
| `0` | Success, or the check gate passed or was not requested |
| `1` | Usage or configuration error (unknown subcommand or option, invalid value, invalid config file, ...) |
| `2` | The check gate failed (`--fail-on`) |

## Migrating from `check_file_size`

`tingle check_file_size` was renamed to `tingle code_check file_size` in
0.5.0. The old name and its `check_file_size` config section were deprecated
since then and removed after 0.9.0.

Calling the old name now fails like any unknown command: tingle prints this
error on stderr, followed by the list of commands, and exits with status
`1`:

```
Error: command 'check_file_size' not found.
```

Update your scripts and CI jobs to call `tingle code_check file_size`
instead:

```
# Before
tingle check_file_size --fail-on error .

# After
tingle code_check file_size --fail-on error .
```

In `~/.tingle/code_check/config.json`, a `check_file_size` section is no
longer read, and nothing is printed about it. Rename the key to `file_size`
to keep its options. See
[Leftover `check_file_size` section](code_check/file_size.md#leftover-check_file_size-section)
for details.

## Quick help

For a short summary of the command and its subcommands, run:

```
tingle --help code_check
```
