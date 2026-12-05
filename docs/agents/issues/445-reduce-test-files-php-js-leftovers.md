# Issue: Reduce test files: php/js leftovers

## Description

This is the last slice of epic #435 ("Reduce test file"). It cleans up what the earlier slices left behind: `php_complexity` (#436), `js_complexity` (#437) and `file_size`/`docker_check` (#439). The leftovers were found while #438 was being enhanced, and they were checked again on `main` at 484e64b, after every other #435 slice had merged.

## Problem

Two of #435's goals are still not met on `main`:

| File | Lines | Issue |
| --- | --- | --- |
| `python/tests/code_check/js_complexity/test_selection.py` | 382 | Defines its own autouse `fake_git` (line 24), which duplicates the shared fixture in `tests/code_check/conftest.py`. It is also the largest test module left above the ~300-line budget. |
| `python/tests/code_check/docker_check/test_selection.py` | — | Defines its own autouse `fake_git` (line 22), a stub that always returns `None`. It was missed by #439. |
| `python/tests/code_check/php_complexity/test_executor_selection.py` | 316 | Above the ~300-line budget. |

Because of the two local `fake_git` copies, #435's acceptance check 3 still fails:

```
grep -rn "class FakeDocker\|def _run\b\|def _run_status\|def _cli\|def fixture_dir\|def fake_git\|def no_docker\|def selection_spy" python/tests
```

It should return only `support.py` and `conftest.py`.

`php_complexity/test_executor_end_to_end.py` is 305 lines, which counts as within "~300". It is not changed.

## Expected Behavior

- No test module under `python/tests` defines its own `fake_git`. #435 check 3 returns only `support.py` and `conftest.py`.
- `js_complexity/test_selection.py`, the new module split from it, and `php_complexity/test_executor_selection.py` are each about 300 lines or fewer.
- The collected tests are the same: the sorted, path-stripped list of collected test names is identical before and after the change.
- Per-file coverage of production modules is unchanged, and `ruff` passes.

## Solution

1. **js `fake_git`**: In `js_complexity/test_selection.py`, delete the local autouse `fake_git` and add `pytestmark = pytest.mark.usefixtures("fake_git")`. #436 fixed php the same way. Tests that read the stub's state (`calls` / `result`) keep `fake_git` as a parameter. If the shared stub records state under different names, adjust those reads.
2. **docker_check `fake_git`**: In `docker_check/test_selection.py`, make the same change: delete the local fixture and add `pytestmark = pytest.mark.usefixtures("fake_git")`. The shared stub returns `None` by default, as the local one does today.
3. **Split js `test_selection.py`**: Split the file along its existing comment banners into a sibling module named `test_selection_<axis>.py`. For example, move the file-kind banners (`single-file components`, `declaration files` and `minified bundles`, about lines 74–234) into `test_selection_file_kinds.py`. The new module uses the same `pytestmark` and copies only the helpers it needs, such as `_touch`. Test names stay the same.
4. **Split php `test_executor_selection.py`** (316 lines): Move one or more trailing banners (`single-file <path>` and/or `symlinks`) into a sibling module, either a new `test_executor_selection_<axis>.py` or the existing `test_executor_selection_gitignore.py` (131 lines) if they fit there. Keep the `no_git_env` `pytestmark`. Test names stay the same.
5. Leave `php_complexity/test_executor_end_to_end.py` (305 lines) as it is.

### Out of scope

Production code, `support/`, and any change to what an assertion checks. The slices already merged (#436–#440) are not touched beyond the `docker_check/test_selection.py` fixture above.

### Acceptance

Same as #435: the sorted, path-stripped list of collected test names is identical before and after; per-file production coverage is unchanged; `ruff` passes; #435 check 3 is clean across `python/tests`.

## Benefits

- Closes epic #435: every duplicated `fake_git` is gone and #435 check 3 passes on `main`.
- The largest remaining test modules are back under the line budget, so each can be read in one sitting.
