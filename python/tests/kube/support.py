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
