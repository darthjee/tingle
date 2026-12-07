# Recovery reports what it cleaned

`remove` must tell "neither half, but the recovery step deleted leftovers"
(`Removed leftovers of <name>`, exit 0) apart from "nothing to clean" (not
installed, exit 1). Under `--check` it must print `Would remove leftovers of
<name>`. `module_recover` reports neither today.

Add an internal state global `MODULE_RECOVERED_LEFTOVERS` (declare it empty
with the other internal state and reset it at the top of `module_recover`).
Set it to `1` when `module_recover` deletes, or under `--dry-run` would delete,
any of:

- `vendor/.<name>.tingle-new/`, `vendor/.<name>.tingle-trash/` or
  `commands/vendor/.<name>.json.tingle-new` (present, of the right type);
- a `vendor/.<name>.tingle-old/` deleted because `vendor/<name>/` exists.

A lone `.tingle-old` that is **rolled back** does not count as a leftover. It
becomes an orphan folder (or the folder of a full module), and `remove` then
removes it with that case's success line (spec: "the `.tingle-old` case prints
the orphan folder line").

Behaviour for `install` is unchanged: it ignores the new global. Document the
global in the header next to `MODULE_SIM_RECOVER`.

## Files to Change
- `install/module.sh`: the `MODULE_RECOVERED_LEFTOVERS` declaration, its reset
  and setting in `module_recover` (real and `--dry-run` paths), and the header
  comment.
