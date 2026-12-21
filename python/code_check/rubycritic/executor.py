#!/usr/bin/env python3
"""executor.py — Ruby code complexity via RubyCritic (Docker).

Selects the `.rb` files under `<path>` on the host, runs RubyCritic (Flog,
Flay and Reek) inside the `darthjee/tingle_rubycritic` Docker image and
reports one row per file, classified by thresholds on the file's total Flog
complexity, plus RubyCritic's overall score. The host needs Docker, not Ruby.

File selection follows `file_size`: default and `--exclude` directory names,
`.gitignore` (unless `--no-gitignore`), `--ignore` and `--include` globs and
the fixed `.rb` filter. Symlinks resolving outside the mount root are skipped.

With `--web`, the container also writes RubyCritic's HTML report into a
temporary folder; after the table, that folder is served on
`http://127.0.0.1:<port>/` (`--port`, default 8080) until Ctrl+C, then
deleted. `--fail-on` cannot be given with `--web` (a config `fail_on` is
ignored), `--port` needs `--web`, and neither has a config key. `--min-level`,
`--top` and `--details` apply to the table only. The image must support
`--html`.

Personal defaults are read from the `rubycritic` section of
`~/.tingle/code_check/config.json` (keys: warn, error, critical, top, exclude,
ignore, include, no_default_excludes, gitignore, fail_on, min_level, image,
details; there is no `ext`). Single values given on the CLI win over the
config, which wins over the built-in defaults; list values (exclude, ignore,
include) are concatenated, config first, and deduplicated.
`--no-default-excludes` and `--no-gitignore` win over the config. An invalid
config prints `Error: <path>: <reason>` and exits with status 1 before any
file selection or Docker call. `--no-config` skips the file entirely.

Example config:
    {"rubycritic": {"warn": 50, "ignore": ["spec/fixtures/**"], "fail_on": "error"}}

Exit status: 0 on success (also when no `.rb` file is selected), 1 on errors
(bad option, invalid config, path missing or unreadable, Docker missing or
failing, image pull failure, unparsable output) and 2 when `--fail-on` is set
and any file reaches that level. With `--web` it is 0 after Ctrl+C, when no
`.rb` file is selected or none can be parsed, 1 on errors (also a busy port,
an image too old or a report that did not reach the host) and never 2.

Dependencies: standard library only; Docker on the host at run time.

Usage:
    tingle code_check rubycritic <path> [options]

Examples
--------
    tingle code_check rubycritic ./app
    tingle code_check rubycritic ./app --warn 50 --error 100 --critical 200
    tingle code_check rubycritic ./app --top 10 --min-level warn
    tingle code_check rubycritic ./app --fail-on error
    tingle code_check rubycritic ./app --details
    tingle code_check rubycritic ./app --details 0
    tingle code_check rubycritic ./app --image tingle_rubycritic:dev
    tingle code_check rubycritic . --exclude spec,db
    tingle code_check rubycritic . --no-default-excludes --exclude vendor
    tingle code_check rubycritic . --ignore 'db/migrate/**' --ignore '*_spec.rb'
    tingle code_check rubycritic . --include 'app/**' --include 'lib/**'
    tingle code_check rubycritic . --no-gitignore
    tingle code_check rubycritic . --no-config
    tingle code_check rubycritic ./app --web
    tingle code_check rubycritic ./app --web --port 9000

"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from code_check.config import load_section
from code_check.docker_check.executor import DockerCheck
from code_check.file_size.file_analyzer import FileAnalyzer
from code_check.palette import Palette
from code_check.rubycritic.config import validate
from code_check.rubycritic.constants import Constants
from code_check.rubycritic.docker_runner import DockerRunner, decode, write_stderr
from code_check.rubycritic.errors import RubycriticError
from code_check.rubycritic.flags import FLAGS
from code_check.rubycritic.image import resolve_image
from code_check.rubycritic.output_parser import FileResult, OutputFormatError, ParsedOutput, parse
from code_check.rubycritic.report_server import ReportServer
from code_check.rubycritic.reporter import Reporter
from code_check.rubycritic.selection import Selection, select_files

# Program name shown in the help usage line.
PROG = "tingle code_check rubycritic"

# Section of the config file holding this command's options.
CONFIG_SECTION = "rubycritic"

# Built-in defaults for single-value options, applied after the config merge.
SINGLE_DEFAULTS: dict = {
    "warn": Constants.DEFAULT_WARN,
    "error": Constants.DEFAULT_ERROR,
    "critical": Constants.DEFAULT_CRITICAL,
    "top": 0,
    "fail_on": None,
    "min_level": "ok",
    "image": None,
    "details": None,
}

# Glob-list options merged as config list then CLI list (deduplicated).
LIST_KEYS = ("ignore", "include")

# Threshold options validated as numbers >= 0.
THRESHOLD_KEYS = ("warn", "error", "critical")

# Highest port `--port` accepts.
MAX_PORT = 65535

# Name prefix of the temporary folder the HTML report is written to.
REPORT_DIR_PREFIX = "tingle-rubycritic-"

# Printed (then exit 0) in web mode when RubyCritic did not run.
NO_REPORT_MESSAGE = "No HTML report to serve: no file could be parsed."


class CheckRubycritic(DockerCheck):
    """Orchestrate the flow: parse → validate → resolve → select → run → report."""

    PROG = PROG
    FLAGS = FLAGS
    CONFIG_SECTION = CONFIG_SECTION
    SINGLE_DEFAULTS = SINGLE_DEFAULTS
    LIST_KEYS = LIST_KEYS
    THRESHOLD_KEYS = THRESHOLD_KEYS
    DEFAULT_EXCLUDES = Constants.DEFAULT_EXCLUDES
    NO_FILES_MESSAGE = "No Ruby files found for analysis."
    error_class = RubycriticError

    validate_config = staticmethod(validate)

    @staticmethod
    def _load_section(name: str, path: Path | None = None) -> dict | None:
        """Read the config section through this module's `load_section`."""
        return load_section(name, path)

    @staticmethod
    def _select_files(target: Path, root: Path, **kwargs) -> Selection:
        """Select the `.rb` files through this module's `select_files`."""
        return select_files(target, root, **kwargs)

    @classmethod
    def _merge(cls, cli: dict, config: dict) -> dict:
        """Merge as the base does, adding the command-line-only `web` and `port`.

        A command-line `--fail-on` is rejected together with `--web`, while a
        config `fail_on` is dropped in web mode.
        """
        web = bool(cli.get("web"))
        if web and cli.get("fail_on") is not None:
            raise cls.error_class("--fail-on cannot be used with --web")
        merged = super()._merge(cli, config)
        if web:
            merged["fail_on"] = None
        merged["web"] = web
        merged["port"] = cli.get("port")
        return merged

    @classmethod
    def _validate(cls, options: dict) -> dict:
        """Add the `--port` rules to the base ones and apply the default port in web mode."""
        options = super()._validate(options)
        port = options.get("port")
        if port is not None:
            if not options.get("web"):
                raise cls.error_class("--port needs --web")
            if not 1 <= port <= MAX_PORT:
                raise cls.error_class(f"--port must be an integer between 1 and {MAX_PORT}")
        elif options.get("web"):
            options["port"] = Constants.DEFAULT_PORT
        return options

    @staticmethod
    def _gate_value(result: FileResult) -> float:
        """Classify a file for the `--fail-on` gate by its total Flog complexity."""
        return result.complexity

    @staticmethod
    def _parse_output(proc, lines: list[str], image: str) -> ParsedOutput:
        """Parse the container stdout; on a contract break pass its stderr through and fail."""
        try:
            return parse(decode(proc.stdout), lines)
        except OutputFormatError as exc:
            write_stderr(proc)
            raise RubycriticError(
                f"could not parse the RubyCritic output from {image}: {exc.reason}"
            ) from exc

    @staticmethod
    def _check_methods(parsed: ParsedOutput, details: int | None, image: str) -> None:
        """Fail when `--details` is set but the image printed no per-method data."""
        if details is not None and parsed.methods is None:
            raise RubycriticError(
                f"the RubyCritic output from {image} has no per-method data; "
                "--details needs a newer tingle_rubycritic image"
            )

    def _analyse(
        self, runner: DockerRunner, root: Path, lines: list[str], details: int | None
    ) -> ParsedOutput:
        """Run the container on the selected `lines` and return its checked output."""
        proc = runner.run(root, lines)
        runner.check_outcome(proc, root)
        parsed = self._parse_output(proc, lines, runner.image)
        self._check_methods(parsed, details, runner.image)
        return parsed

    def _report(
        self, parsed: ParsedOutput, options: dict, target: Path, root: Path, out: Palette
    ) -> FileAnalyzer:
        """Print the parse warnings and the table; return the analyzer that classified them."""
        analyzer = FileAnalyzer(options["warn"], options["error"], options["critical"])
        reporter = Reporter(analyzer, target, root, out)
        for line, message in sorted(parsed.parse_errors.items()):
            self._warn(f"cannot parse {reporter.display_path(line)}: {message}")
        reporter.report(parsed, options["min_level"], options["top"], options["details"])
        return analyzer

    @staticmethod
    def _prepare(runner: DockerRunner) -> None:
        """Check that Docker is usable and that the image is there."""
        runner.preflight()
        runner.ensure_image()

    def _execute(self, options: dict, config_file: Path | None = None) -> int:
        """Run the whole analysis for validated `options`; return the exit status.

        `config_file` is the loaded config file shown in the header, if any.

        Every failure raises `RubycriticError`.
        """
        target, root = self._resolve_target(options["path"])
        image = resolve_image(options["image"])
        out = Palette(sys.stdout)
        self._print_header(out, target, options, image, config_file)
        selection = self._select(out, target, root, options)
        if options["web"]:
            self._execute_web(options, target, selection, image, out)
            return 0

        runner = DockerRunner(image)
        self._prepare(runner)
        parsed = self._analyse(runner, root, selection.lines, options["details"])
        analyzer = self._report(parsed, options, target, root, out)
        # The gate uses every file, not only the displayed rows.
        failed = self._gate_failed(analyzer, parsed.results.values(), options["fail_on"])
        return 2 if failed else 0

    def _execute_web(
        self, options: dict, target: Path, selection: Selection, image: str, out: Palette
    ) -> None:
        """Analyse once, print the table and serve the HTML report until Ctrl+C.

        The port is bound before any Docker call. The server is closed and the
        report folder deleted on every way out; Ctrl+C is a normal end.
        """
        root = selection.root
        server = None
        try:
            server = ReportServer(options["port"])
            self._prepare(DockerRunner(image))
            with tempfile.TemporaryDirectory(
                prefix=REPORT_DIR_PREFIX, ignore_cleanup_errors=True
            ) as folder:
                report_dir = Path(folder)
                runner = DockerRunner(image, report_dir=report_dir)
                parsed = self._analyse(runner, root, selection.lines, options["details"])
                if parsed.html_report is None:
                    raise RubycriticError(
                        f"the RubyCritic output from {image} has no HTML report; "
                        "--web needs a newer tingle_rubycritic image"
                    )
                self._report(parsed, options, target, root, out)
                self._serve(server, parsed.html_report, report_dir, out)
        except KeyboardInterrupt:
            pass
        finally:
            if server is not None:
                server.close()

    @staticmethod
    def _serve(server: ReportServer, html_report: bool, report_dir: Path, out: Palette) -> None:
        """Print the URL and serve `report_dir`, unless the image wrote no report."""
        if not html_report:
            print(f"{out.YELLOW}{NO_REPORT_MESSAGE}{out.RESET}")
            return
        if not (report_dir / Constants.ENTRY_PAGE).is_file():
            raise RubycriticError(
                f"the HTML report did not reach {report_dir}; Docker may not share this "
                "folder with the host: set TMPDIR to a shared folder, then retry"
            )
        print(f"{out.BOLD}Web:{out.RESET} {server.url}")
        # The command blocks from here on: buffered output would not appear.
        sys.stdout.flush()
        server.serve(report_dir)
