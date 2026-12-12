"""The interface of ``install/module.sh`` (install-guard "install/module.sh interface", #387).

- Sourcing it defines the public functions, declares the request globals
  empty, sets no shell option and runs nothing.
- Request globals set before sourcing (or inherited from the environment)
  have no effect.
- The step and query functions return on a refusal and never exit.
- The fail-closed guard: ``--force`` without ``--replace`` is refused.
- The copies of the reader and the name checks are byte-identical to the
  hub's, and the reader behaves the same on the shared refusals.
- The hub's copy of the installed-version reader is byte-identical to the
  library's.
"""

import json

import pytest

from tests.shell.support import hub
from tests.shell.support.modules import tree_state
from tests.shell.test_loader_map_reading import (
    CONTROLS,
    RAW_NUL_PROBES,
    WRONG_TYPES,
    command,
    stream,
)

PUBLIC_FUNCTIONS = (
    "module_install_main",
    "module_remove_main",
    "module_snapshot",
    "module_recover",
    "module_rehash",
    "read_command_map",
    "module_name_is_valid",
    "command_name_is_valid",
    "command_path_is_safe",
)
REQUEST_GLOBALS = (
    "MODULE_REPLACE",
    "MODULE_FORCE",
    "MODULE_DRY_RUN",
    "MODULE_ORIGIN",
    "MODULE_ORIGIN_VERSION",
    "MODULE_ORIGIN_SHA256",
)

# Sources install/module.sh between two snapshots of the shell state.
SOURCING_PROBE = """
probe_sourcing() {
    local before after
    before="$(set +o; shopt -p; echo "flags=$-"; trap -p)"
    . "$1" > "$2" 2>&1
    after="$(set +o; shopt -p; echo "flags=$-"; trap -p)"
    if [ "$before" != "$after" ]; then
        printf 'state changed\\n--- before\\n%s\\n--- after\\n%s\\n' "$before" "$after"
    fi
    for fn in @FUNCTIONS@; do
        declare -F "$fn" > /dev/null || echo "missing function $fn"
    done
    for var in @GLOBALS@; do
        declare -p "$var" 2> /dev/null | grep -q '^declare -- ' || echo "$var is not a plain global"
        [ -z "${!var}" ] || echo "$var is not empty"
    done
    declare -p MODULE_CLEANUP_PATHS | grep -q '^declare -a ' || echo "MODULE_CLEANUP_PATHS is not an array"
    [ "${#MODULE_CLEANUP_PATHS[@]}" -eq 0 ] || echo "MODULE_CLEANUP_PATHS is not empty"
    echo done
}
"""


@pytest.fixture
def probe(tingle_env):
    """Return ``probe(body) -> Path``: a script holding ``body`` for ``call_fn``."""
    counter = iter(range(100))

    def _probe(body):
        path = tingle_env.tmp / f"probe_{next(counter)}.sh"
        path.write_text("#!/usr/bin/env bash\n" + body)
        return path

    return _probe


def test_sourcing_defines_the_interface_and_changes_nothing(tingle_env, call_fn, module_lib, probe):
    """Sourcing defines every public function and empty globals, and sets no option or trap."""
    body = SOURCING_PROBE.replace("@FUNCTIONS@", " ".join(PUBLIC_FUNCTIONS)).replace(
        "@GLOBALS@", " ".join(REQUEST_GLOBALS)
    )
    output = tingle_env.tmp / "sourcing.out"

    result = call_fn(probe(body), "probe_sourcing", module_lib, output)

    assert result.stdout == "done\n", result.stdout
    assert result.stderr == ""
    assert output.read_text() == ""


def test_sourcing_twice_is_harmless(call_fn, module_lib, probe):
    """Sourcing the library twice (as its own dependencies are) still leaves it usable."""
    script = probe(f'. "{module_lib}"\n')

    result = call_fn(script, "module_name_is_valid", "hello")

    assert result.code == 0
    assert result.stderr == ""


def test_globals_set_before_sourcing_are_wiped(call_fn, module_lib, probe):
    """Globals assigned before sourcing (and exported ones) read empty afterwards."""
    assignments = "".join(f"{name}=1\n" for name in REQUEST_GLOBALS)
    body = (
        assignments
        + "MODULE_CLEANUP_PATHS=(/x)\n"
        + f'. "{module_lib}"\n'
        + "show() { for v in "
        + " ".join(REQUEST_GLOBALS)
        + ' MODULE_CLEANUP_PATHS; do printf "%s=[%s]\\n" "$v" "${!v}"; done; }\n'
    )
    env = {name: "1" for name in REQUEST_GLOBALS}

    result = call_fn(probe(body), "show", env=env)

    assert result.stdout.splitlines() == [
        f"{name}=[]" for name in (*REQUEST_GLOBALS, "MODULE_CLEANUP_PATHS")
    ]


def test_inherited_request_has_no_effect(tingle_env, make_module, make_source, install_module):
    """``MODULE_REPLACE``/``MODULE_FORCE`` from the environment do not reach the chain."""
    make_module("hello", module_json={"name": "hello"})
    source = make_source("hello")
    before = tree_state(tingle_env.root)

    result = install_module(source, env={"MODULE_REPLACE": "1", "MODULE_FORCE": "1"})

    assert result.code == 1
    assert result.stderr.splitlines()[-1] == (
        "tingle module install: hello is already installed; use --replace to replace it"
    )
    assert tree_state(tingle_env.root) == before


# Every step or query function, called on a refusal, then a line proving the
# shell is still running.
RETURN_PROBE = """
after() { "$@"; echo "returned $?"; }
"""


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(("module_snapshot", "{tmp}/absent", "{tmp}/snapdir/tree"), id="snapshot"),
        pytest.param(("module_recover", "{root}", "Bad"), id="recover"),
        pytest.param(("module_rehash", "{tmp}/absent"), id="rehash"),
        pytest.param(("read_command_map", "{tmp}/bad.json"), id="reader"),
        pytest.param(("module_name_is_valid", "Bad"), id="module-name"),
        pytest.param(("command_name_is_valid", "help"), id="command-name"),
        pytest.param(("command_path_is_safe", "a", "/etc/x"), id="path"),
    ],
)
def test_step_and_query_functions_return(tingle_env, call_fn, module_lib, probe, call):
    """The step and query functions return non-zero on a refusal and never exit."""
    (tingle_env.tmp / "snapdir").mkdir()
    (tingle_env.tmp / "bad.json").write_text("[")
    args = [arg.format(tmp=tingle_env.tmp, root=tingle_env.root) for arg in call]
    script = probe(f'. "{module_lib}"\n' + RETURN_PROBE)

    result = call_fn(script, "after", *args)

    assert result.code == 0
    returned = result.stdout.splitlines()[-1]
    assert returned.startswith("returned ")
    assert returned != "returned 0"


def test_force_without_replace_is_refused(tingle_env, make_source, install_module):
    """Fail closed: ``MODULE_FORCE`` without ``MODULE_REPLACE`` is refused, nothing written."""
    source = make_source("hello")
    before = tree_state(tingle_env.root)

    result = install_module(source, force=True)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == "tingle module install: --force requires --replace\n"
    assert tree_state(tingle_env.root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []


def test_force_without_replace_is_refused_under_check(tingle_env, make_source, install_module):
    """The same refusal with ``--check``."""
    source = make_source("hello")
    before = tree_state(tingle_env.root)

    result = install_module(source, force=True, check=True)

    assert result.code == 1
    assert result.stderr == "tingle module install: --force requires --replace\n"
    assert tree_state(tingle_env.root) == before


# --- byte-identical copies -----------------------------------------------------


@pytest.mark.parametrize("name", hub.READER_AND_CHECKS)
def test_copies_are_byte_identical(tingle_env, name):
    """The hub's and ``install/module.sh``'s copy of ``name`` are the same text."""
    hub_text = (tingle_env.root / "bin" / "tingle").read_text()
    module_text = (tingle_env.root / "install" / "module.sh").read_text()

    assert hub.definition(module_text, name) == hub.definition(hub_text, name)


@pytest.mark.parametrize("name", hub.VERSION_READER)
def test_version_reader_copies_are_byte_identical(tingle_env, name):
    """The hub's copy of the installed-version reader ``name`` is ``install/module.sh``'s."""
    hub_text = (tingle_env.root / "bin" / "tingle").read_text()
    module_text = (tingle_env.root / "install" / "module.sh").read_text()

    assert hub.definition(module_text, name) == hub.definition(hub_text, name)


def test_sources_copy_of_the_name_check_is_byte_identical(tingle_env):
    """``install/sources.sh``'s ``module_name_is_valid`` is the hub's, character for character."""
    hub_text = (tingle_env.root / "bin" / "tingle").read_text()
    sources_text = (tingle_env.root / "install" / "sources.sh").read_text()

    assert hub.definition(sources_text, "module_name_is_valid") == hub.definition(
        hub_text, "module_name_is_valid"
    )


def test_main_copy_of_the_name_check_is_byte_identical(tingle_env):
    """``shell/module/main.sh``'s ``module_name_is_valid`` is the hub's, character for character."""
    hub_text = (tingle_env.root / "bin" / "tingle").read_text()
    main_text = (tingle_env.root / "shell" / "module" / "main.sh").read_text()

    assert hub.definition(main_text, "module_name_is_valid") == hub.definition(
        hub_text, "module_name_is_valid"
    )


# --- the reader: same results as the hub's copy ----------------------------------


@pytest.fixture
def read_both(tingle_env, call_fn, module_lib, hub_functions):
    """Return ``read_both(data) -> str``: the module.sh reader's stream, equal to the hub's."""
    folder = tingle_env.tmp / "maps"
    folder.mkdir()
    counter = iter(range(1000))

    def _read(data):
        path = folder / f"map{next(counter)}.json"
        if isinstance(data, bytes):
            path.write_bytes(data)
        else:
            path.write_text(data if isinstance(data, str) else json.dumps(data))
        mine = call_fn(module_lib, "read_command_map", path)
        theirs = call_fn(hub_functions, "read_command_map", path)
        assert mine.stderr == ""
        assert (mine.code, mine.stdout) == (theirs.code, theirs.stdout)
        return mine.stdout

    return _read


@pytest.mark.parametrize("probe", RAW_NUL_PROBES.values(), ids=RAW_NUL_PROBES.keys())
def test_reader_refuses_raw_nul(read_both, probe):
    """A raw NUL byte (probes X01 to X04) refuses the map."""
    assert read_both(probe) == ""


@pytest.mark.parametrize("control", CONTROLS.values(), ids=CONTROLS.keys())
@pytest.mark.parametrize("where", ["name", "path"])
def test_reader_refuses_controls_in_name_or_path(read_both, where, control):
    """A NUL, ESC, DEL or C1 character in a command name or ``path`` refuses the map."""
    name, path = ("a", f"x{control}y") if where == "path" else (f"a{control}b", "p")

    assert read_both({name: {"path": path, "short_help": "s"}}) == ""


@pytest.mark.parametrize("value", WRONG_TYPES.values(), ids=WRONG_TYPES.keys())
@pytest.mark.parametrize("field", ["path", "short_help", "long_help"])
def test_reader_refuses_wrong_types(read_both, field, value):
    """A number, boolean, array or object in ``path``, ``short_help`` or ``long_help``."""
    entry = {"path": "p", "short_help": "s", "long_help": "l", field: value}

    assert read_both({"a": entry}) == ""


@pytest.mark.parametrize("value", ["string", 1, True, ["p"], None])
def test_reader_refuses_non_object_command(read_both, value):
    """A command value that is not an object refuses the map."""
    assert read_both({"good": {"path": "p"}, "a": value}) == ""


@pytest.mark.parametrize("control", CONTROLS.values(), ids=CONTROLS.keys())
@pytest.mark.parametrize("where", ["short_help", "long_help"])
def test_reader_turns_help_controls_into_question_marks(read_both, where, control):
    """A control character in a help text comes back as ``?``."""
    entry = {"path": "p", "short_help": "s", "long_help": "l", where: f"x{control}y"}
    expected = {"short_help": "s", "long_help": "l", where: "x?y"}

    assert read_both({"a": entry}) == stream("ok") + command(
        "a", "p", expected["short_help"], expected["long_help"]
    )
