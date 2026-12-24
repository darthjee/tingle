"use strict";

// jscpd invocation and per-file duplicated lines
// (docs/agents/tingle-js-complexity-image.md, "Contract").
//
// A jscpd failure is never fatal: every file keeps `duplication: null` and
// one path-less {tool: "jscpd", message} warning is added.
//
// In --html mode jscpd also writes its HTML report, which is copied to
// /report/jscpd-report.html with every staged name (plain/<n>.<ext>,
// sfc/<n>.<ext>.<vext>) replaced by the real path of input line <n>. A failed
// copy or rewrite is never fatal either: the file is deleted and one
// path-less jscpd warning is added.

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");
const { EntrypointError } = require("./errors");
const { STAGE_DIR, stagedNames, stagedNumber, stagedSizes } = require("./staging");

const JSCPD_HOME = "/opt/tingle_js_complexity/node_modules/jscpd";
const JSCPD = "/opt/tingle_js_complexity/node_modules/.bin/jscpd";
const OUTPUT_DIR = "/tmp/jscpd";
const REPORT_NAME = "jscpd";
const REPORT_PATH = path.join(OUTPUT_DIR, `${REPORT_NAME}.json`);
const HTML_PATH = path.join(OUTPUT_DIR, `${REPORT_NAME}.html`);
const HTML_DIR = "/report";
const HTML_TARGET = path.join(HTML_DIR, "jscpd-report.html");
const MAX_SIZE = 1024 * 1024; // --max-size 1mb
// A file jscpd reads has at most MAX_SIZE bytes, so at most MAX_SIZE + 1 lines.
const MAX_LINE = MAX_SIZE + 1;
const ARGS = [
  STAGE_DIR,
  "--output", OUTPUT_DIR, "--report-name", REPORT_NAME,
  "--silent", "--no-tips", "--no-colors",
  "--min-tokens", "50", "--min-lines", "5", "--mode", "mild", "--kind", "exact",
  "--format", "javascript,typescript,jsx,tsx",
  "--formats-exts", "javascript:js,mjs,cjs;typescript:ts,mts,cts;jsx:jsx;tsx:tsx",
  "--cross-formats", "js-ts",
  "--no-gitignore", "--max-size", "1mb",
];
const REPORTERS = (html) => ["--reporters", html ? "json,html" : "json"];
const MAX_BUFFER = 1024 * 1024 * 1024;

// Soft failure: the reason ends up in the jscpd warning.
class JscpdError extends Error {}

// "5.4.1", from jscpd's own package.json.
function jscpdVersion() {
  let version;
  try {
    version = JSON.parse(fs.readFileSync(path.join(JSCPD_HOME, "package.json"), "utf8")).version;
  } catch (error) {
    throw new EntrypointError(`cannot read the jscpd version: ${error.message}`);
  }
  if (typeof version !== "string") throw new EntrypointError("cannot read the jscpd version");
  return version;
}

// Runs jscpd on the staged tree. Its stdout (a summary, printed even with
// --silent) and stderr both go to stderr: stdout holds only the JSON.
function runJscpd(html) {
  fs.rmSync(OUTPUT_DIR, { recursive: true, force: true });
  const result = spawnSync(JSCPD, [...REPORTERS(html), ...ARGS], { cwd: "/tmp", maxBuffer: MAX_BUFFER });
  if (result.stdout) process.stderr.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  if (result.error) throw new JscpdError(`jscpd: ${result.error.message}`);
  if (result.signal) throw new JscpdError(`jscpd killed by ${result.signal}`);
  if (result.status !== 0) throw new JscpdError(`jscpd exited with status ${result.status}`);
}

// Fails (a jscpd failure) when /report is missing or not writable.
function checkReportDir() {
  try {
    fs.accessSync(HTML_DIR, fs.constants.W_OK);
  } catch (_error) {
    throw new JscpdError(`${HTML_DIR} is missing or not writable`);
  }
}

function readReport() {
  let text;
  try {
    text = fs.readFileSync(REPORT_PATH, "utf8");
  } catch (_error) {
    throw new JscpdError(`jscpd report ${REPORT_PATH} is missing`);
  }
  try {
    return JSON.parse(text);
  } catch (_error) {
    throw new JscpdError(`jscpd report ${REPORT_PATH} is not valid JSON`);
  }
}

// {number, start, end} of one clone side, validated.
function cloneSide(side, staged) {
  const valid = side && typeof side === "object" && typeof side.name === "string"
    && Number.isInteger(side.start) && Number.isInteger(side.end)
    && side.start >= 1 && side.end >= side.start && side.end <= MAX_LINE;
  if (!valid) throw new JscpdError("jscpd report has a malformed duplicates entry");
  const number = stagedNumber(side.name);
  if (number === null || !staged.has(number)) {
    throw new JscpdError(`jscpd reported an unknown path: ${side.name}`);
  }
  return { number, start: side.start, end: side.end };
}

// Map: input line number -> Set of duplicated line numbers.
function coveredLines(report, staged) {
  const duplicates = report && typeof report === "object" ? report.duplicates : undefined;
  if (!Array.isArray(duplicates)) throw new JscpdError("jscpd report has no duplicates list");
  const covered = new Map();
  for (const clone of duplicates) {
    if (!clone || typeof clone !== "object") {
      throw new JscpdError("jscpd report has a malformed duplicates entry");
    }
    for (const side of [cloneSide(clone.firstFile, staged), cloneSide(clone.secondFile, staged)]) {
      if (!covered.has(side.number)) covered.set(side.number, new Set());
      const lines = covered.get(side.number);
      for (let line = side.start; line <= side.end; line += 1) lines.add(line);
    }
  }
  return covered;
}

function escapeHtml(text) {
  return text.replace(/[&<>"']/g, (char) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]
  ));
}

function escapeRegExp(text) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// Replaces every staged name in `html` (whole tokens only: "plain/1.ts" never
// matches inside "plain/11.ts" or "xplain/1.ts") by the HTML-escaped real
// path of its input line.
function rewriteNames(html, files) {
  const replacements = new Map();
  for (const [name, number] of stagedNames()) {
    const entry = files[number - 1];
    if (entry) replacements.set(name, escapeHtml(entry.path));
  }
  if (replacements.size === 0) return html;
  const alternatives = [...replacements.keys()]
    .sort((a, b) => b.length - a.length)
    .map(escapeRegExp)
    .join("|");
  const pattern = new RegExp(`(?<![\\w./-])(?:${alternatives})(?![\\w/-]|\\.\\w)`, "g");
  return html.replace(pattern, (name) => replacements.get(name));
}

// Copies the HTML report to /report with the real paths. Returns true when
// the file was written; otherwise deletes any partial file, adds one
// path-less jscpd warning and returns false.
function writeHtmlReport(files, warnings) {
  try {
    let html;
    try {
      html = fs.readFileSync(HTML_PATH, "utf8");
    } catch (_error) {
      throw new JscpdError(`jscpd HTML report ${HTML_PATH} is missing`);
    }
    fs.writeFileSync(HTML_TARGET, rewriteNames(html, files));
    return true;
  } catch (error) {
    try {
      fs.rmSync(HTML_TARGET, { force: true });
    } catch (_removeError) {
      // Nothing more can be done: the warning below tells the caller.
    }
    const reason = error instanceof JscpdError ? error.message : `cannot write ${HTML_TARGET}: ${error.message}`;
    warnings.push({ tool: "jscpd", message: reason.split("\n")[0] });
    return false;
  }
}

// Runs jscpd and fills files[].duplication. Never throws on a jscpd failure.
// With `html`, also writes /report/jscpd-report.html; returns whether that
// file was written.
function applyJscpd(files, staged, warnings, html = false) {
  let covered;
  try {
    if (html) checkReportDir();
    runJscpd(html);
    covered = coveredLines(readReport(), staged);
  } catch (error) {
    if (!(error instanceof JscpdError)) throw error;
    for (const entry of files) entry.duplication = null;
    warnings.push({ tool: "jscpd", message: error.message.split("\n")[0] });
    return false;
  }
  const sizes = stagedSizes();
  for (const number of staged) {
    const entry = files[number - 1];
    const size = sizes.get(number);
    if (entry.parse_error || size === undefined || size > MAX_SIZE) continue;
    const lines = covered.get(number);
    entry.duplication = { lines: lines ? lines.size : 0 };
  }
  return html ? writeHtmlReport(files, warnings) : false;
}

module.exports = { applyJscpd, jscpdVersion };
