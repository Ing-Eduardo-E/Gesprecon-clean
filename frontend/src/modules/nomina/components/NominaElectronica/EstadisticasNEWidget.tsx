/**
 * Widget de Estadísticas de Nómina Electrónica
 * Muestra métricas del estado de documentos electrónicos por periodo
 */

import {
  FileText,
  Send,
  CheckCircle2,
  XCircle,
  Clock,
  AlertTriangle,
  RefreshCw,
  Loader2,
  CalendarClock,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Alert, AlertDescription } from '@/components/ui/alert';

import type { EstadisticasNE } from '../../types/nominaElectronica.types';

interface EstadisticasNEWidgetProps {
  estadisticas: EstadisticasNE | null;
  loading: boolean;
  error?: string | null;
  onRefresh?: () => void;
  periodoId?: number;
  fechaFinPeriodo?: string;
}

/**
 * Calcula una fecha límite estimada para envío de nómina electrónica DIAN.
 * Regla: 10 días hábiles (lun-vie) después del fin del periodo.
 */
function calcularFechaLimite(fechaFin: string): Date {
  const fecha = new Date(fechaFin + 'T00:00:00');
  let diasHabiles = 0;
  const fechaLimite = new Date(fecha);

  while (diasHabiles < 10) {
    fechaLimite.setDate(fechaLimite.getDate() + 1);
    const dia = fechaLimite.getDay();
    if (dia !== 0 && dia !== 6) {
      diasHabiles++;
    }
  }

  return fechaLimite;
}

export function EstadisticasNEWidget({
  estadisticas,
  loading,
  error,
  onRefresh,
  fechaFinPeriodo,
}: EstadisticasNEWidgetProps) {
  // Loading state
  if (loading && !estadisticas) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-nomin-ne-accent" />
            Nómina Electrónica
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-8 w-8 animate-spin text-nomin-ne-accent" />
          </div>
        </CardContent>
      </Card>
    );
  }

  // Error state
  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-nomin-ne-accent" />
            Nómina Electrónica
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Alert variant="destructive">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
          {onRefresh && (
            <Button onClick={onRefresh} variant="outline" className="mt-4">
              <RefreshCw className="h-4 w-4 mr-2" />
              Reintentar
            </Button>
          )}
        </CardContent>
      </Card>
    );
  }

  // No data state
  if (!estadisticas) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-nomin-ne-accent" />
            Nómina Electrónica
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-8 text-muted-foreground">
            <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
            <p>Seleccione un periodo para ver estadísticas</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  const { por_estado, total_documentos, pendientes_generar, totales } = estadisticas;
  const totalEmpleados = total_documentos + pendientes_generar;
  const porcentajeGenerados = totalEmpleados > 0
    ? Math.round((total_documentos / totalEmpleados) * 100)
    : 0;

  const totalEnviados = por_estado.aceptado + por_estado.rechazado + por_estado.error;
  const porcentajeAceptados = totalEnviados > 0
    ? Math.round((por_estado.aceptado / totalEnviados) * 100)
    : 0;

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
    }).format(value);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-nomin-ne-accent" />
            Nómina Electrónica DIAN
          </div>
          {onRefresh && (
            <Button variant="ghost" size="sm" onClick={onRefresh} disabled={loading}>
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </Button>
          )}
        </CardTitle>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Progress de generación */}
        <div>
          <div className="flex justify-between text-sm mb-2">
            <span>Documentos Generados</span>
            <span className="font-medium">{total_documentos} / {totalEmpleados}</span>
          </div>
          <Progress value={porcentajeGenerados} className="h-2" />
          <p className="text-xs text-muted-foreground mt-1">
            {pendientes_generar} pendientes de generar
          </p>
        </div>

        {/* Grid de estados */}
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          <div className="bg-nomin-ne-stat-gray-bg rounded-lg p-3">
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-nomin-ne-stat-gray-text opacity-70" />
              <span className="text-xs text-muted-foreground">Pendientes</span>
            </div>
            <p className="text-xl font-bold text-nomin-ne-stat-gray-text mt-1">
              {por_estado.pendiente}
            </p>
          </div>

          <div className="bg-nomin-ne-stat-blue-bg rounded-lg p-3">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-nomin-ne-stat-blue-text opacity-80" />
              <span className="text-xs text-muted-foreground">Generados</span>
            </div>
            <p className="text-xl font-bold text-nomin-ne-stat-blue-text mt-1">
              {por_estado.generado}
            </p>
          </div>

          <div className="bg-nomin-ne-stat-yellow-bg rounded-lg p-3">
            <div className="flex items-center gap-2">
              <Send className="h-4 w-4 text-nomin-ne-stat-yellow-text opacity-80" />
              <span className="text-xs text-muted-foreground">Enviados</span>
            </div>
            <p className="text-xl font-bold text-nomin-ne-stat-yellow-text mt-1">
              {por_estado.enviado + por_estado.procesando}
            </p>
          </div>

          <div className="bg-nomin-ne-stat-green-bg rounded-lg p-3">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-nomin-ne-stat-green-text opacity-80" />
              <span className="text-xs text-muted-foreground">Aceptados</span>
            </div>
            <p className="text-xl font-bold text-nomin-ne-stat-green-text mt-1">
              {por_estado.aceptado}
            </p>
          </div>

          <div className="bg-nomin-ne-stat-red-bg rounded-lg p-3">
            <div className="flex items-center gap-2">
              <XCircle className="h-4 w-4 text-nomin-ne-stat-red-text opacity-80" />
              <span className="text-xs text-muted-foreground">Rechazados</span>
            </div>
            <p className="text-xl font-bold text-nomin-ne-stat-red-text mt-1">
              {por_estado.rechazado + por_estado.error}
            </p>
          </div>

          <div className="bg-nomin-ne-stat-purple-bg rounded-lg p-3">
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground">% Éxito</span>
            </div>
            <p className="text-xl font-bold text-nomin-ne-stat-purple-text mt-1">
              {porcentajeAceptados}%
            </p>
          </div>
        </div>

        {/* Totales monetarios */}
        <div className="border-t pt-4">
          <h4 className="text-sm font-medium mb-3">Totales del Periodo</h4>
          <div className="grid grid-cols-3 gap-4 text-center">
            <div>
              <p className="text-xs text-muted-foreground">Devengados</p>
              <p className="text-sm font-semibold text-nomin-ne-val-positive">
                {formatCurrency(totales.devengados)}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Deducciones</p>
              <p className="text-sm font-semibold text-nomin-ne-val-negative">
                {formatCurrency(totales.deducciones)}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Neto</p>
              <p className="text-sm font-semibold text-nomin-ne-val-total">
                {formatCurrency(totales.total_pagar)}
              </p>
            </div>
          </div>
        </div>

        {/* Alerta si hay rechazados */}
        {(por_estado.rechazado + por_estado.error) > 0 && (
          <Alert variant="destructive" className="mt-4">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>
              Hay {por_estado.rechazado + por_estado.error} documentos con errores
              que requieren atención.
            </AlertDescription>
          </Alert>
        )}

        {/* Alerta de plazo DIAN - 10 días hábiles */}
        {fechaFinPeriodo && pendientes_generar > 0 && (() => {
          const fechaLimite = calcularFechaLimite(fechaFinPeriodo);
          const hoy = new Date();
          hoy.setHours(0, 0, 0, 0);
          const diasRestantes = Math.ceil(
            (fechaLimite.getTime() - hoy.getTime()) / (1000 * 60 * 60 * 24)
          );
          const vencido = diasRestantes < 0;
          const urgente = diasRestantes <= 3 && diasRestantes >= 0;
          const proximo = diasRestantes <= 7 && diasRestantes > 3;

          if (!vencido && !urgente && !proximo) return null;

          const fechaLimiteStr = fechaLimite.toLocaleDateString('es-CO', {
            day: 'numeric',
            month: 'long',
            year: 'numeric',
          });

          return (
            <Alert
              variant={vencido ? 'destructive' : 'default'}
              className={`mt-4 ${urgente ? 'border-amber-500 bg-amber-50 dark:bg-amber-950/20' : ''}`}
            >
              <CalendarClock className="h-4 w-4" />
              <AlertDescription>
                {vencido
                  ? `⚠️ Plazo DIAN vencido hace ${Math.abs(diasRestantes)} día(s). La fecha límite era el ${fechaLimiteStr}. Transmita los ${pendientes_generar} documentos pendientes de inmediato.`
                  : urgente
                    ? `⏰ Quedan ${diasRestantes} día(s) para el plazo DIAN (${fechaLimiteStr}). Hay ${pendientes_generar} documentos pendientes de generar y enviar.`
                    : `📅 El plazo de transmisión DIAN vence el ${fechaLimiteStr} (${diasRestantes} días). Hay ${pendientes_generar} documentos pendientes.`
                }
              </AlertDescription>
            </Alert>
          );
        })()}
      </CardContent>
    </Card>
  );
}

export default EstadisticasNEWidget;
