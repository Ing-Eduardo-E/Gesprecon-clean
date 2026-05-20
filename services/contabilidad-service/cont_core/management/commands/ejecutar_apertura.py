"""Ejecuta la apertura contable de la vigencia siguiente."""

from __future__ import annotations

import uuid

from django.core.management.base import BaseCommand, CommandError

from cont_core.cierre_service import CierreAnualError, CierreAnualService


class Command(BaseCommand):
    help = "Abre la vigencia siguiente (clases 1/2/3 → comprobante de apertura)."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--tenant", required=True, help="UUID del tenant.")
        parser.add_argument(
            "--vigencia-siguiente",
            type=int,
            required=True,
            help="Año fiscal a abrir (ej: 2026).",
        )

    def handle(self, *args, **opts) -> None:
        try:
            tenant_id = uuid.UUID(opts["tenant"])
        except (TypeError, ValueError) as exc:
            raise CommandError(f"--tenant inválido: {exc}") from exc

        try:
            comp = CierreAnualService.apertura(
                tenant_id=tenant_id,
                vigencia_siguiente=opts["vigencia_siguiente"],
            )
        except CierreAnualError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Apertura ejecutada: comprobante={comp.numero} "
                f"vigencia={comp.vigencia} estado={comp.estado}"
            )
        )
