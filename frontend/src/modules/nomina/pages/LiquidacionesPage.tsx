import React, { useState } from 'react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { formatISODate } from '@/utils/dateUtils';
import {
  Card,
  CardContent,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import {
  Play,
  Lock,
  Plus,
  Calendar,
  AlertCircle,
  Loader2,
  FileText
} from 'lucide-react';
import { toast } from 'sonner';
import { useNominaPeriodos } from '../hooks/useNominaPeriodos';
import { periodoNominaService } from '../services/periodoNominaService';
import { getErrorMessage } from '@/utils/getErrorMessage';

export const LiquidacionesPage: React.FC = () => {
  const { periodos, loading, error, cargarPeriodos } = useNominaPeriodos();
  const [processingId, setProcessingId] = useState<number | null>(null);
  const [confirmCerrarId, setConfirmCerrarId] = useState<number | null>(null);

  const handleLiquidar = async (id: number) => {
    setProcessingId(id);
    try {
      await periodoNominaService.liquidar(id);
      toast.success("Nómina liquidada exitosamente");
      await cargarPeriodos();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err));
    } finally {
      setProcessingId(null);
    }
  };

  const handleCerrar = (id: number) => {
    setConfirmCerrarId(id);
  };

  const handleCerrarConfirmado = async () => {
    if (confirmCerrarId === null) return;
    const id = confirmCerrarId;
    setConfirmCerrarId(null);
    setProcessingId(id);
    try {
      const res = await periodoNominaService.cerrar(id);
      toast.success(`Periodo cerrado. OP Generada: ${res.numero_op}`);
      await cargarPeriodos();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err));
    } finally {
      setProcessingId(null);
    }
  };

  const getEstadoBadge = (estado: string) => {
    switch (estado) {
      case 'abierto':
      case 'ABIERTA': return <Badge className="bg-nomin-accent-copper/10 text-blue-800 border-nomin-accent-copper/30">Abierta</Badge>;
      case 'calculado': return <Badge className="bg-blue-100 text-blue-800 border-blue-200">Calculado</Badge>;
      case 'aprobado': return <Badge className="bg-indigo-100 text-indigo-800 border-indigo-200">Aprobado</Badge>;
      case 'pagado':
      case 'LIQUIDADA': return <Badge className="bg-yellow-100 text-yellow-800 border-yellow-200">Pagado</Badge>;
      case 'cerrado':
      case 'CERRADA': return <Badge className="bg-green-100 text-green-800 border-green-200">Cerrada</Badge>;
      default: return <Badge variant="secondary">{estado}</Badge>;
    }
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(value);
  };

  const mesesLabels = [
    '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
  ];

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-nomina-text flex items-center gap-3">
            <Calendar className="h-8 w-8 text-indigo-600" />
            Periodos de Nómina 2025
          </h1>
          <p className="text-nomina-text-muted mt-1">Gestión de liquidaciones y cierre presupuestal.</p>
        </div>
        <Button className="bg-indigo-600 hover:bg-indigo-700 text-white gap-2">
          <Plus className="h-4 w-4" />
          Apertura de Periodo
        </Button>
      </div>

      <Card className="border-none shadow-sm overflow-hidden">
        <CardContent className="p-0">
          {loading && periodos.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-12 space-y-4">
              <Loader2 className="h-8 w-8 animate-spin text-nomin-accent-copper" />
              <p className="text-gray-500 font-medium">Cargando periodos...</p>
            </div>
          ) : (
            <Table>
              <TableHeader className="bg-slate-50">
                <TableRow>
                  <TableHead className="font-semibold">Periodo</TableHead>
                  <TableHead className="font-semibold">Estado</TableHead>
                  <TableHead className="font-semibold">Rango</TableHead>
                  <TableHead className="font-semibold text-right">Devengado</TableHead>
                  <TableHead className="font-semibold text-right">Neto</TableHead>
                  <TableHead className="text-right font-semibold">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {periodos.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} className="h-32 text-center text-nomina-text-muted dark:text-nomina-text-muted italic">
                      No se han encontrado periodos registrados.
                    </TableCell>
                  </TableRow>
                ) : (
                  periodos.map((periodo) => (
                    <TableRow key={periodo.id}>
                      <TableCell className="font-bold text-nomina-text dark:text-slate-100">
                        {mesesLabels[periodo.mes]} {periodo.anio}
                      </TableCell>
                      <TableCell>{getEstadoBadge(periodo.estado)}</TableCell>
                      <TableCell className="text-xs text-nomina-text-muted dark:text-nomina-text-muted">
                        {formatISODate(periodo.fecha_inicio)} - {formatISODate(periodo.fecha_fin)}
                      </TableCell>
                      <TableCell className="text-right font-medium">{formatCurrency(periodo.total_devengado)}</TableCell>
                      <TableCell className="text-right font-bold text-nomina-text dark:dark:text-nomin-accent-copper">{formatCurrency(periodo.total_neto)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          {(periodo.estado === 'abierto' || periodo.estado === 'ABIERTA') && (
                            <Button
                              variant="outline"
                              size="sm"
                              className="text-indigo-600 border-indigo-200 hover:bg-indigo-50 gap-2"
                              onClick={() => handleLiquidar(periodo.id)}
                              disabled={processingId === periodo.id}
                            >
                              {processingId === periodo.id ? <Loader2 className="h-3 w-3 animate-spin" /> : <Play className="h-3 w-3" />}
                              Liquidar
                            </Button>
                          )}
                          {['aprobado', 'pagado', 'LIQUIDADA'].includes(periodo.estado) && (
                            <>
                              <Button
                                variant="outline"
                                size="sm"
                                className="text-indigo-600 border-indigo-200 hover:bg-indigo-50 gap-2"
                                onClick={() => handleLiquidar(periodo.id)}
                                disabled={processingId === periodo.id}
                              >
                                Volver a Liquidar
                              </Button>
                              <Button
                                variant="default"
                                size="sm"
                                className="bg-green-600 hover:bg-green-700 text-white gap-2"
                                onClick={() => handleCerrar(periodo.id)}
                                disabled={processingId === periodo.id}
                              >
                                {processingId === periodo.id ? <Loader2 className="h-3 w-3 animate-spin" /> : <Lock className="h-3 w-3" />}
                                Cerrar y Generar OP
                              </Button>
                            </>
                          )}
                          <Button
                            variant="ghost"
                            size="icon"
                            title="Ver Liquidaciones Detalladas"
                            onClick={() => window.location.href = `/nomina/liquidaciones/${periodo.id}`}
                          >
                            <FileText className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {error && (
        <div className="bg-destructive/10 p-4 rounded-lg flex items-center gap-3 text-destructive border border-destructive/20">
          <AlertCircle className="h-5 w-5" />
          <p className="text-sm font-medium">{error}</p>
        </div>
      )}

      <AlertDialog open={confirmCerrarId !== null} onOpenChange={(open) => { if (!open) setConfirmCerrarId(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>¿Cerrar periodo de nómina?</AlertDialogTitle>
            <AlertDialogDescription>
              Esta acción causará la OP y creará el PP. El periodo quedará cerrado y no podrá reabrirse si el pago ya fue confirmado. ¿Desea continuar?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction onClick={handleCerrarConfirmado}>
              Confirmar cierre
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default LiquidacionesPage;