"""``tingle module source list|add|remove`` (sources.md "`tingle module source`", #467).

Every row of the sources.md edge-case table that applies to the three verbs,
the trust notice of ``add``, the atomic write and the absence of any network
call. Cache files (``sources/cache/<name>.json``) are hand-placed: only the
catalog (#401) writes them. Every test runs on both lanes.
"""

import json
import shutil

import pytest

from tests.shell.support import fakes
from tests.shell.support.modules import tree_state

DEFAULT_URL = "https://raw.githubusercontent.com/darthjee/tingle/1.0.0/sources/index/default.json"
URL = "https://example.com/tingle/index.json"
DEFAULT_WARNING = (
    "tingle module: warning: the default source is missing or invalid; "
    "run 'tingle update' to restore it"
)
ADD = "tingle module source add: "
REMOVE = "tingle module source remove: "


def added(name: str) -> list[str]:
    """Return the stderr lines of a successful ``source add``: the notice, then the hint."""
    return [
        (
            f"{name} is not maintained by tingle; installing from it means trusting it "
            "to run code as you."
        ),
        f"Run 'tingle module refresh {name}' to fetch its index.",
    ]


def ignoring(name: str, reason: str) -> str:
    return f"tingle module: warning: ignoring source '{name}': {reason}"


def write_json(path, data):
    """Write ``data`` to ``path``: a ``dict`` as JSON, or raw ``str``/``bytes``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    elif isinstance(data, str):
        path.write_text(data)
    else:
        path.write_text(json.dumps(data))
    return path


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def sources_dir(root):
    return root / "sources"


@pytest.fixture
def vendor_dir(sources_dir):
    return sources_dir / "vendor"


@pytest.fixture
def default_source(sources_dir):
    """Write the release's ``sources/default.json`` (a dev checkout has none)."""
    return write_json(sources_dir / "default.json", {"format": 1, "url": DEFAULT_URL})


@pytest.fixture
def vendor_source(vendor_dir):
    """Return ``vendor_source(name, url=URL, data=None)``: hand-place a source file."""

    def _vendor_source(name, url=URL, data=None):
        return write_json(vendor_dir / f"{name}.json", data or {"format": 1, "url": url})

    return _vendor_source


@pytest.fixture
def cache_file(sources_dir):
    """Return ``cache_file(name, data)``: hand-place ``sources/cache/<name>.json``."""
    return lambda name, data: write_json(sources_dir / "cache" / f"{name}.json", data)


@pytest.fixture
def source(run_tingle):
    """Return ``source(verb, *args) -> Result``: ``tingle module source <verb> -- <args>``.

    End to end through the copied root's ``bin/tingle``. The ``--`` lets a
    test pass a dash-led name or URL as it is.
    """

    def _source(verb, *args):
        return run_tingle(["module", "source", verb, "--", *args])

    return _source


@pytest.fixture
def curl_spy(tingle_env, fake_command, calls):
    """Replace the ``curl`` guard with a spy; return ``() -> list`` of its calls."""
    fake_command("curl", mode="spy")
    return lambda: calls("curl")


def assert_refused(result, message, root, before):
    """Exit 1, nothing on stdout, exactly ``message`` on stderr, nothing written."""
    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr == message + "\n"
    assert tree_state(root) == before


# --- list ------------------------------------------------------------------------


def test_list_shows_default_first_then_c_order(source, default_source, vendor_source):
    vendor_source("team", "https://team.example.com/i.json")
    vendor_source("a-b", "https://ab.example.com/i.json?x=1")
    vendor_source("a", "https://a.example.com/i.json")

    result = source("list")

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout == (
        f"default\t{DEFAULT_URL}\tnever\n"
        "a\thttps://a.example.com/i.json\tnever\n"
        "a-b\thttps://ab.example.com/i.json?x=1\tnever\n"
        "team\thttps://team.example.com/i.json\tnever\n"
    )


def test_list_without_vendor_folder_shows_only_default(source, default_source, vendor_dir):
    result = source("list")

    assert not vendor_dir.exists()
    assert result.code == 0
    assert result.stdout == f"default\t{DEFAULT_URL}\tnever\n"
    assert result.stderr == ""


def test_list_prints_fetched_at_from_the_cache(source, default_source, vendor_source, cache_file):
    vendor_source("team")
    cache_file(
        "team", {"format": 1, "url": URL, "fetched_at": "2026-12-08T10:15:00Z", "modules": []}
    )
    cache_file("default", {"fetched_at": "2026-12-01T00:00:00Z"})

    result = source("list")

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout == (
        f"default\t{DEFAULT_URL}\t2026-12-01T00:00:00Z\nteam\t{URL}\t2026-12-08T10:15:00Z\n"
    )


@pytest.mark.parametrize(
    "data",
    [
        pytest.param("{", id="bad-json"),
        pytest.param("", id="empty"),
        pytest.param([{"fetched_at": "2026-12-08T10:15:00Z"}], id="array"),
        pytest.param({"url": URL}, id="no-fetched-at"),
        pytest.param({"fetched_at": 1765189000}, id="number"),
        pytest.param({"fetched_at": None}, id="null"),
        pytest.param('{"fetched_at": "x"} {"fetched_at": "y"}', id="two-values"),
    ],
)
def test_list_prints_never_for_a_bad_cache_without_warning(
    source, default_source, vendor_source, cache_file, data
):
    vendor_source("team")
    cache_file("team", data)

    result = source("list")

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout.splitlines()[1] == f"team\t{URL}\tnever"


def test_list_prints_never_for_an_unreadable_cache(
    source, default_source, vendor_source, cache_file, non_root
):
    vendor_source("team")
    cache_file("team", {"fetched_at": "2026-12-08T10:15:00Z"}).chmod(0o000)

    result = source("list")

    assert result.code == 0
    assert result.stderr == ""
    assert result.stdout.splitlines()[1] == f"team\t{URL}\tnever"


def test_list_prints_never_for_a_cache_folder(source, default_source, vendor_source, sources_dir):
    vendor_source("team")
    (sources_dir / "cache" / "team.json").mkdir(parents=True)

    result = source("list")

    assert result.stdout.splitlines()[1] == f"team\t{URL}\tnever"
    assert result.stderr == ""


def test_list_sanitises_fetched_at(source, default_source, vendor_source, cache_file):
    vendor_source("team")
    cache_file("team", {"fetched_at": "2026\x1b[31m\nX\x85"})

    result = source("list")

    assert result.stdout.splitlines()[1] == f"team\t{URL}\t2026?[31m?X?"


def test_list_skips_invalid_files_with_a_warning(source, default_source, vendor_source):
    vendor_source("broken", data="{")
    vendor_source("path")
    vendor_source("team")

    result = source("list")

    assert result.code == 0
    assert result.stdout == f"default\t{DEFAULT_URL}\tnever\nteam\t{URL}\tnever\n"
    assert result.stderr.splitlines() == [
        ignoring("broken", "not a JSON object"),
        ignoring("path", "reserved name"),
    ]


def test_list_with_missing_default_warns_and_lists_the_others(source, vendor_source):
    vendor_source("team")

    result = source("list")

    assert result.code == 0
    assert result.stdout == f"team\t{URL}\tnever\n"
    assert result.stderr == DEFAULT_WARNING + "\n"


def test_list_with_invalid_default_warns(source, sources_dir):
    write_json(sources_dir / "default.json", {"format": 1, "url": "http://example.com"})

    result = source("list")

    assert result.code == 0
    assert result.stdout == ""
    assert result.stderr == DEFAULT_WARNING + "\n"


# --- add -------------------------------------------------------------------------


def test_add_writes_the_source_and_prints_the_notice_once(source, vendor_dir):
    result = source("add", "team", URL)

    assert result.code == 0, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == added("team")
    assert json.loads((vendor_dir / "team.json").read_text()) == {"format": 1, "url": URL}
    assert sorted(path.name for path in vendor_dir.iterdir()) == ["team.json"]


def test_added_source_is_listed(source, default_source):
    assert source("add", "team", URL).code == 0

    result = source("list")

    assert result.stdout == f"default\t{DEFAULT_URL}\tnever\nteam\t{URL}\tnever\n"
    assert result.stderr == ""


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/i.json?token=public&x=1",
        "https://example.com/@team/index.json",
        "https://example.com:8443/i.json",
    ],
)
def test_add_accepts_query_strings_and_at_signs_outside_the_authority(source, vendor_dir, url):
    result = source("add", "team", url)

    assert result.code == 0, result.stderr
    assert json.loads((vendor_dir / "team.json").read_text())["url"] == url


@pytest.mark.parametrize("name", ["team", "a", "a1", "my-team", "install", "hello"])
def test_add_accepts_any_name_of_the_pattern(source, vendor_dir, name):
    """Source names have their own namespace: a module or command name is fine."""
    result = source("add", name, URL)

    assert result.code == 0, result.stderr
    assert result.stderr.splitlines() == added(name)
    assert (vendor_dir / f"{name}.json").is_file()


def test_add_creates_the_vendor_folder_when_missing(source, vendor_dir):
    assert vendor_dir.parent.is_dir()
    assert not vendor_dir.exists()

    result = source("add", "team", URL)

    assert result.code == 0, result.stderr
    assert (vendor_dir / "team.json").is_file()


def test_add_creates_the_sources_folder_when_missing(source, sources_dir):
    """An install without ``sources/`` at all (an older release) gets both folders."""
    shutil.rmtree(sources_dir)

    result = source("add", "team", URL)

    assert result.code == 0, result.stderr
    assert (sources_dir / "vendor" / "team.json").is_file()


def test_add_never_touches_the_module_folders(tingle_env, source):
    before = {name: tree_state(tingle_env.root / name) for name in ("vendor", "commands")}

    assert source("add", "team", URL).code == 0

    assert {name: tree_state(tingle_env.root / name) for name in ("vendor", "commands")} == before


@pytest.mark.parametrize(
    "name, shown",
    [
        ("Team", "Team"),
        ("1team", "1team"),
        ("my_team", "my_team"),
        ("-team", "-team"),
        ("", ""),
        ("a/b", "a/b"),
        ("../team", "../team"),
        ("team.json", "team.json"),
        ("te\nam", "te?am"),
        ("te\x1bam", "te?am"),
    ],
    ids=repr,
)
def test_add_refuses_an_invalid_name(tingle_env, source, name, shown):
    before = tree_state(tingle_env.root)

    result = source("add", name, URL)

    assert_refused(result, f"{ADD}invalid source name '{shown}'", tingle_env.root, before)


@pytest.mark.parametrize("name", ["default", "path"])
def test_add_refuses_a_reserved_name(tingle_env, source, name):
    before = tree_state(tingle_env.root)

    result = source("add", name, URL)

    assert_refused(result, f"{ADD}'{name}' is a reserved source name", tingle_env.root, before)


@pytest.mark.parametrize(
    "url, shown",
    [
        ("http://example.com/i.json", "http://example.com/i.json"),
        ("https://user:pass@example.com/i.json", "https://user:pass@example.com/i.json"),
        ("https://token@example.com/i.json", "https://token@example.com/i.json"),
        ("https://example.com/a b.json", "https://example.com/a b.json"),
        ("https://example.com/a\tb.json", "https://example.com/a?b.json"),
        ("https://example.com/a\x1b[31m", "https://example.com/a?[31m"),
        ("example.com/i.json", "example.com/i.json"),
        ("not a url", "not a url"),
        ("", ""),
    ],
    ids=repr,
)
def test_add_refuses_an_invalid_url(tingle_env, source, url, shown):
    before = tree_state(tingle_env.root)

    result = source("add", "team", url)

    message = (
        f"{ADD}invalid URL '{shown}': it must start with https:// and hold no credentials, "
        "spaces or control characters"
    )
    assert_refused(result, message, tingle_env.root, before)


@pytest.mark.parametrize(
    "existing",
    [
        pytest.param({"format": 1, "url": "https://other.example.com"}, id="valid"),
        pytest.param("{", id="invalid"),
    ],
)
def test_add_refuses_an_existing_name(tingle_env, source, vendor_source, existing):
    """There is no ``--replace``: an existing file, valid or not, must be removed first."""
    vendor_source("team", data=existing)
    before = tree_state(tingle_env.root)

    result = source("add", "team", URL)

    assert_refused(
        result, f"{ADD}source 'team' already exists; remove it first", tingle_env.root, before
    )


def test_add_refuses_an_existing_folder_or_symlink(tingle_env, source, vendor_dir):
    vendor_dir.mkdir(parents=True)
    (vendor_dir / "team.json").mkdir()
    (vendor_dir / "other.json").symlink_to(vendor_dir / "absent.json")
    before = tree_state(tingle_env.root)

    for name in ("team", "other"):
        result = source("add", name, URL)
        assert_refused(
            result, f"{ADD}source '{name}' already exists; remove it first", tingle_env.root, before
        )


@pytest.mark.parametrize(
    "name, url, message",
    [
        pytest.param("Bad", "http://x", "invalid source name 'Bad'", id="name-before-url"),
        pytest.param(
            "path", "http://x", "'path' is a reserved source name", id="reserved-before-url"
        ),
        pytest.param(
            "team",
            "http://x",
            "invalid URL 'http://x': it must start with https:// and hold no credentials, "
            "spaces or control characters",
            id="url-before-exists",
        ),
    ],
)
def test_add_checks_run_in_order(tingle_env, source, vendor_source, name, url, message):
    vendor_source("team")
    before = tree_state(tingle_env.root)

    result = source("add", name, url)

    assert_refused(result, ADD + message, tingle_env.root, before)


WRITE_FAILURE = (
    f"{ADD}cannot write sources/vendor/team.json; check the permissions of the tingle folder"
)


def test_add_with_unwritable_vendor_folder_leaves_nothing(tingle_env, source, vendor_dir, non_root):
    vendor_dir.mkdir(parents=True)
    vendor_dir.chmod(0o555)
    before = tree_state(tingle_env.root)

    result = source("add", "team", URL)

    assert_refused(result, WRITE_FAILURE, tingle_env.root, before)


def test_add_with_unwritable_sources_folder_leaves_nothing(
    tingle_env, source, sources_dir, non_root
):
    sources_dir.chmod(0o555)
    before = tree_state(tingle_env.root)

    result = source("add", "team", URL)

    assert_refused(result, WRITE_FAILURE, tingle_env.root, before)


def test_add_when_the_rename_fails_removes_the_temporary_file(
    tingle_env, source, vendor_dir, tool_rules
):
    vendor_dir.mkdir(parents=True)
    before = tree_state(tingle_env.root)
    tool_rules("mv", fakes.fail_on("*"))

    result = source("add", "team", URL)

    assert_refused(result, WRITE_FAILURE, tingle_env.root, before)
    assert list(vendor_dir.iterdir()) == []


def test_add_writes_through_a_temporary_file_in_the_vendor_folder(
    tingle_env, source, vendor_dir, tool_rules, calls
):
    """The write is a rename of a ``.tingle-*`` file from ``sources/vendor/`` itself."""
    tool_rules("mv")

    assert source("add", "team", URL).code == 0

    (call,) = calls("mv")
    assert call[:2] == ["-f", "--"]
    temporary, target = call[2:]
    assert temporary.startswith(f"{vendor_dir}/.tingle-team.")
    assert target == f"{vendor_dir}/team.json"
    assert sorted(path.name for path in vendor_dir.iterdir()) == ["team.json"]


def test_add_leaves_the_temporary_file_out_of_listings(source, default_source, vendor_dir):
    """A leftover ``.tingle-*`` file (an interrupted add) is never read as a source."""
    write_json(vendor_dir / ".tingle-team.Ab12Cd", {"format": 1, "url": URL})

    result = source("list")

    assert result.stdout == f"default\t{DEFAULT_URL}\tnever\n"
    assert result.stderr == ""


# --- remove ----------------------------------------------------------------------


def test_remove_deletes_the_source_and_its_cache(
    source, vendor_source, cache_file, vendor_dir, sources_dir
):
    vendor_source("team")
    vendor_source("other")
    cache_file("team", {"fetched_at": "2026-12-08T10:15:00Z"})
    cache_file("other", {"fetched_at": "2026-12-08T10:15:00Z"})

    result = source("remove", "team")

    assert result.code == 0, result.stderr
    assert result.stdout == "Removed source 'team'.\n"
    assert result.stderr == ""
    assert sorted(path.name for path in vendor_dir.iterdir()) == ["other.json"]
    assert sorted(path.name for path in (sources_dir / "cache").iterdir()) == ["other.json"]


def test_remove_without_cache_file_succeeds_silently(source, vendor_source, vendor_dir):
    vendor_source("team")

    result = source("remove", "team")

    assert result.code == 0
    assert result.stdout == "Removed source 'team'.\n"
    assert result.stderr == ""
    assert list(vendor_dir.iterdir()) == []


@pytest.mark.parametrize("data", ["{", '{"format": 2, "url": "https://a"}', "[]"])
def test_remove_cleans_up_an_invalid_file(source, vendor_source, vendor_dir, data):
    vendor_source("team", data=data)

    result = source("remove", "team")

    assert result.code == 0
    assert result.stdout == "Removed source 'team'.\n"
    assert list(vendor_dir.iterdir()) == []


def test_remove_cleans_up_a_hand_placed_reserved_path_file(source, vendor_source, vendor_dir):
    vendor_source("path")

    result = source("remove", "path")

    assert result.code == 0
    assert list(vendor_dir.iterdir()) == []


@pytest.mark.parametrize("hand_placed", [False, True])
def test_remove_refuses_default(tingle_env, source, default_source, vendor_source, hand_placed):
    if hand_placed:
        vendor_source("default")
    before = tree_state(tingle_env.root)

    result = source("remove", "default")

    assert_refused(result, f"{REMOVE}the default source cannot be removed", tingle_env.root, before)


@pytest.mark.parametrize(
    "name, shown",
    [
        ("team", "team"),
        ("Team", "Team"),
        ("", ""),
        ("../team", "../team"),
        ("a/b", "a/b"),
        ("te\x1bam", "te?am"),
    ],
    ids=repr,
)
def test_remove_refuses_an_unknown_name(
    tingle_env, source, default_source, vendor_source, cache_file, name, shown
):
    vendor_source("other")
    cache_file("team", {"fetched_at": "2026-12-08T10:15:00Z"})
    before = tree_state(tingle_env.root)

    result = source("remove", name)

    assert_refused(result, f"{REMOVE}unknown source '{shown}'", tingle_env.root, before)


def test_remove_without_sources_folder_is_unknown(tingle_env, source, sources_dir):
    shutil.rmtree(sources_dir)
    before = tree_state(tingle_env.root)

    result = source("remove", "team")

    assert_refused(result, f"{REMOVE}unknown source 'team'", tingle_env.root, before)


def test_remove_leaves_installed_modules_alone(
    tingle_env, source, vendor_source, make_source, installed
):
    """Modules installed from the source keep their files and their recorded origin."""
    installed(make_source("hello"))
    vendor_source("team")
    before = {name: tree_state(tingle_env.root / name) for name in ("vendor", "commands")}

    result = source("remove", "team")

    assert result.code == 0, result.stderr
    assert {name: tree_state(tingle_env.root / name) for name in ("vendor", "commands")} == before


def test_remove_with_unwritable_vendor_folder_is_refused(
    tingle_env, source, vendor_source, vendor_dir, non_root
):
    vendor_source("team")
    vendor_dir.chmod(0o555)
    before = tree_state(tingle_env.root)

    result = source("remove", "team")

    assert_refused(
        result,
        f"{REMOVE}cannot delete sources/vendor/team.json; check the permissions of the tingle folder",
        tingle_env.root,
        before,
    )


# --- no network ------------------------------------------------------------------


def test_no_verb_ever_calls_curl(source, default_source, vendor_source, curl_spy):
    vendor_source("other")

    results = [
        source("list"),
        source("add", "team", URL),
        source("add", "bad", "http://x"),
        source("remove", "team"),
        source("remove", "nope"),
    ]

    assert [result.code for result in results] == [0, 0, 1, 0, 1]
    assert curl_spy() == []
