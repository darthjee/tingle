# bash 3.2 lane image and compose service
Add the Alpine, bash 3.2.57 and busybox lane.

- New `python/Dockerfile.bash32`, build context the repo root, like `python/Dockerfile`:
  - `FROM bash:3.2@sha256:<digest>`. The comment above it gives the tag, the date the digest was taken and the refresh command (`docker buildx imagetools inspect bash:3.2`).
  - `apk add --no-cache python3 py3-pip jq openssl curl zip unzip`. Tools stay busybox on purpose: no `coreutils`, `findutils`, `grep` or `sed` packages.
  - `python3 -m venv /opt/venv`, then `/opt/venv/bin/pip install --no-cache-dir -r requirements-dev.txt`, with `ENV PATH=/opt/venv/bin:$PATH`. Use a virtualenv because of PEP 668; no `--break-system-packages`.
  - A non-root user (`adduser -D -u 1000 tingle`), `WORKDIR /app`, `USER tingle`.
  - Check that `/usr/local/bin/bash --version` reports 3.2.57 and that `/usr/local/bin` comes before `/bin` on the system path in the main plan's contract.
- `docker-compose.yml`: new service `tingle_shell_tests_bash32` built from `python/Dockerfile.bash32`, with mounts `./python:/app` and `.:/repo:ro`, plus the same `TINGLE_REPO_ROOT`, `HOME` and `user:` as `tingle_tests`. It does not need the `/examples` and `/scripts` mounts, because it only runs `tests/shell`.

## Files to Change
- `python/Dockerfile.bash32` — new image.
- `docker-compose.yml` — new `tingle_shell_tests_bash32` service.
