"""Ejecuta el cierre anual contable para un tenant/vigencia."""

from __future__ import annotations

import uuid

from django.core.management.base import BaseCommand, CommandError

from cont_core.cierre_service import CierreAnualError, CierreAnualService


class Command(BaseCommand):
    help = "Cierra la vigencia anual (clases 4/5/6/7 → cuenta resultado)."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--tenant", required=True, help="UUID del tenant.")
        parser.add_argument("--vigencia", type=int, required=True)

    def handle(self, *args, **opts) -> None:
        try:
            tenant_id = uuid.UUID(opts["tenant"])
        except (TypeError, ValueError) as exc:
            raise CommandError(f"--tenant inválido: {exc}") from exc

        try:
            comp = CierreAnualService.ejecutar(
                tenant_id=tenant_id, vigencia=opts["vigencia"],
            )
        except CierreAnualError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Cierre anual ejecutado: comprobante={comp.numero} "
                f"vigencia={comp.vigencia} estado={comp.estado}"
            )
        )
