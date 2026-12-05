# Plan: Reduce test files: php/js leftovers

Issue: [445-reduce-test-files-php-js-leftovers.md](../../issues/445-reduce-test-files-php-js-leftovers.md)

## Overview
Finish epic #435 by removing the last two local `fake_git` fixtures (`js_complexity` and `docker_check` selection tests) and by splitting the two selection test modules still above the ~300-line budget. This is a test-only refactor, owned by the `python` agent.

See [python.md](python.md) for the full plan.
