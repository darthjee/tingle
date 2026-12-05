"""Unit tests for kube.executor.Kube._list_pods — text and JSON output."""

from __future__ import annotations

import json

from kube.executor import Kube
from tests.kube.support import make_config, mixed_items, pod


def _two_alias_config():
    return make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={
            "prod": {
                "api": {"prefix": "api-server-"},
                "worker": {"prefix": "worker-"},
            }
        },
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )


def test_list_pods_json_output(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (
        [pod("my-pod-aaaaaaaaaa", "2024-01-01T00:00:00Z")],
        None,
    )
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "default", "json": True}, config)

    out = capsys.readouterr().out
    payload = json.loads(out)
    assert payload == [{"alias": "api", "pods": ["my-pod-aaaaaaaaaa"]}]


def test_list_pods_all_text_appends_unmatched_block_ordered_by_creation(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (mixed_items(), None)

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "all": True}, _two_alias_config()
    )

    out = capsys.readouterr().out
    assert out == (
        "api:\n"
        "  - api-server-aaaaaaaaaa\n"
        "worker:\n"
        "(unmatched):\n"
        "  - redis-0\n"
        "  - worker-old-name\n"
    )


def test_list_pods_all_json_appends_null_alias_entry(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (mixed_items(), None)

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "json": True, "all": True},
        _two_alias_config(),
    )

    payload = json.loads(capsys.readouterr().out)
    assert payload == [
        {"alias": "api", "pods": ["api-server-aaaaaaaaaa"]},
        {"alias": "worker", "pods": []},
        {"alias": None, "pods": ["redis-0", "worker-old-name"]},
    ]


def test_list_pods_without_all_text_output_is_unchanged(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (mixed_items(), None)

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, _two_alias_config())

    out = capsys.readouterr().out
    assert out == (
        "api:\n"
        "  - api-server-aaaaaaaaaa\n"
        "worker:\n"
        "  kube list: candidates discarded by id_pattern for 'worker':\n"
        "    - worker-old-name\n"
    )


def test_list_pods_without_all_json_output_is_unchanged(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (mixed_items(), None)

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "json": True}, _two_alias_config()
    )

    payload = json.loads(capsys.readouterr().out)
    assert payload == [
        {"alias": "api", "pods": ["api-server-aaaaaaaaaa"]},
        {"alias": "worker", "pods": []},
    ]


def test_list_pods_all_without_active_scope_lists_every_pod_as_unmatched(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = None
    pods_patches.list_pods.return_value = (mixed_items(), None)
    config = make_config(pods={"prod": {"api": {"prefix": "api-server-"}}})

    Kube._list_pods({"list_target": "pods", "namespace": "real-ns", "all": True}, config)

    out = capsys.readouterr().out
    assert out.endswith(
        "(unmatched):\n"
        "  - redis-0\n"
        "  - api-server-aaaaaaaaaa\n"
        "  - worker-old-name\n"
    )
    assert "api:" not in out


def test_list_pods_all_json_without_pod_aliases_has_single_null_entry(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = (mixed_items(), None)
    config = make_config(namespaces={"prod": {"default": "prod-default-ns"}})

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "json": True, "all": True}, config
    )

    payload = json.loads(capsys.readouterr().out)
    assert payload == [
        {"alias": None, "pods": ["redis-0", "api-server-aaaaaaaaaa", "worker-old-name"]}
    ]


def test_list_pods_all_empty_namespace_prints_empty_groups(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = ([], None)

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "all": True}, _two_alias_config()
    )

    assert capsys.readouterr().out == "api:\nworker:\n(unmatched):\n"


def test_list_pods_all_json_empty_namespace_keeps_null_entry(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = ([], None)

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "json": True, "all": True},
        _two_alias_config(),
    )

    payload = json.loads(capsys.readouterr().out)
    assert payload[-1] == {"alias": None, "pods": []}


def test_list_pods_all_prints_only_error_on_kubectl_failure(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = ([], "kubectl: boom")

    Kube._list_pods(
        {"list_target": "pods", "namespace": "default", "all": True}, _two_alias_config()
    )

    out = capsys.readouterr().out
    assert "kubectl: boom" in out
    assert "(unmatched)" not in out
    assert "api:" not in out
