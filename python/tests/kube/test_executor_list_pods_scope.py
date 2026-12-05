"""Unit tests for kube.executor.Kube._list_pods — scope and AWS credentials."""

from __future__ import annotations

from unittest.mock import MagicMock

from kube.executor import Kube
from tests.kube.support import make_config


def test_list_pods_aborts_when_aws_precheck_fails(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (False, "Unable to locate credentials")
    config = make_config(aws_profile="prod")

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    pods_patches.check_aws_credentials.assert_called_once_with("prod")
    pods_patches.list_pods.assert_not_called()
    out = capsys.readouterr().out
    assert (
        "kube list: AWS credential check failed for profile 'prod': "
        "Unable to locate credentials"
    ) in out
    assert "environment" not in out


def test_list_pods_prints_namespace_alias_notice_on_pass_through(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = ([], None)
    config = make_config(namespaces={"prod": {"default": "prod-default-ns"}})

    Kube._list_pods({"list_target": "pods", "namespace": "unknown"}, config)

    pods_patches.list_pods.assert_called_once_with("unknown")
    out = capsys.readouterr().out
    assert "not found in configured namespaces" in out


def test_list_pods_prints_inventory_error_on_nonexistent_namespace(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.detect_active_scope.return_value = "prod"
    pods_patches.list_pods.return_value = ([], 'namespaces "nonexistent" not found')
    config = make_config(namespaces={"prod": {"default": "prod-default-ns"}})

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    out = capsys.readouterr().out
    assert 'namespaces "nonexistent" not found' in out


def test_list_env_mode_prints_notice_and_skips_profile(pods_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="env"))
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.list_pods.return_value = ([], None)
    config = make_config(aws_profile="prod")

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    pods_patches.check_aws_credentials.assert_called_once_with(None)
    out = capsys.readouterr().out
    assert "kube: using AWS credentials from environment (aws_profile ignored)" in out
    assert "warning" not in out


def test_list_partial_mode_warns_and_falls_back_to_profile(pods_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="partial"))
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.list_pods.return_value = ([], None)
    config = make_config(aws_profile="prod")

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    pods_patches.check_aws_credentials.assert_called_once_with("prod")
    out = capsys.readouterr().out
    assert (
        "kube: warning: incomplete AWS environment credentials "
        "(need both AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY); "
        "falling back to profile 'prod'"
    ) in out
    assert "kube: using AWS credentials from environment (aws_profile ignored)" not in out


def test_list_profile_mode_prints_no_notice(pods_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="profile"))
    pods_patches.check_aws_credentials.return_value = (True, None)
    pods_patches.list_pods.return_value = ([], None)
    config = make_config(aws_profile="prod")

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    pods_patches.check_aws_credentials.assert_called_once_with("prod")
    out = capsys.readouterr().out
    assert "kube: using AWS credentials from environment (aws_profile ignored)" not in out
    assert "incomplete AWS environment credentials" not in out


def test_list_env_mode_failure_mentions_environment_credentials(pods_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="env"))
    pods_patches.check_aws_credentials.return_value = (False, "Unable to locate credentials")
    pods_patches.list_pods.return_value = ([], None)
    config = make_config(aws_profile="prod")

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    pods_patches.check_aws_credentials.assert_called_once_with(None)
    pods_patches.list_pods.assert_not_called()
    out = capsys.readouterr().out
    assert (
        "kube list: AWS credential check failed for environment credentials: "
        "Unable to locate credentials"
    ) in out


def test_list_partial_mode_failure_mentions_profile(pods_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="partial"))
    pods_patches.check_aws_credentials.return_value = (False, "Unable to locate credentials")
    pods_patches.list_pods.return_value = ([], None)
    config = make_config(aws_profile="prod")

    Kube._list_pods({"list_target": "pods", "namespace": "default"}, config)

    pods_patches.check_aws_credentials.assert_called_once_with("prod")
    pods_patches.list_pods.assert_not_called()
    out = capsys.readouterr().out
    assert (
        "kube list: AWS credential check failed for profile 'prod': "
        "Unable to locate credentials"
    ) in out


def test_list_pods_all_aborts_when_aws_precheck_fails(pods_patches, capsys):
    pods_patches.check_aws_credentials.return_value = (False, "Unable to locate credentials")
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={
            "prod": {
                "api": {"prefix": "api-server-"},
                "worker": {"prefix": "worker-"},
            }
        },
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._list_pods({"list_target": "pods", "namespace": "default", "all": True}, config)

    pods_patches.list_pods.assert_not_called()
    assert "(unmatched)" not in capsys.readouterr().out
