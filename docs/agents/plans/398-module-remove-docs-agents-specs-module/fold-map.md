# Fold map: docs/agents/specs/module/

Contract for this file: [plan.md](plan.md), "Fold map".

How to read it:

- One row per `##` and `###` section and destination. A section with two
  destinations has two rows. `####` subsections fold with their parent.
- `Status` is `covered` (already there, nothing to add), `pending` (still to
  be written; the writer sets `added` or `covered`) or `dropped`.
- `follow-up #D<n>` rows are code divergences. The architect replaces `D<n>`
  with the number of the follow-up issue.
- File names in the first column are under `docs/agents/specs/module/`.
- Every `docs/agents/module.md` row is `pending`, since that file does not
  exist yet. The writer may add `###` subheadings under each anchor.
- The notes under the table say which point is missing. The specs are partly
  older than the code: where they disagree, write what the code does.

| Spec file | Section | Destination | Status |
| --- | --- | --- | --- |
| `README.md` | Overview and staging | `docs/agents/module.md#layout` | pending |
| `README.md` | Core split | `docs/agents/module.md#layout` | pending |
| `README.md` | Feature specs | drop (spec index) | dropped |
| `README.md` | Merge order | drop (delivery order) | dropped |
| `README.md` | Shared work | drop (sub-issue ownership) | dropped |
| `README.md` | Dependencies | drop (sub-issue dependencies) | dropped |
| `README.md` | Layout | `docs/guides/module.md#what-it-does` | covered |
| `README.md` | Layout | `docs/agents/module.md#layout` | pending |
| `README.md` | Module metadata | `docs/guides/module.md#what-the-module-folder-holds` | covered |
| `README.md` | Module metadata | `docs/agents/module.md#layout` | pending |
| `README.md` | Version visibility | `docs/guides/module.md#tingle-module-show` | covered |
| `README.md` | Version visibility | `docs/agents/module.md#layout` | pending |
| `README.md` | Compatibility | `docs/guides/module.md#declaring-a-minimum-tingle-version` | covered |
| `README.md` | Compatibility | `docs/agents/module.md#layout` | pending |
| `README.md` | Separation from the core | `docs/agents/module.md#layout` | pending |
| `README.md` | Release guard | `docs/agents/module.md#layout` | pending |
| `README.md` | Runtime dependencies | `docs/guides/module.md#runtime-dependencies` | pending |
| `README.md` | Runtime dependencies | `docs/agents/module.md#runtime-dependencies` | pending |
| `README.md` | Interpreter version | `docs/guides/module.md#interpreter-version` | covered |
| `README.md` | Interpreter version | `docs/agents/module.md#runtime-dependencies` | pending |
| `README.md` | Inter-module calls | `docs/guides/module.md#core-helpers` | pending |
| `README.md` | Inter-module calls | `docs/agents/module.md#runtime-dependencies` | pending |
| `README.md` | Core helpers | `docs/guides/module.md#core-helpers` | covered |
| `README.md` | Core helpers | `docs/agents/module.md#runtime-dependencies` | pending |
| `README.md` | Docker images | `docs/guides/module.md#declaring-docker-images` | pending |
| `README.md` | Docker images | `docs/guides/module.md#removing-a-modules-images` | covered |
| `README.md` | Docker images | `docs/agents/module.md#runtime-dependencies` | pending |
| `README.md` | Alternatives considered | drop (rejected alternatives) | dropped |
| `README.md` | Precedence | `docs/guides/module.md#notes` | covered |
| `README.md` | Precedence | `docs/agents/module.md#command-maps` | pending |
| `README.md` | Naming | `docs/guides/module.md#what-the-module-folder-holds` | covered |
| `README.md` | Naming | `docs/agents/module.md#command-maps` | pending |
| `README.md` | The `path` rule | `docs/guides/module.md#what-the-module-folder-holds` | covered |
| `README.md` | The `path` rule | `docs/agents/module.md#command-maps` | pending |
| `README.md` | Failure policies | `docs/agents/module.md#command-maps` | pending |
| `README.md` | Warning and error text | `docs/agents/module.md#command-maps` | pending |
| `README.md` | Map reading contract | `docs/agents/module.md#command-maps` | pending |
| `README.md` | Minimum `jq` version | `docs/agents/module.md#command-maps` | pending |
| `README.md` | Hub verbs | `docs/agents/module.md#loader` | pending |
| `README.md` | `--help` layout | `docs/guides/module.md#what-it-does` | covered |
| `README.md` | `--help` layout | `docs/agents/module.md#loader` | pending |
| `README.md` | Exit codes | `docs/agents/module.md#module-surface` | pending |
| `README.md` | The `tingle module` surface | `docs/guides/module.md#what-it-does` | covered |
| `README.md` | The `tingle module` surface | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Flag syntax | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Flag syntax | follow-up #D2 | pending |
| `README.md` | Usage errors and help | `docs/guides/module.md#what-it-does` | pending |
| `README.md` | Usage errors and help | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Usage errors and help | follow-up #D2 | pending |
| `README.md` | Completion | `docs/guides/module.md#what-it-does` | pending |
| `README.md` | Completion | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Replacement and the drift guard | `docs/guides/module.md#replacing-and-downgrading` | covered |
| `README.md` | Replacement and the drift guard | `docs/agents/module.md#install-guard-chain` | pending |
| `README.md` | Dry run (`--check`) | `docs/guides/module.md#dry-run---check` | covered |
| `README.md` | Dry run (`--check`) | `docs/agents/module.md#install-guard-chain` | pending |
| `README.md` | `tingle module check` | `docs/guides/module.md#tingle-module-check` | covered |
| `README.md` | `tingle module check` | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Write lock | `docs/guides/module.md#when-an-install-is-refused` | covered |
| `README.md` | Write lock | `docs/agents/module.md#lock` | pending |
| `README.md` | `tingle module show` | `docs/guides/module.md#tingle-module-show` | covered |
| `README.md` | `tingle module show` | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Output and message conventions | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Untrusted text on the terminal | `docs/agents/module.md#module-surface` | pending |
| `README.md` | Deferred | drop (deferred items) | dropped |
| `README.md` | Enable and disable | `docs/guides/module.md#switching-a-module-off` | covered |
| `README.md` | Surface alternatives | drop (rejected alternatives) | dropped |
| `README.md` | Trust model | `docs/guides/module.md#trust-a-module-runs-as-you` | pending |
| `README.md` | Trust model | `docs/agents/module.md#trust-model` | pending |
| `README.md` | Trust model | `docs/agents/architecture.md#module-trust-model` | pending |
| `README.md` | Integrity | `docs/guides/module.md#install-by-name` | covered |
| `README.md` | Integrity | `docs/agents/module.md#trust-model` | pending |
| `README.md` | Signing | `docs/guides/module.md#trust-a-module-runs-as-you` | pending |
| `README.md` | Signing | `docs/agents/module.md#trust-model` | pending |
| `README.md` | Curation | `docs/guides/module.md#trust-a-module-runs-as-you` | pending |
| `README.md` | Curation | `docs/agents/module.md#trust-model` | pending |
| `README.md` | Curation | follow-up #D1 | pending |
| `README.md` | Backward compatibility | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | Usage status | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | Module commands across releases | `docs/guides/module.md#what-the-module-folder-holds` | pending |
| `README.md` | Module commands across releases | `docs/guides/module.md#notes` | pending |
| `README.md` | Module commands across releases | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | Core images and trust notices | `docs/guides/module.md#declaring-docker-images` | pending |
| `README.md` | Core images and trust notices | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | Updater interaction | `docs/guides/module.md#notes` | pending |
| `README.md` | Updater interaction | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | Downgrading | `docs/guides/module.md#notes` | covered |
| `README.md` | Downgrading | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | Version control | `docs/guides/module.md#notes` | covered |
| `README.md` | Version control | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | `code_check` on a checkout with modules | `docs/agents/module.md#backward-compatibility` | pending |
| `README.md` | Updater and release tests | drop (test list) | dropped |
| `README.md` | Test harness | `docs/agents/module.md#test-harness` | pending |
| `README.md` | Runner and location | `docs/agents/module.md#test-harness` | pending |
| `README.md` | Lanes | `docs/agents/module.md#test-harness` | pending |
| `README.md` | Isolation | `docs/agents/module.md#test-harness` | pending |
| `README.md` | Faking commands | `docs/agents/module.md#test-harness` | pending |
| `README.md` | CI and the Makefile | `docs/agents/module.md#test-harness` | pending |
| `README.md` | Performance and security | `docs/agents/module.md#test-harness` | pending |
| `README.md` | Who builds what | drop (sub-issue ownership) | dropped |
| `README.md` | Test harness alternatives considered | drop (rejected alternatives) | dropped |
| `README.md` | Documentation to be written | drop (writing checklist, carried by the guide rows) | dropped |
| `README.md` | Technical checks (#368) | drop (one-off verification) | dropped |
| `README.md` | Deviations from #364 | drop (history of the draft) | dropped |
| `README.md` | Open questions | drop (none open) | dropped |
| `README.md` | With an issue | drop (empty) | dropped |
| `README.md` | Resolved | drop (answers live in the other sections) | dropped |
| `loader.md` | Current behaviour | drop (pre-module history) | dropped |
| `loader.md` | Scope | drop (scope) | dropped |
| `loader.md` | The two loops | `docs/agents/module.md#loader` | pending |
| `loader.md` | `read_command_map` | `docs/agents/module.md#loader` | pending |
| `loader.md` | `append_command` | `docs/agents/module.md#loader` | pending |
| `loader.md` | `register_core_map` | `docs/agents/module.md#loader` | pending |
| `loader.md` | `register_vendor_map` | `docs/agents/module.md#loader` | pending |
| `loader.md` | The `commands` verb | `docs/agents/module.md#loader` | pending |
| `loader.md` | `commands --status` | `docs/agents/module.md#loader` | pending |
| `loader.md` | Help output | `docs/agents/module.md#loader` | pending |
| `loader.md` | Dispatch and `resolve` | `docs/agents/module.md#loader` | pending |
| `loader.md` | Completion asks the hub | `docs/agents/module.md#loader` | pending |
| `loader.md` | Edge cases | `docs/agents/module.md#loader` | pending |
| `loader.md` | Tests | drop (test list) | dropped |
| `install-guard.md` | Scope | drop (scope) | dropped |
| `install-guard.md` | install/module.sh interface | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Shape | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Public functions | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | The request | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Return or exit | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | The re-hash routine | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | The map reading program | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Installer helper list | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Interface alternatives considered | drop (rejected alternatives) | dropped |
| `install-guard.md` | Inputs | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Guard chain | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Check details | `docs/guides/module.md#when-an-install-is-refused` | covered |
| `install-guard.md` | Check details | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Replacement and the drift guard | `docs/guides/module.md#replacing-and-downgrading` | covered |
| `install-guard.md` | Replacement and the drift guard | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Pruning images on replacement | `docs/guides/module.md#removing-a-modules-images` | covered |
| `install-guard.md` | Pruning images on replacement | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Dry run | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Guards that depend on open questions | drop (settled, see the Signing and Docker images rows) | dropped |
| `install-guard.md` | Lock | `docs/agents/module.md#lock` | pending |
| `install-guard.md` | Recovery step | `docs/guides/module.md#when-an-install-is-refused` | covered |
| `install-guard.md` | Recovery step | `docs/agents/module.md#lock` | pending |
| `install-guard.md` | Write procedure | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Failed write and rollback | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Alternatives to the overall approach | drop (rejected alternatives) | dropped |
| `install-guard.md` | The integrity record | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Interruption guarantee | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Edge cases | `docs/agents/module.md#install-guard-chain` | pending |
| `install-guard.md` | Tests | drop (test list) | dropped |
| `install-guard.md` | Implementation notes (#394) | `docs/agents/module.md#install-guard-chain` | pending |
| `module-install.md` | The `tingle module` command | `docs/agents/module.md#module-surface` | pending |
| `module-install.md` | Usage | `docs/guides/module.md#tingle-module-install` | covered |
| `module-install.md` | Usage | `docs/agents/module.md#module-surface` | pending |
| `module-install.md` | Usage | follow-up #D2 | pending |
| `module-install.md` | Usage | follow-up #D3 | pending |
| `module-install.md` | Behaviour | `docs/guides/module.md#install-a-module-from-a-folder` | covered |
| `module-install.md` | Behaviour | `docs/agents/module.md#install-guard-chain` | pending |
| `module-install.md` | Replacement | `docs/guides/module.md#replacing-and-downgrading` | covered |
| `module-install.md` | Replacement | `docs/agents/module.md#install-guard-chain` | pending |
| `module-install.md` | Messages | `docs/guides/module.md#when-an-install-is-refused` | covered |
| `module-install.md` | Messages | `docs/agents/module.md#install-guard-chain` | pending |
| `module-install.md` | Exit codes | `docs/guides/module.md#when-an-install-is-refused` | covered |
| `module-install.md` | Exit codes | `docs/agents/module.md#module-surface` | pending |
| `module-install.md` | Edge cases | `docs/guides/module.md#replacing-and-downgrading` | covered |
| `module-install.md` | Edge cases | `docs/agents/module.md#install-guard-chain` | pending |
| `module-install.md` | Tests | drop (test list) | dropped |
| `module-list.md` | Usage | `docs/guides/module.md#tingle-module-list` | covered |
| `module-list.md` | Output format | `docs/guides/module.md#tingle-module-list` | covered |
| `module-list.md` | Output format | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | What it reads | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | What it reads | follow-up #D1 | pending |
| `module-list.md` | Empty registry | `docs/guides/module.md#tingle-module-list` | covered |
| `module-list.md` | Installed modules | `docs/guides/module.md#tingle-module-list` | covered |
| `module-list.md` | Metadata | `docs/guides/module.md#tingle-module-list` | covered |
| `module-list.md` | Metadata | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | Findings | `docs/guides/module.md#findings` | covered |
| `module-list.md` | Findings | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | Findings | follow-up #D1 | pending |
| `module-list.md` | Skipped maps | `docs/guides/module.md#findings` | covered |
| `module-list.md` | Skipped maps | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | Unmanaged entries | `docs/guides/module.md#findings` | covered |
| `module-list.md` | Staging leftovers | `docs/guides/module.md#findings` | covered |
| `module-list.md` | Symlinks | `docs/guides/module.md#findings` | covered |
| `module-list.md` | Integrity findings | `docs/guides/module.md#findings` | covered |
| `module-list.md` | Integrity findings | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | Integrity findings | follow-up #D1 | pending |
| `module-list.md` | Exit codes | `docs/guides/module.md#tingle-module-list` | covered |
| `module-list.md` | Completion | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | Edge cases | `docs/guides/module.md#findings` | covered |
| `module-list.md` | Edge cases | `docs/agents/module.md#module-surface` | pending |
| `module-list.md` | Tests | drop (test list) | dropped |
| `module-remove.md` | Usage | `docs/guides/module.md#tingle-module-remove` | covered |
| `module-remove.md` | Usage | follow-up #D3 | pending |
| `module-remove.md` | Implementation | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Which names are accepted | `docs/guides/module.md#tingle-module-remove` | covered |
| `module-remove.md` | Which names are accepted | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Lock and writability | `docs/guides/module.md#when-a-removal-is-refused` | covered |
| `module-remove.md` | Lock and writability | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Drift guard | `docs/guides/module.md#local-changes-and---force` | covered |
| `module-remove.md` | Drift guard | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Removal order | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Staging leftovers | `docs/guides/module.md#tingle-module-remove` | covered |
| `module-remove.md` | Staging leftovers | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Symlinks | `docs/guides/module.md#symlinks` | covered |
| `module-remove.md` | Symlinks | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Pruning images | `docs/guides/module.md#removing-a-modules-images` | covered |
| `module-remove.md` | Pruning images | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Switching a module off | `docs/guides/module.md#switching-a-module-off` | covered |
| `module-remove.md` | Dry run | `docs/guides/module.md#dry-run---check` | covered |
| `module-remove.md` | Dry run | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Messages | `docs/guides/module.md#when-a-removal-is-refused` | covered |
| `module-remove.md` | Messages | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Exit codes | `docs/guides/module.md#tingle-module-remove` | covered |
| `module-remove.md` | Exit codes | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Completion | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Edge cases | `docs/guides/module.md#tingle-module-remove` | covered |
| `module-remove.md` | Edge cases | `docs/agents/module.md#removal` | pending |
| `module-remove.md` | Tests | drop (test list) | dropped |
| `sources.md` | Scope | drop (scope) | dropped |
| `sources.md` | Source files | `docs/guides/module.md#what-a-source-is` | covered |
| `sources.md` | Source files | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Invalid source files | `docs/guides/module.md#editing-source-files-by-hand` | covered |
| `sources.md` | Invalid source files | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Order | `docs/guides/module.md#source-list` | covered |
| `sources.md` | Order | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Index format | `docs/guides/module.md#what-a-source-is` | pending |
| `sources.md` | Index format | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Version grammar | `docs/guides/module.md#what-a-source-is` | pending |
| `sources.md` | Version grammar | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Index versions | `docs/guides/module.md#tingle-module-install` | covered |
| `sources.md` | Index versions | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Default source | `docs/guides/module.md#what-a-source-is` | covered |
| `sources.md` | Default source | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Release mechanism | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Why the tag is pinned | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Removing or disabling it | `docs/guides/module.md#source-remove` | covered |
| `sources.md` | Ambiguous names | `docs/guides/module.md#install-by-name` | covered |
| `sources.md` | Ambiguous names | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Private sources | `docs/guides/module.md#what-a-source-is` | covered |
| `sources.md` | `tingle module source` | `docs/guides/module.md#tingle-module-source` | covered |
| `sources.md` | `source list` | `docs/guides/module.md#source-list` | covered |
| `sources.md` | `source add <name> <url>` | `docs/guides/module.md#source-add` | covered |
| `sources.md` | `source remove <name>` | `docs/guides/module.md#source-remove` | covered |
| `sources.md` | Usage errors | `docs/guides/module.md#tingle-module-source` | covered |
| `sources.md` | Messages | `docs/guides/module.md#tingle-module-source` | covered |
| `sources.md` | Messages | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Completion | `docs/guides/module.md#what-it-does` | pending |
| `sources.md` | Completion | `docs/agents/module.md#module-surface` | pending |
| `sources.md` | Edge cases | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Trust and hardening | `docs/guides/module.md#trust-a-module-runs-as-you` | covered |
| `sources.md` | Trust and hardening | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Backward compatibility | `docs/guides/module.md#notes` | covered |
| `sources.md` | Backward compatibility | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Tests | drop (test list) | dropped |
| `sources.md` | Implementation | `docs/agents/module.md#sources-and-catalog` | pending |
| `sources.md` | Deferred | drop (deferred items) | dropped |
| `catalog.md` | Scope | drop (scope) | dropped |
| `catalog.md` | Requirements on #400 | drop (met by sources) | dropped |
| `catalog.md` | Alternatives | drop (rejected alternatives) | dropped |
| `catalog.md` | Future work | drop (deferred items) | dropped |
| `catalog.md` | Install argument | `docs/guides/module.md#install-by-name` | covered |
| `catalog.md` | Install argument | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Catalog | `docs/guides/module.md#the-catalog` | covered |
| `catalog.md` | Catalog | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Refresh | `docs/guides/module.md#tingle-module-refresh` | covered |
| `catalog.md` | Refresh | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Storage | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Reading the catalog | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Fetch step contract | `docs/guides/module.md#install-by-name` | covered |
| `catalog.md` | Fetch step contract | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Zip root rule | `docs/guides/module.md#install-by-name` | covered |
| `catalog.md` | Zip root rule | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Origin and trust notice | `docs/guides/module.md#trust-a-module-runs-as-you` | covered |
| `catalog.md` | Origin and trust notice | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Timeouts | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Edge cases | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Refresh edge cases | `docs/guides/module.md#when-a-refresh-fails` | covered |
| `catalog.md` | Refresh edge cases | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Install by name edge cases | `docs/guides/module.md#when-an-install-is-refused` | covered |
| `catalog.md` | Install by name edge cases | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Install by name edge cases | follow-up #D1 | pending |
| `catalog.md` | Trust and hardening | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Trust | `docs/guides/module.md#trust-a-module-runs-as-you` | covered |
| `catalog.md` | Trust | `docs/agents/module.md#trust-model` | pending |
| `catalog.md` | Hardening | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Performance | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Layout | `docs/agents/module.md#sources-and-catalog` | pending |
| `catalog.md` | Tests | drop (test list) | dropped |
| `catalog.md` | Strategy | `docs/agents/module.md#test-harness` | pending |
| `catalog.md` | Refresh tests | drop (test list) | dropped |
| `catalog.md` | Install by name tests | drop (test list) | dropped |
| `catalog.md` | Argument tests | drop (test list) | dropped |
| `catalog.md` | Deferred | drop (deferred items and settled questions) | dropped |
| `technical-checks.md` | Shared setup | drop (one-off verification) | dropped |
| `technical-checks.md` | R: reader matrix | drop (conclusion is in Map reading contract) | dropped |
| `technical-checks.md` | Expectations since #388 | drop (conclusion is in Map reading contract) | dropped |
| `technical-checks.md` | S: sort and glob order | drop (conclusion is in Precedence) | dropped |
| `technical-checks.md` | P: process count | drop (one-off measurement) | dropped |
| `technical-checks.md` | B: bash primitives | drop (one-off verification) | dropped |
| `technical-checks.md` | D1: the draft's `"\^@"` escape | drop (draft history) | dropped |
| `technical-checks.md` | D2: `set -u` and empty arrays | drop (conclusion is in the loader sections) | dropped |
| `technical-checks.md` | D3: `[a-z]` under a UTF-8 locale | drop (conclusion is in Naming) | dropped |
| `technical-checks.md` | D5: the stricter reader against today's hub | drop (conclusion is in Map reading contract) | dropped |
| `technical-checks.md` | D20: glob characters in a vendor file name | drop (conclusion is in Precedence) | dropped |
| `technical-checks.md` | L: the loader run (#393) | drop (test run log) | dropped |
| `technical-checks.md` | L1: loader tests on each `jq` | drop (test run log) | dropped |
| `technical-checks.md` | L2: reader rows and feature probes | drop (test run log) | dropped |
| `technical-checks.md` | L3: `index([$c])` on `jq` 1.6 | drop (test run log) | dropped |
| `technical-checks.md` | L4: D3 on macOS with the hub's name checks | drop (test run log) | dropped |
| `technical-checks.md` | L5: `${var//[[:cntrl:]]/?}` | drop (test run log) | dropped |
| `technical-checks.md` | Notes from the run | drop (test run log) | dropped |
| `technical-checks.md` | M: the install guard chain run (#394) | drop (test run log) | dropped |
| `technical-checks.md` | M1: install guard chain tests on each `jq` | drop (test run log) | dropped |

## Code divergences

Document what the code does.

- **D1:** `tingle module list` never reads the catalog, so it has no "Index
  changed for an installed version" finding (`shell/module/report.sh`,
  `shell/module/list.sh`).
- **D2:** `tingle module install` treats an unknown single-dash option (`-x`,
  `-h`) as a module name and exits 1, not 2 (`run_install` in
  `shell/module/main.sh`).
- **D3:** `tingle --help module` omits `--prune-images`
  (`commands/shell.json`).

## Notes for guide rows (`docs/guides/module.md`)

Keep the existing headings. The one new heading is `### Runtime dependencies`
(under `## tingle module install`, before `### Interpreter version`).

- **`README.md` > Trust model, Signing** (`#trust-a-module-runs-as-you`):
  tingle verifies no signatures on modules, the default source included. Docker
  is missing from the trust text: a module can call `docker` if the user can,
  and can then do anything Docker can; on Linux, membership of the `docker`
  group is root-equivalent. Modules from an added source or `--path` may pull
  images from any registry; default-source modules use only `darthjee/*`.
- **`README.md` > Curation** (`#trust-a-module-runs-as-you`): the curation
  promise is normative wording, quoted under "What curation promises" in the
  spec; copy it. Never call default-source modules verified, safe, approved or
  audited. There is no revocation channel: a broken version is fixed by a new
  release, a retired module's installed copies are never removed, disabled or
  flagged, and a retired name is never reused.
- **`README.md` > Runtime dependencies** (new `#runtime-dependencies`): for
  module authors. tingle never runs `pip` or `npm`; bundle pure-Python or pure
  JavaScript libraries in `vendor/<name>/` (`pip install --target lib`, a
  bundled `node_modules/`); no shipped venv (symlinks are refused); tingle sets
  no `PYTHONPATH` or `NODE_PATH`; native dependencies go through Docker; state
  goes in `~/.tingle/<name>/`; check each host tool lazily (`command -v`,
  `shutil.which`) right before using it, with a stderr message naming the tool
  and the module and a non-zero exit; list the tools in the module's own docs.
- **`README.md` > Inter-module calls** (`#core-helpers`): calling other
  commands is tolerated, not supported. Preflight with
  `tingle resolve <cmd> >/dev/null 2>&1` and name the missing command and the
  module; call `tingle` from `PATH`; never run another module's entry point
  directly; never remove or replace a module from a running module command;
  each nested call runs the loader again.
- **`README.md` > Docker images, Core images and trust notices**
  (`#declaring-docker-images`): for module authors. Core images only by an
  explicit release tag or digest, never derived from the installed tingle; a
  published `darthjee/*:<tag>` is never re-pushed or removed, for tags from the
  first release with modules (1.0.0) on; third-party pins are not covered, pin
  them by digest. Docker preflight (`command -v docker`, then `docker info`
  with a timeout); explicit `docker pull` with progress on stderr, then
  `docker run --pull never`; registry login is the user's business. Hardening
  profile: the eight items under "Hardening profile" in the spec (binding for
  default-source modules, recommended for others). Publish `linux/amd64` and
  `linux/arm64`.
- **`README.md` > Module commands across releases**
  (`#what-the-module-folder-holds`): `commands.json` at the root, `module.json`
  with a string `name`, and the zip root rule are the stable module format.
  `min_tingle_version` is honoured from tingle 1.0.0, the first release with
  modules (0.10.0 has no `tingle module`). The guide's examples use
  `"0.10.0"`; consider `"1.0.0"`.
- **`README.md` > Module commands across releases** (`#notes`): an installed
  module keeps working after `tingle update`, unless the new release adds a
  built-in command or hub verb with one of its command names; then the whole
  module is skipped with a warning.
- **`README.md` > Updater interaction** (`#notes`): `tingle update` neither
  hashes nor prunes `vendor/` or `commands/vendor/` (mostly there already);
  `tingle uninstall` removes no module (missing).
- **`README.md` > Usage errors and help** (`#what-it-does`): `tingle module`
  with no subcommand, or an unknown one, prints usage on stderr and exits 2;
  usage errors exit 2 and refusals exit 1.
- **`README.md` > Completion, `sources.md` > Completion** (`#what-it-does`):
  one short paragraph: TAB completes subcommands, flags, installed module names
  (`remove`, `check`, `show`), `source` verbs and source names, and paths after
  `--path`. See `shell/module/completion.sh` for the exact list.
- **`sources.md` > Index format, Version grammar** (`#what-a-source-is`): a
  person publishing a source needs the index format:
  `{ "format": 1, "modules": [ {name, version, url, sha256} ] }`; unknown
  fields ignored; `version` is SemVer 2.0.0 (no `latest`); `url` is HTTPS and
  must point at immutable content; one entry per name; 1 MiB at most; one bad
  entry rejects the whole index. Take the exact rules from
  `sources_validate_index` in `install/sources.sh`.

## Notes for agent rows (`docs/agents/`)

Facts where the code differs from, or goes beyond, the specs:

- **`#loader`, `#command-maps`:** `tingle --version` exists (#428). The spec
  (Version visibility, Deviations row 15, Hub verbs) says it does not. See
  `architecture.md#command-registries`, which is correct.
- **`#module-surface`:** `check` and `show` accept `-h`; the other subcommands
  accept only `--help`. `list --help`, `refresh --help` and `source --help`
  print usage lines only. `install` with neither `--path` nor a name says
  `missing <name>` (`missing <dir>` is only for `--path` with no value). A URL
  and `<name>@<version>` are usage errors (2).
- **`#install-guard-chain`:** `install/module.sh` also has the request globals
  `MODULE_EXPECTED_NAME` (install by name refuses a module whose `module.json`
  name differs from the catalog entry), `MODULE_PRUNE_IMAGES` and
  `MODULE_CLEANUP_PATHS`, and the functions `module_plan_prune` and
  `module_prune_images`.
- **`#sources-and-catalog`:** the zip entry check also refuses a backslash;
  index validation can also report `cannot be read`; `source add` and
  `source remove` can refuse with `cannot write ...` or `cannot delete ...`.
- **`#removal`:** the Docker helpers are in `install/docker.sh`, shared with
  `tingle update --prune-images`.
- **`#module-surface` (`list`):** `list` never reads `sources/cache/` (D1). The
  readers and findings are in `shell/module/report.sh`, shared with `show`.
- **`#test-harness`:** ShellCheck now exists (`make lint-shell`); the spec says
  it is out of scope (#420). Check `docker-compose.yml`,
  `python/tests/shell/conftest.py` and `support/root.py` for current mounts,
  user and copied folders.
- **`#trust-model`, `architecture.md#module-trust-model`:** `architecture.md`
  says the default source and `source add` are not implemented, and that only
  the `path` origin exists. All three are stale.

Other stale statements in `architecture.md`, to fix with the link moves:

- `shell/` section: `refresh` exists (not an unknown subcommand); install by
  name exists; `install` takes `--prune-images`; the executor call is
  `install <check> <replace> <force> <prune> path <dir>` or
  `... name <source> <name>`; `list.sh`, `refresh` and `remove` are not
  described.
- Write lock section: `remove` exists (not "later").

## Links to move when the folder is removed

| From | Spec link | New target |
| --- | --- | --- |
| `architecture.md` | `README.md#tingle-module-check`, `README.md#tingle-module-show` | `module.md#module-surface` |
| `architecture.md` | `README.md#test-harness` | `module.md#test-harness` |
| `architecture.md` | `README.md`, `loader.md` | `module.md#command-maps`, `module.md#loader` |
| `architecture.md` | `module-install.md#messages` (unknown version) | `module.md#install-guard-chain` |
| `architecture.md` | `sources.md#implementation` | `module.md#sources-and-catalog` |
| `architecture.md` | `install-guard.md#lock` | `module.md#lock` |
| `architecture.md` | `README.md#trust-model` | `module.md#trust-model` |
| `folder-structure.md` | `sources.md` | `module.md#sources-and-catalog` |
| `tingle-release-zip.md` | `README.md#release-guard` | `module.md#layout` |
| `tingle-release-zip.md` | `sources.md#release-mechanism` | `module.md#sources-and-catalog` |
| `tingle-linux-image.md` | `README.md#core-images` | `module.md#runtime-dependencies` |
| `.claude/agents/shell.md` (architect) | `README.md#test-harness`, `sources.md` | `module.md#test-harness`, `module.md#sources-and-catalog` |
| `specs.md` | the `module` row under Current specs | remove the row |

Code comments also name `docs/agents/specs/module/` paths, so the final
`grep -r "specs/module"` cannot be clean without comment-only edits that no
step of the plan covers yet: `bin/tingle`, `install/module.sh`,
`install/sources.sh`, `scripts/release_cli.sh`, and
`shell/module/{check,completion,list,main,report,show}.sh`.
