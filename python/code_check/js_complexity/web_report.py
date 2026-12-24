"""web_report.py — Render the js_complexity HTML report page (`index.html`).

`render(parsed, analyzer, display_path, jscpd_link=...)` turns the parsed
container output into one self-contained HTML page: the tool versions, a
summary (files per level and the thresholds), a table of every analysed file
(`--top`, `--min-level` and `--details` do not apply), sorted by FTA score
descending, each row followed by a collapsible list of its functions, the
files that could not be parsed, the warnings and a link to jscpd's own
report (`jscpd-report.html`, written next to the page by the image) when
`jscpd_link` is true.

The labels follow the user's thresholds because the page is rendered on the
host. Every value that comes from the analysed code (paths, function names,
messages, assessments) goes through `html.escape`. The page has inline CSS,
no external asset and no JavaScript.

Dependencies: standard library only.
"""

from __future__ import annotations

from collections.abc import Callable
from html import escape

from code_check.file_size.file_analyzer import FileAnalyzer
from code_check.js_complexity.constants import Constants
from code_check.js_complexity.output_parser import (
    PARSE_ERROR_TOOLS,
    FileResult,
    ParsedOutput,
)
from code_check.js_complexity.reporter import Reporter

TITLE = "tingle js_complexity"

STYLE = """\
body { font-family: system-ui, sans-serif; margin: 2rem; color: #1f2933; }
h1 { margin-bottom: 0.25rem; }
h2 { margin-top: 2rem; }
table { border-collapse: collapse; width: 100%; }
th, td { text-align: left; padding: 0.3rem 0.6rem; border-bottom: 1px solid #d9dee3; }
td.num, th.num { text-align: right; }
.muted { color: #66717d; }
.ok { color: #1a7f37; }
.warn { color: #9a6700; }
.error { color: #cf222e; }
.critical { color: #8250df; }
.parse { color: #66717d; }
details { margin: 0; }
summary { cursor: pointer; }
ul.functions { margin: 0.3rem 0 0.6rem 1.2rem; padding: 0; }
code { font-family: ui-monospace, monospace; }
"""

NO_FUNCTION_DATA = "(per-function data unavailable)"
NO_DUPLICATION_REPORT = "Duplication detail is not available for this run."


def _value(value: int | str | None) -> str:
    """Return a column value as escaped text, `-` when the tool has no data."""
    return "-" if value is None else escape(str(value))


def _dup(result: FileResult) -> str:
    """Return the duplicated line count as text, `-` when jscpd has no data."""
    return "-" if result.duplication is None else str(result.duplication["lines"])


def _versions(parsed: ParsedOutput) -> str:
    """Return the tool versions line (`FTA 3.1.0 · jscpd 5.4.1 ...`)."""
    names = {"fta": "FTA", "jscpd": "jscpd", "escomplex": "escomplex"}
    parts = [
        f"{names.get(tool, tool)} {version}"
        for tool, version in parsed.tool_versions.items()
        if version
    ]
    return escape(" · ".join(parts))


def _summary(
    rows: list[tuple[str, FileResult]], skipped: int, analyzer: FileAnalyzer
) -> str:
    """Return the summary section: files per level, FTA score and thresholds."""
    counts = {level: 0 for level in FileAnalyzer.LEVELS}
    for _line, result in rows:
        counts[analyzer.classify(result.score)[1]] += 1
    warn, error, critical = analyzer.thresholds
    levels = " | ".join(
        f'<span class="{level}">{counts[level]} {level.upper()}</span>'
        for level in FileAnalyzer.LEVELS
    )
    parse = f' | <span class="parse">{skipped} skipped (parse error)</span>' if skipped else ""
    return (
        "<h2>Summary</h2>\n"
        f"<p>{len(rows) + skipped} file(s) | {levels}{parse}</p>\n"
        f"<p>FTA score: {escape(Reporter.score_line(rows))}</p>\n"
        f'<p class="muted">Thresholds: warn={warn:g} | error={error:g} | critical={critical:g}</p>\n'
    )


def _functions(
    functions: list[dict] | None, path: str
) -> str:
    """Return the collapsible functions block of a file, or the unavailable note."""
    if functions is None:
        return f'<span class="muted">{NO_FUNCTION_DATA}</span>'
    if not functions:
        return ""
    items = "\n".join(
        f"<li>cyclo {function['cyclo']}, sloc {function['sloc']} "
        f"<code>{escape(function['name'])}</code> "
        f'<span class="muted">({escape(path)}:{function["line"]})</span></li>'
        for function in Reporter.select_functions(functions, 0)
    )
    return (
        f"<details><summary>{len(functions)} function(s)</summary>\n"
        f'<ul class="functions">\n{items}\n</ul></details>'
    )


def _row(
    line: str, result: FileResult, analyzer: FileAnalyzer, display_path: Callable[[str], str]
) -> str:
    """Return the table row of one analysed file, with its functions block."""
    label, level = analyzer.classify(result.score)
    path = display_path(line)
    functions = _functions(result.functions, path)
    return (
        "<tr>"
        f'<td class="{level}">{escape(label)}</td>'
        f'<td class="num">{result.score:.1f}</td>'
        f'<td class="num">{_value(result.cyclo)}</td>'
        f'<td class="num">{_value(result.lines)}</td>'
        f'<td class="num">{_dup(result)}</td>'
        f"<td>{_value(result.assessment)}</td>"
        f"<td><code>{escape(path)}</code>{'<br>' + functions if functions else ''}</td>"
        "</tr>"
    )


def _table(
    rows: list[tuple[str, FileResult]], analyzer: FileAnalyzer, display_path: Callable[[str], str]
) -> str:
    """Return the files section: one row per analysed file, highest score first."""
    if not rows:
        return "<h2>Files</h2>\n<p>No file was analysed.</p>\n"
    body = "\n".join(_row(line, result, analyzer, display_path) for line, result in rows)
    return (
        "<h2>Files</h2>\n<table>\n"
        "<thead><tr><th>Status</th><th class=\"num\">FTA</th><th class=\"num\">Cyclo</th>"
        "<th class=\"num\">Lines</th><th class=\"num\">Dup</th><th>Assessment</th>"
        "<th>File</th></tr></thead>\n"
        f"<tbody>\n{body}\n</tbody>\n</table>\n"
    )


def _parse_errors(parsed: ParsedOutput, display_path: Callable[[str], str]) -> str:
    """Return the section of the files that could not be parsed ('' when none)."""
    if not parsed.parse_errors:
        return ""
    items = "\n".join(
        f"<li><code>{escape(display_path(line))}</code>: {escape(message)}</li>"
        for line, message in sorted(parsed.parse_errors.items())
    )
    return f"<h2>Files that could not be parsed</h2>\n<ul>\n{items}\n</ul>\n"


def _warning_text(warning: dict, parsed: ParsedOutput, display_path: Callable[[str], str]) -> str:
    """Return one warning as `tool: [path: ]message`."""
    path = warning.get("path")
    where = ""
    if path is not None:
        known = path in parsed.results or path in parsed.parse_errors
        where = f"{display_path(path) if known else path}: "
    return f"{warning['tool']}: {where}{warning['message']}"


def _warnings(parsed: ParsedOutput, display_path: Callable[[str], str]) -> str:
    """Return the warnings section ('' when none); parse errors are listed apart."""
    shown = [
        w for w in parsed.warnings
        if not (w["tool"] in PARSE_ERROR_TOOLS and w.get("path") in parsed.parse_errors)
    ]
    if not shown:
        return ""
    items = "\n".join(
        f"<li>{escape(_warning_text(w, parsed, display_path))}</li>" for w in shown
    )
    return f"<h2>Warnings</h2>\n<ul>\n{items}\n</ul>\n"


def _duplication(jscpd_link: bool) -> str:
    """Return the duplication report section: a relative link, or why there is none."""
    if not jscpd_link:
        return f'<h2>Duplication</h2>\n<p class="muted">{NO_DUPLICATION_REPORT}</p>\n'
    return (
        "<h2>Duplication</h2>\n"
        f'<p><a href="{escape(Constants.JSCPD_REPORT, quote=True)}">jscpd report</a></p>\n'
    )


def render(
    parsed: ParsedOutput,
    analyzer: FileAnalyzer,
    display_path: Callable[[str], str],
    *,
    jscpd_link: bool,
) -> str:
    """Return the HTML of the report page for the `parsed` output.

    `display_path` maps a sent line to the path shown; `jscpd_link` adds the
    link to jscpd's report, which must then sit next to the page.
    """
    rows = Reporter.sort_rows(parsed.results)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{TITLE}</title>\n<style>\n{STYLE}</style>\n</head>\n<body>\n"
        f"<h1>{TITLE}</h1>\n"
        f'<p class="muted">{_versions(parsed)}</p>\n'
        f"{_summary(rows, len(parsed.parse_errors), analyzer)}"
        f"{_table(rows, analyzer, display_path)}"
        f"{_parse_errors(parsed, display_path)}"
        f"{_warnings(parsed, display_path)}"
        f"{_duplication(jscpd_link)}"
        "</body>\n</html>\n"
    )
