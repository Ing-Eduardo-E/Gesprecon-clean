import React, { useState } from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  Pagination,
  PaginationContent,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from '@/components/ui/pagination';
import {
  Plus,
  Edit,
  Trash2,
  Eye,
  Search,
  Filter,
  AlertCircle,
  Loader2
} from 'lucide-react';
import { toast } from 'sonner';

import type { Empleado, EmpleadoFilters } from '../types/empleado.types';
import { useEmpleados } from '../hooks/useEmpleados';
import EmpleadoForm from './EmpleadoForm';

interface EmpleadoListProps {
  onEmpleadoSelect?: (empleado: Empleado) => void;
}

const EmpleadoList: React.FC<EmpleadoListProps> = ({ onEmpleadoSelect }) => {
  const [showForm, setShowForm] = useState(false);
  const [selectedEmpleado, setSelectedEmpleado] = useState<Empleado | null>(null);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [empleadoToDelete, setEmpleadoToDelete] = useState<number | null>(null);

  const {
    empleados,
    loading,
    error,
    filters,
    pagination,
    crearEmpleado,
    actualizarEmpleado,
    eliminarEmpleado,
    cambiarPagina,
    cambiarFiltros
  } = useEmpleados();

  const handleNuevoEmpleado = () => {
    setSelectedEmpleado(null);
    setShowForm(true);
  };

  const handleEditarEmpleado = (empleado: Empleado) => {
    setSelectedEmpleado(empleado);
    setShowForm(true);
  };

  const handleVerEmpleado = (empleado: Empleado) => {
    if (onEmpleadoSelect) {
      onEmpleadoSelect(empleado);
    }
  };

  const handleEliminarEmpleado = (id: number) => {
    setEmpleadoToDelete(id);
    setDeleteDialogOpen(true);
  };

  const confirmarEliminacion = async () => {
    if (empleadoToDelete) {
      const result = await eliminarEmpleado(empleadoToDelete);
      if (result.success) {
        toast.success('Empleado eliminado correctamente');
      } else {
        toast.error(result.error || 'Error al eliminar el empleado');
      }
      setDeleteDialogOpen(false);
      setEmpleadoToDelete(null);
    }
  };

  const handleFormSubmit = async (empleado: Empleado) => {
    try {
      let result;
      if (empleado.id) {
        result = await actualizarEmpleado(empleado.id, empleado);
      } else {
        result = await crearEmpleado(empleado);
      }

      if (result.success) {
        toast.success(empleado.id ? 'Empleado actualizado correctamente' : 'Empleado creado correctamente');
        setShowForm(false);
        setSelectedEmpleado(null);
      } else {
        toast.error(result.error || 'Error al guardar el empleado');
      }
    } catch {
      toast.error('Error al procesar la solicitud');
    }
  };

  const handleFilterChange = (field: keyof EmpleadoFilters, value: string | number) => {
    cambiarFiltros({ ...filters, [field]: value });
  };

  const getEstadoBadge = (estado: string) => {
    switch (estado) {
      case 'ACTIVO':
        return <Badge className="bg-green-100 text-nomin-accent-green hover:bg-green-100 border-green-200">{estado}</Badge>;
      case 'INACTIVO':
        return <Badge variant="destructive">{estado}</Badge>;
      case 'EN_VACACIONES':
        return <Badge className="bg-nomin-accent-green/10 text-nomin-accent-green hover:bg-nomin-accent-green/10 border-nomin-accent-green/30">{estado}</Badge>;
      case 'EN_LICENCIA':
        return <Badge className="bg-yellow-100 text-yellow-800 hover:bg-yellow-100 border-yellow-200">{estado}</Badge>;
      default:
        return <Badge variant="secondary">{estado}</Badge>;
    }
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(value);
  };

  if (loading && empleados.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 space-y-4">
        <Loader2 className="h-8 w-8 animate-spin text-nomin-accent-copper" />
        <p className="text-nomina-text-muted font-medium">Cargando empleados...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Filtros */}
      <Card className="border-none shadow-sm bg-slate-50/50">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg font-semibold flex items-center gap-2">
            <Filter className="h-4 w-4 text-nomin-accent-copper" />
            Filtros de Búsqueda
          </CardTitle>
          <CardDescription>Refine la lista de empleados por estado, categoría o cargo</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
            <div className="space-y-2">
              <label className="text-sm font-medium">Estado</label>
              <Select
                value={filters.estado || 'all'}
                onValueChange={(value: string) => handleFilterChange('estado', value === 'all' ? '' : value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Todos" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todos</SelectItem>
                  <SelectItem value="ACTIVO">Activo</SelectItem>
                  <SelectItem value="INACTIVO">Inactivo</SelectItem>
                  <SelectItem value="EN_VACACIONES">En Vacaciones</SelectItem>
                  <SelectItem value="EN_LICENCIA">En Licencia</SelectItem>
                  <SelectItem value="EN_SUSPENSION">En Suspensión</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Categoría</label>
              <Select
                value={filters.categoria || 'all'}
                onValueChange={(value: string) => handleFilterChange('categoria', value === 'all' ? '' : value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Todas" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todas</SelectItem>
                  <SelectItem value="ADMINISTRATIVO">Administrativo</SelectItem>
                  <SelectItem value="OPERATIVO">Operativo</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Cargo</label>
              <div className="relative">
                <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-gray-400" />
                <Input
                  placeholder="Buscar cargo..."
                  className="pl-9"
                  value={filters.cargo || ''}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => handleFilterChange('cargo', e.target.value)}
                />
              </div>
            </div>

            <div className="flex justify-end">
              <Button
                onClick={handleNuevoEmpleado}
                className="bg-nomin-accent-copper hover:bg-blue-700 text-white gap-2 px-6"
              >
                <Plus className="h-4 w-4" />
                Nuevo Empleado
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Tabla de empleados */}
      <Card className="border-none shadow-sm overflow-hidden">
        <CardHeader className="bg-white border-b pb-4">
          <div className="flex justify-between items-center">
            <div>
              <CardTitle className="text-xl font-bold text-gray-800">Directorio de Empleados</CardTitle>
              <CardDescription>Mostrando {empleados.length} empleados registrados</CardDescription>
            </div>
          </div>
        </CardHeader>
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
                  <TableHead className="font-semibold text-nomina-text-secondary">ID</TableHead>
                  <TableHead className="font-semibold text-nomina-text-secondary">Beneficiario</TableHead>
                  <TableHead className="font-semibold text-nomina-text-secondary">Cargo</TableHead>
                  <TableHead className="font-semibold text-nomina-text-secondary">Nivel</TableHead>
                  <TableHead className="font-semibold text-nomina-text-secondary">Categoría</TableHead>
                  <TableHead className="font-semibold text-nomina-text-secondary">Salario</TableHead>
                  <TableHead className="font-semibold text-slate-700 dark:text-slate-300">Estado</TableHead>
                  <TableHead className="text-right font-semibold text-slate-700 dark:text-slate-300">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {empleados.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={8} className="h-32 text-center text-nomina-text-muted dark:text-slate-400">
                      No se encontraron empleados con los filtros actuales
                    </TableCell>
                  </TableRow>
                ) : (
                  empleados.map((empleado) => (
                    <TableRow key={empleado.id}>
                      <TableCell className="font-mono text-xs">{empleado.id}</TableCell>
                      <TableCell className="font-medium text-slate-900 dark:text-slate-100">{empleado.beneficiario_id}</TableCell>
                      <TableCell>{empleado.cargo}</TableCell>
                      <TableCell>{empleado.nivel_salarial}</TableCell>
                      <TableCell>
                        <span className="text-xs uppercase tracking-wider text-nomina-text-muted dark:text-slate-400">{empleado.categoria}</span>
                      </TableCell>
                      <TableCell className="font-semibold text-slate-700 dark:text-slate-300">{formatCurrency(empleado.salario_basico)}</TableCell>
                      <TableCell>{getEstadoBadge(empleado.estado)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-nomin-accent-copper hover:text-nomina-text hover:bg-nomin-accent-copper/10"
                            onClick={() => handleVerEmpleado(empleado)}
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-slate-600 hover:text-slate-700 hover:bg-slate-100"
                            onClick={() => handleEditarEmpleado(empleado)}
                          >
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-nomin-accent-rose hover:text-red-700 hover:bg-red-50"
                            onClick={() => handleEliminarEmpleado(empleado.id!)}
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

          {/* Paginación */}
          {pagination.total_pages > 1 && (
            <div className="p-4 border-t">
              <Pagination>
                <PaginationContent>
                  <PaginationItem>
                    <PaginationPrevious
                      onClick={() => pagination.has_prev && cambiarPagina(pagination.page - 1)}
                      className={!pagination.has_prev ? "pointer-events-none opacity-50" : "cursor-pointer"}
                    />
                  </PaginationItem>

                  {Array.from({ length: pagination.total_pages }, (_, i) => i + 1).map((p) => (
                    <PaginationItem key={p}>
                      <PaginationLink
                        isActive={p === pagination.page}
                        onClick={() => cambiarPagina(p)}
                        className="cursor-pointer"
                      >
                        {p}
                      </PaginationLink>
                    </PaginationItem>
                  ))}

                  <PaginationItem>
                    <PaginationNext
                      onClick={() => pagination.has_next && cambiarPagina(pagination.page + 1)}
                      className={!pagination.has_next ? "pointer-events-none opacity-50" : "cursor-pointer"}
                    />
                  </PaginationItem>
                </PaginationContent>
              </Pagination>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Formulario de empleado */}
      <Dialog open={showForm} onOpenChange={setShowForm}>
        <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="text-nomina-text">{selectedEmpleado ? 'Editar Empleado' : 'Nuevo Empleado'}</DialogTitle>
            <DialogDescription className="text-nomina-text-secondary">
              Complete la información detallada del empleado para su vinculación a la nómina.
            </DialogDescription>
          </DialogHeader>
          <EmpleadoForm
            empleadoId={selectedEmpleado?.id}
            onSubmit={handleFormSubmit}
            onCancel={() => setShowForm(false)}
          />
        </DialogContent>
      </Dialog>

      {/* Diálogo de confirmación de eliminación */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>¿Confirmar eliminación?</DialogTitle>
            <DialogDescription>
              Esta acción eliminará permanentemente al empleado y no podrá recuperarse.
              Considere desactivarlo si desea mantener el historial.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="gap-2 sm:gap-0">
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancelar
            </Button>
            <Button
              className="bg-nomin-accent-rose hover:bg-red-700 text-white"
              onClick={confirmarEliminacion}
            >
              Eliminar Definitivamente
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default EmpleadoList;