"""``install/sources.sh``: validation and resolution (module.md "Sources and catalog", #467).

Every routine is called directly through ``call_fn`` with table-driven cases:
the URL rules, the source files read by ``sources_read``, the index format
(``sources_validate_index``) and the ambiguous-name rule
(``sources_resolve``, which ``install`` and ``install --replace`` both go
through). The catalog (#401) adds the integration tests of their callers.
Every test runs on both lanes.
"""

import json
import shutil

import pytest

from tests.shell.support.repo import repo_root

SHA = "a" * 64
DEFAULT_WARNING = (
    "tingle module: warning: the default source is missing or invalid; "
    "run 'tingle update' to restore it"
)
MAX_INDEX = 1048576
DEFAULT_URL = "https://example.com/default/index.json"


def ignoring(name: str, reason: str) -> str:
    """Return the warning of an invalid source file."""
    return f"tingle module: warning: ignoring source '{name}': {reason}"


def write_file(path, data):
    """Write ``data`` to ``path``: a ``dict``/``list`` as JSON, or raw ``str``/``bytes``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    elif isinstance(data, str):
        path.write_text(data)
    else:
        path.write_text(json.dumps(data))
    return path


def source(url="https://example.com/index.json", **extra):
    """Return a valid source file object, with ``extra`` fields."""
    return {"format": 1, "url": url, **extra}


@pytest.fixture
def sources_lib(tingle_env):
    """Return the copied root's ``install/sources.sh``, for ``call_fn``."""
    return tingle_env.root / "install" / "sources.sh"


@pytest.fixture
def lib(call_fn, sources_lib):
    """Return ``lib(fn, *args, **kwargs) -> Result``: call ``fn`` of ``install/sources.sh``."""

    def _lib(fn, *args, **kwargs):
        return call_fn(sources_lib, fn, *args, **kwargs)

    return _lib


@pytest.fixture
def default_source(tingle_env):
    """Return ``default_source(data)``: write the root's ``sources/default.json``."""
    return lambda data: write_file(tingle_env.root / "sources" / "default.json", data)


@pytest.fixture
def vendor_source(tingle_env):
    """Return ``vendor_source(name, data)``: write ``sources/vendor/<name>.json``."""
    return lambda name, data: write_file(
        tingle_env.root / "sources" / "vendor" / f"{name}.json", data
    )


@pytest.fixture
def read_sources(tingle_env, lib):
    """Return ``read_sources() -> Result``: ``sources_read`` on the copied root (always 0)."""

    def _read():
        result = lib("sources_read", tingle_env.root)
        assert result.code == 0, result.stderr
        return result

    return _read


# --- sourcing ------------------------------------------------------------------

SOURCING_PROBE = """
probe_sourcing() {
    local before after
    before="$(set +o; shopt -p; echo "flags=$-"; trap -p)"
    . "$1" > "$2" 2>&1
    . "$1" >> "$2" 2>&1
    after="$(set +o; shopt -p; echo "flags=$-"; trap -p)"
    [ "$before" = "$after" ] || echo "state changed"
    for fn in module_name_is_valid sources_url_is_valid sources_read \\
              sources_validate_index sources_resolve; do
        declare -F "$fn" > /dev/null || echo "missing function $fn"
    done
    echo done
}
"""


def test_sourcing_defines_the_interface_and_changes_nothing(tingle_env, call_fn, sources_lib):
    """Sourcing (twice) defines the functions, prints nothing and sets no option or trap."""
    probe = tingle_env.tmp / "probe.sh"
    probe.write_text("#!/usr/bin/env bash\n" + SOURCING_PROBE)
    output = tingle_env.tmp / "sourcing.out"

    result = call_fn(probe, "probe_sourcing", sources_lib, output)

    assert result.stdout == "done\n"
    assert result.stderr == ""
    assert output.read_text() == ""


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(("sources_url_is_valid", "http://x"), id="url"),
        pytest.param(("sources_validate_index", "{tmp}/absent.json"), id="index"),
        pytest.param(("sources_resolve", "a/b/c"), id="resolve-malformed"),
        pytest.param(("sources_resolve", "foo"), id="resolve-not-found"),
    ],
)
def test_functions_return_and_never_exit(tingle_env, call_fn, sources_lib, call):
    """A refusal returns non-zero; the calling shell keeps running."""
    probe = tingle_env.tmp / "after.sh"
    probe.write_text(f'. "{sources_lib}"\nafter() {{ "$@"; echo "returned $?"; }}\n')
    args = [arg.format(tmp=tingle_env.tmp) for arg in call]

    result = call_fn(probe, "after", *args)

    assert result.code == 0
    last = result.stdout.splitlines()[-1]
    assert last.startswith("returned ")
    assert last != "returned 0"


# --- URL rules -------------------------------------------------------------------

URLS = {
    "plain": ("https://example.com/index.json", True),
    "host-only": ("https://example.com", True),
    "query": ("https://example.com/i.json?token=public&x=1", True),
    "at-in-path": ("https://example.com/@user/index.json", True),
    "at-in-query": ("https://example.com/i.json?who=a@b", True),
    "at-in-fragment": ("https://example.com/i.json#a@b", True),
    "port": ("https://example.com:8443/i.json", True),
    "http": ("http://example.com/index.json", False),
    "upper-scheme": ("HTTPS://example.com/index.json", False),
    "no-scheme": ("example.com/index.json", False),
    "userinfo": ("https://user:pass@example.com/index.json", False),
    "user-only": ("https://user@example.com/index.json", False),
    "userinfo-before-query": ("https://u@example.com?x", False),
    "empty-authority": ("https:///index.json", False),
    "scheme-only": ("https://", False),
    "space": ("https://example.com/a b.json", False),
    "tab": ("https://example.com/a\tb.json", False),
    "newline": ("https://example.com/a\nb.json", False),
    "escape": ("https://example.com/a\x1bb.json", False),
    "del": ("https://example.com/a\x7fb.json", False),
    "c1": ("https://example.com/a\x85b.json", False),
    "empty": ("", False),
}


@pytest.mark.parametrize("url, valid", URLS.values(), ids=URLS.keys())
def test_url_rules(lib, url, valid):
    """``sources_url_is_valid``: HTTPS, no userinfo, no whitespace or control character."""
    result = lib("sources_url_is_valid", url)

    assert result.code == (0 if valid else 1)
    assert result.stdout == ""
    assert result.stderr == ""


@pytest.mark.parametrize("url, valid", URLS.values(), ids=URLS.keys())
def test_source_file_url_follows_the_same_rules(
    read_sources, vendor_source, default_source, url, valid
):
    """The jq check of a source file's ``url`` mirrors ``sources_url_is_valid``."""
    default_source(source(DEFAULT_URL))
    vendor_source("extra", source(url))

    result = read_sources()

    if valid:
        assert result.stdout == f"default\t{DEFAULT_URL}\nextra\t{url}\n"
        assert result.stderr == ""
    else:
        assert result.stdout == f"default\t{DEFAULT_URL}\n"
        assert result.stderr == ignoring("extra", "invalid url") + "\n"


# --- source files ----------------------------------------------------------------

INVALID_SOURCE_FILES = {
    "bad-json": ("extra", "{", "not a JSON object"),
    "empty-file": ("extra", "", "not a JSON object"),
    "array": ("extra", [source()], "not a JSON object"),
    "string": ("extra", '"https://example.com"', "not a JSON object"),
    "two-objects": ("extra", '{"format": 1, "url": "https://a"} {}', "not a JSON object"),
    "raw-nul": ("extra", b'{"format": 1, "url": "https://a/\x00"}', "not a JSON object"),
    "format-missing": ("extra", {"url": "https://example.com"}, "unknown format"),
    "format-string": ("extra", {"format": "1", "url": "https://example.com"}, "unknown format"),
    "format-2": ("extra", {"format": 2, "url": "https://example.com"}, "unknown format"),
    "format-float": ("extra", {"format": 1.5, "url": "https://example.com"}, "unknown format"),
    "format-null": ("extra", {"format": None, "url": "https://example.com"}, "unknown format"),
    "url-missing": ("extra", {"format": 1}, "invalid url"),
    "url-number": ("extra", {"format": 1, "url": 1}, "invalid url"),
    "url-http": ("extra", source("http://example.com"), "invalid url"),
    "url-userinfo": ("extra", source("https://u:p@example.com"), "invalid url"),
    "name-upper": ("Extra", source(), "invalid name"),
    "name-digit-first": ("1extra", source(), "invalid name"),
    "name-underscore": ("ex_tra", source(), "invalid name"),
    "name-dash-first": ("-extra", source(), "invalid name"),
    "name-dot": ("ex.tra", source(), "invalid name"),
    "name-control": ("ex\x1btra", source(), "invalid name"),
    "reserved-default": ("default", source(), "reserved name"),
    "reserved-path": ("path", source(), "reserved name"),
}


@pytest.mark.parametrize(
    "name, data, reason", INVALID_SOURCE_FILES.values(), ids=INVALID_SOURCE_FILES.keys()
)
def test_invalid_source_file_is_skipped_with_a_warning(
    read_sources, default_source, vendor_source, name, data, reason
):
    """An invalid file is skipped with its reason; the other sources still work."""
    default_source(source(DEFAULT_URL))
    vendor_source(name, data)
    vendor_source("zz", source("https://zz.example.com"))

    result = read_sources()

    assert result.stdout == f"default\t{DEFAULT_URL}\nzz\thttps://zz.example.com\n"
    shown = name.replace("\x1b", "?")
    assert result.stderr == ignoring(shown, reason) + "\n"


def test_unknown_fields_are_ignored(read_sources, default_source, vendor_source):
    """Unknown fields in a source file are ignored, in the default source too."""
    default_source(source(DEFAULT_URL, name="other", signature="x"))
    vendor_source("extra", source("https://example.com/i.json", description={"a": 1}))

    result = read_sources()

    assert result.stdout == f"default\t{DEFAULT_URL}\nextra\thttps://example.com/i.json\n"
    assert result.stderr == ""


def test_order_is_default_then_c_order(read_sources, default_source, vendor_source):
    """``default`` first, then the added sources in ``LC_ALL=C`` order."""
    default_source(source(DEFAULT_URL))
    for name in ("b", "ab", "a1", "a-b", "a"):
        vendor_source(name, source(f"https://{name}.example.com"))

    result = read_sources()

    assert [line.split("\t")[0] for line in result.stdout.splitlines()] == [
        "default",
        "a",
        "a-b",
        "a1",
        "ab",
        "b",
    ]
    assert result.stderr == ""


def test_warnings_follow_the_same_order(read_sources, default_source, vendor_source):
    """Warnings come in display order, mixed with the valid lines."""
    default_source(source(DEFAULT_URL))
    vendor_source("c", "{")
    vendor_source("a", "{")
    vendor_source("b", source())

    result = read_sources()

    assert result.stdout == f"default\t{DEFAULT_URL}\nb\thttps://example.com/index.json\n"
    assert result.stderr.splitlines() == [
        ignoring("a", "not a JSON object"),
        ignoring("c", "not a JSON object"),
    ]


def test_without_vendor_folder_only_default_is_listed(tingle_env, read_sources, default_source):
    default_source(source(DEFAULT_URL))

    result = read_sources()

    assert not (tingle_env.root / "sources" / "vendor").exists()
    assert result.stdout == f"default\t{DEFAULT_URL}\n"
    assert result.stderr == ""


def test_without_any_sources_folder(tingle_env, read_sources):
    """No ``sources/`` at all (an older install) gives the missing-default warning only."""
    shutil.rmtree(tingle_env.root / "sources", ignore_errors=True)

    result = read_sources()

    assert result.stdout == ""
    assert result.stderr == DEFAULT_WARNING + "\n"


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(None, id="missing"),
        pytest.param("{", id="bad-json"),
        pytest.param({"format": 2, "url": DEFAULT_URL}, id="unknown-format"),
        pytest.param(source("http://example.com"), id="bad-url"),
    ],
)
def test_missing_or_invalid_default_warns_and_others_still_work(
    read_sources, default_source, vendor_source, data
):
    if data is not None:
        default_source(data)
    vendor_source("extra", source())

    result = read_sources()

    assert result.stdout == "extra\thttps://example.com/index.json\n"
    assert result.stderr == DEFAULT_WARNING + "\n"


def test_without_default_source_file(tingle_env, read_sources):
    """A dev checkout: ``sources/index/`` but no generated ``sources/default.json``."""
    result = read_sources()

    assert (tingle_env.root / "sources" / "index" / "default.json").is_file()
    assert result.stdout == ""
    assert result.stderr == DEFAULT_WARNING + "\n"


def test_default_folder_instead_of_file_warns(tingle_env, read_sources):
    (tingle_env.root / "sources" / "default.json").mkdir(parents=True)

    result = read_sources()

    assert result.stdout == ""
    assert result.stderr == DEFAULT_WARNING + "\n"


def test_entries_that_are_not_regular_files_are_skipped(
    tingle_env, read_sources, default_source, vendor_source
):
    """A folder or a symlink named ``*.json``, a hidden file or another extension: silent."""
    default_source(source(DEFAULT_URL))
    target = vendor_source("real", source())
    vendor = target.parent
    (vendor / "folder.json").mkdir()
    (vendor / "link.json").symlink_to(target)
    (vendor / "dangling.json").symlink_to(vendor / "absent.json")
    write_file(vendor / ".hidden.json", source())
    write_file(vendor / "other.txt", source())
    write_file(vendor / ".real.json.tmp", source())

    result = read_sources()

    assert result.stdout == f"default\t{DEFAULT_URL}\nreal\thttps://example.com/index.json\n"
    assert result.stderr == ""


# --- index format ----------------------------------------------------------------


def entry(name="foo", **overrides):
    """Return a valid index entry for ``name``; ``None`` in ``overrides`` drops a field."""
    data = {
        "name": name,
        "version": "1.0.0",
        "url": f"https://example.com/{name}.zip",
        "sha256": SHA,
    }
    data.update(overrides)
    return {key: value for key, value in data.items() if value is not None}


def index(*entries, **top):
    """Return an index object holding ``entries``."""
    return {"format": 1, "modules": list(entries), **top}


@pytest.fixture
def validate(tingle_env, lib):
    """Return ``validate(data) -> Result``: write an index file and validate it."""
    counter = iter(range(1000))

    def _validate(data):
        path = write_file(tingle_env.tmp / "indexes" / f"index{next(counter)}.json", data)
        return lib("sources_validate_index", path)

    return _validate


def accepted(result, *entries):
    """Assert success: status 0, nothing on stderr, the normalised index on stdout."""
    assert result.code == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.count("\n") == 1
    assert json.loads(result.stdout) == {"format": 1, "modules": list(entries)}


def refused(result, reason):
    """Assert a refusal: status 1, nothing on stdout, ``reason`` on stderr."""
    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == reason + "\n"


VERSIONS_ACCEPTED = (
    "1.2.3",
    "0.1.0",
    "0.0.0",
    "10.20.30",
    "1.0.0-rc.1",
    "1.0.0-alpha-1",
    "1.0.0-0",
    "1.0.0-0a",
    "1.0.0+build.5",
    "1.0.0+001",
    "1.0.0-beta.2+sha.abc123",
)
VERSIONS_REFUSED = (
    "latest",
    "LATEST",
    "stable",
    "main",
    "1.2",
    "1",
    "01.2.3",
    "1.02.3",
    "1.2.03",
    "v1.2.3",
    "1.0.0-01",
    "1.0.0-",
    "1.0.0+",
    "1.0.0-a..b",
    "1.0.0_1",
    " 1.0.0",
    "1.0.0\n",
    "\n1.0.0",
    "",
    1,
    None,
)


@pytest.mark.parametrize("version", VERSIONS_ACCEPTED)
def test_version_accepted(validate, version):
    accepted(validate(index(entry(version=version))), entry(version=version))


@pytest.mark.parametrize("version", VERSIONS_REFUSED, ids=repr)
def test_version_refused(validate, version):
    refused(validate(index(entry(version=version))), "invalid entry 1: version")


@pytest.mark.parametrize(
    "sha256",
    [
        pytest.param("a" * 63, id="63"),
        pytest.param("a" * 65, id="65"),
        pytest.param("g" * 64, id="non-hex"),
        pytest.param("a" * 63 + " ", id="space"),
        pytest.param("a" * 64 + "\n", id="newline"),
        pytest.param("", id="empty"),
        pytest.param(1, id="number"),
        pytest.param(None, id="missing"),
    ],
)
def test_sha256_refused(validate, sha256):
    refused(validate(index(entry(sha256=sha256))), "invalid entry 1: sha256")


@pytest.mark.parametrize("sha256", ["A" * 64, "aBcDeF0123456789" * 4])
def test_sha256_any_case_is_stored_lowercase(validate, sha256):
    accepted(validate(index(entry(sha256=sha256))), entry(sha256=sha256.lower()))


@pytest.mark.parametrize(
    "name",
    [
        pytest.param("Foo", id="upper"),
        pytest.param("a/b", id="slash"),
        pytest.param("foo\n", id="newline"),
        pytest.param("", id="empty"),
        pytest.param(1, id="number"),
    ],
)
def test_entry_name_refused(validate, name):
    refused(validate(index(entry(name=name))), "invalid entry 1: name")


def test_entry_name_missing_refused(validate):
    refused(validate(index(entry(name=None))), "invalid entry 1: name")


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/foo.zip",
        "https://u:p@example.com/foo.zip",
        "https://example.com/a b.zip",
        "",
        1,
    ],
    ids=repr,
)
def test_entry_url_refused(validate, url):
    refused(validate(index(entry(url=url))), "invalid entry 1: url")


@pytest.mark.parametrize("value", ["foo", 1, None, ["foo"]], ids=repr)
def test_entry_not_an_object_refused(validate, value):
    refused(validate(index(value)), "invalid entry 1: not an object")


def test_first_invalid_entry_is_reported(validate):
    """``<n>`` counts from 1, and one invalid entry rejects the whole index."""
    data = index(entry("a"), entry("b"), entry("c", version="latest"), entry("d", sha256="x"))

    refused(validate(data), "invalid entry 3: version")


def test_duplicate_name_rejects_the_whole_index(validate):
    data = index(entry("foo"), entry("bar"), entry("foo", version="2.0.0"))

    refused(validate(data), "duplicate module 'foo'")


def test_unknown_fields_are_dropped(validate):
    """Unknown top-level and entry fields (a ``signature`` included) are ignored."""
    data = index(
        entry("foo", description="d", signature="s", extra={"x": 1}),
        signature="s",
        generated="2026-01-01",
    )

    accepted(validate(data), entry("foo"))


def test_several_entries_keep_their_order(validate):
    entries = [entry("b"), entry("a", version="2.0.0-rc.1"), entry("c")]

    accepted(validate(index(*entries)), *entries)


def test_empty_index_accepted(validate):
    accepted(validate(index()))


def test_committed_default_index_is_valid(lib):
    """The repository's ``sources/index/default.json`` is a valid (empty) index."""
    result = lib("sources_validate_index", repo_root() / "sources" / "index" / "default.json")

    accepted(result)


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({"format": 2, "modules": []}, id="format-2"),
        pytest.param({"format": "1", "modules": []}, id="format-string"),
        pytest.param({"format": 1.5, "modules": []}, id="format-float"),
        pytest.param({"modules": []}, id="format-missing"),
        pytest.param({"format": 1}, id="modules-missing"),
        pytest.param({"format": 1, "modules": {"foo": entry()}}, id="modules-object"),
        pytest.param([index()], id="array"),
        pytest.param('"x"', id="string"),
    ],
)
def test_unknown_format_or_shape_rejected(validate, data):
    refused(validate(data), "unknown format")


@pytest.mark.parametrize(
    "data",
    [
        pytest.param("{", id="truncated"),
        pytest.param("", id="empty"),
        pytest.param('{"format": 1, "modules": []} {}', id="two-values"),
        pytest.param(b'{"format": 1, "modules": []}\x00', id="raw-nul"),
    ],
)
def test_not_valid_json_rejected(validate, data):
    refused(validate(data), "not valid JSON")


def test_missing_index_file_rejected(tingle_env, lib):
    refused(lib("sources_validate_index", tingle_env.tmp / "absent.json"), "cannot be read")


def padded_index(size: int) -> str:
    """Return a valid, empty index of exactly ``size`` bytes (padded with spaces)."""
    head, tail = '{"format": 1, "modules": [', "]}"
    return head + " " * (size - len(head) - len(tail)) + tail


def test_size_cap_accepts_exactly_one_mib(validate):
    data = padded_index(MAX_INDEX)
    assert len(data) == MAX_INDEX

    accepted(validate(data))


def test_size_cap_refuses_one_byte_more_before_jq_runs(validate, counting_jq):
    """One byte over 1 MiB is ``too large``, and ``jq`` never starts."""
    data = padded_index(MAX_INDEX + 1)

    refused(validate(data), "too large")
    assert counting_jq.count == 0


# --- resolution ------------------------------------------------------------------


@pytest.fixture
def indexes(tingle_env):
    """Return ``indexes(**by_source) -> list[str]``: the ``<source>=<file>`` arguments.

    Each value is a list of entries, written as a valid index file.
    """

    def _indexes(**by_source):
        specs = []
        for name, entries in by_source.items():
            path = write_file(tingle_env.tmp / "cache" / f"{name}.json", index(*entries))
            specs.append(f"{name}={path}")
        return specs

    return _indexes


@pytest.fixture
def resolve(lib):
    """Return ``resolve(arg, *specs) -> Result``: ``sources_resolve`` (prints nothing on stderr)."""

    def _resolve(arg, *specs):
        result = lib("sources_resolve", arg, *specs)
        assert result.stderr == ""
        return result

    return _resolve


def line(src, item):
    """Return the success line of ``sources_resolve`` for ``item`` from ``src``."""
    return f"{src}\t{item['name']}\t{item['version']}\t{item['url']}\t{item['sha256']}\n"


def test_single_match_resolves(indexes, resolve):
    bar = entry("bar", url="https://other.example.com/bar.zip")
    specs = indexes(default=[entry("foo")], extra=[bar])

    result = resolve("bar", *specs)

    assert result.code == 0
    assert result.stdout == line("extra", bar)


def test_two_sources_including_default_are_ambiguous(indexes, resolve):
    """No source wins, the default included: every candidate is listed, in C order."""
    specs = indexes(
        zeta=[entry("foo", version="3.0.0")],
        default=[entry("foo", version="1.0.0")],
        extra=[entry("foo", version="2.0.0-rc.1")],
    )

    result = resolve("foo", *specs)

    assert result.code == 3
    assert result.stdout.splitlines() == [
        "default/foo\t1.0.0",
        "extra/foo\t2.0.0-rc.1",
        "zeta/foo\t3.0.0",
    ]


def test_ambiguity_does_not_depend_on_source_order(indexes, resolve):
    first = indexes(default=[entry("foo")], extra=[entry("foo")])
    second = list(reversed(first))

    assert resolve("foo", *first).stdout == resolve("foo", *second).stdout


@pytest.mark.parametrize("src", ["default", "extra"])
def test_source_prefix_narrows_an_ambiguous_name(indexes, resolve, src):
    items = {"default": entry("foo", version="1.0.0"), "extra": entry("foo", version="2.0.0")}
    specs = indexes(default=[items["default"]], extra=[items["extra"]])

    result = resolve(f"{src}/foo", *specs)

    assert result.code == 0
    assert result.stdout == line(src, items[src])


@pytest.mark.parametrize(
    "arg",
    [
        pytest.param("baz", id="unknown-name"),
        pytest.param("extra/bar", id="other-source"),
        pytest.param("nowhere/foo", id="unknown-source"),
    ],
)
def test_not_found(indexes, resolve, arg):
    specs = indexes(default=[entry("foo"), entry("bar")], extra=[entry("foo")])

    result = resolve(arg, *specs)

    assert result.code == 1
    assert result.stdout == ""


def test_no_index_files_is_not_found(resolve):
    result = resolve("foo")

    assert result.code == 1
    assert result.stdout == ""


@pytest.mark.parametrize(
    "arg",
    ["Foo", "", "a/b/c", "/foo", "foo/", "Bad/foo", "extra/Foo", "foo@1.0.0", "../foo", "a\nb"],
    ids=repr,
)
def test_malformed_argument(indexes, resolve, arg):
    specs = indexes(default=[entry("foo")])

    result = resolve(arg, *specs)

    assert result.code == 2
    assert result.stdout == ""


# --- unsafe write access (#502) ----------------------------------------------------


def records(result):
    """Return the NUL-terminated records of ``sources_unsafe_paths`` as ``kind\\tpath`` strings."""
    assert result.stdout.endswith("\0") or result.stdout == ""
    return result.stdout.split("\0")[:-1]


@pytest.fixture
def unsafe_root(tingle_env):
    """Return the copied root, its source folders and files all at safe modes."""
    root = tingle_env.root
    for relative in ("sources/vendor", "sources/cache"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    for folder in ("sources", "sources/vendor", "sources/cache"):
        (root / folder).chmod(0o755)
    for relative in (
        "sources/default.json",
        "sources/vendor/b.json",
        "sources/vendor/a.json",
        "sources/cache/b.json",
        "sources/cache/a.json",
    ):
        write_file(root / relative, {})
        (root / relative).chmod(0o644)
    return root


def test_unsafe_paths_prints_nothing_when_every_mode_is_safe(lib, unsafe_root):
    result = lib("sources_unsafe_paths", unsafe_root)

    assert (result.code, result.stdout, result.stderr) == (0, "", "")


def test_unsafe_paths_lists_every_finding_in_the_documented_order(lib, unsafe_root):
    for relative in ("sources", "sources/vendor", "sources/cache"):
        (unsafe_root / relative).chmod(0o757)
    for relative in (
        "sources/default.json",
        "sources/vendor/b.json",
        "sources/vendor/a.json",
        "sources/cache/b.json",
        "sources/cache/a.json",
    ):
        (unsafe_root / relative).chmod(0o646)

    result = lib("sources_unsafe_paths", unsafe_root)

    assert result.code == 0
    assert result.stderr == ""
    assert records(result) == [
        "folder\tsources",
        "file\tsources/default.json",
        "folder\tsources/vendor",
        "file\tsources/vendor/a.json",
        "file\tsources/vendor/b.json",
        "folder\tsources/cache",
        "file\tsources/cache/a.json",
        "file\tsources/cache/b.json",
    ]


def test_unsafe_paths_skips_symlinks_dot_files_and_temporary_files(lib, unsafe_root):
    vendor = unsafe_root / "sources" / "vendor"
    for name in (".hidden.json", ".tingle-x.json", "c.json.tmp"):
        write_file(vendor / name, {})
        (vendor / name).chmod(0o666)
    (vendor / "link.json").symlink_to(vendor / "a.json")
    (vendor / "a.json").chmod(0o666)

    result = lib("sources_unsafe_paths", unsafe_root)

    assert records(result) == ["file\tsources/vendor/a.json"]


def test_unsafe_paths_judges_symlinked_folders_and_default_by_their_target(
    tingle_env, lib, unsafe_root
):
    real = tingle_env.tmp / "real_vendor"
    (unsafe_root / "sources" / "vendor").rename(real)
    (unsafe_root / "sources" / "vendor").symlink_to(real)
    real.chmod(0o757)
    target = tingle_env.tmp / "default_target.json"
    write_file(target, {})
    target.chmod(0o666)
    (unsafe_root / "sources" / "default.json").unlink()
    (unsafe_root / "sources" / "default.json").symlink_to(target)

    result = lib("sources_unsafe_paths", unsafe_root)

    assert records(result) == ["file\tsources/default.json", "folder\tsources/vendor"]


def test_unsafe_paths_with_no_sources_folder(tingle_env, lib):
    root = tingle_env.tmp / "empty_root"
    root.mkdir()

    result = lib("sources_unsafe_paths", root)

    assert (result.code, result.stdout, result.stderr) == (0, "", "")


def test_unsafe_paths_with_unreadable_folders_prints_nothing_on_stderr(
    lib, unsafe_root, non_root
):
    (unsafe_root / "sources" / "vendor").chmod(0)
    try:
        result = lib("sources_unsafe_paths", unsafe_root)
    finally:
        (unsafe_root / "sources" / "vendor").chmod(0o755)

    assert (result.code, result.stderr) == (0, "")


@pytest.mark.parametrize("unsafe", [True, False], ids=["unsafe", "safe"])
def test_warn_unsafe_prints_one_line_on_stderr_and_returns_zero(lib, unsafe_root, unsafe):
    if unsafe:
        (unsafe_root / "sources" / "vendor" / "a.json").chmod(0o666)
        (unsafe_root / "sources" / "cache").chmod(0o757)

    result = lib("sources_warn_unsafe", unsafe_root)

    assert result.code == 0
    assert result.stdout == ""
    assert result.stderr == (
        "tingle module: warning: other users can change the module sources; "
        "run 'tingle module check' for details\n"
        if unsafe
        else ""
    )


UNSAFE_PROBE = """
probe_unsafe() {
    local before after
    before="$(set +o; shopt -p; echo "flags=$-"; echo "LC_ALL=${LC_ALL-unset}"; trap -p)"
    sources_unsafe_paths "$1" > /dev/null 2>&1
    sources_warn_unsafe "$1" > /dev/null 2>&1
    after="$(set +o; shopt -p; echo "flags=$-"; echo "LC_ALL=${LC_ALL-unset}"; trap -p)"
    [ "$before" = "$after" ] || echo "state changed"
    echo done
}
"""


def test_unsafe_paths_leave_the_callers_shell_options_unchanged(
    tingle_env, call_fn, sources_lib, unsafe_root
):
    """No option, ``nullglob``, locale or trap is left changed for the caller."""
    (unsafe_root / "sources" / "vendor" / "a.json").chmod(0o666)
    probe = tingle_env.tmp / "unsafe_probe.sh"
    probe.write_text("#!/usr/bin/env bash\n. " + f'"{sources_lib}"\n' + UNSAFE_PROBE)

    result = call_fn(probe, "probe_unsafe", unsafe_root)

    assert result.stdout == "done\n"
    assert result.stderr == ""
