"""The scripted ``docker`` of the ``--prune-images`` tests (#410 and ``tingle update``).

No test needs a real Docker daemon: ``DockerFake`` writes a ``docker`` shim
that logs every call and answers from what the test declared. It serves both
shapes of each read: ``image ls`` with or without the Tag column, ``ps -a``
filtered by ancestor or listing the image of every container, and ``image
inspect`` of one or several references.
"""

from __future__ import annotations

import shlex

from tests.shell.support import fakes


def image_id(ref):
    """Return the image ID the fake docker gives ``ref`` by default."""
    return "sha256:" + ref.replace("/", "_").replace(":", "_")


class DockerFake:
    """The scripted ``docker``: what exists, what is a core image, what a container uses."""

    def __init__(self, layout):
        self.layout = layout
        self.images: dict[str, str] = {}
        self.listed: list[tuple[str, str, str]] = []
        self.used: set[str] = set()
        self.containers: list[str] = []
        self.rules: list[fakes.Rule] = []
        self.write()

    def add(self, ref, id_=None, repo=None, tag="latest"):
        """Make ``ref`` a local image (ID ``id_``, default one per ref); list it under ``repo``."""
        id_ = id_ or image_id(ref)
        self.images[ref] = id_
        if repo is not None:
            self.listed.append((repo, tag, id_))
        self.write()
        return id_

    def add_tag(self, repo, tag, id_=None):
        """List the image ``repo:tag``, resolvable without a ``docker.io/`` prefix."""
        return self.add(f"{repo.removeprefix('docker.io/')}:{tag}", id_, repo=repo, tag=tag)

    def use(self, ref):
        """Make a container use the image ``ref``."""
        self.used.add(self.images[ref])
        self.containers.append(ref)
        self.write()

    def use_id(self, id_):
        """Make a container show the image ID ``id_`` (its tag moved since it was created)."""
        self.used.add(id_)
        self.containers.append(id_)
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
        """Rewrite the shim from the current state."""
        known = {**{id_: id_ for id_ in self.images.values()}, **self.images}
        inspect = "".join(
            f"        {shlex.quote(ref)}) echo {shlex.quote(id_)} ;;\n" for ref, id_ in known.items()
        )
        listing = "".join(
            f"        printf '%s\\t%s\\n' {shlex.quote(repo)} {shlex.quote(id_)}\n"
            for repo, _, id_ in self.listed
        )
        tagged = "".join(
            f"        printf '%s\\t%s\\t%s\\n' {shlex.quote(repo)} {shlex.quote(tag)} "
            f"{shlex.quote(id_)}\n"
            for repo, tag, id_ in self.listed
        )
        in_use = "".join(
            f"      *ancestor={shlex.quote(id_)}*) echo container ;;\n" for id_ in sorted(self.used)
        )
        images = "".join(f"        echo {shlex.quote(value)}\n" for value in self.containers)
        body = (
            'case "$1 $2" in\n'
            '  "image inspect")\n'
            '    while [ "$#" -gt 1 ] && [ "$1" != "--" ]; do shift; done\n'
            "    shift\n"
            "    status=0\n"
            "    for ref; do\n"
            '      case "$ref" in\n'
            f"{inspect}"
            "        *) status=1 ;;\n"
            "      esac\n"
            "    done\n"
            '    exit "$status" ;;\n'
            '  "image ls")\n'
            '    case "$*" in\n'
            "      *.Tag*)\n"
            f"{tagged}"
            "        ;;\n"
            "      *)\n"
            f"{listing}"
            "        ;;\n"
            "    esac\n"
            "    exit 0 ;;\n"
            '  "ps -a")\n'
            '    case "$*" in\n'
            f"{in_use}"
            "      *.Image*)\n"
            f"{images}"
            "        ;;\n"
            "    esac\n"
            "    exit 0 ;;\n"
            "esac\n"
            "exit 0\n"
        )
        fakes.fake_command(self.layout, "docker", "replace", self.rules, body)

    def calls(self):
        """Return the logged ``docker`` calls."""
        return fakes.calls(self.layout, "docker")

    def removals(self):
        """Return the arguments of every `docker image rm` call."""
        return [call[2:] for call in self.calls() if call[:2] == ["image", "rm"]]
