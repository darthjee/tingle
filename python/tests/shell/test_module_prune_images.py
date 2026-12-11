"""``--prune-images`` of ``tingle module remove`` and ``install --replace`` (#410).

No test needs a real Docker daemon: ``docker`` is a scripted shim (``fake_docker``)
that logs every call, so each test asserts the exact calls. The selection
algorithm is module-remove.md "Pruning images": a candidate is kept when it is
not present, a core image, still declared by the new version, used by another
installed module, or in use by a container; everything else is removed with a
plain ``docker image rm -- <ref>``.
"""

import shlex

import pytest

from tests.shell.support import fakes
from tests.shell.support.env import path_without
from tests.shell.support.install import LOCK, msg, notice, remove_msg
from tests.shell.support.modules import module_driver, tree_state

NAME = "hello"
REMOVED = f"Removed {NAME} (commands: {NAME})"
WOULD_REMOVE = f"Would remove {NAME} (commands: {NAME})"
NO_IMAGES = remove_msg(f"{NAME} declares no images; no image was removed")
MALFORMED = remove_msg("module.json: images is not a list of strings; no image was removed")
NOT_INSTALLED = remove_msg(
    "--prune-images needs Docker, which is not installed; retry without --prune-images"
)
NOT_RUNNING = remove_msg(
    "--prune-images needs Docker, which is not running; start it or retry without --prune-images"
)


def image_id(ref):
    """Return the image ID the fake docker gives ``ref`` by default."""
    return "sha256:" + ref.replace("/", "_").replace(":", "_")


class DockerFake:
    """The scripted ``docker``: what exists, what is a core image, what a container uses."""

    def __init__(self, layout):
        self.layout = layout
        self.images: dict[str, str] = {}
        self.listed: list[tuple[str, str]] = []
        self.used: set[str] = set()
        self.rules: list[fakes.Rule] = []
        self.write()

    def add(self, ref, id_=None, repo=None):
        """Make ``ref`` a local image (ID ``id_``, default one per ref); list it under ``repo``."""
        id_ = id_ or image_id(ref)
        self.images[ref] = id_
        if repo is not None:
            self.listed.append((repo, id_))
        self.write()
        return id_

    def use(self, ref):
        """Make a container use the image ``ref``."""
        self.used.add(self.images[ref])
        self.write()

    def fail_on(self, match, status=1, stderr=None):
        """Make the calls that match ``match`` fail."""
        self.rules.append(fakes.fail_on(match, status, stderr))
        self.write()

    def hang_on(self, match, seconds=60):
        """Make the calls that match ``match`` take ``seconds`` before they answer."""
        self.rules.append(fakes.Rule(match, sleep=seconds))
        self.write()

    def write(self):
        inspect = "".join(
            f"      {shlex.quote(ref)}) echo {shlex.quote(id_)}; exit 0 ;;\n"
            for ref, id_ in self.images.items()
        )
        listing = "".join(
            f"    printf '%s\\t%s\\n' {shlex.quote(repo)} {shlex.quote(id_)}\n"
            for repo, id_ in self.listed
        )
        in_use = "".join(
            f"      *ancestor={shlex.quote(id_)}*) echo container ;;\n" for id_ in sorted(self.used)
        )
        body = (
            'case "$1 $2" in\n'
            '  "image inspect")\n'
            "    for last; do :; done\n"
            '    case "$last" in\n'
            f"{inspect}"
            "    esac\n"
            "    exit 1 ;;\n"
            '  "image ls")\n'
            f"{listing}"
            "    exit 0 ;;\n"
            '  "ps -a")\n'
            '    case "$*" in\n'
            f"{in_use}"
            "    esac\n"
            "    exit 0 ;;\n"
            "esac\n"
            "exit 0\n"
        )
        fakes.fake_command(self.layout, "docker", "replace", self.rules, body)

    def calls(self):
        return fakes.calls(self.layout, "docker")

    def removals(self):
        """Return the arguments of every `docker image rm` call."""
        return [call[2:] for call in self.calls() if call[:2] == ["image", "rm"]]


@pytest.fixture
def docker(tingle_env):
    return DockerFake(tingle_env)


@pytest.fixture
def install_hello(tingle_env, make_source, installed):
    """Return ``install_hello(images=..., name=NAME, **request) -> Source``.

    Installs a module whose ``module.json`` declares ``images`` (the key is
    left out for ``None``); returns its source.
    """

    def _install(images=None, name=NAME, **request):
        module_json = {"name": name}
        if images is not None:
            module_json["images"] = images
        source = make_source(
            name, [name], location=tingle_env.tmp / f"src-{name}", module_json=module_json
        )
        installed(source, **request)
        return source

    return _install


@pytest.fixture
def remove(tingle_env, call_fn):
    """Return ``remove(name=NAME, env=None, timeout=30, **request)``: ``module_remove_main``."""

    def _remove(name=NAME, env=None, timeout=30, **request):
        library = tingle_env.root / "install" / "module.sh"
        driver = module_driver(tingle_env.tmp, library, **request)
        return call_fn(
            driver, "module_remove_main", tingle_env.root, name, env=env, timeout=timeout
        )

    return _remove


@pytest.fixture
def prune(tingle_env, run_tingle):
    """Return ``prune(*flags, name=NAME, env=None)``: ``tingle module remove --prune-images``."""

    def _prune(*flags, name=NAME, env=None):
        return run_tingle(["module", "remove", *flags, "--prune-images", name], env=env)

    return _prune


def lines(text):
    return text.splitlines()


# --- without the flag --------------------------------------------------------------------


def test_remove_without_the_flag_never_calls_docker(tingle_env, install_hello, docker, run_tingle):
    """The default is unchanged: the images stay, and `docker` is not even looked at."""
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")

    result = run_tingle(["module", "remove", NAME])

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED]
    assert result.stderr == ""
    assert docker.calls() == []


# --- remove --prune-images ---------------------------------------------------------------


def test_the_images_are_removed_after_the_module(tingle_env, install_hello, docker, prune):
    install_hello(["reg/a:1", "reg/b"])
    docker.add("reg/a:1")
    docker.add("reg/b")

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED, "Removed image reg/a:1", "Removed image reg/b"]
    assert result.stderr == ""
    assert docker.removals() == [["--", "reg/a:1"], ["--", "reg/b"]]
    assert not (tingle_env.root / "vendor" / NAME).exists()
    assert not (tingle_env.root / "commands" / "vendor" / f"{NAME}.json").exists()
    assert not (tingle_env.root / LOCK).exists()
    assert list(tingle_env.tmpdir.iterdir()) == []


def test_docker_is_called_with_plain_commands(tingle_env, install_hello, docker, prune):
    """Every reference follows `--`; there is no `-f` and no `prune`."""
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")

    assert prune().code == 0

    calls = docker.calls()
    assert ["image", "rm", "--", "reg/a:1"] in calls
    assert ["image", "inspect", "--format", "{{.Id}}", "--", "reg/a:1"] in calls
    assert ["info"] in calls
    for call in calls:
        assert "-f" not in call
        assert "--force" not in call
        assert "prune" not in call
    assert calls.index(["info"]) < calls.index(["image", "rm", "--", "reg/a:1"])


def test_no_images_key(install_hello, docker, prune):
    install_hello(None)

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED]
    assert lines(result.stderr) == [NO_IMAGES]
    assert docker.calls() == []


def test_empty_images_list(install_hello, docker, prune):
    install_hello([])

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stderr) == [NO_IMAGES]
    assert docker.calls() == []


@pytest.mark.parametrize(
    "images",
    [
        pytest.param("x", id="string"),
        pytest.param([1], id="number-entry"),
        pytest.param([""], id="empty-entry"),
        pytest.param(["a", None], id="null-entry"),
        pytest.param({"a": 1}, id="object"),
        pytest.param(None, id="null"),
    ],
)
def test_malformed_key_removes_no_image(tingle_env, make_source, installed, docker, prune, images):
    """A malformed key never stops the install; pruning ignores it and warns."""
    module_json = {"name": NAME, "images": images}
    installed(make_source(NAME, [NAME], module_json=module_json))
    docker.add("a")

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED]
    assert lines(result.stderr) == [MALFORMED]
    assert docker.calls() == []


def test_image_not_present(install_hello, docker, prune):
    install_hello(["reg/gone"])

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED]
    assert lines(result.stderr) == [remove_msg("kept image reg/gone (not present)")]
    assert docker.removals() == []


@pytest.mark.parametrize(
    ("ref", "repo"),
    [
        pytest.param("darthjee/tingle:1.0.0", "darthjee/tingle", id="core"),
        pytest.param(
            "docker.io/darthjee/tingle_rubycritic:1.0",
            "docker.io/darthjee/tingle_rubycritic",
            id="prefixed",
        ),
        pytest.param("tingle_x:dev", "darthjee/tingle_js_complexity", id="other-tag-same-image"),
    ],
)
def test_core_images_are_kept(install_hello, docker, prune, ref, repo):
    install_hello([ref])
    docker.add(ref, repo=repo)

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED]
    assert lines(result.stderr) == [remove_msg(f"kept image {ref} (core image)")]
    assert docker.removals() == []


def test_an_image_shared_with_another_module_is_kept(install_hello, docker, prune):
    """The other module declares the same image under another reference: same ID, so kept."""
    install_hello(["reg/a:1"])
    install_hello(["reg/a:latest"], name="other")
    shared = docker.add("reg/a:1")
    docker.add("reg/a:latest", shared)

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED]
    assert lines(result.stderr) == [remove_msg("kept image reg/a:1 (used by module other)")]
    assert docker.removals() == []


def test_a_staging_folder_is_not_another_module(tingle_env, install_hello, docker, prune):
    """A dot-prefixed folder under vendor/ is never read for declared images."""
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    staging = tingle_env.root / "vendor" / ".other.tingle-new"
    staging.mkdir()
    (staging / "module.json").write_text('{"images": ["reg/a:1"]}\n')

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED, "Removed image reg/a:1"]


def test_an_image_in_use_by_a_container_is_kept(install_hello, docker, prune):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    docker.use("reg/a:1")

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED]
    assert lines(result.stderr) == [remove_msg("kept image reg/a:1 (in use by a container)")]
    assert ["ps", "-a", "-q", "--filter", f"ancestor={image_id('reg/a:1')}"] in docker.calls()
    assert docker.removals() == []


def test_a_dash_entry_is_skipped(install_hello, docker, prune):
    install_hello(["-v", "reg/a:1"])
    docker.add("reg/a:1")

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED, "Removed image reg/a:1"]
    assert lines(result.stderr) == [remove_msg("skipped image entry '-v': it starts with '-'")]
    assert all("-v" not in call for call in docker.calls())


def test_only_dash_entries_need_no_docker(install_hello, docker, prune):
    install_hello(["--all"])

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stderr) == [remove_msg("skipped image entry '--all': it starts with '-'")]
    assert docker.calls() == []


def test_the_same_reference_twice_is_removed_once(install_hello, docker, prune):
    install_hello(["reg/a:1", "reg/a:1"])
    docker.add("reg/a:1")

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [REMOVED, "Removed image reg/a:1"]
    assert len(docker.removals()) == 1


def test_an_orphan_map_declares_no_images(tingle_env, make_module, docker, prune):
    """No folder half, no module.json: the warning, and the orphan map is removed."""
    make_module(NAME)
    folder = tingle_env.root / "vendor" / NAME
    for child in sorted(folder.rglob("*"), reverse=True):
        child.unlink() if not child.is_dir() else child.rmdir()
    folder.rmdir()

    result = prune()

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [f"Removed orphan map for {NAME}"]
    assert lines(result.stderr) == [NO_IMAGES]
    assert docker.calls() == []


def test_the_drift_guard_refuses_before_docker(tingle_env, install_hello, docker, prune):
    """Local edits refuse the removal first: no `docker` call, nothing deleted."""
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    (tingle_env.root / "vendor" / NAME / "commands.json").write_text("{}\n")
    before = tree_state(tingle_env.root)

    result = prune()

    assert result.code == 1
    assert result.stdout == ""
    assert lines(result.stderr)[0] == remove_msg(f"{NAME} has local changes:")
    assert docker.calls() == []
    assert tree_state(tingle_env.root) == before


def test_force_prunes_a_module_with_local_edits(tingle_env, install_hello, docker, prune):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    (tingle_env.root / "vendor" / NAME / "commands.json").write_text("{}\n")

    result = prune("--force")

    assert result.code == 0, result.stderr
    assert (
        lines(result.stdout) == [REMOVED, "Removed image reg/a:1"]
        or lines(result.stdout)[-1] == "Removed image reg/a:1"
    )


# --- Docker unavailable -------------------------------------------------------------------


def assert_untouched(tingle_env, before, outside):
    assert tree_state(tingle_env.root) == before
    assert tree_state(tingle_env.outside) == outside
    assert not (tingle_env.root / LOCK).exists()
    assert list(tingle_env.tmpdir.iterdir()) == []


def test_docker_not_installed(tingle_env, install_hello, allow_command, prune):
    install_hello(["reg/a:1"])
    allow_command("docker")
    env = {"PATH": path_without(tingle_env, "docker")}
    before = tree_state(tingle_env.root)
    outside = tree_state(tingle_env.outside)

    result = prune(env=env)

    assert result.code == 1
    assert result.stdout == ""
    assert lines(result.stderr) == [NOT_INSTALLED]
    assert_untouched(tingle_env, before, outside)


def test_docker_daemon_down(tingle_env, install_hello, docker, prune):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    docker.fail_on("info", 1, "Cannot connect to the Docker daemon")
    before = tree_state(tingle_env.root)
    outside = tree_state(tingle_env.outside)

    result = prune()

    assert result.code == 1
    assert result.stdout == ""
    assert lines(result.stderr) == [NOT_RUNNING]
    assert docker.calls() == [["info"]]
    assert_untouched(tingle_env, before, outside)


def test_docker_info_hangs_until_the_watchdog_kills_it(tingle_env, install_hello, docker, remove):
    """`docker info` that does not answer in time counts as not running (timeout shortened)."""
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    docker.hang_on("info")
    before = tree_state(tingle_env.root)
    outside = tree_state(tingle_env.outside)

    result = remove(prune=True, docker_timeout=1, timeout=30)

    assert result.code == 1
    assert result.stdout == ""
    assert lines(result.stderr) == [NOT_RUNNING]
    assert docker.removals() == []
    assert_untouched(tingle_env, before, outside)


# --- docker image rm fails ---------------------------------------------------------------


def test_a_failed_removal_exits_1_but_the_module_is_gone(tingle_env, install_hello, docker, prune):
    install_hello(["reg/a:1", "reg/b"])
    docker.add("reg/a:1")
    docker.add("reg/b")
    docker.fail_on("image rm -- reg/a:1", 1, "conflict")

    result = prune()

    assert result.code == 1
    assert lines(result.stdout) == [REMOVED, "Removed image reg/b"]
    assert lines(result.stderr) == [
        remove_msg("could not remove image reg/a:1; remove it with 'docker image rm reg/a:1'")
    ]
    assert not (tingle_env.root / "vendor" / NAME).exists()
    assert not (tingle_env.root / "commands" / "vendor" / f"{NAME}.json").exists()
    assert not (tingle_env.root / LOCK).exists()


# --- --check ---------------------------------------------------------------------------


def test_check_prints_what_would_be_removed(tingle_env, install_hello, docker, prune):
    install_hello(["reg/a:1", "reg/gone"])
    docker.add("reg/a:1")
    before = tree_state(tingle_env.root)

    result = prune("--check")

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [WOULD_REMOVE, "Would remove image reg/a:1"]
    assert lines(result.stderr) == [remove_msg("kept image reg/gone (not present)")]
    assert docker.removals() == []
    assert tree_state(tingle_env.root) == before


def test_check_exits_1_when_docker_is_unavailable(tingle_env, install_hello, docker, prune):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    docker.fail_on("info", 1)
    before = tree_state(tingle_env.root)

    result = prune("--check")

    assert result.code == 1
    assert result.stdout == ""
    assert lines(result.stderr) == [NOT_RUNNING]
    assert tree_state(tingle_env.root) == before


def test_check_without_images_needs_no_docker(tingle_env, install_hello, docker, prune):
    install_hello(None)

    result = prune("--check")

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [WOULD_REMOVE]
    assert lines(result.stderr) == [NO_IMAGES]
    assert docker.calls() == []


# --- install --replace --prune-images ----------------------------------------------------


@pytest.fixture
def replace_with(tingle_env, make_source, run_tingle):
    """Return ``replace_with(images, *flags, env=None)``: replace ``hello`` from a new source."""

    def _replace(images, *flags, env=None):
        module_json = {"name": NAME}
        if images is not None:
            module_json["images"] = images
        source = make_source(NAME, [NAME], location=tingle_env.tmp / "new", module_json=module_json)
        argv = [
            "module",
            "install",
            "--replace",
            *flags,
            "--prune-images",
            "--path",
            str(source.path),
        ]
        return source, run_tingle(argv, env=env)

    return _replace


def test_replace_removes_the_old_only_images(tingle_env, install_hello, docker, replace_with):
    """Old ``a`` goes, ``b`` stays: the new version declares it under another reference."""
    install_hello(["reg/a:1", "reg/b:1"])
    docker.add("reg/a:1")
    shared = docker.add("reg/b:1")
    docker.add("reg/b:2", shared)

    source, result = replace_with(["reg/b:2"])

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [
        f"Replaced {NAME} - \u2192 - from path (commands: {NAME})",
        "Removed image reg/a:1",
    ]
    assert lines(result.stderr) == [
        notice(source.path),
        msg("kept image reg/b:1 (still declared by the new version)"),
    ]
    assert docker.removals() == [["--", "reg/a:1"]]


def test_replace_without_old_images_warns(tingle_env, install_hello, docker, replace_with):
    install_hello(None)

    source, result = replace_with(["reg/b"])

    assert result.code == 0, result.stderr
    assert lines(result.stderr) == [
        notice(source.path),
        msg(f"{NAME} declares no images; no image was removed"),
    ]
    assert docker.calls() == []


def test_replace_writes_nothing_when_docker_is_unavailable(
    tingle_env, install_hello, docker, replace_with
):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    docker.fail_on("info", 1)
    before = tree_state(tingle_env.root)
    outside = tree_state(tingle_env.outside)

    source, result = replace_with(None)

    assert result.code == 1
    assert result.stdout == ""
    assert lines(result.stderr) == [
        notice(source.path),
        msg(
            "--prune-images needs Docker, which is not running; start it or retry without --prune-images"
        ),
    ]
    assert_untouched(tingle_env, before, outside)


def test_replace_check_prints_the_would_lines(tingle_env, install_hello, docker, replace_with):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    before = tree_state(tingle_env.root)

    _source, result = replace_with(None, "--check")

    assert result.code == 0, result.stderr
    assert lines(result.stdout) == [
        f"Would replace {NAME} - → - from path (commands: {NAME})",
        "Would remove image reg/a:1",
    ]
    assert docker.removals() == []
    assert tree_state(tingle_env.root) == before


def test_replace_a_failed_removal_exits_1_after_replacing(
    tingle_env, install_hello, docker, replace_with
):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    docker.fail_on("image rm -- reg/a:1", 1)

    source, result = replace_with(None)

    assert result.code == 1
    assert lines(result.stdout) == [f"Replaced {NAME} - → - from path (commands: {NAME})"]
    assert lines(result.stderr) == [
        notice(source.path),
        msg("could not remove image reg/a:1; remove it with 'docker image rm reg/a:1'"),
    ]
    assert not (tingle_env.root / LOCK).exists()


def test_replace_without_the_flag_never_calls_docker(
    tingle_env, install_hello, docker, make_source, run_tingle
):
    install_hello(["reg/a:1"])
    docker.add("reg/a:1")
    source = make_source(NAME, [NAME], location=tingle_env.tmp / "new")

    result = run_tingle(["module", "install", "--replace", "--path", str(source.path)])

    assert result.code == 0, result.stderr
    assert docker.calls() == []
