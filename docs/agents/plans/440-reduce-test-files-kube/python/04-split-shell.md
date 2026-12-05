# Split test_executor_shell.py

Delete `python/tests/kube/test_executor_shell.py` and move its 13 tests, unchanged in name and assertions, into two modules. Each test drops its stacked decorators and takes `shell_patches`; `detect_credential_source` and `prompt_pod_choice` are patched locally via `monkeypatch` only in the tests that patch them today. `_config` → `make_config`, `_pod` → `pod`.

**`test_executor_shell_resolution.py`** (8 tests)
- test_shell_aborts_when_aws_precheck_fails
- test_shell_single_match_resolves_and_execs
- test_shell_warns_when_pod_alias_namespace_conflicts_with_argument
- test_shell_pass_through_pod_alias_uses_literal_pod_name
- test_shell_zero_matches_prints_error_and_suggestions
- test_shell_multiple_matches_prompts_for_choice (local `prompt_pod_choice` patch)
- test_shell_non_running_pod_warns_but_still_execs
- test_shell_get_pod_error_aborts_before_exec

**`test_executor_shell_credentials.py`** (5 tests)
- test_shell_env_mode_prints_notice_and_skips_profile
- test_shell_partial_mode_warns_and_falls_back_to_profile
- test_shell_profile_mode_prints_no_notice
- test_shell_env_mode_failure_mentions_environment_credentials
- test_shell_partial_mode_failure_mentions_profile

Check each test's current decorator list: only tests that actually stack `detect_credential_source` today get the local patch — the rest must keep the real detection.

## Files to Change

- `python/tests/kube/test_executor_shell.py` — deleted.
- `python/tests/kube/test_executor_shell_resolution.py` — new.
- `python/tests/kube/test_executor_shell_credentials.py` — new.
