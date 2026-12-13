"""Help, verbs, dispatch and ``resolve`` (module.md "Loader"), and the integrity record.

The byte-for-byte checks run the hub as it was before module support
(``fixtures/tingle_before_modules``) on the same core maps as the hub under test.
"""

import os
import shutil
from pathlib import Path

import pytest

from tests.shell.support.modules import core_command_names, map_path

BEFORE_MODULES = Path(__file__).parent / "fixtures" / "tingle_before_modules"
USAGE = "Usage: tingle <command> [args...]\n\n"


def entry(name, short_help):
    """Return one line of the command list, in the hub's ``"  %-13s %s"`` format."""
    return f"  {name:<13} {short_help}\n"


def warning(root, name, reason):
    """Return the loader's warning line for the vendor map ``name``."""
    return f"Warning: skipping command map '{map_path(root, name)}': {reason}.\n"


def snapshot(root):
    """Return every path under ``root`` with its size and modification time."""
    found = {}
    for folder, dirs, files in os.walk(root):
        for name in dirs + files:
            path = Path(folder) / name
            info = path.lstat()
            found[str(path.relative_to(root))] = (info.st_size, info.st_mtime_ns)
    return found


@pytest.fixture
def core(tingle_env):
    """The core command names of the copied root, in registration order."""
    names = core_command_names(tingle_env.root)
    assert names
    return names


@pytest.fixture
def old_root(tingle_env):
    """A root whose ``bin/tingle`` is the hub before module support, with the same core maps."""
    root = tingle_env.tmp / "before_modules"
    (root / "bin").mkdir(parents=True)
    shutil.copy(BEFORE_MODULES, root / "bin" / "tingle")
    (root / "bin" / "tingle").chmod(0o755)
    shutil.copytree(tingle_env.root / "commands", root / "commands")
    return root


# --- help ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        pytest.param([], id="no-argument"),
        pytest.param(["help"], id="help"),
        pytest.param(["--help"], id="--help"),
        pytest.param(["no-such-command"], id="not-found"),
        pytest.param(["--help", "no-such-command"], id="help-not-found"),
        pytest.param(["resolve", "no-such-command"], id="resolve-not-found"),
    ],
)
def test_help_without_vendor_map_is_unchanged(run_tingle, old_root, tingle_env, args):
    """With no vendor map, help and the "not found" list are byte-for-byte as before modules."""
    assert not (tingle_env.root / "commands" / "vendor").exists()

    before = run_tingle(args, root=old_root)
    after = run_tingle(args)

    assert (after.code, after.stdout, after.stderr) == (before.code, before.stdout, before.stderr)


def test_help_of_every_core_command_is_unchanged(run_tingle, old_root, core):
    """``--help <cmd>`` prints each core command's ``long_help`` as before modules."""
    for name in core:
        before = run_tingle(["--help", name], root=old_root)
        after = run_tingle(["--help", name])
        assert (after.code, after.stdout, after.stderr) == (0, before.stdout, ""), name


def test_help_with_a_vendor_map_lists_modules_after_core(run_tingle, make_module, old_root):
    """Vendor commands are listed under ``Modules:`` after one blank line, below ``Commands:``."""
    core_help = run_tingle(["--help"], root=old_root).stdout
    make_module("hello", {"hello": {"short_help": "Say hello"}, "hi": {}})
    make_module("verylongmodule", {"a-very-long-command-name": {"short_help": "Long"}})
    modules = (
        "\nModules:\n"
        + entry("hello", "Say hello")
        + entry("hi", "hi from hello")
        + entry("a-very-long-command-name", "Long")
    )

    result = run_tingle(["--help"])

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout == core_help + modules
    assert result.stdout.startswith(USAGE + "Commands:\n")
    assert "  a-very-long-command-name Long\n" in result.stdout


@pytest.mark.parametrize("args", [[], ["help"]])
def test_general_help_forms_show_modules(run_tingle, make_module, args):
    """No argument and ``help`` print the same help as ``--help``."""
    make_module("hello")

    assert run_tingle(args).stdout == run_tingle(["--help"]).stdout


def test_command_not_found_uses_the_same_layout(run_tingle, make_module, old_root):
    """The "command not found" error prints the ``Commands:`` and ``Modules:`` sections."""
    core_list = run_tingle(["no-such-command"], root=old_root).stderr
    make_module("hello")

    result = run_tingle(["no-such-command"])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == core_list + "\nModules:\n" + entry("hello", "hello from hello")
    assert result.stderr.startswith("Error: command 'no-such-command' not found.\nCommands:\n")


def test_long_help_keeps_newlines_and_tabs(run_tingle, make_module, write_map):
    """``--help <cmd>`` prints a ``long_help`` with its newlines and tabs unchanged."""
    text = "Usage: hello [name]\n\n\tname\tWho to greet.\n  indented\ttail"
    make_module("hello", {"hello": {"long_help": text}})
    write_map("extra", {"extra": {"path": "extra.sh", "long_help": text}}, core=True)

    for name in ("hello", "extra"):
        result = run_tingle(["--help", name])
        assert result.code == 0
        assert result.stderr == ""
        assert result.stdout == text + "\n"


def test_missing_help_texts_read_no_description(run_tingle, make_module):
    """A vendor command without ``short_help`` or ``long_help`` shows ``(no description)``."""
    make_module("hello", {"hello": {"short_help": ""}})

    assert entry("hello", "(no description)") in run_tingle(["--help"]).stdout
    assert run_tingle(["--help", "hello"]).stdout == "(no description)\n"


# --- commands -----------------------------------------------------------------


def test_commands_lists_core_then_vendor_names(run_tingle, make_module, write_map, core):
    """``commands``: core then vendor names, in registration order, one per line."""
    make_module("zeta", ["zeta"])
    make_module("alpha", ["alpha-b", "alpha-a"])
    write_map("broken", "not json")

    result = run_tingle(["commands"])

    assert result.code == 0
    assert result.stdout == "\n".join([*core, "alpha-b", "alpha-a", "zeta"]) + "\n"
    assert result.stderr.startswith("Warning: skipping command map ")


@pytest.mark.parametrize("vendor", [False, True], ids=["core-only", "with-vendor"])
def test_commands_verb_is_absent_from_help(run_tingle, make_module, vendor):
    """Neither ``commands`` nor ``--status`` appears in general help."""
    if vendor:
        make_module("hello")

    help_text = run_tingle(["--help"]).stdout
    listed = [line.split()[0] for line in help_text.splitlines() if line.startswith("  ")]

    assert listed
    assert "commands" not in listed
    assert "resolve" not in listed
    assert "--status" not in help_text


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["commands", "foo"], id="commands-foo"),
        pytest.param(["commands", "--status", "foo"], id="status-foo"),
        pytest.param(["commands", "foo", "--status"], id="foo-status"),
        pytest.param(["--help", "commands"], id="help-commands"),
    ],
)
def test_other_commands_forms_fall_through_to_lookup(run_tingle, make_module, args):
    """``commands foo`` and ``commands --status foo`` are looked up as a command: not found."""
    make_module("hello")

    result = run_tingle(args)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.startswith("Error: command 'commands' not found.\nCommands:\n")


# --- commands --status --------------------------------------------------------


def status(result):
    """Return the ``commands --status`` records, each split on tabs."""
    return [line.split("\t") for line in result.stdout.splitlines()]


def test_status_lists_registered_vendor_commands_only(run_tingle, make_module):
    """A registered vendor map: one ``command`` record per command, none for a core command."""
    make_module("hello", {"hello": {"short_help": "Say hello"}, "hi": {"short_help": ""}})

    result = run_tingle(["commands", "--status"])

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout == (
        "command\thello\thello\tSay hello\ncommand\thello\thi\t(no description)\n"
    )


def test_status_without_vendor_map_is_empty(run_tingle):
    """Core commands only: no record at all."""
    result = run_tingle(["commands", "--status"])

    assert (result.code, result.stdout, result.stderr) == (0, "", "")


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        pytest.param("{nope", "not a valid command map", id="not-a-valid-command-map"),
        pytest.param(
            {"Bad": {"path": "vendor/mod/main.sh"}},
            "invalid or reserved command name 'Bad'",
            id="invalid-command-name",
        ),
        pytest.param(
            {"resolve": {"path": "vendor/mod/main.sh"}},
            "invalid or reserved command name 'resolve'",
            id="reserved-command-name",
        ),
        pytest.param(
            {"install": {"path": "vendor/mod/main.sh"}},
            "redefines core command 'install'",
            id="redefines-core-command",
        ),
        pytest.param(
            {"hello": {"path": "vendor/mod/main.sh"}},
            "redefines module command 'hello'",
            id="redefines-module-command",
        ),
        pytest.param(
            {"fine": {"path": "vendor/mod/x.sh"}, "esc": {"path": "vendor/other/x.sh"}},
            "unsafe path for 'esc'",
            id="unsafe-path",
        ),
        pytest.param({}, "declares no commands", id="declares-no-commands"),
    ],
)
def test_status_records_each_skip_reason(
    run_tingle, make_module, write_map, tingle_env, data, reason
):
    """A skipped map: one ``skipped`` record with the reason exactly as warned, no command."""
    make_module("hello")
    write_map("mod", data)

    result = run_tingle(["commands", "--status"])

    assert result.code == 0
    assert status(result) == [
        ["command", "hello", "hello", "hello from hello"],
        ["skipped", "mod", reason],
    ]
    assert result.stderr == warning(tingle_env.root, "mod", reason)
    assert "install" in run_tingle(["commands"]).stdout.split()


@pytest.mark.parametrize(
    ("name", "stem"),
    [
        pytest.param("Bad", "Bad", id="upper-case"),
        pytest.param("x\nevil", "x?evil", id="newline"),
        pytest.param("tab\there", "tab?here", id="tab"),
        pytest.param("esc\x1bname", "esc?name", id="escape"),
    ],
)
def test_status_records_an_invalid_file_name(run_tingle, write_map, tingle_env, name, stem):
    """An invalid file name: one ``skipped`` record with the sanitized stem."""
    write_map(name, {"fine": {"path": f"vendor/{name}/main.sh"}})
    shown = str(map_path(tingle_env.root, stem))

    result = run_tingle(["commands", "--status"])

    assert result.code == 0
    assert result.stdout == f"skipped\t{stem}\tmodule name '{stem}' is not valid\n"
    assert result.stderr == (
        f"Warning: skipping command map '{shown}': module name '{stem}' is not valid.\n"
    )


def test_status_of_two_colliding_vendor_maps(run_tingle, make_module):
    """Two maps: the first keeps its ``command`` records, the second yields one ``skipped``."""
    make_module("alpha", ["shared", "alpha"])
    make_module("beta", ["beta", "shared"])

    result = run_tingle(["commands", "--status"])

    assert result.code == 0
    assert status(result) == [
        ["command", "alpha", "shared", "shared from alpha"],
        ["command", "alpha", "alpha", "alpha from alpha"],
        ["skipped", "beta", "redefines module command 'shared'"],
    ]


def test_status_of_a_map_colliding_with_core(run_tingle, make_module, core):
    """A core name: the core command has no record, the vendor map one ``skipped`` record."""
    make_module("hello")
    make_module("clash", ["fine", core[0]])

    result = run_tingle(["commands", "--status"])

    assert status(result) == [
        ["command", "hello", "hello", "hello from hello"],
        ["skipped", "clash", f"redefines core command '{core[0]}'"],
    ]


def test_status_short_help_with_tab_and_newline_is_one_record(run_tingle, make_module):
    """A ``short_help`` holding a tab and a newline yields exactly one record, with ``?``."""
    make_module("hello", {"hello": {"short_help": "a\tb\nc"}})

    result = run_tingle(["commands", "--status"])

    assert result.stdout == "command\thello\thello\ta?b?c\n"


def test_status_stdout_holds_only_records(run_tingle, make_module, write_map, tingle_env):
    """Records on stdout, warnings on stderr, exit 0 with bad maps present."""
    make_module("hello")
    write_map("Bad", "{}")
    write_map("broken", "{")
    write_map("empty", {})

    result = run_tingle(["commands", "--status"])

    assert result.code == 0
    assert status(result) == [
        ["command", "hello", "hello", "hello from hello"],
        ["skipped", "Bad", "module name 'Bad' is not valid"],
        ["skipped", "broken", "not a valid command map"],
        ["skipped", "empty", "declares no commands"],
    ]
    assert all(record[0] in ("command", "skipped") for record in status(result))
    assert result.stderr == (
        f"Warning: skipping command map '{map_path(tingle_env.root, 'Bad')}': "
        "module name 'Bad' is not valid.\n"
        + warning(tingle_env.root, "broken", "not a valid command map")
        + warning(tingle_env.root, "empty", "declares no commands")
    )


# --- resolve and dispatch -----------------------------------------------------


def test_resolve_vendor_command_prints_absolute_path_inside_root(
    run_tingle, make_module, tingle_env
):
    """``resolve`` on a vendor command prints an absolute path inside the install root."""
    module = make_module("hello")

    result = run_tingle(["resolve", "hello"])

    assert result.code == 0
    assert result.stderr == ""
    resolved = Path(result.stdout.rstrip("\n"))
    assert result.stdout == f"{module.entrypoint('hello')}\n"
    assert resolved.is_absolute()
    assert resolved.is_relative_to(tingle_env.root / "vendor" / "hello")


def test_resolve_skipped_vendor_command_is_not_found(run_tingle, write_map):
    """A command of a skipped map resolves to "command not found"."""
    write_map("mod", {"good": {"path": "vendor/mod/x.sh"}, "bad": {"path": "/etc/x"}})

    result = run_tingle(["resolve", "good"])

    assert result.code == 1
    assert result.stdout == ""
    assert "Error: command 'good' not found." in result.stderr


def test_vendor_command_runs_with_run_prepended(run_tingle, make_module):
    """A vendor command gets ``run`` first, then its arguments unchanged."""
    make_module("hello")
    args = ["a b", "", "*", "--help", "x\ny", "-n", "$HOME", "é"]

    result = run_tingle(["hello", *args])

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout == "".join(f"arg:{arg}\n" for arg in ["run", *args])


@pytest.mark.parametrize("code", [0, 1, 3, 42, 255])
def test_vendor_command_exit_status_is_the_hubs(run_tingle, make_module, tingle_env, code):
    """``tingle <cmd>`` exits with the vendor command's status and creates no file in the root."""
    make_module("hello", status=code)
    before = snapshot(tingle_env.root)

    result = run_tingle(["hello", "x"])

    assert result.code == code
    assert result.stdout == "arg:run\narg:x\n"
    assert snapshot(tingle_env.root) == before


def test_vendor_command_with_missing_path(run_tingle, make_module):
    """A missing ``path`` is registered; running it exits non-zero and stderr names it.

    The status (126 or 127) depends on the bash version, so it is not pinned.
    """
    module = make_module("hello", missing=("hello",))

    assert "hello" in run_tingle(["commands"]).stdout.split()
    result = run_tingle(["hello"])

    assert result.code != 0
    assert result.stdout == ""
    assert str(module.entrypoint("hello")) in result.stderr


# --- integrity record ---------------------------------------------------------


def surface(run_tingle, complete):
    """Return what dispatch, ``--help``, ``resolve`` and completion show for ``hello``."""
    outcomes = [
        run_tingle(["hello", "a"]),
        run_tingle(["--help"]),
        run_tingle(["--help", "hello"]),
        run_tingle(["resolve", "hello"]),
        run_tingle(["commands", "--status"]),
    ]
    return [(r.code, r.stdout, r.stderr) for r in outcomes] + [complete("")]


@pytest.mark.parametrize("damage", ["delete", "corrupt", "empty", "fifo", "unreadable"])
def test_integrity_record_is_never_read(run_tingle, make_module, complete, counting_jq, damage):
    """Deleting or corrupting ``.tingle-integrity.json`` changes nothing.

    A FIFO would block any reader, so the loader, help and completion never open it.
    """
    module = make_module("hello", integrity={"files": {"hello/main.sh": "0" * 64}})
    record = module.folder / ".tingle-integrity.json"
    baseline = surface(run_tingle, complete)

    record.unlink()
    if damage == "corrupt":
        record.write_text('{"files": {"hello/main.sh": ')
    elif damage == "empty":
        record.write_text("")
    elif damage == "fifo":
        os.mkfifo(record)
    elif damage == "unreadable":
        record.write_text("{}")
        record.chmod(0)
    counting_jq.reset()

    assert surface(run_tingle, complete) == baseline
    assert baseline[0][:2] == (0, "arg:run\narg:a\n")
    assert all(".tingle-integrity" not in " ".join(call) for call in counting_jq.calls())
