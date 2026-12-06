# Install git in the shell test images
The release guard tests need a real `git` to build a temporary repository with force-tracked files.

- `python/Dockerfile`: add `git` to the `apt-get install --no-install-recommends` list. Update the comment above it: `git` is installed for the release tests, but the harness still guards it by default, and `wget` and the Docker CLI are still not installed.
- `python/Dockerfile.bash32`: add `git` to `apk add --no-cache`. It is a separate package, not busybox, so the "tools stay busybox" comment still holds for coreutils, findutils, grep and sed. Mention `git` as the exception if the comment would otherwise read as contradictory.
- `python/tests/shell/conftest.py`: add `"git"` to `REQUIRED_TOOLS`, so a missing `git` fails the run instead of skipping the tests.
- Leave `GUARDED_COMMANDS` in `python/tests/shell/support/fakes.py` unchanged. `git` stays guarded by default.

## Files to Change
- `python/Dockerfile`: install `git` and update the comment.
- `python/Dockerfile.bash32`: install `git`.
- `python/tests/shell/conftest.py`: add `git` to `REQUIRED_TOOLS`.
