"""``tingle module install <name>`` and ``refresh``: the unsafe sources warning (#502).

module.md "Sources and catalog": install by name and ``refresh`` print one line
on stderr when ``sources/``, ``sources/vendor/``, ``sources/cache/``,
``sources/default.json`` or a ``*.json`` file of the two subfolders can be
written by other users (the rule of ``tingle module check``, #500). The line is
printed first, once per run, and never changes stdout, the exit status or what
the command does.

Every mode is set with ``chmod`` so that the umask of the test run does not
matter. The fake ``curl`` (``support/catalog.py``) serves the indexes and the
zip; ``install`` and ``run_tingle`` come from ``conftest.py``. Every test runs on
both lanes.
"""

import shutil

import pytest

from tests.shell.support.catalog import FakeCurl, cache_path
from tests.shell.support.install import msg, notice
from tests.shell.support.modules import make_source, tree_state
from tests.shell.test_module_install_by_name import (
    INDEX_URLS,
    NAME,
    NOT_FOUND,
    Catalog,
    installed_line,
)

WARNING = (
    "tingle module: warning: other users can change the module sources; "
    "run 'tingle module check' for details"
)
REFRESHED = {
    "default": "Refreshed default (1 module)",
    "team": "Refreshed team (0 modules)",
}
FOLDERS = ["sources", "sources/vendor", "sources/cache"]
FILES = ["sources/default.json", "sources/vendor/team.json", "sources/cache/default.json"]


@pytest.fixture
def root(tingle_env):
    return tingle_env.root.resolve()


@pytest.fixture
def curl(tingle_env):
    return FakeCurl(tingle_env)


@pytest.fixture
def catalog(tingle_env, curl, root):
    """The default and the ``team`` sources, a cache for each, every mode safe.

    ``hello`` is published in ``default``; ``team`` has an empty index.
    """
    result = Catalog(tingle_env, curl)
    result.publish()
    result.source("team")
    result.cache()
    for folder in FOLDERS:
        (root / folder).chmod(0o755)
    for relative in FILES:
        (root / relative).chmod(0o644)
    return result


@pytest.fixture
def run(run_tingle):
    """Return ``run(*args) -> Result``: ``tingle module <args>``."""
    return lambda *args: run_tingle(["module", *args])


def warns(result):
    """Return how many warning lines the stderr of ``result`` holds."""
    return result.stderr.splitlines().count(WARNING)


def refresh_lines(*sources):
    return [REFRESHED[name] for name in sources]


# --- Each unsafe path ---------------------------------------------------------------------------


@pytest.mark.parametrize("relative", FOLDERS)
def test_install_warns_about_a_folder_writable_by_every_user(root, catalog, curl, run, relative):
    (root / relative).chmod(0o757)

    result = run("install", NAME)

    assert (result.code, result.stdout, result.stderr) == (0, installed_line(), WARNING + "\n")


@pytest.mark.parametrize("relative", FILES)
def test_install_warns_about_a_file_writable_by_every_user(root, catalog, curl, run, relative):
    (root / relative).chmod(0o646)

    result = run("install", NAME)

    assert (result.code, result.stdout, result.stderr) == (0, installed_line(), WARNING + "\n")


@pytest.mark.parametrize("relative", FOLDERS)
def test_refresh_warns_about_a_folder_writable_by_every_user(root, catalog, curl, run, relative):
    (root / relative).chmod(0o757)

    result = run("refresh")

    assert result.code == 0
    assert result.stderr == WARNING + "\n"
    assert result.stdout.splitlines() == refresh_lines("default", "team")


@pytest.mark.parametrize("relative", FILES)
def test_refresh_warns_about_a_file_writable_by_every_user(root, catalog, curl, run, relative):
    (root / relative).chmod(0o646)

    result = run("refresh")

    assert result.code == 0
    assert result.stderr == WARNING + "\n"
    assert result.stdout.splitlines() == refresh_lines("default", "team")


# --- The group ------------------------------------------------------------------------------


@pytest.mark.parametrize("relative", FILES)
@pytest.mark.parametrize("command", [("install", NAME), ("refresh",)], ids=["install", "refresh"])
def test_a_file_writable_by_its_group_warns_in_a_folder_that_is_not(
    root, catalog, curl, run, relative, command
):
    (root / relative).chmod(0o664)

    assert warns(run(*command)) == 1


@pytest.mark.parametrize(
    "relative,holder",
    [
        ("sources/default.json", "sources"),
        ("sources/vendor/team.json", "sources/vendor"),
        ("sources/cache/default.json", "sources/cache"),
    ],
)
@pytest.mark.parametrize("command", [("install", NAME), ("refresh",)], ids=["install", "refresh"])
def test_a_file_writable_by_its_group_is_safe_in_a_group_writable_folder(
    root, catalog, curl, run, relative, holder, command
):
    (root / relative).chmod(0o664)
    (root / holder).chmod(0o775)

    assert warns(run(*command)) == 0


@pytest.mark.parametrize("relative", FOLDERS)
@pytest.mark.parametrize("command", [("install", NAME), ("refresh",)], ids=["install", "refresh"])
def test_a_folder_writable_by_its_group_does_not_warn(root, catalog, curl, run, relative, command):
    (root / relative).chmod(0o775)

    assert warns(run(*command)) == 0


# --- Nothing unsafe -------------------------------------------------------------------------


def test_safe_modes_print_no_warning_on_install(catalog, curl, run):
    result = run("install", NAME)

    assert (result.code, result.stdout, result.stderr) == (0, installed_line(), "")


def test_safe_modes_print_no_warning_on_refresh(catalog, curl, run):
    result = run("refresh")

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout.splitlines() == refresh_lines("default", "team")


def test_missing_folders_print_no_warning(root, catalog, curl, run):
    shutil.rmtree(root / "sources" / "vendor")
    shutil.rmtree(root / "sources" / "cache")

    result = run("refresh", "default")

    assert (result.code, result.stderr) == (0, "")


# --- One line ------------------------------------------------------------------------------------


@pytest.mark.parametrize("command", [("install", NAME), ("refresh",)], ids=["install", "refresh"])
def test_several_findings_print_one_line(root, catalog, curl, run, command):
    for relative in FOLDERS:
        (root / relative).chmod(0o757)
    for relative in FILES:
        (root / relative).chmod(0o646)

    result = run(*command)

    assert result.code == 0
    assert result.stderr == WARNING + "\n"


def test_an_install_with_no_catalog_prints_the_line_before_the_refresh_report(
    root, catalog, curl, run
):
    for source in catalog.indexes:
        cache_path(root, source).unlink()
    (root / "sources" / "default.json").chmod(0o646)

    result = run("install", NAME)

    assert result.code == 0
    assert result.stdout == installed_line()
    assert result.stderr.splitlines() == [WARNING, *refresh_lines("default", "team")]


# --- Only another source is unsafe -------------------------------------------------------------


def test_install_from_a_source_warns_when_only_another_sources_file_is_unsafe(
    root, catalog, curl, run
):
    catalog.publish(source="team")
    catalog.cache()
    (root / "sources" / "default.json").chmod(0o646)

    result = run("install", f"team/{NAME}")

    assert (result.code, result.stdout, result.stderr) == (
        0,
        installed_line(origin="team"),
        WARNING + "\n",
    )


def test_refresh_of_a_source_warns_when_only_another_sources_file_is_unsafe(
    root, catalog, curl, run
):
    (root / "sources" / "default.json").chmod(0o646)

    result = run("refresh", "team")

    assert result.code == 0
    assert result.stderr == WARNING + "\n"
    assert result.stdout.splitlines() == refresh_lines("team")


def test_refresh_of_a_source_warns_when_only_another_sources_cache_is_unsafe(
    root, catalog, curl, run
):
    (root / "sources" / "cache" / "default.json").chmod(0o646)

    result = run("refresh", "team")

    assert (result.code, result.stderr) == (0, WARNING + "\n")


# --- Options -----------------------------------------------------------------------------------------


def test_check_warns_and_writes_nothing(tingle_env, root, catalog, curl, run):
    (root / "sources" / "default.json").chmod(0o646)
    before = tree_state(root)

    result = run("install", "--check", NAME)

    assert result.code == 0
    assert result.stderr == WARNING + "\n"
    assert tree_state(root) == before


def test_replace_warns(root, catalog, curl, run):
    assert run("install", NAME).code == 0
    (root / "sources" / "default.json").chmod(0o646)

    result = run("install", "--replace", NAME)

    assert result.code == 0
    assert result.stderr == WARNING + "\n"


# --- Refusals and failures ---------------------------------------------------------------


def test_a_refused_install_prints_the_warning_first(root, catalog, curl, run):
    (root / "sources" / "default.json").chmod(0o646)

    result = run("install", "nosuch")

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [WARNING, msg(f"nosuch {NOT_FOUND}")]


def test_a_failed_refresh_prints_the_warning_first(root, catalog, curl, run):
    (root / "sources" / "default.json").chmod(0o646)
    curl.fail(INDEX_URLS["team"])

    result = run("refresh")

    assert result.code == 1
    lines = result.stderr.splitlines()
    assert lines[0] == WARNING
    assert len(lines) == 3
    assert lines[1].startswith("curl: ")
    assert lines[2].startswith("tingle module refresh: team: could not fetch ")
    assert result.stdout.splitlines() == refresh_lines("default")


def test_an_unsafe_cache_file_is_reported_even_though_refresh_rewrites_it(
    root, catalog, curl, run
):
    path = cache_path(root, "default")
    path.chmod(0o646)

    result = run("refresh", "default")

    assert (result.code, result.stderr) == (0, WARNING + "\n")


# --- No warning ---------------------------------------------------------------------------------


def unsafe_everywhere(root):
    for relative in FOLDERS:
        (root / relative).chmod(0o757)
    for relative in FILES:
        (root / relative).chmod(0o646)


def test_install_path_does_not_warn(tingle_env, root, catalog, curl, run):
    unsafe_everywhere(root)
    source = make_source(tingle_env.tmp / "src", NAME)

    result = run("install", "--path", source.path)

    assert result.code == 0
    assert result.stderr == notice(source.path) + "\n"


def test_list_does_not_warn(root, catalog, curl, run):
    unsafe_everywhere(root)

    result = run("list")

    assert (result.code, result.stderr) == (0, "")


def test_show_does_not_warn(root, catalog, curl, run):
    unsafe_everywhere(root)

    result = run("show", NAME)

    assert WARNING not in result.stderr


def test_source_list_does_not_warn(root, catalog, curl, run):
    unsafe_everywhere(root)

    result = run("source", "list")

    assert (result.code, result.stderr) == (0, "")


@pytest.mark.parametrize(
    "args",
    [("install",), ("refresh", "--bogus"), ("refresh", "a", "b"), ("install", "--force", NAME)],
    ids=["missing-name", "unknown-option", "two-sources", "force-without-replace"],
)
def test_a_usage_error_does_not_warn(root, catalog, curl, run, args):
    unsafe_everywhere(root)

    result = run(*args)

    assert result.code == 2
    assert WARNING not in result.stderr


def test_check_with_no_name_prints_its_own_report_and_not_the_warning(root, catalog, curl, run):
    (root / "sources" / "default.json").chmod(0o646)

    result = run("check")

    assert WARNING not in result.stderr
    assert "sources/default.json: writable by other users (info)" in result.stdout.splitlines()
