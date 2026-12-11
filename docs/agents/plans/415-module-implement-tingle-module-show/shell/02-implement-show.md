# Implement show.sh

Create the read-only `shell/module/show.sh <raw arg>`. Its header comment documents usage, inputs, what it reads, output and exit status, in the style of `check.sh`.

1. Parse `<arg>`: `a/b/c` is invalid; `<source>/<name>` splits on the first `/`. Validate both parts with `module_name_is_valid`, otherwise `tingle module show: invalid module name '<arg>'` (sanitized), exit 1, before any path is built.
2. Source `install/module.sh`, `install/sources.sh` and `report.sh`. Set `LC_ALL=C`.
3. **Installed?** `commands/vendor/<name>.json` or `vendor/<name>/` present (`present`, symlinks count as present).
4. **Catalog:** `catalog_read "$TINGLE_ROOT"`, then `sources_resolve` over `CATALOG_SPECS`. For the "every source" case (path/unknown origin), call `sources_resolve "<src>/<name>"` per spec, so that several matches do not hit the ambiguity status. Never `catalog_lookup`, `catalog_refresh` or `curl`.
5. **Not installed:**
   - no catalog, or no entry → the not-found refusal, exit 1;
   - status 3 (ambiguous) → the ambiguity refusal with the candidate lines, exit 1;
   - one entry → `<name>`, `  installed: no`, the catalog block, exit 0.
6. **Installed:** `read_status` once, `read_record vendor/<name>`, then print in the contract order:
   - `origin`, `version` (`-` for null/missing/corrupt/link), `declared version`, `zip sha256` (`-` when empty);
   - `commands` from `cmd_mods`/`cmd_names`, `, ` joined, sorted (`-` when none);
   - `description`, `min tingle version` (only when matching `^[0-9]+\.[0-9]+\.[0-9]+$`), and `images`, one per line, 4-space indent;
   - the findings from `module_block_findings <name>`, printed with `print_finding`;
   - the catalog part per the issue's table: origin is source `S` (or `<source>/` narrowed) → that one entry; origin `path`/`unknown` → each source's entry labelled `not the installed origin`; `<source>/<name>` different from the origin → labelled as well; no catalog → the no-catalog line; nothing found → `catalog: not in the local catalog`.
   - Exit 0.
7. Sanitize every printed untrusted value with `module_sanitize`. Read nothing through a symlink (`read_record` already returns `link`; `check_module_json` already refuses symlinked files).

## Files to Change
- `shell/module/show.sh` — new.
