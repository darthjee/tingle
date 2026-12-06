# Registration and map-reading tests
Cover loader.md "Tests": the **Registration** list and the **Map reading edge cases** list. This includes:
- core-only order unchanged, vendor after core, collisions (core/vendor, vendor/vendor, core/core), invalid/empty/non-object maps, invalid file names, unsafe paths, reserved names, fatal core cases, no core map, warnings on every invocation with nothing on stdout;
- one `jq` per map (shim);
- every core name passes `command_name_is_valid` (via `call_fn` on `bin/tingle`'s functions, or by extracting them), and no core map defines `help`/`resolve`/`commands`;
- the bash 3.2 cases (they run in the bash 3.2 lane);
- control characters, NUL, wrong types, unknown keys, sort under `en_US.UTF-8`, newline and glob characters in file names with a planted map in the working directory;
- the three released core maps produce the same output as the previous reader (compare against the old program's output for each map).

## Files to Change
- `python/tests/shell/test_loader_registration.py` — registration tests.
- `python/tests/shell/test_loader_map_reading.py` — map-reading edge cases.
