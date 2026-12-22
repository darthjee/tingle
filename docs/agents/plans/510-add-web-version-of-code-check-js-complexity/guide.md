# Guide Plan: Add web version of code_check js_complexity

Main plan: [plan.md](plan.md)

## Shared contracts

Behaviour to document: `--web` serves an HTML report (a complexity page with every file, collapsible per-function data, and one link to the jscpd duplication report) on `http://127.0.0.1:<port>/` until Ctrl+C; `--port N` (1 to 65535, default 8080, needs `--web`); `--fail-on` is rejected with `--web` and a config `fail_on` is ignored; the page ignores `--top`, `--min-level` and `--details`; no config keys; loopback only; the report folder is a temporary folder mounted into the container, so on Docker Desktop it must be shared (set `TMPDIR` to a shared folder when mounting fails); an older image gives `--web needs a newer tingle_js_complexity image`.

## Implementation Steps

### Step 1 — Document --web and --port in the js_complexity guide

In `docs/guides/code_check/js_complexity.md` add `--web` and `--port` to the options, a "Web report" section (what the page shows, the jscpd link, the loopback-only server, `Ctrl+C`, exit codes, Docker Desktop and `TMPDIR`, the old-image error, which options the page ignores), and an example. Follow the structure of the web section that #505 added to `docs/guides/code_check/rubycritic.md`.

### Step 2 — Update the cross-references

In `docs/guides/code_check.md` and `docs/guides/README.md`, mention the web mode of `js_complexity` wherever the same files mention it for `rubycritic`.

## Files to Change

- `docs/guides/code_check/js_complexity.md` — options, "Web report" section, examples.
- `docs/guides/code_check.md`, `docs/guides/README.md` — cross-references where rubycritic's web mode is mentioned.

## Notes

- Write the user-facing behaviour only; no internals.
