/**
 * Vista Previa de RP (Registro Presupuestal) para Impresión
 * Usa el mismo patrón del componente VistaPreviewCDP
 */

import React, { useState, useEffect } from 'react'
import { X, Printer } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { RP } from '../types/rp.types'
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'
import { responsablesService } from '@/modules/presupuestal/responsables/services/responsables.service'
import type { ResponsableLista } from '@/modules/presupuestal/responsables/types/responsables.types'
import { rubrosService } from '@/modules/presupuestal/presupuesto/services/rubrosService'
import { TipoPresupuesto } from '@/modules/presupuestal/shared/types/presupuestal.types'
import type { RubroPresupuestal } from '@/modules/presupuestal/shared/types/presupuestal.types'
import { logger } from '@/utils/logger'
import {
  TIPO_CONTRATO_LABELS,
  MODALIDAD_SELECCION_LABELS
} from '../types/rp.types'

interface VistaPreviewRPProps {
  rp: RP
  onCerrar: () => void
}

const VistaPreviewRP: React.FC<VistaPreviewRPProps> = ({ rp, onCerrar }) => {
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
        const data = await rubrosService.obtenerRubros(TipoPresupuesto.GASTO, rp.vigencia_fiscal)
        setRubrosPresupuestales(data)
      } catch (error) {
        logger.error('Error al cargar rubros presupuestales:', error)
      } finally {
        setLoadingRubros(false)
      }
    }

    if (rp.vigencia_fiscal) {
      cargarRubros()
    } else {
      setLoadingRubros(false)
    }
  }, [rp.vigencia_fiscal])

  // Cargar jerarquía desde catálogo oficial cuando tenemos los detalles
  useEffect(() => {
    const cargarJerarquiaCatalogo = async () => {
      // Obtener todos los códigos de los detalles del RP
      const codigos: string[] = []
      if (rp.detalles_rubro && rp.detalles_rubro.length > 0) {
        rp.detalles_rubro.forEach(detalle => {
          const codigo = detalle.rubro_codigo || ''
          if (codigo) codigos.push(codigo)
        })
      } else if (rp.cdp?.rubro_presupuestal_codigo || rp.cdp?.rubro_codigo_completo) {
        const codigo = rp.cdp?.rubro_presupuestal_codigo || rp.cdp?.rubro_codigo_completo || ''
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
  }, [rp.detalles_rubro, rp.cdp?.rubro_presupuestal_codigo, rp.cdp?.rubro_codigo_completo])

  // Formatear fecha a string legible (sin problemas de zona horaria)
  const formatearFecha = (fecha: string | Date | null | undefined): string => {
    if (!fecha) return ''

    // Si es string en formato YYYY-MM-DD, parsearlo directamente
    if (typeof fecha === 'string') {
      const partes = fecha.split('T')[0].split('-') // Tomar solo la parte de fecha
      if (partes.length === 3) {
        const [año, mes, dia] = partes
        return `${dia.padStart(2, '0')}/${mes.padStart(2, '0')}/${año}`
      }
    }

    // Si es Date object, usar UTC para evitar ajustes de zona horaria
    const date = typeof fecha === 'string' ? new Date(fecha) : fecha
    const año = date.getUTCFullYear()
    const mes = String(date.getUTCMonth() + 1).padStart(2, '0')
    const dia = String(date.getUTCDate()).padStart(2, '0')

    return `${dia}/${mes}/${año}`
  }

  // Formatear valor monetario con separadores de miles (punto) y sin decimales
  const formatearValor = (valor: number | undefined): string => {
    if (!valor) return '0'
    const valorStr = Math.floor(valor).toString()
    const partes = []
    let contador = 0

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

  // Construir árbol presupuestal completo a partir de los rubros del RP
  const construirArbolPresupuestal = () => {
    interface NodoArbol {
      codigo: string
      nombre: string
      valor: number
      nivel: number
      hijos: NodoArbol[]
    }

    // Crear un mapa de nombres de rubros desde los detalles del RP (prioridad)
    const nombresDesdeDetalles = new Map<string, string>()
    if (rp.detalles_rubro && rp.detalles_rubro.length > 0) {
      rp.detalles_rubro.forEach(detalle => {
        const codigo = detalle.rubro_codigo || ''
        const nombre = detalle.rubro_nombre || ''
        if (codigo && nombre) {
          nombresDesdeDetalles.set(codigo, nombre)
        }
      })
    }

    // Obtener códigos únicos de cuentas desde detalles_rubro del RP
    const codigosCuentasC: Array<{ codigo: string; valor: number }> = []

    if (rp.detalles_rubro && rp.detalles_rubro.length > 0) {
      rp.detalles_rubro.forEach(detalle => {
        const codigo = detalle.rubro_codigo || ''
        if (codigo) {
          codigosCuentasC.push({ codigo, valor: detalle.valor || 0 })
        }
      })
    } else if (rp.cdp?.rubro_presupuestal_codigo || rp.cdp?.rubro_codigo_completo) {
      const codigo = rp.cdp.rubro_presupuestal_codigo || rp.cdp.rubro_codigo_completo || ''
      codigosCuentasC.push({ codigo, valor: rp.valor_contrato || 0 })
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
          // 1. Nombre desde detalles del RP (para cuentas finales)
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
            valor: i === partes.length - 1 ? valor : 0, // Solo asignar valor a la cuenta final
            nivel: i + 1,
            hijos: []
          })
        } else if (i === partes.length - 1) {
          // Si el nodo ya existe y es la cuenta final, sumar el valor
          const nodo = nodosMap.get(codigoActual)!
          nodo.valor += valor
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
        return nodo.valor
      }
      const sumaHijos = nodo.hijos.reduce((sum, hijo) => sum + calcularAutosuma(hijo), 0)
      nodo.valor = sumaHijos
      return sumaHijos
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
      if (rp.detalles_rubro && rp.detalles_rubro.length > 0) {
        return rp.detalles_rubro.map((detalle, index) => {
          const codigo = detalle.rubro_codigo || ''
          const nombre = detalle.rubro_nombre || ''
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
          <td className="py-2 px-2 text-xs">{rp.cdp?.rubro_presupuestal_codigo || rp.cdp?.rubro_codigo_completo || ''}</td>
          <td className="py-2 px-2 text-xs">{rp.cdp?.rubro_presupuestal_nombre || 'Sin descripción'}</td>
          <td className="py-2 px-2 text-xs text-right">$ {formatearValor(rp.valor_contrato)}</td>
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
          <td className="py-1.5 px-2 text-xs text-left">{nodo.nombre}</td>
          <td className={`py-1.5 px-2 text-xs text-right ${!esCuentaFinal ? 'font-semibold' : ''}`}>
            $ {formatearValor(nodo.valor)}
          </td>
        </tr>
      )
    })
  }

  const handleImprimir = () => {
    const contenidoImprimir = document.querySelector('.print-content-rp')

    if (!contenidoImprimir) {
      alert('No se pudo obtener el contenido para imprimir')
      return
    }

    const ventanaImpresion = window.open('', '_blank', 'width=800,height=600')

    if (ventanaImpresion) {
      ventanaImpresion.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
          <meta charset="utf-8">
          <title>RP ${rp.numero_rp || 'Documento'}</title>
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
            .justify-between { justify-content: space-between; }
            .flex-col { flex-direction: column; }
            
            /* Espaciados */
            .gap-2 { gap: 0.25rem; }
            .gap-4 { gap: 0.5rem; }
            .gap-16 { gap: 2rem; }
            .pb-4 { padding-bottom: 0.5rem; }
            .mb-2 { margin-bottom: 0.25rem; }
            .mb-3 { margin-bottom: 0.5rem; }
            .mb-4 { margin-bottom: 0.75rem; }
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
            .w-1\\/2 { width: 50%; }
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
            .break-words { word-break: break-word; overflow-wrap: break-word; }
            .whitespace-normal { white-space: normal; }
            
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
            .text-gray-700 { color: #374151; }
            .text-gray-800 { color: #1f2937; }
            .bg-white { background-color: #fff; }
            .bg-blue-50 { background-color: #eff6ff; }
            .bg-gray-50 { background-color: #f9fafb; }
            .bg-gray-100 { background-color: #f3f4f6; }
            .bg-blue-600 { background-color: #2563eb; }
            
            /* Bordes */
            .border { border-width: 1px; }
            .border-2 { border-width: 2px; }
            .border-b-2 { border-bottom-width: 2px; }
            .border-gray-300 { border-color: #d1d5db; }
            .border-gray-800 { border-color: #1f2937; }
            .rounded-lg { border-radius: 0.5rem; }
            .rounded { border-radius: 0.25rem; }
            
            /* Textarea y campos de formulario */
            textarea {
              font-family: inherit;
              border: 1px solid #d1d5db;
              border-radius: 0.25rem;
              padding: 0.5rem;
              background-color: #fff;
              resize: none;
              overflow: hidden;
            }
            
            .min-h-\\[80px\\] { min-height: 80px; }
            .resize-none { resize: none; }
            .focus\\:outline-none:focus { outline: none; }
            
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

      ventanaImpresion.onload = () => {
        setTimeout(() => {
          ventanaImpresion.print()
        }, 250)
      }
    } else {
      alert('No se pudo abrir la ventana de impresión. Verifique el bloqueador de ventanas emergentes.')
    }
  }

  // Mostrar indicador de carga
  if (loadingEmpresa || loadingResponsables || loadingRubros) {
    return (
      <div className="fixed inset-0 z-[9999] flex items-center justify-center">
        <div className="absolute inset-0 bg-black/70" onClick={onCerrar}></div>
        <div className="relative z-[2] bg-white w-[90%] max-w-[21cm] max-h-[90vh] overflow-y-auto rounded-lg shadow-2xl">
          <div className="flex justify-between items-center p-4 bg-gray-100 border-b border-gray-300 rounded-t-lg">
            <h3 className="text-lg font-bold text-gray-800">Cargando vista previa...</h3>
            <Button onClick={onCerrar} variant="outline" size="sm">
              <X className="h-4 w-4" />
              Cerrar
            </Button>
          </div>
        </div>
      </div>
    )
  }

  // Obtener responsables para RP
  const responsablesRP = responsables.filter(r => r.rol_en_rp)

  // Buscar responsable que elabora/proyecta (valores: ELABORO, ELABORA o display contiene 'elabor')
  const responsableElabora = responsablesRP.find(r =>
    r.rol_en_rp === 'ELABORO' || r.rol_en_rp === 'ELABORA' || r.rol_en_rp_display?.toLowerCase().includes('elabor')
  )

  // Buscar responsable que revisa/aprueba (valores: APROBO, APRUEBA, REVISO o display contiene 'aprob'/'revis')
  const responsableAprueba = responsablesRP.find(r =>
    r.rol_en_rp === 'APROBO' || r.rol_en_rp === 'APRUEBA' || r.rol_en_rp === 'REVISO' ||
    r.rol_en_rp_display?.toLowerCase().includes('aprob') || r.rol_en_rp_display?.toLowerCase().includes('revis')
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
        <div className="flex justify-between items-center p-4 bg-gray-100 border-b border-gray-300 rounded-t-lg print:hidden">
          <h3 className="text-lg font-bold text-gray-800">Vista Previa - RP</h3>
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
        <div className="print-content-rp p-8 bg-white font-sans text-xs leading-relaxed text-black print:p-5">
          <div className="max-w-7xl mx-auto">

            {/* ENCABEZADO */}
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
                    {empresa?.nombre?.toUpperCase() || 'ENTIDAD PÚBLICA'}
                  </p>
                  <p className="text-amber-900 text-[9px] leading-tight">{empresa?.direccion || 'Dirección'}</p>
                  <p className="text-amber-900 text-[9px] leading-tight mt-0.5">Tel: {empresa?.telefono || 'Teléfono'}</p>
                  <p className="text-amber-900 text-[9px] leading-tight mt-0.5">{empresa?.email || 'email@entidad.gov.co'}</p>
                </div>

                {/* Sección 3: Nombre del Documento - 35% */}
                <div className="w-[35%] flex flex-col items-center justify-center bg-gray-100 border-2 border-gray-800 py-3 px-4">
                  <h1 className="text-center uppercase tracking-wide text-[11px] font-bold leading-tight">
                    REGISTRO PRESUPUESTAL
                  </h1>
                  <p className="mt-2 text-center font-bold text-sm">
                    {rp.numero_rp || 'RP-2025-0001'}
                  </p>
                </div>
              </div>
            </div>

            {/* Fecha - alineada a la derecha */}
            <div className="flex justify-end mt-4 mb-3">
              <p className="text-xs">Fecha: {formatearFecha(rp.fecha_expedicion)}</p>
            </div>

            {/* Párrafo introductorio */}
            <div className="mt-4 mb-3">
              <p className="text-justify text-xs leading-normal">
                Que en el presupuesto de gastos de la <strong>{empresa?.nombre || 'ENTIDAD PÚBLICA'}</strong>, vigencia fiscal <strong>{rp.vigencia_fiscal || 'N/A'}</strong>, se registra el presente Registro Presupuestal por concepto de:
              </p>
            </div>

            {/* Objeto del contrato - en mayúsculas */}
            <div className="mt-3 mb-3">
              <p className="text-justify text-xs leading-normal font-bold break-words whitespace-normal">
                {rp.objeto_contractual?.toUpperCase()}
              </p>
            </div>

            {/* Valor en letras */}
            <div className="mt-3 mb-3">
              <p className="text-xs">
                Por Valor de: <strong>{numeroALetras(rp.valor_contrato)} PESOS M/CTE ($ {formatearValor(rp.valor_contrato)})</strong>
              </p>
            </div>

            {/* INFORMACIÓN DEL CDP ORIGEN - Trazabilidad conforme D.111/96 Art. 71 */}
            <div className="mt-6 mb-6">
              <h3 className="text-xs font-bold mb-2 uppercase">Certificado de Disponibilidad Presupuestal (CDP) de Respaldo:</h3>
              <table className="w-full border border-gray-300 text-xs">
                <tbody>
                  <tr className="border-b border-gray-300">
                    <td className="py-2 px-3 font-semibold bg-blue-50 w-1/2">Número CDP:</td>
                    <td className="py-2 px-3 font-semibold">{rp.cdp_numero || rp.cdp?.numero_cdp || 'N/A'}</td>
                  </tr>
                  {(rp.cdp_fecha_expedicion || rp.cdp?.fecha_expedicion) && (
                    <tr className="border-b border-gray-300">
                      <td className="py-2 px-3 font-semibold bg-blue-50">Fecha Expedición CDP:</td>
                      <td className="py-2 px-3">{formatearFecha(rp.cdp_fecha_expedicion || rp.cdp?.fecha_expedicion)}</td>
                    </tr>
                  )}
                  {rp.valor_total_cdps && (
                    <tr className="border-b border-gray-300">
                      <td className="py-2 px-3 font-semibold bg-blue-50">Valor Total CDP(s):</td>
                      <td className="py-2 px-3">$ {formatearValor(rp.valor_total_cdps)}</td>
                    </tr>
                  )}
                  {rp.valor_diferencia > 0 && (
                    <>
                      <tr className="border-b border-gray-300">
                        <td className="py-2 px-3 font-semibold bg-blue-50">Valor Contrato:</td>
                        <td className="py-2 px-3">$ {formatearValor(rp.valor_contrato)}</td>
                      </tr>
                      <tr className="border-b border-gray-300">
                        <td className="py-2 px-3 font-semibold bg-blue-50">Diferencia (Liberada):</td>
                        <td className="py-2 px-3 text-green-700">$ {formatearValor(rp.valor_diferencia)}</td>
                      </tr>
                    </>
                  )}
                </tbody>
              </table>
              <p className="text-[8px] text-gray-500 mt-1 italic">
                * El Registro Presupuestal perfecciona el compromiso presupuestal conforme al Art. 71 del D.111/96 y Art. 41 de la Ley 80/93.
              </p>
            </div>

            {/* INFORMACIÓN DEL CONTRATISTA/BENEFICIARIO - Tabla de 2 columnas */}
            <div className="mt-6 mb-6">
              <h3 className="text-xs font-bold mb-2 uppercase">Información del Contratista/Beneficiario:</h3>
              <table className="w-full border border-gray-300 text-xs">
                <tbody>
                  <tr className="border-b border-gray-300">
                    <td className="py-2 px-3 font-semibold bg-gray-50 w-1/2">Nombre / Razón Social:</td>
                    <td className="py-2 px-3">{rp.beneficiario_nombre || rp.beneficiario_info?.nombre_completo || 'N/A'}</td>
                  </tr>
                  <tr className="border-b border-gray-300">
                    <td className="py-2 px-3 font-semibold bg-gray-50">Documento de Identificación:</td>
                    <td className="py-2 px-3">
                      {rp.beneficiario_documento || rp.beneficiario_info?.numero_identificacion || 'N/A'}
                      {rp.beneficiario_info?.tipo_identificacion && ` (${rp.beneficiario_info.tipo_identificacion})`}
                    </td>
                  </tr>
                  {rp.beneficiario_info?.email && (
                    <tr className="border-b border-gray-300">
                      <td className="py-2 px-3 font-semibold bg-gray-50">Correo Electrónico:</td>
                      <td className="py-2 px-3">{rp.beneficiario_info.email}</td>
                    </tr>
                  )}
                  {rp.beneficiario_info?.telefono && (
                    <tr className="border-b border-gray-300">
                      <td className="py-2 px-3 font-semibold bg-gray-50">Teléfono:</td>
                      <td className="py-2 px-3">{rp.beneficiario_info.telefono}</td>
                    </tr>
                  )}
                  {rp.beneficiario_info?.direccion && (
                    <tr className="border-b border-gray-300">
                      <td className="py-2 px-3 font-semibold bg-gray-50">Dirección:</td>
                      <td className="py-2 px-3">{rp.beneficiario_info.direccion}</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* INFORMACIÓN CONTRACTUAL - Tabla de 2 columnas */}
            <div className="mt-6 mb-6">
              <h3 className="text-xs font-bold mb-2 uppercase">Información Contractual:</h3>
              <table className="w-full border border-gray-300 text-xs">
                <tbody>
                  {rp.numero_contrato && (
                    <tr className="border-b border-gray-300">
                      <td className="py-2 px-3 font-semibold bg-gray-50 w-1/2">Número de Contrato:</td>
                      <td className="py-2 px-3">{rp.numero_contrato}</td>
                    </tr>
                  )}
                  {rp.fecha_contrato && (
                    <tr className="border-b border-gray-300">
                      <td className="py-2 px-3 font-semibold bg-gray-50">Fecha de Suscripción:</td>
                      <td className="py-2 px-3">{formatearFecha(rp.fecha_contrato)}</td>
                    </tr>
                  )}
                  <tr className="border-b border-gray-300">
                    <td className="py-2 px-3 font-semibold bg-gray-50">Tipo de Contrato:</td>
                    <td className="py-2 px-3">{TIPO_CONTRATO_LABELS[rp.tipo_contrato] || rp.tipo_contrato}</td>
                  </tr>
                  <tr className="border-b border-gray-300">
                    <td className="py-2 px-3 font-semibold bg-gray-50">Modalidad de Selección:</td>
                    <td className="py-2 px-3">{MODALIDAD_SELECCION_LABELS[rp.modalidad_seleccion] || rp.modalidad_seleccion}</td>
                  </tr>
                  <tr className="border-b border-gray-300">
                    <td className="py-2 px-3 font-semibold bg-gray-50">Plazo de Ejecución:</td>
                    <td className="py-2 px-3">{rp.plazo_ejecucion} días ({rp.duracion_meses} {rp.duracion_meses === 1 ? 'mes' : 'meses'})</td>
                  </tr>
                  {rp.tiene_anticipo && (
                    <>
                      <tr className="border-b border-gray-300">
                        <td className="py-2 px-3 font-semibold bg-gray-50">Anticipo:</td>
                        <td className="py-2 px-3">$ {formatearValor(rp.valor_anticipo || 0)} ({rp.porcentaje_anticipo}%)</td>
                      </tr>
                      <tr className="border-b border-gray-300">
                        <td className="py-2 px-3 font-semibold bg-gray-50">Saldo del Contrato:</td>
                        <td className="py-2 px-3">$ {formatearValor(rp.valor_saldo_contrato)}</td>
                      </tr>
                    </>
                  )}
                </tbody>
              </table>
            </div>

            {/* Detalle presupuestal */}
            <div className="mt-6 mb-3">
              <p className="text-xs font-bold">De acuerdo con el siguiente detalle presupuestal:</p>
            </div>

            {/* Tabla del árbol presupuestal */}
            <div className="mt-4 mb-10">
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
                      : rp.usuario_solicita || 'Nombre y Cargo'}
                  </p>
                  {(responsableElabora?.cargo || responsableElabora?.cargo_manual) && (
                    <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                      {responsableElabora.cargo || responsableElabora.cargo_manual}
                    </p>
                  )}
                  <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Elaboró</p>
                </div>

                {/* Aprobó */}
                <div className="flex flex-col items-center w-56">
                  <div className="w-full border-t-2 border-gray-800 mb-2"></div>
                  <p className="text-center text-[11px] text-gray-800 font-bold mt-1 leading-tight uppercase">
                    {responsableAprueba
                      ? responsableAprueba.nombre_completo || responsableAprueba.nombre_manual
                      : rp.usuario_autoriza || 'Nombre y Cargo'}
                  </p>
                  {(responsableAprueba?.cargo || responsableAprueba?.cargo_manual) && (
                    <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                      {responsableAprueba.cargo || responsableAprueba.cargo_manual}
                    </p>
                  )}
                  <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Aprobó</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default VistaPreviewRP
