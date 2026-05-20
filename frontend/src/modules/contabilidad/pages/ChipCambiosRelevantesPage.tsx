import React, { useState } from 'react'
import {
  Loader2,
  FileText,
  Download,
  AlertTriangle,
  Info,
  Search,
  TrendingUp,
  TrendingDown,
  Minus,
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Input } from '@/components/ui/input'
import LayoutContabilidad from '../components/LayoutContabilidad'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useDetectarCambios, useGenerarCGN2025005 } from '../hooks/useChipCambiosRelevantes'
import type { CambioDetectado, ImpactoCambio } from '../types/chip-cambios-relevantes.types'

const IMPACTO_BADGE: Record<ImpactoCambio, { label: string; className: string; icon: React.ReactNode }> = {
  POSITIVO: {
    label: 'Positivo',
    className: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    icon: <TrendingUp className="h-3 w-3" />,
  },
  NEGATIVO: {
    label: 'Negativo',
    className: 'bg-red-100 text-red-800 border-red-200',
    icon: <TrendingDown className="h-3 w-3" />,
  },
  NEUTRO: {
    label: 'Neutro',
    className: 'bg-gray-100 text-gray-700 border-gray-200',
    icon: <Minus className="h-3 w-3" />,
  },
}

function formatCOP(valor: string): string {
  const num = parseFloat(valor)
  if (isNaN(num)) return valor
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    maximumFractionDigits: 2,
  }).format(num)
}

const ChipCambiosRelevantesPage: React.FC = () => {
  const { vigenciaActual } = useVigenciaContext()
  const anioActual = vigenciaActual?.anio ?? new Date().getFullYear()

  const [vigencia, setVigencia] = useState(anioActual)
  const [filtro, setFiltro] = useState('')
  const [cambiosDetectados, setCambiosDetectados] = useState<CambioDetectado[]>([])
  const [ultimaVigencia, setUltimaVigencia] = useState<number | null>(null)

  const detectar = useDetectarCambios()
  const generar = useGenerarCGN2025005()

  const handleDetectar = () => {
    detectar.mutate(
      { vigencia },
      {
        onSuccess: (data) => {
          setCambiosDetectados(data.cambios)
          setUltimaVigencia(data.vigencia)
          setFiltro('')
        },
      }
    )
  }

  const handleGenerar = () => {
    generar.mutate({ vigencia })
  }

  const cambiosFiltrados = filtro.trim()
    ? cambiosDetectados.filter((c) =>
        c.codigo_cuenta.toLowerCase().includes(filtro.toLowerCase())
      )
    : cambiosDetectados

  const erroresGeneracion = generar.data?.errores ?? []
  const sincrResult = generar.data?.sincronizacion

  return (
    <LayoutContabilidad
      title="CHIP — CGN2025_005 Cambios Relevantes"
      subtitle="Detecta variaciones significativas entre vigencias (>20% y >10 SMMLV) y genera el archivo plano para CHIP"
    >
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* ── Tabla de cambios detectados ──────────────────────────────── */}
        <Card className="lg:col-span-2 border-t-4 border-t-orange-500">
          <CardHeader className="border-b bg-gray-50/50">
            <div className="flex items-center justify-between gap-4">
              <div>
                <CardTitle className="text-xl font-bold flex items-center gap-2">
                  Cambios Detectados
                  {ultimaVigencia && (
                    <Badge variant="outline" className="bg-orange-50 text-orange-700">
                      {cambiosDetectados.length} cambios — vigencia {ultimaVigencia}
                    </Badge>
                  )}
                </CardTitle>
                <CardDescription>
                  Variaciones significativas entre vigencia {vigencia - 1} y {vigencia}
                </CardDescription>
              </div>
              {cambiosDetectados.length > 0 && (
                <Input
                  placeholder="Filtrar por código PUC..."
                  className="w-64"
                  value={filtro}
                  onChange={(e) => setFiltro(e.target.value)}
                />
              )}
            </div>
          </CardHeader>

          <CardContent className="p-0">
            {detectar.isPending ? (
              <div className="flex flex-col items-center justify-center py-32 gap-4">
                <Loader2 className="h-10 w-10 animate-spin text-orange-500" />
                <p className="text-muted-foreground font-medium">Analizando variaciones...</p>
              </div>
            ) : cambiosDetectados.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-24 gap-3 text-muted-foreground">
                <Search className="h-12 w-12 opacity-30" />
                <p className="font-medium">Sin cambios cargados</p>
                <p className="text-sm">
                  Selecciona la vigencia y presiona <strong>Detectar Cambios</strong>
                </p>
              </div>
            ) : (
              <div className="max-h-[600px] overflow-y-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-[110px]">Código PUC</TableHead>
                      <TableHead className="text-right">Saldo Anterior</TableHead>
                      <TableHead className="text-right">Saldo Actual</TableHead>
                      <TableHead className="text-right">Variación $</TableHead>
                      <TableHead className="w-[90px] text-right">Var. %</TableHead>
                      <TableHead className="w-[110px] text-center">Impacto</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {cambiosFiltrados.map((c) => {
                      const impacto = IMPACTO_BADGE[c.impacto]
                      const varPct = parseFloat(c.variacion_porcentual)
                      return (
                        <TableRow key={c.codigo_cuenta}>
                          <TableCell className="font-mono text-xs font-bold">
                            {c.codigo_cuenta}
                          </TableCell>
                          <TableCell className="text-right text-sm tabular-nums">
                            {formatCOP(c.saldo_anterior)}
                          </TableCell>
                          <TableCell className="text-right text-sm tabular-nums font-semibold">
                            {formatCOP(c.saldo_actual)}
                          </TableCell>
                          <TableCell
                            className={`text-right text-sm tabular-nums ${
                              parseFloat(c.variacion_absoluta) >= 0
                                ? 'text-emerald-700'
                                : 'text-red-600'
                            }`}
                          >
                            {formatCOP(c.variacion_absoluta)}
                          </TableCell>
                          <TableCell
                            className={`text-right text-sm font-bold ${
                              varPct >= 0 ? 'text-emerald-700' : 'text-red-600'
                            }`}
                          >
                            {varPct > 0 ? '+' : ''}
                            {varPct.toFixed(1)}%
                          </TableCell>
                          <TableCell className="text-center">
                            <Badge
                              variant="outline"
                              className={`inline-flex items-center gap-1 text-[11px] ${impacto.className}`}
                            >
                              {impacto.icon}
                              {impacto.label}
                            </Badge>
                          </TableCell>
                        </TableRow>
                      )
                    })}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>

        {/* ── Columna derecha: acciones ─────────────────────────────────── */}
        <div className="space-y-6">
          {/* Panel de control */}
          <Card className="border-t-4 border-t-orange-500">
            <CardHeader>
              <CardTitle className="text-lg font-bold flex items-center gap-2">
                <FileText className="h-5 w-5 text-orange-500" />
                CGN2025_005
              </CardTitle>
              <CardDescription>
                Cambios Relevantes de Estadísticas GFP para CHIP
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-xs font-bold text-muted-foreground">Vigencia</label>
                <Input
                  type="number"
                  value={vigencia}
                  onChange={(e) => setVigencia(Number(e.target.value))}
                  min={2020}
                  max={anioActual}
                />
                <p className="text-[10px] text-muted-foreground mt-1">
                  Compara {vigencia - 1} vs {vigencia}
                </p>
              </div>

              <Button
                variant="outline"
                className="w-full h-10 border-orange-300 text-orange-700 hover:bg-orange-50"
                disabled={detectar.isPending}
                onClick={handleDetectar}
              >
                {detectar.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Search className="mr-2 h-4 w-4" />
                )}
                Detectar Cambios
              </Button>

              <Button
                className="w-full bg-orange-500 hover:bg-orange-600 h-11"
                disabled={generar.isPending}
                onClick={handleGenerar}
              >
                {generar.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Download className="mr-2 h-4 w-4" />
                )}
                Generar CGN2025_005.txt
              </Button>

              <p className="text-[10px] text-muted-foreground text-center">
                Umbral: variación &gt;20% Y &gt;10 SMMLV
              </p>
            </CardContent>
          </Card>

          {/* Resultado de sincronización */}
          {sincrResult && (
            <Card className="border border-slate-200">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-bold text-slate-700">
                  Última sincronización
                </CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-3 gap-2 text-center">
                {([
                  ['Creados', sincrResult.creados, 'text-emerald-600'],
                  ['Actualizados', sincrResult.actualizados, 'text-blue-600'],
                  ['Eliminados', sincrResult.eliminados, 'text-red-500'],
                ] as [string, number, string][]).map(([label, val, cls]) => (
                  <div key={label}>
                    <p className={`text-xl font-bold ${cls}`}>{val}</p>
                    <p className="text-[10px] text-muted-foreground">{label}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* Advertencias de generación */}
          {erroresGeneracion.length > 0 && (
            <Alert className="bg-amber-50 border-amber-200">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              <AlertTitle className="text-amber-800">Advertencias</AlertTitle>
              <AlertDescription className="text-xs text-amber-700 space-y-1 mt-1">
                {erroresGeneracion.map((e, i) => (
                  <p key={i}>{e}</p>
                ))}
              </AlertDescription>
            </Alert>
          )}

          {/* Flujo de uso */}
          <Alert className="bg-orange-50/50 border-orange-200">
            <Info className="h-4 w-4 text-orange-700" />
            <AlertTitle className="text-orange-800">Flujo de uso</AlertTitle>
            <AlertDescription className="text-xs text-orange-700 space-y-1 mt-2">
              <p>1. Selecciona la vigencia a reportar.</p>
              <p>2. Presiona <strong>Detectar Cambios</strong> para revisar las variaciones.</p>
              <p>3. Verifica que los cambios significativos sean correctos.</p>
              <p>4. Presiona <strong>Generar CGN2025_005.txt</strong> para descargar.</p>
              <p>5. Carga el archivo .txt en el portal CHIP del CGN.</p>
            </AlertDescription>
          </Alert>
        </div>
      </div>
    </LayoutContabilidad>
  )
}

export default ChipCambiosRelevantesPage
