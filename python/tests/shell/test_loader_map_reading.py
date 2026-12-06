"""Map reading edge cases (loader.md "Tests", #388): the reader, the sort and odd file names.

The reader cases call ``read_command_map`` copied out of the hub under test and
check its exact NUL-terminated stream; the hub-level cases check what the
loader makes of the same maps (a vendor map skipped whole, a core map fatal).
"""

import json

import pytest

from tests.shell.support import hub
from tests.shell.support.modules import core_command_names, map_path

NUL = "\0"
CONTROLS = {"NUL": "\x00", "ESC": "\x1b", "DEL": "\x7f", "C1": "\x85"}
NOT_VALID = "not a valid command map"

# Raw NUL byte probes (technical-checks R, X01 to X04).
RAW_NUL_PROBES = {
    "X01": b'{"a":{"path":"p"}}\x00]]]]',
    "X02": b"{}\n\x00garbage",
    "X03": b"{}\n\x00garbage\n",
    "X04": b'{"a":{"path":\x00zz}}\n',
}

# The reader before #388 (technical-checks R), for the released core maps.
PREVIOUS_PROGRAM = """
  if length == 1 and (.[0] | type) == "object" then
    "ok",
    (.[0] | to_entries[] | .key,
      (.value | if type == "object"
                then (.path // ""), (.short_help // ""), (.long_help // "")
                else "", "", "" end))
  else error("not a command map") end
  | tostring + "\\u0000"
"""

RELEASED_CORE_MAPS = ("node.json", "python.json", "shell.json")

needs_glibc_locale = pytest.mark.skipif(
    not hub.glibc_collation_available(), reason=hub.NO_GLIBC_LOCALE
)


def stream(*fields):
    """Return the reader stream of ``fields``: each one NUL-terminated."""
    return "".join(f"{field}{NUL}" for field in fields)


def command(name, path="p", short_help="s", long_help="l"):
    """Return the stream of one valid command."""
    return stream(name, path, short_help, long_help)


@pytest.fixture
def read_map(tingle_env, call_fn, hub_functions):
    """Return ``read_map(data) -> str``: the reader's stream for a map built from ``data``."""
    folder = tingle_env.tmp / "maps"
    folder.mkdir()
    counter = iter(range(1000))

    def _read_map(data):
        path = folder / f"map{next(counter)}.json"
        if isinstance(data, bytes):
            path.write_bytes(data)
        else:
            path.write_text(data if isinstance(data, str) else json.dumps(data))
        result = call_fn(hub_functions, "read_command_map", path)
        assert result.stderr == ""
        return result.stdout

    return _read_map


def skip_warning(root, name, reason=NOT_VALID):
    return f"Warning: skipping command map '{map_path(root, name)}': {reason}.\n"


# --- control characters ------------------------------------------------------


@pytest.mark.parametrize("control", CONTROLS.values(), ids=CONTROLS.keys())
@pytest.mark.parametrize("where", ["name", "path"])
def test_control_character_in_name_or_path_refuses_the_map(read_map, where, control):
    """A control character (NUL, ESC, DEL, C1) in a command name or ``path`` refuses the map."""
    name, path = ("a", f"x{control}y") if where == "path" else (f"a{control}b", "p")

    assert read_map({name: {"path": path, "short_help": "s", "long_help": "l"}}) == ""


@pytest.mark.parametrize("control", CONTROLS.values(), ids=CONTROLS.keys())
@pytest.mark.parametrize("where", ["short_help", "long_help"])
def test_control_character_in_help_becomes_question_mark(read_map, where, control):
    """A control character (NUL, ESC, DEL, C1) in a help text is replaced with ``?``."""
    entry = {"path": "p", "short_help": "s", "long_help": "l", where: f"x{control}y"}

    expected = {"short_help": "s", "long_help": "l", where: "x?y"}
    assert read_map({"a": entry}) == stream("ok") + command(
        "a", "p", expected["short_help"], expected["long_help"]
    )


def test_long_help_keeps_newlines_and_tabs_short_help_loses_them(read_map):
    """``long_help`` keeps newline and tab; ``short_help`` gets ``?`` for them (and CR)."""
    entry = {"path": "p", "short_help": "a\tb\nc\rd", "long_help": "\n\tx\r\n\n"}

    assert read_map({"a": entry}) == stream("ok") + command("a", "p", "a?b?c?d", "\n\tx?\n\n")


@pytest.mark.parametrize("where", ["name", "path", "short_help", "long_help"])
def test_vendor_map_with_controls_at_load(run_tingle, make_module, tingle_env, where):
    """At load: a control character in a name or ``path`` skips the map; in help it shows ``?``."""
    entry = {"short_help": "s", "long_help": "l"}
    name = "cmd"
    if where == "name":
        name = "cmd\x1b"
    elif where == "path":
        entry["path"] = "vendor/mod/x\x1by"
    else:
        entry[where] = "x\x1b[31my\x85z"
    make_module("mod", {name: entry}, missing=(name,))

    status = run_tingle(["commands", "--status"])
    if where in ("name", "path"):
        assert status.stdout == f"skipped\tmod\t{NOT_VALID}\n"
        assert status.stderr == skip_warning(tingle_env.root, "mod")
        return
    assert status.stderr == ""
    long_help = run_tingle(["--help", "cmd"]).stdout
    if where == "short_help":
        assert status.stdout == "command\tmod\tcmd\tx?[31my?z\n"
        assert long_help == "l\n"
    else:
        assert status.stdout == "command\tmod\tcmd\ts\n"
        assert long_help == "x?[31my?z\n"


# --- field types ---------------------------------------------------------------

WRONG_TYPES = {"number": 1, "boolean": True, "array": ["x"], "object": {"x": "y"}}


@pytest.mark.parametrize("value", WRONG_TYPES.values(), ids=WRONG_TYPES.keys())
@pytest.mark.parametrize("field", ["path", "short_help", "long_help"])
def test_non_string_field_refuses_the_map(read_map, field, value):
    """A number, boolean, array or object in ``path``, ``short_help`` or ``long_help``."""
    entry = {"path": "p", "short_help": "s", "long_help": "l", field: value}

    assert read_map({"a": entry}) == ""


@pytest.mark.parametrize("field", ["path", "short_help", "long_help"])
@pytest.mark.parametrize("how", ["null", "absent"])
def test_null_or_absent_field_reads_as_empty(read_map, field, how):
    """``null`` and an absent field both read as ``""``."""
    entry = {"path": "p", "short_help": "s", "long_help": "l"}
    if how == "null":
        entry[field] = None
    else:
        del entry[field]
    expected = {"path": "p", "short_help": "s", "long_help": "l", field: ""}

    assert read_map({"a": entry}) == stream("ok") + command(
        "a", **{key: expected[key] for key in ("path", "short_help", "long_help")}
    )


@pytest.mark.parametrize(
    "value",
    ["string", 1, True, ["path"], None],
    ids=["string", "number", "boolean", "array", "null"],
)
def test_non_object_command_value_refuses_the_map(read_map, value):
    """A command value that is a string, number, boolean, array or ``null``."""
    assert read_map({"good": {"path": "p"}, "a": value}) == ""


def test_unknown_extra_key_is_ignored(read_map):
    """An unknown extra key in a command object is ignored."""
    entry = {"path": "p", "short_help": "s", "long_help": "l", "extra": [1, {"x": None}]}

    assert read_map({"a": entry}) == stream("ok") + command("a")


def test_key_order_is_kept(read_map):
    """Commands come out in the map's key order."""
    data = {"zeta": {"path": "z"}, "alpha": {"path": "a"}}

    assert read_map(data) == stream("ok", "zeta", "z", "", "", "alpha", "a", "", "")


def test_empty_object_gives_only_the_header(read_map):
    """``{}`` gives the header alone."""
    assert read_map({}) == stream("ok")


@pytest.mark.parametrize(
    "where",
    [
        pytest.param({"cmd\x00": {"path": "vendor/mod/x"}}, id="name-nul"),
        pytest.param({"cmd": {"path": "vendor/mod/x\x00y"}}, id="path-nul"),
        pytest.param({"cmd": {"path": "vendor/mod/x", "short_help": 1}}, id="number"),
        pytest.param({"cmd": "vendor/mod/x"}, id="string-value"),
    ],
)
def test_refused_map_at_load(run_tingle, write_map, tingle_env, where):
    """A refused map: a vendor map is skipped whole, a core map is fatal."""
    core = core_command_names(tingle_env.root)
    write_map("mod", where)

    vendor = run_tingle(["commands"])

    assert vendor.code == 0
    assert vendor.stdout.splitlines() == core
    assert vendor.stderr == skip_warning(tingle_env.root, "mod")

    broken = write_map("broken", where, core=True)
    fatal = run_tingle(["commands"])
    assert fatal.code == 1
    assert fatal.stderr == f"Error: failed to parse '{broken}' as JSON.\n"


# --- raw NUL byte ----------------------------------------------------------------


@pytest.mark.parametrize("probe", RAW_NUL_PROBES.values(), ids=RAW_NUL_PROBES.keys())
def test_raw_nul_byte_refuses_the_map(read_map, probe):
    """A raw NUL byte in the file (probes X01 to X04) refuses the map, on every ``jq``."""
    assert read_map(probe) == ""


@pytest.mark.parametrize("probe", RAW_NUL_PROBES.values(), ids=RAW_NUL_PROBES.keys())
def test_raw_nul_byte_at_load(run_tingle, write_map, tingle_env, probe):
    """At load, a raw NUL byte skips a vendor map and is fatal in a core map."""
    write_map("mod", probe)

    vendor = run_tingle(["commands"])
    assert vendor.code == 0
    assert vendor.stderr == skip_warning(tingle_env.root, "mod")

    broken = write_map("broken", probe, core=True)
    fatal = run_tingle(["commands"])
    assert fatal.code == 1
    assert fatal.stderr == f"Error: failed to parse '{broken}' as JSON.\n"


# --- sort and locale ---------------------------------------------------------------

SORT_STEMS = ("b", "ab", "a0", "a", "a-b")
BYTE_ORDER = ("a-b", "a", "a0", "ab", "b")
GLIBC_UTF8 = {"LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8"}


@needs_glibc_locale
def test_vendor_order_under_glibc_utf8_matches_c(run_tingle, make_module, tingle_env):
    """Under glibc ``en_US.UTF-8`` the vendor order of a, a-b, a0, ab, b is that of ``C``."""
    for stem in SORT_STEMS:
        make_module(stem, [f"c-{stem}"])
    core = core_command_names(tingle_env.root)

    results = [run_tingle(["commands"], env=env) for env in (GLIBC_UTF8, {"LC_ALL": "C"})]

    for result in results:
        assert result.code == 0
        assert result.stdout.splitlines() == [*core, *(f"c-{stem}" for stem in BYTE_ORDER)]


@needs_glibc_locale
def test_collision_winner_under_glibc_utf8_matches_c(run_tingle, make_module, tingle_env):
    """A collision between two of the maps has the same winner under ``en_US.UTF-8`` as in C."""
    for stem in SORT_STEMS:
        make_module(stem, {"shared": {"path": f"vendor/{stem}/main.sh"}, f"c-{stem}": {}})

    for env in (GLIBC_UTF8, {"LC_ALL": "C"}):
        resolved = run_tingle(["resolve", "shared"], env=env)
        assert resolved.stdout == f"{tingle_env.root}/vendor/a-b/main.sh\n"
        for loser in ("a", "a0", "ab", "b"):
            assert (
                skip_warning(tingle_env.root, loser, "redefines module command 'shared'")
                in resolved.stderr
            )


@needs_glibc_locale
@pytest.mark.parametrize("check", ["module_name_is_valid", "command_name_is_valid"])
def test_name_checks_reject_upper_and_non_ascii_under_glibc_utf8(call_fn, hub_functions, check):
    """Both name checks reject upper-case and non-ASCII names under glibc ``en_US.UTF-8``."""
    for name in ("Hello", "hEllo", "helloZ", "Z", "héllo", "é", "abÉ", "ß", "ø"):
        assert call_fn(hub_functions, check, name, env=GLIBC_UTF8).code == 1, name
    assert call_fn(hub_functions, check, "hello", env=GLIBC_UTF8).code == 0


# --- odd file names ------------------------------------------------------------------


def test_newline_in_a_vendor_file_name(run_tingle, make_module, write_map, tingle_env, counting_jq):
    """``x<newline>evil.json`` and ``Bad.json`` are warned about; a planted map is not read.

    The planted ``evil.json`` sits in the working directory, where a split
    sort line would be read from. Valid maps load in byte order.
    """
    cwd = tingle_env.tmp / "cwd"
    cwd.mkdir()
    (cwd / "evil.json").write_text(json.dumps({"planted": {"path": "vendor/evil/main.sh"}}))
    write_map("x\nevil", {"x": {"path": "vendor/x/main.sh"}})
    write_map("Bad", {"bad": {"path": "vendor/Bad/main.sh"}})
    make_module("b", ["bee"])
    make_module("a", ["ay"])
    core = core_command_names(tingle_env.root)
    vendor = tingle_env.root / "commands" / "vendor"

    result = run_tingle(["commands"], cwd=cwd)

    assert result.code == 0
    assert result.stdout.splitlines() == [*core, "ay", "bee"]
    assert result.stderr.splitlines() == [
        f"Warning: skipping command map '{vendor}/Bad.json': module name 'Bad' is not valid.",
        f"Warning: skipping command map '{vendor}/x?evil.json': module name 'x?evil' is not valid.",
    ]
    read = [call[-1] for call in counting_jq.calls()]
    assert not any("evil" in path for path in read)
    assert read[-2:] == [str(vendor / "a.json"), str(vendor / "b.json")]


# --- process count -------------------------------------------------------------------


def test_process_count_one_jq_per_map_nul_check_adds_none(
    run_tingle, make_module, write_map, tingle_env, counting_jq
):
    """One ``jq`` per map (P); the raw NUL pre-check adds no process and skips the map."""
    make_module("hello")
    write_map("nul", RAW_NUL_PROBES["X01"])
    core_files = sorted(str(path) for path in (tingle_env.root / "commands").glob("*.json"))

    result = run_tingle(["--help"])

    assert result.code == 0
    assert result.stderr == skip_warning(tingle_env.root, "nul")
    assert [call[-1] for call in counting_jq.calls()] == [
        *core_files,
        str(map_path(tingle_env.root, "hello")),
    ]
    assert all(call[:2] == ["-s", "-j"] for call in counting_jq.calls())


# --- released core maps --------------------------------------------------------------


def test_released_core_maps_read_as_with_the_previous_program(tingle_env, call_fn, hub_functions):
    """The three released core maps give the same stream as the reader before #388."""
    previous = tingle_env.tmp / "previous_reader.sh"
    previous.write_text(
        f"PREVIOUS_PROGRAM='{PREVIOUS_PROGRAM}'\n"
        'read_previous() { jq -s -j "$PREVIOUS_PROGRAM" "$1" 2>/dev/null; }\n'
    )
    folder = tingle_env.root / "commands"
    assert sorted(path.name for path in folder.glob("*.json")) == list(RELEASED_CORE_MAPS)

    for name in RELEASED_CORE_MAPS:
        new = call_fn(hub_functions, "read_command_map", folder / name)
        old = call_fn(previous, "read_previous", folder / name)
        assert new.stdout.startswith(stream("ok")), name
        assert new.stdout == old.stdout, name
