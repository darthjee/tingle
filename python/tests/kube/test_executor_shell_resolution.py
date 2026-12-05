"""Unit tests for kube.executor.Kube._shell — pod resolution."""

from __future__ import annotations

from unittest.mock import MagicMock

from kube.constants import Constants
from kube.executor import Kube
from tests.kube.support import make_config, pod


def test_shell_aborts_when_aws_precheck_fails(shell_patches, capsys):
    shell_patches.check_aws_credentials.return_value = (False, "Unable to locate credentials")
    config = make_config(aws_profile="prod")

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.check_aws_credentials.assert_called_once_with("prod")
    shell_patches.list_pods.assert_not_called()
    shell_patches.exec_shell.assert_not_called()
    out = capsys.readouterr().out
    assert (
        "kube shell: AWS credential check failed for profile 'prod': "
        "Unable to locate credentials"
    ) in out
    assert "environment" not in out


def test_shell_single_match_resolves_and_execs(shell_patches, capsys):
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.detect_active_scope.return_value = "prod"
    shell_patches.list_pods.return_value = (
        [pod("my-pod-aaaaaaaaaa", "2024-01-01T00:00:00Z")],
        None,
    )
    shell_patches.get_pod.return_value = (
        {"status": {"phase": "Running"}},
        None,
    )
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
        shell="bash",  # nosec B604 - mock config value; exec_shell is patched, no real subprocess call
    )

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.list_pods.assert_called_once_with("prod-default-ns")
    shell_patches.get_pod.assert_called_once_with("prod-default-ns", "my-pod-aaaaaaaaaa")
    shell_patches.exec_shell.assert_called_once_with("prod-default-ns", "my-pod-aaaaaaaaaa", "bash")
    out = capsys.readouterr().out
    assert "warning" not in out.lower()


def test_shell_warns_when_pod_alias_namespace_conflicts_with_argument(shell_patches, capsys):
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.detect_active_scope.return_value = "prod"
    shell_patches.list_pods.return_value = (
        [pod("app-aaaaaaaaaa", "2024-01-01T00:00:00Z")],
        None,
    )
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(
        namespaces={"prod": {"app": "prod-app-ns", "db": "prod-db-ns"}},
        pods={
            "prod": {
                "app": {"prefix": "app-", "namespace": "app"},
                "db": {"prefix": "db-", "namespace": "db"},
            }
        },
        pod_id_pattern=r"^[a-z0-9]{10}$",
        shell="bash",  # nosec B604 - mock config value; exec_shell is patched, no real subprocess call
    )

    Kube._shell({"namespace_alias": "db", "pod_alias": "app"}, config)

    shell_patches.list_pods.assert_called_once_with("prod-db-ns")
    shell_patches.exec_shell.assert_called_once_with("prod-db-ns", "app-aaaaaaaaaa", "bash")
    out = capsys.readouterr().out
    assert "warning" in out.lower()
    assert "app" in out
    assert "db" in out


def test_shell_pass_through_pod_alias_uses_literal_pod_name(shell_patches, capsys):
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.detect_active_scope.return_value = "prod"
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(namespaces={"prod": {"default": "prod-default-ns"}})

    Kube._shell(
        {"namespace_alias": "default", "pod_alias": "literal-pod-name"}, config
    )

    shell_patches.list_pods.assert_not_called()
    shell_patches.get_pod.assert_called_once_with("prod-default-ns", "literal-pod-name")
    shell_patches.exec_shell.assert_called_once_with(
        "prod-default-ns", "literal-pod-name", Constants.DEFAULT_SHELL
    )
    out = capsys.readouterr().out
    assert "not found in configured pods" in out


def test_shell_zero_matches_prints_error_and_suggestions(shell_patches, capsys):
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.detect_active_scope.return_value = "prod"
    shell_patches.list_pods.return_value = (
        [pod("my-pod-bad-suffix", "2024-01-01T00:00:00Z")],
        None,
    )
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.get_pod.assert_not_called()
    shell_patches.exec_shell.assert_not_called()
    out = capsys.readouterr().out
    assert "no pods matched" in out
    assert "my-pod-bad-suffix" in out


def test_shell_multiple_matches_prompts_for_choice(shell_patches, monkeypatch, capsys):
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.detect_active_scope.return_value = "prod"
    pod_a = pod("my-pod-aaaaaaaaaa", "2024-01-01T00:00:00Z")
    pod_b = pod("my-pod-bbbbbbbbbb", "2024-01-02T00:00:00Z")
    shell_patches.list_pods.return_value = ([pod_a, pod_b], None)
    mock_prompt = MagicMock(return_value=pod_b)
    monkeypatch.setattr("kube.executor.prompt_pod_choice", mock_prompt)
    shell_patches.get_pod.return_value = ({"status": {"phase": "Running"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    mock_prompt.assert_called_once_with([pod_a, pod_b])
    shell_patches.get_pod.assert_called_once_with("prod-default-ns", "my-pod-bbbbbbbbbb")
    shell_patches.exec_shell.assert_called_once_with(
        "prod-default-ns", "my-pod-bbbbbbbbbb", Constants.DEFAULT_SHELL
    )


def test_shell_non_running_pod_warns_but_still_execs(shell_patches, capsys):
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.detect_active_scope.return_value = "prod"
    shell_patches.list_pods.return_value = (
        [pod("my-pod-aaaaaaaaaa", "2024-01-01T00:00:00Z")],
        None,
    )
    shell_patches.get_pod.return_value = ({"status": {"phase": "Pending"}}, None)
    shell_patches.exec_shell.return_value = (True, None)
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.exec_shell.assert_called_once_with(
        "prod-default-ns", "my-pod-aaaaaaaaaa", Constants.DEFAULT_SHELL
    )
    out = capsys.readouterr().out
    assert "warning" in out.lower()


def test_shell_get_pod_error_aborts_before_exec(shell_patches, capsys):
    shell_patches.check_aws_credentials.return_value = (True, None)
    shell_patches.detect_active_scope.return_value = "prod"
    shell_patches.list_pods.return_value = (
        [pod("my-pod-aaaaaaaaaa", "2024-01-01T00:00:00Z")],
        None,
    )
    shell_patches.get_pod.return_value = (None, 'pods "my-pod-aaaaaaaaaa" not found')
    config = make_config(
        namespaces={"prod": {"default": "prod-default-ns"}},
        pods={"prod": {"api": {"prefix": "my-pod-"}}},
        pod_id_pattern=r"^[a-z0-9]{10}$",
    )

    Kube._shell({"namespace_alias": "default", "pod_alias": "api"}, config)

    shell_patches.exec_shell.assert_not_called()
    out = capsys.readouterr().out
    assert 'pods "my-pod-aaaaaaaaaa" not found' in out
