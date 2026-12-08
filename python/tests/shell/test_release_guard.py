"""Release guards of ``scripts/release_cli.sh build``: sensitive files and vendor paths."""

import hashlib
import shutil
import zipfile

import pytest

from tests.shell.support.repo import repo_root
from tests.shell.support.run import _run

TAG = "1.2.3"
ZIP_NAME = f"tingle-{TAG}.zip"
VENDOR_MESSAGE = "release_cli.sh: refusing to package vendor paths:"
SENSITIVE_MESSAGE = "release_cli.sh: refusing to package sensitive-looking files:"
CONTROL_MESSAGE = "release_cli.sh: refusing to package paths with control characters:"
BASE_FILES = ("bin/tingle", "commands/core.json")
WIDE_INCLUDES = "bin commands vendor sources"


class ReleaseRepo:
    """A throwaway git repository holding a copy of ``release_cli.sh``."""

    def __init__(self, layout, path):
        self.layout = layout
        self.path = path

    def _git(self, *args):
        result = _run(
            ["git", *args],
            self.layout,
            {"GIT_CONFIG_NOSYSTEM": "1"},
            30,
            self.path,
        )
        assert result.code == 0, result.stderr
        return result

    def write(self, name, content="x\n"):
        """Write ``name`` on disk, without tracking it."""
        target = self.path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def track(self, *names):
        """Write each of ``names`` and add it to the git index (forced)."""
        for name in names:
            self.write(name)
        self._git("add", "-f", "--", *names)

    def widen_includes(self, includes=WIDE_INCLUDES):
        """Rewrite the ``INCLUDES=`` line of the script copy."""
        script = self.path / "scripts" / "release_cli.sh"
        lines = [
            f'INCLUDES="{includes}"' if line.startswith("INCLUDES=") else line
            for line in script.read_text().splitlines()
        ]
        script.write_text("\n".join(lines) + "\n")

    def build(self):
        """Run ``release_cli.sh build`` in the repository."""
        return _run(
            ["bash", "scripts/release_cli.sh", "build", TAG],
            self.layout,
            {"GIT_CONFIG_NOSYSTEM": "1"},
            60,
            self.path,
        )

    @property
    def dist(self):
        return self.path / "dist"

    def zip_entries(self):
        """Return the entry names of the built zip."""
        with zipfile.ZipFile(self.dist / ZIP_NAME) as archive:
            return archive.namelist()

    def manifest_paths(self):
        """Return the paths listed in the MANIFEST of the built zip."""
        with zipfile.ZipFile(self.dist / ZIP_NAME) as archive:
            text = archive.read("MANIFEST").decode()
        return [line.split("  ", 1)[1] for line in text.splitlines() if line]


@pytest.fixture
def release_repo(tingle_env, allow_command):
    """Return a git repository with the release script and a minimal tracked tree."""
    allow_command("git")
    path = tingle_env.tmp / "release_repo"
    (path / "scripts").mkdir(parents=True)
    shutil.copy(repo_root() / "scripts" / "release_cli.sh", path / "scripts" / "release_cli.sh")
    repo = ReleaseRepo(tingle_env, path)
    repo._git("init", "-q")
    repo.track(*BASE_FILES)
    return repo


def assert_no_dist_zip(repo):
    assert not (repo.dist / ZIP_NAME).exists()
    assert not (repo.dist / f"{ZIP_NAME}.sha256").exists()


def test_tracked_commands_vendor_is_refused(release_repo):
    """A tracked ``commands/vendor/`` file makes the build exit 1 and write no artifact."""
    release_repo.track("commands/vendor/x.json")

    result = release_repo.build()

    assert result.code == 1
    assert VENDOR_MESSAGE in result.stderr
    assert "commands/vendor/x.json" in result.stderr
    assert_no_dist_zip(release_repo)


@pytest.mark.parametrize("path", ["vendor/x", "sources/vendor/x.json", "sources/cache/x.json"])
def test_other_vendor_roots_are_refused(release_repo, path):
    """``vendor/``, ``sources/vendor/`` and ``sources/cache/`` are refused too."""
    release_repo.widen_includes()
    release_repo.track(path)

    result = release_repo.build()

    assert result.code == 1
    assert VENDOR_MESSAGE in result.stderr
    assert path in result.stderr
    assert_no_dist_zip(release_repo)


def test_refusal_leaves_dist_untouched(release_repo):
    """An existing zip and checksum are byte-identical after a refusal."""
    release_repo.dist.mkdir()
    zip_path = release_repo.dist / ZIP_NAME
    sha_path = release_repo.dist / f"{ZIP_NAME}.sha256"
    zip_path.write_bytes(b"old zip \x00\xff bytes")
    sha_path.write_bytes(b"old sha\n")
    release_repo.track("commands/vendor/x.json")

    result = release_repo.build()

    assert result.code == 1
    assert zip_path.read_bytes() == b"old zip \x00\xff bytes"
    assert sha_path.read_bytes() == b"old sha\n"


def test_sensitive_check_runs_first(release_repo):
    """A file that is both vendor and sensitive prints only the sensitive message."""
    release_repo.track("commands/vendor/.env")

    result = release_repo.build()

    assert result.code == 1
    assert SENSITIVE_MESSAGE in result.stderr
    assert VENDOR_MESSAGE not in result.stderr


@pytest.mark.parametrize(
    "path", ["commands/vendorized/x.json", "commands/Vendor/x.json", "commands/foo/vendor/x.json"]
)
def test_lookalike_paths_are_packaged(release_repo, path):
    """Prefix look-alikes, other cases and nested ``vendor`` folders are not vendor paths."""
    release_repo.track(path)

    result = release_repo.build()

    assert result.code == 0, result.stderr
    assert path in release_repo.zip_entries()
    assert path in release_repo.manifest_paths()


def test_untracked_vendor_files_are_ignored(release_repo):
    """Vendor and cache files on disk that git does not track never reach the zip."""
    release_repo.widen_includes()
    untracked = [
        "commands/vendor/x.json",
        "vendor/m/main.sh",
        "sources/vendor/s.json",
        "sources/cache/c.json",
    ]
    for name in untracked:
        release_repo.write(name)

    result = release_repo.build()

    assert result.code == 0, result.stderr
    entries = release_repo.zip_entries()
    manifest = release_repo.manifest_paths()
    for name in untracked:
        assert name not in entries
        assert name not in manifest


def test_non_ascii_vendor_path_is_refused_by_real_name(release_repo):
    """A non-ASCII name under ``commands/vendor/`` is not C-quoted past the guard."""
    release_repo.track("commands/vendor/é.json")

    result = release_repo.build()

    assert result.code == 1
    assert VENDOR_MESSAGE in result.stderr
    assert "commands/vendor/é.json" in result.stderr
    assert "\\303\\251" not in result.stderr
    assert_no_dist_zip(release_repo)


def test_non_ascii_sensitive_path_is_refused(release_repo):
    """A sensitive file inside a non-ASCII folder is still refused."""
    release_repo.track("bin/é/.env")

    result = release_repo.build()

    assert result.code == 1
    assert SENSITIVE_MESSAGE in result.stderr
    assert_no_dist_zip(release_repo)


def _entry_names(repo):
    """Return the zip entry names as real strings, whatever the UTF-8 flag says."""
    with zipfile.ZipFile(repo.dist / ZIP_NAME) as archive:
        names = []
        for info in archive.infolist():
            if info.flag_bits & 0x800:
                names.append(info.filename)
            else:
                names.append(info.filename.encode("cp437").decode("utf-8"))
        return names


@pytest.mark.parametrize("name", ["bin/é", 'bin/a"q', "bin/b\\s", "bin/sp ace"])
def test_unusual_real_names_are_packaged(release_repo, name):
    """Non-ASCII, quote, backslash and space names are packaged under their real name."""
    content = f"content of {name}\n"
    release_repo.write(name, content)
    release_repo._git("add", "-f", "--", name)

    result = release_repo.build()

    assert result.code == 0, result.stderr
    assert name in _entry_names(release_repo)
    assert name in release_repo.manifest_paths()
    expected = hashlib.sha256(content.encode()).hexdigest()
    with zipfile.ZipFile(release_repo.dist / ZIP_NAME) as archive:
        lines = archive.read("MANIFEST").decode().splitlines()
    assert f"{expected}  {name}" in lines


@pytest.mark.parametrize("name", ["bin/t\tab", "bin/nl\nx"])
def test_control_character_paths_are_refused(release_repo, name):
    """A tab or newline in a tracked path is refused and never written raw to stderr."""
    release_repo.track(name)

    result = release_repo.build()

    assert result.code == 1
    assert CONTROL_MESSAGE in result.stderr
    assert name not in result.stderr
    assert "\t" not in result.stderr
    assert_no_dist_zip(release_repo)


def test_control_character_check_runs_first(release_repo):
    """A control-character path under ``commands/vendor/`` prints only the control message."""
    release_repo.track("commands/vendor/t\tab")

    result = release_repo.build()

    assert result.code == 1
    assert CONTROL_MESSAGE in result.stderr
    assert VENDOR_MESSAGE not in result.stderr
    assert SENSITIVE_MESSAGE not in result.stderr


def test_control_character_refusal_leaves_dist_untouched(release_repo):
    """An existing zip and checksum are byte-identical after a control-character refusal."""
    release_repo.dist.mkdir()
    zip_path = release_repo.dist / ZIP_NAME
    sha_path = release_repo.dist / f"{ZIP_NAME}.sha256"
    zip_path.write_bytes(b"old zip \x00\xff bytes")
    sha_path.write_bytes(b"old sha\n")
    release_repo.track("bin/t\tab")

    result = release_repo.build()

    assert result.code == 1
    assert zip_path.read_bytes() == b"old zip \x00\xff bytes"
    assert sha_path.read_bytes() == b"old sha\n"


GENERATED_MESSAGE = "release_cli.sh: sources/default.json is generated by the build; untrack it"


def test_tracked_default_source_is_refused(release_repo):
    """``sources/default.json`` is generated from the tag: a tracked copy refuses the build."""
    release_repo.track("sources/default.json")

    result = release_repo.build()

    assert result.code == 1
    assert result.stderr == GENERATED_MESSAGE + "\n"
    assert_no_dist_zip(release_repo)


def test_tracked_default_source_refusal_leaves_dist_untouched(release_repo):
    release_repo.dist.mkdir()
    zip_path = release_repo.dist / ZIP_NAME
    zip_path.write_bytes(b"old zip")
    release_repo.track("sources/default.json")

    result = release_repo.build()

    assert result.code == 1
    assert zip_path.read_bytes() == b"old zip"


@pytest.mark.parametrize("path", ["sources/vendor/x.json", "sources/cache/x.json"])
def test_tracked_sources_vendor_and_cache_are_refused_by_the_real_allowlist(release_repo, path):
    """``sources/`` is in the real ``INCLUDES`` now: its user folders stay refused."""
    release_repo.track("sources/index/default.json", path)

    result = release_repo.build()

    assert result.code == 1
    assert VENDOR_MESSAGE in result.stderr
    assert path in result.stderr
    assert_no_dist_zip(release_repo)
