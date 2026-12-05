# Issue: Reduce test files: kube

## Description
Slice of #435 covering the `kube` test suite. Add `python/tests/kube/support.py` for plain helpers and patching fixtures in the existing `python/tests/kube/conftest.py`, then split the two oversized executor test modules and drop duplicated helpers from their siblings. Independent of the `code_check` slices (#436–#439).

## Problem
- `tests/kube/test_executor_list_pods.py` (657 lines) and `tests/kube/test_executor_shell.py` (396 lines) exceed the ~300-line budget.
- Nearly every test stacks 3–6 `@patch("kube.executor.…")` decorators on the same targets. list_pods: `detect_active_scope`, `list_pods`, `check_aws_credentials`, sometimes `detect_credential_source`. shell: the same three plus `get_pod`, `exec_shell`, sometimes `detect_credential_source` or `prompt_pod_choice`.
- An identical `_config(contexts=None, aws_profile="default", namespaces=None, pods=None, **extra)` is copy-pasted in `test_executor_list_pods.py`, `test_executor_shell.py`, `test_executor_list_namespace.py` and `test_executor_switch.py`; `_pod(name, timestamp)` in `test_executor_list_pods.py`, `test_executor_shell.py` and `test_matching.py`; `_mixed_items`/`_mixed_config` live only in `test_executor_list_pods.py`. (`test_completion.py` has a different `_config` signature and is out of scope.)
- `test_executor_shell.py` has no comment banners, so its split axis is defined here.

## Expected Behavior
- Every kube test module is at most ~300 lines.
- The sorted list of collected test names is identical before and after (no renames, no deletions, no weakened assertions).
- Per-file line coverage of every production module in `kube` is unchanged; `--cov-fail-under=75` still passes.
- `ruff check python/` is clean (line-length 100, py311).
- No successor of `test_executor_list_pods.py` / `test_executor_shell.py` stacks identical `@patch` decorators.
- Tests that do not patch `detect_credential_source` today keep exercising the real detection (which returns `"profile"` under the autouse env-clearing fixture).
- `grep -rn "def _config\|def _pod\|def _mixed" python/tests/kube` only matches `test_completion.py`.

## Solution
### `tests/kube/support.py` (plain helpers, imported explicitly)
- `make_config(contexts=None, aws_profile="default", namespaces=None, pods=None, **extra)`
- `pod(name, timestamp)`
- `mixed_items()`
- `_mixed_config()` is inlined as a `make_config(namespaces=..., pods=..., pod_id_pattern=...)` call (or a module-level constant in the successor that uses it).

### `tests/kube/conftest.py` (fixtures, monkeypatch-based, return a `SimpleNamespace` of named mocks)
- `pods_patches`: patches the core trio `detect_active_scope`, `list_pods`, `check_aws_credentials`.
- `shell_patches`: builds on `pods_patches` and adds `get_pod` and `exec_shell`.
- The occasional `detect_credential_source` and `prompt_pod_choice` are **not** in the fixtures; the few tests that need them patch them locally (`monkeypatch.setattr`), so every other test keeps the real credential detection.

### Splits
- `test_executor_list_pods.py` →
  - `test_executor_list_pods_scope.py`: AWS precheck, env/partial/profile credential modes, namespace alias notice, missing namespace.
  - `test_executor_list_pods_grouping.py`: per-alias grouping, per-alias `namespace` filter, aliases without `namespace`, discarded candidates, overlapping matches.
  - `test_executor_list_pods_output.py`: `--json`, `--all` (text and json), empty namespace, kubectl failure.
- `test_executor_shell.py` →
  - `test_executor_shell_resolution.py`: AWS precheck, single/zero/multiple matches, alias namespace conflict, pass-through pod alias, non-running pod, `get_pod` error (8 tests).
  - `test_executor_shell_credentials.py`: env/partial/profile modes and their failure messages (5 tests).

### Siblings (not split)
- `test_executor_list_namespace.py` and `test_executor_switch.py` switch to `make_config`; `test_matching.py` switches to `pod`. Their own decorators stay (different targets).
- `test_executor_dispatch.py` is untouched.

### Process
- Pure refactor, no behavioural change. Commits: support/conftest, list_pods split, shell split, sibling dedupe.
- Verify with a before/after `pytest --collect-only -q | sort` diff and a per-file coverage comparison.

## Benefits
- Kube test modules fit the reading budget.
- Injected mocks are visible in each test signature instead of decorator noise.
- One source of truth for kube config/pod test builders.
