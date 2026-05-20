"""
Management command: copiar_rubros_nomina
Copia las configuraciones de rubros de nomina de un año fiscal a otro.

Uso:
    python manage.py copiar_rubros_nomina --origen 2025 --destino 2026
    python manage.py copiar_rubros_nomina --origen 2025 --destino 2026 --empresa 1
    python manage.py copiar_rubros_nomina --origen 2025 --destino 2026 --sobreescribir
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Copia configuraciones de rubros de nomina de un año fiscal a otro"

    def add_arguments(self, parser):
        parser.add_argument("--origen", type=int, required=True, help="Año fiscal origen")
        parser.add_argument("--destino", type=int, required=True, help="Año fiscal destino")
        parser.add_argument("--empresa", type=int, help="ID de empresa (omitir para todas)")
        parser.add_argument(
            "--sobreescribir",
            action="store_true",
            default=False,
            help="Sobreescribir registros existentes en el año destino",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Simular sin hacer cambios",
        )

    def handle(self, *args, **options):
        from apps.nomina.infrastructure.models.configuracion_rubros import ConfiguracionRubroNomina

        origen = options["origen"]
        destino = options["destino"]
        sobreescribir = options["sobreescribir"]
        dry_run = options["dry_run"]
        empresa_id = options.get("empresa")

        if origen == destino:
            raise CommandError("El año origen y destino no pueden ser iguales")

        qs_origen = ConfiguracionRubroNomina.objects.filter(vigencia=origen)
        if empresa_id:
            qs_origen = qs_origen.filter(empresa_id=empresa_id)

        if not qs_origen.exists():
            self.stdout.write(
                self.style.WARNING(
                    f"No hay configuraciones de rubros para vigencia {origen}"
                    + (f" en empresa {empresa_id}" if empresa_id else "")
                )
            )
            return

        creados = 0
        actualizados = 0
        omitidos = 0

        with transaction.atomic():
            for config in qs_origen.select_related("rubro", "centro_costos", "empresa"):
                existente = ConfiguracionRubroNomina.objects.filter(
                    empresa=config.empresa,
                    vigencia=destino,
                    grupo=config.grupo,
                    centro_costos=config.centro_costos,
                ).first()

                if existente:
                    if sobreescribir:
                        existente.rubro = config.rubro
                        existente.activo = config.activo
                        if not dry_run:
                            existente.save(update_fields=["rubro", "activo", "updated_at"])
                        actualizados += 1
                        self.stdout.write(
                            f"  [ACTUALIZADO] Empresa {config.empresa.nombre} | "
                            f"{config.grupo} | CC={config.centro_costos} -> Rubro {config.rubro}"
                        )
                    else:
                        omitidos += 1
                        self.stdout.write(
                            self.style.WARNING(
                                f"  [OMITIDO] Empresa {config.empresa.nombre} | "
                                f"{config.grupo} | CC={config.centro_costos} (ya existe)"
                            )
                        )
                else:
                    nuevo = ConfiguracionRubroNomina(
                        empresa=config.empresa,
                        vigencia=destino,
                        grupo=config.grupo,
                        centro_costos=config.centro_costos,
                        rubro=config.rubro,
                        activo=config.activo,
                    )
                    if not dry_run:
                        nuevo.save()
                    creados += 1
                    self.stdout.write(
                        f"  [CREADO] Empresa {config.empresa.nombre} | "
                        f"{config.grupo} | CC={config.centro_costos} -> Rubro {config.rubro}"
                    )

            if dry_run:
                self.stdout.write(self.style.WARNING("\n[DRY-RUN] No se realizaron cambios"))
                transaction.set_rollback(True)

        prefix = "[DRY-RUN] " if dry_run else ""
        self.stdout.write(
            self.style.SUCCESS(
                f"\n{prefix}Vigencia {origen} -> {destino}: "
                f"{creados} creados, {actualizados} actualizados, {omitidos} omitidos"
            )
        )
