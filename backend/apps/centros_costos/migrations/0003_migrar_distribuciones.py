# Generated migration: Migración de datos de distribuciones de centros de costos

from django.db import migrations


def forward_migrar_distribuciones(apps, schema_editor):
    """
    Migra datos de:
    1. configuracion.DistribucionCentroCostoVigencia
    2. nomina.ProrrateoCentroCostos (si existe - ahora está en centros_costos)

    a: centros_costos.DistribucionCentroCostosModel
    """
    # Obtener los modelos usando apps para evitar importar directamente
    DistribucionCentroCostoVigencia = apps.get_model('configuracion', 'DistribucionCentroCostoVigencia')
    DistribucionCentroCostosModel = apps.get_model('centros_costos', 'DistribucionCentroCostosModel')
    CentroCostoModel = apps.get_model('centros_costos', 'CentroCostoModel')
    VigenciaFiscal = apps.get_model('comun', 'VigenciaFiscal')

    # Intentar obtener el modelo ProrrateoCentroCostos de nomina si existe
    # Nota: Este modelo fue movido a centros_costos, por lo que esta parte
    # de la migración ya no es necesaria
    ProrrateoCentroCostos = None
    try:
        ProrrateoCentroCostos = apps.get_model('nomina', 'ProrrateoCentroCostos')
    except LookupError:
        # El modelo ya no existe en nomina, esto es correcto
        pass

    # ============================
    # 1. Migrar DistribucionCentroCostoVigencia
    # ============================

    # Obtener todas las distribuciones de configuracion
    distribuciones_viejas = DistribucionCentroCostoVigencia.objects.select_related(
        'empresa', 'vigencia', 'centro_costo'
    ).all()

    # Diccionario de mapeo de códigos antiguos a nuevos por tipo de entidad
    mapeo_codigos = {
        'EICE': {
            'ADM': 'C_ADM',
            'ACU': 'C_ACU',
            'ALC': 'C_ALC',
            'ASE': 'C_ASE',
        },
        'ALCALDIA': {
            'ADM': 'ADM',
            'ACU': 'ACU',
        },
        'PERSONERIA': {
            'ADM': 'ADM',
            'ACU': 'ACU',
        }
    }

    # Mapeo de TipoEmpresa a TipoEntidad de centros de costos
    # Nota: Empresa.tipo puede ser 'EICE' o 'PUBLICA'
    # Para empresas PUBLICA, asumimos ALCALDIA por defecto
    mapeo_tipo_empresa_a_tipo_entidad = {
        'EICE': 'EICE',
        'PUBLICA': 'ALCALDIA',  # Por defecto, empresas públicas son Alcaldía
    }

    for dist_vieja in distribuciones_viejas:
        # Determinar el tipo de entidad según la empresa
        empresa_tipo = getattr(dist_vieja.empresa, 'tipo', 'PUBLICA')

        # Mapear tipo de empresa a TipoEntidad de centros de costos
        tipo_entidad = mapeo_tipo_empresa_a_tipo_entidad.get(empresa_tipo, 'EICE')

        # Obtener el código viejo del centro de costos
        codigo_viejo = dist_vieja.centro_costo.codigo

        # Obtener el código nuevo según el tipo de entidad
        mapeo = mapeo_codigos.get(tipo_entidad, {})
        codigo_nuevo = mapeo.get(codigo_viejo, codigo_viejo)

        # Buscar el centro de costos en el nuevo modelo
        try:
            centro_costo_nuevo = CentroCostoModel.objects.get(
                tipo_entidad=tipo_entidad,
                codigo=codigo_nuevo
            )
        except CentroCostoModel.DoesNotExist:
            # Si no existe el centro de costos, saltar este registro
            continue

        # Verificar si ya existe una distribución igual
        if DistribucionCentroCostosModel.objects.filter(
            empresa=dist_vieja.empresa,
            vigencia=dist_vieja.vigencia,
            centro_costo=centro_costo_nuevo
        ).exists():
            continue

        # Crear la nueva distribución
        DistribucionCentroCostosModel.objects.create(
            empresa=dist_vieja.empresa,
            vigencia=dist_vieja.vigencia,
            centro_costo=centro_costo_nuevo,
            porcentaje=dist_vieja.porcentaje_aporte,
            activo=dist_vieja.activo
        )

    # ============================
    # 2. Migrar ProrrateoCentroCostos a DistribucionCentroCostosModel
    # ============================

    # Solo migrar si el modelo ProrrateoCentroCostos existe
    # Nota: Este modelo fue movido a centros_costos, por lo que esta parte
    # de la migración ya no es necesaria para nuevas instalaciones
    if ProrrateoCentroCostos is not None:
        # Obtener todos los prorrateos de nomina
        prorrateos = ProrrateoCentroCostos.objects.select_related('empresa').all()

        # Mapeo de campos de ProrrateoCentroCostos a códigos de centros de costos
        mapeo_prorrateo = {
            'porcentaje_acueducto': 'C_ACU',
            'porcentaje_alcantarillado': 'C_ALC',
            'porcentaje_aseo': 'C_ASE',
            'porcentaje_administrativo': 'C_ADM',
        }

        for prorrateo in prorrateos:
            empresa = prorrateo.empresa

            # Determinar la vigencia actual de la empresa
            # Como ProrrateoCentroCostos no tiene vigencia, usamos la vigencia activa de la empresa
            vigencia = VigenciaFiscal.objects.filter(
                empresa=empresa,
                activa=True
            ).first()

            if not vigencia:
                # Si no hay vigencia activa, buscar la última
                vigencia = VigenciaFiscal.objects.filter(
                    empresa=empresa
                ).order_by('-anio').first()

            if not vigencia:
                # Si no hay vigencia, no se puede migrar
                continue

            # Migrar cada porcentaje
            for campo_prorrateo, codigo_cc in mapeo_prorrateo.items():
                # Obtener el valor del porcentaje
                valor = getattr(prorrateo, campo_prorrateo, None)

                # Si el porcentaje es 0 o None, no crear registro
                if not valor or valor == 0:
                    continue

                # Buscar el centro de costos
                try:
                    centro_costo = CentroCostoModel.objects.get(
                        tipo_entidad='EICE',
                        codigo=codigo_cc
                    )
                except CentroCostoModel.DoesNotExist:
                    continue

                # Verificar si ya existe una distribución igual
                if DistribucionCentroCostosModel.objects.filter(
                    empresa=empresa,
                    vigencia=vigencia,
                    centro_costo=centro_costo
                ).exists():
                    continue

                # Crear la nueva distribución
                DistribucionCentroCostosModel.objects.create(
                    empresa=empresa,
                    vigencia=vigencia,
                    centro_costo=centro_costo,
                    porcentaje=valor,
                    activo=True
                )


def reverse_migrar_distribuciones(apps, schema_editor):
    """
    Revierte la migración eliminando los datos creados

    Nota: Esta reversión elimina TODAS las distribuciones migradas,
    no puede distinguir entre las que venían de DistribucionCentroCostoVigencia
    y las que venían de ProrrateoCentroCostos.
    """
    DistribucionCentroCostosModel = apps.get_model('centros_costos', 'DistribucionCentroCostosModel')
    # Eliminar todos los registros creados por esta migración
    # Nota: Esto eliminará TODAS las distribuciones en la tabla
    DistribucionCentroCostosModel.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ('centros_costos', '0002_migrar_catalogo'),
        ('configuracion', '0001_initial'),
        ('comun', '0006_eice_centro_costos_prorrateo'),
    ]

    operations = [
        migrations.RunPython(forward_migrar_distribuciones, reverse_migrar_distribuciones),
    ]
