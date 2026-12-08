"""``tingle module refresh [<source>]`` (catalog.md "Catalog", "Refresh tests", #401).

The fake ``curl`` (``support/catalog.py``) stands in for the sources: no
network and no test hook in tingle's code. Every index is validated with
``sources_validate_index`` (its own cases live in ``test_sources_lib.py``);
here each kind of rejection shows the whole index is refused and the previous
cache file kept. A few real-TLS tests run the real ``curl`` against a local
HTTPS server (``support/tls.py``). Every test runs on both lanes.
"""

import json
import re

import pytest

from tests.shell.support.catalog import (
    INDEX_OPTIONS,
    FakeCurl,
    cache_path,
    entry,
    index,
    write_cache,
    write_source,
)
from tests.shell.support.modules import tree_state
from tests.shell.support.tls import Redirect, TlsServer, make_certificate

DEFAULT_URL = "https://example.com/default/index.json"
TEAM_URL = "https://example.com/team/index.json"
ZIP_URL = "https://example.com/zips/hello-1.0.0.zip"
SHA = "ab" * 32
FETCHED_AT_RE = re.compile(r"\A\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z")
PREFIX = "tingle module refresh: "
OLD = index(entry("old", "https://example.com/zips/old-0.1.0.zip", "cd" * 32, "0.1.0"))
DEFAULT_WARNING = (
    "tingle module: warning: the default source is missing or invalid; "
    "run 'tingle update' to restore it"
)


def keeping(name, url, reason):
    return f"{PREFIX}{name}: could not fetch {url} ({reason}); keeping the previous copy"


def rejected(name, reason):
    line = f"{PREFIX}{name}: index rejected ({reason}); keeping the previous copy"
    if reason == "unknown format":
        line += "; run 'tingle update' if the source needs a newer tingle"
    return line


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def curl(tingle_env):
    return FakeCurl(tingle_env)


@pytest.fixture
def sources(root):
    """The default source and an added ``team`` source."""
    write_source(root, "default", DEFAULT_URL)
    write_source(root, "team", TEAM_URL)


@pytest.fixture
def refresh(run_tingle):
    """Return ``refresh(*args) -> Result``: ``tingle module refresh <args>``."""
    return lambda *args: run_tingle(["module", "refresh", *args])


def read_cache(root, name):
    return json.loads(cache_path(root, name).read_text())


def cache_names(root):
    folder = root / "sources" / "cache"
    return sorted(path.name for path in folder.iterdir()) if folder.exists() else []


# --- success -----------------------------------------------------------------------


def test_success_writes_one_cache_file_per_source(root, curl, sources, refresh):
    hello = entry("hello", ZIP_URL, SHA)
    curl.serve(DEFAULT_URL, index(hello))
    curl.serve(TEAM_URL, index())

    result = refresh()

    assert (result.code, result.stderr) == (0, "")
    assert result.stdout == "Refreshed default (1 module)\nRefreshed team (0 modules)\n"
    assert cache_names(root) == ["default.json", "team.json"]
    default = read_cache(root, "default")
    assert FETCHED_AT_RE.match(default.pop("fetched_at"))
    assert default == {"format": 1, "modules": [hello], "url": DEFAULT_URL}
    team = read_cache(root, "team")
    assert FETCHED_AT_RE.match(team.pop("fetched_at"))
    assert team == {"format": 1, "modules": [], "url": TEAM_URL}
    assert oct(cache_path(root, "team").stat().st_mode & 0o777) == "0o644"


def test_sources_are_fetched_in_order_with_the_fixed_options(tingle_env, curl, sources, refresh):
    """HTTPS only (redirects too), ``-q`` first, and the index timeouts and size cap."""
    curl.serve(DEFAULT_URL, index())
    curl.serve(TEAM_URL, index())

    assert refresh().code == 0

    calls = curl.calls()
    assert [call[-1] for call in calls] == [DEFAULT_URL, TEAM_URL]
    cache = str(tingle_env.root / "sources" / "cache")
    for call, name in zip(calls, ("default", "team"), strict=True):
        assert call[: len(INDEX_OPTIONS)] == INDEX_OPTIONS
        assert call[len(INDEX_OPTIONS)] == "-o"
        assert call[len(INDEX_OPTIONS) + 1].startswith(f"{cache}/.tingle-{name}.")
        assert len(call) == len(INDEX_OPTIONS) + 3


def test_one_source_only(root, curl, sources, refresh):
    curl.serve(DEFAULT_URL, index())
    curl.serve(TEAM_URL, index())

    result = refresh("team")

    assert (result.code, result.stdout, result.stderr) == (0, "Refreshed team (0 modules)\n", "")
    assert curl.urls() == [TEAM_URL]
    assert cache_names(root) == ["team.json"]


def test_a_refresh_replaces_the_previous_copy(root, curl, sources, refresh):
    write_cache(root, "team", OLD, TEAM_URL)
    curl.serve(TEAM_URL, index(entry("hello", ZIP_URL, SHA)))

    assert refresh("team").code == 0

    assert read_cache(root, "team")["modules"] == [entry("hello", ZIP_URL, SHA)]


def test_uppercase_sha256_is_stored_in_lowercase(root, curl, sources, refresh):
    curl.serve(TEAM_URL, index(entry("hello", ZIP_URL, "AB" * 32)))

    assert refresh("team").code == 0

    assert read_cache(root, "team")["modules"][0]["sha256"] == "ab" * 32


def test_unknown_fields_are_dropped(root, curl, sources, refresh):
    data = index({**entry("hello", ZIP_URL, SHA), "description": "x", "signature": "y"})
    curl.serve(TEAM_URL, {**data, "extra": True})

    assert refresh("team").code == 0

    cached = read_cache(root, "team")
    assert cached["modules"] == [entry("hello", ZIP_URL, SHA)]
    assert "extra" not in cached


def test_refresh_never_touches_the_install(root, curl, sources, refresh):
    """Only ``sources/cache/`` changes: no lock, nothing else written."""
    curl.serve(DEFAULT_URL, index())
    curl.serve(TEAM_URL, index())
    before = {k: v for k, v in tree_state(root).items() if not k.startswith("sources")}

    assert refresh().code == 0

    after = {k: v for k, v in tree_state(root).items() if not k.startswith("sources")}
    assert after == before
    assert curl.lock_seen == []


# --- failures: the previous copy is kept ---------------------------------------------


@pytest.mark.parametrize(
    ("fail", "reason"),
    [
        pytest.param(
            lambda curl: curl.fail(TEAM_URL), "the server returned an HTTP error", id="404"
        ),
        pytest.param(lambda curl: curl.timeout(TEAM_URL), "the connection timed out", id="timeout"),
        pytest.param(lambda curl: curl.fail(TEAM_URL, 6), "curl exit 6", id="dns"),
        pytest.param(lambda curl: curl.fail(TEAM_URL, 63), "the index is too large", id="filesize"),
    ],
)
def test_unreachable_source_keeps_its_previous_copy(root, curl, sources, refresh, fail, reason):
    """A partial failure exits 1; the other sources are still refreshed."""
    previous = write_cache(root, "team", OLD, TEAM_URL).read_bytes()
    curl.serve(DEFAULT_URL, index())
    fail(curl)

    result = refresh()

    assert result.code == 1
    assert result.stdout == "Refreshed default (0 modules)\n"
    assert result.stderr.splitlines()[-1] == keeping("team", TEAM_URL, reason)
    assert cache_path(root, "team").read_bytes() == previous
    assert read_cache(root, "default")["modules"] == []
    assert cache_names(root) == ["default.json", "team.json"]


def test_a_failed_first_refresh_writes_no_cache_file(root, curl, sources, refresh):
    curl.fail(DEFAULT_URL)
    curl.fail(TEAM_URL)

    result = refresh()

    assert result.code == 1
    assert result.stdout == ""
    assert cache_names(root) == []


@pytest.mark.parametrize(
    ("served", "reason"),
    [
        pytest.param(b"{not json", "not valid JSON", id="invalid-json"),
        pytest.param(b"", "not valid JSON", id="empty"),
        pytest.param(b"[]", "unknown format", id="array"),
        pytest.param({"format": 1}, "unknown format", id="no-modules"),
        pytest.param({"format": 1, "modules": {}}, "unknown format", id="modules-object"),
        pytest.param(
            index(entry("hello", ZIP_URL, SHA), entry("Bad", ZIP_URL, SHA)),
            "invalid entry 2: name",
            id="one-bad-entry",
        ),
        pytest.param(
            index(entry("hello", "http://example.com/h.zip", SHA)),
            "invalid entry 1: url",
            id="http-url",
        ),
        pytest.param(
            index(entry("hello", ZIP_URL, SHA), entry("hello", ZIP_URL, SHA)),
            "duplicate module 'hello'",
            id="duplicate",
        ),
        pytest.param({"format": 1, "modules": ["x"]}, "invalid entry 1: not an object", id="entry"),
    ],
)
def test_an_invalid_index_is_rejected_whole(root, curl, sources, refresh, served, reason):
    previous = write_cache(root, "team", OLD, TEAM_URL).read_bytes()
    curl.serve(TEAM_URL, served)

    result = refresh("team")

    assert (result.code, result.stdout) == (1, "")
    assert result.stderr.splitlines() == [rejected("team", reason)]
    assert cache_path(root, "team").read_bytes() == previous
    assert cache_names(root) == ["team.json"]


@pytest.mark.parametrize("fmt", [2, "1", 1.5, None])
def test_an_unknown_format_suggests_tingle_update(root, curl, sources, refresh, fmt):
    previous = write_cache(root, "team", OLD, TEAM_URL).read_bytes()
    curl.serve(TEAM_URL, {"format": fmt, "modules": []})

    result = refresh("team")

    assert result.code == 1
    assert result.stderr.splitlines() == [
        (
            f"{PREFIX}team: index rejected (unknown format); keeping the previous copy; "
            "run 'tingle update' if the source needs a newer tingle"
        )
    ]
    assert cache_path(root, "team").read_bytes() == previous


@pytest.mark.parametrize("version", ["latest", "LATEST", "stable", "", "1.2", "v1.2.3"])
def test_a_non_version_rejects_the_whole_index(root, curl, sources, refresh, version):
    previous = write_cache(root, "team", OLD, TEAM_URL).read_bytes()
    good = entry("good", ZIP_URL, SHA)
    curl.serve(TEAM_URL, index(good, entry("hello", ZIP_URL, SHA, version)))

    result = refresh("team")

    assert result.code == 1
    assert result.stderr.splitlines() == [rejected("team", "invalid entry 2: version")]
    assert cache_path(root, "team").read_bytes() == previous


@pytest.mark.parametrize("sha", ["a" * 63, "a" * 65, "g" * 64, "", "sha256:" + "a" * 57])
def test_a_malformed_sha256_rejects_the_whole_index(root, curl, sources, refresh, sha):
    previous = write_cache(root, "team", OLD, TEAM_URL).read_bytes()
    curl.serve(TEAM_URL, index(entry("hello", ZIP_URL, sha)))

    result = refresh("team")

    assert result.code == 1
    assert result.stderr.splitlines() == [rejected("team", "invalid entry 1: sha256")]
    assert cache_path(root, "team").read_bytes() == previous


def test_an_index_over_one_mebibyte_is_rejected(root, curl, sources, refresh):
    """The size is checked again after the download (a chunked reply passes --max-filesize)."""
    previous = write_cache(root, "team", OLD, TEAM_URL).read_bytes()
    curl.serve(TEAM_URL, b'{"format": 1, "modules": []}' + b" " * 1048576)

    result = refresh("team")

    assert result.code == 1
    assert result.stderr.splitlines() == [rejected("team", "too large")]
    assert cache_path(root, "team").read_bytes() == previous


def test_control_characters_in_a_rejection_are_replaced(root, curl, sources, refresh):
    curl.serve(TEAM_URL, index(entry("he\x1bllo", ZIP_URL, SHA), entry("he\x1bllo", ZIP_URL, SHA)))

    result = refresh("team")

    assert result.stderr.splitlines() == [rejected("team", "invalid entry 1: name")]


# --- housekeeping --------------------------------------------------------------------


def test_a_cache_file_with_no_source_is_deleted(root, curl, sources, refresh):
    """A source removed by hand: its cache goes on the next full refresh."""
    write_cache(root, "gone", OLD, "https://example.com/gone.json")
    write_cache(root, "Bad-name", OLD, "https://example.com/bad.json")
    curl.serve(DEFAULT_URL, index())
    curl.serve(TEAM_URL, index())

    assert refresh().code == 0

    assert cache_names(root) == ["default.json", "team.json"]


def test_a_single_source_refresh_keeps_other_cache_files(root, curl, sources, refresh):
    write_cache(root, "gone", OLD, "https://example.com/gone.json")
    curl.serve(TEAM_URL, index())

    assert refresh("team").code == 0

    assert cache_names(root) == ["gone.json", "team.json"]


def test_an_invalid_source_file_keeps_its_cache(root, curl, sources, refresh):
    """A present but invalid source file is not "no source": its cache stays."""
    (root / "sources" / "vendor" / "broken.json").write_text("{")
    write_cache(root, "broken", OLD, "https://example.com/broken.json")
    curl.serve(DEFAULT_URL, index())
    curl.serve(TEAM_URL, index())

    result = refresh()

    assert result.code == 0
    assert result.stderr == "tingle module: warning: ignoring source 'broken': not a JSON object\n"
    assert "broken.json" in cache_names(root)


@pytest.mark.parametrize("single", [False, True], ids=["full", "single"])
def test_a_leftover_temporary_file_is_removed(root, curl, sources, refresh, single):
    """An interrupted refresh leaves a ``.tingle-*`` file; the next refresh removes it."""
    leftover = cache_path(root, ".tingle-team.Ab12Cd").with_name(".tingle-team.Ab12Cd")
    leftover.parent.mkdir(parents=True)
    leftover.write_text("partial")
    curl.serve(DEFAULT_URL, index())
    curl.serve(TEAM_URL, index())

    assert refresh(*(["team"] if single else [])).code == 0

    assert not leftover.exists()
    assert not [name for name in cache_names(root) if name.startswith(".")]


def test_no_temporary_file_is_left_after_a_failure(root, curl, sources, refresh):
    curl.fail(DEFAULT_URL)
    curl.serve(TEAM_URL, b"{")

    assert refresh().code == 1

    assert cache_names(root) == []


# --- refusals --------------------------------------------------------------------------


def test_an_unknown_source_is_refused(root, curl, sources, refresh):
    before = tree_state(root)

    result = refresh("other")

    assert (result.code, result.stdout) == (1, "")
    assert result.stderr == f"{PREFIX}unknown source 'other'\n"
    assert curl.calls() == []
    assert tree_state(root) == before


def test_an_invalid_source_file_is_an_unknown_source(root, curl, sources, refresh):
    (root / "sources" / "vendor" / "broken.json").write_text("{")

    result = refresh("broken")

    assert result.code == 1
    assert result.stderr.splitlines() == [
        "tingle module: warning: ignoring source 'broken': not a JSON object",
        f"{PREFIX}unknown source 'broken'",
    ]
    assert curl.calls() == []


def test_no_source_at_all(root, curl, refresh):
    """A development checkout has no ``sources/default.json`` and no added source."""
    result = refresh()

    assert (result.code, result.stdout) == (1, "")
    assert result.stderr.splitlines() == [DEFAULT_WARNING, f"{PREFIX}no valid source to refresh"]
    assert curl.calls() == []
    assert cache_names(root) == []


def test_a_missing_default_still_refreshes_the_others(root, curl, refresh):
    write_source(root, "team", TEAM_URL)
    curl.serve(TEAM_URL, index())

    result = refresh()

    assert (result.code, result.stdout) == (0, "Refreshed team (0 modules)\n")
    assert result.stderr.splitlines() == [DEFAULT_WARNING]


# --- real TLS ----------------------------------------------------------------------------


@pytest.fixture(scope="session")
def certificate(tmp_path_factory):
    return make_certificate(tmp_path_factory.mktemp("tls"))


@pytest.fixture
def tls(tingle_env, allow_command, certificate):
    """A local HTTPS server and the real ``curl``, which trusts it through ``CURL_CA_BUNDLE``."""
    allow_command("curl")
    with TlsServer(certificate) as server:
        yield server


@pytest.fixture
def tls_refresh(run_tingle, certificate):
    return lambda *args: run_tingle(
        ["module", "refresh", *args], env={"CURL_CA_BUNDLE": str(certificate.cert)}
    )


def test_real_tls_refresh(root, tls, tls_refresh):
    data = index(entry("hello", ZIP_URL, SHA))
    tls.serve("/index.json", json.dumps(data).encode())
    write_source(root, "team", tls.url("/index.json"))

    result = tls_refresh("team")

    assert (result.code, result.stdout) == (0, "Refreshed team (1 module)\n")
    assert result.stderr.splitlines() == [DEFAULT_WARNING]
    assert read_cache(root, "team")["modules"] == data["modules"]


def test_real_tls_follows_an_https_redirect(root, tls, tls_refresh):
    tls.serve("/old.json", Redirect(tls.url("/index.json")))
    tls.serve("/index.json", json.dumps(index()).encode())
    write_source(root, "team", tls.url("/old.json"))

    result = tls_refresh("team")

    assert (result.code, result.stderr) == (0, DEFAULT_WARNING + "\n")
    assert tls.requests == ["/old.json", "/index.json"]


def test_real_tls_refuses_a_redirect_to_http(root, tls, tls_refresh):
    """``--proto-redir =https``: a redirect to ``http://`` fails, the previous copy stays."""
    previous = write_cache(root, "team", OLD, "x").read_bytes()
    tls.serve("/index.json", Redirect(f"http://127.0.0.1:{tls.port}/plain.json"))
    write_source(root, "team", tls.url("/index.json"))

    result = tls_refresh("team")

    assert (result.code, result.stdout) == (1, "")
    assert result.stderr.splitlines()[-1].startswith(f"{PREFIX}team: could not fetch ")
    assert result.stderr.splitlines()[-1].endswith("; keeping the previous copy")
    assert tls.requests == ["/index.json"]
    assert cache_path(root, "team").read_bytes() == previous


def test_real_tls_refuses_an_untrusted_certificate(root, tls, run_tingle):
    """Without ``CURL_CA_BUNDLE`` the self-signed certificate is refused: no insecure fallback."""
    tls.serve("/index.json", json.dumps(index()).encode())
    write_source(root, "team", tls.url("/index.json"))

    result = run_tingle(["module", "refresh", "team"])

    assert result.code == 1
    assert tls.requests == []
    assert cache_names(root) == []
