# Add the lint-shell CircleCI job
Add a `lint-shell` job and list it in the `build` workflow beside `lint`. Use the same machine executor as the `tests` jobs, which has Docker and git:

```yaml
  lint-shell:
    machine:
      image: ubuntu-2404:current
    steps:
      - checkout
      - run:
          name: ShellCheck
          command: make lint-shell
```

Leave the existing `lint` job (ruff in `cimg/python`) unchanged.

## Files to Change
- `.circleci/config.yml`: add the `lint-shell` job, and add `- lint-shell` to the `build` workflow's `jobs`
