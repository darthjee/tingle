.PHONY: tests tests-main tests-bash32 lint-shell rubycritic-image js-complexity-image php-complexity-image

# Extra pytest arguments, e.g. `make tests-main ARGS="-k smoke"`.
ARGS ?=

# Run the containers as the host user, so files written under ./python are not root-owned.
HOST_UID := $(shell id -u)
HOST_GID := $(shell id -g)
export HOST_UID HOST_GID

# Both lanes, in order (no parallel make).
tests: tests-main tests-bash32

# Main lane: Debian, bash 5, the whole suite with coverage.
tests-main:
	docker compose run --rm --build tingle_tests pytest $(ARGS)

# bash 3.2 lane: Alpine, bash 3.2.57, busybox; only the shell tests.
tests-bash32:
	docker compose run --rm --build tingle_shell_tests_bash32 pytest tests/shell --no-cov $(ARGS)

# ShellCheck, pinned so local runs and CI agree. Lints every tracked shell file.
SHELLCHECK_IMAGE := koalaman/shellcheck:v0.11.0
SHELL_FILES = $(shell git ls-files '*.sh' '*.bash') bin/tingle

lint-shell:
	docker run --rm -v "$(CURDIR):/mnt" -w /mnt $(SHELLCHECK_IMAGE) $(SHELL_FILES)

rubycritic-image:
	docker build -t tingle_rubycritic:dev docker/rubycritic

js-complexity-image:
	docker build -t tingle_js_complexity:dev docker/js_complexity

php-complexity-image:
	docker build -t tingle_php_complexity:dev docker/php_complexity
