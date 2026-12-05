"""Unit tests for kube.executor.Kube._shell — AWS credential sources."""

from __future__ import annotations

from unittest.mock import MagicMock

from kube.executor import Kube
from tests.kube.support import make_config


def test_shell_env_mode_prints_notice_and_skips_profile(shell_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="env"))
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.list_pods.return_value = ([], None)
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(aws_profile="prod")

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.check_aws_credentials.assert_called_once_with(None)
    out = capsys.readouterr().out
    assert "kube: using AWS credentials from environment (aws_profile ignored)" in out
    assert "warning" not in out


def test_shell_partial_mode_warns_and_falls_back_to_profile(shell_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="partial"))
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.list_pods.return_value = ([], None)
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(aws_profile="prod")

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.check_aws_credentials.assert_called_once_with("prod")
    out = capsys.readouterr().out
    assert (
        "kube: warning: incomplete AWS environment credentials "
        "(need both AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY); "
        "falling back to profile 'prod'"
    ) in out
    assert "kube: using AWS credentials from environment (aws_profile ignored)" not in out


def test_shell_profile_mode_prints_no_notice(shell_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="profile"))
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.list_pods.return_value = ([], None)
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(aws_profile="prod")

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.check_aws_credentials.assert_called_once_with("prod")
    out = capsys.readouterr().out
    assert "kube: using AWS credentials from environment (aws_profile ignored)" not in out
    assert "incomplete AWS environment credentials" not in out


def test_shell_env_mode_failure_mentions_environment_credentials(
    shell_patches, monkeypatch, capsys
):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="env"))
    shell_patches.check_aws_credentials.return_value = (False, "Unable to locate credentials")
    shell_patches.list_pods.return_value = ([], None)
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(aws_profile="prod")

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.check_aws_credentials.assert_called_once_with(None)
    shell_patches.list_pods.assert_not_called()
    out = capsys.readouterr().out
    assert (
        "kube shell: AWS credential check failed for environment credentials: "
        "Unable to locate credentials"
    ) in out


def test_shell_partial_mode_failure_mentions_profile(shell_patches, monkeypatch, capsys):
    monkeypatch.setattr("kube.executor.detect_credential_source", MagicMock(return_value="partial"))
    shell_patches.check_aws_credentials.return_value = (False, "Unable to locate credentials")
    shell_patches.list_pods.return_value = ([], None)
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(aws_profile="prod")

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.check_aws_credentials.assert_called_once_with("prod")
    shell_patches.list_pods.assert_not_called()
    out = capsys.readouterr().out
    assert (
        "kube shell: AWS credential check failed for profile 'prod': "
        "Unable to locate credentials"
    ) in out
