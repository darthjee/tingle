"""Unit tests for kube.executor.Kube._list_pods — alias grouping."""

from __future__ import annotations

import json

from kube.executor import Kube
from tests.kube.support import make_config, pod


def test_list_pods_groups_matched_pods_per_alias_in_deterministic_order(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [
            pod("my-pod-bbbbbbbbbb", "2024-01-02T00:00:00Z"),
            pod("my-pod-aaaaaaaaaa", "2024-01-01T00:00:00Z"),
            pod("my-pod-super-cccccccccc", "2024-01-01T00:00:00Z"),
        ],
        None,
    )
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    out = capsys.readouterr().out
    assert "api:" in out
    assert "my-pod-aaaaaaaaaa" in out
    assert "my-pod-bbbbbbbbbb" in out
    assert "my-pod-super-cccccccccc" not in out
    assert out.index("my-pod-aaaaaaaaaa") < out.index("my-pod-bbbbbbbbbb")


def test_list_pods_filters_candidates_by_own_namespace_field(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [
            pod("app-aaaaaaaaaa", "2024-01-01T00:00:00Z"),
            pod("db-bbbbbbbbbb", "2024-01-01T00:00:00Z"),
        ],
        None,
    )
    config = make_config(
        namespaces={"prod": {"app": "prod-app-ns", "db": "prod-db-ns"}},
        pods={
            "prod": {
                "app": {"prefix": "app-", "namespace": "app"},
                "db": {"prefix": "db-", "namespace": "db"},
            }
        },
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "app"}, config)

    pods_patches.list_pods.assert_called_once_with("prod-app-ns")
    out = capsys.readouterr().out
    assert "app:" in out
    assert "db:" not in out


def test_list_pods_keeps_alias_without_namespace_field_regardless_of_request(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [
            pod("app-aaaaaaaaaa", "2024-01-01T00:00:00Z"),
            pod("shared-cccccccccc", "2024-01-01T00:00:00Z"),
        ],
        None,
    )
    config = make_config(
        namespaces={"prod": {"app": "prod-app-ns", "db": "prod-db-ns"}},
        pods={
            "prod": {
                "app": {"prefix": "app-", "namespace": "app"},
                "shared": {"prefix": "shared-"},
            }
        },
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "app"}, config)

    out = capsys.readouterr().out
    assert "app:" in out
    assert "shared:" in out


def test_list_pods_prints_discarded_candidates_when_alias_matches_nothing(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [pod("my-pod-bad-suffix", "2024-01-01T00:00:00Z")],
        None,
    )
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    out = capsys.readouterr().out
    assert "candidates discarded by id_pattern" in out
    assert "my-pod-bad-suffix" in out


def test_list_pods_all_suppresses_discarded_candidates_hint(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [pod("my-pod-bad-suffix", "2024-01-01T00:00:00Z")],
        None,
    )
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "default", "all": True}, config)

    out = capsys.readouterr().out
    assert "candidates discarded by id_pattern" not in out
    assert out == "api:\n(unmatched):\n  - my-pod-bad-suffix\n"


def test_list_pods_all_lists_overlapping_matches_under_each_alias_not_unmatched(
    pods_patches, capsys
):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [pod("api-admin-aaaaaaaaaa", "2024-01-01T00:00:00Z")],
        None,
    )
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={
            "prod": {
                "api": {"prefix": "api-", "id_pattern": r"^.+$"},
                "admin": {"prefix": "api-admin-"},
            }
        },
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "json": True, "all": True}, config
    )

    payload = json.loads(capsys.readouterr().out)
    assert payload == [
        {"alias": "api", "pods": ["api-admin-aaaaaaaaaa"]},
        {"alias": "admin", "pods": ["api-admin-aaaaaaaaaa"]},
        {"alias": None, "pods": []},
    ]


def test_list_pods_all_puts_pods_of_namespace_filtered_aliases_in_unmatched(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [
            pod("app-aaaaaaaaaa", "2024-01-01T00:00:00Z"),
            pod("db-bbbbbbbbbb", "2024-01-02T00:00:00Z"),
        ],
        None,
    )
    config = make_config(
        namespaces={"prod": {"app": "prod-app-ns", "db": "prod-db-ns"}},
        pods={
            "prod": {
                "app": {"prefix": "app-", "namespace": "app"},
                "db": {"prefix": "db-", "namespace": "db"},
            }
        },
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "app", "all": True}, config)

    out = capsys.readouterr().out
    assert out == "app:\n  - app-aaaaaaaaaa\n(unmatched):\n  - db-bbbbbbbbbb\n"
