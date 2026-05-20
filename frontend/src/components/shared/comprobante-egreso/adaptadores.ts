/**
 * Adaptadores para convertir datos de cada módulo al formato universal
 * del Comprobante de Egreso.
 *
 * Cada módulo (nómina, presupuestal, contratación, etc.) tiene sus propios
 * modelos; estos adaptadores normalizan la data a ComprobanteEgresoData.
 */

import type {
  ComprobanteEgresoData,
  DatosEntidad,
  DatosTercero,
  ItemEgresoPresupuestal,
  DescuentoRetencion,
  Firmante,
  TipoDescuentos,
} from './comprobante-egreso.types'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'

/**
 * Convierte datos de Empresa Gesprecon a DatosEntidad del comprobante
 */
export function empresaADatosEntidad(e: Empresa | null): DatosEntidad {
  if (!e) return {
    razon_social: 'EMPRESA',
    nit: '',
    direccion: '',
    telefono: '',
  }
  return {
    razon_social: e.razon_social || e.nombre,
    nit: e.nit,
    direccion: e.direccion || '',
    telefono: e.telefono || '',
    codigo_postal: undefined,
    logotipo_url: e.logotipo_url,
  }
}

/**
 * Crea el objeto ComprobanteEgresoData desde parámetros explícitos.
 * Útil cuando se construye el comprobante manualmente desde cualquier fuente.
 */
export function crearComprobanteEgreso(params: {
  entidad: DatosEntidad
  numero_comprobante: string
  fecha: string | Date
  tercero: DatosTercero
  numero_egreso_presupuestal?: string
  items: ItemEgresoPresupuestal[]
  tipo_descuentos?: TipoDescuentos
  descuentos?: DescuentoRetencion[]
  neto_pagar: number
  firmantes: Firmante[]
}): ComprobanteEgresoData {
  const total_credito = params.items.reduce((s, i) => s + i.credito, 0)
  const total_contracredito = params.items.reduce((s, i) => s + i.contracredito, 0)

  return {
    entidad: params.entidad,
    numero_comprobante: params.numero_comprobante,
    fecha: params.fecha,
    tercero: params.tercero,
    numero_egreso_presupuestal: params.numero_egreso_presupuestal,
    items: params.items,
    total_credito,
    total_contracredito,
    tipo_descuentos: params.tipo_descuentos ?? 'NINGUNO',
    descuentos: params.descuentos ?? [],
    neto_pagar: params.neto_pagar,
    firmantes: params.firmantes,
  }
}