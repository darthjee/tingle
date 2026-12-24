#!/usr/bin/env python3
"""executor.py — JavaScript/TypeScript code complexity via FTA (Docker).

Selects the JavaScript/TypeScript files under `<path>` on the host, runs FTA
inside the `darthjee/tingle_js_complexity` Docker image and reports one row
per file, classified by thresholds on the file's FTA score rounded to one
decimal. `Cyclo`, `Lines`, `Dup` and `Assessment` are information only.
`Dup` is the number of lines of the file in exact clones that jscpd found
among the selected files (`0`: checked, no clone; `-`: no data, for example
a parse error or a jscpd failure). It never sets a level and never changes
the exit code. When jscpd fails, a warning is printed and the run goes on.
The host needs Docker, not Node.js.

With `--web`, the container also writes jscpd's HTML report into a temporary
folder; after the table, an HTML report page rendered on the host (every
analysed file with its level, FTA score, cyclomatic complexity, lines,
duplicated lines and functions, plus a link to jscpd's report) is served on
`http://127.0.0.1:<port>/` (`--port`, default 8080) until Ctrl+C, then the
folder is deleted. `--fail-on` cannot be given with `--web` (a config
`fail_on` is ignored), `--port` needs `--web`, and neither has a config key.
`--min-level`, `--top` and `--details` apply to the table only. The image must
support `--html`.

`--details [N]` lists, under each shown file row, its N most complex
functions (from typhonjs-escomplex), sorted by cyclomatic complexity
(highest first), with their source lines of code and `path:line`.
`--details` alone means 5 and `--details 0` lists every function. A file
escomplex could not analyse shows `(per-function data unavailable)` instead;
when escomplex fails as a whole, a warning is printed and the run goes on.
Per-function data is information only: it never sets a level and never
changes the exit code.

File selection follows `file_size`, applied in this order: default and
`--exclude` directory names (`--no-default-excludes` drops the defaults),
`.gitignore` (unless `--no-gitignore`), `--ignore` globs, then `--include`
globs together with the fixed core extensions (`.js .mjs .cjs .jsx .ts .mts
.cts .tsx`, case-insensitive) and the .vue, .svelte and .astro single-file
components (their <script> blocks and Astro frontmatter only; case-insensitive,
no skip rule applies to them), then the declaration files (`.d.ts`,
`.d.mts`, `.d.cts`), then the minified bundles (`.min.js`, `.min.mjs`,
`.min.cjs`, case-insensitive; `--no-default-excludes` drops this skip too,
and `--include` never brings them back). Symlinks resolving outside the
mount root are skipped. For a single-file `<path>` the directory excludes
don't apply and the globs match the file name; a minified single file is
skipped unless `--no-default-excludes`.

Personal defaults are read from the `js_complexity` section of
`~/.tingle/code_check/config.json` (keys: warn, error, critical, top, exclude,
ignore, include, no_default_excludes, gitignore, fail_on, min_level, image,
details; there is no `ext`). Single values given on the CLI win over the config, which
wins over the built-in defaults; list values (exclude, ignore, include) are
concatenated, config first, and deduplicated. `--no-default-excludes` and
`--no-gitignore` win over the config. An invalid config prints
`Error: <path>: <reason>` and exits with status 1 before any file selection
or Docker call. `--no-config` skips the file entirely.

Example config:
    {"js_complexity": {"warn": 40, "ignore": ["**/*.test.ts"], "fail_on": "error"}}

Exit status: 0 on success (also when no file is selected), 1 on errors (bad
option, invalid config, path missing or unreadable, Docker missing or failing, image pull
failure, container failure, unparsable output) and 2 when `--fail-on` is set
and any file reaches that level. With `--web` it is 0 after Ctrl+C, when no
file is selected or none can be parsed, 1 on errors (also a busy port, an image
too old or a report that did not reach the host) and never 2.

Dependencies: standard library only; Docker on the host at run time.

Usage:
    tingle code_check js_complexity <path> [options]

Examples
--------
    tingle code_check js_complexity ./src
    tingle code_check js_complexity ./src --warn 40 --error 55 --critical 70
    tingle code_check js_complexity ./src --top 10 --min-level warn
    tingle code_check js_complexity ./src --fail-on error
    tingle code_check js_complexity ./src --details
    tingle code_check js_complexity ./src --details 0
    tingle code_check js_complexity ./src --image tingle_js_complexity:dev
    tingle code_check js_complexity ./src --exclude test,fixtures
    tingle code_check js_complexity ./src --no-default-excludes --exclude vendor
    tingle code_check js_complexity ./src --ignore '**/*.test.ts'
    tingle code_check js_complexity ./src --include 'src/**'
    tingle code_check js_complexity ./src --no-gitignore
    tingle code_check js_complexity . --no-config
    tingle code_check js_complexity ./src --web
    tingle code_check js_complexity ./src --web --port 9000

"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from code_check.config import load_section
from code_check.docker_check.executor import DockerCheck
from code_check.docker_check.report_server import ReportServer
from code_check.file_size.file_analyzer import FileAnalyzer
from code_check.js_complexity.config import validate
from code_check.js_complexity.constants import Constants
from code_check.js_complexity.docker_runner import DockerRunner, decode, write_stderr
from code_check.js_complexity.errors import JsComplexityError
from code_check.js_complexity.flags import FLAGS
from code_check.js_complexity.image import resolve_image
from code_check.js_complexity.output_parser import (
    FileResult,
    OutputFormatError,
    ParsedOutput,
    parse,
)
from code_check.js_complexity.reporter import Reporter
from code_check.js_complexity.selection import Selection, select_files
from code_check.js_complexity.web_report import render
from code_check.palette import Palette

# Program name shown in the help usage line.
PROG = "tingle code_check js_complexity"

# Section of the config file holding this command's options.
CONFIG_SECTION = "js_complexity"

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

# Threshold options validated as numbers >= 0.
THRESHOLD_KEYS = ("warn", "error", "critical")

# Name prefix of the temporary folder the HTML report is written to.
REPORT_DIR_PREFIX = "tingle-js-complexity-"

# Printed (then exit 0) in web mode when no file could be parsed.
NO_REPORT_MESSAGE = "No HTML report to serve: no file could be parsed."


class CheckJsComplexity(DockerCheck):
    """Orchestrate the flow: parse → validate → resolve → select → run → report."""

    PROG = PROG
    FLAGS = FLAGS
    CONFIG_SECTION = CONFIG_SECTION
    SINGLE_DEFAULTS = SINGLE_DEFAULTS
    LIST_KEYS = ("ignore", "include")
    THRESHOLD_KEYS = THRESHOLD_KEYS
    DEFAULT_EXCLUDES = Constants.DEFAULT_EXCLUDES
    NO_FILES_MESSAGE = "No JavaScript/TypeScript files found for analysis."
    error_class = JsComplexityError
    WEB = True

    validate_config = staticmethod(validate)

    @staticmethod
    def _load_section(name: str, path: Path | None = None) -> dict | None:
        """Read the config section through this module's `load_section`."""
        return load_section(name, path)

    @staticmethod
    def _select_files(target: Path, root: Path, **kwargs) -> Selection:
        """Select the JS/TS files through this module's `select_files`."""
        return select_files(target, root, **kwargs)

    @classmethod
    def _selection_options(cls, options: dict) -> dict:
        """Extend the base selection options with the minified-bundle skip.

        Minified bundles are skipped unless `no_default_excludes` is set.
        """
        return {
            **super()._selection_options(options),
            "skip_minified": not bool(options.get("no_default_excludes")),
        }

    @staticmethod
    def _gate_value(result: FileResult) -> float:
        """Classify a file for the `--fail-on` gate by its rounded FTA score."""
        return result.score

    @staticmethod
    def _parse_output(proc, lines: list[str], image: str) -> ParsedOutput:
        """Parse the container stdout; on a contract break pass its stderr through and fail."""
        try:
            return parse(decode(proc.stdout), lines)
        except OutputFormatError as exc:
            write_stderr(proc)
            raise JsComplexityError(
                f"could not parse the output of {image}: {exc.reason}"
            ) from exc

    @classmethod
    def _print_warnings(cls, parsed: ParsedOutput, reporter: Reporter, image: str) -> None:
        """Warn about the refused lines, the unparsable files, then jscpd and escomplex.

        A path-less `jscpd` warning means jscpd failed: no duplication data.
        A path-less `escomplex` warning means escomplex failed: no per-function
        data. Per-file `escomplex` warnings (with a `path`) are not printed.
        """
        for line, message in parsed.refused:
            cls._warn(f"the image skipped {line}: {message}")
        for line, message in sorted(parsed.parse_errors.items()):
            cls._warn(f"cannot parse {reporter.display_path(line)}: {message}")
        for warning in parsed.warnings:
            if warning["tool"] == "jscpd" and "path" not in warning:
                cls._warn(
                    f"jscpd failed in {image}; duplication data is not available: "
                    f"{warning['message']}"
                )
        for warning in parsed.warnings:
            if warning["tool"] == "escomplex" and "path" not in warning:
                cls._warn(
                    f"escomplex failed in {image}; per-function data is not available: "
                    f"{warning['message']}"
                )

    @staticmethod
    def _prepare(runner: DockerRunner) -> None:
        """Check that Docker is usable and that the image is there."""
        runner.preflight()
        runner.ensure_image()

    def _analyse(
        self, runner: DockerRunner, root: Path, lines: list[str], image: str
    ) -> ParsedOutput:
        """Run the container on the selected `lines` and return its checked output."""
        proc = runner.run(root, lines)
        runner.check_outcome(proc, root)
        return self._parse_output(proc, lines, image)

    def _report(
        self, parsed: ParsedOutput, options: dict, target: Path, root: Path, image: str, out: Palette
    ) -> tuple[FileAnalyzer, Reporter]:
        """Print the warnings and the table; return the analyzer and the reporter used."""
        analyzer = FileAnalyzer(options["warn"], options["error"], options["critical"])
        reporter = Reporter(analyzer, target, root, out)
        self._print_warnings(parsed, reporter, image)
        reporter.report(parsed, options["min_level"], options["top"], options["details"])
        return analyzer, reporter

    def _execute(self, options: dict, config_file: Path | None = None) -> int:
        """Run the whole analysis for validated `options`; return the exit status.

        Every failure raises `JsComplexityError`.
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
        parsed = self._analyse(runner, root, selection.lines, image)
        analyzer, _reporter = self._report(parsed, options, target, root, image, out)
        # The gate uses every level row (never PARSE files), not only the displayed ones.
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
            server = ReportServer(options["port"], JsComplexityError, Constants.ENTRY_PAGE)
            self._prepare(DockerRunner(image))
            with tempfile.TemporaryDirectory(
                prefix=REPORT_DIR_PREFIX, ignore_cleanup_errors=True
            ) as folder:
                report_dir = Path(folder)
                runner = DockerRunner(image, report_dir=report_dir)
                parsed = self._analyse(runner, root, selection.lines, image)
                if parsed.html_report is None:
                    raise JsComplexityError(
                        f"the output from {image} has no HTML report; "
                        "--web needs a newer tingle_js_complexity image"
                    )
                analyzer, reporter = self._report(parsed, options, target, root, image, out)
                self._serve(server, parsed, analyzer, reporter, report_dir, out)
        except KeyboardInterrupt:
            pass
        finally:
            if server is not None:
                server.close()

    @staticmethod
    def _write_page(
        parsed: ParsedOutput, analyzer: FileAnalyzer, reporter: Reporter, report_dir: Path
    ) -> None:
        """Write `index.html` into `report_dir`, linking jscpd's report when the image wrote it."""
        html = render(
            parsed, analyzer, reporter.display_path, jscpd_link=bool(parsed.html_report)
        )
        try:
            (report_dir / Constants.ENTRY_PAGE).write_text(html, encoding="utf-8")
        except OSError as exc:
            raise JsComplexityError(f"could not write the HTML report page: {exc}") from exc

    def _serve(
        self,
        server: ReportServer,
        parsed: ParsedOutput,
        analyzer: FileAnalyzer,
        reporter: Reporter,
        report_dir: Path,
        out: Palette,
    ) -> None:
        """Write the page, print the URL and serve `report_dir`, unless no file was parsed."""
        if not parsed.results:
            print(f"{out.YELLOW}{NO_REPORT_MESSAGE}{out.RESET}")
            return
        if parsed.html_report and not (report_dir / Constants.JSCPD_REPORT).is_file():
            raise JsComplexityError(
                f"the HTML report did not reach {report_dir}; Docker may not share this "
                "folder with the host: set TMPDIR to a shared folder, then retry"
            )
        self._write_page(parsed, analyzer, reporter, report_dir)
        print(f"{out.BOLD}Web:{out.RESET} {server.url}")
        # The command blocks from here on: buffered output would not appear.
        sys.stdout.flush()
        server.serve(report_dir)
