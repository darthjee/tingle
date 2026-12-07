"""The guard chain of ``install/module.sh``: check 0, the snapshot and checks 1 to 10.

install-guard "Guard chain" and "Tests" (#385, #386, #387, #388, #389, #390,
#376, #391). Every refusal asserts its exact text (module-install
"Messages") and that nothing was written: the install root is identical
before and after (``tree_state``: every entry with its mode and hash), no
lock is left, and the snapshot's temporary folder is gone.
"""

import json
import os
import re

import pytest

from tests.shell.support.modules import tree_state, write_record
from tests.shell.test_loader_map_reading import CONTROLS, RAW_NUL_PROBES, WRONG_TYPES

PREFIX = "tingle module install: "
LOCK = ".tingle-update.lock"
CONTROL_RE = re.compile(r"[\x00-\x09\x0b-\x1f\x7f\x80-\x9f]")


def msg(text):
    """Return a refusal line: the prefix, then ``text``."""
    return PREFIX + text


def notice(source):
    """Return the trust notice of a ``--path`` install from ``source``."""
    return (
        f"{source} is not maintained by tingle; installing from it means trusting it "
        "to run code as you."
    )


def installed_line(name="hello", commands=None):
    return f"Installed {name} from path (commands: {', '.join(commands or [name])})\n"


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def refused(tingle_env, install_module):
    """Return ``refused(source, *lines, notice_for=..., **request)``.

    Runs the install and asserts a refusal: exit 1, nothing on stdout, stderr
    exactly the trust notice (unless ``notice_for`` is ``None``) then
    ``lines``, and nothing written: the root, ``outside/`` and ``TMPDIR`` are
    as before, and no lock is left.
    """

    def _refused(source, *lines, notice_for="source", **request):
        root = request.pop("root", tingle_env.root)
        had_lock = (root / LOCK).exists()
        before = tree_state(root)
        outside = tree_state(tingle_env.outside)
        result = install_module(source, root=root, **request)
        expected = list(lines)
        if notice_for is not None:
            shown = getattr(source, "path", source) if notice_for == "source" else notice_for
            expected.insert(0, notice(shown))
        assert result.code == 1, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == expected
        assert tree_state(root) == before
        assert tree_state(tingle_env.outside) == outside
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert (root / LOCK).exists() == had_lock
        return result

    return _refused


@pytest.fixture
def installed(tingle_env, install_module):
    """Return ``installed(source, **request)``: assert a successful install, return it."""

    def _installed(source, **request):
        result = install_module(source, **request)
        assert result.code == 0, result.stderr
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not (tingle_env.root / LOCK).exists()
        return result

    return _installed


# --- check 0: the source location ------------------------------------------------


@pytest.mark.parametrize("where", ["root", "vendor-module", "tingle-new", "parent", "symlink"])
def test_source_overlapping_the_root_is_refused(
    tingle_env, make_module, make_source, refused, where
):
    """The root, a folder inside it, a parent of it, or a symlink into it: refused."""
    root = tingle_env.root
    make_module("hello", module_json={"name": "hello"})
    if where == "root":
        source = root
    elif where == "vendor-module":
        source = root / "vendor" / "hello"
    elif where == "tingle-new":
        source = make_source("hello", location=root / "vendor" / ".hello.tingle-new").path
    elif where == "parent":
        source = tingle_env.tmp
    else:
        source = tingle_env.tmp / "link"
        source.symlink_to(root / "vendor" / "hello")

    refused(
        source,
        msg(f"{source} overlaps the install root {root}; use a folder outside it"),
        notice_for=None,
    )


@pytest.mark.parametrize("where", ["missing", "empty"])
def test_missing_source_is_refused(tingle_env, refused, where):
    """A missing path, and ``""``: not a directory."""
    source = "" if where == "empty" else str(tingle_env.tmp / "absent")

    refused(source, msg(f"{source} is not a directory"), notice_for=None)


def test_regular_file_gets_the_unzip_hint(tingle_env, refused):
    """A regular file such as ``foo.zip``: the unzip hint."""
    source = tingle_env.tmp / "foo.zip"
    source.write_bytes(b"PK\x03\x04")

    refused(
        source,
        msg(f"{source} is not a directory; unzip it and pass the folder"),
        notice_for=None,
    )


@pytest.mark.parametrize(
    "form", ["trailing-slash", "dot", "relative", "dot-slash", "dot-dot", "spaces", "symlink"]
)
def test_accepted_source_forms(tingle_env, make_source, installed, root, form):
    """A trailing slash, ``.``, a relative path, spaces and a symlinked argument install."""
    location = tingle_env.tmp / "my src" / "hello mod" if form == "spaces" else None
    source = make_source("hello", location=location)
    cwd = tingle_env.tmp
    argument = {
        "trailing-slash": f"{source.path}/",
        "dot": ".",
        "relative": "src/hello",
        "dot-slash": "./src/hello",
        "dot-dot": "src/hello/../hello",
        "spaces": str(source.path),
        "symlink": str(tingle_env.tmp / "linked"),
    }[form]
    if form == "dot":
        cwd = source.path
    if form == "symlink":
        (tingle_env.tmp / "linked").symlink_to(source.path)

    result = installed(argument, cwd=cwd)

    assert result.stdout == installed_line()
    assert result.stderr == notice(argument) + "\n"
    assert (root / "vendor" / "hello" / "hello" / "main.sh").is_file()
    assert (root / "commands" / "vendor" / "hello.json").is_file()


# --- the snapshot ----------------------------------------------------------------


@pytest.fixture
def snapshot(tingle_env, call_fn, module_lib):
    """Return ``snapshot(source) -> (Result, dest)``: ``module_snapshot`` into a private folder."""
    counter = iter(range(100))

    def _snapshot(source):
        private = tingle_env.tmp / f"private{next(counter)}"
        private.mkdir(mode=0o700)
        dest = private / "tree"
        return call_fn(module_lib, "module_snapshot", source, dest), dest

    return _snapshot


def test_snapshot_copies_the_tree_and_keeps_symlinks(tingle_env, make_source, snapshot):
    """The snapshot copies every entry with its bits; a symlink stays a symlink."""
    source = make_source("hello")
    (source.path / "lib").mkdir()
    (source.path / "lib" / "data.txt").write_text("data\n")
    (source.path / "lib" / "link").symlink_to(tingle_env.outside / "target")

    result, dest = snapshot(source.path)

    assert result.code == 0, result.stderr
    assert result.stdout == result.stderr == ""
    assert tree_state(dest) == tree_state(source.path)
    assert os.readlink(dest / "lib" / "link") == str(tingle_env.outside / "target")


def test_snapshot_refuses_a_fifo(tingle_env, make_source, snapshot):
    """A FIFO is refused by name, without hanging, and the private folder holds no copy."""
    source = make_source("hello")
    os.mkfifo(source.path / "pipe")

    result, dest = snapshot(source.path)

    real = os.path.realpath(source.path)
    assert result.code == 1
    assert result.stderr == msg(f"{real}/pipe is not a regular file or folder") + "\n"
    assert not dest.exists()


def test_install_refuses_a_fifo(make_source, refused):
    """Through the orchestrator: refused, nothing written, no hang (``timeout``)."""
    source = make_source("hello")
    (source.path / "sub").mkdir()
    os.mkfifo(source.path / "sub" / "pipe")

    real = os.path.realpath(source.path)
    refused(source, msg(f"{real}/sub/pipe is not a regular file or folder"), timeout=10)


@pytest.mark.parametrize("what", ["file", "folder-unreadable", "folder-not-enterable"])
def test_unreadable_entry_is_refused(make_source, refused, snapshot, non_root, what):
    """An unreadable file, or a folder that cannot be read or entered: refused by name."""
    source = make_source("hello")
    if what == "file":
        entry = source.path / "secret.txt"
        entry.write_text("x\n")
        entry.chmod(0o000)
    else:
        entry = source.path / "lib"
        entry.mkdir()
        (entry / "x.txt").write_text("x\n")
        entry.chmod(0o300 if what == "folder-unreadable" else 0o600)
    named = f"{os.path.realpath(source.path)}/{entry.name}"
    expected = msg(f"{named} is not readable; fix its permissions")

    result, dest = snapshot(source.path)
    assert result.code == 1
    assert result.stderr == expected + "\n"
    assert not dest.exists()

    refused(source, expected)


def test_snapshot_guarantee(tingle_env, make_source, snapshot, installed, root):
    """Changing the source after the snapshot changes nothing that is checked or installed.

    The checks and staging run on the snapshot (``module_install_main`` on the
    snapshot tree); the source then breaks checks 7 and 8 and changes bytes.
    """
    source = make_source("hello")
    (source.path / "data.txt").write_text("before\n")
    result, dest = snapshot(source.path)
    assert result.code == 0, result.stderr
    taken = tree_state(dest)

    (source.path / "data.txt").write_text("after\n")
    source.entrypoint("hello").chmod(0o644)
    (source.path / "extra.txt").write_text("added later\n")
    (source.path / "link").symlink_to(tingle_env.outside)

    installed(dest)

    folder = root / "vendor" / "hello"
    state = tree_state(folder)
    del state[".tingle-integrity.json"]
    assert state == taken
    assert (folder / "data.txt").read_text() == "before\n"
    assert not (folder / "extra.txt").exists()


# --- check 1: the command map -----------------------------------------------------

NOT_A_MAP = msg("commands.json: not a valid command map; fix commands.json in the module")


@pytest.mark.parametrize(
    "data",
    ["{", "[]", '"x"', "1", "null", "{} {}", ""],
    ids=["invalid-json", "array", "string", "number", "null", "two-objects", "empty-file"],
)
def test_map_that_does_not_parse_is_refused(make_source, refused, data):
    """Invalid JSON, or not a single JSON object: not a valid command map."""
    source = make_source("hello", map_data=data)

    refused(source, NOT_A_MAP)


def test_missing_map_is_refused(make_source, refused):
    source = make_source("hello")
    source.map.unlink()

    refused(source, msg("commands.json not found at the root of the module; add the command map"))


def test_map_folder_is_refused(make_source, refused):
    source = make_source("hello")
    source.map.unlink()
    source.map.mkdir()

    refused(source, NOT_A_MAP)


def test_map_without_commands_is_refused(make_source, refused):
    source = make_source("hello", map_data={})

    refused(source, msg("commands.json: declares no commands; fix commands.json in the module"))


@pytest.mark.parametrize("field", ["path", "short_help"])
@pytest.mark.parametrize("how", ["empty", "missing", "null"])
def test_command_without_path_or_short_help_is_refused(make_source, refused, field, how):
    """An empty, missing or ``null`` ``path`` or ``short_help``."""
    entry = {"path": "vendor/hello/hello/main.sh", "short_help": "s"}
    if how == "missing":
        del entry[field]
    else:
        entry[field] = "" if how == "empty" else None
    source = make_source("hello", map_data={"hello": entry})

    refused(
        source,
        msg(f"commands.json: command 'hello' has no {field}; fix commands.json in the module"),
    )


@pytest.mark.parametrize("probe", RAW_NUL_PROBES.values(), ids=RAW_NUL_PROBES.keys())
def test_map_with_raw_nul_is_refused(make_source, refused, probe):
    """The shared reader's raw NUL refusal (X01 to X04) at install."""
    refused(make_source("hello", map_data=probe), NOT_A_MAP)


@pytest.mark.parametrize("control", CONTROLS.values(), ids=CONTROLS.keys())
@pytest.mark.parametrize("where", ["name", "path"])
def test_map_with_control_in_name_or_path_is_refused(make_source, refused, where, control):
    entry = {"path": "vendor/hello/hello/main.sh", "short_help": "s"}
    name = "hello"
    if where == "name":
        name = f"hel{control}lo"
    else:
        entry["path"] = f"vendor/hello/hel{control}lo/main.sh"

    refused(make_source("hello", map_data={name: entry}), NOT_A_MAP)


@pytest.mark.parametrize("value", WRONG_TYPES.values(), ids=WRONG_TYPES.keys())
@pytest.mark.parametrize("field", ["path", "short_help", "long_help"])
def test_map_with_wrong_field_type_is_refused(make_source, refused, field, value):
    entry = {"path": "vendor/hello/hello/main.sh", "short_help": "s", "long_help": "l"}
    entry[field] = value

    refused(make_source("hello", map_data={"hello": entry}), NOT_A_MAP)


@pytest.mark.parametrize("value", ["string", 1, True, ["p"], None])
def test_map_with_non_object_command_is_refused(make_source, refused, value):
    data = {"hello": {"path": "vendor/hello/hello/main.sh", "short_help": "s"}, "x": value}

    refused(make_source("hello", map_data=data), NOT_A_MAP)


@pytest.mark.parametrize("where", ["short_help", "long_help"])
def test_control_in_help_installs_with_question_marks(make_source, installed, run_tingle, where):
    """A control character in help text is not a refusal; the help shows ``?`` instead."""
    entry = {"short_help": "s", "long_help": "l", where: "x\x1b[31my\x85z"}
    source = make_source("hello", {"hello": entry})

    installed(source)

    status = run_tingle(["commands", "--status"])
    long_help = run_tingle(["--help", "hello"])
    if where == "short_help":
        assert "command\thello\thello\tx?[31my?z\n" in status.stdout
    else:
        assert long_help.stdout == "x?[31my?z\n"


# --- check 2: names ------------------------------------------------------------------


def test_missing_module_json_is_refused(make_source, refused):
    source = make_source("hello", module_json=None)

    refused(
        source,
        msg("module.json not found at the root of the module; add one with a string name"),
    )


@pytest.mark.parametrize(
    "data",
    ["[]", '"x"', "null", "1", "{", ""],
    ids=["array", "string", "null", "number", "invalid", "empty"],
)
def test_module_json_that_is_not_an_object_is_refused(make_source, refused, data):
    """``module.json`` as ``[]``, ``"x"``, ``null`` (and no JSON at all): refused."""
    source = make_source("hello", module_json=data)

    refused(source, msg("module.json: not a JSON object; fix module.json in the module"))


def test_module_json_folder_is_refused(make_source, refused):
    source = make_source("hello", module_json=None)
    source.module_json.mkdir()

    refused(source, msg("module.json: not a JSON object; fix module.json in the module"))


@pytest.mark.parametrize("data", [{}, {"name": 1}, {"name": None}, {"name": ["hello"]}])
def test_module_json_without_a_string_name_is_refused(make_source, refused, data):
    source = make_source("hello", module_json=data)

    refused(
        source,
        msg("module.json: name is missing or not a string; fix module.json in the module"),
    )


@pytest.mark.parametrize(
    "name, shown",
    [
        ("Hello", "Hello"),
        ("1hello", "1hello"),
        ("he_llo", "he_llo"),
        ("-hello", "-hello"),
        ("", ""),
        ("hé", "hé"),
        ("he\x1bllo", "he?llo"),
    ],
    ids=["upper", "digit-first", "underscore", "dash-first", "empty", "non-ascii", "control"],
)
def test_module_name_failing_the_pattern_is_refused(make_source, refused, name, shown):
    """The name must match ``^[a-z][a-z0-9-]*$``; a control character is shown as ``?``."""
    source = make_source("hello", module_json={"name": name})

    refused(source, msg(f"invalid module name '{shown}'"))


@pytest.mark.parametrize("command", ["Bad", "help", "resolve", "commands", "--help", "a b"])
def test_invalid_or_hub_verb_command_name_is_refused(make_source, refused, command):
    """A malformed command name, or a hub verb, is refused."""
    source = make_source("hello", {command: {"path": "vendor/hello/main.sh"}})

    refused(
        source,
        msg(
            f"commands.json: invalid or reserved command name '{command}'; "
            "fix commands.json in the module"
        ),
    )


# --- check 2a: compatibility (#376) ----------------------------------------------------


def set_version(root, version):
    """Write ``<root>/tingle.json`` with ``version`` (raw text for a ``str`` starting ``{``)."""
    path = root / "tingle.json"
    path.write_text(json.dumps({"version": version, "repo": "x/y", "manifest": []}))
    return path


@pytest.mark.parametrize(
    "installed_version, minimum",
    [
        ("1.2.3", None),
        ("1.2.3", "1.2.3"),
        ("1.2.3", "1.2.2"),
        ("1.2.3", "0.9.9"),
        ("0.10.0", "0.9.0"),
        ("10.0.0", "9.99.99"),
    ],
    ids=["no-key", "equal", "lower-patch", "lower-major", "0.10.0-vs-0.9.0", "two-digits"],
)
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_compatible_minimum_installs(
    root, make_source, installed, installed_version, minimum, check
):
    """No key, or a minimum equal to or below the installed version (as integers): accepted."""
    set_version(root, installed_version)
    data = {"name": "hello"}
    if minimum is not None:
        data["min_tingle_version"] = minimum
    source = make_source("hello", module_json=data)

    result = installed(source, check=check)

    assert result.stderr == notice(source.path) + "\n"
    expected = installed_line()
    assert result.stdout == ("Would install" + expected[len("Installed") :] if check else expected)


@pytest.mark.parametrize(
    "installed_version, minimum",
    [("1.2.3", "1.2.4"), ("1.2.3", "2.0.0"), ("0.9.0", "0.10.0"), ("1.9.9", "1.10.0")],
)
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_minimum_above_the_installed_version_is_refused(
    root, make_source, refused, installed_version, minimum, check
):
    set_version(root, installed_version)
    source = make_source("hello", module_json={"name": "hello", "min_tingle_version": minimum})

    refused(
        source,
        msg(
            f"hello requires tingle >= {minimum}; this is tingle {installed_version}. "
            "Run 'tingle update' first."
        ),
        check=check,
    )


@pytest.mark.parametrize(
    "value, shown",
    [
        (1, "1"),
        (1.5, "1.5"),
        (["1.0.0"], '["1.0.0"]'),
        ({"v": "1.0.0"}, '{"v":"1.0.0"}'),
        (True, "true"),
        (None, "null"),
        ("v1.0.0", '"v1.0.0"'),
        ("1.0", '"1.0"'),
        (">=1.0.0", '">=1.0.0"'),
        ("1.0.0.0", '"1.0.0.0"'),
        ("1.0.x", '"1.0.x"'),
        ("", '""'),
        ("1.0.0\x1b[31m", '"1.0.0\\u001b[31m"'),
    ],
    ids=[
        "number",
        "float",
        "array",
        "object",
        "boolean",
        "null",
        "v-prefix",
        "two-parts",
        "range",
        "four-parts",
        "letter",
        "empty",
        "control",
    ],
)
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_invalid_minimum_is_refused_and_never_echoed_raw(
    root, make_source, refused, value, shown, check
):
    """A non-string or a string that is not ``X.Y.Z``: refused, shown as compact JSON."""
    set_version(root, "1.2.3")
    source = make_source("hello", module_json={"name": "hello", "min_tingle_version": value})

    refused(
        source,
        msg(f"hello has an invalid min_tingle_version {shown}; use a plain X.Y.Z version"),
        check=check,
    )


def test_invalid_minimum_with_c1_control_is_sanitized(root, make_source, install_module):
    """A C1 control character in the value never reaches the terminal raw."""
    set_version(root, "1.2.3")
    source = make_source("hello", module_json={"name": "hello", "min_tingle_version": "1\x85.0"})

    result = install_module(source)

    assert result.code == 1
    assert not CONTROL_RE.search(result.stderr)
    assert result.stderr.splitlines()[-1].startswith(
        msg("hello has an invalid min_tingle_version ")
    )


@pytest.mark.parametrize("state", ["unknown", "missing", "corrupt", "not-plain", "unreadable"])
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_unknown_installed_version_warns_and_installs(
    root, make_source, installed, request, state, check
):
    """``"unknown"``, no ``tingle.json``, or a corrupt or unreadable one: warning, then installed."""
    if state == "unknown":
        set_version(root, "unknown")
    elif state == "corrupt":
        (root / "tingle.json").write_text("{")
    elif state == "not-plain":
        set_version(root, "1.2")
    elif state == "unreadable":
        request.getfixturevalue("non_root")
        set_version(root, "1.2.3").chmod(0o000)
    source = make_source("hello", module_json={"name": "hello", "min_tingle_version": "9.9.9"})

    result = installed(source, check=check)

    assert result.stderr.splitlines() == [
        notice(source.path),
        msg("cannot check min_tingle_version of hello: tingle version unknown"),
    ]
    assert result.stdout.endswith("hello from path (commands: hello)\n")
    assert (root / "vendor" / "hello").is_dir() != check


# --- check 2b: metadata (#391) -----------------------------------------------------------

NOT_STRINGS = {"number": 1, "object": {"x": "y"}, "array": ["x"], "boolean": False, "null": None}


@pytest.mark.parametrize("value", NOT_STRINGS.values(), ids=NOT_STRINGS.keys())
@pytest.mark.parametrize("key", ["version", "description"])
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_non_string_metadata_is_refused(make_source, refused, key, value, check):
    """``version`` or ``description`` that is not a string: refused, naming the key only."""
    source = make_source("hello", module_json={"name": "hello", key: value})

    refused(
        source,
        msg(f"module.json: {key} is not a string; fix module.json in the module"),
        check=check,
    )


def test_both_metadata_wrong_reports_version_first(make_source, refused):
    source = make_source("hello", module_json={"name": "hello", "description": 1, "version": 2})

    refused(source, msg("module.json: version is not a string; fix module.json in the module"))


def test_non_string_metadata_value_is_never_echoed(make_source, refused):
    """The value, with control characters, is not printed."""
    value = {"evil": "\x1b[31mred\x85"}
    source = make_source("hello", module_json={"name": "hello", "description": value})

    result = refused(
        source, msg("module.json: description is not a string; fix module.json in the module")
    )

    assert "red" not in result.stderr
    assert not CONTROL_RE.search(result.stderr)


@pytest.mark.parametrize(
    "data",
    [
        {"description": ""},
        {"version": "1" * 1000},
        {"version": "latest"},
        {"version": "1.0\x1b[31m\n", "description": "line\nnext\x85\x7f"},
        {"source": 1, "homepage": ["x"], "requires": {"a": None}},
    ],
    ids=["empty-description", "long-version", "latest", "controls", "unknown-keys"],
)
def test_accepted_metadata(make_source, installed, data):
    """Empty description, long or free-form version, controls in strings, unknown keys."""
    source = make_source("hello", module_json={"name": "hello", **data})

    result = installed(source)

    assert result.stdout == installed_line()


@pytest.mark.parametrize(
    "text, accepted",
    [
        ('{"name": "hello", "version": 1, "version": "1.0"}', True),
        ('{"name": "hello", "version": "1.0", "version": 1}', False),
        ('{"name": "Bad", "name": "hello"}', True),
    ],
    ids=["last-string", "last-number", "last-name"],
)
def test_duplicate_key_resolves_to_the_last(make_source, install_module, text, accepted):
    source = make_source("hello", module_json=text)

    result = install_module(source)

    assert result.code == (0 if accepted else 1), result.stderr
    if not accepted:
        assert result.stderr.splitlines()[-1] == msg(
            "module.json: version is not a string; fix module.json in the module"
        )


@pytest.mark.parametrize(
    "module_json, line",
    [
        (
            {"name": "hello", "min_tingle_version": "9.0.0"},
            "hello requires tingle >= 9.0.0; this is tingle 1.2.3. Run 'tingle update' first.",
        ),
        (
            {"name": "hello", "version": 3},
            "module.json: version is not a string; fix module.json in the module",
        ),
    ],
    ids=["2a", "2b"],
)
def test_refused_replacement_leaves_the_old_module(
    tingle_env, root, make_source, installed, refused, module_json, line
):
    """A ``--replace`` refused by check 2a or 2b leaves the old module and releases the lock."""
    set_version(root, "1.2.3")
    installed(make_source("hello"))
    source = make_source("hello", location=tingle_env.tmp / "new", module_json=module_json)

    refused(source, msg(line), replace=True)


# --- check 3: reserved module name ---------------------------------------------------------


@pytest.mark.parametrize("name", ["update", "install", "linux", "help", "resolve", "commands"])
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_reserved_module_name_is_refused(make_source, refused, name, check):
    """A core command name or a hub verb as the module name: reserved."""
    source = make_source(name, ["tool"])

    refused(source, msg(f"module name '{name}' is reserved"), check=check)


def test_unreadable_core_map_refuses(root, make_source, refused):
    """The core set is runtime-derived; a core map that cannot be read refuses the install."""
    (root / "commands" / "broken.json").write_text("{")
    source = make_source("hello")

    refused(
        source,
        msg(
            "cannot read the core command map commands/broken.json; run tingle update to repair it"
        ),
    )


def test_core_names_are_read_at_runtime(root, make_source, refused):
    """A command of a new core map counts as core (no written-out list)."""
    (root / "commands" / "extra.json").write_text(json.dumps({"brand-new": {"path": "x"}}))

    refused(make_source("brand-new", ["tool"]), msg("module name 'brand-new' is reserved"))


# --- check 4: already installed -------------------------------------------------------------


def test_already_installed_is_refused(make_module, make_source, refused):
    make_module("hello", module_json={"name": "hello"})

    refused(make_source("hello"), msg("hello is already installed; use --replace to replace it"))


def test_orphan_map_is_refused(write_map, make_source, refused):
    write_map("hello", {"hello": {"path": "vendor/hello/hello/main.sh"}})

    refused(
        make_source("hello"),
        msg("hello has an orphan map; use --replace to replace it, or tingle module remove hello"),
    )


def test_orphan_folder_is_refused(root, make_source, refused):
    (root / "vendor" / "hello").mkdir(parents=True)
    (root / "vendor" / "hello" / "data.txt").write_text("x\n")

    refused(
        make_source("hello"),
        msg(
            "hello has an orphan folder vendor/hello/; use --replace to replace it, "
            "or tingle module remove hello"
        ),
    )


def test_free_name_proceeds(make_source, installed, root):
    installed(make_source("hello"))

    assert (root / "vendor" / "hello").is_dir()
    assert (root / "commands" / "vendor" / "hello.json").is_file()


def symlink_text(path, name="hello"):
    return msg(
        f"{path} is a symlink; tingle does not replace through a symlink, use tingle module "
        f"remove {name} to unlink it (the target is not touched)"
    )


@pytest.mark.parametrize("half", ["folder", "map"])
@pytest.mark.parametrize("target", ["outside", "dangling", "other-module"])
@pytest.mark.parametrize(
    "request_",
    [{}, {"replace": True}, {"replace": True, "force": True}, {"check": True}],
    ids=["plain", "replace", "force", "check"],
)
def test_symlinked_half_is_refused(
    tingle_env, root, make_module, make_source, refused, half, target, request_
):
    """A symlinked ``vendor/<name>`` or map is refused, even with ``--replace`` (#390).

    The link's target (a sentinel in ``outside/``, nothing, or another
    module's folder or map with its record) is never read, moved or changed.
    """
    other = make_module("other", module_json={"name": "other"})
    write_record(other.folder)
    if target == "outside":
        destination = tingle_env.outside / ("target" if half == "folder" else "target.json")
        if half == "folder":
            destination.mkdir()
            (destination / "sentinel").write_text("keep\n")
        else:
            destination.write_text('{"x": {"path": "vendor/x/main.sh"}}\n')
    elif target == "dangling":
        destination = tingle_env.outside / "nothing"
    else:
        destination = other.folder if half == "folder" else other.map
    if half == "folder":
        (root / "vendor" / "hello").symlink_to(destination)
        path = "vendor/hello"
    else:
        (root / "commands" / "vendor" / "hello.json").symlink_to(destination)
        path = "commands/vendor/hello.json"
    other_state = tree_state(other.folder)

    refused(make_source("hello"), symlink_text(path), **request_)

    assert tree_state(other.folder) == other_state


# --- check 5: free command names ------------------------------------------------------------


def collision(command, owner):
    text = f"command '{command}' is already provided by {owner}"
    if owner != "core":
        text += (
            f"; {owner} may be skipped by the loader, see tingle module list; "
            f"to free the name use tingle module remove {owner}"
        )
    return msg(text)


@pytest.mark.parametrize("command", ["update", "install", "uninstall", "linux", "kube"])
def test_core_command_collision_is_refused(make_source, refused, command):
    refused(make_source("hello", ["hello", command]), collision(command, "core"))


def test_installed_module_collision_is_refused(make_module, make_source, refused):
    make_module("other", ["shared"], module_json={"name": "other"})

    refused(make_source("hello", ["hello", "shared"]), collision("shared", "other"))


def test_replacing_the_owner_frees_its_commands(tingle_env, make_source, installed, root):
    """The commands of the module being replaced never count."""
    installed(make_source("hello", ["hello", "shared"]))
    source = make_source("hello", ["shared", "more"], location=tingle_env.tmp / "new")

    result = installed(source, replace=True)

    assert result.stdout == "Replaced hello - → - from path (commands: more, shared)\n"


def test_orphan_map_blocks_a_collision(write_map, make_source, refused):
    """An orphan map's commands are live: they count, by that map's name."""
    write_map("ghost", {"bar": {"path": "vendor/ghost/bar/main.sh", "short_help": "b"}})

    refused(make_source("hello", ["hello", "bar"]), collision("bar", "ghost"))


SKIPPED_MAPS = {
    "core-collision": {"skipped": {"update": {}, "bar": {}}},
    "module-collision": {"first": {"foo": {}}, "skipped": {"foo": {}, "bar": {}}},
    "unsafe-path": {"skipped": {"bar": {"path": "vendor/elsewhere/bar/main.sh"}}},
    "invalid-name": {"skipped": {"Bad": {}, "bar": {}}},
    "reserved-name": {"skipped": {"help": {}, "bar": {}}},
}


@pytest.mark.parametrize("maps", SKIPPED_MAPS.values(), ids=SKIPPED_MAPS.keys())
def test_names_of_a_skipped_map_are_claimed(make_module, make_source, refused, run_tingle, maps):
    """A command declared by a map the loader skips still blocks a new module (#390)."""
    for name, commands in maps.items():
        make_module(name, commands, missing=list(commands), module_json={"name": name})
    status = run_tingle(["commands", "--status"]).stdout
    assert "skipped\tskipped\t" in status

    refused(make_source("hello", ["hello", "bar"]), collision("bar", "skipped"))


def test_invalid_names_and_unparsable_maps_claim_nothing(write_map, make_source, installed):
    """A name failing ``command_name_is_valid`` and an unparsable map claim nothing."""
    write_map("weird", {"Hello": {"path": "vendor/weird/x"}, "help": {"path": "vendor/weird/y"}})
    write_map("broken", '{"hello": {"path": "vendor/broken/hello/main.sh"')

    installed(make_source("hello"))


def test_replacing_a_skipped_module_is_accepted(
    tingle_env, make_module, make_source, installed, run_tingle
):
    """``install --replace <broken>`` works: its own commands never count."""
    module = make_module("skipped", {"update": {}, "bar": {}}, module_json={"name": "skipped"})
    write_record(module.folder)
    source = make_source("skipped", ["bar"], location=tingle_env.tmp / "new")

    result = installed(source, replace=True)

    assert result.stdout == "Replaced skipped - → - from path (commands: bar)\n"
    assert run_tingle(["bar", "x"]).stdout == "arg:run\narg:x\n"


# --- check 6: the path rule -----------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "vendor/other/hello/main.sh",
        "hello/main.sh",
        "/abs/main.sh",
        "vendor/hello/../other/main.sh",
        "vendor/hello//main.sh",
        "vendor/hello/",
        "../vendor/hello/main.sh",
    ],
)
def test_path_outside_the_module_folder_is_refused(make_source, refused, path):
    source = make_source("hello", {"hello": {"path": path}}, missing=["hello"])

    refused(
        source,
        msg("commands.json: unsafe path for 'hello'; every path must start with vendor/hello/"),
    )


def test_name_differing_from_the_path_folder_is_refused(make_source, refused):
    """``module.json``'s ``name`` differs from the ``vendor/<x>/`` folder of the paths."""
    source = make_source("hello", module_json={"name": "other"})

    refused(
        source,
        msg("commands.json: unsafe path for 'hello'; every path must start with vendor/other/"),
    )


# --- check 7: referenced files ---------------------------------------------------------------


def test_missing_referenced_file_is_refused(make_source, refused):
    source = make_source("hello", missing=["hello"])

    refused(
        source,
        msg("hello/main.sh (command 'hello') is missing or not a regular file; fix the module"),
    )


def test_referenced_folder_is_refused(make_source, refused):
    source = make_source("hello", {"hello": {"path": "vendor/hello/bin"}}, missing=["hello"])
    (source.path / "bin").mkdir()

    refused(source, msg("bin (command 'hello') is missing or not a regular file; fix the module"))


def test_referenced_file_not_executable_is_refused(make_source, refused):
    source = make_source("hello")
    source.entrypoint("hello").chmod(0o644)

    refused(
        source,
        msg("hello/main.sh (command 'hello') is not executable; set its execute bit in the module"),
    )


# --- check 8: symlinks -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "where, target",
    [
        ("lib/link", "inside"),
        ("lib/link", "outside"),
        ("top", "outside"),
        ("hello/main.sh", "outside"),
        ("lib/dirlink", "outside-folder"),
    ],
    ids=["nested-inside", "nested-outside", "top-level", "entry-point", "folder-link"],
)
def test_symlink_anywhere_is_refused(tingle_env, make_source, refused, where, target):
    """A symlink anywhere in the source tree is refused by name, nothing written."""
    source = make_source("hello")
    (source.path / "lib").mkdir()
    link = source.path / where
    script = tingle_env.outside / "script.sh"
    script.write_text("#!/bin/sh\necho outside\n")
    script.chmod(0o755)
    if where == "hello/main.sh":
        link.unlink()
    if target == "inside":
        link.symlink_to("../hello/main.sh")
    elif target == "outside":
        link.symlink_to(script)
    else:
        link.symlink_to(tingle_env.outside)

    refused(source, msg(f"{where} is a symlink; a module may not ship symlinks"))


@pytest.mark.parametrize("name", ["commands.json", "module.json"])
def test_symlinked_map_or_metadata_is_refused(tingle_env, make_source, refused, name):
    source = make_source("hello")
    real = tingle_env.outside / name
    (source.path / name).rename(real)
    (source.path / name).symlink_to(real)

    refused(source, msg(f"{name} is a symlink; a module may not ship symlinks"))


# --- check 9: reserved entries and newlines -------------------------------------------------


@pytest.mark.parametrize(
    "entry, folder",
    [
        (".tingle-integrity.json", False),
        (".tingle-foo", False),
        (".tingle-", False),
        (".tingle-new", True),
    ],
)
def test_reserved_top_level_entry_is_refused(make_source, refused, entry, folder):
    """A top-level ``.tingle-*`` entry (file or folder) is refused, named in the message."""
    source = make_source("hello")
    path = source.path / entry
    if folder:
        path.mkdir()
        (path / "x").write_text("x\n")
    else:
        path.write_text("{}\n")

    refused(source, msg(f"{entry} is a reserved name (.tingle-*); remove it from the module"))


def test_nested_tingle_entry_is_allowed(make_source, installed):
    """Only top-level entries are reserved."""
    source = make_source("hello")
    (source.path / "lib").mkdir()
    (source.path / "lib" / ".tingle-integrity.json").write_text("{}\n")

    installed(source)


@pytest.mark.parametrize(
    "where, shown",
    [("a\nb.txt", "a?b.txt"), ("dir\nx/file.txt", "dir?x"), ("lib/n\nl", "lib/n?l")],
    ids=["file", "folder", "nested-file"],
)
def test_newline_in_a_name_is_refused(make_source, refused, where, shown):
    source = make_source("hello")
    path = source.path / where
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x\n")

    refused(source, msg(f"{shown} holds a newline in its name; rename it"))


def test_spaces_in_names_are_fine(make_source, installed, root):
    source = make_source("hello")
    (source.path / "my lib").mkdir()
    (source.path / "my lib" / "a file.txt").write_text("x\n")

    installed(source)

    assert (root / "vendor" / "hello" / "my lib" / "a file.txt").read_text() == "x\n"


# --- check 10: writability ---------------------------------------------------------------------


@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_unwritable_root_is_refused_before_the_lock(root, make_source, refused, non_root, check):
    """A non-writable install root gets the writability text, never the lock's, and no lock."""
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")
    root.chmod(0o555)

    refused(make_source("hello"), msg(f"{root} is not writable; fix its permissions"), check=check)


@pytest.mark.parametrize(
    "folder, absent",
    [
        ("vendor", ()),
        ("commands/vendor", ()),
        ("commands", ("commands/vendor",)),
    ],
    ids=["vendor", "commands-vendor", "commands-when-commands-vendor-absent"],
)
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_unwritable_vendor_folders_are_refused(
    root, make_source, refused, non_root, folder, absent, check
):
    """``vendor/`` or ``commands/vendor/`` not writable, or ``commands/`` when the latter is absent."""
    for name in ("vendor", "commands/vendor"):
        if name not in absent:
            (root / name).mkdir(exist_ok=True)
    (root / folder).chmod(0o555)

    refused(
        make_source("hello"),
        msg(f"{root}/{folder} is not writable; fix its permissions"),
        check=check,
    )
