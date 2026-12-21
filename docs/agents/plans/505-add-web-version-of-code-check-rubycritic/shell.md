# Shell Plan: Add web version of code_check rubycritic

Main plan: [plan.md](plan.md)

## Shared contracts

Implement the **Container invocation** and **JSON key** contracts of [plan.md](plan.md#shared-contracts): with `--html`, write the HTML report into `/report` and add the boolean `html_report` to the stdout object. Without `--html`, nothing changes.

## Implementation Steps

### Step 1 — Add `--html` to the image entrypoint

In `docker/rubycritic/entrypoint.rb`:

- Read the mode from `ARGV.include?("--html")`. Other arguments stay ignored.
- In HTML mode run RubyCritic once with `--format json --format html`. All other options, including `--no-browser`, `-p /tmp/out`, `--coverage-path` and the `RUBYOPT` preload, stay as they are.
- Keep generating in `/tmp/out`. `run_rubycritic` deletes that folder first, which would fail on a mount point, so copy the finished report into `/report` afterwards (`FileUtils.cp_r("/tmp/out/.", "/report")`). `report.json` does not need to be copied.
- Set `report["html_report"] = true` only after the copy succeeded. A failed copy, or a missing `/tmp/out/overview.html`, must end in `fail_with`, before anything is written to stdout.
- In the "no survivors" branch, emit `"html_report" => false` in HTML mode only.
- Update the header comment (usage, arguments, output) and the comment at the top of `docker/rubycritic/Dockerfile`, which describes the stdin/stdout contract. No gem and no Dockerfile instruction changes.
- Update `docker/rubycritic/DOCKERHUB_DESCRIPTION.md` with a short `--html` section: the `/report` mount, the extra argument and the extra key.

### Step 2 — Cover `--html` in the smoke test

In `scripts/release_image.sh`, extend `smoke_test_rubycritic` (and its comment):

- Create a temporary folder, mount it at `/report` and run the fixture with `--html`. Use `--user "$(id -u):$(id -g)"` for these runs instead of `$FOREIGN_USER`: files owned by a foreign uid could not be deleted afterwards on the Linux CI machine.
- Check that stdout is one JSON object with `html_report` exactly `true`, that `overview.html`, `complex.html` and a non-empty `assets/` exist in the folder, and that the files belong to the calling user.
- Run again with only `broken.rb` on stdin and a second empty folder: `html_report` is exactly `false`, exit `0`, and the folder stays empty.
- Delete the folders on success and on failure.
- The existing checks stay as they are. Assert as well that the batch run has no `html_report` key.

## Files to Change

- `docker/rubycritic/entrypoint.rb` — the `--html` mode.
- `docker/rubycritic/Dockerfile` — header comment only.
- `docker/rubycritic/DOCKERHUB_DESCRIPTION.md` — document `--html`.
- `scripts/release_image.sh` — smoke-test cases.

## CI Checks

- `scripts`: `make lint-shell` (CI job: `lint-shell`)
- Image, for the host architecture: `PLATFORMS=linux/<arch> scripts/release_image.sh build rubycritic`, then `smoke-test rubycritic` (CI job: `build-and-publish-rubycritic-image`, release tags only). Both skip when the current version is already published, so in that case use `make rubycritic-image` and run the smoke-test commands against `tingle_rubycritic:dev` by hand.

## Notes

- Checked with the published `1.0.0` image: two `--format` options in one run write both `report.json` and the HTML pages, and there is no `index.html`.
- Regular commits do not build the image, so run the smoke test locally before opening the pull request.
