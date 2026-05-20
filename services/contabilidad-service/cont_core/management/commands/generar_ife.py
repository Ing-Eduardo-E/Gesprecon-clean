"""Genera el IFE trimestral y lo persiste como :class:`IFEGenerado`."""

from __future__ import annotations

import uuid

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from cont_core.ife_service import IFEService
from cont_core.models import EstadoEnvioReporte, IFEGenerado


class Command(BaseCommand):
    help = "Genera el IFE trimestral (JSON) para un tenant."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--tenant", required=True, help="UUID del tenant.")
        parser.add_argument("--vigencia", type=int, required=True)
        parser.add_argument("--trimestre", type=int, required=True, choices=[1, 2, 3, 4])

    def handle(self, *args, **opts) -> None:
        try:
            tenant_id = uuid.UUID(opts["tenant"])
        except (TypeError, ValueError) as exc:
            raise CommandError(f"--tenant inválido: {exc}") from exc

        vigencia = opts["vigencia"]
        trimestre = opts["trimestre"]

        contenido, hash_, payload = IFEService.generar(
            tenant_id=tenant_id, vigencia=vigencia, trimestre=trimestre,
        )

        registro, _created = IFEGenerado.objects.get_or_create(
            tenant_id=tenant_id,
            vigencia=vigencia,
            trimestre=trimestre,
            defaults={
                "hash_sha256": hash_,
                "payload": payload,
                "estado": EstadoEnvioReporte.GENERADO,
            },
        )
        registro.hash_sha256 = hash_
        registro.payload = payload
        registro.estado = EstadoEnvioReporte.GENERADO
        registro.archivo.save(
            f"ife_{vigencia}_T{trimestre}.json",
            ContentFile(contenido),
            save=False,
        )
        registro.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"IFE generado: vigencia={vigencia} T{trimestre} "
                f"hash={hash_[:12]}…"
            )
        )
