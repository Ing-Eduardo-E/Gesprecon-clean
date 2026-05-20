import React, { useState } from 'react';
import {
  Card,
  CardContent,
} from '@/components/ui/card';
import { formatISODate } from '@/utils/dateUtils';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  Plus,
  Edit,
  Trash2,
  AlertCircle,
  Loader2,
  Clock
} from 'lucide-react';
import { toast } from 'sonner';

import type { Novedad } from '../types/novedad.types';
import { TIPO_NOVEDAD_OPCIONES } from '../types/novedad.types';
import { useNovedades } from '../hooks/useNovedades';
import NovedadForm from './NovedadForm';

interface NovedadListProps {
  periodoId?: number;
  empleadoId?: number;
}

const NovedadList: React.FC<NovedadListProps> = ({
  periodoId,
  empleadoId
}) => {
  const [showForm, setShowForm] = useState(false);
  const [selectedNovedad, setSelectedNovedad] = useState<Novedad | null>(null);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [novedadToDelete, setNovedadToDelete] = useState<number | null>(null);

  const {
    novedades,
    loading,
    error,
    crearNovedad,
    actualizarNovedad,
    eliminarNovedad,
  } = useNovedades({
    periodo: periodoId,
    empleado: empleadoId
  });

  const handleNuevaNovedad = () => {
    setSelectedNovedad(null);
    setShowForm(true);
  };

  const handleEditarNovedad = (novedad: Novedad) => {
    setSelectedNovedad(novedad);
    setShowForm(true);
  };

  const confirmarEliminacion = async () => {
    if (novedadToDelete) {
      const result = await eliminarNovedad(novedadToDelete);
      if (result.success) {
        toast.success('Novedad eliminada correctamente');
      }
      setDeleteDialogOpen(false);
      setNovedadToDelete(null);
    }
  };

  const handleFormSubmit = async (data: Record<string, unknown>) => {
    let result;
    if (selectedNovedad?.id) {
      result = await actualizarNovedad(selectedNovedad.id, data);
    } else {
      result = await crearNovedad(data);
    }

    if (result.success) {
      setShowForm(false);
      setSelectedNovedad(null);
    }
  };

  const getTipoLabel = (tipo: string) => {
    return TIPO_NOVEDAD_OPCIONES.find(opt => opt.value === tipo)?.label || tipo;
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(value);
  };

  if (loading && novedades.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 space-y-4">
        <Loader2 className="h-8 w-8 animate-spin text-nomin-accent-copper" />
        <p className="text-gray-500 font-medium">Cargando novedades...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Novedades del Periodo</h2>
          <p className="text-sm text-nomina-text-muted">Gestione horas extras, recargos y licencias</p>
        </div>
        <Button
          onClick={handleNuevaNovedad}
          className="bg-indigo-600 hover:bg-indigo-700 text-white gap-2"
        >
          <Plus className="h-4 w-4" />
          Registrar Novedad
        </Button>
      </div>

      <Card className="border-none shadow-sm overflow-hidden">
        <CardContent className="p-0">
          {error && (
            <div className="p-4">
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            </div>
          )}

          <div className="overflow-x-auto">
            <Table>
              <TableHeader className="bg-slate-50">
                <TableRow>
                  <TableHead className="font-semibold">Empleado</TableHead>
                  <TableHead className="font-semibold">Tipo</TableHead>
                  <TableHead className="font-semibold">Cantidad / Valor</TableHead>
                  <TableHead className="font-semibold">Periodo</TableHead>
                  <TableHead className="text-right font-semibold">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {novedades.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} className="h-32 text-center text-nomina-text-muted dark:text-nomina-text-muted italic">
                      No hay novedades registradas
                    </TableCell>
                  </TableRow>
                ) : (
                  novedades.map((novedad) => (
                    <TableRow key={novedad.id}>
                      <TableCell>
                        <div className="font-medium text-nomina-text dark:text-slate-100">{novedad.nombre_empleado || `ID: ${novedad.empleado}`}</div>
                        <div className="text-xs text-nomina-text-muted dark:text-nomina-text-muted">{novedad.referencia_soporte}</div>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline" className="bg-indigo-50 text-indigo-700 border-indigo-200">
                          {getTipoLabel(novedad.tipo)}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        {novedad.cantidad > 0 ? (
                          <div className="flex items-center gap-1 text-slate-700 dark:text-nomina-text-secondary font-medium">
                            <Clock className="h-3 w-3" /> {novedad.cantidad}
                          </div>
                        ) : (
                          <div className="flex items-center gap-1 text-green-700 dark:text-green-400 font-semibold">
                            {formatCurrency(novedad.valor)}
                          </div>
                        )}
                      </TableCell>
                      <TableCell className="text-sm text-nomina-text-secondary dark:text-nomina-text-muted">
                        {novedad.fecha_inicio ? formatISODate(novedad.fecha_inicio) : 'N/A'}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-nomina-text-secondary"
                            onClick={() => handleEditarNovedad(novedad)}
                          >
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-red-600 hover:bg-red-50"
                            onClick={() => {
                              setNovedadToDelete(novedad.id!);
                              setDeleteDialogOpen(true);
                            }}
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>

      <Dialog open={showForm} onOpenChange={setShowForm}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>{selectedNovedad ? 'Editar Novedad' : 'Nueva Novedad'}</DialogTitle>
          </DialogHeader>
          <NovedadForm
            novedad={selectedNovedad || undefined}
            periodoId={periodoId}
            empleadoId={empleadoId}
            onSubmit={handleFormSubmit}
            onCancel={() => setShowForm(false)}
          />
        </DialogContent>
      </Dialog>

      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>¿Eliminar novedad?</DialogTitle>
            <DialogDescription>
              Esta acción eliminará permanentemente el registro de la novedad.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>Cancelar</Button>
            <Button variant="destructive" onClick={confirmarEliminacion}>Eliminar</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default NovedadList;