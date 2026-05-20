/**
 * DemoComprobanteEgreso.tsx
 * 
 * Componente de demostración con datos de ejemplo de la Personería Municipal de Albán.
 * Muestra 4 variantes del comprobante universal:
 *   1. Aportes seguridad social (ASOPAGOS) — con APORTES EMPLEADOS
 *   2. Sueldo empleado (nómina individual) — con RETENCIONES
 *   3. Contratista CPS — con RETENCIONES municipales
 *   4. Gasto general (sin retenciones)
 */

import { useState } from 'react'
import ComprobanteEgresoUniversal from './ComprobanteEgresoUniversal'
import type { ComprobanteEgresoData } from './comprobante-egreso.types'

const ENTIDAD_DEMO = {
  razon_social: 'PERSONERÍA MUNICIPAL DE ALBÁN',
  nit: '814002965-4',
  direccion: 'Centro Administrativo Municipal "CAM" Calle 4 No. 2-04',
  telefono: '3166968618',
  codigo_postal: '521050',
  logotipo_url: null,
}

const FIRMANTES_DEMO = [
  { nombre: 'AMADO MAURICIO GUTIERREZ GUTIERREZ', cargo: 'Personero' },
  { nombre: 'ANGELA YAMILDE ZAMBRANO CERON', cargo: 'Secretaria' },
]

/** 1. Aportes seguridad social — ASOPAGOS */
const demoAportes: ComprobanteEgresoData = {
  entidad: ENTIDAD_DEMO,
  numero_comprobante: '20250001',
  fecha: '2025-01-09',
  tercero: { nombre: 'ASOPAGOS SA', identificacion: '900319291', direccion: 'Bogota D. C.', telefono: '6014875111' },
  numero_egreso_presupuestal: '20250001',
  items: [
    { codigo: '2.1.1.01.02.001', nombre: 'Aportes a seguridad social en pensiones', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 127735, contracredito: 0 },
    { codigo: '2.1.1.01.02.002', nombre: 'Aportes a seguridad social en salud', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 92824, contracredito: 0 },
    { codigo: '2.1.1.01.02.004', nombre: 'Aportes a cajas de compensación familiar', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 38500, contracredito: 0 },
    { codigo: '2.1.1.01.02.005', nombre: 'Aportes generales al sistema de riesgos', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 5100, contracredito: 0 },
    { codigo: '2.1.1.01.02.006', nombre: 'Aportes al ICBF', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 29000, contracredito: 0 },
    { codigo: '2.1.1.01.02.007', nombre: 'Aportes al SENA', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 4900, contracredito: 0 },
    { codigo: '2.1.1.01.02.008', nombre: 'Aportes a la ESAP', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 4900, contracredito: 0 },
    { codigo: '2.1.1.01.02.009', nombre: 'Aportes a escuelas industriales e institutos técnicos', doc_afectado: 'Obligación Pptal', numero_doc: '202500099', credito: 9700, contracredito: 0 },
  ],
  total_credito: 312659,
  total_contracredito: 0,
  tipo_descuentos: 'APORTES_EMPLEADOS',
  descuentos: [
    { concepto: 'Aportes a la seguridad social en pensiones', valor: 27376 },
    { concepto: 'Aportes a la seguridad social en salud', valor: 27376 },
    { concepto: 'Aporte Fondo de Pensiones', valor: 4989 },
  ],
  neto_pagar: 372400,
  firmantes: [...FIRMANTES_DEMO, { nombre: 'ASOPAGOS SA', cargo: 'Beneficiario - NIT/CC' }],
  info_pago: {
    medio_pago: 'TRANSFERENCIA',
    medio_pago_display: 'Transferencia Bancaria',
    banco: 'Banco Agrario de Colombia',
    tipo_cuenta: 'CORRIENTE',
    numero_cuenta: '30080001258-3',
    titular_cuenta: 'ASOPAGOS SA',
    numero_referencia: 'TX-20250109-0014',
  },
}

/** 2. Sueldo empleado — Amado Mauricio */
const demoNomina: ComprobanteEgresoData = {
  entidad: ENTIDAD_DEMO,
  numero_comprobante: '20250017',
  fecha: '2025-01-30',
  tercero: { nombre: 'AMADO MAURICIO GUTIERREZ GUTIERREZ', identificacion: '1081594227', direccion: 'Vereda El Salado', telefono: '3126506831' },
  numero_egreso_presupuestal: '20250017',
  items: [
    { codigo: '2.1.1.01.01.001.01', nombre: 'Sueldo básico', doc_afectado: 'Obligación Pptal', numero_doc: '20250009', credito: 5874967, contracredito: 0 },
  ],
  total_credito: 5874967,
  total_contracredito: 0,
  tipo_descuentos: 'RETENCIONES',
  descuentos: [
    { concepto: 'Pensión 4%', base: 5874967, porcentaje: 4, valor: 234999 },
    { concepto: 'Salud 4%', base: 5874967, porcentaje: 4, valor: 234999 },
    { concepto: 'AFP', base: 5874967, porcentaje: 1, valor: 58800 },
  ],
  neto_pagar: 5346169,
  firmantes: [...FIRMANTES_DEMO, { nombre: 'AMADO MAURICIO GUTIERREZ GUTIERREZ', cargo: 'Beneficiario - NIT/CC' }],
  info_pago: {
    medio_pago: 'CHEQUE',
    medio_pago_display: 'Cheque',
    banco: 'Banco Agrario de Colombia',
    tipo_cuenta: 'CORRIENTE',
    numero_cuenta: '30080001258-3',
    titular_cuenta: 'PERSONERÍA MUNICIPAL DE ALBÁN',
    numero_cheque: 'CH-005427',
  },
}

/** 3. Contratista CPS — David Ordóñez */
const demoContratista: ComprobanteEgresoData = {
  entidad: ENTIDAD_DEMO,
  numero_comprobante: '20250025',
  fecha: '2025-02-05',
  tercero: { nombre: 'DAVID ORDÓÑEZ ALMEIDA', identificacion: '1081595083', direccion: 'Los Robles' },
  numero_egreso_presupuestal: '20250025',
  items: [
    { codigo: '2.1.2.02.02.007.01', nombre: 'Servicios profesionales financieros y contables', doc_afectado: 'Obligación Pptal', numero_doc: '20250008', credito: 1423500, contracredito: 0 },
  ],
  total_credito: 1423500,
  total_contracredito: 0,
  tipo_descuentos: 'RETENCIONES',
  descuentos: [
    { concepto: 'Pro-Udenar', base: 1423500, porcentaje: 0.5, valor: 7118 },
    { concepto: 'Pro-Cultura', base: 1423500, porcentaje: 0.5, valor: 7118 },
    { concepto: 'Pro-Deportes', base: 1423500, porcentaje: 2, valor: 28470 },
    { concepto: 'Pro-Adulto Mayor', base: 1423500, porcentaje: 4, valor: 56940 },
  ],
  neto_pagar: 1323855,
  firmantes: [...FIRMANTES_DEMO, { nombre: 'DAVID ORDÓÑEZ ALMEIDA', cargo: 'Beneficiario - NIT/CC' }],
  info_pago: {
    medio_pago: 'CONSIGNACION',
    medio_pago_display: 'Consignación Bancaria',
    banco: 'Banco de Bogotá',
    tipo_cuenta: 'AHORROS',
    numero_cuenta: '241-67890-12',
    titular_cuenta: 'DAVID ORDÓÑEZ ALMEIDA',
    numero_referencia: 'CSG-20250205-001',
  },
}

/** 4. Gastos bancarios — sin retenciones */
const demoGasto: ComprobanteEgresoData = {
  entidad: ENTIDAD_DEMO,
  numero_comprobante: '20250020',
  fecha: '2025-01-31',
  tercero: { nombre: 'BANCO AGRARIO DE COLOMBIA', identificacion: '1081594227', direccion: 'Sucursal San José de Albán', telefono: '(601) 594 8500' },
  numero_egreso_presupuestal: '20250020',
  items: [
    { codigo: '2.1.2.02.02.007.04', nombre: 'Gastos Bancarios', doc_afectado: 'Obligación Pptal', numero_doc: '20250015', credito: 120701, contracredito: 0 },
  ],
  total_credito: 120701,
  total_contracredito: 0,
  tipo_descuentos: 'NINGUNO',
  descuentos: [],
  neto_pagar: 120701,
  firmantes: [...FIRMANTES_DEMO, { nombre: 'BANCO AGRARIO DE COLOMBIA', cargo: 'Beneficiario - NIT/CC' }],
  info_pago: {
    medio_pago: 'EFECTIVO',
    medio_pago_display: 'Efectivo',
  },
}

const DEMOS = [
  { label: 'Aportes Seguridad Social', data: demoAportes, color: 'bg-blue-500' },
  { label: 'Sueldo Empleado (Nómina)', data: demoNomina, color: 'bg-green-500' },
  { label: 'Contratista CPS', data: demoContratista, color: 'bg-amber-500' },
  { label: 'Gasto General', data: demoGasto, color: 'bg-gray-500' },
]

export default function DemoComprobanteEgreso() {
  const [demoActiva, setDemoActiva] = useState<ComprobanteEgresoData | null>(null)

  return (
    <div className="p-6 space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-gray-800 dark:text-gray-100">
          Comprobante de Egreso Universal — Demo
        </h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          Datos de ejemplo basados en la Personería Municipal de Albán (Enero-Febrero 2025)
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {DEMOS.map(({ label, data, color }) => (
          <button
            key={data.numero_comprobante}
            onClick={() => setDemoActiva(data)}
            className="text-left p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:shadow-md transition-shadow bg-white dark:bg-gray-800"
          >
            <div className="flex items-center gap-3 mb-2">
              <div className={`w-3 h-3 rounded-full ${color}`} />
              <span className="text-sm font-semibold text-gray-700 dark:text-gray-200">{label}</span>
            </div>
            <div className="text-xs text-gray-500 dark:text-gray-400 space-y-0.5">
              <div>Comprobante: <span className="font-mono">{data.numero_comprobante}</span></div>
              <div>Tercero: {data.tercero.nombre}</div>
              <div>Neto: <span className="font-mono font-semibold text-gray-700 dark:text-gray-200">
                {new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(data.neto_pagar)}
              </span></div>
            </div>
          </button>
        ))}
      </div>

      {demoActiva && (
        <ComprobanteEgresoUniversal
          data={demoActiva}
          onCerrar={() => setDemoActiva(null)}
        />
      )}
    </div>
  )
}