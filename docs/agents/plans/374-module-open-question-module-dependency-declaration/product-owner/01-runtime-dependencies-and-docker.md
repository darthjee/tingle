# Runtime dependencies and Docker images
Make the answer normative in `README.md`.

1. In `## Runtime dependencies`, add bullets after the existing ones:
   - tingle neither resolves nor checks a module's runtime dependencies (host interpreters, host CLI tools such as `git`, `kubectl` or `docker`, Docker images). It does neither at install, `list`, load or run time ([#374](https://github.com/darthjee/tingle/issues/374)).
   - A module does not declare its runtime dependencies. An optional, informational declaration in `module.json` is **deferred** ([#374](https://github.com/darthjee/tingle/issues/374)); it could be added later without breaking any module. The module's own guide documents what it needs.
   - The module's entry point owns its preflight. It checks each host tool right before the code path that needs it (`command -v` in shell, `shutil.which` in Python), so that a tool used by one subcommand does not break the others. When a tool is missing, it prints a message to stderr that names the tool and the module, and exits non-zero. No exit code is reserved for this.
   - No dependency between modules is declared or resolved: `install`, `remove` and replacement never install or protect another module. Run-time calls through `tingle <cmd>` are [#379](https://github.com/darthjee/tingle/issues/379)'s question.

   Then delete the `> **Open question:** Does a module declare its runtime dependencies …` (#374) marker. Keep the #403 marker.
2. In `### Docker images` → `#### What tingle does`, rewrite the bullet "Whether a module may declare its images, and whether tingle reads that declaration, is decided with #374 … and #391 …". New text: a module does not declare its images in the first version, and an informational declaration is deferred with the rest of [#374](https://github.com/darthjee/tingle/issues/374). Keep the sentence that `module.json` is required only with a string `name` (#385) and that a module is never refused for lacking a declaration.
3. In the documentation plan table (the `docs/guides/module.md` row, near the end of the file), extend the module-author guidance. Next to the Docker preflight, add a host-tool preflight: lazy `command -v` / `shutil.which` checks with a clear stderr message, and the note that the module's guide lists the tools it needs.
4. In `## Security` (the paragraph near the `#374`/`#391` links around the trust notices), adjust the wording where it says a declaration is decided with #374, so that it reads as deferred.

## Files to Change
- `docs/agents/specs/module/README.md` — `## Runtime dependencies`, `#### What tingle does` (Docker images), the `docs/guides/module.md` documentation row, and any other `#374` mention outside the Open questions and Alternatives sections.
