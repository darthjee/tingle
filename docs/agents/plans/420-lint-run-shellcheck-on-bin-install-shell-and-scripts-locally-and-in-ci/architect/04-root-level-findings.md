# Handle the findings in install/module.sh and completions/bash/
Add scoped suppressions in the shared format (`# shellcheck disable=SCxxxx  # <reason>` on the line above). Don't change any behaviour.

- `install/module.sh:226` (`JQ_MAP_PROGRAM='…`) and `install/module.sh:510` (`MODULE_JSON_PROGRAM='…`): `SC2016`, because these are jq programs and `$name` is jq syntax that must not expand.
- `install/module.sh:771`: `SC2034` on the `read … long_help` loop, because the read consumes the fourth NUL-terminated field to keep the stream in step even though the value is unused. Put the directive above the `while` statement (the directive covers the whole compound command).
- `completions/bash/commands.sh:21,49` and `completions/bash/tingle.sh:27`: `SC2207` on `COMPREPLY=($(compgen …))`. This is the idiomatic completion form, `compgen` emits one word per line, and bash 3.2 has no `mapfile`.

Line numbers are from `origin/main` at bc952fb. Re-run ShellCheck to locate them if they have moved.

## Files to Change
- `install/module.sh`: three scoped directives (2× SC2016, 1× SC2034)
- `completions/bash/commands.sh`: two scoped SC2207 directives
- `completions/bash/tingle.sh`: one scoped SC2207 directive
