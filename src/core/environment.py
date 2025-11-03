"""
Environment validation for the vict-strategy application.

The Kiwoom OpenAPI+ stack only works on 32-bit Python running on Windows.
`ensure_runtime_environment` centralises those checks so that command line
entrypoints and tests can enforce the constraint consistently.
"""

from __future__ import annotations

import os
import platform


class EnvironmentError(RuntimeError):
    """Raised when the host environment does not satisfy runtime constraints."""


def ensure_runtime_environment() -> None:
    """
    Verify the host OS and Python architecture before the application starts.

    Set the environment variable `SKIP_RUNTIME_CHECKS=1` during local development
    to bypass this guard.  This makes it possible to run unit tests on non-Windows
    machines while still failing fast in production-like environments.
    """
    if os.environ.get("SKIP_RUNTIME_CHECKS") in {"1", "true", "True"}:
        return

    system = platform.system()
    architecture = platform.architecture()[0]

    if system != "Windows":
        raise EnvironmentError(
            "This application requires Windows due to Kiwoom OpenAPI+ dependencies."
        )
    if architecture != "32bit":
        raise EnvironmentError(
            "32-bit Python is required by Kiwoom OpenAPI+. "
            f"Detected architecture: {architecture}"
        )


__all__ = ["ensure_runtime_environment", "EnvironmentError"]
