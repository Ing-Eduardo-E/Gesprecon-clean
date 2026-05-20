"""
Use Case: Crear Rubro Presupuestal
Responsabilidad: Validar y crear un nuevo rubro presupuestal
"""
from typing import Dict, Any, Optional
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils import timezone
import logging

from ....domain.entities.rubro_entity import RubroPresupuestalEntity
from ....domain.interfaces.rubro_repository import IRubroPresupuestalRepository
from ....domain.value_objects.tipos_presupuestales import TipoCuenta

logger = logging.getLogger(__name__)


class CrearRubroUseCase:
    """
    Use Case para crear un nuevo rubro presupuestal
    Valida reglas de negocio antes de la creación
    """

    def __init__(self, repository: IRubroPresupuestalRepository):
        self.repository = repository

    def execute(self, data: Dict[str, Any]) -> RubroPresupuestalEntity:
        """
        Ejecuta el caso de uso de crear rubro

        Args:
            data: Diccionario con los datos del rubro a crear

        Returns:
            RubroPresupuestalEntity: Entidad del rubro creado

        Raises:
            ValidationError: Si los datos no cumplen las reglas de negocio
        """
        # 1. Validar que no exista el código
        if self.repository.existe_codigo(
            data['empresa_id'],
            data['vigencia'],
            data['codigo_completo']
        ):
            raise ValidationError(
                f"Ya existe un rubro con el código {data['codigo_completo']} "
                f"para la empresa y vigencia especificadas"
            )

        # 2. Validar que cuentas tipo C tengan valor en borrador
        # EXCEPCIÓN: Si es creado_post_aprobacion=True, permitir valor 0
        if data.get('tipo') == TipoCuenta.CUENTA_FINAL:
            presupuesto_aprobado = data.get('presupuesto_aprobado', False)
            creado_post_aprobacion = data.get('creado_post_aprobacion', False)
            
            logger.info(f"🔍 VALIDACIÓN RUBRO UseCase - presupuesto_aprobado: {presupuesto_aprobado}, "
                       f"creado_post_aprobacion: {creado_post_aprobacion}")
            
            if not presupuesto_aprobado and not creado_post_aprobacion:
                # En borrador Y sin flag post-aprobación, cuentas tipo C deben tener valor
                presupuesto_inicial = data.get('presupuesto_inicial')
                if presupuesto_inicial is None or Decimal(str(presupuesto_inicial)) == Decimal('0'):
                    raise ValidationError(
                        "Las cuentas tipo C (finales) deben tener un presupuesto inicial "
                        "mayor a 0 cuando el presupuesto está en borrador"
                    )
            else:
                logger.info(f"✅ PERMITIENDO VALOR 0 en UseCase - modo post-aprobación activo")

        # 3. Validar centro de costos solo para cuentas tipo C
        if data.get('centro_costos') and data.get('tipo') != TipoCuenta.CUENTA_FINAL:
            raise ValidationError(
                "El centro de costos solo puede asignarse a cuentas finales (tipo C)"
            )

        # 3.1. Validar campos contables obligatorios para cuentas tipo C
        if data.get('tipo') == TipoCuenta.CUENTA_FINAL:
            campos_faltantes = []
            
            contabilidad_1 = data.get('contabilidad_1')
            if not contabilidad_1 or str(contabilidad_1).strip() == '':
                campos_faltantes.append('contabilidad_1')
            
            contabilidad_2 = data.get('contabilidad_2')
            if not contabilidad_2 or str(contabilidad_2).strip() == '':
                campos_faltantes.append('contabilidad_2')
            
            contraloria = data.get('contraloria')
            if not contraloria or str(contraloria).strip() == '':
                campos_faltantes.append('contraloria')
            
            if campos_faltantes:
                raise ValidationError(
                    f"Las cuentas tipo C requieren los siguientes campos contables: "
                    f"{', '.join(campos_faltantes)}"
                )

        # 3.5. Crear rubros padres si se solicita
        if data.get('crear_padres', False):
            self._crear_padres_auxiliares(
                codigo=data['codigo_completo'],
                empresa_id=data['empresa_id'],
                vigencia=data['vigencia'],
                tipo_presupuesto=data['tipo_presupuesto'],
                presupuesto_aprobado=data.get('presupuesto_aprobado', False),
                created_by=data.get('created_by', 'system')
            )

        # 4. Crear entidad de dominio
        # Calcular CUIPO automáticamente (código sin puntos)
        cuipo = data['codigo_completo'].replace('.', '')
        
        # 🔍 LOG: Verificar campos contables recibidos
        logger.info(f"📥 CREANDO RUBRO - Datos recibidos:")
        logger.info(f"  Código: {data['codigo_completo']}")
        logger.info(f"  Nombre: {data['nombre_cuenta']}")
        logger.info(f"  Tipo: {data['tipo']}")
        logger.info(f"  Campos contables:")
        logger.info(f"    - contabilidad_1: {data.get('contabilidad_1')} (tipo: {type(data.get('contabilidad_1'))})")
        logger.info(f"    - contabilidad_2: {data.get('contabilidad_2')} (tipo: {type(data.get('contabilidad_2'))})")
        logger.info(f"    - contraloria: {data.get('contraloria')} (tipo: {type(data.get('contraloria'))})")
        logger.info(f"    - cuipo: {cuipo}")
        
        entity = RubroPresupuestalEntity(
            id=None,
            empresa_id=data['empresa_id'],
            vigencia=data['vigencia'],
            codigo_completo=data['codigo_completo'],
            nivel=data['nivel'],
            tipo=data['tipo'],
            nombre_cuenta=data['nombre_cuenta'],
            definicion=data.get('definicion'),
            soporte_legal=data.get('soporte_legal'),
            tipo_presupuesto=data['tipo_presupuesto'],
            centro_costos=data.get('centro_costos'),
            cuipo=cuipo,
            contabilidad_1=data.get('contabilidad_1'),
            contabilidad_2=data.get('contabilidad_2'),
            contraloria=data.get('contraloria'),
            presupuesto_inicial=data.get('presupuesto_inicial'),
            presupuesto_actual=data.get('presupuesto_actual', Decimal('0.00')),
            ejecutado=Decimal('0.00'),
            disponible=Decimal('0.00'),
            presupuesto_aprobado=data.get('presupuesto_aprobado', False),
            creado_post_aprobacion=data.get('creado_post_aprobacion', False),
            activo=True,
            created_at=timezone.now(),
            updated_at=timezone.now(),
            created_by=data.get('created_by', 'system'),
        )

        # 5. Calcular disponible
        entity.actualizar_disponible()

        # 6. Persistir usando el repositorio
        rubro_creado = self.repository.crear(entity)

        return rubro_creado

    def _buscar_en_catalogo(
        self,
        empresa_id: int,
        tipo_presupuesto: str,
        codigo: str
    ) -> Optional[Dict[str, Any]]:
        """
        Busca un código en el catálogo presupuestal correspondiente

        Args:
            empresa_id: ID de la empresa para determinar tipo (PUBLICA/EICE)
            tipo_presupuesto: INGRESO o GASTO
            codigo: Código presupuestal a buscar

        Returns:
            Dict con datos del catálogo o None si no se encuentra
            {codigo_completo, nivel, tipo, nombre_cuenta}
        """
        from apps.comun.models.empresa import Empresa, TipoEmpresa
        from ....infrastructure.models.catalogos_presupuestales import (
            CatalogoCCPETIngresos,
            CatalogoCCPETGastos,
            CatalogoEICEIngresos,
            CatalogoEICEGastos,
        )

        try:
            # Obtener empresa para conocer su tipo
            empresa = Empresa.objects.get(id=empresa_id)
            tipo_empresa = empresa.tipo

            # Determinar el modelo de catálogo correcto
            modelo_catalogo = None

            if tipo_empresa == TipoEmpresa.PUBLICA:
                if tipo_presupuesto == 'INGRESO':
                    modelo_catalogo = CatalogoCCPETIngresos
                else:  # GASTO
                    modelo_catalogo = CatalogoCCPETGastos
            elif tipo_empresa == TipoEmpresa.EICE:
                if tipo_presupuesto == 'INGRESO':
                    modelo_catalogo = CatalogoEICEIngresos
                else:  # GASTO
                    modelo_catalogo = CatalogoEICEGastos

            if not modelo_catalogo:
                logger.warning(f"Tipo de empresa no reconocido: {tipo_empresa}")
                return None

            # Buscar el código en el catálogo
            catalogo = modelo_catalogo.objects.get(codigo_completo=codigo.strip())

            return {
                'codigo_completo': catalogo.codigo_completo,
                'nivel': catalogo.nivel,
                'tipo': catalogo.tipo,
                'nombre_cuenta': catalogo.nombre_cuenta,
            }

        except Empresa.DoesNotExist:
            logger.error(f"Empresa {empresa_id} no encontrada")
            return None
        except modelo_catalogo.DoesNotExist:
            logger.debug(f"Código {codigo} no encontrado en catálogo")
            return None
        except Exception as e:
            logger.error(f"Error buscando código {codigo} en catálogo: {str(e)}")
            return None

    def _crear_padres_auxiliares(
        self,
        codigo: str,
        empresa_id: int,
        vigencia: int,
        tipo_presupuesto: str,
        presupuesto_aprobado: bool,
        created_by: str
    ) -> None:
        """
        Crea rubros padres auxiliares si no existen, usando datos del catálogo

        Ejemplo: Para "1.1.02.06.006" crea "1", "1.1", "1.1.02", "1.1.02.06"
        con sus nombres, niveles y tipos reales del catálogo presupuestal

        Args:
            codigo: Código del rubro a crear (ejemplo: "1.1.02.06.006")
            empresa_id: ID de la empresa
            vigencia: Año de la vigencia fiscal
            tipo_presupuesto: INGRESO o GASTO
            presupuesto_aprobado: Si el presupuesto está aprobado
            created_by: Email del usuario que crea
        """
        partes_codigo = codigo.split('.')

        if len(partes_codigo) <= 1:
            return  # No hay padres para códigos de nivel 1

        logger.info(f"Creando rubros padres para código {codigo}")

        for i in range(1, len(partes_codigo)):
            codigo_padre = '.'.join(partes_codigo[:i])

            # Verificar si el padre ya existe
            if self.repository.existe_codigo(empresa_id, vigencia, codigo_padre):
                logger.debug(f"Padre {codigo_padre} ya existe, saltando")
                continue

            # Buscar datos del padre en el catálogo
            datos_catalogo = self._buscar_en_catalogo(
                empresa_id=empresa_id,
                tipo_presupuesto=tipo_presupuesto,
                codigo=codigo_padre
            )

            # Preparar datos para crear el rubro padre
            if datos_catalogo:
                # Usar datos del catálogo
                nombre_cuenta = datos_catalogo['nombre_cuenta']
                nivel = datos_catalogo['nivel']
                tipo = datos_catalogo['tipo']
                logger.info(
                    f"Creando padre {codigo_padre} con datos del catálogo: "
                    f"{nombre_cuenta} (Nivel {nivel}, Tipo {tipo})"
                )
            else:
                # Usar datos genéricos si no se encuentra en catálogo
                nombre_cuenta = f"Cuenta {codigo_padre}"
                nivel = i
                tipo = TipoCuenta.AUXILIAR
                logger.warning(
                    f"Código {codigo_padre} no encontrado en catálogo, "
                    f"creando con nombre genérico"
                )

            # Crear entidad para el padre
            entity_padre = RubroPresupuestalEntity(
                id=None,
                empresa_id=empresa_id,
                vigencia=vigencia,
                codigo_completo=codigo_padre,
                nivel=nivel,
                tipo=tipo,
                nombre_cuenta=nombre_cuenta,
                definicion=f"Rubro padre generado automáticamente",
                soporte_legal=None,
                tipo_presupuesto=tipo_presupuesto,
                centro_costos=None,
                presupuesto_inicial=Decimal('0'),
                presupuesto_actual=Decimal('0'),
                ejecutado=Decimal('0'),
                disponible=Decimal('0'),
                presupuesto_aprobado=presupuesto_aprobado,
                creado_post_aprobacion=False,
                activo=True,
                created_at=timezone.now(),
                updated_at=timezone.now(),
                created_by=created_by,
            )

            # Persistir el padre
            self.repository.crear(entity_padre)
            logger.info(f"Rubro padre {codigo_padre} creado exitosamente")
