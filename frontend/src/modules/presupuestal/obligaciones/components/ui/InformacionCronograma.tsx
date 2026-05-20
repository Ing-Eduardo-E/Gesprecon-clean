/**
 * Componente para mostrar información del cronograma
 * Incluye funcionalidad para editar fecha de pago con propagación a documentos
 * Extraído de FormularioCrearDesdeCronograma.tsx para cumplir regla 400 líneas
 */
import { useState } from 'react';
import { Clock, Edit3, Check, X, Calendar } from 'lucide-react';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Calendar as CalendarComponent } from '@/components/ui/calendar';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { formatearFechaLocal, formatearMonedaColombiana } from '../../utils/formateoObligaciones';
import { useActualizarFechaCronograma } from '../../hooks/useCronograma';
import type { CuotaListaOP } from '../../../hooks/useObligaciones';
import { logger } from '@/utils/logger'

interface InformacionCronogramaProps {
  cuota: CuotaListaOP;
  onFechaActualizada?: (nuevaFecha: string) => void;
}

export default function InformacionCronograma({ cuota, onFechaActualizada }: InformacionCronogramaProps) {
  const [editandoFecha, setEditandoFecha] = useState(false);
  const [nuevaFecha, setNuevaFecha] = useState<Date | undefined>(
    cuota.fecha_pago ? new Date(cuota.fecha_pago) : undefined
  );
  const [motivoCambio, setMotivoCambio] = useState('');
  const [calendarOpen, setCalendarOpen] = useState(false);

  const actualizarFechaMutation = useActualizarFechaCronograma();

  // Determinar si se puede editar la fecha (cuotas pendientes O con OP generada)
  const puedeEditarFecha = cuota.estado_cuota === 'OP_GENERADA' || cuota.estado_cuota === 'PENDIENTE';

  const handleIniciarEdicion = () => {
    setEditandoFecha(true);
    setNuevaFecha(cuota.fecha_pago ? new Date(cuota.fecha_pago) : undefined);
    setMotivoCambio('');
  };

  const handleCancelarEdicion = () => {
    setEditandoFecha(false);
    setNuevaFecha(cuota.fecha_pago ? new Date(cuota.fecha_pago) : undefined);
    setMotivoCambio('');
  };

  const handleConfirmarCambio = async () => {
    if (!nuevaFecha) return;

    const fechaOriginal = new Date(cuota.fecha_pago);
    if (nuevaFecha.getTime() === fechaOriginal.getTime()) {
      setEditandoFecha(false);
      return;
    }

    const nuevaFechaISO = format(nuevaFecha, 'yyyy-MM-dd');

    try {
      await actualizarFechaMutation.mutateAsync({
        cronograma_cuota_id: cuota.id,
        nueva_fecha_pago: nuevaFechaISO,
        motivo_cambio: motivoCambio || 'Ajuste de fecha de pago'
      });

      setEditandoFecha(false);
      
      // Notificar al componente padre si se proporciona callback
      if (onFechaActualizada) {
        onFechaActualizada(nuevaFechaISO);
      }
    } catch (error) {
      // El error ya se maneja en el hook
      logger.error('Error al actualizar fecha:', error);
    }
  };

  const fechaOriginal = new Date(cuota.fecha_pago);
  const fechaCambiada = nuevaFecha && nuevaFecha.getTime() !== fechaOriginal.getTime();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Clock className="h-5 w-5" />
            Información del Cronograma
          </div>
          {puedeEditarFecha && !editandoFecha && (
            <Button
              variant="ghost"
              size="sm"
              onClick={handleIniciarEdicion}
              className="h-8 w-8 p-0 hover:bg-blue-50 dark:hover:bg-blue-950/30"
              title="Editar fecha de pago"
            >
              <Edit3 className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            </Button>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-3">
            <div>
              <Label className="text-sm font-medium text-pres-text-muted">RP Origen</Label>
              <p className="font-medium">{cuota.rp_numero}</p>
            </div>
            <div>
              <Label className="text-sm font-medium text-pres-text-muted">Cuota</Label>
              <p className="font-medium">Cuota {cuota.numero_cuota}</p>
            </div>
            <div>
              <Label className="text-sm font-medium text-pres-text-muted">Concepto</Label>
              <p className="font-medium">{cuota.concepto}</p>
            </div>
            <div>
              <Label className="text-sm font-medium text-pres-text-muted">Estado</Label>
              <Badge variant={cuota.estado_cuota === 'OP_GENERADA' ? 'default' : 'secondary'}>
                {cuota.estado_cuota === 'OP_GENERADA' ? 'Con OP' : 'Pendiente'}
              </Badge>
            </div>
          </div>
          <div className="space-y-3">
            <div>
              <Label className="text-sm font-medium text-pres-text-muted">Beneficiario</Label>
              <p className="font-medium">{cuota.beneficiario_nombre}</p>
            </div>
            
            {/* Campo de fecha con funcionalidad de edición */}
            <div>
              <Label className="text-sm font-medium text-pres-text-muted">
                Fecha de Pago
                {puedeEditarFecha && (
                  <span className="ml-1 text-xs text-blue-600 dark:text-blue-400">
                    (Editable {cuota.estado_cuota === 'PENDIENTE' ? '- antes de crear OP' : '- propaga cambios'})
                  </span>
                )}
              </Label>
              
              {editandoFecha ? (
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <Popover open={calendarOpen} onOpenChange={setCalendarOpen}>
                      <PopoverTrigger asChild>
                        <Button
                          variant="outline"
                          className={`w-full justify-start text-left font-normal ${
                            !nuevaFecha && "text-muted-foreground"
                          } ${fechaCambiada && "border-blue-500 bg-blue-50 dark:bg-blue-950/30"}`}
                        >
                          <Calendar className="mr-2 h-4 w-4" />
                          {nuevaFecha ? (
                            format(nuevaFecha, "dd 'de' MMMM, yyyy", { locale: es })
                          ) : (
                            <span>Seleccionar fecha</span>
                          )}
                        </Button>
                      </PopoverTrigger>
                      <PopoverContent className="w-auto p-0" align="start">
                        <CalendarComponent
                          mode="single"
                          selected={nuevaFecha}
                          onSelect={(date) => {
                            setNuevaFecha(date);
                            setCalendarOpen(false);
                          }}
                          disabled={(date) => {
                            // No permitir fechas muy antiguas o muy futuras
                            const today = new Date();
                            const sixMonthsAgo = new Date(today.getFullYear(), today.getMonth() - 6, today.getDate());
                            const threeMonthsFromNow = new Date(today.getFullYear(), today.getMonth() + 3, today.getDate());
                            return date < sixMonthsAgo || date > threeMonthsFromNow;
                          }}
                          initialFocus
                          locale={es}
                        />
                      </PopoverContent>
                    </Popover>
                  </div>
                  
                  {fechaCambiada && (
                    <Textarea
                      placeholder="Motivo del cambio de fecha (opcional)"
                      value={motivoCambio}
                      onChange={(e) => setMotivoCambio(e.target.value)}
                      className="text-sm"
                      rows={2}
                    />
                  )}
                  
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      onClick={handleConfirmarCambio}
                      disabled={!nuevaFecha || actualizarFechaMutation.isPending}
                      className="h-8"
                    >
                      <Check className="h-3 w-3 mr-1" />
                      {actualizarFechaMutation.isPending ? 'Actualizando...' : 'Confirmar'}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleCancelarEdicion}
                      disabled={actualizarFechaMutation.isPending}
                      className="h-8"
                    >
                      <X className="h-3 w-3 mr-1" />
                      Cancelar
                    </Button>
                  </div>
                  
                  {fechaCambiada && (
                    <div className="text-xs text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/30 p-2 rounded">
                      💡 {cuota.estado_cuota === 'PENDIENTE' 
                        ? 'Al cambiar la fecha, la OP se creará con la fecha actualizada' 
                        : 'Al cambiar la fecha se actualizarán automáticamente todos los documentos relacionados (OP, PP, CE)'}
                    </div>
                  )}
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <p className="font-medium">{formatearFechaLocal(cuota.fecha_pago)}</p>
                  {puedeEditarFecha && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={handleIniciarEdicion}
                      className="h-6 w-6 p-0 opacity-60 hover:opacity-100"
                      title="Editar fecha"
                    >
                      <Edit3 className="h-3 w-3" />
                    </Button>
                  )}
                </div>
              )}
            </div>
            
            <div>
              <Label className="text-sm font-medium text-pres-text-muted">Valor</Label>
              <p className="font-medium text-green-600 dark:text-green-400">
                {formatearMonedaColombiana(cuota.valor_cuota)}
              </p>
            </div>
          </div>
        </div>
        
        {/* Descripción adicional */}
        {cuota.descripcion && (
          <div className="mt-4 pt-4 border-t">
            <Label className="text-sm font-medium text-pres-text-muted">Descripción</Label>
            <p className="text-sm text-pres-text-secondary mt-1">{cuota.descripcion}</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}