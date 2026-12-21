# frozen_string_literal: true

# Entrypoint of the tingle_rubycritic image (`tingle code_check rubycritic`).
#
# Usage (inside the container, working directory /src):
#   printf '%s\n' app/a.rb lib/b.rb | ruby /opt/tingle_rubycritic/entrypoint.rb [--html]
#
# Arguments:
#   --html  also write RubyCritic's HTML report into /report, which must be
#           mounted writable. The entry page is /report/overview.html, the
#           assets are under /report/assets/ and every link is relative.
#         Any other argument is ignored.
# Input:  stdin, one file path per line, relative to the working directory.
#         Blank lines are ignored; duplicates are kept once, at their first
#         position.
# Output: stdout, exactly one JSON object followed by "\n": RubyCritic's
#         report.json plus two top-level keys, "parse_errors" and "methods"
#         (Flog's per-method scores: path, name, line, score; sorted by score
#         descending, then path, then name). Everything else (RubyCritic's
#         own stdout and stderr included) goes to stderr.
#         With --html only, one more top-level key, "html_report": true when
#         the report was written to /report, false when no file survived the
#         pre-parse (or stdin was empty), so RubyCritic did not run. A report
#         that can't be written is a failure: nothing is printed on stdout.
# Exit:   0 when the JSON was printed; RubyCritic's status when it fails;
#         1 on any other failure (one-line reason on stderr).
#
# Files RubyCritic 5.0.0 can't parse would abort the whole run (Reek raises on
# the first syntax error), so every path is pre-parsed with Reek's own parser
# first. Failures go to "parse_errors" and are not passed to RubyCritic.
#
# The project's own coverage/ (SimpleCov data) is ignored: RubyCritic runs
# with --coverage-path /tmp/coverage (never created, so coverage is always
# empty) and RUBYOPT preloads coverage_path_patch.rb, which makes RubyCritic
# 5.0.0 honour that flag. Nothing is ever written under /src.
#
# Dependencies: the locked bundle (rubycritic 5.0.0, reek, flog) from
# /opt/tingle_rubycritic/Gemfile.lock.
#
# Contract: docs/agents/tingle-rubycritic-image.md ("Contract").

# Real stdout, written to once at the very end. Anything printed through
# $stdout before that (warnings, library output) goes to stderr instead.
OUTPUT = $stdout.dup
$stdout = $stderr

require "bundler/setup"
require "fileutils"
require "flog"
require "json"
require "reek"
require "set"

REPORT_DIR = "/tmp/out"
REPORT_PATH = File.join(REPORT_DIR, "report.json")
COVERAGE_PATH = "/tmp/coverage"
COVERAGE_PATH_PATCH = File.expand_path("coverage_path_patch.rb", __dir__)
HTML_DIR = "/report"
HTML_ENTRY_PAGE = File.join(REPORT_DIR, "overview.html")
HTML_MODE = ARGV.include?("--html")

def fail_with(reason, status = 1)
  warn("tingle_rubycritic: #{reason.to_s.lines.first.to_s.strip}")
  exit(status)
end

def read_paths
  data = $stdin.binmode.read
  seen = Set.new
  data.split("\n".b).each_with_object([]) do |line, paths|
    next if line.strip.empty?

    path = line.force_encoding(Encoding::UTF_8)
    paths << path if seen.add?(path)
  end
end

def pre_parse(paths)
  parse_errors = []
  survivors = paths.select do |path|
    Reek::Source::SourceCode.new(source: File.read(path), origin: path).syntax_tree
    true
  rescue StandardError, ScriptError => e
    parse_errors << { "path" => path, "message" => e.message.to_s.lines.first.to_s.strip }
    false
  end
  [survivors, parse_errors]
end

def run_rubycritic(paths)
  FileUtils.rm_rf(REPORT_DIR)
  formats = ["--format", "json"]
  formats += ["--format", "html"] if HTML_MODE
  command = ["bundle", "exec", "rubycritic", *formats, "--no-browser", "-p", REPORT_DIR,
             "--coverage-path", COVERAGE_PATH, *paths]
  env = { "RUBYOPT" => [ENV["RUBYOPT"], "-r#{COVERAGE_PATH_PATCH}"].compact.join(" ") }
  system(env, *command, out: $stderr, err: $stderr)
  status = $?
  fail_with("could not run rubycritic") if status.nil?
  return if status.success?

  code = status.exitstatus
  fail_with("rubycritic exited with status #{code || status}", code.nil? || code.zero? ? 1 : code)
end

def read_report
  fail_with("#{REPORT_PATH} is missing") unless File.file?(REPORT_PATH)

  report = JSON.parse(File.read(REPORT_PATH))
  fail_with("#{REPORT_PATH} is not a JSON object") unless report.is_a?(Hash)

  report
rescue JSON::ParserError => e
  fail_with("#{REPORT_PATH} is not valid JSON: #{e.message}")
end

# Copies the finished HTML report into the mounted HTML_DIR. RubyCritic can't
# write there itself: run_rubycritic deletes its output folder first, which
# fails on a mount point.
def publish_html_report
  fail_with("#{HTML_ENTRY_PAGE} is missing") unless File.file?(HTML_ENTRY_PAGE)

  FileUtils.cp_r(File.join(REPORT_DIR, "."), HTML_DIR)
rescue StandardError => e
  fail_with("could not write the HTML report to #{HTML_DIR}: #{e.message}")
end

# Flog's per-method scores for the given paths, as
# [{"path", "name", "line", "score"}], sorted by score descending, then path,
# then name. Flog's non-method buckets ("...#none") are left out.
def method_scores(paths)
  flog = Flog.new(all: true, methods: true, quiet: true)
  flog.flog(*paths)
  methods = flog.totals.filter_map do |name, score|
    next if name.end_with?("#none")

    location = flog.method_locations[name]
    next unless location

    path, _, lines = location.rpartition(":")
    { "path" => path, "name" => name, "line" => lines.split("-").first.to_i, "score" => score.round(2) }
  end
  methods.sort_by { |entry| [-entry["score"], entry["path"], entry["name"]] }
end

def emit(object)
  OUTPUT.write(JSON.generate(object), "\n")
  OUTPUT.flush
end

begin
  survivors, parse_errors = pre_parse(read_paths)

  if survivors.empty?
    empty = { "metadata" => nil, "analysed_modules" => [], "score" => nil, "parse_errors" => parse_errors,
              "methods" => [] }
    empty["html_report"] = false if HTML_MODE
    emit(empty)
    exit(0)
  end

  run_rubycritic(survivors)
  report = read_report
  report["parse_errors"] = parse_errors
  report["methods"] = method_scores(survivors)
  if HTML_MODE
    publish_html_report
    report["html_report"] = true
  end
  emit(report)
  exit(0)
rescue SystemExit
  raise
rescue Exception => e # rubocop:disable Lint/RescueException
  fail_with("#{e.class}: #{e.message}")
end
