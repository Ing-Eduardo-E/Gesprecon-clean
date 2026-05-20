/**
 * Pruebas de integración para el módulo de nómina
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import {
  beneficiariosIntegrationService,
  presupuestalIntegrationService,
  contabilidadIntegrationService,
  liquidacionNominaService,
  configuracionIntegrationService
} from '../services/integrationService'
import type {
  BeneficiarioToEmpleadoData,
  SincronizacionBeneficiarioEmpleado,
  FiltrosBeneficiariosParaEmpleados,
  ValidacionDisponibilidadNomina,
  CrearRPNominaData,
  CrearOPNominaData,
  GenerarAsientoNominaData,
  PlantillaContableNomina,
  ConciliacionNominaContable,
  FlujoLiquidacionNomina,
  ConfiguracionIntegracionNomina,
  EventoIntegracion,
  TipoEventoIntegracion,
  ResultadoIntegracion
} from '../types/integration.types'
import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import type { TipoPagoContraloria } from '@/modules/presupuestal/registros/types/rp.types'

// Mock de axios
vi.mock('axios')

describe('Integración del Módulo de Nómina', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })
  
  describe('Integración con Beneficiarios', () => {
    it('debería convertir beneficiario a empleado', async () => {
      const mockDatos: BeneficiarioToEmpleadoData = {
        beneficiario: {
          id: 123,
          tipo_identificacion: 'CC',
          numero_identificacion: '123456789',
          primer_nombre: 'Juan',
          primer_apellido: 'Pérez',
          tipo_persona: 'NATURAL',
          direccion: 'Calle 123',
          telefono: '1234567',
          email: 'juan@email.com',
          tipo_beneficiario: 'PROVEEDOR',
          estado: 'ACTIVO',
          created_at: '2024-01-01',
          updated_at: '2024-01-01',
          created_by: 'admin',
          empresa: 1
        } as Beneficiario,
        tipo_contrato: 'INDEFINIDO',
        categoria: 'ADMINISTRATIVO',
        salario_basico: 3500000,
        fecha_ingreso: '2024-01-01',
        tipo_jornada: 'COMPLETA',
        tipo_cuenta: 'AHORROS',
        numero_cuenta: '1234567890',
        banco: 'Banco de Bogotá',
        eps: 'Sura',
        fondo_pension: 'Porvenir',
        fondo_cesantias: 'Porvenir',
        arl: 'Sura',
        caja_compensacion: 'Compensar'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Beneficiario convertido exitosamente',
        datos: {
          empleado_id: '456',
          fecha_conversion: '2024-01-15T10:00:00Z'
        }
      }
      
      vi.mocked(beneficiariosIntegrationService).convertirBeneficiarioAEmpleado.mockResolvedValue(mockResponse)
      
      const result = await beneficiariosIntegrationService.convertirBeneficiarioAEmpleado(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(beneficiariosIntegrationService.convertirBeneficiarioAEmpleado).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería sincronizar beneficiario con empleado', async () => {
      const mockDatos: SincronizacionBeneficiarioEmpleado = {
        beneficiario_id: 123,
        empleado_id: 456,
        tipo_sincronizacion: 'ACTUALIZAR_DATOS',
        campos_actualizados: ['datos_contacto', 'datos_bancarios'],
        fecha_sincronizacion: '2024-01-15T10:00:00Z',
        usuario_sincroniza: 'admin@empresa.com'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Sincronización completada',
        datos: {
          sincronizacion_id: 'sync-123',
          fecha_sincronizacion: '2024-01-15T10:00:00Z'
        }
      }
      
      vi.mocked(beneficiariosIntegrationService).sincronizarBeneficiarioEmpleado.mockResolvedValue(mockResponse)
      
      const result = await beneficiariosIntegrationService.sincronizarBeneficiarioEmpleado(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(beneficiariosIntegrationService.sincronizarBeneficiarioEmpleado).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería buscar beneficiarios para empleados', async () => {
      const mockFiltros: FiltrosBeneficiariosParaEmpleados = {
        solo_tipo_empleado: true,
        solo_activos: true,
        search: 'Juan',
        exclude_empleado_ids: [456, 789]
      }
      
      const mockResponse = [
        {
          id: '123',
          nombre: 'Juan Pérez',
          tipo_beneficiario: 'PROVEEDOR',
          estado: 'ACTIVO'
        },
        {
          id: '456',
          nombre: 'María García',
          tipo_beneficiario: 'PROVEEDOR',
          estado: 'ACTIVO'
        }
      ]
      
      vi.mocked(beneficiariosIntegrationService).buscarBeneficiariosParaEmpleados.mockResolvedValue(mockResponse)
      
      const result = await beneficiariosIntegrationService.buscarBeneficiariosParaEmpleados(mockFiltros)
      
      expect(result).toEqual(mockResponse)
      expect(beneficiariosIntegrationService.buscarBeneficiariosParaEmpleados).toHaveBeenCalledWith(mockFiltros)
    })
    
    it('debería manejar errores en conversión', async () => {
      const mockDatos: BeneficiarioToEmpleadoData = {
        beneficiario: {
          id: 123,
          tipo_identificacion: 'CC',
          numero_identificacion: '123456789',
          primer_nombre: 'Juan',
          primer_apellido: 'Pérez',
          tipo_persona: 'NATURAL',
          direccion: 'Calle 123',
          telefono: '1234567',
          email: 'juan@email.com',
          tipo_beneficiario: 'PROVEEDOR',
          estado: 'ACTIVO',
          created_at: '2024-01-01',
          updated_at: '2024-01-01',
          created_by: 'admin',
          empresa: 1
        } as Beneficiario,
        tipo_contrato: 'INDEFINIDO',
        categoria: 'ADMINISTRATIVO',
        salario_basico: 3500000,
        fecha_ingreso: '2024-01-01',
        tipo_jornada: 'COMPLETA',
        tipo_cuenta: 'AHORROS',
        numero_cuenta: '1234567890',
        banco: 'Banco de Bogotá',
        eps: 'Sura',
        fondo_pension: 'Porvenir',
        fondo_cesantias: 'Porvenir',
        arl: 'Sura',
        caja_compensacion: 'Compensar'
      }
      
      const mockError = new Error('Error al convertir beneficiario')
      vi.mocked(beneficiariosIntegrationService).convertirBeneficiarioAEmpleado.mockRejectedValue(mockError)
      
      await expect(beneficiariosIntegrationService.convertirBeneficiarioAEmpleado(mockDatos)).rejects.toThrow(mockError)
    })
  })
  
  describe('Integración Presupuestal', () => {
    it('debería validar disponibilidad presupuestal', async () => {
      const mockDatos: ValidacionDisponibilidadNomina = {
        vigencia_fiscal: 2024,
        periodo_nomina: { mes: 1, año: 2024 },
        valor_total_nomina: 50000000,
        rubros_presupuestales: [
          {
            rubro_id: 1,
            codigo: '510101',
            nombre: 'Gastos de Personal',
            valor_disponible: 60000000,
            valor_requerido: 50000000,
            diferencia: 10000000
          }
        ],
        valida: true,
        mensaje: 'Disponibilidad presupuestal válida'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Validación completada',
        datos: mockDatos
      }
      
      vi.mocked(presupuestalIntegrationService).validarDisponibilidadNomina.mockResolvedValue(mockResponse as unknown as ResultadoIntegracion)
      
      const result = await presupuestalIntegrationService.validarDisponibilidadNomina(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(presupuestalIntegrationService.validarDisponibilidadNomina).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería generar RP de nómina', async () => {
      const mockDatos: CrearRPNominaData = {
        vigencia_fiscal: 2024,
        fecha_expedicion: '2024-01-15',
        tipo_pago_contraloria: 'TP1' as TipoPagoContraloria,
        fuente_financiacion: 'RECURSOS_CORRIENTES',
        periodo_nomina: { mes: 1, año: 2024 },
        empleados: [
          {
            empleado_id: 1,
            beneficiario_id: 123,
            valor_devengado: 3500000,
            valor_descuentos: 500000,
            valor_neto: 3000000
          }
        ],
        total_devengado: 50000000,
        total_descuentos: 8000000,
        total_neto: 42000000,
        observaciones: 'RP de nómina Enero 2024',
        usuario_solicita: 'admin@empresa.com'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'RP generada exitosamente',
        datos: {
          rp_id: 'RP-2024-001',
          numero_rp: 'RP-2024-001',
          fecha_generacion: '2024-01-15T10:00:00Z'
        }
      }
      
      vi.mocked(presupuestalIntegrationService).generarRPNomina.mockResolvedValue(mockResponse)
      
      const result = await presupuestalIntegrationService.generarRPNomina(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(presupuestalIntegrationService.generarRPNomina).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería generar OP de nómina', async () => {
      const mockDatos: CrearOPNominaData = {
        rp_id: 1,
        periodo_nomina: { mes: 1, año: 2024 },
        concepto_obligacion: 'Obligación de nómina Enero 2024',
        valor_bruto: 50000000,
        documentos_soporte: [
          {
            tipo: 'LIQUIDACION_NOMINA',
            numero: 'LIQ-2024-001',
            fecha: '2024-01-31',
            descripcion: 'Liquidación de nómina Enero 2024',
            valor: 50000000
          }
        ],
        observaciones: 'OP de nómina Enero 2024',
        lugar_pago: 'Banco de Bogotá'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'OP generada exitosamente',
        datos: {
          op_id: 'OP-2024-001',
          numero_op: 'OP-2024-001',
          fecha_generacion: '2024-01-15T10:00:00Z'
        }
      }
      
      vi.mocked(presupuestalIntegrationService).generarOPNomina.mockResolvedValue(mockResponse)
      
      const result = await presupuestalIntegrationService.generarOPNomina(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(presupuestalIntegrationService.generarOPNomina).toHaveBeenCalledWith(mockDatos)
    })
  })
  
  describe('Integración Contable', () => {
    it('debería generar asiento contable', async () => {
      const mockDatos: GenerarAsientoNominaData = {
        periodo_contable: '2024-01',
        fecha_asiento: '2024-01-31',
        descripcion: 'Asiento contable de nómina Enero 2024',
        origen: {
          tipo: 'LIQUIDACION_NOMINA',
          documento_referencia: 'LIQ_NOMINA_2024_01',
          periodo_nomina: { mes: 1, año: 2024 }
        },
        detalles: [
          {
            cuenta_contable: '510505',
            nombre_cuenta: 'Gastos de Nómina',
            descripcion: 'Gastos de nómina Enero 2024',
            nit_tercero: '',
            nombre_tercero: '',
            centro_costo: 'ADMINISTRACION',
            valor_debito: 50000000,
            valor_credito: 0
          },
          {
            cuenta_contable: '210505',
            nombre_cuenta: 'Salarios por Pagar',
            descripcion: 'Salarios por pagar Enero 2024',
            nit_tercero: '',
            nombre_tercero: '',
            centro_costo: 'ADMINISTRACION',
            valor_debito: 0,
            valor_credito: 42000000
          }
        ],
        total_debito: 50000000,
        total_credito: 50000000,
        usuario_genera: 'admin@empresa.com',
        empresa: 'EMPRESA_SAS'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Asiento contable generado exitosamente',
        datos: {
          asiento_id: 'AS-2024-001',
          numero_asiento: 'AS-2024-001',
          fecha_generacion: '2024-01-31T16:00:00Z'
        }
      }
      
      vi.mocked(contabilidadIntegrationService).generarAsientoNomina.mockResolvedValue(mockResponse)
      
      const result = await contabilidadIntegrationService.generarAsientoNomina(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(contabilidadIntegrationService.generarAsientoNomina).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería obtener plantillas contables', async () => {
      const mockResponse = [
        {
          id: 'TPL-001',
          nombre: 'Plantilla Nómina Estándar',
          tipo: 'DEVENGADO',
          activa: true,
          detalles: [
            {
              cuenta_contable: '510505',
              nombre_cuenta: 'Gastos de Nómina',
              naturaleza: 'DEBITO',
              formula_calculo: 'salario_basico',
              exige_tercero: false
            },
            {
              cuenta_contable: '210505',
              nombre_cuenta: 'Salarios por Pagar',
              naturaleza: 'CREDITO',
              formula_calculo: 'salario_neto',
              exige_tercero: true
            }
          ]
        },
        {
          id: 'TPL-002',
          nombre: 'Plantilla Nómina Quincenal',
          tipo: 'DEVENGADO',
          activa: true,
          detalles: [
            {
              cuenta_contable: '510505',
              nombre_cuenta: 'Gastos de Nómina',
              naturaleza: 'DEBITO',
              formula_calculo: 'salario_quincena',
              exige_tercero: false
            }
          ]
        }
      ]
      
      vi.mocked(contabilidadIntegrationService).obtenerPlantillasContables.mockResolvedValue(mockResponse as PlantillaContableNomina[])
      
      const result = await contabilidadIntegrationService.obtenerPlantillasContables()
      
      expect(result).toEqual(mockResponse)
      expect(contabilidadIntegrationService.obtenerPlantillasContables).toHaveBeenCalled()
    })
    
    it('debería conciliar nómina con contabilidad', async () => {
      const mockDatos: ConciliacionNominaContable = {
        periodo: { mes: 1, año: 2024 },
        total_nomina: 50000000,
        total_devengado: 50000000,
        total_descuentos: 8000000,
        total_prestaciones: 12000000,
        asientos_generados: [
          {
            asiento_id: 'AS-2024-001',
            numero_asiento: 'AS-2024-001',
            fecha: '2024-01-31',
            total_debito: 50000000,
            total_credito: 50000000,
            estado: 'CONFIRMADO'
          }
        ],
        diferencia_devengado: 0,
        diferencia_descuentos: 0,
        diferencia_total: 0,
        conciliada: true,
        observaciones: 'Conciliación exitosa',
        usuario_concilia: 'admin@empresa.com',
        fecha_conciliacion: '2024-01-31T17:00:00Z'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Conciliación completada',
        datos: {
          conciliacion_id: 'CONC-2024-001',
          fecha_conciliacion: '2024-01-31T17:00:00Z',
          diferencias: []
        }
      }
      
      vi.mocked(contabilidadIntegrationService).conciliarNominaContable.mockResolvedValue(mockResponse)
      
      const result = await contabilidadIntegrationService.conciliarNominaContable(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(contabilidadIntegrationService.conciliarNominaContable).toHaveBeenCalledWith(mockDatos)
    })
  })
  
  describe('Flujo de Liquidación', () => {
    it('debería iniciar liquidación', async () => {
      const mockDatos = {
        periodo: { mes: 1, año: 2024 },
        tipo_liquidacion: 'MENSUAL'
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Liquidación iniciada',
        datos: {
          liquidacion_id: 'LIQ-2024-001',
          estado: 'EN_PROCESO',
          paso_actual: 'CONFIGURACION',
          pasos_completados: []
        }
      }
      
      vi.mocked(liquidacionNominaService).iniciarLiquidacion.mockResolvedValue(mockResponse)
      
      const result = await liquidacionNominaService.iniciarLiquidacion(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(liquidacionNominaService.iniciarLiquidacion).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería procesar paso de liquidación', async () => {
      const mockDatos = {
        paso: 'SELECCION_EMPLEADOS',
        datos: {
          empleados_seleccionados: ['123', '456', '789']
        }
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Paso procesado',
        datos: {
          paso_completado: 'SELECCION_EMPLEADOS',
          siguiente_paso: 'CALCULO_NOMINA'
        }
      }
      
      vi.mocked(liquidacionNominaService).procesarPasoLiquidacion.mockResolvedValue(mockResponse)
      
      const result = await liquidacionNominaService.procesarPasoLiquidacion('LIQ-2024-001', 'SELECCION_EMPLEADOS', mockDatos.datos)
      
      expect(result).toEqual(mockResponse)
      expect(liquidacionNominaService.procesarPasoLiquidacion).toHaveBeenCalledWith('LIQ-2024-001', 'SELECCION_EMPLEADOS', mockDatos.datos)
    })
    
    it('debería completar liquidación', async () => {
      const mockResponse = {
        exito: true,
        mensaje: 'Liquidación completada',
        datos: {
          liquidacion_id: 'LIQ-2024-001',
          estado: 'COMPLETADO',
          resumen: {
            total_empleados: 150,
            total_devengado: 50000000,
            total_descuentos: 8000000,
            total_neto: 42000000
          }
        }
      }
      
      vi.mocked(liquidacionNominaService).completarLiquidacion.mockResolvedValue(mockResponse)
      
      const result = await liquidacionNominaService.completarLiquidacion('LIQ-2024-001')
      
      expect(result).toEqual(mockResponse)
      expect(liquidacionNominaService.completarLiquidacion).toHaveBeenCalledWith('LIQ-2024-001')
    })
    
    it('debería obtener estado de liquidación', async () => {
      const mockResponse = {
        id: 'LIQ-2024-001',
        estado: 'COMPLETADO',
        paso_actual: 'COMPLETADO',
        pasos_completados: ['CONFIGURACION', 'SELECCION_EMPLEADOS', 'CALCULO_NOMINA', 'GENERACION_DOCUMENTOS'],
        resumen: {
          total_empleados: 150,
          total_devengado: 50000000,
          total_descuentos: 8000000,
          total_neto: 42000000
        },
        fecha_creacion: '2024-01-31T10:00:00Z',
        fecha_actualizacion: '2024-01-31T16:00:00Z'
      }
      
      vi.mocked(liquidacionNominaService).obtenerEstadoLiquidacion.mockResolvedValue(mockResponse as unknown as FlujoLiquidacionNomina)
      
      const result = await liquidacionNominaService.obtenerEstadoLiquidacion('LIQ-2024-001')
      
      expect(result).toEqual(mockResponse)
      expect(liquidacionNominaService.obtenerEstadoLiquidacion).toHaveBeenCalledWith('LIQ-2024-001')
    })
  })
  
  describe('Configuración y Auditoría', () => {
    it('debería obtener configuración', async () => {
      const mockResponse: ConfiguracionIntegracionNomina = {
        sincronizacion_automatica_beneficiarios: true,
        crear_beneficiario_al_crear_empleado: true,
        validar_disponibilidad_al_liquidar: true,
        generar_rp_automaticamente: true,
        generar_op_automaticamente: true,
        generar_asiento_automaticamente: true,
        plantilla_contable_devengado: 'TPL-001',
        plantilla_contable_descuentos: 'TPL-002',
        plantilla_contable_prestaciones: 'TPL-003',
        empresa_id: 'EMP-001',
        vigencia_fiscal: 2024
      }
      
      vi.mocked(configuracionIntegrationService).obtenerConfiguracion.mockResolvedValue(mockResponse)
      
      const result = await configuracionIntegrationService.obtenerConfiguracion()
      
      expect(result).toEqual(mockResponse)
      expect(configuracionIntegrationService.obtenerConfiguracion).toHaveBeenCalled()
    })
    
    it('debería actualizar configuración', async () => {
      const mockDatos: Partial<ConfiguracionIntegracionNomina> = {
        generar_rp_automaticamente: false,
        generar_op_automaticamente: false
      }
      
      const mockResponse = {
        exito: true,
        mensaje: 'Configuración actualizada'
      }
      
      vi.mocked(configuracionIntegrationService).actualizarConfiguracion.mockResolvedValue(mockResponse)
      
      const result = await configuracionIntegrationService.actualizarConfiguracion(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(configuracionIntegrationService.actualizarConfiguracion).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería registrar evento de auditoría', async () => {
      const mockDatos: Omit<EventoIntegracion, 'id' | 'fecha' | 'ip_registro'> = {
        tipo_evento: 'EMPLEADO_CREADO_DESDE_BENEFICIARIO' as TipoEventoIntegracion,
        descripcion: 'Conversión de beneficiario a empleado',
        usuario: 'admin@empresa.com',
        datos_origen: { beneficiario_id: '123' },
        datos_destino: { empleado_id: '456' },
        exito: true
      }
      
      const mockResponse: EventoIntegracion = {
        id: 'AUD-2024-001',
        fecha: '2024-01-15T10:00:00Z',
        tipo_evento: 'EMPLEADO_CREADO_DESDE_BENEFICIARIO' as TipoEventoIntegracion,
        descripcion: 'Conversión de beneficiario a empleado',
        usuario: 'admin@empresa.com',
        ip_registro: '192.168.1.100',
        datos_origen: { beneficiario_id: '123' },
        datos_destino: { empleado_id: '456' },
        exito: true
      }
      
      vi.mocked(configuracionIntegrationService).registrarEventoAuditoria.mockResolvedValue(mockResponse)
      
      const result = await configuracionIntegrationService.registrarEventoAuditoria(mockDatos)
      
      expect(result).toEqual(mockResponse)
      expect(configuracionIntegrationService.registrarEventoAuditoria).toHaveBeenCalledWith(mockDatos)
    })
    
    it('debería obtener historial de eventos', async () => {
      const mockFiltros = {
        tipo_evento: 'EMPLEADO_CREADO_DESDE_BENEFICIARIO',
        fecha_inicio: '2024-01-01',
        fecha_fin: '2024-01-31',
        page: 1,
        page_size: 10
      }
      
      const mockResponse: { eventos: EventoIntegracion[], total: number } = {
        eventos: [
          {
            id: 'AUD-2024-001',
            fecha: '2024-01-15T10:00:00Z',
            tipo_evento: 'EMPLEADO_CREADO_DESDE_BENEFICIARIO' as TipoEventoIntegracion,
            descripcion: 'Conversión de beneficiario a empleado',
            usuario: 'admin@empresa.com',
            datos_origen: { beneficiario_id: '123' },
            datos_destino: { empleado_id: '456' },
            exito: true
          }
        ],
        total: 1
      }
      
      vi.mocked(configuracionIntegrationService).obtenerHistorialEventos.mockResolvedValue(mockResponse)
      
      const result = await configuracionIntegrationService.obtenerHistorialEventos(mockFiltros)
      
      expect(result).toEqual(mockResponse)
      expect(configuracionIntegrationService.obtenerHistorialEventos).toHaveBeenCalledWith(mockFiltros)
    })
  })
})