import React, { useMemo, useState } from 'react'
import { AlertTriangle, CheckCircle2, Loader2, PlayCircle, SearchCheck } from 'lucide-react'
import { toast } from 'sonner'

import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Separator } from '@/components/ui/separator'

import cierreVigenciaService, {
  type CierreVigenciaExecuteResponse,
  type CierreVigenciaPreviewResponse,
} from '../services/cierreVigencia.service'

function formatCurrency(value: number): string {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value || 0)
}

function formatDateTime(value?: string): string {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('es-CO')
}

interface ResumenItemProps {
  label: string
  count: number
  value: number
}

const ResumenItem: React.FC<ResumenItemProps> = ({ label, count, value }) => {
  return (
    <div className="rounded-lg border border-pres-border bg-pres-bg-card p-3 transition-colors">
      <p className="text-xs text-pres-text-secondary">{label}</p>
      <p className="text-lg font-semibold text-pres-text">{count}</p>
      <p className="text-xs text-pres-text-secondary">{formatCurrency(value)}</p>
    </div>
  )
}

export const CierreVigenciaPage: React.FC = () => {
  const { vigencias, vigenciaActual, recargarVigencias } = useVigenciaContext()

  const vigenciasCierre = useMemo(
    () => vigencias.filter((v) => v.estado === 'ABIERTA'),
    [vigencias],
  )

  const [vigenciaCierreId, setVigenciaCierreId] = useState<string>(
    vigenciaActual?.id ? String(vigenciaActual.id) : '',
  )
  const [vigenciaNuevaId, setVigenciaNuevaId] = useState<string>('')
  const [actoAdministrativoId, setActoAdministrativoId] = useState<string>('')

  const [preview, setPreview] = useState<CierreVigenciaPreviewResponse | null>(null)
  const [resultado, setResultado] = useState<CierreVigenciaExecuteResponse | null>(null)
  const [isLoadingPreview, setIsLoadingPreview] = useState(false)
  const [isLoadingExecute, setIsLoadingExecute] = useState(false)

  const vigenciaCierre = useMemo(
    () => vigencias.find((v) => String(v.id) === vigenciaCierreId),
    [vigencias, vigenciaCierreId],
  )

  const vigenciasDestino = useMemo(() => {
    if (!vigenciaCierre) return []

    return vigencias.filter((v) => {
      const isConsecutive = v.anio === vigenciaCierre.anio + 1
      const validState = v.estado === 'ABIERTA' || v.estado === 'FUTURA'
      return isConsecutive && validState
    })
  }, [vigenciaCierre, vigencias])

  const ppsBloqueantes = preview?.resumen.pps_elaborados.cantidad || 0

  const canPreview = Boolean(vigenciaCierreId && vigenciaNuevaId)
  const canExecute = Boolean(
    canPreview &&
      preview &&
      !isLoadingExecute &&
      ppsBloqueantes === 0,
  )

  const handlePreview = async () => {
    if (!canPreview) {
      toast.warning('Seleccione vigencia de cierre y vigencia destino.')
      return
    }

    setIsLoadingPreview(true)
    setResultado(null)

    try {
      const response = await cierreVigenciaService.preview({
        vigencia_cierre_id: Number(vigenciaCierreId),
        vigencia_nueva_id: Number(vigenciaNuevaId),
      })

      setPreview(response)
      toast.success('Vista previa generada correctamente.')
    } catch (error) {
      const message = error instanceof Error ? error.message : 'No fue posible generar la vista previa.'
      toast.error('Error en vista previa', { description: message })
    } finally {
      setIsLoadingPreview(false)
    }
  }

  const handleEjecutar = async () => {
    if (!canExecute) {
      toast.warning('Debe generar vista previa y resolver bloqueos antes de ejecutar.')
      return
    }

    const confirmed = window.confirm(
      'Va a ejecutar el cierre de vigencia fiscal. Esta operación es transaccional y no debe interrumpirse. ¿Desea continuar?',
    )

    if (!confirmed) return

    setIsLoadingExecute(true)

    try {
      const response = await cierreVigenciaService.ejecutar({
        vigencia_cierre_id: Number(vigenciaCierreId),
        vigencia_nueva_id: Number(vigenciaNuevaId),
        acto_administrativo_id: actoAdministrativoId ? Number(actoAdministrativoId) : null,
      })

      setResultado(response)
      toast.success(`Cierre ${response.vigencia_cerrada} ejecutado correctamente.`)
      await recargarVigencias()
    } catch (error) {
      const message = error instanceof Error ? error.message : 'No fue posible ejecutar el cierre.'
      toast.error('Error al ejecutar cierre', { description: message })
    } finally {
      setIsLoadingExecute(false)
    }
  }

  return (
    <div className="min-h-screen bg-pres-bg p-6 transition-colors">
      <div className="space-y-4">
        <div className="space-y-1">
          <span className="pres-code text-purple-600 dark:text-purple-400">[SYSTEM:PRESUPUESTAL:CIERRE]</span>
          <h1 className="pres-value text-2xl tracking-wider text-pres-text">CIERRE DE VIGENCIA FISCAL</h1>
          <p className="pres-description text-pres-text-secondary">
            Simule y ejecute el cierre presupuestal anual con validaciones de CDP, RP, OP, PP, reservas y CxP.
          </p>
        </div>

        <Card className="bg-pres-bg-card border-pres-border transition-colors">
          <CardHeader>
            <CardTitle>Parámetros del Cierre</CardTitle>
            <CardDescription>
              El cierre requiere una vigencia ABIERTA y una vigencia destino consecutiva (ABIERTA o FUTURA).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="space-y-2">
                <Label htmlFor="vigencia-cierre">Vigencia a cerrar</Label>
                <Select
                  value={vigenciaCierreId}
                  onValueChange={(value) => {
                    setVigenciaCierreId(value)
                    setVigenciaNuevaId('')
                    setPreview(null)
                    setResultado(null)
                  }}
                >
                  <SelectTrigger id="vigencia-cierre">
                    <SelectValue placeholder="Seleccione vigencia" />
                  </SelectTrigger>
                  <SelectContent>
                    {vigenciasCierre.map((v) => (
                      <SelectItem key={v.id} value={String(v.id)}>
                        {v.anio} ({v.estado})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="vigencia-nueva">Vigencia destino</Label>
                <Select
                  value={vigenciaNuevaId}
                  onValueChange={(value) => {
                    setVigenciaNuevaId(value)
                    setPreview(null)
                    setResultado(null)
                  }}
                >
                  <SelectTrigger id="vigencia-nueva">
                    <SelectValue placeholder="Seleccione vigencia destino" />
                  </SelectTrigger>
                  <SelectContent>
                    {vigenciasDestino.map((v) => (
                      <SelectItem key={v.id} value={String(v.id)}>
                        {v.anio} ({v.estado})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="acto-id">Acto administrativo (opcional)</Label>
                <Input
                  id="acto-id"
                  type="number"
                  min={1}
                  value={actoAdministrativoId}
                  onChange={(event) => setActoAdministrativoId(event.target.value)}
                  placeholder="ID del acto"
                />
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button onClick={handlePreview} disabled={!canPreview || isLoadingPreview}>
                {isLoadingPreview ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <SearchCheck className="w-4 h-4 mr-2" />}
                Generar Vista Previa
              </Button>
              <Button variant="destructive" onClick={handleEjecutar} disabled={!canExecute}>
                {isLoadingExecute ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <PlayCircle className="w-4 h-4 mr-2" />}
                Ejecutar Cierre
              </Button>
            </div>
          </CardContent>
        </Card>

        {preview && (
          <Card className="bg-pres-bg-card border-pres-border transition-colors">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                Vista Previa del Cierre
                <Badge variant="outline">
                  {preview.vigencia_cierre.anio} → {preview.vigencia_nueva.anio}
                </Badge>
              </CardTitle>
              <CardDescription>
                Resultado de validaciones previas antes de ejecutar el proceso transaccional.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {ppsBloqueantes > 0 && (
                <Alert variant="destructive">
                  <AlertTriangle className="h-4 w-4" />
                  <AlertTitle>Bloqueo detectado</AlertTitle>
                  <AlertDescription>
                    Existen {ppsBloqueantes} pagos en estado ELABORADO. Debe confirmarlos o anularlos antes del cierre.
                  </AlertDescription>
                </Alert>
              )}

              {!preview.resumen.limites_art78.cumple_limites && (
                <Alert>
                  <AlertTriangle className="h-4 w-4" />
                  <AlertTitle>Advertencia Art. 78</AlertTitle>
                  <AlertDescription>
                    La proyección indica posible exceso en límites de reservas. Revise funcionamiento e inversión antes de ejecutar.
                  </AlertDescription>
                </Alert>
              )}

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <ResumenItem
                  label="CDPs a liberar"
                  count={preview.resumen.cdps_a_liberar.cantidad}
                  value={preview.resumen.cdps_a_liberar.valor}
                />
                <ResumenItem
                  label="CDPs elaborados"
                  count={preview.resumen.cdps_elaborados.cantidad}
                  value={preview.resumen.cdps_elaborados.valor}
                />
                <ResumenItem
                  label="RPs para reserva"
                  count={preview.resumen.rps_para_reserva.cantidad}
                  value={preview.resumen.rps_para_reserva.valor}
                />
                <ResumenItem
                  label="OPs para CxP"
                  count={preview.resumen.ops_para_cxp.cantidad}
                  value={preview.resumen.ops_para_cxp.valor}
                />
                <ResumenItem
                  label="PPs elaborados"
                  count={preview.resumen.pps_elaborados.cantidad}
                  value={preview.resumen.pps_elaborados.valor}
                />
                <ResumenItem
                  label="Reservas a fenecer"
                  count={preview.resumen.reservas_vencidas_a_fenecer.cantidad}
                  value={preview.resumen.reservas_vencidas_a_fenecer.valor}
                />
              </div>

              <Separator />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <h3 className="text-sm font-semibold text-pres-text">Detalle RPs para Reserva</h3>
                  <div className="max-h-52 overflow-auto rounded-md border border-pres-border p-2">
                    {preview.resumen.rps_para_reserva.detalle.length === 0 && (
                      <p className="text-xs text-pres-text-secondary">Sin RPs con saldo pendiente.</p>
                    )}
                    {preview.resumen.rps_para_reserva.detalle.map((item) => (
                      <div key={item.numero_rp} className="flex justify-between text-xs py-1 border-b border-pres-border last:border-b-0">
                        <span className="font-medium">{item.numero_rp}</span>
                        <span>{formatCurrency(item.saldo_disponible)}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="space-y-2">
                  <h3 className="text-sm font-semibold text-pres-text">Detalle OPs para CxP</h3>
                  <div className="max-h-52 overflow-auto rounded-md border border-pres-border p-2">
                    {preview.resumen.ops_para_cxp.detalle.length === 0 && (
                      <p className="text-xs text-pres-text-secondary">Sin OPs causadas con saldo pendiente.</p>
                    )}
                    {preview.resumen.ops_para_cxp.detalle.map((item) => (
                      <div key={item.numero_op} className="flex justify-between text-xs py-1 border-b border-pres-border last:border-b-0">
                        <span className="font-medium">{item.numero_op}</span>
                        <span>{formatCurrency(item.saldo_pendiente)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {resultado && (
          <Alert>
            <CheckCircle2 className="h-4 w-4 text-green-600" />
            <AlertTitle>Cierre ejecutado con exito</AlertTitle>
            <AlertDescription>
              Se cerro la vigencia {resultado.vigencia_cerrada} y se preparo la vigencia {resultado.vigencia_nueva}.
              Fecha ejecucion: {formatDateTime(resultado.fecha_ejecucion)}.
            </AlertDescription>
          </Alert>
        )}
      </div>
    </div>
  )
}

export default CierreVigenciaPage
