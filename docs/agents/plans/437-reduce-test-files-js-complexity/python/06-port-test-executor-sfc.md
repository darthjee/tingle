# Port test_executor_sfc.py

Keep the module whole (94 lines) and replace all of its local scaffolding:

- Replace the autouse `fake_git` with `pytestmark = pytest.mark.usefixtures("fake_git")`. The shared stub returns `None`, which selects the same files as today's `GitIgnored(set(), [])`. Confirm the assertions still pass; if not, set `fake_git["result"] = GitIgnored(set(), [])`.
- Replace the local `FakeDocker`/`docker` with the shared `docker`: `docker.configure(stdout=json.dumps(SFC))`. The stdin assertion becomes `docker.get().run_call()[1]["input"].decode().splitlines() == SFC_LINES`.
- Replace the local `fixture_dir` with a module fixture `sfc_dir`: `make_fixture_dir(tmp_path / "fixture", (*SFC_LINES, "src/style.css"), "<template><p/></template>\n")`. The report assertions reference `fixture/src/...`, so the root folder must still be named `fixture`.
- Replace `_run(*args)` with `run([*args, "--image", "img"])`.

## Files to Change
- `python/tests/code_check/js_complexity/test_executor_sfc.py` — scaffolding removed, uses the shared helpers
