"""``tingle update --prune-images``: the old core image tags are removed after an update (#473).

``docker`` is a scripted shim (``DockerFake``) that logs every call. Web
installs are real installs of a signed release, served from ``file://``; each
published release carries its own ``shell/linux/VERSION``, the installed core
tag. A candidate is a release tag of one of the four core repositories other
than the installed one; it is kept when an installed module declares its image
or a container uses it.
"""

import json
import shutil
import subprocess

import pytest

from tests.shell.support.docker import DockerFake
from tests.shell.support.env import base_env, path_without
from tests.shell.support.modules import tree_state
from tests.shell.support.run import run_tingle as run_root_tingle

INSTALLED = "1.1.0"
TARGET = "1.2.0"

CORE = "darthjee/tingle"
RUBY = "darthjee/tingle_rubycritic"
JS = "darthjee/tingle_js_complexity"
PHP = "darthjee/tingle_php_complexity"

FLAG = "--prune-images"
NOTHING = "No old core image to remove"
USAGE = "usage: tingle update [--check] [--force] [--prune-images] [<version>]"
TOO_OLD = "tingle update: --prune-images requires a target version 1.1.0 or later"
NOT_INSTALLED = (
    "tingle update: --prune-images needs Docker, which is not installed; "
    "retry without --prune-images"
)
NOT_RUNNING = (
    "tingle update: --prune-images needs Docker, which is not running; "
    "start it or retry without --prune-images"
)


def removed(ref):
    return f"Removed image {ref}"


def would_remove(ref):
    return f"Would remove image {ref}"


def kept(ref, reason):
    return f"tingle update: kept image {ref} ({reason})"


def could_not_remove(ref):
    return (
        f"tingle update: could not remove image {ref}; remove it with 'docker image rm {ref}'"
    )


def image_lines(text):
    """Return the lines of ``text`` that report an image or the lack of one."""
    markers = ("Removed image ", "Would remove image ", NOTHING)
    return [line for line in text.splitlines() if line.startswith(markers)]


def set_core_tag(layout, version, root=None):
    """Write ``shell/linux/VERSION``, the tag core resolves its images from."""
    path = (root or layout.root) / "shell" / "linux" / "VERSION"
    path.write_text(f"{version}\n")


@pytest.fixture
def docker(tingle_env):
    return DockerFake(tingle_env)


@pytest.fixture
def kit(signing_kit):
    """A signed install of 1.1.0 whose installed core tag is 1.1.0."""
    set_core_tag(signing_kit.layout, INSTALLED)
    signing_kit.install(INSTALLED)
    for child in signing_kit.layout.tmpdir.iterdir():
        shutil.rmtree(child)
    signing_kit.server.set_latest(INSTALLED)
    return signing_kit


def publish(kit, version=TARGET, **options):
    """Publish ``version`` (signed by the pinned key) with that core tag; make it the latest."""
    set_core_tag(kit.layout, version)
    options.setdefault("signed_by", kit.key_a)
    kit.server.publish(version, ships=kit.key_a, **options)
    kit.server.set_latest(version)


def declare(kit, name, images):
    """Hand-place the module ``name`` declaring ``images`` in the installed root."""
    folder = kit.install_dir / "vendor" / name
    folder.mkdir(parents=True)
    (folder / "module.json").write_text(json.dumps({"name": name, "images": images}))


def assert_version(kit, version):
    assert kit.tingle_json()["version"] == version
    assert (kit.install_dir / "shell" / "linux" / "VERSION").read_text() == f"{version}\n"


# --- selection ----------------------------------------------------------------------------


def test_the_other_release_tags_are_removed_after_the_update(kit, docker):
    publish(kit)
    for repo, tag in [
        (CORE, INSTALLED),
        (CORE, TARGET),
        (CORE, "dev"),
        (CORE, "<none>"),
        ("darthjee/other", "1.0.0"),
        ("darthjee/tingle_x", "1.0.0"),
        ("registry.example.com/darthjee/tingle", "1.0.0"),
        (RUBY, "1.0.0"),
        (f"docker.io/{JS}", "0.9.0"),
        (PHP, "1.1.0-rc1"),
        (PHP, "2.0.0"),
    ]:
        docker.add_tag(repo, tag)

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    old = [
        f"{CORE}:{INSTALLED}",
        f"{JS}:0.9.0",
        f"{PHP}:1.1.0-rc1",
        f"{PHP}:2.0.0",
        f"{RUBY}:1.0.0",
    ]
    assert image_lines(result.stdout) == [removed(ref) for ref in old]
    assert docker.removals() == [["--", ref] for ref in old]
    assert_version(kit, TARGET)
    assert result.stdout.index("was updated to") < result.stdout.index("Removed image")


def test_docker_is_read_once_and_nothing_is_forced(kit, docker):
    publish(kit)
    docker.add_tag(CORE, "1.0.0")
    docker.add_tag(RUBY, "1.0.0")

    assert kit.update(FLAG).code == 0

    calls = docker.calls()
    assert [call for call in calls if call[:2] == ["image", "ls"]] == [
        ["image", "ls", "--no-trunc", "--format", "{{.Repository}}\\t{{.Tag}}\\t{{.ID}}"]
    ]
    assert [call for call in calls if call[0] == "ps"] == [
        ["ps", "-a", "--no-trunc", "--format", "{{.Image}}"]
    ]
    for call in calls:
        assert "-f" not in call
        assert "--force" not in call
        assert "prune" not in call


def test_nothing_to_remove(kit, docker):
    publish(kit)
    docker.add_tag(CORE, TARGET)
    docker.add_tag(CORE, "dev")

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    assert image_lines(result.stdout) == [NOTHING]
    assert docker.removals() == []


def test_without_the_flag_docker_is_never_called(kit, docker):
    """The default is unchanged, even with the handoff variable already in the environment."""
    publish(kit)
    docker.add_tag(CORE, "1.0.0")

    result = kit.update(env={"TINGLE_UPDATE_PRUNE_IMAGES": "1"})

    assert result.code == 0, result.stderr
    assert image_lines(result.stdout) == []
    assert docker.calls() == []
    assert_version(kit, TARGET)


def test_the_flag_combines_with_a_pin_and_force_in_any_position(kit, docker):
    publish(kit)
    docker.add_tag(CORE, "1.0.0")
    main = kit.install_dir / "shell" / "update" / "main.sh"
    main.write_text(main.read_text() + "# local edit\n")

    result = kit.update(TARGET, FLAG, "--force")

    assert result.code == 0, result.stderr
    assert image_lines(result.stdout) == [removed(f"{CORE}:1.0.0")]
    assert_version(kit, TARGET)


# --- the up-to-date run -------------------------------------------------------------------


def test_an_up_to_date_install_is_pruned(kit, docker):
    docker.add_tag(CORE, "1.0.0")
    docker.add_tag(CORE, INSTALLED)

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    assert result.stdout.splitlines()[-2:] == [
        f"tingle is already up to date ({INSTALLED})",
        removed(f"{CORE}:1.0.0"),
    ]
    assert docker.removals() == [["--", f"{CORE}:1.0.0"]]


def test_an_unreadable_core_tag_removes_nothing(kit, docker):
    docker.add_tag(CORE, INSTALLED)
    (kit.install_dir / "shell" / "linux" / "VERSION").unlink()

    result = kit.update(FLAG)

    assert result.code == 1
    assert result.stderr.splitlines() == [
        "tingle update: could not read the installed core tag; no image was removed"
    ]
    assert docker.removals() == []


@pytest.mark.parametrize(
    ("call", "message"),
    [
        pytest.param("image ls *", "could not list the Docker images", id="image-ls"),
        pytest.param("ps -a *", "could not list the Docker containers", id="ps"),
    ],
)
def test_a_failed_listing_removes_nothing(kit, docker, call, message):
    docker.add_tag(CORE, "1.0.0")
    docker.fail_on(call)

    result = kit.update(FLAG)

    assert result.code == 1
    assert result.stderr.splitlines() == [f"tingle update: {message}; no image was removed"]
    assert docker.removals() == []


# --- keep rules ---------------------------------------------------------------------------


def test_images_declared_by_a_module_are_kept(kit, docker):
    """By tag, by digest, and by another reference to the same image."""
    by_tag = f"{CORE}:1.0.0"
    by_digest = f"{RUBY}@sha256:abc"
    by_retag = "local/retagged:x"
    docker.add_tag(CORE, "1.0.0")
    docker.add(by_digest, docker.add_tag(RUBY, "1.0.0"))
    docker.add(by_retag, docker.add_tag(JS, "1.0.0"))
    docker.add_tag(PHP, "1.0.0")
    declare(kit, "bytag", [by_tag, "-v", "gone:1"])
    declare(kit, "digest", [by_digest])
    declare(kit, "retag", [by_retag])

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    assert result.stderr.splitlines() == [
        kept(by_tag, "used by module bytag"),
        kept(f"{JS}:1.0.0", "used by module retag"),
        kept(f"{RUBY}:1.0.0", "used by module digest"),
    ]
    assert docker.removals() == [["--", f"{PHP}:1.0.0"]]
    assert all("-v" not in call for call in docker.calls())


def test_images_used_by_a_container_are_kept(kit, docker):
    """A container shows the tag, or the bare ID once its tag moved."""
    docker.add_tag(CORE, "1.0.0")
    moved = docker.add_tag(RUBY, "1.0.0")
    docker.add_tag(PHP, "1.0.0")
    docker.use(f"{CORE}:1.0.0")
    docker.use(f"{CORE}:1.0.0")
    docker.use_id(moved)
    docker.containers.append("removed/image:1")
    docker.write()

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    assert result.stderr.splitlines() == [
        kept(f"{CORE}:1.0.0", "in use by a container"),
        kept(f"{RUBY}:1.0.0", "in use by a container"),
    ]
    assert docker.removals() == [["--", f"{PHP}:1.0.0"]]


def test_a_malformed_images_list_is_ignored_with_a_warning(kit, docker):
    docker.add_tag(CORE, "1.0.0")
    declare(kit, "broken", "not-a-list")

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    assert result.stderr.splitlines() == [
        "tingle update: ignoring malformed images list of module broken"
    ]
    assert docker.removals() == [["--", f"{CORE}:1.0.0"]]


def test_a_staging_folder_and_a_symlink_are_not_modules(kit, docker):
    docker.add_tag(CORE, "1.0.0")
    declare(kit, ".other.tingle-new", [f"{CORE}:1.0.0"])
    declare(kit, "Bad", [f"{CORE}:1.0.0"])
    elsewhere = kit.layout.outside / "linked"
    elsewhere.mkdir()
    (elsewhere / "module.json").write_text(json.dumps({"images": [f"{CORE}:1.0.0"]}))
    (kit.install_dir / "vendor" / "linked").symlink_to(elsewhere)

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    assert result.stderr == ""
    assert docker.removals() == [["--", f"{CORE}:1.0.0"]]


def test_the_keep_rules_apply_after_an_update(kit, docker):
    publish(kit)
    docker.add_tag(CORE, "1.0.0")
    docker.add_tag(CORE, INSTALLED)
    declare(kit, "hello", [f"{CORE}:1.0.0"])

    result = kit.update(FLAG)

    assert result.code == 0, result.stderr
    assert kept(f"{CORE}:1.0.0", "used by module hello") in result.stderr.splitlines()
    assert docker.removals() == [["--", f"{CORE}:{INSTALLED}"]]


# --- preflight ----------------------------------------------------------------------------


@pytest.fixture
def untouched(kit, docker, fake_command, calls):
    """Return ``untouched(result, message)``: refused before any download or change."""
    publish(kit)
    docker.add_tag(CORE, "1.0.0")
    fake_command("curl")
    before = tree_state(kit.install_dir)

    def _untouched(result, message):
        assert result.code == 1
        assert result.stdout == ""
        assert result.stderr.splitlines() == [message]
        assert calls("curl") == []
        assert docker.removals() == []
        assert tree_state(kit.install_dir) == before
        assert list(kit.layout.tmpdir.iterdir()) == []

    return _untouched


def test_docker_not_installed(kit, tingle_env, allow_command, untouched):
    allow_command("docker")

    result = kit.update(FLAG, env={"PATH": path_without(tingle_env, "docker")})

    untouched(result, NOT_INSTALLED)


@pytest.mark.parametrize("extra", [[], ["--check"]], ids=["update", "check"])
def test_docker_daemon_down(kit, docker, untouched, extra):
    docker.fail_on("info", 1, "Cannot connect to the Docker daemon")

    result = kit.update(*extra, FLAG)

    untouched(result, NOT_RUNNING)
    assert docker.calls() == [["info"]]


def test_docker_info_hangs_until_the_watchdog_kills_it(kit, docker, fake_command, calls):
    """The 10 s timeout is shortened in the installed helper."""
    publish(kit)
    helper = kit.install_dir / "install" / "docker.sh"
    text = helper.read_text()
    assert "\nDOCKER_TIMEOUT=10\n" in text
    helper.write_text(text.replace("\nDOCKER_TIMEOUT=10\n", "\nDOCKER_TIMEOUT=1\n"))
    docker.hang_on("info", 20)
    fake_command("curl")

    result = kit.update(FLAG)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [NOT_RUNNING]
    assert calls("curl") == []
    assert_version(kit, INSTALLED)


# --- order: only after a successful update ------------------------------------------------


def test_local_edits_without_force_remove_nothing(kit, docker):
    publish(kit)
    docker.add_tag(CORE, "1.0.0")
    main = kit.install_dir / "shell" / "update" / "main.sh"
    main.write_text(main.read_text() + "# local edit\n")

    result = kit.update(FLAG)

    assert result.code == 1
    assert "these shipped files were edited locally" in result.stderr
    assert docker.calls() == [["info"]]
    assert_version(kit, INSTALLED)


def test_a_bad_signature_removes_nothing(kit, docker):
    publish(kit, signed_by=kit.key_b)
    docker.add_tag(CORE, "1.0.0")

    result = kit.update(FLAG)

    assert result.code == 1
    assert "signature verification failed" in result.stderr
    assert docker.calls() == [["info"]]
    assert_version(kit, INSTALLED)


# --- docker image rm fails ----------------------------------------------------------------


@pytest.mark.parametrize("latest", [INSTALLED, TARGET], ids=["up-to-date", "update"])
def test_a_failed_removal_exits_1_and_keeps_the_update(kit, docker, latest):
    if latest == TARGET:
        publish(kit)
    docker.add_tag(CORE, "1.0.0")
    docker.add_tag(RUBY, "1.0.0")
    docker.fail_on(f"image rm -- {CORE}:1.0.0", 1, "conflict")

    result = kit.update(FLAG)

    assert result.code == 1
    assert image_lines(result.stdout) == [removed(f"{RUBY}:1.0.0")]
    assert result.stderr.splitlines()[-1] == could_not_remove(f"{CORE}:1.0.0")
    assert_version(kit, latest)
    assert not (kit.install_dir / ".tingle-update.lock").exists()
    assert list(kit.layout.tmpdir.iterdir()) == []


# --- --check ------------------------------------------------------------------------------


def test_check_lists_what_the_update_would_remove(kit, docker):
    """The target's tag counts as the installed one; nothing is removed or changed."""
    publish(kit)
    docker.add_tag(CORE, INSTALLED)
    docker.add_tag(CORE, TARGET)
    docker.add_tag(RUBY, "1.0.0")
    docker.use(f"{RUBY}:1.0.0")
    before = tree_state(kit.install_dir)

    result = kit.update("--check", FLAG)

    assert result.code == 0, result.stderr
    assert f"{INSTALLED} → {TARGET}" in result.stdout.splitlines()
    assert image_lines(result.stdout) == [would_remove(f"{CORE}:{INSTALLED}")]
    assert result.stderr.splitlines() == [kept(f"{RUBY}:1.0.0", "in use by a container")]
    assert docker.removals() == []
    assert tree_state(kit.install_dir) == before


def test_check_of_an_up_to_date_install(kit, docker):
    docker.add_tag(CORE, "1.0.0")

    result = kit.update("--check", FLAG)

    assert result.code == 0, result.stderr
    assert result.stdout.splitlines()[-2:] == [
        f"tingle is already up to date ({INSTALLED})",
        would_remove(f"{CORE}:1.0.0"),
    ]
    assert docker.removals() == []


# --- target too old, usage ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("args", "env"),
    [
        pytest.param([FLAG, "1.0.0"], {}, id="argument"),
        pytest.param(["1.1.0-rc1", FLAG], {}, id="pre-release"),
        pytest.param([FLAG], {"TINGLE_VERSION": "1.0.0"}, id="env"),
        pytest.param(["--check", FLAG, "0.9.0"], {}, id="check"),
    ],
)
def test_a_pinned_target_too_old_is_refused_before_any_network_call(
    kit, docker, fake_command, calls, args, env
):
    fake_command("curl")
    before = tree_state(kit.install_dir)

    result = kit.update(*args, env=env)

    assert result.code == 1
    assert result.stderr.splitlines() == [TOO_OLD]
    assert calls("curl") == []
    assert docker.calls() == [["info"]]
    assert tree_state(kit.install_dir) == before


def test_a_latest_release_too_old_is_refused(kit, docker):
    kit.server.set_latest("1.0.0")

    result = kit.update(FLAG)

    assert result.code == 1
    assert result.stderr.splitlines() == [TOO_OLD]
    assert docker.removals() == []
    assert_version(kit, INSTALLED)


def test_usage_names_the_flag(run_tingle):
    result = run_tingle(["update", "--prune"])

    assert result.code == 1
    assert result.stderr.splitlines() == ["tingle update: unknown option '--prune'", USAGE]


# --- git checkout -------------------------------------------------------------------------


class Checkout:
    """A clone of a git copy of the root, with its upstream."""

    def __init__(self, layout):
        self.layout = layout
        self.upstream = layout.tmp / "upstream"
        self.path = layout.tmp / "checkout"
        shutil.copytree(layout.root, self.upstream, symlinks=True)
        set_core_tag(layout, INSTALLED, self.upstream)
        self.git(self.upstream, "init", "-q")
        self.commit()
        self.git(layout.tmp, "clone", "-q", str(self.upstream), str(self.path))

    def git(self, folder, *args):
        """Run the real ``git`` in ``folder`` with a throwaway identity; assert success."""
        identity = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
        result = subprocess.run(
            ["git", "-C", str(folder), *identity, *args],
            env={**base_env(self.layout), "GIT_CONFIG_NOSYSTEM": "1"},
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == 0, result.stderr

    def commit(self):
        self.git(self.upstream, "add", "-A")
        self.git(self.upstream, "commit", "-q", "-m", "change")

    def advance(self, version=TARGET):
        """Commit a new core tag upstream, so the checkout is one commit behind."""
        set_core_tag(self.layout, version, self.upstream)
        self.commit()

    def core_tag(self):
        return (self.path / "shell" / "linux" / "VERSION").read_text().strip()

    def update(self, *args):
        return run_root_tingle(self.layout, ["update", *args], root=self.path)


@pytest.fixture
def checkout(tingle_env, allow_command):
    allow_command("git")
    return Checkout(tingle_env)


def test_git_update_prunes_after_the_pull_and_the_install(checkout, docker):
    checkout.advance()
    docker.add_tag(CORE, INSTALLED)
    docker.add_tag(CORE, TARGET)

    result = checkout.update(FLAG)

    assert result.code == 0, result.stderr
    assert checkout.core_tag() == TARGET
    assert image_lines(result.stdout) == [removed(f"{CORE}:{INSTALLED}")]
    assert (checkout.layout.home / ".bashrc").exists()
    assert docker.removals() == [["--", f"{CORE}:{INSTALLED}"]]


def test_git_update_without_the_flag_never_calls_docker(checkout, docker):
    checkout.advance()
    docker.add_tag(CORE, "1.0.0")

    result = checkout.update()

    assert result.code == 0, result.stderr
    assert checkout.core_tag() == TARGET
    assert docker.calls() == []


def test_git_up_to_date_is_pruned(checkout, docker):
    docker.add_tag(CORE, "1.0.0")
    docker.add_tag(CORE, INSTALLED)

    result = checkout.update(FLAG)

    assert result.code == 0, result.stderr
    assert "tingle is already up to date" in result.stdout
    assert image_lines(result.stdout) == [removed(f"{CORE}:1.0.0")]


def test_git_check_of_an_up_to_date_checkout_only_lists(checkout, docker):
    """The current core tag counts as the installed one; nothing is removed."""
    docker.add_tag(CORE, "1.0.0")
    docker.add_tag(CORE, INSTALLED)

    result = checkout.update("--check", FLAG)

    assert result.code == 0, result.stderr
    assert "tingle is already up to date" in result.stdout
    assert image_lines(result.stdout) == [would_remove(f"{CORE}:1.0.0")]
    assert docker.removals() == []


def working_tree(folder):
    """Return ``tree_state`` of ``folder`` without ``.git``, which the fetch writes to."""
    return {
        name: state for name, state in tree_state(folder).items() if name.split("/")[0] != ".git"
    }


def test_git_check_behind_assumes_the_upstream_core_tag(checkout, docker):
    """It lists what the real run would remove; nothing is pulled or removed."""
    checkout.advance()
    docker.add_tag(CORE, INSTALLED)
    docker.add_tag(CORE, TARGET)
    before = working_tree(checkout.path)

    result = checkout.update("--check", FLAG)

    assert result.code == 0, result.stderr
    assert "1 commit(s) behind" in result.stdout
    assert image_lines(result.stdout) == [would_remove(f"{CORE}:{INSTALLED}")]
    assert checkout.core_tag() == INSTALLED
    assert working_tree(checkout.path) == before
    assert docker.removals() == []


def test_git_check_falls_back_to_the_current_core_tag(checkout, docker):
    """The upstream's ``shell/linux/VERSION`` cannot be read."""
    (checkout.upstream / "shell" / "linux" / "VERSION").unlink()
    checkout.commit()
    docker.add_tag(CORE, INSTALLED)
    docker.add_tag(CORE, TARGET)

    result = checkout.update("--check", FLAG)

    assert result.code == 0, result.stderr
    assert "1 commit(s) behind" in result.stdout
    assert image_lines(result.stdout) == [would_remove(f"{CORE}:{TARGET}")]
    assert docker.removals() == []


def test_git_docker_down_pulls_nothing(checkout, docker):
    checkout.advance()
    docker.fail_on("info")

    result = checkout.update(FLAG)

    assert result.code == 1
    assert result.stderr.splitlines() == [NOT_RUNNING]
    assert checkout.core_tag() == INSTALLED


def test_git_failed_install_removes_nothing(checkout, docker):
    """The pulled `tingle install` fails: its status is kept and nothing is removed."""
    installer = checkout.upstream / "shell" / "install" / "executor.sh"
    installer.write_text("#!/usr/bin/env bash\nexit 3\n")
    checkout.advance()
    docker.add_tag(CORE, "1.0.0")

    result = checkout.update(FLAG)

    assert result.code == 3, result.stderr
    assert checkout.core_tag() == TARGET
    assert docker.calls() == [["info"]]
    assert image_lines(result.stdout) == []


def test_git_failed_removal_exits_1_and_keeps_the_pull(checkout, docker):
    checkout.advance()
    docker.add_tag(CORE, "1.0.0")
    docker.fail_on("image rm *")

    result = checkout.update(FLAG)

    assert result.code == 1
    assert result.stderr.splitlines()[-1] == could_not_remove(f"{CORE}:1.0.0")
    assert checkout.core_tag() == TARGET
