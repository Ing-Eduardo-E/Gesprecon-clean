/**
 * Página de Gestión de Deudores/Suscriptores
 * 
 * Para EICE: Gestión masiva de usuarios/suscriptores de servicios
 * Para otras entidades: Terceros que deben dinero a la entidad
 * 
 * Funcionalidades:
 * - Listado paginado con búsqueda
 * - Filtros por tipo, estado, zona, estrato
 * - Importación masiva desde Excel
 * - Exportación a Excel
 * - CRUD individual
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Dialog,
  DialogContent,
  DialogTitle,
} from '@/components/ui/dialog';
import { VisuallyHidden } from '@radix-ui/react-visually-hidden';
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
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Users,
  Search,
  Plus,
  Upload,
  Download,
  MoreHorizontal,
  Pencil,
  Trash2,
  Eye,
  RefreshCw,
  Filter,
  Building2,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react';
import { toast } from 'sonner';
import * as XLSX from 'xlsx';
import { saveAs } from 'file-saver';

import { TutorialButton } from '@/components/ui/TutorialButton';
import { deudoresTutorial } from '@/hooks/tutorials/tutorialConfigs';

import { useDeudores, useDeudor, useEliminarDeudor } from '../hooks';
import { CrearDeudorForm, ImportarDeudoresModal } from '../components';
import {
  TipoDeudor,
  TipoDeudorLabels,
  EstadoDeudor,
  EstadoDeudorLabels,
  type DeudorList,
  type TipoDeudorType,
  type EstadoDeudorType,
  type Deudor,
} from '../types';
import type { GetDeudoresParams } from '../services';

// ===== COMPONENTE PARA EDITAR DEUDOR =====
// Carga el deudor completo antes de mostrar el formulario
interface EditarDeudorWrapperProps {
  deudorId: number;
  onClose: () => void;
  onSuccess: () => void;
}

const EditarDeudorWrapper: React.FC<EditarDeudorWrapperProps> = ({ 
  deudorId, 
  onClose, 
  onSuccess 
}) => {
  const { data: deudor, isLoading, error } = useDeudor(deudorId);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-8">
        <RefreshCw className="h-6 w-6 animate-spin mr-2" />
        <span>Cargando deudor...</span>
      </div>
    );
  }

  if (error || !deudor) {
    return (
      <div className="p-4 text-red-500">
        Error al cargar el deudor. Por favor, intente nuevamente.
      </div>
    );
  }

  return (
    <CrearDeudorForm
      deudorEditar={deudor}
      onClose={onClose}
      onSuccess={onSuccess}
    />
  );
};

// ===== COMPONENTE PRINCIPAL =====

interface DeudoresPageProps {
  /** Callback opcional para cerrar (si se usa como subcomponente) */
  onCerrar?: () => void;
}

export const DeudoresPage: React.FC<DeudoresPageProps> = ({ onCerrar }) => {
  const navigate = useNavigate();
  
  /**
   * Handler para cerrar la página
   * Usa callback si está disponible, sino navega hacia atrás
   */
  const handleCerrar = () => {
    if (onCerrar) {
      onCerrar();
    } else {
      navigate(-1);
    }
  };
  
  // Estados de filtros
  const [busqueda, setBusqueda] = useState('');
  const [tipoDeudor, setTipoDeudor] = useState<TipoDeudorType | 'todos'>('todos');
  const [estado, setEstado] = useState<EstadoDeudorType | 'todos'>('todos');
  const [page, setPage] = useState(1);
  const [pageSize] = useState(25);

  // Estados de modales
  const [mostrarCrear, setMostrarCrear] = useState(false);
  const [mostrarImportar, setMostrarImportar] = useState(false);
  const [deudorAEliminar, setDeudorAEliminar] = useState<DeudorList | null>(null);
  const [deudorAEditar, setDeudorAEditar] = useState<DeudorList | null>(null);

  // Query params
  const params: GetDeudoresParams = {
    page,
    page_size: pageSize,
    search: busqueda || undefined,
    tipo_deudor: tipoDeudor !== 'todos' ? tipoDeudor : undefined,
    estado: estado !== 'todos' ? estado : undefined,
  };

  const { data, isLoading, refetch } = useDeudores(params);
  const eliminarMutation = useEliminarDeudor();

  // Handlers
  const handleBuscar = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
  };

  const handleExportar = () => {
    if (!data?.results?.length) {
      toast.error('No hay datos para exportar');
      return;
    }

    const datosExport = data.results.map((d) => ({
      identificacion: d.numero_identificacion,
      nombre_completo: d.nombre_completo,
      tipo_deudor: TipoDeudorLabels[d.tipo_deudor] || d.tipo_deudor,
      estado: EstadoDeudorLabels[d.estado] || d.estado,
      telefono: d.telefono || '',
      email: d.email || '',
      codigo_cliente: d.codigo_cliente || '',
    }));

    const ws = XLSX.utils.json_to_sheet(datosExport);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Deudores');
    
    const excelBuffer = XLSX.write(wb, { bookType: 'xlsx', type: 'array' });
    const blob = new Blob([excelBuffer], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    });
    saveAs(blob, `deudores_${new Date().toISOString().slice(0, 10)}.xlsx`);
    
    toast.success('Exportación completada');
  };

  const handleEliminar = async () => {
    if (!deudorAEliminar) return;
    
    try {
      await eliminarMutation.mutateAsync(deudorAEliminar.id);
      setDeudorAEliminar(null);
      toast.success('Deudor eliminado');
    } catch (error) {
      toast.error('Error al eliminar deudor');
    }
  };

  const getEstadoBadgeVariant = (estado: EstadoDeudorType) => {
    switch (estado) {
      case EstadoDeudor.ACTIVO:
        return 'default';
      case EstadoDeudor.INACTIVO:
        return 'secondary';
      case EstadoDeudor.SUSPENDIDO:
        return 'outline';
      case EstadoDeudor.EN_COBRO_COACTIVO:
        return 'destructive';
      default:
        return 'secondary';
    }
  };

  const totalPages = data ? Math.ceil(data.count / pageSize) : 0;

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div data-tutorial="header-deudores">
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Users className="h-6 w-6" />
            Gestión de Deudores
          </h1>
          <p className="text-muted-foreground">
            Administración de terceros y suscriptores para reconocimiento de ingresos
          </p>
        </div>
        <div className="flex items-center gap-2">
          <TutorialButton tutorial={deudoresTutorial} />
          <Button 
            variant="outline" 
            onClick={handleExportar} 
            disabled={!data?.results?.length}
            data-tutorial="btn-exportar"
          >
            <Download className="h-4 w-4 mr-2" />
            Exportar
          </Button>
          <Button 
            variant="outline" 
            onClick={() => setMostrarImportar(true)}
            data-tutorial="btn-importar"
          >
            <Upload className="h-4 w-4 mr-2" />
            Importar
          </Button>
          <Button 
            onClick={() => setMostrarCrear(true)}
            data-tutorial="btn-nuevo-deudor"
          >
            <Plus className="h-4 w-4 mr-2" />
            Nuevo Deudor
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleCerrar}
            className="h-9 w-9 p-0 hover:bg-red-100 dark:hover:bg-red-900/30"
            title="Cerrar y volver"
          >
            <X className="h-4 w-4 text-red-500" />
          </Button>
        </div>
      </div>

      {/* Filtros */}
      <Card>
        <CardContent className="pt-6">
          <form onSubmit={handleBuscar} className="flex gap-4 items-end">
            <div className="flex-1">
              <label className="text-sm font-medium mb-2 block">Buscar</label>
              <div className="relative" data-tutorial="busqueda">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
                <Input
                  placeholder="Buscar por nombre, documento, código cliente..."
                  value={busqueda}
                  onChange={(e) => setBusqueda(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <div className="w-48" data-tutorial="filtro-tipo">
              <label className="text-sm font-medium mb-2 block">Tipo</label>
              <Select value={tipoDeudor} onValueChange={(v) => { setTipoDeudor(v as TipoDeudorType | 'todos'); setPage(1); }}>
                <SelectTrigger>
                  <SelectValue placeholder="Todos" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="todos">Todos</SelectItem>
                  {Object.entries(TipoDeudorLabels).map(([key, label]) => (
                    <SelectItem key={key} value={key}>{label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="w-40" data-tutorial="filtro-estado">
              <label className="text-sm font-medium mb-2 block">Estado</label>
              <Select value={estado} onValueChange={(v) => { setEstado(v as EstadoDeudorType | 'todos'); setPage(1); }}>
                <SelectTrigger>
                  <SelectValue placeholder="Todos" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="todos">Todos</SelectItem>
                  {Object.entries(EstadoDeudorLabels).map(([key, label]) => (
                    <SelectItem key={key} value={key}>{label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button type="submit" variant="secondary" data-tutorial="btn-filtrar">
              <Filter className="h-4 w-4 mr-2" />
              Filtrar
            </Button>
            <Button type="button" variant="ghost" onClick={() => refetch()} data-tutorial="btn-refrescar">
              <RefreshCw className="h-4 w-4" />
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Tabla de Resultados */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg">
              {data?.count || 0} deudores encontrados
            </CardTitle>
            <div className="text-sm text-muted-foreground">
              Página {page} de {totalPages || 1}
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <div className="w-8 h-8 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin" />
            </div>
          ) : !data?.results?.length ? (
            <div className="text-center py-12 text-gray-500">
              <Building2 className="h-16 w-16 mx-auto mb-4 text-gray-300" />
              <p className="text-lg font-medium">No se encontraron deudores</p>
              <p className="text-sm mt-1">
                {busqueda || tipoDeudor !== 'todos' || estado !== 'todos'
                  ? 'Intente con otros filtros'
                  : 'Cree un nuevo deudor o importe desde Excel'}
              </p>
              <div className="flex gap-2 justify-center mt-4">
                <Button variant="outline" onClick={() => setMostrarImportar(true)}>
                  <Upload className="h-4 w-4 mr-2" />
                  Importar Excel
                </Button>
                <Button onClick={() => setMostrarCrear(true)}>
                  <Plus className="h-4 w-4 mr-2" />
                  Nuevo Deudor
                </Button>
              </div>
            </div>
          ) : (
            <>
              <div className="rounded-md border" data-tutorial="tabla-deudores">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Identificación</TableHead>
                      <TableHead>Nombre / Razón Social</TableHead>
                      <TableHead>Tipo</TableHead>
                      <TableHead>Código Cliente</TableHead>
                      <TableHead>Contacto</TableHead>
                      <TableHead>Estado</TableHead>
                      <TableHead className="w-[70px]"></TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.results.map((deudor) => (
                      <TableRow key={deudor.id}>
                        <TableCell className="font-mono">
                          {deudor.identificacion_completa}
                        </TableCell>
                        <TableCell className="font-medium max-w-[200px] truncate">
                          {deudor.nombre_completo}
                        </TableCell>
                        <TableCell className="text-sm text-gray-500">
                          {TipoDeudorLabels[deudor.tipo_deudor] || deudor.tipo_deudor}
                        </TableCell>
                        <TableCell className="font-mono text-sm">
                          {deudor.codigo_cliente || '—'}
                        </TableCell>
                        <TableCell className="text-sm">
                          {deudor.telefono || deudor.email || '—'}
                        </TableCell>
                        <TableCell>
                          <Badge variant={getEstadoBadgeVariant(deudor.estado)}>
                            {EstadoDeudorLabels[deudor.estado] || deudor.estado}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button 
                                variant="ghost" 
                                size="sm" 
                                className="h-8 w-8 p-0"
                                data-tutorial="acciones-deudor"
                              >
                                <MoreHorizontal className="h-4 w-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem onClick={() => navigate(`/dashboard/ingresos/deudores/${deudor.id}`)}>
                                <Eye className="h-4 w-4 mr-2" />
                                Ver detalle
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => setDeudorAEditar(deudor)}>
                                <Pencil className="h-4 w-4 mr-2" />
                                Editar
                              </DropdownMenuItem>
                              <DropdownMenuItem
                                className="text-red-600"
                                onClick={() => setDeudorAEliminar(deudor)}
                              >
                                <Trash2 className="h-4 w-4 mr-2" />
                                Eliminar
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>

              {/* Paginación */}
              <div className="flex items-center justify-between mt-4" data-tutorial="paginacion">
                <div className="text-sm text-gray-500">
                  Mostrando {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, data.count)} de {data.count}
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    disabled={page === 1}
                  >
                    <ChevronLeft className="h-4 w-4" />
                    Anterior
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                    disabled={page >= totalPages}
                  >
                    Siguiente
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </>
          )}
        </CardContent>
      </Card>

      {/* Modal Crear Deudor */}
      <Dialog open={mostrarCrear} onOpenChange={setMostrarCrear}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" aria-describedby={undefined}>
          <VisuallyHidden>
            <DialogTitle>Registrar Nuevo Deudor</DialogTitle>
          </VisuallyHidden>
          <CrearDeudorForm
            onClose={() => setMostrarCrear(false)}
            onSuccess={() => {
              setMostrarCrear(false);
              refetch();
            }}
          />
        </DialogContent>
      </Dialog>

      {/* Modal Editar Deudor */}
      <Dialog open={!!deudorAEditar} onOpenChange={(open) => !open && setDeudorAEditar(null)}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" aria-describedby={undefined}>
          <VisuallyHidden>
            <DialogTitle>Editar Deudor</DialogTitle>
          </VisuallyHidden>
          {deudorAEditar && (
            <EditarDeudorWrapper
              deudorId={deudorAEditar.id}
              onClose={() => setDeudorAEditar(null)}
              onSuccess={() => {
                setDeudorAEditar(null);
                refetch();
              }}
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Modal Importar */}
      <ImportarDeudoresModal
        open={mostrarImportar}
        onOpenChange={setMostrarImportar}
        onSuccess={() => {
          refetch();
        }}
      />

      {/* Dialog Confirmar Eliminar */}
      <AlertDialog open={!!deudorAEliminar} onOpenChange={() => setDeudorAEliminar(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>¿Eliminar deudor?</AlertDialogTitle>
            <AlertDialogDescription>
              Esta acción no se puede deshacer. Se eliminará permanentemente el deudor{' '}
              <strong>{deudorAEliminar?.nombre_completo}</strong> ({deudorAEliminar?.numero_identificacion}).
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleEliminar}
              className="bg-red-600 hover:bg-red-700"
            >
              Eliminar
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default DeudoresPage;