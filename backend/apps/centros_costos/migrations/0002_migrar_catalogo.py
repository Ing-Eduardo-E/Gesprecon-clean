# Generated migration: Migración de datos del catálogo de centros de costos

from django.db import migrations


def forward_migrar_catalogo(apps, schema_editor):
    """
    Migra datos de configuracion.CentroCostoCatalogo a centros_costos.CentroCostoModel

    Estructura:
    - Tipo EICE: C_ADM, C_ACU, C_ALC, C_ASE (equivalentes a ADM, ACU, ALC, ASE)
    - Tipo ALCALDIA: ADM, ACU
    - Tipo PERSONERIA: ADM, ACU
    - Tipos SGP: S_EDU, S_SAL, S_AGO (creados como nuevos)
    - Tipos SGR: R_MIN, R_HID (creados como nuevos)
    """
    # Obtener los modelos usando apps para evitar importar directamente
    CentroCostoCatalogo = apps.get_model('configuracion', 'CentroCostoCatalogo')
    DistribucionCentroCostoVigencia = apps.get_model('configuracion', 'DistribucionCentroCostoVigencia')
    CentroCostoModel = apps.get_model('centros_costos', 'CentroCostoModel')

    # ============================
    # 1. Migrar datos existentes de CentroCostoCatalogo
    # ============================
    registros_catalogo = CentroCostoCatalogo.objects.all()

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

    # Definiciones de centros de costos por tipo de entidad
    # Basado en los nombres del catálogo original
    nombres_centros = {
        'ADM': 'Administración',
        'ACU': 'Autónomo',
        'ALC': 'Alcantarillado',
        'ASE': 'Aseo',
    }

    for tipo_entidad in ['EICE', 'ALCALDIA', 'PERSONERIA']:
        for codigo_viejo, codigo_nuevo in mapeo_codigos.get(tipo_entidad, {}).items():
            # Buscar registro en el catálogo original
            registro = registros_catalogo.filter(codigo=codigo_viejo).first()

            # Obtener nombre y descripción del registro original
            if registro:
                nombre = registro.nombre
                descripcion = registro.descripcion
                orden = registro.orden
                activo = registro.activo
            else:
                # Valores por defecto si no existe en catálogo original
                nombre = nombres_centros.get(codigo_viejo, codigo_viejo)
                descripcion = ''
                orden = 0
                activo = True

            # Verificar si ya existe
            if CentroCostoModel.objects.filter(
                tipo_entidad=tipo_entidad,
                codigo=codigo_nuevo
            ).exists():
                continue

            # Crear registro en el nuevo modelo
            CentroCostoModel.objects.create(
                tipo_entidad=tipo_entidad,
                codigo=codigo_nuevo,
                nombre=nombre,
                descripcion=descripcion,
                orden=orden,
                activo=activo
            )

    # ============================
    # 2. Crear códigos SGP (nuevos en el sistema)
    # ============================

    # SGP - Sector Salud
    if not CentroCostoModel.objects.filter(
        tipo_entidad='SGP_SALUD',
        codigo='S_SAL'
    ).exists():
        CentroCostoModel.objects.create(
            tipo_entidad='SGP_SALUD',
            codigo='S_SAL',
            nombre='Salud',
            descripcion='Sector Salud - Sistema General de Participaciones',
            orden=10,
            activo=True
        )

    # SGP - Sector Educación
    if not CentroCostoModel.objects.filter(
        tipo_entidad='SGP_EDUCACION',
        codigo='S_EDU'
    ).exists():
        CentroCostoModel.objects.create(
            tipo_entidad='SGP_EDUCACION',
            codigo='S_EDU',
            nombre='Educación',
            descripcion='Sector Educación - Sistema General de Participaciones',
            orden=20,
            activo=True
        )

    # SGP - Agua y Saneamiento
    if not CentroCostoModel.objects.filter(
        tipo_entidad='SGP_AGO',
        codigo='S_AGO'
    ).exists():
        CentroCostoModel.objects.create(
            tipo_entidad='SGP_AGO',
            codigo='S_AGO',
            nombre='Agua y Saneamiento',
            descripcion='Agua Potable y Saneamiento Básico - Sistema General de Participaciones',
            orden=30,
            activo=True
        )

    # ============================
    # 3. Crear códigos SGR (nuevos en el sistema)
    # ============================

    # SGR - Sector Minería
    if not CentroCostoModel.objects.filter(
        tipo_entidad='SGR_MINERIA',
        codigo='R_MIN'
    ).exists():
        CentroCostoModel.objects.create(
            tipo_entidad='SGR_MINERIA',
            codigo='R_MIN',
            nombre='Minería',
            descripcion='Sector Minería - Sistema General de Regalías',
            orden=10,
            activo=True
        )

    # SGR - Sector Hidrocarburos
    if not CentroCostoModel.objects.filter(
        tipo_entidad='SGR_HIDROCARBUROS',
        codigo='R_HID'
    ).exists():
        CentroCostoModel.objects.create(
            tipo_entidad='SGR_HIDROCARBUROS',
            codigo='R_HID',
            nombre='Hidrocarburos',
            descripcion='Sector Hidrocarburos - Sistema General de Regalías',
            orden=20,
            activo=True
        )


def reverse_migrar_catalogo(apps, schema_editor):
    """
    Revierte la migración eliminando los datos creados
    """
    CentroCostoModel = apps.get_model('centros_costos', 'CentroCostoModel')
    # Eliminar todos los registros creados por esta migración
    CentroCostoModel.objects.filter(
        tipo_entidad__in=['EICE', 'ALCALDIA', 'PERSONERIA',
                          'SGP_SALUD', 'SGP_EDUCACION', 'SGP_AGO',
                          'SGR_MINERIA', 'SGR_HIDROCARBUROS']
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('centros_costos', '0001_initial'),
        ('configuracion', '0001_initial'),  # Asegura que la tabla origen existe
    ]

    operations = [
        migrations.RunPython(forward_migrar_catalogo, reverse_migrar_catalogo),
    ]
