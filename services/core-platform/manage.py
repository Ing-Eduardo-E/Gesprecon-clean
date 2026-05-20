#!/usr/bin/env python
"""Django's command-line utility for core-platform."""

import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core_platform.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Verifica que el venv esté activo (`uv sync`)."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
