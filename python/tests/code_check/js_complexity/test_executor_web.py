"""CheckJsComplexity with `--web`: the report folder, the page, the server and Ctrl+C, Docker mocked."""

from __future__ import annotations

import json
import socket
import tempfile
from functools import partial
from pathlib import Path

import pytest

from code_check.docker_check.report_server import ReportServer
from code_check.js_complexity.errors import JsComplexityError
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.js_complexity.sample_output import (
    FIXTURE_FILES,
    FIXTURE_OUTPUT,
    entry,
    output,
    sample,
)
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.docker import FakeDocker

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)

THRESHOLDS = ["--image", "img", "--warn", "10", "--error", "50", "--critical", "100"]


class WebDocker(FakeDocker):
    """A FakeDocker whose `run` writes jscpd's report into the folder mounted at /report."""

    def __init__(self, html_report=True, jscpd_file=True, during_run=None, **kwargs):
        changes = {} if html_report is None else {"html_report": html_report}
        kwargs.setdefault("stdout", json.dumps({**FIXTURE_OUTPUT, **changes}))
        super().__init__(**kwargs)
        self.statuses.update(ps=0, rm=0)
        self.jscpd_file = jscpd_file
        self.during_run = during_run
        self.report_dir = None

    def __call__(self, args, **kwargs):
        if args[1] == "run":
            mounts = [a.removesuffix(":/report") for a in args if a.endswith(":/report")]
            if mounts:
                self.report_dir = Path(mounts[0])
                if self.jscpd_file:
                    (self.report_dir / "jscpd-report.html").write_text("<html>jscpd</html>")
            if self.during_run:
                self.during_run()
        return super().__call__(args, **kwargs)


def interrupt():
    """Stand in for Ctrl+C."""
    raise KeyboardInterrupt


@pytest.fixture
def web_docker(docker):
    """Return a function installing a `WebDocker` built with its keyword arguments."""

    def install(**kwargs):
        docker.state["fake"] = WebDocker(**kwargs)
        return docker.state["fake"]

    return install


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    """Make `tempfile` create its folders in an empty directory; return that directory."""
    folder = tmp_path / "scratch"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    return folder


@pytest.fixture
def served(monkeypatch):
    """Replace serving by an immediate Ctrl+C; return what was on disk when serving started."""
    calls = []

    def serve(self, folder):
        calls.append({
            "folder": folder,
            "files": sorted(p.name for p in folder.iterdir()),
            "page": (folder / "index.html").read_text(encoding="utf-8"),
        })
        raise KeyboardInterrupt

    monkeypatch.setattr(ReportServer, "serve", serve)
    return calls


@pytest.fixture
def port():
    """Return a port that was free a moment ago."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def assert_cleaned_up(scratch, port):
    """No report folder is left and the port can be bound again."""
    assert list(scratch.iterdir()) == []
    ReportServer(port, JsComplexityError, "index.html").close()


def web(fixture_dir, port, *args):
    """Run the check in web mode on `port`; return its exit status."""
    return run([str(fixture_dir), *THRESHOLDS, "--web", "--port", str(port), *args])


# --- success ------------------------------------------------------------------------------


def test_web_prints_the_batch_output_then_the_url(
    fixture_dir, capsys, docker, web_docker, served, scratch, port
):
    assert run([str(fixture_dir), *THRESHOLDS]) == 0
    batch = capsys.readouterr()

    fake = web_docker()
    assert web(fixture_dir, port) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{batch.out}Web: http://127.0.0.1:{port}/\n"
    assert captured.err == batch.err
    assert "Web:" not in batch.out
    assert [call["folder"] for call in served] == [fake.report_dir]
    assert fake.report_dir.parent == scratch
    assert fake.report_dir.name.startswith("tingle-js-complexity-")
    assert_cleaned_up(scratch, port)


def test_web_serves_the_page_next_to_jscpds_report(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    web_docker()

    assert web(fixture_dir, port) == 0

    assert served[0]["files"] == ["index.html", "jscpd-report.html"]
    page = served[0]["page"]
    assert '<a href="jscpd-report.html">' in page
    assert "complex.ts" in page
    # Every analysed file is on the page, whatever the table filters are.
    assert "simple.js" in page and "empty.js" in page


def test_web_runs_the_container_once_with_the_report_mount(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    fake = web_docker()

    web(fixture_dir, port)

    assert fake.subcommands == ["info", "image", "run"]
    args, kwargs = fake.run_call()
    assert args[-5:] == ["/src", "-v", f"{fake.report_dir}:/report", "img", "--html"]
    assert args[args.index("--network") + 1] == "none"
    assert kwargs["input"] == "".join(f"{n}\n" for n in sorted(FIXTURE_FILES)).encode()


def test_batch_run_has_no_report_mount_or_html(fixture_dir, capsys, docker, scratch):
    run([str(fixture_dir), *THRESHOLDS])

    args = docker.get().run_call()[0]
    assert args[-3:] == ["-w", "/src", "img"]
    assert not any("/report" in a for a in args)
    assert list(scratch.iterdir()) == []


def test_the_url_is_flushed_before_serving(
    fixture_dir, capsys, web_docker, monkeypatch, scratch, port
):
    events = []

    def serve(self, folder):
        events.append("serve")
        raise KeyboardInterrupt

    monkeypatch.setattr("sys.stdout.flush", lambda: events.append("flush"))
    monkeypatch.setattr(ReportServer, "serve", serve)
    web_docker()

    web(fixture_dir, port)

    assert events[-2:] == ["flush", "serve"]


def test_display_filters_apply_to_the_table_only(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    fake = web_docker()

    assert web(fixture_dir, port, "--min-level", "warn", "--top", "1", "--details") == 0

    out = capsys.readouterr().out
    assert "complex.ts" in out
    assert "simple.js" not in out
    page = served[0]["page"]
    assert "complex.ts" in page and "simple.js" in page
    assert fake.run_call()[1]["input"].decode().splitlines() == sorted(FIXTURE_FILES)


def test_the_page_labels_follow_the_user_thresholds(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    web_docker()

    assert web(fixture_dir, port) == 0

    page = served[0]["page"]
    assert "Thresholds: warn=10 | error=50 | critical=100" in page
    assert '<td class="error">' in page  # complex.ts, 71.3, between error and critical


def test_the_page_lists_the_unparsable_files_and_warnings(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    web_docker()

    assert web(fixture_dir, port) == 0

    page = served[0]["page"]
    assert "Files that could not be parsed" in page
    assert "Expected &#x27;,&#x27;" in page
    assert "jscpd: jscpd failed" in page


def test_web_never_exits_with_the_gate_status(
    fixture_dir, capsys, web_docker, served, scratch, port, monkeypatch
):
    monkeypatch.setattr(
        CheckJsComplexity, "_load_section", staticmethod(lambda *a, **k: {"fail_on": "warn"})
    )
    web_docker()

    assert web(fixture_dir, port) == 0
    assert served


def test_web_serves_the_report_until_closed(
    fixture_dir, capsys, web_docker, monkeypatch, scratch, port
):
    """With the real `serve`, an interrupt raised inside the serving loop ends the run."""
    real_serve = ReportServer.serve

    def serve(self, folder):
        monkeypatch.setattr(self._httpd, "service_actions", interrupt)
        real_serve(self, folder)

    monkeypatch.setattr(ReportServer, "serve", serve)
    web_docker()

    assert web(fixture_dir, port) == 0
    assert_cleaned_up(scratch, port)


# --- jscpd without a report ---------------------------------------------------------------


def test_jscpd_failure_serves_the_page_without_the_link(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    web_docker(html_report=False, jscpd_file=False)

    assert web(fixture_dir, port) == 0

    assert served[0]["files"] == ["index.html"]
    page = served[0]["page"]
    assert "jscpd-report.html" not in page
    assert "Duplication detail is not available for this run." in page
    assert "Web: http://127.0.0.1:" in capsys.readouterr().out
    assert_cleaned_up(scratch, port)


# --- nothing to serve ---------------------------------------------------------------------


def test_no_parsable_file_prints_the_table_and_exits_zero(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    web_docker(
        jscpd_file=False,
        stdout=json.dumps(sample(
            files=[entry(name, parse_error=True) for name in sorted(FIXTURE_FILES)],
            warnings=[],
            html_report=False,
        )),
    )

    assert web(fixture_dir, port) == 0

    out = capsys.readouterr().out
    assert out.endswith("No HTML report to serve: no file could be parsed.\n")
    assert "PARSE" in out
    assert "Web:" not in out
    assert served == []
    assert_cleaned_up(scratch, port)


def test_no_files_starts_no_container(tmp_path, capsys, no_docker, port):
    empty = tmp_path / "empty"
    empty.mkdir()

    assert web(empty, port) == 0

    out = capsys.readouterr().out
    assert "No JavaScript/TypeScript files found for analysis." in out
    assert "Web:" not in out
    assert no_docker == []


# --- errors -------------------------------------------------------------------------------


def test_busy_port_fails_before_any_docker_call(fixture_dir, capsys, no_docker, scratch):
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        taken = busy.getsockname()[1]

        assert web(fixture_dir, taken) == 1

    assert capsys.readouterr().err.strip() == (
        f"Error: port {taken} is already in use on 127.0.0.1; pick another with --port"
    )
    assert no_docker == []
    assert list(scratch.iterdir()) == []


def test_old_image_fails_before_the_table(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    web_docker(html_report=None, jscpd_file=False)

    assert web(fixture_dir, port) == 1

    captured = capsys.readouterr()
    assert captured.err.strip() == (
        "Error: the output from img has no HTML report; "
        "--web needs a newer tingle_js_complexity image"
    )
    assert "Summary:" not in captured.out
    assert "Web:" not in captured.out
    assert served == []
    assert_cleaned_up(scratch, port)


def test_report_missing_on_the_host(fixture_dir, capsys, web_docker, served, scratch, port):
    fake = web_docker(jscpd_file=False)

    assert web(fixture_dir, port) == 1

    captured = capsys.readouterr()
    assert captured.err.splitlines()[-1] == (
        f"Error: the HTML report did not reach {fake.report_dir}; Docker may not share this "
        "folder with the host: set TMPDIR to a shared folder, then retry"
    )
    assert "Summary:" in captured.out
    assert "Web:" not in captured.out
    assert served == []
    assert_cleaned_up(scratch, port)


def test_an_unwritable_page_is_an_error(
    fixture_dir, capsys, web_docker, served, scratch, port, monkeypatch
):
    def refuse(self, *args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", refuse)
    web_docker(jscpd_file=False, html_report=False)

    assert web(fixture_dir, port) == 1

    assert capsys.readouterr().err.splitlines()[-1] == (
        "Error: could not write the HTML report page: disk full"
    )
    assert served == []


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"run_status": 1}, "Error: FTA failed in img (exit 1)"),
        ({"info": 1}, "Error: the Docker daemon is not responding"),
        ({"inspect": 1, "pull": 1}, "Error: could not pull image img"),
    ],
    ids=["container", "daemon", "pull"],
)
def test_docker_failures_print_no_url_and_clean_up(
    fixture_dir, capsys, web_docker, served, scratch, port, kwargs, message
):
    web_docker(**kwargs)

    assert web(fixture_dir, port) == 1

    captured = capsys.readouterr()
    assert message in captured.err
    assert "Web:" not in captured.out
    assert served == []
    assert_cleaned_up(scratch, port)


def test_an_unparsable_output_is_an_error(fixture_dir, capsys, web_docker, served, scratch, port):
    web_docker(stdout=json.dumps(output([]) | {"html_report": "yes"}))

    assert web(fixture_dir, port) == 1

    assert "could not parse the output of img: " in capsys.readouterr().err
    assert served == []
    assert_cleaned_up(scratch, port)


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--web", "--fail-on", "warn"], "Error: --fail-on cannot be used with --web"),
        (["--port", "8080"], "Error: --port needs --web"),
    ],
)
def test_option_errors_start_nothing(tmp_path, capsys, no_docker, args, message):
    assert run([str(tmp_path / "missing"), *args]) == 1

    assert capsys.readouterr().err.strip() == message
    assert no_docker == []


# --- Ctrl+C -------------------------------------------------------------------------------


def test_interrupt_during_the_analysis_exits_zero(
    fixture_dir, capsys, web_docker, served, scratch, port
):
    fake = web_docker(during_run=interrupt)

    assert web(fixture_dir, port) == 0

    assert "Web:" not in capsys.readouterr().out
    assert served == []
    assert fake.subcommands[-1] == "ps"  # the interrupted container is looked for
    assert not fake.report_dir.exists()
    assert_cleaned_up(scratch, port)


@pytest.mark.parametrize("sub_command", ["info", "image", "pull"])
def test_interrupt_before_the_analysis_exits_zero(
    fixture_dir, capsys, web_docker, served, scratch, port, sub_command
):
    statuses = {"inspect": 1}
    name = "inspect" if sub_command == "image" else sub_command
    statuses[name] = KeyboardInterrupt()
    fake = web_docker(**statuses)

    assert web(fixture_dir, port) == 0

    assert "run" not in fake.subcommands
    assert served == []
    assert_cleaned_up(scratch, port)


def test_interrupt_while_binding_exits_zero(
    fixture_dir, capsys, no_docker, monkeypatch, scratch, port
):
    monkeypatch.setattr(ReportServer, "__init__", lambda self, *args: interrupt())

    assert web(fixture_dir, port) == 0

    assert no_docker == []
