# Makefile targets
- Add `ARGS ?=`, `HOST_UID := $(shell id -u)` and `HOST_GID := $(shell id -g)`, and `export HOST_UID HOST_GID`.
- `tests-main`: `docker compose run --rm --build tingle_tests pytest $(ARGS)`.
- `tests-bash32`: `docker compose run --rm --build tingle_shell_tests_bash32 pytest tests/shell --no-cov $(ARGS)`.
- `tests`: depends on `tests-main`, then `tests-bash32`, in that order (list them as prerequisites in order; no parallel make).
- Add the new targets to `.PHONY`. Leave `rubycritic-image`, `js-complexity-image` and `php-complexity-image` unchanged.
- `--build` rebuilds the image on every run, as the spec requires. Docker's layer cache keeps it cheap locally.

## Files to Change
- `Makefile` — `tests`, `tests-main`, `tests-bash32`, `ARGS`, `HOST_UID`/`HOST_GID`, Compose v2.
