"""
CASOS DE USO: Gestión de Catálogos de Nómina
Réplica de: temp_nomina_repo/server/routers.ts -> catalogos

CRUD de catálogos (EPS, AFP, Bancos).
Los use cases de conceptos fueron removidos — ver nota al final del archivo.
"""

from apps.nomina.domain.constants.catalogos import (
    CATALOGO_ARL,
    CATALOGO_BANCOS,
    CATALOGO_CAJAS_COMPENSACION,
    CATALOGO_EPS,
    CATALOGO_FONDOS_CESANTIAS,
    CATALOGO_FONDOS_PENSION,
)
from apps.nomina.infrastructure.models.catalogos import (
    ARL,
    EPS,
    Banco,
    CajaCompensacion,
    FondoCesantias,
    FondoPension,
)
from django.db import transaction

# ============================================
# CATÁLOGOS
# ============================================

class ObtenerEPSUseCase:
    """
    Obtener listado de EPS activas.
    Replica: catalogos.getEPS del repositorio original.
    """
    
    def ejecutar(self) -> list[dict]:
        """Lista las EPS activas"""
        eps_list = EPS.objects.filter(activa=True).order_by('nombre')
        return [
            {
                'id': e.id,
                'codigo': e.codigo,
                'nombre': e.nombre,
                'nit': e.nit,
                'tipo': e.tipo,
            }
            for e in eps_list
        ]


class ObtenerFondosPensionUseCase:
    """
    Obtener listado de Fondos de Pensión activos.
    Replica: catalogos.getFondosPension del repositorio original.
    """
    
    def ejecutar(self) -> list[dict]:
        """Lista los fondos de pensión activos"""
        fondos = FondoPension.objects.filter(activo=True).order_by('nombre')
        return [
            {
                'id': f.id,
                'codigo': f.codigo,
                'nombre': f.nombre,
                'nit': f.nit,
                'tipo': f.tipo,
            }
            for f in fondos
        ]


class ObtenerFondosCesantiasUseCase:
    """
    Obtener listado de Fondos de Cesantías activos.
    Replica: catalogos.getFondosCesantias del repositorio original.
    """
    
    def ejecutar(self) -> list[dict]:
        """Lista los fondos de cesantías activos"""
        fondos = FondoCesantias.objects.filter(activo=True).order_by('nombre')
        return [
            {
                'id': f.id,
                'codigo': f.codigo,
                'nombre': f.nombre,
                'nit': f.nit,
            }
            for f in fondos
        ]


class ObtenerCajasCompensacionUseCase:
    """
    Obtener listado de Cajas de Compensación activas.
    Replica: catalogos.getCajasCompensacion del repositorio original.
    """
    
    def ejecutar(self) -> list[dict]:
        """Lista las cajas de compensación activas"""
        cajas = CajaCompensacion.objects.filter(activa=True).order_by('nombre')
        return [
            {
                'id': c.id,
                'codigo': c.codigo,
                'nombre': c.nombre,
                'nit': c.nit,
                'departamento': c.departamento,
            }
            for c in cajas
        ]


class ObtenerARLUseCase:
    """
    Obtener listado de ARL activas.
    Replica: catalogos.getARL del repositorio original.
    """
    
    def ejecutar(self) -> list[dict]:
        """Lista las ARL activas"""
        arls = ARL.objects.filter(activa=True).order_by('nombre')
        return [
            {
                'id': a.id,
                'codigo': a.codigo,
                'nombre': a.nombre,
                'nit': a.nit,
            }
            for a in arls
        ]


class ObtenerBancosUseCase:
    """
    Obtener listado de Bancos activos.
    Replica: catalogos.getBancos del repositorio original.
    """
    
    def ejecutar(self) -> list[dict]:
        """Lista los bancos activos"""
        bancos = Banco.objects.filter(activo=True).order_by('nombre')
        return [
            {
                'id': b.id,
                'codigo': b.codigo,
                'nombre': b.nombre,
                'codigo_ach': b.codigo_ach,
            }
            for b in bancos
        ]


class SeedCatalogosUseCase:
    """
    Poblar los catálogos con datos iniciales.
    Replica: catalogos.seedCatalogs del repositorio original.
    """
    
    @transaction.atomic
    def ejecutar(self) -> dict:
        """Crea los registros iniciales de catálogos"""
        contadores = {
            'eps': 0,
            'fondos_pension': 0,
            'fondos_cesantias': 0,
            'cajas_compensacion': 0,
            'arl': 0,
            'bancos': 0,
        }
        
        # EPS
        for eps_data in CATALOGO_EPS:
            _, created = EPS.objects.get_or_create(
                codigo=eps_data.codigo,
                defaults={
                    'nombre': eps_data.nombre,
                    'nit': '',
                    'tipo': 'contributivo',
                    'activa': True,
                }
            )
            if created:
                contadores['eps'] += 1
        
        # Fondos de Pensión
        for fondo_data in CATALOGO_FONDOS_PENSION:
            _, created = FondoPension.objects.get_or_create(
                codigo=fondo_data.codigo,
                defaults={
                    'nombre': fondo_data.nombre,
                    'nit': '',
                    'tipo': 'privado',
                    'activo': True,
                }
            )
            if created:
                contadores['fondos_pension'] += 1
        
        # Fondos de Cesantías
        for fondo_data in CATALOGO_FONDOS_CESANTIAS:
            _, created = FondoCesantias.objects.get_or_create(
                codigo=fondo_data.codigo,
                defaults={
                    'nombre': fondo_data.nombre,
                    'nit': '',
                    'activo': True,
                }
            )
            if created:
                contadores['fondos_cesantias'] += 1
        
        # Cajas de Compensación
        for caja_data in CATALOGO_CAJAS_COMPENSACION:
            _, created = CajaCompensacion.objects.get_or_create(
                codigo=caja_data.codigo,
                defaults={
                    'nombre': caja_data.nombre,
                    'nit': '',
                    'departamento': '',
                    'activa': True,
                }
            )
            if created:
                contadores['cajas_compensacion'] += 1
        
        # ARL
        for arl_data in CATALOGO_ARL:
            _, created = ARL.objects.get_or_create(
                codigo=arl_data.codigo,
                defaults={
                    'nombre': arl_data.nombre,
                    'nit': '',
                    'activa': True,
                }
            )
            if created:
                contadores['arl'] += 1
        
        # Bancos
        for banco_data in CATALOGO_BANCOS:
            _, created = Banco.objects.get_or_create(
                codigo=banco_data.codigo,
                defaults={
                    'nombre': banco_data.nombre,
                    'codigo_ach': '',
                    'activo': True,
                }
            )
            if created:
                contadores['bancos'] += 1
        
        return contadores
