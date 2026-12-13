"""The catalog's test doubles: the fake ``curl`` and the index helpers (#401).

``FakeCurl`` is built on ``fake_command`` in replace mode, so it overrides the
default ``curl`` guard and logs every call (``calls(layout, "curl")``). It
stands in for the HTTPS sources: it serves the bytes registered for a URL into
the ``-o`` file, and fails on demand:

- an unknown URL, or ``fail(url)``: exit 22 (an HTTP error, as ``curl -f``);
- ``timeout(url)``: exit 28 at once;
- ``fail(url, status)``: any other exit status.

There is no ``file://`` escape hatch and no test hook in tingle's code: the
shell under test calls ``curl`` as it always does, and HTTPS-only stays
enforced by the real ``curl`` in the TLS tests (``support/tls.py``).

``FakeCurl.lock_seen`` lists the calls during which ``<root>/.tingle-update.lock``
existed, so a test can show the fetch runs outside the lock.
"""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path
from typing import TYPE_CHECKING

from tests.shell.support import fakes
from tests.shell.support.install import LOCK

if TYPE_CHECKING:
    from tests.shell.support.root import ShellEnv

# The options of the index fetch and of the zip download (module.md
# "Refresh and storage", "Fetch step contract"), as the fake sees them.
INDEX_OPTIONS = [
    "-q",
    "-fsSL",
    "--proto",
    "=https",
    "--proto-redir",
    "=https",
    "--connect-timeout",
    "10",
    "--max-time",
    "30",
    "--max-filesize",
    "1048576",
]
ZIP_OPTIONS = [
    "-q",
    "-fsSL",
    "--proto",
    "=https",
    "--proto-redir",
    "=https",
    "--connect-timeout",
    "10",
    "--speed-limit",
    "1024",
    "--speed-time",
    "30",
]

# The options that take a value, skipped when looking for the URL.
_VALUE_OPTIONS = (
    "--proto",
    "--proto-redir",
    "--connect-timeout",
    "--max-time",
    "--max-filesize",
    "--speed-limit",
    "--speed-time",
)

_BODY = """served={served}
lock={lock}
out=""
url=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        -o) out="$2"; shift ;;
        {value_options}) shift ;;
        -*) ;;
        *) url="$1" ;;
    esac
    shift
done
if [ -e "$lock" ]; then
    printf '%s\\n' "$url" >> "$served/.lock_seen"
fi
key="$(printf '%s' "$url" | sed 's/[^A-Za-z0-9._-]/_/g')"
if [ -f "$served/$key.status" ]; then
    status="$(cat "$served/$key.status")"
    printf 'curl: (%s) fake failure for %s\\n' "$status" "$url" >&2
    exit "$status"
fi
if [ -f "$served/$key" ]; then
    cat "$served/$key" > "$out" || exit 23
    exit 0
fi
printf 'curl: (22) The requested URL returned error: 404\\n' >&2
exit 22
"""


def url_key(url: str) -> str:
    """Return the file name the fake stores ``url``'s response under."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", url)


class FakeCurl:
    """The fake ``curl`` of one test: serves registered URLs, logs calls, fails on demand."""

    def __init__(self, layout: ShellEnv, rules=()):
        self.layout = layout
        self.served = layout.tmp / "served"
        self.served.mkdir(exist_ok=True)
        body = _BODY.format(
            served=shlex.quote(str(self.served)),
            lock=shlex.quote(str(layout.root / LOCK)),
            value_options="|".join(_VALUE_OPTIONS),
        )
        fakes.fake_command(layout, "curl", "replace", rules, body=body)

    def serve(self, url: str, data) -> None:
        """Serve ``data`` (``bytes``, ``str``, a ``dict`` as JSON, or a ``Path``) at ``url``."""
        if isinstance(data, Path):
            data = data.read_bytes()
        elif isinstance(data, dict):
            data = json.dumps(data).encode()
        elif isinstance(data, str):
            data = data.encode()
        (self.served / f"{url_key(url)}.status").unlink(missing_ok=True)
        (self.served / url_key(url)).write_bytes(data)

    def fail(self, url: str, status: int = 22) -> None:
        """Make every fetch of ``url`` fail with ``status`` (22: an HTTP error)."""
        (self.served / f"{url_key(url)}.status").write_text(f"{status}\n")

    def timeout(self, url: str) -> None:
        """Make every fetch of ``url`` time out (exit 28) at once."""
        self.fail(url, 28)

    def calls(self) -> list[list[str]]:
        """Return every logged call, each as its exact argument list."""
        return fakes.calls(self.layout, "curl")

    def urls(self) -> list[str]:
        """Return the URL of every logged call, in order."""
        return [call[-1] for call in self.calls()]

    def reset(self) -> None:
        """Forget the calls logged so far."""
        (self.layout.calls_dir / "curl").unlink(missing_ok=True)

    @property
    def lock_seen(self) -> list[str]:
        """Return the URLs fetched while the install root's lock existed."""
        seen = self.served / ".lock_seen"
        return seen.read_text().splitlines() if seen.exists() else []


def index(*entries) -> dict:
    """Return a ``format: 1`` index listing ``entries``."""
    return {"format": 1, "modules": list(entries)}


def entry(name: str, url: str, sha256: str, version: str = "1.0.0") -> dict:
    """Return one index entry."""
    return {"name": name, "version": version, "url": url, "sha256": sha256}


def write_source(root: Path, name: str, url: str) -> Path:
    """Write the source file of ``name``: ``sources/default.json`` or ``sources/vendor/<name>.json``."""
    if name == "default":
        path = Path(root) / "sources" / "default.json"
    else:
        path = Path(root) / "sources" / "vendor" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"format": 1, "url": url}))
    return path


def cache_path(root: Path, name: str) -> Path:
    """Return ``sources/cache/<name>.json`` under ``root``."""
    return Path(root) / "sources" / "cache" / f"{name}.json"


def write_cache(root: Path, name: str, data, url: str = "", fetched_at: str = "") -> Path:
    """Hand-place a cache file: ``data`` (an index ``dict`` plus ``url``/``fetched_at``) or raw."""
    path = cache_path(root, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, dict):
        data = {**data, "fetched_at": fetched_at or "2026-12-01T00:00:00Z", "url": url}
        path.write_text(json.dumps(data))
    elif isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(data)
    return path


def write_catalog(root: Path, source: str, *entries, url: str | None = None) -> Path:
    """Write the source file of ``source`` and a cache file listing ``entries``.

    A hand-placed catalog for the read-only commands (``show``): no fetch, no
    ``refresh``. ``url`` is the source's index URL (``https://<source>.test/index.json``
    by default). Returns the cache file.
    """
    url = url or f"https://{source}.test/index.json"
    write_source(root, source, url)
    return write_cache(root, source, index(*entries), url=url)
