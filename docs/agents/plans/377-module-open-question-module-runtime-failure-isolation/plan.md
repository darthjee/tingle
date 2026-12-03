# Plan: module: open question — module runtime failure isolation

Issue: [377-module-open-question-module-runtime-failure-isolation.md](../../issues/377-module-open-question-module-runtime-failure-isolation.md)

## Overview
Records the answer to the failure-isolation open question in the module specs:
no quarantine, rejected rather than deferred. The hub `exec`s dispatched
commands and never observes their outcome. Specs only, with no code and no
implementation issue.

See [product-owner.md](product-owner.md) for the full plan.
