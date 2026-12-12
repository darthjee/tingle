# Add .shellcheckrc and the make lint-shell target
Create the root `.shellcheckrc` with the project-wide settings, so the existing `# shellcheck source=` directives are followed without `-x`:

```
# ShellCheck settings for every shell file in the repository (see `make lint-shell`).
external-sources=true
source-path=SCRIPTDIR
```

Add a `lint-shell` target to the `Makefile` and to its `.PHONY` list. Use `git ls-files` rather than a `**` glob, which bash 3.2 can't expand:

```make
# ShellCheck, pinned so local runs and CI agree. Lints every tracked shell file.
SHELLCHECK_IMAGE := koalaman/shellcheck:v0.11.0
SHELL_FILES = $(shell git ls-files '*.sh' '*.bash') bin/tingle

lint-shell:
	docker run --rm -v "$(CURDIR):/mnt" -w /mnt $(SHELLCHECK_IMAGE) $(SHELL_FILES)
```

Keep `SHELL_FILES` lazily expanded (`=`), so `git` only runs when the target is used.

## Files to Change
- `.shellcheckrc`: new, the project-wide ShellCheck settings
- `Makefile`: add `SHELLCHECK_IMAGE`, `SHELL_FILES` and the `lint-shell` target, and add `lint-shell` to `.PHONY`
