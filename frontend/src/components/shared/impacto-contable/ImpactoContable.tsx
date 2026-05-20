/**
 * ImpactoContable.tsx
 *
 * Componente compartido para mostrar el impacto contable de un documento.
 * Muestra los comprobantes contables generados a partir de una referencia
 * (OP, PP, factura, contrato, periodo nómina, etc.)
 */
import React, { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { ChevronDown, ChevronUp, BookOpen, AlertCircle } from 'lucide-react'
import { useImpactoContable, type ComprobanteResumen } from './useImpactoContable'

/* ── Helpers ─────────────────────────────────────────────────────── */

const fmtCur = (v: string | number): string => {
  const n = Number(v)
  if (isNaN(n)) return '$ 0'
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(n)
}

const fmtFecha = (fecha: string): string => {
  if (!fecha) return 'N/A'
  try {
    const d = new Date(fecha + 'T00:00:00')
    return d.toLocaleDateString('es-CO', { day: '2-digit', month: '2-digit', year: 'numeric' })
  } catch {
    return fecha
  }
}

const estadoColor: Record<string, string> = {
  BORRADOR: 'bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-300',
  CONTABILIZADO: 'bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-300',
  ANULADO: 'bg-red-100 dark:bg-red-900/40 text-red-800 dark:text-red-300',
}

/* ── Props ───────────────────────────────────────────────────────── */

interface ImpactoContableProps {
  /** Código del módulo origen (ej: PRESUPUESTO_OP, NOMINA_APORTES, etc.) */
  referenciaModulo: string
  /** ID del documento origen */
  referenciaId: number
  /** Título personalizado (por defecto "Impacto Contable") */
  titulo?: string
  /** Clase CSS adicional para el contenedor */
  className?: string
}

/* ── Subcomponente: detalle de un comprobante ────────────────────── */

const DetalleComprobante: React.FC<{ comprobante: ComprobanteResumen }> = ({ comprobante }) => {
  const [expandido, setExpandido] = useState(false)

  return (
    <div className="border rounded-lg dark:border-gray-700 overflow-hidden">
      {/* Cabecera del comprobante */}
      <button
        onClick={() => setExpandido(!expandido)}
        className="w-full flex items-center justify-between p-3 hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors text-left"
      >
        <div className="flex items-center gap-3 min-w-0">
          <Badge className={estadoColor[comprobante.estado] || 'bg-gray-100 text-gray-800'}>
            {comprobante.estado}
          </Badge>
          <span className="font-medium text-sm truncate">
            {comprobante.tipo_codigo}-{comprobante.numero}
          </span>
          <span className="text-xs text-gray-500 dark:text-gray-400">
            {fmtFecha(comprobante.fecha)}
          </span>
        </div>
        <div className="flex items-center gap-4 shrink-0">
          <span className="text-sm font-medium text-green-700 dark:text-green-400">
            D: {fmtCur(comprobante.total_debito)}
          </span>
          <span className="text-sm font-medium text-blue-700 dark:text-blue-400">
            C: {fmtCur(comprobante.total_credito)}
          </span>
          {expandido ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </div>
      </button>

      {/* Concepto */}
      <div className="px-3 pb-2 text-xs text-gray-600 dark:text-gray-400 truncate">
        {comprobante.concepto}
      </div>

      {/* Asientos (expandible) */}
      {expandido && comprobante.asientos.length > 0 && (
        <div className="border-t dark:border-gray-700">
          <Table>
            <TableHeader>
              <TableRow className="text-xs">
                <TableHead className="py-2">Cuenta</TableHead>
                <TableHead className="py-2">Detalle</TableHead>
                <TableHead className="py-2 text-right">Débito</TableHead>
                <TableHead className="py-2 text-right">Crédito</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {comprobante.asientos.map((a) => (
                <TableRow key={a.id} className="text-xs">
                  <TableCell className="py-1.5">
                    <div className="font-mono">{a.cuenta_codigo}</div>
                    <div className="text-gray-500 dark:text-gray-400 truncate max-w-[200px]">
                      {a.cuenta_nombre}
                    </div>
                  </TableCell>
                  <TableCell className="py-1.5 text-gray-600 dark:text-gray-400">
                    {a.detalle || '—'}
                  </TableCell>
                  <TableCell className="py-1.5 text-right font-mono">
                    {Number(a.debito) > 0 ? fmtCur(a.debito) : ''}
                  </TableCell>
                  <TableCell className="py-1.5 text-right font-mono">
                    {Number(a.credito) > 0 ? fmtCur(a.credito) : ''}
                  </TableCell>
                </TableRow>
              ))}
              {/* Totales */}
              <TableRow className="text-xs font-bold border-t-2 dark:border-gray-600">
                <TableCell colSpan={2} className="py-1.5 text-right">
                  Totales
                </TableCell>
                <TableCell className="py-1.5 text-right font-mono">
                  {fmtCur(comprobante.total_debito)}
                </TableCell>
                <TableCell className="py-1.5 text-right font-mono">
                  {fmtCur(comprobante.total_credito)}
                </TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
      )}

      {expandido && comprobante.asientos.length === 0 && (
        <div className="border-t dark:border-gray-700 p-3 text-xs text-gray-500 dark:text-gray-400 italic">
          Sin asientos contables registrados
        </div>
      )}
    </div>
  )
}

/* ── Componente Principal ────────────────────────────────────────── */

export const ImpactoContable: React.FC<ImpactoContableProps> = ({
  referenciaModulo,
  referenciaId,
  titulo = 'Impacto Contable',
  className = '',
}) => {
  const { data: comprobantes, isLoading, error } = useImpactoContable(referenciaModulo, referenciaId)

  if (isLoading) {
    return (
      <Card className={`gesprecon-card-transparent border-0 ${className}`}>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <BookOpen className="w-5 h-5" />
            {titulo}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-gray-500" />
            Cargando comprobantes...
          </div>
        </CardContent>
      </Card>
    )
  }

  if (error) {
    return (
      <Card className={`gesprecon-card-transparent border-0 ${className}`}>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <BookOpen className="w-5 h-5" />
            {titulo}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-2 text-sm text-red-600 dark:text-red-400">
            <AlertCircle className="w-4 h-4" />
            Error al cargar impacto contable
          </div>
        </CardContent>
      </Card>
    )
  }

  if (!comprobantes || comprobantes.length === 0) {
    return (
      <Card className={`gesprecon-card-transparent border-0 ${className}`}>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <BookOpen className="w-5 h-5" />
            {titulo}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-gray-500 dark:text-gray-400 italic">
            No se han generado comprobantes contables para este documento.
          </p>
        </CardContent>
      </Card>
    )
  }

  // Totales globales
  const totalDebito = comprobantes.reduce((s, c) => s + Number(c.total_debito), 0)
  const totalCredito = comprobantes.reduce((s, c) => s + Number(c.total_credito), 0)

  return (
    <Card className={`gesprecon-card-transparent border-0 ${className}`}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <BookOpen className="w-5 h-5" />
            {titulo}
          </CardTitle>
          <div className="flex items-center gap-3 text-sm">
            <span className="text-gray-500 dark:text-gray-400">
              {comprobantes.length} comprobante{comprobantes.length > 1 ? 's' : ''}
            </span>
            <span className="font-medium text-green-700 dark:text-green-400">
              D: {fmtCur(totalDebito)}
            </span>
            <span className="font-medium text-blue-700 dark:text-blue-400">
              C: {fmtCur(totalCredito)}
            </span>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {comprobantes.map((c) => (
          <DetalleComprobante key={c.id} comprobante={c} />
        ))}
      </CardContent>
    </Card>
  )
}

export default ImpactoContable
