#!/usr/bin/env bash
#
# check_shell.sh - The `shell` agent's check: ShellCheck on every tracked shell file.
#
# Usage: .claude/scripts/check_shell.sh
# Dependencies: make, git, docker.
set -euo pipefail

cd "$(dirname "$0")/../.."
exec make lint-shell
