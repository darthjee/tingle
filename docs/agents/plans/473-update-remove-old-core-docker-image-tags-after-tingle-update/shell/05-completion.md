# Bash completion for tingle update
Add `shell/update/completion.sh`, modelled on `shell/module/completion.sh` (doc l.13-20, "offered once" logic l.84-99/139-146): `complete` verb offers `--check`, `--force` and `--prune-images`, each only when not already on the line. `completions/bash/commands.sh` (l.26-40) picks it up automatically.

## Files to Change
- `shell/update/completion.sh` — new completion for `tingle update`
