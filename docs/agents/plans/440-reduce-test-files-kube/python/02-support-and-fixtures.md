# Add support.py and conftest fixtures

Create `python/tests/kube/support.py` (plain helpers, imported explicitly):

```python
"""Shared plain helpers for kube tests."""

from __future__ import annotations

from unittest.mock import MagicMock


def make_config(contexts=None, aws_profile="default", namespaces=None, pods=None, **extra):
    config = MagicMock()
    config.data = {
        "contexts": contexts or {},
        "aws_profile": aws_profile,
        "namespaces": namespaces or {},
        "pods": pods or {},
        **extra,
    }
    return config


def pod(name, timestamp):
    return {"metadata": {"name": name, "creationTimestamp": timestamp}}


def mixed_items():
    return [
        pod("worker-old-name", "2024-01-03T00:00:00Z"),
        pod("api-server-aaaaaaaaaa", "2024-01-02T00:00:00Z"),
        pod("redis-0", "2024-01-01T00:00:00Z"),
    ]
```

Bodies must be byte-for-byte equivalent to today's `_config`, `_pod`, `_mixed_items`.

Extend `python/tests/kube/conftest.py` with two monkeypatch-based fixtures returning a `SimpleNamespace` of `MagicMock`s:

- `pods_patches`: patches `kube.executor.detect_active_scope`, `kube.executor.list_pods`, `kube.executor.check_aws_credentials`; exposes them as `detect_active_scope`, `list_pods`, `check_aws_credentials`.
- `shell_patches(pods_patches, monkeypatch)`: additionally patches `kube.executor.get_pod` and `kube.executor.exec_shell`; returns a namespace with all five attributes.

Do **not** patch `detect_credential_source` or `prompt_pod_choice` in either fixture. Tests needing them call `monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="env"))` (or equivalent) locally.

Commit: support + fixtures only (unused until step 03 is fine, but prefer committing together with step 03 if ruff/pytest would complain about anything).

## Files to Change

- `python/tests/kube/support.py` — new: `make_config`, `pod`, `mixed_items`.
- `python/tests/kube/conftest.py` — add `pods_patches` and `shell_patches` fixtures (keep the existing autouse fixture).
