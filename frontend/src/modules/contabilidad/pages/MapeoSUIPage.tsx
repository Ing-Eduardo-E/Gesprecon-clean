/**
 * Página: Taxonomías XBRL SUI (R414 anual + IFE trimestral).
 *
 * Permite:
 *   - Visualizar las reglas de mapeo PUC→Excel oficial SSPD
 *   - Generar ZIP R414 anual para XBRL Express
 *   - Generar ZIP IFE trimestral para XBRL Express
 *
 * Las reglas son globales (catálogo); la personalización por empresa
 * se maneja en MapeoPersonalizadoEmpresa (iteración posterior).
 */

import React, { useMemo, useState } from 'react'
import {
  Loader2,
  FileArchive,
  Download,
  AlertTriangle,
  Info,
  Building2,
  CheckCircle2,
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import LayoutContabilidad from '../components/LayoutContabilidad'
import { useEmpresa } from '@/modules/gestion-empresas'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import {
  useReglasMapeo,
  useGenerarR414ZIP,
  useGenerarIFEZIP,
  agruparPorHoja,
} from '../hooks/useTaxonomiaSUI'
import type { CodigoTaxonomia, ReglaMapeoPUC } from '../types/taxonomia.types'

type Trimestre = 1 | 2 | 3 | 4

const TRIMESTRE_LABELS: Record<Trimestre, string> = {
  1: 'Q1 — Enero a Marzo (corte 31 mar)',
  2: 'Q2 — Abril a Junio (corte 30 jun)',
  3: 'Q3 — Julio a Septiembre (corte 30 sep)',
  4: 'Q4 — Octubre a Diciembre (corte 31 dic)',
}

const HOJA_LABELS: Record<string, string> = {
  // R414
  Hoja2: 'Estado de Situación Financiera',
  Hoja3: 'Estado de Resultados',
  Hoja16: 'FC01 Gastos Acueducto',
  Hoja17: 'FC01 Gastos Alcantarillado',
  Hoja18: 'FC01 Gastos Aseo',
  Hoja22: 'FC01 Gastos Total',
  // IFE tiene Hoja3 y Hoja4 (same keys, distinct taxonomy)
  Hoja4: 'Estado de Resultados (IFE)',
}

const MapeoSUIPage: React.FC = () => {
  const { empresa } = useEmpresa()
  const { vigenciaActual } = useVigenciaContext()
  const anioActual = vigenciaActual?.anio ?? new Date().getFullYear()

  const [taxonomiaActiva, setTaxonomiaActiva] = useState<CodigoTaxonomia>('R414')
  const [filtro, setFiltro] = useState('')
  const [vigencia, setVigencia] = useState(anioActual)
  const [trimestre, setTrimestre] = useState<Trimestre>(2)

  const esEICE = empresa?.isPrivada() ?? false

  const { data: reglas = [], isLoading } = useReglasMapeo(taxonomiaActiva)

  const generarR414 = useGenerarR414ZIP()
  const generarIFE = useGenerarIFEZIP()

  const reglasFiltradas = useMemo(() => {
    const q = filtro.toLowerCase().trim()
    if (!q) return reglas
    return reglas.filter(
      (r) =>
        r.label.toLowerCase().includes(q) ||
        r.hoja.toLowerCase().includes(q) ||
        r.puc_prefijos.some((p) => p.includes(q))
    )
  }, [reglas, filtro])

  const reglasPorHoja = useMemo(() => agruparPorHoja(reglasFiltradas), [reglasFiltradas])

  const handleGenerarR414 = () => {
    if (!esEICE) {
      return
    }
    generarR414.mutate({ vigencia })
  }

  const handleGenerarIFE = () => {
    if (!esEICE) {
      return
    }
    generarIFE.mutate({ vigencia, trimestre })
  }

  return (
    <LayoutContabilidad
      title="Taxonomías XBRL SUI"
      subtitle="Reglas de mapeo PUC→Excel oficial SSPD y generación de paquetes ZIP para XBRL Express"
    >
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* ── Columna izquierda: reglas ──────────────────────────── */}
        <Card className="lg:col-span-2 border-t-4 border-t-emerald-600">
          <CardHeader className="border-b bg-gray-50/50">
            <div className="flex items-center justify-between gap-4">
              <div>
                <CardTitle className="text-xl font-bold flex items-center gap-2">
                  Reglas de Mapeo
                  <Badge variant="outline" className="bg-emerald-50 text-emerald-700">
                    {reglas.length} reglas
                  </Badge>
                </CardTitle>
                <CardDescription>
                  Catálogo de conceptos oficiales SSPD y los prefijos PUC que contribuyen a cada uno
                </CardDescription>
              </div>
              <Input
                placeholder="Filtrar por concepto, hoja o PUC..."
                className="w-72"
                value={filtro}
                onChange={(e) => setFiltro(e.target.value)}
              />
            </div>

            <Tabs
              value={taxonomiaActiva}
              onValueChange={(v) => setTaxonomiaActiva(v as CodigoTaxonomia)}
              className="mt-4"
            >
              <TabsList>
                <TabsTrigger value="R414">R414 Anual</TabsTrigger>
                <TabsTrigger value="IFE">IFE Trimestral</TabsTrigger>
              </TabsList>
            </Tabs>
          </CardHeader>

          <CardContent className="p-0">
            {isLoading ? (
              <div className="flex flex-col items-center justify-center py-32 gap-4">
                <Loader2 className="h-10 w-10 animate-spin text-emerald-600" />
                <p className="text-muted-foreground font-medium">Cargando reglas...</p>
              </div>
            ) : reglas.length === 0 ? (
              <Alert className="m-6 bg-amber-50 border-amber-200">
                <AlertTriangle className="h-4 w-4" />
                <AlertTitle>Sin reglas cargadas</AlertTitle>
                <AlertDescription className="text-xs">
                  Ejecuta <code>python manage.py cargar_reglas_{taxonomiaActiva.toLowerCase()}</code>{' '}
                  en el backend para cargar el catálogo.
                </AlertDescription>
              </Alert>
            ) : (
              <div className="max-h-[650px] overflow-y-auto">
                {Object.entries(reglasPorHoja).map(([hoja, items]) => (
                  <HojaSeccion key={hoja} hoja={hoja} reglas={items} />
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* ── Columna derecha: generación ZIP ─────────────────────── */}
        <div className="space-y-6">
          {!esEICE && (
            <Alert className="bg-blue-50 border-blue-200">
              <Building2 className="h-4 w-4" />
              <AlertTitle>Información</AlertTitle>
              <AlertDescription className="text-xs">
                La generación de paquetes XBRL ZIP es exclusiva para empresas EICE.
              </AlertDescription>
            </Alert>
          )}

          {/* R414 Anual */}
          <Card className="border-t-4 border-t-emerald-600">
            <CardHeader>
              <CardTitle className="text-lg font-bold flex items-center gap-2">
                <FileArchive className="h-5 w-5 text-emerald-600" />
                R414 Anual
              </CardTitle>
              <CardDescription>
                ZIP con xlsx + xbrlt + xml + xbrl para cargar en XBRL Express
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
              </div>

              <Button
                className="w-full bg-emerald-600 hover:bg-emerald-700 h-11"
                disabled={!esEICE || generarR414.isPending}
                onClick={handleGenerarR414}
              >
                {generarR414.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Download className="mr-2 h-4 w-4" />
                )}
                Descargar ZIP R414
              </Button>
            </CardContent>
          </Card>

          {/* IFE Trimestral */}
          <Card className="border-t-4 border-t-blue-600">
            <CardHeader>
              <CardTitle className="text-lg font-bold flex items-center gap-2">
                <FileArchive className="h-5 w-5 text-blue-600" />
                IFE Trimestral
              </CardTitle>
              <CardDescription>
                Información Financiera Especial (YTD) para SUI
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-xs font-bold text-muted-foreground">Trimestre</label>
                <Select
                  value={String(trimestre)}
                  onValueChange={(v) => setTrimestre(Number(v) as Trimestre)}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {([1, 2, 3, 4] as Trimestre[]).map((q) => (
                      <SelectItem key={q} value={String(q)}>
                        {TRIMESTRE_LABELS[q]}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <Button
                className="w-full bg-blue-600 hover:bg-blue-700 h-11"
                disabled={!esEICE || generarIFE.isPending}
                onClick={handleGenerarIFE}
              >
                {generarIFE.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Download className="mr-2 h-4 w-4" />
                )}
                Descargar ZIP IFE Q{trimestre}
              </Button>
            </CardContent>
          </Card>

          {/* Info */}
          <Alert className="bg-emerald-50/50 border-emerald-200">
            <Info className="h-4 w-4 text-emerald-700" />
            <AlertTitle className="text-emerald-800">Flujo de uso</AlertTitle>
            <AlertDescription className="text-xs text-emerald-700 space-y-1 mt-2">
              <p>1. Descarga el ZIP generado.</p>
              <p>2. Abre XBRL Express (software oficial SSPD).</p>
              <p>3. Carga el paquete ZIP en XBRL Express.</p>
              <p>4. Revisa y firma el reporte XBRL final.</p>
              <p>5. Sube el XBRL certificado a SUI.</p>
            </AlertDescription>
          </Alert>
        </div>
      </div>
    </LayoutContabilidad>
  )
}

// ─── Subcomponente: sección por hoja ────────────────────────────────────────

function HojaSeccion({ hoja, reglas }: { hoja: string; reglas: ReglaMapeoPUC[] }) {
  const label = HOJA_LABELS[hoja] ?? hoja
  return (
    <div>
      <div className="sticky top-0 z-10 bg-slate-100 dark:bg-slate-800 px-4 py-2 border-y flex items-center gap-3">
        <Badge className="bg-emerald-700">{hoja}</Badge>
        <span className="font-bold text-sm">{label}</span>
        <Badge variant="outline" className="ml-auto">
          {reglas.length} reglas
        </Badge>
      </div>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[70px]">Fila</TableHead>
            <TableHead>Concepto</TableHead>
            <TableHead>Prefijos PUC</TableHead>
            <TableHead className="w-[90px]">Período</TableHead>
            <TableHead className="w-[70px] text-center">IFE</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {reglas.map((r) => (
            <TableRow key={r.id}>
              <TableCell className="font-mono text-xs font-bold">{r.fila}</TableCell>
              <TableCell>
                <div className="flex flex-col">
                  <span className="text-sm font-semibold">{r.label}</span>
                  {r.puc_excluir.length > 0 && (
                    <span className="text-[10px] text-muted-foreground italic">
                      Excluir: {r.puc_excluir.join(', ')}
                    </span>
                  )}
                </div>
              </TableCell>
              <TableCell>
                <div className="flex flex-wrap gap-1">
                  {r.puc_prefijos.map((p) => (
                    <Badge key={p} variant="secondary" className="font-mono text-[10px]">
                      {p}
                    </Badge>
                  ))}
                </div>
              </TableCell>
              <TableCell>
                <Badge variant={r.periodo_tipo === 'instant' ? 'default' : 'outline'}>
                  {r.periodo_tipo}
                </Badge>
              </TableCell>
              <TableCell className="text-center">
                {r.es_ife && <CheckCircle2 className="h-4 w-4 text-emerald-600 inline" />}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

export default MapeoSUIPage
