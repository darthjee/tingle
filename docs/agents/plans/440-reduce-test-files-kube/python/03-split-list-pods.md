# Split test_executor_list_pods.py

Delete `python/tests/kube/test_executor_list_pods.py` and move its 23 tests, unchanged in name and assertions, into three modules. Each test drops its stacked `@patch` decorators and takes `pods_patches` (plus `monkeypatch` where `detect_credential_source` was patched) instead; `_config(...)` → `make_config(...)`, `_pod` → `pod`, `_mixed_items()` → `mixed_items()`. `_mixed_config()` becomes a `make_config(namespaces={"prod": {"default": "prod-default-ns"}}, pods={...}, pod_id_pattern=r"^[a-z0-9]{10}$")` call — a small module-local helper in the one successor that uses it is acceptable only if it is used by several tests there (otherwise inline).

Module docstring for each: `"""Unit tests for kube.executor.Kube._list_pods — <axis>."""`

**`test_executor_list_pods_scope.py`**
- test_list_pods_aborts_when_aws_precheck_fails
- test_list_pods_prints_namespace_alias_notice_on_pass_through
- test_list_pods_prints_inventory_error_on_nonexistent_namespace
- test_list_env_mode_prints_notice_and_skips_profile
- test_list_partial_mode_warns_and_falls_back_to_profile
- test_list_profile_mode_prints_no_notice
- test_list_env_mode_failure_mentions_environment_credentials
- test_list_partial_mode_failure_mentions_profile
- test_list_pods_all_aborts_when_aws_precheck_fails

**`test_executor_list_pods_grouping.py`**
- test_list_pods_groups_matched_pods_per_alias_in_deterministic_order
- test_list_pods_filters_candidates_by_own_namespace_field
- test_list_pods_keeps_alias_without_namespace_field_regardless_of_request
- test_list_pods_prints_discarded_candidates_when_alias_matches_nothing
- test_list_pods_all_suppresses_discarded_candidates_hint
- test_list_pods_all_lists_overlapping_matches_under_each_alias_not_unmatched
- test_list_pods_all_puts_pods_of_namespace_filtered_aliases_in_unmatched

**`test_executor_list_pods_output.py`**
- test_list_pods_json_output
- test_list_pods_all_text_appends_unmatched_block_ordered_by_creation
- test_list_pods_all_json_appends_null_alias_entry
- test_list_pods_without_all_text_output_is_unchanged
- test_list_pods_without_all_json_output_is_unchanged
- test_list_pods_all_without_active_scope_lists_every_pod_as_unmatched
- test_list_pods_all_json_without_pod_aliases_has_single_null_entry
- test_list_pods_all_empty_namespace_prints_empty_groups
- test_list_pods_all_json_empty_namespace_keeps_null_entry
- test_list_pods_all_prints_only_error_on_kubectl_failure

If any successor still exceeds ~300 lines, rebalance by moving the nearest-axis test, never by renaming. Run `ruff check .` and `pytest tests/kube` before committing.

## Files to Change

- `python/tests/kube/test_executor_list_pods.py` — deleted.
- `python/tests/kube/test_executor_list_pods_scope.py` — new.
- `python/tests/kube/test_executor_list_pods_grouping.py` — new.
- `python/tests/kube/test_executor_list_pods_output.py` — new.
