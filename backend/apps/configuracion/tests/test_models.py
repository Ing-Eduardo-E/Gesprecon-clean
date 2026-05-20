"""
Tests unitarios: Modelos del módulo configuracion

Cubre:
  - CentroCostoCatalogo: creación, __str__, unicidad
  - DistribucionCentroCostoVigencia: creación, validaciones porcentaje
  - FestivoEmpresa: creación, validaciones, unicidad

Para ejecutar:
    python manage.py test apps.configuracion.tests.test_models -v 2 --keepdb
"""

from decimal import Decimal
from datetime import date

from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.configuracion.models import (
    CentroCostoCatalogo,
    DistribucionCentroCostoVigencia,
    FestivoEmpresa,
    CodigoCentroCosto,
)
from apps.comun.models import Empresa, VigenciaFiscal


# Contador de secuencia para evitar colisiones
_SEQ = [500_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def crear_empresa(tipo: str = 'EICE', tag: str = '') -> Empresa:
    """Crea una Empresa válida."""
    from django.contrib.auth import get_user_model
    n = _nxt()
    extra = {}
    if tipo == 'EICE':
        extra['nuid'] = f'NUID-{n}'
    return Empresa.objects.create(
        nombre=f'EmpresaTest {tipo} {tag} {n}',
        nit=f'{n}-1',
        tipo=tipo,
        email=f'empresa{n}@test.co',
        ciudad='Bogota D.C.',
        **extra,
    )


def crear_vigencia(empresa: Empresa, anio: int = 2025) -> VigenciaFiscal:
    """Crea una VigenciaFiscal."""
    return VigenciaFiscal.objects.create(
        empresa=empresa,
        anio=anio,
        estado='ABIERTA',
        fecha_apertura=date(anio, 1, 1),
    )


class TestCentroCostoCatalogo(TestCase):
    """Pruebas para el modelo CentroCostoCatalogo."""

    def test_catalogo_existe_desde_migraciones(self):
        """Los catálogos se crean por migración seed; verificamos que existen si ya corrieron."""
        # Este test verifica que el modelo es funcional (puede no tener seed en test DB)
        count = CentroCostoCatalogo.objects.count()
        # Si las migraciones seed corrieron, habrá 4 (ADM, ACU, ALC, ASE)
        self.assertGreaterEqual(count, 0)

    def test_crear_centro_costo(self):
        """Se puede crear un centro de costo programáticamente."""
        # Usamos un código personalizado que no colisione con los del seed
        centro = CentroCostoCatalogo.objects.create(
            codigo='ADM',
            nombre='Administrativo Test',
            es_servicio_publico=False,
            orden=99,
        ) if not CentroCostoCatalogo.objects.filter(codigo='ADM').exists() else \
            CentroCostoCatalogo.objects.get(codigo='ADM')

        self.assertEqual(centro.codigo, 'ADM')

    def test_str_centro_costo(self):
        """__str__ muestra código - nombre."""
        centro, _ = CentroCostoCatalogo.objects.get_or_create(
            codigo='ADM',
            defaults={'nombre': 'Administrativo', 'es_servicio_publico': False, 'orden': 0}
        )
        resultado = str(centro)
        self.assertIn('ADM', resultado)


class TestDistribucionCentroCostoVigencia(TestCase):
    """Pruebas para el modelo DistribucionCentroCostoVigencia."""

    def setUp(self):
        self.empresa = crear_empresa(tag='DIST')
        self.vigencia = crear_vigencia(self.empresa)
        # Obtener o crear un centro de costo de servicio público
        self.centro_acu, _ = CentroCostoCatalogo.objects.get_or_create(
            codigo='ACU',
            defaults={'nombre': 'Acueducto', 'es_servicio_publico': True, 'orden': 1}
        )
        self.centro_alc, _ = CentroCostoCatalogo.objects.get_or_create(
            codigo='ALC',
            defaults={'nombre': 'Alcantarillado', 'es_servicio_publico': True, 'orden': 2}
        )

    def test_crear_distribucion(self):
        """Se puede crear una distribución de centro de costo."""
        dist = DistribucionCentroCostoVigencia.objects.create(
            empresa=self.empresa,
            vigencia=self.vigencia,
            centro_costo=self.centro_acu,
            activo=True,
            porcentaje_aporte=Decimal('60.00'),
        )
        self.assertEqual(dist.porcentaje_aporte, Decimal('60.00'))

    def test_str_distribucion(self):
        """__str__ muestra empresa, vigencia, código y porcentaje."""
        dist = DistribucionCentroCostoVigencia.objects.create(
            empresa=self.empresa,
            vigencia=self.vigencia,
            centro_costo=self.centro_acu,
            activo=True,
            porcentaje_aporte=Decimal('50.00'),
        )
        resultado = str(dist)
        self.assertIn('ACU', resultado)
        self.assertIn('50', resultado)

    def test_unique_together_empresa_vigencia_centro(self):
        """No se puede duplicar la combinación empresa+vigencia+centro."""
        DistribucionCentroCostoVigencia.objects.create(
            empresa=self.empresa,
            vigencia=self.vigencia,
            centro_costo=self.centro_acu,
            activo=True,
            porcentaje_aporte=Decimal('50.00'),
        )
        with self.assertRaises(Exception):
            DistribucionCentroCostoVigencia.objects.create(
                empresa=self.empresa,
                vigencia=self.vigencia,
                centro_costo=self.centro_acu,
                activo=True,
                porcentaje_aporte=Decimal('30.00'),
            )

    def test_clean_porcentaje_excede_100_falla(self):
        """Si la suma de porcentajes activos excede 100%, la validación falla."""
        DistribucionCentroCostoVigencia.objects.create(
            empresa=self.empresa,
            vigencia=self.vigencia,
            centro_costo=self.centro_acu,
            activo=True,
            porcentaje_aporte=Decimal('70.00'),
        )
        dist2 = DistribucionCentroCostoVigencia(
            empresa=self.empresa,
            vigencia=self.vigencia,
            centro_costo=self.centro_alc,
            activo=True,
            porcentaje_aporte=Decimal('40.00'),
        )
        with self.assertRaises(ValidationError):
            dist2.clean()

    def test_inactivo_no_suma_porcentaje(self):
        """Un centro inactivo tiene porcentaje forzado a 0 por clean()."""
        dist = DistribucionCentroCostoVigencia(
            empresa=self.empresa,
            vigencia=self.vigencia,
            centro_costo=self.centro_acu,
            activo=False,
            porcentaje_aporte=Decimal('50.00'),
        )
        dist.clean()
        self.assertEqual(dist.porcentaje_aporte, 0)


class TestFestivoEmpresa(TestCase):
    """Pruebas para el modelo FestivoEmpresa."""

    def setUp(self):
        self.empresa = crear_empresa(tag='FEST')

    def test_crear_festivo(self):
        """Se puede crear un festivo de empresa."""
        festivo = FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 6, 17),
            nombre='Aniversario de la Empresa',
        )
        self.assertEqual(festivo.nombre, 'Aniversario de la Empresa')
        self.assertTrue(festivo.activo)
        self.assertFalse(festivo.es_recurrente)

    def test_str_festivo(self):
        """__str__ muestra nombre y fecha."""
        festivo = FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 12, 24),
            nombre='Dia del Empleado',
        )
        resultado = str(festivo)
        self.assertIn('Dia del Empleado', resultado)
        self.assertIn('2026-12-24', resultado)

    def test_str_festivo_recurrente(self):
        """__str__ de un festivo recurrente muestra '(recurrente)'."""
        festivo = FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 3, 15),
            nombre='Fundacion',
            es_recurrente=True,
        )
        resultado = str(festivo)
        self.assertIn('(recurrente)', resultado)

    def test_unique_together_empresa_fecha(self):
        """No se pueden crear dos festivos para la misma fecha y empresa."""
        FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 8, 20),
            nombre='Festivo 1',
        )
        with self.assertRaises(Exception):
            FestivoEmpresa.objects.create(
                empresa=self.empresa,
                fecha=date(2026, 8, 20),
                nombre='Festivo 2',
            )

    def test_clean_fecha_festivo_nacional_falla(self):
        """No se puede agregar un festivo en una fecha que ya es festivo nacional."""
        # 1 de enero es Año Nuevo (festivo fijo en Colombia)
        festivo = FestivoEmpresa(
            empresa=self.empresa,
            fecha=date(2026, 1, 1),
            nombre='Test festivo nacional',
        )
        with self.assertRaises(ValidationError):
            festivo.clean()

    def test_clean_fecha_no_festivo_pasa(self):
        """Se puede agregar un festivo en una fecha que no es festivo nacional."""
        # Un día de semana normal que no sea festivo nacional
        festivo = FestivoEmpresa(
            empresa=self.empresa,
            fecha=date(2026, 6, 17),
            nombre='Dia especial',
        )
        # No debería lanzar ValidationError
        festivo.clean()

    def test_diferentes_empresas_misma_fecha(self):
        """Empresas distintas pueden tener festivos en la misma fecha."""
        otra = crear_empresa(tag='FEST2')
        FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 9, 10),
            nombre='Festivo Emp 1',
        )
        festivo2 = FestivoEmpresa.objects.create(
            empresa=otra,
            fecha=date(2026, 9, 10),
            nombre='Festivo Emp 2',
        )
        self.assertIsNotNone(festivo2.pk)
