"""
Migración para cambiar el campo centro_costos de CharField a ForeignKey

Conecta el módulo presupuestal con el módulo centros_costos.

Mapeo de códigos antiguos a nuevos:

Para empresas tipo EICE:
- 'ACU' → 'C_ACU' (Autónomo EICE)
- 'ALC' → 'C_ALC' (Alcaldía EICE)
- 'ASE' → 'C_ASE' (Aseo EICE)
- 'ADM' → 'C_ADM' (Administración EICE)

Para empresas tipo PUBLICA (ALCALDIA/PERSONERIA):
- 'ACU' → 'ACU' (Autónomo)
- 'ADM' → 'ADM' (Administración)
- 'ALC', 'ASE' → Sin equivalente, se establecen a NULL
"""
from django.db import migrations, models
import django.db.models.deletion


def forward_migrar_centros_costos(apps, schema_editor):
    """
    Migra los valores de centro_costos de CharField a ForeignKey
    """
    RubroPresupuestal = apps.get_model('presupuestal', 'RubroPresupuestal')
    Empresa = apps.get_model('comun', 'Empresa')
    CentroCostoModel = apps.get_model('centros_costos', 'CentroCostoModel')

    # Mapeo de códigos antiguos a nuevos
    # Para empresas tipo EICE
    mapeo_eice = {
        'ACU': 'C_ACU',  # Autónomo
        'ALC': 'C_ALC',  # Alcaldía
        'ASE': 'C_ASE',  # Aseo
        'ADM': 'C_ADM',  # Administración
    }

    # Para empresas tipo PUBLICA (ALCALDIA/PERSONERIA)
    mapeo_publica = {
        'ACU': 'ACU',    # Autónomo
        'ADM': 'ADM',    # Administración
    }

    # Contador de registros procesados
    total_procesados = 0
    total_migrados = 0
    total_sin_mapeo = 0

    # Procesar todos los rubros que tienen centro_costos
    rubros = RubroPresupuestal.objects.exclude(centro_costos__isnull=True).exclude(centro_costos='')

    for rubro in rubros:
        total_procesados += 1
        codigo_viejo = rubro.centro_costos
        empresa = rubro.empresa

        # Determinar el tipo de entidad basado en el tipo de empresa
        tipo_entidad = 'EICE' if empresa.tipo == 'EICE' else 'ALCALDIA'

        # Obtener el mapeo correspondiente
        mapeo = mapeo_eice if empresa.tipo == 'EICE' else mapeo_publica

        # Obtener el código nuevo
        codigo_nuevo = mapeo.get(codigo_viejo)

        if codigo_nuevo:
            # Buscar el centro de costos en el nuevo modelo
            centro_costo = CentroCostoModel.objects.filter(
                tipo_entidad=tipo_entidad,
                codigo=codigo_nuevo,
                activo=True
            ).first()

            if centro_costo:
                # Asignar la FK
                rubro.centro_costos_id = centro_costo.id
                rubro.save(update_fields=['centro_costos'])
                total_migrados += 1
            else:
                # No se encontró el centro de costos, dejar como NULL
                rubro.centro_costos = None
                rubro.save(update_fields=['centro_costos'])
                total_sin_mapeo += 1
        else:
            # No hay mapeo para este código, dejar como NULL
            rubro.centro_costos = None
            rubro.save(update_fields=['centro_costos'])
            total_sin_mapeo += 1

    print(f"[OK] Migracion de centros_costos completada:")
    print(f"   - Total procesados: {total_procesados}")
    print(f"   - Total migrados: {total_migrados}")
    print(f"   - Total sin mapeo (NULL): {total_sin_mapeo}")


def reverse_migrar_centros_costos(apps, schema_editor):
    """
    Revierte la migración convirtiendo la FK de vuelta a CharField
    """
    RubroPresupuestal = apps.get_model('presupuestal', 'RubroPresupuestal')
    CentroCostoModel = apps.get_model('centros_costos', 'CentroCostoModel')

    # Mapeo inverso: de nuevo a viejo
    mapeo_inverso = {
        # EICE
        'C_ACU': 'ACU',
        'C_ALC': 'ALC',
        'C_ASE': 'ASE',
        'C_ADM': 'ADM',
        # PÚBLICA
        'ACU': 'ACU',
        'ADM': 'ADM',
    }

    # Procesar todos los rubros que tienen centro_costos_id
    rubros = RubroPresupuestal.objects.exclude(centro_costos__isnull=True)

    for rubro in rubros:
        centro = rubro.centro_costos
        if centro:
            codigo_viejo = mapeo_inverso.get(centro.codigo, centro.codigo)
            rubro.centro_costos = codigo_viejo
            rubro.save(update_fields=['centro_costos'])


class Migration(migrations.Migration):
    dependencies = [
        ('presupuestal', '0033_make_beneficiario_optional_rp'),
        ('centros_costos', '0003_migrar_distribuciones'),
    ]

    operations = [
        # Agregar el nuevo campo como ForeignKey
        migrations.AddField(
            model_name='rubropresupuestal',
            name='centro_costos_new',
            field=models.ForeignKey(
                blank=True,
                help_text='Centro de costos para servicios públicos (solo EICE y solo cuentas finales tipo C)',
                limit_choices_to={'activo': True},
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='rubros_presupuestales',
                to='centros_costos.centrocostomodel',
                verbose_name='Centro de Costos'
            ),
        ),

        # Migrar los datos usando el mapeo
        migrations.RunPython(forward_migrar_centros_costos, reverse_migrar_centros_costos),

        # Eliminar el campo antiguo
        migrations.RemoveField(
            model_name='rubropresupuestal',
            name='centro_costos',
        ),

        # Renombrar el nuevo campo
        migrations.RenameField(
            model_name='rubropresupuestal',
            old_name='centro_costos_new',
            new_name='centro_costos',
        ),
    ]
