# Plan: module: open question — map reading edge cases

Issue: [388-module-open-question-map-reading-edge-cases.md](../../issues/388-module-open-question-map-reading-edge-cases.md)

## Overview
Record the answers of #388 as normative text in `docs/agents/specs/module/`:
a stricter map program, `LC_ALL=C` sorting with ASCII-only name checks, a
builtin raw NUL check in `read_command_map`, and module-name filtering before
the vendor sort. Specs only; the code lands through #393 and #394.

See [product-owner.md](product-owner.md) for the full plan.
