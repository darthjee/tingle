# Project Instructions

Last updated: 2026-10-11

You are an assistant helping maintain Tingle, a personal collection of small,
independent utility scripts.

Tingle is a personal repository of everyday utility scripts — a code "Swiss Army
knife". It has no single theme; each script is a small, independent tool for a
recurring task such as file scraping, bulk renaming, or copying files between
git branches.

## Stack

- **Shell** (Bash) — `shell/`
- **Python** — `python/`
- **Node.js** — `node/`

## Conventions

Priority keywords (**MUST**, **SHOULD**, **NEVER**) follow RFC 2119 and are
written in uppercase on purpose.

- **SHOULD**: Scripts are independent and runnable on their own — avoid
  introducing cross-script dependencies unless truly shared.
- **SHOULD**: Each script document its own usage and dependencies in a
  header comment.
- **SHOULD**: New scripts be added to the table in `README.md`.

## Boundaries

- **NEVER**: introduce cross-script dependencies unless truly shared.
- **MUST**: document a script's usage and dependencies in a header comment
  whenever it is added or modified, unless the change does not affect its
  usage or dependencies (e.g. typo fixes, formatting, internal refactors).
- **MUST**: add a new script to the table in `README.md`, unless it is an
  internal helper not meant to be invoked directly.
- **NEVER**: place implementation code outside `shell/`, `python/`,
  `node/`, or `bin/`, except for build, release, install and CI tooling and
  config (e.g. `Makefile`, `scripts/`, `install/`, `completions/`,
  `commands/`, `docker-compose.yml`, `.circleci/`, `.github/`).
- **NEVER**: place data files outside the folders that hold them:
  `sources/` holds the module source definitions and indexes (the tracked
  `sources/index/default.json`, the release-generated `sources/default.json`,
  and the git-ignored `sources/vendor/` and `sources/cache/`).
- **NEVER**: place documentation anywhere other than `docs/guides/`
  (user-facing guides) or `docs/agents/` (agent-facing docs), except for
  root-level files required by tooling or convention (`README.md`,
  `AGENTS.md`, `CLAUDE.md`, `DOCKERHUB_DESCRIPTION.md`, and
  templates/instructions under `.github/`).
- **MUST**: update the relevant file(s) under `docs/agents/` whenever an
  architectural change is made; if no existing file covers the area, add
  one and list it in the Documentation table.
- **MUST**: update the matching guide in `docs/guides/` whenever a
  command's user-visible behaviour changes; if the command has no guide
  yet, note that in the PR description.

## Tools

Specialist agents are defined under `.claude/agents/`, which holds their
full descriptions. Delegate work to the agent that owns the area:

- `architect` — cross-cutting tasks, multi-agent coordination, root-level
  files.
- `cli` — entry points under `bin/` (arg parsing, `--help`, exit codes,
  dispatch into the language folders).
- `node` — Node.js scripts under `node/`.
- `python` — Python scripts under `python/`, except `python/tests/shell/`,
  which belongs to `shell`.
- `shell` — Bash/Shell scripts under `shell/`, the shell test harness
  under `python/tests/shell/`, the install and update scripts under
  `install/`, and the module sources data under `sources/`.
- `product-owner` — content under `docs/agents/` (architecture, flow, folder
  structure, contributing, issues, plans, specs).
- `guide` — content under `docs/guides/` (end-user guides, one per `tingle`
  command, and the guides index).
- `examples` — content under `examples/` (shipped, terminal-printed
  walkthroughs, one folder per `tingle` command).

## Documentation

Agent-facing project documentation lives under
[`docs/agents/`](docs/agents/); end-user guides live under
[`docs/guides/`](docs/guides/README.md):

| File | Contents |
|------|----------|
| [Folder Structure](docs/agents/folder-structure.md) | Top-level directory layout and the role of each folder. |
| [Architecture](docs/agents/architecture.md) | Source layout, modules, code style, and implementation guidelines. |
| [Flow](docs/agents/flow.md) | Main runtime flow of the application. |
| [Module system](docs/agents/module.md) | Module system: loader, install guard chain, sources and catalog, trust model, test harness. |
| [Plans](docs/agents/plans/) | Implementation plans for ongoing or upcoming features. |
| [Issues](docs/agents/issues/) | Detailed specs for open issues. |
| [Specs](docs/agents/specs.md) | Temporary feature specs for split issues, indexed by specs.md. |
| [Contributing](docs/agents/contributing.md) | Commit guidelines, PR standards, code organization, and refactoring rules. |
| [User Guides](docs/guides/README.md) | End-user guides, one per `tingle` command. |

### Issues (`docs/agents/issues/`)

Each file documents an issue in detail. Naming convention:

```
docs/agents/issues/<issue_id>_<issue_name>.md
```

Example: `docs/agents/issues/5_release_docker_image.md` for issue #5.

### Plans (`docs/agents/plans/`)

Each plan is a directory named after the issue ID and topic, containing one or more related files:

```
docs/agents/plans/<issue_id>_<topic>/<related_files>.md
```

Example: `docs/agents/plans/12_add-auth/plan.md` for issue #12.

### Specs (`docs/agents/specs/`)

Specs are temporary, feature-level design documents shared by the sub-issues
of a split issue. Each topic gets its own folder with a shared-contracts
`README.md` and one file per feature:

```
docs/agents/specs/<topic>/README.md
docs/agents/specs/<topic>/<feature>.md
```

Example: `docs/agents/specs/add-auth/README.md` for issue #12. A
topic's folder is removed once its split issue is done; the permanent index
[`docs/agents/specs.md`](docs/agents/specs.md) lists the current specs.

## Commit Attribution

Commit co-author trailers follow arcanum's resolved `git.omit_model_coauthor` and `git.remove_coauthors` config (check them with `/arcanum-check-config`); this overrides Claude Code's own attribution reminder for every commit, including ones written by hand.
