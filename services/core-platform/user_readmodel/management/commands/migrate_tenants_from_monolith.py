"""``python manage.py migrate_tenants_from_monolith --source legacy.json``

Migra Empresas + Dominios desde un snapshot legacy del monolito Gesprecon a
core-platform. Idempotente; ``--dry-run`` simula sin escribir.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from user_readmodel.migrator import load_snapshot, migrate


class Command(BaseCommand):
    help = "Migra Empresas y Dominios desde un snapshot JSON del monolito legacy."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--source", required=True,
            help="Ruta a un JSON con la lista de empresas legacy.",
        )
        parser.add_argument(
            "--dry-run", action="store_true",
            help="Simula la migración sin escribir nada (rollback automático).",
        )

    def handle(self, *args, **opts) -> None:
        path = Path(opts["source"]).resolve()
        if not path.is_file():
            raise CommandError(f"Snapshot no encontrado: {path}")

        try:
            rows = load_snapshot(path)
        except (json.JSONDecodeError, ValueError) as exc:
            raise CommandError(f"Snapshot inválido: {exc}") from exc

        report = migrate(rows, apply=not opts["dry_run"])

        self.stdout.write(self.style.SUCCESS(
            f"Migración {'dry-run' if report.dry_run else 'aplicada'}:"
        ))
        for k, v in report.as_dict().items():
            self.stdout.write(f"  {k}: {v}")
