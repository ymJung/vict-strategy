import os
from unittest import mock

import pytest

from core.environment import EnvironmentError, ensure_runtime_environment


@mock.patch("platform.architecture", return_value=("32bit", "ELF"))
@mock.patch("platform.system", return_value="Windows")
def test_environment_check_passes_on_windows(mock_system, mock_architecture):
    os.environ.pop("SKIP_RUNTIME_CHECKS", None)
    ensure_runtime_environment()


@mock.patch("platform.architecture", return_value=("64bit", "ELF"))
@mock.patch("platform.system", return_value="Windows")
def test_environment_check_fails_on_wrong_arch(mock_system, mock_architecture):
    os.environ.pop("SKIP_RUNTIME_CHECKS", None)
    with pytest.raises(EnvironmentError):
        ensure_runtime_environment()


@mock.patch("platform.architecture", return_value=("32bit", "ELF"))
@mock.patch("platform.system", return_value="Linux")
def test_environment_check_fails_on_non_windows(mock_system, mock_architecture):
    os.environ.pop("SKIP_RUNTIME_CHECKS", None)
    with pytest.raises(EnvironmentError):
        ensure_runtime_environment()


def test_environment_check_skipped_with_flag(monkeypatch):
    monkeypatch.setenv("SKIP_RUNTIME_CHECKS", "1")
    ensure_runtime_environment()
