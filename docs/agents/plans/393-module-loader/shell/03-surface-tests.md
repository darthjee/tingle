# Help, verbs, dispatch, completion and integrity tests
Cover loader.md "Tests": **Help, verbs, dispatch and `resolve`**, **Completion** and **Integrity record**:
- `--help` unchanged byte-for-byte with no vendor map; `Modules:` layout with one, and in the "command not found" error; `long_help` newlines/tabs kept;
- `commands` output and absence from `--help`; every `commands --status` fixture from the spec, including one `skipped` record per reason of the warning table;
- `resolve` on a vendor command; `run` prepended, arguments unchanged; exit status passed through and no file created under the root; missing `path` exits non-zero with the path on stderr (status not pinned);
- completion: source `completions/bash/tingle.sh` in bash, set `COMP_WORDS`/`COMP_CWORD`, call the function, read `COMPREPLY`. Cover core only, vendor names completed, skipped map not completed, no warning on the terminal;
- deleting or corrupting `vendor/<name>/.tingle-integrity.json` changes nothing.

## Files to Change
- `python/tests/shell/test_loader_surface.py` — help, verbs, dispatch, `resolve`.
- `python/tests/shell/test_completion.py` — level-one completion.
