# Add .claude/scripts/check_shell.sh
arcanum's `auto-fix-issue` runs `.claude/scripts/check_<agent>.sh` after a specialist's changes. Add the `shell` check as a thin wrapper around the make target, runnable from any directory:

```bash
#!/usr/bin/env bash
#
# check_shell.sh - The `shell` agent's check: ShellCheck on every tracked shell file.
#
# Usage: .claude/scripts/check_shell.sh
# Dependencies: make, git, docker.
set -euo pipefail

cd "$(dirname "$0")/../.."
exec make lint-shell
```

Make it executable (`chmod +x`) and commit it with mode 100755. It is a tracked `.sh` file, so `make lint-shell` lints it too.

## Files to Change
- `.claude/scripts/check_shell.sh`: new, executable; runs `make lint-shell` from the repository root
