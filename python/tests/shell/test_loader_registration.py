"""Loader registration (loader.md "Tests", Registration): core and vendor registries."""

import json

import pytest

from tests.shell.support.modules import core_command_names, core_maps, map_path, set_version

HUB_VERBS = ("help", "resolve", "commands")
UTF8 = {"LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8"}


def skip_warning(root, name, reason):
    """Return the loader's warning for the vendor map ``name``."""
    return f"Warning: skipping command map '{map_path(root, name)}': {reason}."


def invalid_name_warning(root, name):
    """Return the vendor loop's warning for a file name that is not a module name."""
    return skip_warning(root, name, f"module name '{name}' is not valid")


def listed(result):
    """Return the names printed by ``tingle commands``."""
    return result.stdout.splitlines()


@pytest.fixture
def core(tingle_env):
    """The core command names of the copied root, in registration order."""
    names = core_command_names(tingle_env.root)
    assert names
    return names


def test_core_only_keeps_the_command_list(run_tingle, tingle_env, core):
    """Without ``commands/vendor/``, the list and its order are those of the core maps."""
    assert not (tingle_env.root / "commands" / "vendor").exists()

    result = run_tingle(["commands"])

    assert result.code == 0
    assert result.stderr == ""
    assert listed(result) == core


def test_vendor_commands_come_after_core(run_tingle, make_module, core):
    """One vendor map: its commands are registered after every core command."""
    make_module("hello", ["hello", "hi"])

    result = run_tingle(["commands"])

    assert result.code == 0
    assert result.stderr == ""
    assert listed(result) == [*core, "hello", "hi"]


def test_vendor_map_redefining_a_core_command(run_tingle, make_module, tingle_env, core):
    """A vendor map that redefines a core name is skipped whole; the core command stays."""
    clash = core[0]
    make_module("clash", ["fine", clash])

    result = run_tingle(["commands"])

    assert result.code == 0
    assert listed(result) == core
    assert result.stderr == (
        skip_warning(tingle_env.root, "clash", f"redefines core command '{clash}'") + "\n"
    )
    resolved = run_tingle(["resolve", clash])
    assert resolved.stdout.strip() != str(tingle_env.root / f"vendor/clash/{clash}/main.sh")


def test_two_vendor_maps_defining_a_name(run_tingle, make_module, tingle_env, core):
    """The first vendor map in byte order keeps the name; the second is skipped whole."""
    make_module("alpha", ["shared", "alpha"])
    make_module("beta", ["beta", "shared"])

    result = run_tingle(["commands"])

    assert result.code == 0
    assert listed(result) == [*core, "shared", "alpha"]
    assert result.stderr == (
        skip_warning(tingle_env.root, "beta", "redefines module command 'shared'") + "\n"
    )
    resolved = run_tingle(["resolve", "shared"])
    assert resolved.stdout == f"{tingle_env.root}/vendor/alpha/shared/main.sh\n"


def test_two_core_maps_defining_a_name(run_tingle, write_map, tingle_env, core):
    """Two core maps: no warning, the first file in byte order keeps the name."""
    write_map("aaa", {"dup": {"path": "first.sh", "short_help": "first"}}, core=True)
    write_map("zzz", {"dup": {"path": "second.sh", "short_help": "second"}}, core=True)

    result = run_tingle(["resolve", "dup"])

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout == f"{tingle_env.root}/first.sh\n"
    assert listed(run_tingle(["commands"])).count("dup") == 1


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        pytest.param('{"broken": ', "not a valid command map", id="invalid-json"),
        pytest.param('["not", "an", "object"]', "not a valid command map", id="non-object"),
        pytest.param("{}", "declares no commands", id="empty-object"),
        pytest.param(
            {"": {"path": "vendor/odd/main.sh"}},
            "invalid or reserved command name ''",
            id="empty-string-key",
        ),
    ],
)
def test_broken_vendor_map_is_skipped(run_tingle, write_map, tingle_env, core, data, reason):
    """A broken vendor map warns, and the hub still lists the core commands."""
    write_map("odd", data)

    result = run_tingle(["commands"])

    assert result.code == 0
    assert listed(result) == core
    assert result.stderr == skip_warning(tingle_env.root, "odd", reason) + "\n"


@pytest.mark.parametrize("name", ["My_Mod", "Bad", "1abc", "-dash", "a_b", "with space", "a.b"])
def test_invalid_module_file_name_is_skipped(run_tingle, write_map, tingle_env, core, name):
    """A vendor map whose file name is not a valid module name is warned about and skipped."""
    write_map(name, {"fine": {"path": f"vendor/{name}/main.sh"}})

    result = run_tingle(["commands"])

    assert result.code == 0
    assert listed(result) == core
    assert result.stderr == invalid_name_warning(tingle_env.root, name) + "\n"


@pytest.mark.parametrize(
    "path",
    [
        pytest.param("/abs/vendor/mod/main.sh", id="absolute"),
        pytest.param("", id="empty"),
        pytest.param("vendor/mod/../other/main.sh", id="dot-dot"),
        pytest.param("vendor/mod//main.sh", id="double-slash"),
        pytest.param("shell/install/main.sh", id="outside-vendor"),
        pytest.param("vendor/other/main.sh", id="other-module"),
        pytest.param("vendor/mod/", id="trailing-slash"),
        pytest.param("vendor/mod", id="module-folder-only"),
    ],
)
def test_unsafe_path_skips_the_whole_map(run_tingle, make_module, tingle_env, core, path):
    """One unsafe ``path`` skips the whole map, its valid entries included."""
    make_module("other", ["theirs"])
    make_module("mod", {"good": {}, "bad": {"path": path}}, missing=("bad",))

    result = run_tingle(["commands"])

    assert result.code == 0
    assert listed(result) == [*core, "theirs"]
    assert result.stderr == skip_warning(tingle_env.root, "mod", "unsafe path for 'bad'") + "\n"


@pytest.mark.parametrize(
    "name", [*HUB_VERBS, "--help", "Upper", "with space", "1st", "-x", "a.b", "é"]
)
def test_invalid_or_reserved_command_name_skips_the_map(
    run_tingle, make_module, tingle_env, core, name
):
    """A vendor map with an invalid or reserved command name is skipped whole."""
    make_module("mod", {"good": {}, name: {"path": "vendor/mod/x/main.sh"}})

    result = run_tingle(["commands"])

    assert result.code == 0
    assert listed(result) == core
    assert result.stderr == (
        skip_warning(tingle_env.root, "mod", f"invalid or reserved command name '{name}'") + "\n"
    )


def test_core_map_with_invalid_json_is_fatal(run_tingle, write_map):
    """A core map that does not parse: exit 1 with the existing message."""
    broken = write_map("broken", '{"x": ', core=True)

    result = run_tingle(["--help"])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == f"Error: failed to parse '{broken}' as JSON.\n"


@pytest.mark.parametrize(
    "text",
    [
        pytest.param('{"x": {"path": "x.sh"}} garbage', id="trailing-garbage"),
        pytest.param('{"x": {}}\n{"y": {}}\n', id="several-documents"),
        pytest.param('[{"x": {"path": "x.sh"}}]', id="top-level-array"),
    ],
)
def test_stricter_core_map_is_fatal(run_tingle, write_map, text):
    """Trailing garbage, several documents or a top-level array in a core map: exit 1."""
    broken = write_map("broken", text, core=True)

    result = run_tingle(["commands"])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == f"Error: failed to parse '{broken}' as JSON.\n"


def test_no_core_map_is_fatal(run_tingle, make_module, tingle_env):
    """No ``commands/*.json``, even with a vendor map: exit 1, "no command mapping files"."""
    make_module("hello")
    for mapping in (tingle_env.root / "commands").glob("*.json"):
        mapping.unlink()

    result = run_tingle(["commands"])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == (
        f"Error: no command mapping files found in {tingle_env.root / 'commands'}\n"
    )


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["commands"], id="commands"),
        pytest.param(["--help"], id="help"),
        pytest.param(["resolve", "install"], id="resolve"),
        pytest.param(["hello", "x"], id="dispatch"),
        pytest.param(["no-such-command"], id="not-found"),
    ],
)
def test_skipped_vendor_map_warns_on_every_invocation(
    run_tingle, make_module, write_map, tingle_env, args
):
    """A skipped map warns on stderr on every invocation and writes nothing to stdout."""
    make_module("hello")
    write_map("broken", '{"oops": ')
    warning = skip_warning(tingle_env.root, "broken", "not a valid command map")
    baseline = run_tingle(args)

    (tingle_env.root / "commands" / "vendor" / "broken.json").unlink()
    clean = run_tingle(args)
    write_map("broken", '{"oops": ')
    again = run_tingle(args)

    for result in (baseline, again):
        assert result.stderr.splitlines()[0] == warning
        assert result.stdout == clean.stdout
        assert result.code == clean.code
    assert warning not in clean.stderr


def test_each_map_costs_at_most_one_jq(run_tingle, make_module, write_map, tingle_env, counting_jq):
    """One ``jq`` process per map, counted with a ``jq`` shim; none for an invalid name."""
    make_module("hello")
    make_module("other", ["other", "more"])
    write_map("Bad_Mod", {"x": {"path": "vendor/Bad_Mod/main.sh"}})
    write_map("broken", "not json")
    maps = sorted(str(path) for path in (tingle_env.root / "commands").glob("*.json")) + [
        str(map_path(tingle_env.root, name)) for name in ("broken", "hello", "other")
    ]

    for args in (["--help"], ["commands"], ["resolve", "hello"], ["hello"]):
        counting_jq.reset()
        result = run_tingle(args)
        assert result.code == 0, result.stderr
        assert [call[-1] for call in counting_jq.calls()] == maps


def test_every_core_command_name_is_valid(call_fn, hub_functions, core):
    """Every core command name passes ``command_name_is_valid``."""
    for name in core:
        result = call_fn(hub_functions, "command_name_is_valid", name)
        assert result.code == 0, name


def test_no_core_map_defines_a_hub_verb(tingle_env):
    """No core map defines ``help``, ``resolve`` or ``commands``."""
    for file_name, data in core_maps(tingle_env.root).items():
        for verb in HUB_VERBS:
            assert verb not in data, f"{file_name} defines {verb}"


def test_hub_runs_without_commands_vendor(run_tingle, tingle_env, core):
    """The hub runs on the lane's bash (3.2 in the bash 3.2 lane) with no ``commands/vendor/``."""
    assert not (tingle_env.root / "commands" / "vendor").exists()

    for args in (["--help"], ["commands"], ["commands", "--status"], ["resolve", core[0]]):
        result = run_tingle(args)
        assert result.code == 0, (args, result.stderr)
        assert result.stderr == ""
    assert run_tingle(["commands", "--status"]).stdout == ""


def test_hub_runs_with_empty_registries(run_tingle, tingle_env):
    """With core maps that register nothing and an empty ``commands/vendor/`` (D2, ``set -u``).

    ``commands`` prints one empty line and every verb exits 0.
    """
    for mapping in (tingle_env.root / "commands").glob("*.json"):
        mapping.write_text("{}\n")
    (tingle_env.root / "commands" / "vendor").mkdir()

    assert run_tingle(["commands"]).stdout == "\n"
    for args in (["--help"], ["commands"], ["commands", "--status"]):
        result = run_tingle(args)
        assert result.code == 0, (args, result.stderr)
        assert result.stderr == ""
    missing = run_tingle(["install"])
    assert missing.code == 1
    assert missing.stderr.startswith("Error: command 'install' not found.")


NON_ASCII_OR_UPPER = ("Hello", "hEllo", "helloZ", "héllo", "abÉ", "é", "Ab", "ÀB")


@pytest.mark.parametrize("check", ["module_name_is_valid", "command_name_is_valid"])
def test_name_checks_refuse_upper_and_accented_under_utf8(call_fn, hub_functions, check):
    """Upper-case and accented names are refused under a UTF-8 locale (D3).

    Meaningful on macOS bash 3.2 (see technical-checks D3); passes trivially on
    Alpine bash 3.2 and Debian bash 5. Kept in the suite for that manual run.
    """
    for name in NON_ASCII_OR_UPPER:
        assert call_fn(hub_functions, check, name, env=UTF8).code == 1, name
    for name in ("a", "hello", "ab-c0"):
        assert call_fn(hub_functions, check, name, env=UTF8).code == 0, name


def test_hub_skips_upper_and_accented_maps_under_utf8(run_tingle, make_module, write_map, core):
    """Under a UTF-8 locale the hub skips upper-case and accented module and command names."""
    write_map("Hello", {"hello": {"path": "vendor/Hello/main.sh"}})
    write_map("héllo", {"hi": {"path": "vendor/héllo/main.sh"}})
    make_module("mod", {"good": {}, "Bad": {"path": "vendor/mod/x/main.sh"}})
    make_module("acc", {"good2": {}, "àb": {"path": "vendor/acc/x/main.sh"}})

    result = run_tingle(["commands"], env=UTF8)

    assert result.code == 0
    assert listed(result) == core
    assert "module name 'Hello' is not valid" in result.stderr
    assert "module name 'héllo' is not valid" in result.stderr
    assert "invalid or reserved command name 'Bad'" in result.stderr
    assert "invalid or reserved command name 'àb'" in result.stderr


@pytest.mark.parametrize("glob_name", ["a*", "*", "a?", "[ab]"])
def test_glob_characters_in_a_file_name_do_not_change_other_maps(
    run_tingle, make_module, write_map, tingle_env, core, glob_name
):
    """A vendor file name holding glob characters is skipped alone (D20)."""
    make_module("ab", ["hi"])
    make_module("cd", ["yo"])
    write_map(glob_name, {"star": {"path": "vendor/ab/x.sh"}})

    result = run_tingle(["commands"])

    assert result.code == 0
    assert listed(result) == [*core, "hi", "yo"]
    assert result.stderr == invalid_name_warning(tingle_env.root, glob_name) + "\n"


def test_vendor_maps_load_after_core_whatever_the_names(run_tingle, make_module, write_map, core):
    """All core maps load before any vendor map, whatever the file names."""
    make_module("aaa", ["aaa"])
    write_map("zzz", {"late": {"path": "late.sh"}}, core=True)

    result = run_tingle(["commands"])

    assert listed(result) == [*core, "late", "aaa"]


def test_staged_and_nested_files_are_not_loaded(run_tingle, make_module, tingle_env, core):
    """Hidden staged maps and nested folders are not matched by either glob."""
    make_module("hello")
    vendor = tingle_env.root / "commands" / "vendor"
    (vendor / ".other.json.tingle-new").write_text(json.dumps({"x": {}}))
    (vendor / ".hidden.json").write_text(json.dumps({"y": {"path": "vendor/hidden/y"}}))
    (vendor / "nested").mkdir()
    (vendor / "nested" / "deep.json").write_text(json.dumps({"z": {}}))

    result = run_tingle(["commands"])

    assert result.code == 0
    assert result.stderr == ""
    assert listed(result) == [*core, "hello"]


@pytest.mark.parametrize("minimum", ["9.9.9", "v1"], ids=["above-installed", "invalid"])
def test_loader_ignores_min_tingle_version(run_tingle, make_module, tingle_env, minimum):
    """The loader never reads ``module.json``: the module runs, with no warning or extra line."""
    set_version(tingle_env.root, "1.0.0")
    make_module("hello", module_json={"name": "hello"})
    listings = (["commands"], ["help"])
    without_key = [run_tingle(args) for args in listings]
    make_module("hello", module_json={"name": "hello", "min_tingle_version": minimum})

    result = run_tingle(["hello", "x"])

    assert (result.code, result.stdout, result.stderr) == (0, "arg:run\narg:x\n", "")
    for args, before in zip(listings, without_key):
        after = run_tingle(args)
        assert (after.code, after.stderr) == (0, ""), args
        assert after.stdout == before.stdout, args
        assert "hello" in after.stdout, args
