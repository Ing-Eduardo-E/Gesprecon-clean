#!/usr/bin/env python
"""manage.py de presupuesto-service."""

import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "presupuesto_service.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you in the right env?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
