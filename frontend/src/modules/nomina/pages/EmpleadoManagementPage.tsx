import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import { empleadoService } from '../services';
import api from '@/services/api';
import { Search, Edit, Eye, Download, ExternalLink, Users, UserCheck, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { EmpleadoForm } from '../components/forms/EmpleadoForm';
import { VincularEmpleadoModal } from '../components/forms/VincularEmpleadoModal';
import { EmpleadoDetailView } from './EmpleadoDetailView';
import type { EmpleadoListItem, EmpleadosListResponse } from '../types/empleado.types';

interface EmpleadoManagementPageProps {
  onBack?: () => void;
}

const EmpleadoManagementPage: React.FC<EmpleadoManagementPageProps> = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [showForm, setShowForm] = useState(false);
  const [showDetail, setShowDetail] = useState(false);
  const [showVincular, setShowVincular] = useState(false);
  const [selectedEmpleadoId, setSelectedEmpleadoId] = useState<number | null>(null);
  const [selectedEmpleado, setSelectedEmpleado] = useState<EmpleadoListItem | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [estadoFilter, setEstadoFilter] = useState('todos');
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);

  // Auto-abrir modal de vinculación si se navega desde el asistente de onboarding
  useEffect(() => {
    if (searchParams.get('vincular') === 'true') {
      setShowVincular(true);
    }
  }, [searchParams]);

  // Fetch empleados
  const { data: empleadosData, isLoading, refetch } = useQuery({
    queryKey: ['empleados', searchTerm, estadoFilter, page, pageSize],
    queryFn: () =>
      empleadoService.listar({
        search: searchTerm || undefined,
        estado: estadoFilter !== 'todos' ? estadoFilter : undefined,
        page,
        page_size: pageSize,
      }),
  });

  const handleEdit = (empleado: EmpleadoListItem) => {
    setSelectedEmpleadoId(empleado.id);
    setSelectedEmpleado(empleado);
    setShowForm(true);
    setShowDetail(false);
  };

  const handleViewDetail = (empleado: EmpleadoListItem) => {
    setSelectedEmpleadoId(empleado.id);
    setSelectedEmpleado(empleado);
    setShowDetail(true);
    setShowForm(false);
  };

  const handleFormClose = () => {
    setShowForm(false);
    setSelectedEmpleadoId(null);
    setSelectedEmpleado(null);
    refetch();
  };

  const handleDetailClose = () => {
    setShowDetail(false);
    setSelectedEmpleadoId(null);
    setSelectedEmpleado(null);
  };

  const handleExport = () => {
    const results = empleadosData?.results ?? [];
    if (!results.length) { toast.error('No hay empleados para exportar'); return; }
    const headers = ['Código','Nombre','Documento','Cargo','Salario','Estado','Fecha Ingreso'];
    const rows = results.map((e: EmpleadoListItem) => [
      e.codigo, e.nombre_completo, `${e.tipo_identificacion} ${e.numero_identificacion}`,
      e.cargo, e.salario_base, e.estado, e.fecha_ingreso,
    ]);
    const csv = [headers, ...rows].map(r => r.map((c: string | number) => `"${String(c ?? '').replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `empleados_${new Date().toISOString().slice(0,10)}.csv`;
    document.body.appendChild(a); a.click();
    document.body.removeChild(a); URL.revokeObjectURL(url);
    toast.success('Archivo CSV descargado');
  };

  const getEstadoBadge = (estado: string) => {
    const styles = {
      ACTIVO: 'bg-green-100 text-green-800 border-green-200',
      INACTIVO: 'bg-gray-100 text-gray-800 border-gray-200',
      RETIRADO: 'bg-red-100 text-red-800 border-red-200',
      VACACIONES: 'bg-blue-100 text-blue-800 border-blue-200',
      INCAPACITADO: 'bg-yellow-100 text-yellow-800 border-yellow-200',
    };
    return (
      <Badge variant="outline" className={styles[estado as keyof typeof styles] || ''}>
        {estado}
      </Badge>
    );
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
    }).format(value);
  };

  // Si está mostrando el formulario
  if (showForm) {
    return (
      <EmpleadoForm
        empleadoId={selectedEmpleadoId ?? undefined}
        onBack={handleFormClose}
        onSuccess={handleFormClose}
      />
    );
  }

  // Si está mostrando el detalle
  if (showDetail && selectedEmpleado) {
    return <EmpleadoDetailView empleado={selectedEmpleado} onBack={handleDetailClose} />;
  }

  // Vista principal - Lista de empleados
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-nomina-text">
            Gestión de Empleados
          </h1>
          <p className="text-nomina-text-secondary mt-1">
            Administra la información laboral y de nómina de los empleados
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={handleExport}>
            <Download className="h-4 w-4 mr-2" />
            Exportar
          </Button>
          <Button
            variant="outline"
            onClick={() => navigate('/dashboard/beneficiarios?tipo=EMPLEADO')}
            className="border-blue-300 text-blue-600 hover:bg-blue-50 dark:border-blue-700 dark:text-blue-400 dark:hover:bg-blue-950/30"
          >
            <Users className="h-4 w-4 mr-2" />
            Ver en Beneficiarios
            <ExternalLink className="h-3 w-3 ml-1" />
          </Button>
          <Button
            onClick={() => setShowVincular(true)}
            className="bg-blue-600 hover:bg-blue-700 text-white"
          >
            <UserCheck className="h-4 w-4 mr-2" />
            Vincular empleado
          </Button>
        </div>
      </div>

      {/* Banner informativo: los datos personales de empleados se gestionan en Beneficiarios */}
      <div className="flex items-start gap-3 p-4 rounded-lg border border-blue-200 bg-blue-50 dark:border-blue-800/50 dark:bg-blue-950/20">
        <UserCheck className="h-5 w-5 text-blue-500 mt-0.5 shrink-0" />
        <div className="flex-1 min-w-0">
          <p className="font-medium text-sm text-blue-700 dark:text-blue-300">
            Vinculación desde el módulo de Beneficiarios
          </p>
          <p className="text-xs text-blue-600/70 dark:text-blue-400/70 mt-0.5">
            Los empleados de nómina se importan a partir de beneficiarios de tipo{' '}
            <strong>Empleado</strong> ya registrados. Usa el botón{' '}
            <strong>Vincular empleado</strong> para unirlos a la nómina completando sus datos laborales.
          </p>
        </div>
      </div>

      {/* Filtros y búsqueda */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
                <Input
                  placeholder="Buscar por nombre, documento o código..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <Select value={estadoFilter} onValueChange={setEstadoFilter}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="Filtrar por estado" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="todos">Todos los estados</SelectItem>
                <SelectItem value="ACTIVO">Activo</SelectItem>
                <SelectItem value="INACTIVO">Inactivo</SelectItem>
                <SelectItem value="RETIRADO">Retirado</SelectItem>
                <SelectItem value="VACACIONES">Vacaciones</SelectItem>
                <SelectItem value="INCAPACITADO">Incapacitado</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Estadísticas rápidas */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Total Empleados
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{empleadosData?.count || 0}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Activos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {(empleadosData as EmpleadosListResponse | undefined)?.activos ?? '—'}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Nómina Mensual
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {(empleadosData as EmpleadosListResponse | undefined)?.nomina_total
                ? formatCurrency((empleadosData as EmpleadosListResponse).nomina_total)
                : '—'}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Costo Total
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {(empleadosData as EmpleadosListResponse | undefined)?.costo_total
                ? formatCurrency((empleadosData as EmpleadosListResponse).costo_total)
                : '—'}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tabla de empleados */}
      <Card>
        <CardContent className="pt-6">
          {isLoading ? (
            <div className="text-center py-8">Cargando empleados...</div>
          ) : !empleadosData?.results?.length ? (
            /* Empty state: no hay empleados vinculados aún */
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <div className="w-16 h-16 rounded-full bg-blue-50 dark:bg-blue-950/30 flex items-center justify-center mb-4">
                <UserCheck className="h-8 w-8 text-blue-400" />
              </div>
              <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-1">
                No hay empleados vinculados
              </h3>
              <p className="text-sm text-slate-500 dark:text-slate-400 max-w-sm mb-6">
                Para tener empleados en nómina primero debes crear el registro en{' '}
                <strong>Beneficiarios</strong> con tipo{' '}
                <strong>Empleado</strong>, luego vincularlo aquí con sus datos laborales.
              </p>
              <div className="flex gap-3">
                <Button
                  variant="outline"
                  onClick={() => navigate('/dashboard/beneficiarios?tipo=EMPLEADO')}
                  className="border-blue-300 text-blue-600 hover:bg-blue-50 dark:border-blue-700 dark:text-blue-400"
                >
                  <Users className="h-4 w-4 mr-2" />
                  Ir a Beneficiarios
                </Button>
                <Button
                  onClick={() => setShowVincular(true)}
                  className="bg-blue-600 hover:bg-blue-700 text-white"
                >
                  <UserCheck className="h-4 w-4 mr-2" />
                  Vincular empleado existente
                </Button>
              </div>
            </div>
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Código</TableHead>
                    <TableHead>Nombre</TableHead>
                    <TableHead>Documento</TableHead>
                    <TableHead>Cargo</TableHead>
                    <TableHead>Salario</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {empleadosData?.results?.map((empleado: EmpleadoListItem) => (
                    <TableRow key={empleado.id}>
                      <TableCell className="font-medium">{empleado.codigo}</TableCell>
                      <TableCell>{empleado.nombre_completo}</TableCell>
                      <TableCell>{empleado.numero_identificacion}</TableCell>
                      <TableCell>{empleado.cargo}</TableCell>
                      <TableCell>{formatCurrency(empleado.salario_base)}</TableCell>
                      <TableCell>{getEstadoBadge(empleado.estado)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleViewDetail(empleado)}
                            title="Ver detalle"
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleEdit(empleado)}
                            title="Editar"
                          >
                            <Edit className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              {/* Paginación */}
              {empleadosData && empleadosData.count > pageSize && (
                <div className="flex justify-between items-center mt-4">
                  <div className="text-sm text-gray-600">
                    Mostrando {((page - 1) * pageSize) + 1} a{' '}
                    {Math.min(page * pageSize, empleadosData.count)} de{' '}
                    {empleadosData.count} empleados
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setPage(p => Math.max(1, p - 1))}
                      disabled={page === 1}
                    >
                      Anterior
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setPage(p => p + 1)}
                      disabled={page * pageSize >= empleadosData.count}
                    >
                      Siguiente
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>

      {/* Modal de vinculación — se activa con el botón "Vincular empleado" del header */}
      <VincularEmpleadoModal
        open={showVincular}
        onClose={() => setShowVincular(false)}
        onSuccess={() => {
          setShowVincular(false);
          refetch();
        }}
      />
    </div>
  );
};

export default EmpleadoManagementPage;
