/**
 * Modal de Homologación Presupuestal-Contable
 * 
 * Permite visualizar y confirmar la homologación de un rubro presupuestal
 * con sus cuentas contables correspondientes
 */

import { useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, AlertTriangle, CheckCircle2, XCircle } from 'lucide-react'
import type { HomologacionModalProps, ResultadoHomologacion, NivelConfianza, TipoCatalogo } from '../types/catalogos.types'

const NIVEL_CONFIANZA_CONFIG: Record<NivelConfianza, { color: string; label: string }> = {
  ALTA: { color: 'bg-green-500/20 text-green-400 border-green-500/50', label: 'Alta Confianza' },
  MEDIA: { color: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50', label: 'Confianza Media' },
  BAJA: { color: 'bg-orange-500/20 text-orange-400 border-orange-500/50', label: 'Baja Confianza' },
  MUY_BAJA: { color: 'bg-red-500/20 text-red-400 border-red-500/50', label: 'Muy Baja Confianza' }
}

export default function HomologacionModal({ 
  isOpen, 
  onClose, 
  catalogo,
  onSuccess 
}: HomologacionModalProps) {
  const [loading, setLoading] = useState(false)
  const [resultado, setResultado] = useState<ResultadoHomologacion | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Determinar tipo de catálogo desde el código
  const getTipoCatalogo = (): TipoCatalogo => {
    // Lógica simplificada - ajustar según tu lógica de negocio
    if (catalogo.codigo_completo.startsWith('1')) return 'CCPET_INGRESOS'
    if (catalogo.codigo_completo.startsWith('2')) return 'CCPET_GASTOS'
    if (catalogo.codigo_completo.startsWith('3')) return 'EICE_INGRESOS'
    return 'EICE_GASTOS'
  }

  const handleConfirmar = async () => {
    setLoading(true)
    setError(null)

    try {
      // TODO: Implementar llamada al servicio de homologación
      // const resultado = await catalogosService.homologarRubro(catalogo.codigo_completo)
      
      // Simulación temporal
      await new Promise(resolve => setTimeout(resolve, 1000))
      
      const resultadoSimulado: ResultadoHomologacion = {
        valido: true,
        codigo_presupuestal: catalogo.codigo_completo,
        tipo_catalogo: getTipoCatalogo(),
        similitud: 0.85,
        nivel_confianza: 'ALTA' as NivelConfianza,
        requiere_revision_manual: false,
        opciones: [],
        naturaleza: 'DEBITO',
        metodo_utilizado: 'SIMILITUD_SEMANTICA'
      }

      setResultado(resultadoSimulado)
      onSuccess?.(resultadoSimulado)

      // Cerrar modal después de 2 segundos
      setTimeout(() => {
        onClose()
        setResultado(null)
      }, 2000)

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al homologar el rubro')
    } finally {
      setLoading(false)
    }
  }

  const nivelConfig = resultado ? NIVEL_CONFIANZA_CONFIG[resultado.nivel_confianza] : null
  // La cuenta homologada viene en la primera opción si existe
  const cuentaHomologada = resultado?.opciones?.[0]?.codigo_contable

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[600px]">
        <DialogHeader>
          <DialogTitle>Homologar Rubro Presupuestal</DialogTitle>
          <DialogDescription>
            Vincular el rubro presupuestal con su cuenta contable correspondiente
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Información del Catálogo */}
          <div className="border rounded-lg p-4 bg-muted/50">
            <div className="flex items-start justify-between mb-2">
              <div>
                <p className="text-sm font-medium">Código Presupuestal</p>
                <p className="text-lg font-bold text-primary">{catalogo.codigo_completo}</p>
              </div>
              <Badge variant="outline">{getTipoCatalogo()}</Badge>
            </div>
            <p className="text-sm text-muted-foreground mt-2">{catalogo.nombre_cuenta}</p>
          </div>

          {/* Resultado de Homologación */}
          {resultado && resultado.valido && nivelConfig && (
            <div className="border rounded-lg p-4 bg-background">
              <div className="flex items-center gap-2 mb-3">
                <CheckCircle2 className="h-5 w-5 text-green-500" />
                <h4 className="font-semibold">Homologación Exitosa</h4>
              </div>

              <div className="space-y-3">
                <div>
                  <p className="text-sm text-muted-foreground">Cuenta Contable</p>
                  <p className="text-lg font-mono font-bold">{cuentaHomologada}</p>
                </div>

                <div className="flex items-center gap-4">
                  <div>
                    <p className="text-sm text-muted-foreground">Similitud</p>
                    <p className="text-lg font-bold">{(resultado.similitud * 100).toFixed(1)}%</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">Naturaleza</p>
                    <p className="text-lg font-bold">{resultado.naturaleza}</p>
                  </div>
                </div>

                <Badge className={nivelConfig.color} variant="outline">
                  {nivelConfig.label}
                </Badge>

                {resultado.requiere_revision_manual && (
                  <Alert>
                    <AlertTriangle className="h-4 w-4" />
                    <AlertDescription>
                      Este resultado requiere revisión manual antes de su confirmación definitiva
                    </AlertDescription>
                  </Alert>
                )}
              </div>
            </div>
          )}

          {/* Error */}
          {error && (
            <Alert variant="destructive">
              <XCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {/* Advertencia si no hay resultado */}
          {!resultado && !loading && (
            <Alert>
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                Esta acción vinculará automáticamente este rubro con su cuenta contable correspondiente.
                El sistema utilizará algoritmos de Machine Learning para encontrar la mejor coincidencia.
              </AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={onClose}
            disabled={loading}
          >
            {resultado ? 'Cerrar' : 'Cancelar'}
          </Button>
          
          {!resultado && (
            <Button
              onClick={handleConfirmar}
              disabled={loading}
            >
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              {loading ? 'Homologando...' : 'Confirmar Homologación'}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}