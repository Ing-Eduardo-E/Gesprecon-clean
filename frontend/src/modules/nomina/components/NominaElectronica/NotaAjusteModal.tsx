/**
 * Modal para generar Notas de Ajuste de Nómina Electrónica
 * Resolución DIAN 000013 de 2021 - Art. 4 (Notas de Ajuste)
 *
 * Tipos:
 * - Reemplazo: Corrige errores en documentos previamente transmitidos
 * - Eliminación: Anula un documento erróneo (p.ej. empleado no debía estar)
 *
 * Según Oficio DIAN 901706/2022: cuando se aplican retroactivos (incrementos
 * salariales), se deben generar notas de ajuste tipo reemplazo para cada
 * periodo afectado.
 */

import { useState } from 'react';
import {
  FileEdit,
  AlertTriangle,
  Loader2,
  FileX,
  RefreshCw,
} from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';

import type { DocumentoNEListItem, TipoNotaAjuste } from '../../types/nominaElectronica.types';

interface NotaAjusteModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  documento: DocumentoNEListItem | null;
  onConfirmar: (documentoId: number, tipoNota: TipoNotaAjuste, observaciones: string) => Promise<void>;
  procesando: boolean;
}

export function NotaAjusteModal({
  open,
  onOpenChange,
  documento,
  onConfirmar,
  procesando,
}: NotaAjusteModalProps) {
  const [tipoNota, setTipoNota] = useState<TipoNotaAjuste>('reemplazo');
  const [observaciones, setObservaciones] = useState('');

  const handleConfirmar = async () => {
    if (!documento) return;
    await onConfirmar(documento.id, tipoNota, observaciones);
    setObservaciones('');
    setTipoNota('reemplazo');
  };

  const handleClose = (isOpen: boolean) => {
    if (!isOpen) {
      setObservaciones('');
      setTipoNota('reemplazo');
    }
    onOpenChange(isOpen);
  };

  if (!documento) return null;

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileEdit className="h-5 w-5 text-amber-600" />
            Generar Nota de Ajuste
          </DialogTitle>
          <DialogDescription>
            Genera una nota de ajuste para el documento{' '}
            <strong>{documento.numero_completo}</strong> del empleado{' '}
            <strong>{documento.empleado_nombre}</strong>
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-5 py-2">
          {/* Info del documento original */}
          <div className="bg-nomin-ne-inset rounded-lg p-3 space-y-1">
            <p className="text-sm">
              <span className="text-muted-foreground">Periodo:</span>{' '}
              <strong>{documento.periodo_codigo}</strong>
            </p>
            <p className="text-sm">
              <span className="text-muted-foreground">CUNE:</span>{' '}
              <span className="font-mono text-xs">{documento.cune?.slice(0, 30)}...</span>
            </p>
            <p className="text-sm">
              <span className="text-muted-foreground">Total:</span>{' '}
              <strong>
                {new Intl.NumberFormat('es-CO', {
                  style: 'currency',
                  currency: 'COP',
                  minimumFractionDigits: 2,
                }).format(documento.total_pagar)}
              </strong>
            </p>
          </div>

          {/* Tipo de nota */}
          <div className="space-y-3">
            <Label className="text-sm font-medium">Tipo de Nota de Ajuste</Label>
            <RadioGroup
              value={tipoNota}
              onValueChange={(v) => setTipoNota(v as TipoNotaAjuste)}
              className="space-y-3"
            >
              <div className="flex items-start space-x-3 border rounded-lg p-3 hover:bg-nomin-ne-inset transition-colors">
                <RadioGroupItem value="reemplazo" id="reemplazo" className="mt-0.5" />
                <div className="space-y-1">
                  <Label htmlFor="reemplazo" className="flex items-center gap-2 font-medium cursor-pointer">
                    <RefreshCw className="h-4 w-4 text-nomin-ne-val-total" />
                    Nota de Reemplazo
                  </Label>
                  <p className="text-xs text-muted-foreground">
                    Reemplaza el documento original con valores corregidos.
                    Use cuando hay errores aritméticos, cambios de valores por
                    retroactivos o correcciones de información.
                  </p>
                </div>
              </div>

              <div className="flex items-start space-x-3 border rounded-lg p-3 hover:bg-nomin-ne-inset transition-colors">
                <RadioGroupItem value="eliminacion" id="eliminacion" className="mt-0.5" />
                <div className="space-y-1">
                  <Label htmlFor="eliminacion" className="flex items-center gap-2 font-medium cursor-pointer">
                    <FileX className="h-4 w-4 text-nomin-ne-val-negative" />
                    Nota de Eliminación
                  </Label>
                  <p className="text-xs text-muted-foreground">
                    Elimina completamente el documento original ante la DIAN.
                    Use cuando el empleado no debía tener nómina en ese periodo
                    o el documento se emitió por error.
                  </p>
                </div>
              </div>
            </RadioGroup>
          </div>

          {/* Observaciones */}
          <div className="space-y-2">
            <Label htmlFor="observaciones">Observaciones</Label>
            <Textarea
              id="observaciones"
              value={observaciones}
              onChange={(e) => setObservaciones(e.target.value)}
              placeholder="Motivo de la nota de ajuste (opcional)"
              rows={3}
            />
          </div>

          {/* Alerta informativa */}
          {tipoNota === 'eliminacion' && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertTitle>Precaución</AlertTitle>
              <AlertDescription>
                La nota de eliminación anulará completamente el documento ante la DIAN.
                Esta acción no se puede revertir una vez enviada.
              </AlertDescription>
            </Alert>
          )}

          {tipoNota === 'reemplazo' && (
            <Alert>
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                La nota de reemplazo se generará con los valores actuales de la
                nómina del empleado para el mismo periodo. Asegúrese de que los
                valores estén correctos antes de generar.
              </AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => handleClose(false)}
            disabled={procesando}
          >
            Cancelar
          </Button>
          <Button
            onClick={handleConfirmar}
            disabled={procesando}
            variant={tipoNota === 'eliminacion' ? 'destructive' : 'default'}
          >
            {procesando ? (
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            ) : (
              <FileEdit className="h-4 w-4 mr-2" />
            )}
            Generar Nota de {tipoNota === 'reemplazo' ? 'Reemplazo' : 'Eliminación'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export default NotaAjusteModal;