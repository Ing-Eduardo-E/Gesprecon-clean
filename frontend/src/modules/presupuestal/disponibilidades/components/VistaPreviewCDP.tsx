/**
 * Vista Previa de CDP para Impresión
 * Usa el componente reutilizable EncabezadoDocumentoPresupuestal
 */

import React, { useState, useEffect, memo } from 'react'
import { X, Printer } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service'
import { formatISODate } from '@/utils/dateUtils'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'
import { responsablesService } from '@/modules/presupuestal/responsables/services/responsables.service'
import type { ResponsableLista } from '@/modules/presupuestal/responsables/types/responsables.types'
import { rubrosService } from '@/modules/presupuestal/presupuesto/services/rubrosService'
import { TipoPresupuesto } from '@/modules/presupuestal/shared/types/presupuestal.types'
import type { RubroPresupuestal } from '@/modules/presupuestal/shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

interface VistaPreviewCDPProps {
  cdp: DisponibilidadPresupuestal
  onCerrar: () => void
}

const VistaPreviewCDP: React.FC<VistaPreviewCDPProps> = ({ cdp, onCerrar }) => {
  const [empresa, setEmpresa] = useState<Empresa | null>(null)
  const [loadingEmpresa, setLoadingEmpresa] = useState(true)
  const [responsables, setResponsables] = useState<ResponsableLista[]>([])
  const [loadingResponsables, setLoadingResponsables] = useState(true)
  const [rubrosPresupuestales, setRubrosPresupuestales] = useState<RubroPresupuestal[]>([])
  const [loadingRubros, setLoadingRubros] = useState(true)
  // Jerarquía de nombres desde catálogo oficial
  const [jerarquiaCatalogo, setJerarquiaCatalogo] = useState<Record<string, string>>({})

  // Cargar datos de la empresa
  useEffect(() => {
    const cargarEmpresa = async () => {
      try {
        const datosEmpresa = await empresaService.getEmpresa()
        setEmpresa(datosEmpresa)
      } catch (error) {
        logger.error('Error al cargar datos de empresa:', error)
      } finally {
        setLoadingEmpresa(false)
      }
    }

    cargarEmpresa()
  }, [])

  // Cargar responsables del sistema
  useEffect(() => {
    const cargarResponsables = async () => {
      try {
        const data = await responsablesService.listarActivos()
        setResponsables(data)
      } catch (error) {
        logger.error('Error al cargar responsables:', error)
      } finally {
        setLoadingResponsables(false)
      }
    }

    cargarResponsables()
  }, [])

  // Cargar rubros presupuestales para construir el árbol
  useEffect(() => {
    const cargarRubros = async () => {
      try {
        const vigencia = cdp.vigencia || cdp.vigencia_fiscal || 0 // Usar vigencia del CDP, no del sistema
        const data = await rubrosService.obtenerRubros(TipoPresupuesto.GASTO, vigencia)
        setRubrosPresupuestales(data)
      } catch (error) {
        logger.error('Error al cargar rubros presupuestales:', error)
      } finally {
        setLoadingRubros(false)
      }
    }

    cargarRubros()
  }, [cdp.vigencia, cdp.vigencia_fiscal])

  // Cargar jerarquía desde catálogo oficial cuando tenemos los detalles
  useEffect(() => {
    const cargarJerarquiaCatalogo = async () => {
      // Obtener todos los códigos de los detalles del CDP
      const codigos: string[] = []
      if (cdp.detalles && cdp.detalles.length > 0) {
        cdp.detalles.forEach(detalle => {
          const codigo = detalle.rubro_codigo || detalle.rubro?.codigo_completo || ''
          if (codigo) codigos.push(codigo)
        })
      } else if (cdp.rubro_presupuestal_codigo || cdp.rubro_codigo_completo) {
        const codigo = cdp.rubro_presupuestal_codigo || cdp.rubro_codigo_completo || ''
        if (codigo) codigos.push(codigo)
      }

      if (codigos.length > 0) {
        try {
          const jerarquia = await rubrosService.obtenerJerarquiaCatalogo(codigos, 'GASTO')
          setJerarquiaCatalogo(jerarquia)
        } catch (error) {
          logger.error('Error al cargar jerarquía del catálogo:', error)
        }
      }
    }

    cargarJerarquiaCatalogo()
  }, [cdp.detalles, cdp.rubro_presupuestal_codigo, cdp.rubro_codigo_completo])

  // Formatear fecha a string legible
  const formatearFecha = (fecha: string | Date | undefined): string => {
    if (!fecha) return ''
    if (typeof fecha === 'string') {
      return formatISODate(fecha, {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric'
      })
    }
    const date = fecha
    return date.toLocaleDateString('es-CO', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric'
    })
  }

  // Formatear valor monetario con separadores de miles (punto) y sin decimales
  const formatearValor = (valor: number | string | undefined): string => {
    const numValor = Number(valor);
    if (!numValor || isNaN(numValor)) return '0'
    // Convertir a string y agregar separadores de miles manualmente
    const valorStr = Math.floor(numValor).toString()
    const partes = []
    let contador = 0

    // Recorrer de derecha a izquierda
    for (let i = valorStr.length - 1; i >= 0; i--) {
      if (contador === 3) {
        partes.unshift('.')
        contador = 0
      }
      partes.unshift(valorStr[i])
      contador++
    }

    return partes.join('')
  }

  // Función mejorada para convertir número a letras
  const numeroALetras = (numero: number | undefined): string => {
    if (!numero) return 'CERO'

    const unidades = ['', 'UNO', 'DOS', 'TRES', 'CUATRO', 'CINCO', 'SEIS', 'SIETE', 'OCHO', 'NUEVE']
    const decenas = ['', '', 'VEINTE', 'TREINTA', 'CUARENTA', 'CINCUENTA', 'SESENTA', 'SETENTA', 'OCHENTA', 'NOVENTA']
    const especiales = ['DIEZ', 'ONCE', 'DOCE', 'TRECE', 'CATORCE', 'QUINCE', 'DIECISÉIS', 'DIECISIETE', 'DIECIOCHO', 'DIECINUEVE']
    const centenas = ['', 'CIENTO', 'DOSCIENTOS', 'TRESCIENTOS', 'CUATROCIENTOS', 'QUINIENTOS', 'SEISCIENTOS', 'SETECIENTOS', 'OCHOCIENTOS', 'NOVECIENTOS']

    const convertirGrupo = (n: number): string => {
      if (n === 0) return ''
      if (n === 100) return 'CIEN'

      let resultado = ''
      const c = Math.floor(n / 100)
      const d = Math.floor((n % 100) / 10)
      const u = n % 10

      if (c > 0) resultado += centenas[c] + ' '

      if (d === 1) {
        resultado += especiales[u] + ' '
      } else {
        if (d > 0) resultado += decenas[d]
        if (d > 1 && u > 0) resultado += ' Y '
        if (u > 0 && d !== 1) resultado += unidades[u]
      }

      return resultado.trim()
    }

    const millones = Math.floor(numero / 1000000)
    const miles = Math.floor((numero % 1000000) / 1000)
    const resto = numero % 1000

    let resultado = ''

    if (millones > 0) {
      if (millones === 1) {
        resultado += 'UN MILLÓN '
      } else {
        resultado += convertirGrupo(millones) + ' MILLONES '
      }
    }

    if (miles > 0) {
      if (miles === 1) {
        resultado += 'MIL '
      } else {
        resultado += convertirGrupo(miles) + ' MIL '
      }
    }

    if (resto > 0) {
      resultado += convertirGrupo(resto)
    }

    return resultado.trim() || 'CERO'
  }

  // Construir árbol presupuestal completo a partir de códigos tipo C
  const construirArbolPresupuestal = () => {
    interface NodoArbol {
      codigo: string
      nombre: string
      valor: number
      nivel: number
      hijos: NodoArbol[]
    }

    // Crear un mapa de nombres de rubros desde los detalles del CDP (prioridad)
    const nombresDesdeDetalles = new Map<string, string>()
    if (cdp.detalles && cdp.detalles.length > 0) {
      cdp.detalles.forEach(detalle => {
        const codigo = detalle.rubro_codigo || detalle.rubro?.codigo_completo || ''
        const nombre = detalle.rubro_nombre || detalle.rubro?.nombre_cuenta || detalle.rubro_info?.nombre_cuenta || ''
        if (codigo && nombre) {
          nombresDesdeDetalles.set(codigo, nombre)
        }
      })
    }

    // Obtener códigos únicos de cuentas tipo C del CDP
    const codigosCuentasC: Array<{ codigo: string; valor: number }> = []

    if (cdp.detalles && cdp.detalles.length > 0) {
      cdp.detalles.forEach(detalle => {
        const codigo = detalle.rubro_codigo || detalle.rubro?.codigo_completo || ''
        if (codigo) {
          codigosCuentasC.push({ codigo, valor: Number(detalle.valor) || 0 })
        }
      })
    } else if (cdp.rubro_presupuestal_codigo || cdp.rubro_codigo_completo) {
      const codigo = cdp.rubro_presupuestal_codigo || cdp.rubro_codigo_completo || ''
      codigosCuentasC.push({ codigo, valor: Number(cdp.valor_solicitado) || 0 })
    }

    if (codigosCuentasC.length === 0) return []

    // Crear un mapa de nodos por código
    const nodosMap = new Map<string, NodoArbol>()

    // Para cada cuenta tipo C, construir todo su árbol de padres
    codigosCuentasC.forEach(({ codigo, valor }) => {
      const partes = codigo.split('.')
      let codigoActual = ''

      for (let i = 0; i < partes.length; i++) {
        const parte = partes[i]
        codigoActual = i === 0 ? parte : `${codigoActual}.${parte}`

        if (!nodosMap.has(codigoActual)) {
          // Prioridad de búsqueda de nombre:
          // 1. Nombre desde detalles del CDP (para cuentas finales)
          // 2. Nombre desde jerarquía del catálogo oficial
          // 3. Nombre desde rubros presupuestales cargados
          // 4. Fallback a "Cuenta X"
          const nombreDesdeDetalle = nombresDesdeDetalles.get(codigoActual)
          const nombreDesdeCatalogo = jerarquiaCatalogo[codigoActual]
          const rubroEncontrado = rubrosPresupuestales.find(
            r => r.codigo_completo === codigoActual
          )
          const nombreFinal = nombreDesdeDetalle || nombreDesdeCatalogo || rubroEncontrado?.nombre_cuenta || `Cuenta ${codigoActual}`

          nodosMap.set(codigoActual, {
            codigo: codigoActual,
            nombre: nombreFinal,
            valor: i === partes.length - 1 ? (Number(valor) || 0) : 0, // Solo asignar valor a la cuenta final
            nivel: i + 1,
            hijos: []
          })
        } else if (i === partes.length - 1) {
          // Si el nodo ya existe y es la cuenta final, sumar el valor
          const nodo = nodosMap.get(codigoActual)!
          nodo.valor = (Number(nodo.valor) || 0) + (Number(valor) || 0)
        }
      }
    })

    // Construir jerarquía y calcular totales (autosuma)
    const nodos = Array.from(nodosMap.values())
    const raices: NodoArbol[] = []

    nodos.forEach(nodo => {
      const partes = nodo.codigo.split('.')
      if (partes.length === 1) {
        raices.push(nodo)
      } else {
        const codigoPadre = partes.slice(0, -1).join('.')
        const padre = nodosMap.get(codigoPadre)
        if (padre) {
          padre.hijos.push(nodo)
        }
      }
    })

    // Función recursiva para calcular autosuma
    const calcularAutosuma = (nodo: NodoArbol): number => {
      if (nodo.hijos.length === 0) {
        nodo.valor = Number(nodo.valor) || 0;
        return nodo.valor;
      }
      const sumaHijos = nodo.hijos.reduce((sum, hijo) => sum + calcularAutosuma(hijo), 0);
      nodo.valor = sumaHijos;
      return sumaHijos;
    }

    raices.forEach(raiz => calcularAutosuma(raiz))

    // Convertir a lista plana ordenada
    const aplanar = (nodo: NodoArbol): NodoArbol[] => {
      return [nodo, ...nodo.hijos.flatMap(hijo => aplanar(hijo))]
    }

    return raices.flatMap(raiz => aplanar(raiz))
  }

  // Renderizar el árbol presupuestal jerárquico
  const renderArbolPresupuestal = () => {
    const arbol = construirArbolPresupuestal()

    if (arbol.length === 0) {
      // Fallback al método anterior si no se puede construir el árbol
      if (cdp.detalles && cdp.detalles.length > 0) {
        return cdp.detalles.map((detalle, index) => {
          const codigo = detalle.rubro_codigo || detalle.rubro?.codigo_completo || ''
          const nombre = detalle.rubro_nombre || detalle.rubro?.nombre_cuenta || ''
          const valor = detalle.valor || 0

          return (
            <tr key={index} className="border-b border-gray-300">
              <td className="py-2 px-2 text-xs">{codigo}</td>
              <td className="py-2 px-2 text-xs">{nombre}</td>
              <td className="py-2 px-2 text-xs text-right">$ {formatearValor(valor)}</td>
            </tr>
          )
        })
      }

      return (
        <tr className="border-b border-gray-300">
          <td className="py-2 px-2 text-xs">{cdp.rubro_presupuestal_codigo || cdp.rubro_codigo_completo || ''}</td>
          <td className="py-2 px-2 text-xs">{cdp.rubro_presupuestal_nombre || 'Sin descripción'}</td>
          <td className="py-2 px-2 text-xs text-right">$ {formatearValor(cdp.valor_solicitado)}</td>
        </tr>
      )
    }

    // Renderizar árbol completo sin indentación
    return arbol.map((nodo, index) => {
      const esCuentaFinal = nodo.nivel === arbol[arbol.length - 1].nivel && nodo.hijos?.length === 0

      return (
        <tr
          key={index}
          className={`border-b border-gray-300 ${esCuentaFinal ? 'bg-blue-50' : ''}`}
        >
          <td className="py-1.5 px-2 text-xs font-mono">{nodo.codigo}</td>
          <td className="py-1.5 px-2 text-xs text-left">
            {nodo.nombre}
          </td>
          <td className={`py-1.5 px-2 text-xs text-right ${!esCuentaFinal ? 'font-semibold' : ''}`}>
            $ {formatearValor(nodo.valor)}
          </td>
        </tr>
      )
    })
  }

  const handleImprimir = () => {
    // Obtener el contenido HTML del CDP
    const contenidoImprimir = document.querySelector('.print-content')

    if (!contenidoImprimir) {
      alert('No se pudo obtener el contenido para imprimir')
      return
    }

    // Crear ventana de impresión con el contenido HTML
    const ventanaImpresion = window.open('', '_blank', 'width=800,height=600')

    if (ventanaImpresion) {
      // Escribir el contenido HTML directamente
      ventanaImpresion.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
          <meta charset="utf-8">
          <title>CDP ${cdp.numero_cdp || 'Documento'}</title>
          <style>
            @page { 
              margin: 1cm; 
              size: 8.5in 11in; /* Tamaño carta / letter */
              /* Eliminar encabezado y pie de página del navegador */
              margin-top: 0.5cm;
              margin-bottom: 0.5cm;
            }
            
            /* Ocultar encabezado y pie de página del navegador al imprimir */
            @media print {
              html, body {
                margin: 0 !important;
                padding: 0.5cm !important;
              }
              /* Eliminar headers/footers del navegador */
              @page :first { margin-top: 0.5cm; }
              @page :left { margin-left: 1cm; }
              @page :right { margin-right: 1cm; }
            }
            
            * {
              margin: 0;
              padding: 0;
              box-sizing: border-box;
              print-color-adjust: exact;
              -webkit-print-color-adjust: exact;
            }
            
            body { 
              font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
              line-height: 1.6;
              color: #000;
              font-size: 0.75rem;
              padding: 0.5rem;
              background: white;
            }
            
            .max-w-7xl {
              max-width: 80rem;
              margin-left: auto;
              margin-right: auto;
            }
            
            /* Utilidades de layout */
            .w-full { width: 100%; }
            .flex { display: flex; }
            .items-center { align-items: center; }
            .justify-center { justify-content: center; }
            .justify-end { justify-content: flex-end; }
            .flex-col { flex-direction: column; }
            
            /* Espaciados */
            .gap-2 { gap: 0.25rem; }
            .gap-4 { gap: 0.5rem; }
            .gap-16 { gap: 2rem; }
            .pb-4 { padding-bottom: 0.5rem; }
            .mb-2 { margin-bottom: 0.25rem; }
            .mb-3 { margin-bottom: 0.5rem; }
            .mb-6 { margin-bottom: 1rem; }
            .mb-10 { margin-bottom: 1.5rem; }
            .mt-0\\.5 { margin-top: 0.125rem; }
            .mt-1 { margin-top: 0.25rem; }
            .mt-1\\.5 { margin-top: 0.375rem; }
            .mt-2 { margin-top: 0.25rem; }
            .mt-3 { margin-top: 0.5rem; }
            .mt-4 { margin-top: 0.75rem; }
            .mt-8 { margin-top: 1.5rem; }
            .mt-20 { margin-top: 3rem; }
            .px-2 { padding-left: 0.25rem; padding-right: 0.25rem; }
            .px-4 { padding-left: 0.5rem; padding-right: 0.5rem; }
            .py-2 { padding-top: 0.25rem; padding-bottom: 0.25rem; }
            .py-3 { padding-top: 0.5rem; padding-bottom: 0.5rem; }
            .py-1\\.5 { padding-top: 0.375rem; padding-bottom: 0.375rem; }
            
            /* Anchos */
            .w-1\\/5 { width: 20%; }
            .w-\\[45\\%\\] { width: 45%; }
            .w-\\[35\\%\\] { width: 35%; }
            .w-56 { width: 14rem; }
            .w-24 { width: 4rem; }
            .h-20 { height: 3.5rem; }
            
            /* Texto */
            .text-center { text-align: center; }
            .text-right { text-align: right; }
            .text-left { text-align: left; }
            .text-justify { text-align: justify; }
            .font-bold { font-weight: 700; }
            .font-semibold { font-weight: 600; }
            .font-mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
            .uppercase { text-transform: uppercase; }
            .tracking-wide { letter-spacing: 0.025em; }
            .text-xs { font-size: 0.75rem; line-height: 1rem; }
            .text-sm { font-size: 0.875rem; line-height: 1.25rem; }
            .text-base { font-size: 1rem; line-height: 1.5rem; }
            .leading-tight { line-height: 1.25; }
            .leading-normal { line-height: 1.5; }
            .leading-relaxed { line-height: 1.625; }
            
            /* Tamaños específicos */
            .text-\\[8px\\] { font-size: 8px; line-height: 1.2; }
            .text-\\[9px\\] { font-size: 9px; line-height: 1.2; }
            .text-\\[10px\\] { font-size: 10px; line-height: 1.3; }
            .text-\\[11px\\] { font-size: 11px; line-height: 1.3; }
            .font-normal { font-weight: 400; }
            
            /* Colores */
            .text-white { color: #fff; }
            .text-amber-900 { color: #78350f; }
            .text-black { color: #000; }
            .text-gray-600 { color: #4b5563; }
            .text-gray-800 { color: #1f2937; }
            .bg-white { background-color: #fff; }
            .bg-blue-50 { background-color: #eff6ff; }
            .bg-gray-100 { background-color: #f3f4f6; }
            .bg-blue-600 { background-color: #2563eb; }
            
            /* Bordes */
            .border-2 { border-width: 2px; }
            .border-b-2 { border-bottom-width: 2px; }
            .border-gray-800 { border-color: #1f2937; }
            .rounded-lg { border-radius: 0.5rem; }
            
            /* Imágenes */
            .object-contain { object-fit: contain; }
            
            /* Tablas - Versión compacta para una sola hoja */
            table { 
              width: 100%; 
              border-collapse: collapse;
              font-size: 0.65rem;
            }
            
            thead {
              border-bottom-width: 2px;
              border-color: #1f2937;
            }
            
            th {
              text-align: left;
              padding: 0.2rem 0.3rem;
              font-weight: 700;
              font-size: 0.65rem;
            }
            
            th:last-child {
              text-align: right;
            }
            
            td {
              padding: 0.15rem 0.3rem;
              font-size: 0.65rem;
            }
            
            tbody tr {
              border-bottom: 1px solid #d1d5db;
            }
            
            /* Reducir márgenes entre secciones */
            .mb-6 { margin-bottom: 0.5rem; }
            .mt-6 { margin-top: 0.5rem; }
            .mb-3 { margin-bottom: 0.25rem; }
            .mt-3 { margin-top: 0.25rem; }
            .mb-4 { margin-bottom: 0.35rem; }
            .mt-4 { margin-top: 0.35rem; }
            .py-2 { padding-top: 0.15rem; padding-bottom: 0.15rem; }
            .px-3 { padding-left: 0.3rem; padding-right: 0.3rem; }
            
            /* Firmas más compactas */
            .mt-20 { margin-top: 1.5rem; }
            .w-56 { width: 16rem; }
            .gap-16 { gap: 1.5rem; }
            
            /* Firmas */
            .print-firmas {
              page-break-inside: avoid;
            }
            
            strong {
              font-weight: 700;
            }
          </style>
        </head>
        <body>
          ${contenidoImprimir.innerHTML}
        </body>
        </html>
      `)

      ventanaImpresion.document.close()

      // Esperar a que cargue y abrir diálogo de impresión
      ventanaImpresion.onload = () => {
        setTimeout(() => {
          ventanaImpresion.print()
        }, 250)
      }
    } else {
      alert('No se pudo abrir la ventana de impresión. Verifique el bloqueador de ventanas emergentes.')
    }
  }

  // Mostrar indicador de carga mientras se obtienen datos de empresa, responsables y rubros
  if (loadingEmpresa || loadingResponsables || loadingRubros) {
    return (
      <div className="fixed inset-0 z-[9999] flex items-center justify-center">
        <div className="absolute inset-0 bg-black/70" onClick={onCerrar}></div>
        <div className="relative z-[2] bg-pres-bg-card w-[90%] max-w-[21cm] max-h-[90vh] overflow-y-auto rounded-lg shadow-2xl">
          <div className="flex justify-between items-center p-4 bg-pres-bg-inset border-b border-pres-border rounded-t-lg">
            <h3 className="text-lg font-bold text-pres-text">Cargando vista previa...</h3>
            <Button onClick={onCerrar} variant="outline" size="sm">
              <X className="h-4 w-4" />
              Cerrar
            </Button>
          </div>
        </div>
      </div>
    )
  }

  // Obtener responsables para CDP
  const responsablesCDP = responsables.filter(r => r.rol_en_cdp)

  // Buscar responsable que elabora/proyecta (valores: ELABORO, ELABORA o display contiene 'elabor')
  const responsableElabora = responsablesCDP.find(r =>
    r.rol_en_cdp === 'ELABORO' || r.rol_en_cdp === 'ELABORA' || r.rol_en_cdp_display?.toLowerCase().includes('elabor')
  )

  // Buscar responsable que revisa/aprueba (valores: APROBO, APRUEBA, REVISO o display contiene 'aprob'/'revis')
  const responsableAprueba = responsablesCDP.find(r =>
    r.rol_en_cdp === 'APROBO' || r.rol_en_cdp === 'APRUEBA' || r.rol_en_cdp === 'REVISO' ||
    r.rol_en_cdp_display?.toLowerCase().includes('aprob') || r.rol_en_cdp_display?.toLowerCase().includes('revis')
  )

  return (
    <div className="fixed inset-0 z-[9999] flex items-center justify-center">
      {/* Fondo semitransparente */}
      <div
        className="absolute inset-0 bg-black/70 z-[1]"
        onClick={onCerrar}
      ></div>

      {/* Contenedor del reporte */}
      <div className="relative z-[2] bg-white w-[90%] max-w-[21cm] max-h-[90vh] overflow-y-auto rounded-lg shadow-2xl md:w-[95%] md:max-h-[85vh] print:static print:w-full print:max-w-none print:max-h-none print:overflow-visible print:rounded-none print:shadow-none">

        {/* Barra de acciones (NO SE IMPRIME) */}
        <div className="flex justify-between items-center p-4 bg-pres-bg-inset border-b border-pres-border rounded-t-lg print:hidden">
          <h3 className="text-lg font-bold text-pres-text">Vista Previa - CDP</h3>
          <div className="flex gap-2">
            <Button
              onClick={handleImprimir}
              variant="default"
              size="sm"
              className="gap-2"
            >
              <Printer className="h-4 w-4" />
              Imprimir
            </Button>
            <Button
              onClick={onCerrar}
              variant="outline"
              size="sm"
              className="gap-2"
            >
              <X className="h-4 w-4" />
              Cerrar
            </Button>
          </div>
        </div>

        {/* Contenido del reporte (SE IMPRIME) */}
        <div className="print-content p-8 bg-white font-sans text-xs leading-relaxed text-black print:p-5">
          <div className="max-w-7xl mx-auto">

            {/* ENCABEZADO - Diseño exacto del modelo con Tailwind */}
            <div className="w-full border-b-2 border-gray-800 pb-4 mb-6">
              <div className="flex items-center gap-4">
                {/* Sección 1: Logotipo - 20% */}
                <div className="w-1/5 flex items-center justify-center">
                  {empresa?.logotipo_url ? (
                    <img
                      src={empresa.logotipo_url}
                      alt={`Logo ${empresa.nombre}`}
                      className="w-24 h-20 object-contain rounded-lg"
                    />
                  ) : (
                    <div className="w-24 h-20 bg-blue-600 rounded-lg flex items-center justify-center">
                      <span className="text-white font-bold text-base">LOGO</span>
                    </div>
                  )}
                </div>

                {/* Sección 2: Datos de la Empresa - 45% */}
                <div className="w-[45%] flex flex-col justify-center text-center px-2">
                  <p className="mb-1 font-bold text-amber-900 text-[11px] leading-tight">
                    {empresa?.nombre?.toUpperCase() || 'MINISTERIO DE HACIENDA Y CRÉDITO PÚBLICO'}
                  </p>
                  <p className="text-amber-900 text-[9px] leading-tight">{empresa?.direccion || 'Carrera 8 No. 6C-38, Bogotá D.C., Colombia'}</p>
                  <p className="text-amber-900 text-[9px] leading-tight mt-0.5">Tel: {empresa?.telefono || '(601) 381-1700'}</p>
                  <p className="text-amber-900 text-[9px] leading-tight mt-0.5">{empresa?.email || 'contacto@minhacienda.gov.co'}</p>
                </div>

                {/* Sección 3: Nombre del Documento - 35% */}
                <div className="w-[35%] flex flex-col items-center justify-center bg-gray-100 border-2 border-gray-800 py-3 px-4">
                  <h1 className="text-center uppercase tracking-wide text-[11px] font-bold leading-tight">
                    CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL
                  </h1>
                  <p className="mt-2 text-center font-bold text-sm">
                    {cdp.numero_cdp || 'CD-2025-0001'}
                  </p>
                </div>
              </div>
            </div>

            {/* Fecha - alineada a la derecha */}
            <div className="flex justify-end mt-4 mb-3">
              <p className="text-xs">Fecha: {formatearFecha(cdp.fecha_expedicion || cdp.fecha_elaboracion)}</p>
            </div>

            {/* Párrafo introductorio */}
            <div className="mt-4 mb-3">
              <p className="text-justify text-xs leading-normal">
                Que en el presupuesto de gastos de la <strong>{empresa?.nombre || 'ENTIDAD PÚBLICA'}</strong>, vigencia fiscal <strong>{cdp.vigencia_fiscal || 'N/A'}</strong>, se genera una Disponibilidad Presupuestal por concepto de:
              </p>
            </div>

            {/* Objeto del gasto - en mayúsculas */}
            <div className="mt-3 mb-3">
              <p className="text-justify text-xs leading-normal font-bold">
                {cdp.objeto_gasto?.toUpperCase()}
              </p>
            </div>

            {/* Valor en letras */}
            <div className="mt-3 mb-3">
              <p className="text-xs">
                Por Valor de: <strong>{numeroALetras(cdp.valor_solicitado)} PESOS M/CTE ($ {formatearValor(cdp.valor_solicitado)})</strong>
              </p>
            </div>

            {/* Detalle */}
            <div className="mt-3 mb-3">
              <p className="text-xs">De acuerdo con el siguiente detalle:</p>
            </div>

            {/* Tabla del árbol presupuestal */}
            <div className="mt-8 mb-10">
              <table className="w-full border-collapse text-xs">
                <thead className="border-b-2 border-gray-800">
                  <tr>
                    <th className="text-left py-2 px-2 font-bold w-1/5">Rubro</th>
                    <th className="text-left py-2 px-2 font-bold w-3/5">Concepto</th>
                    <th className="text-right py-2 px-2 font-bold w-1/5">Valor</th>
                  </tr>
                </thead>
                <tbody>
                  {renderArbolPresupuestal()}
                </tbody>
              </table>
            </div>

            {/* Sección de firmas - Compacta y horizontal */}
            <div className="mt-20 mb-6 print:break-inside-avoid">
              <div className="flex justify-center gap-16">
                {/* Elaboró */}
                <div className="flex flex-col items-center w-56">
                  <div className="w-full border-t-2 border-gray-800 mb-2"></div>
                  <p className="text-center text-[11px] text-gray-800 font-bold mt-1 leading-tight uppercase">
                    {responsableElabora
                      ? responsableElabora.nombre_completo || responsableElabora.nombre_manual
                      : cdp.elaborado_por_nombre || cdp.elaborado_por || 'Nombre y Cargo'}
                  </p>
                  {(responsableElabora?.cargo || responsableElabora?.cargo_manual) && (
                    <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                      {responsableElabora.cargo || responsableElabora.cargo_manual}
                    </p>
                  )}
                  <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Elaboró</p>
                </div>

                {/* Revisó / Aprobó */}
                <div className="flex flex-col items-center w-56">
                  <div className="w-full border-t-2 border-gray-800 mb-2"></div>
                  <p className="text-center text-[11px] text-gray-800 font-bold mt-1 leading-tight uppercase">
                    {responsableAprueba
                      ? responsableAprueba.nombre_completo || responsableAprueba.nombre_manual
                      : cdp.aprobado_por || 'Nombre y Cargo'}
                  </p>
                  {(responsableAprueba?.cargo || responsableAprueba?.cargo_manual) && (
                    <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                      {responsableAprueba.cargo || responsableAprueba.cargo_manual}
                    </p>
                  )}
                  <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Revisó / Aprobó</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>


    </div>
  )
}

export default memo(VistaPreviewCDP)
