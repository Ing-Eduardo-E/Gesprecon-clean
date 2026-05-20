"""Recalcula el Libro Mayor a partir del Libro Diario.

Idempotente — puede correrse varias veces sin alterar el resultado.

Uso:
    python manage.py actualizar_libro_mayor --tenant=<uuid> --vigencia=2025
    python manage.py actualizar_libro_mayor --tenant=<uuid> --vigencia=2025 --mes=3
    python manage.py actualizar_libro_mayor --all-tenants --vigencia=2025
"""

from __future__ import annotations

import uuid

from django.core.management.base import BaseCommand, CommandError

from cont_core.libros_service import LibrosContablesService
from cont_core.models import LibroDiario


class Command(BaseCommand):
    help = "Recalcula LibroMayor desde LibroDiario para un tenant / vigencia."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--tenant",
            help="UUID del tenant a procesar. Omitir si se usa --all-tenants.",
        )
        parser.add_argument(
            "--all-tenants",
            action="store_true",
            help="Recalcular para todos los tenants con líneas de diario.",
        )
        parser.add_argument(
            "--vigencia",
            type=int,
            required=True,
            help="Año fiscal a recalcular.",
        )
        parser.add_argument(
            "--mes",
            type=int,
            help="Si se indica, sólo recalcula ese mes (1-12). Si no, todos los meses con movimientos.",
        )

    def handle(self, *args, **opts) -> None:
        tenant = opts.get("tenant")
        all_tenants = opts.get("all_tenants")
        vigencia = opts["vigencia"]
        mes_filtro = opts.get("mes")

        if not tenant and not all_tenants:
            raise CommandError("Indica --tenant <uuid> o --all-tenants.")
        if tenant and all_tenants:
            raise CommandError("--tenant y --all-tenants son excluyentes.")
        if mes_filtro is not None and not (1 <= mes_filtro <= 12):
            raise CommandError("--mes debe estar entre 1 y 12.")

        if tenant:
            try:
                tenant_uuid = uuid.UUID(tenant)
            except (TypeError, ValueError) as exc:
                raise CommandError(f"--tenant inválido: {exc}") from exc
            tenant_ids = [tenant_uuid]
        else:
            tenant_ids = list(
                LibroDiario.objects.filter(vigencia=vigencia)
                .values_list("tenant_id", flat=True)
                .distinct()
            )

        total_filas = 0
        for tid in tenant_ids:
            qs = LibroDiario.objects.filter(tenant_id=tid, vigencia=vigencia)
            if mes_filtro is not None:
                meses = [mes_filtro]
            else:
                meses = sorted(qs.values_list("mes", flat=True).distinct())
            for mes in meses:
                creadas = LibrosContablesService.recalcular_mayor(
                    tenant_id=tid, vigencia=vigencia, mes=mes,
                )
                total_filas += creadas
                self.stdout.write(
                    f"tenant={tid} vigencia={vigencia} mes={mes:02d} → "
                    f"{creadas} filas de Mayor recalculadas."
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Listo. Total filas Mayor recalculadas: {total_filas}"
            )
        )
