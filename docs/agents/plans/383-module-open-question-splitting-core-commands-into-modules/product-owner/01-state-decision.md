# State the decision in Overview and staging and in Layout
In `README.md` `## Overview and staging`, replace the paragraph "Tingle keeps shipping every current command in the release. Splitting the existing commands into installable modules is a later step and is not part of these specs." and the #383 `> **Open question:**` marker below it with a normative `### Core split` subsection (or an equivalent block in that section) linking [#383](https://github.com/darthjee/tingle/issues/383) that states:

- the boundary table: `install`, `uninstall`, `update` and `module` are core forever; `linux`, `code_check` and `kube` move to modules later; the hub verbs (`help`, `resolve`, `commands`) live in `bin/tingle` and stay core;
- the core set after the split: the lifecycle commands plus the hub verbs, which tingle needs to install, update and repair itself and its modules, so they never depend on the module system;
- the one-way freeze: once the split is done, no core command ever becomes a module; the core set may still grow;
- the timing: the move is not part of these specs or of #364; until it happens, `linux`, `code_check` and `kube` keep shipping in the release as core commands;
- delivery: each move is its own future epic with its own planning and specs;
- names: a moved command keeps its name, never renamed;
- the **Obligations for each move epic** list (names, trust chain, security fixes, Docker, shared code, migration) and the performance note, worded as in the issue's Solution;
- a short **Alternatives considered** list (never split; deferred with no boundary; split now as part of the groundwork), each with its reason.

In `## Layout`, keep "A core command is never shipped under `vendor/`." Replace "Shipping one would require `vendor/` in `INCLUDES`, and the reasoning above would have to be revisited." with text saying that a moved command becomes a module served from the default source, never shipped under `vendor/` in the zip, so `vendor/` stays out of `INCLUDES` (link the core split subsection). Remove the #383 `> **Open question:**` marker there; keep the #392 marker.

## Files to Change
- `docs/agents/specs/module/README.md` — `## Overview and staging` and `## Layout`.
