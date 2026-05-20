import { toast } from 'sonner'

// 🚧 TEMPORALMENTE COMENTADO - Sistema de reportes deshabilitado durante integración base
// import { TipoDocumentoPresupuestal } from '../../reportes/types'
// import { solicitudCDPService } from '../../reportes/services'
// import { obtenerConfiguracionEmpresaCDP } from '../../reportes/utils/cdpReporteUtils'

// Mocks temporales para compatibilidad
const TipoDocumentoPresupuestal = { CDP: 'CDP' }
const solicitudCDPService = { generarSolicitud: async () => ({ url: '#' }) }
const obtenerConfiguracionEmpresaCDP = async () => ({})

import { obtenerConfiguracionEmpresa, transformarCDPAReporte, validarCDPParaReporte } from './transformarDatosReporte'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import type { User } from '@/modules/autenticacion/types/auth.types'
import { cdpService } from '../services/cdpService'
import { logger } from '@/utils/logger'

/**
 * Genera y abre un formulario de solicitud CDP para imprimir
 */
export const handleGenerarSolicitudCDP = async (
  vigenciaActual: number | null,
  user: User
) => {
  try {
    if (!vigenciaActual) {
      toast.error('No hay vigencia seleccionada')
      return
    }

    if (!user?.empresa) {
      toast.error('No se puede acceder a la información de la empresa')
      return
    }

    toast.info('Preparando formulario de solicitud CDP...')

    // Obtener configuración de empresa
    let configuracionEmpresa
    if (user.empresa.id) {
      try {
        configuracionEmpresa = await obtenerConfiguracionEmpresa(user.empresa.id)
      } catch (error) {
        logger.warn('Error obteniendo configuración de empresa, usando datos básicos:', error)
      }
    }

    // Crear configuración de empresa base si no se obtiene de la API
    const empresaConfig = configuracionEmpresa || {
      id: user.empresa.id.toString(),
      nombre: user.empresa.nombre,
      nit: '',
      direccion: '',
      telefono: '',
      tipo: user.empresa.tipo,
      logo: '',
      responsables: {
        secretario_hacienda: {
          nombre: '',
          cargo: 'Secretario de Hacienda',
          mostrar_en_reporte: false
        }
      },
      plantillas_texto: {
        texto_cdp: '',
        texto_rp: '',
        texto_op: '',
        texto_pp: '',
        texto_ce: ''
      },
      configuracion_visual: {
        color_principal: '#518090',
        fuente_titulo: 'Arial',
        fuente_cuerpo: 'Arial',
        mostrar_watermark: false
      }
    }

    // Generar HTML del formulario usando el nuevo servicio específico
    // @ts-expect-error - Mock temporal mientras se integra el sistema de reportes
    const htmlFormulario = await solicitudCDPService.generarHTMLFormularioSolicitud({
      numero_documento: `SOLICITUD-${new Date().getTime()}`,
      vigencia_fiscal: vigenciaActual,
      empresa: empresaConfig,
      fecha_expedicion: new Date(),
      // @ts-expect-error - Mock temporal mientras se integra el sistema de reportes
      tipo_documento: TipoDocumentoPresupuestal.SOLICITUD_CDP,
      campos_formulario: {
        numero_cdp: true,
        fecha_expedicion: true,
        vigencia_fiscal: true,
        dias_vigencia_cdp: true,
        tipo_operacion: {
          opciones: ['Gastos de Funcionamiento', 'Gastos de Inversión', 'Gastos de Servicio de la Deuda'],
          mostrar_como_checkbox: true
        },
        objeto_gasto: true,
        justificacion: true,
        dependencia_solicitante: {
          opciones: [
            'Despacho del Alcalde', 
            'Secretaría General', 
            'Secretaría de Planeación', 
            'Secretaría de Hacienda', 
            'Secretaría de Gobierno', 
            'Secretaría de Obras Públicas', 
            'Secretaría de Salud', 
            'Secretaría de Educación', 
            'Secretaría de Agricultura y Desarrollo Rural', 
            'Secretaría de Desarrollo Social', 
            'Secretaría de Tránsito y Transporte', 
            'Secretaría de Medio Ambiente', 
            'Personería Municipal', 
            'Contraloría Municipal', 
            'Concejo Municipal', 
            'Empresa de Servicios Públicos - Acueducto', 
            'Empresa de Servicios Públicos - Alcantarillado', 
            'Empresa de Servicios Públicos - Aseo', 
            'Empresa de Servicios Públicos - Energía', 
            'Empresa de Servicios Públicos - Gas', 
            'UMATA (Unidad Municipal de Asistencia Técnica)', 
            'Oficina de Sistemas', 
            'Oficina Jurídica', 
            'Oficina de Control Interno'
          ],
          mostrar_como_checkbox: true
        },
        responsable_presupuesto: true,
        cargo_responsable: true,
        modalidad_contractual: {
          opciones: ['Contratación Directa', 'Licitación Pública', 'Selección Abreviada', 'Concurso de Méritos', 'Mínima Cuantía'],
          mostrar_como_checkbox: true
        },
        plazo_estimado: true,
        valor_solicitado: true,
        rubro_presupuestal: true,
        fuente_financiacion: {
          opciones: ['Recursos Propios', 'Sistema General de Participaciones', 'Recursos del Crédito', 'Otros Recursos'],
          mostrar_como_checkbox: true
        },
        centro_costos: true,
        situacion_fondos: true,
        observaciones: true
      }
    })

    // Abrir ventana de impresión con el formulario
    const ventanaImpresion = window.open('', '_blank', 'width=800,height=600')
    if (ventanaImpresion) {
      ventanaImpresion.document.write(htmlFormulario)
      ventanaImpresion.document.close()
      
      // Esperar a que se cargue el contenido antes de mostrar el diálogo de impresión
      ventanaImpresion.onload = () => {
        ventanaImpresion.focus()
        ventanaImpresion.print()
      }
      
      toast.success('Formulario de solicitud CDP abierto para impresión')
    } else {
      toast.error('No se pudo abrir la ventana de impresión. Verifique que no esté bloqueada por el navegador.')
    }
  } catch (error) {
    logger.error('Error generando formulario de solicitud:', error)
    toast.error('Error preparando formulario de solicitud CDP')
  }
}

/**
 * Prepara y muestra la vista previa de un CDP
 */
export const handleVerCDP = async (
  cdp: DisponibilidadPresupuestal,
  user: User,
  setCdpParaReporte: (data: unknown) => void,
  setMostrandoVistaPrevia: (show: boolean) => void
) => {
  try {
    logger.debug('🔄 Iniciando proceso de vista previa CDP:', cdp.id)
    
    // IMPORTANTE: Obtener datos frescos del CDP específico desde la API
    // Los datos de la lista podrían estar incompletos o en cache
    let cdpCompleto
    
    try {
      cdpCompleto = await cdpService.obtenerCDP(cdp.id!)
      logger.debug('✅ CDP obtenido exitosamente:', cdpCompleto.numero_cdp)
    } catch (apiError) {
      logger.error('❌ Error obteniendo CDP desde API:', apiError)
      toast.error('Error al obtener los datos del CDP. Intente nuevamente.')
      return
    }
    
    // Validar que el CDP tenga los datos necesarios
    const errores = validarCDPParaReporte(cdpCompleto)
    if (errores.length > 0) {
      toast.error(`No se puede generar reporte: ${errores[0]}`)
      return
    }

    // Obtener configuración real de empresa con logo (incluyendo snapshots históricos)
    let configuracionEmpresa
    if (user?.empresa?.id) {
      try {
        logger.debug('🔄 Obteniendo configuración de empresa...')
        // @ts-expect-error - Mock temporal mientras se integra el sistema de reportes
        configuracionEmpresa = await obtenerConfiguracionEmpresaCDP(cdpCompleto.id)
        logger.debug('✅ Configuración de empresa obtenida exitosamente')
      } catch (error) {
        logger.warn('⚠️ Error obteniendo configuración de empresa, usando datos básicos:', error)
        // El servicio de configuración ya maneja fallbacks internamente
      }
    }

    // Transformar datos del CDP completo al formato de reporte con configuración real
    logger.debug('🔄 Transformando datos del CDP al formato de reporte...')
    const datosReporte = transformarCDPAReporte(cdpCompleto, configuracionEmpresa)
    logger.debug('✅ Datos transformados exitosamente')
    
    // Mostrar vista previa
    setCdpParaReporte(datosReporte)
    setMostrandoVistaPrevia(true)
    
    toast.success('Vista previa del CDP preparada exitosamente')
  } catch (error) {
    logger.error('❌ Error preparando reporte CDP:', error)
    
    // Mensaje de error más específico basado en el tipo de error
    const errorMessage = error instanceof Error 
      ? error.message 
      : 'Error desconocido preparando vista previa del CDP'
    
    toast.error(`Error: ${errorMessage}`)
  }
}