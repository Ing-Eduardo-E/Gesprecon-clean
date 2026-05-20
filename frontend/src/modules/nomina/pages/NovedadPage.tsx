import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, CheckCircle, X as XIcon, HelpCircle, ChevronsUpDown, Check, DollarSign } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { cn } from '@/lib/utils';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Checkbox } from '@/components/ui/checkbox';
import { EmpleadoSelector } from '../components/EmpleadoSelector';
import { PeriodoSelector } from '../components/PeriodoSelector';
import { novedadService } from '../services/novedadService';
import { gespreconTheme } from '@/lib/theme';
import type { Empleado } from '../types/empleado.types';

interface NovedadPageProps {
  onBack?: () => void;
}

import {
  TIPOS_NOVEDAD,
  NovedadFormCard,
  GuiaNovedades,
} from './NovedadHelpers';

interface NovedadListItem {
  id: number;
  empleado_nombre?: string;
  empleado_codigo?: string;
  tipo: string;
  tipo_nombre?: string;
  categoria?: string;
  fecha_inicio: string;
  valor: number;
  estado: string;
  periodo_id?: number;
  genera_recobro?: boolean;
  tipo_entidad_recobro?: 'eps' | 'arl' | null;
  recobro_cobrado?: boolean;
}

const NovedadPage: React.FC<NovedadPageProps> = ({ onBack }) => {
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [selectedNovedades, setSelectedNovedades] = useState<number[]>([]);
  const [periodoFilter, setPeriodoFilter] = useState<number | null>(null);
  const [empleadoFilter, setEmpleadoFilter] = useState<number | null>(null);
  const [tipoFilter, setTipoFilter] = useState<string>('todos');
  const [tipoPopoverOpen, setTipoPopoverOpen] = useState(false);
  const [estadoFilter, setEstadoFilter] = useState<string>('activa');
  const [recobroFilter, setRecobroFilter] = useState<string>('todos');
  const [showGuia, setShowGuia] = useState(false);
  const queryClient = useQueryClient();

  // Fetch novedades usando el servicio
  const { data: novedadesData, isLoading } = useQuery({
    queryKey: ['novedades', periodoFilter, empleadoFilter, tipoFilter, estadoFilter, recobroFilter],
    queryFn: () => novedadService.listar({
      periodo: periodoFilter || undefined,
      empleado: empleadoFilter || undefined,
      tipo: tipoFilter !== 'todos' ? tipoFilter : undefined,
      estado: estadoFilter !== 'todos' ? estadoFilter : undefined,
      ...(recobroFilter === 'pendiente' && { genera_recobro: true, recobro_cobrado: false }),
      ...(recobroFilter === 'cobrado' && { genera_recobro: true, recobro_cobrado: true }),
    }),
  });

  const novedades = novedadesData?.results || [];

  // Mutación para aprobar novedades
  const aprobarMutation = useMutation({
    mutationFn: async (novedadIds: number[]) => {
      await Promise.all(novedadIds.map(id => novedadService.aprobar(id)));
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['novedades'] });
      setSelectedNovedades([]);
    },
  });

  // Mutación para rechazar novedades
  const rechazarMutation = useMutation({
    mutationFn: async (novedadIds: number[]) => {
      await Promise.all(novedadIds.map(id => novedadService.rechazar(id, 'Rechazado masivamente')));
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['novedades'] });
      setSelectedNovedades([]);
    },
  });

  // Mutación para marcar recobro como cobrado
  const marcarRecobroCobradoMutation = useMutation({
    mutationFn: (novedadId: number) =>
      novedadService.actualizar(novedadId, { recobro_cobrado: true }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['novedades'] });
    },
  });

  const handleCreate = () => {
    setEditingId(null);
    setShowForm(true);
  };

  const handleEdit = (novedadId: number) => {
    setEditingId(novedadId);
    setShowForm(true);
  };

  const handleFormSuccess = () => {
    queryClient.invalidateQueries({ queryKey: ['novedades'] });
  };

  const handleSelectNovedad = (novedadId: number, checked: boolean) => {
    if (checked) {
      setSelectedNovedades([...selectedNovedades, novedadId]);
    } else {
      setSelectedNovedades(selectedNovedades.filter(id => id !== novedadId));
    }
  };

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      const allIds = novedades
        .filter((n: NovedadListItem) => n.estado === 'activa')
        .map((n: NovedadListItem) => n.id);
      setSelectedNovedades(allIds);
    } else {
      setSelectedNovedades([]);
    }
  };

  const handleEmpleadoFilterChange = (empleado: Empleado | null) => {
    setEmpleadoFilter(empleado?.id || null);
  };

  const getEstadoBadge = (estado: string) => {
    const styles: Record<string, string> = {
      activa: 'bg-blue-100 text-blue-800 border-blue-200',
      pendiente: 'bg-yellow-100 text-yellow-800 border-yellow-200',
      aplicada: 'bg-green-100 text-green-800 border-green-200',
      cancelada: 'bg-red-100 text-red-800 border-red-200',
    };
    return (
      <Badge variant="outline" className={styles[estado] || ''}>
        {estado.charAt(0).toUpperCase() + estado.slice(1)}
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
      <NovedadFormCard
        editingId={editingId}
        onClose={() => { setShowForm(false); setEditingId(null); }}
        onSuccess={handleFormSuccess}
      />
    );
  }

  // Vista principal - Lista de novedades
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-nomin-accent-copper dark:dark:text-nomin-accent-copper">
            Gestión de Novedades
          </h1>
          <p className="text-gray-600 mt-1">
            Administra las novedades de nómina de los empleados
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => setShowGuia(true)}
            title="Guía de tipos de novedades"
          >
            <HelpCircle className="h-4 w-4 mr-2" />
            Guía
          </Button>
          <Button
            onClick={handleCreate}
            style={{
              backgroundColor: gespreconTheme.colors.primary,
              color: 'white',
            }}
          >
            <Plus className="h-4 w-4 mr-2" />
            Nueva Novedad
          </Button>
        </div>
      </div>

      <GuiaNovedades open={showGuia} onClose={() => setShowGuia(false)} />

      {/* Filtros */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <div className="flex-1">
              <label className="text-sm font-medium mb-2 block">Periodo</label>
              <PeriodoSelector
                value={periodoFilter || undefined}
                onChange={(value) => setPeriodoFilter(value || null)}
              />
            </div>
            <div className="flex-1">
              <label className="text-sm font-medium mb-2 block">Empleado</label>
              <EmpleadoSelector
                value={empleadoFilter || undefined}
                onChange={handleEmpleadoFilterChange}
              />
            </div>
            <div className="w-[240px]">
              <label className="text-sm font-medium mb-2 block">Tipo</label>
              <Popover open={tipoPopoverOpen} onOpenChange={setTipoPopoverOpen}>
                <PopoverTrigger asChild>
                  <Button
                    variant="outline"
                    role="combobox"
                    aria-expanded={tipoPopoverOpen}
                    className="w-full justify-between font-normal"
                  >
                    <span className="truncate">
                      {tipoFilter === 'todos'
                        ? 'Todos'
                        : TIPOS_NOVEDAD.find((t) => t.value === tipoFilter)?.label ?? 'Todos'}
                    </span>
                    <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-[280px] p-0" align="start">
                  <Command>
                    <CommandInput placeholder="Buscar tipo..." />
                    <CommandList>
                      <CommandEmpty>Sin resultados.</CommandEmpty>
                      <CommandGroup>
                        <CommandItem
                          value="todos"
                          onSelect={() => { setTipoFilter('todos'); setTipoPopoverOpen(false); }}
                        >
                          <Check className={cn('mr-2 h-4 w-4', tipoFilter === 'todos' ? 'opacity-100' : 'opacity-0')} />
                          Todos
                        </CommandItem>
                        {TIPOS_NOVEDAD.map((tipo) => (
                          <CommandItem
                            key={tipo.value}
                            value={tipo.label}
                            onSelect={() => { setTipoFilter(tipo.value); setTipoPopoverOpen(false); }}
                          >
                            <Check className={cn('mr-2 h-4 w-4', tipoFilter === tipo.value ? 'opacity-100' : 'opacity-0')} />
                            {tipo.label}
                          </CommandItem>
                        ))}
                      </CommandGroup>
                    </CommandList>
                  </Command>
                </PopoverContent>
              </Popover>
            </div>
            <div className="w-[200px]">
              <label className="text-sm font-medium mb-2 block">Estado</label>
              <Select value={estadoFilter} onValueChange={setEstadoFilter}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="activa">Activa</SelectItem>
                  <SelectItem value="pendiente">Pendiente</SelectItem>
                  <SelectItem value="aplicada">Aplicada</SelectItem>
                  <SelectItem value="cancelada">Cancelada</SelectItem>
                  <SelectItem value="todos">Todos</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="w-[200px]">
              <label className="text-sm font-medium mb-2 block">Recobro EPS/ARL</label>
              <Select value={recobroFilter} onValueChange={setRecobroFilter}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="todos">Todos</SelectItem>
                  <SelectItem value="pendiente">Pendiente de cobro</SelectItem>
                  <SelectItem value="cobrado">Cobrado</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Acciones masivas */}
      {selectedNovedades.length > 0 && (
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium">
                {selectedNovedades.length} novedad(es) seleccionada(s)
              </p>
              <div className="flex gap-2">
                <Button
                  onClick={() => aprobarMutation.mutate(selectedNovedades)}
                  disabled={aprobarMutation.isPending}
                  size="sm"
                  style={{
                    backgroundColor: gespreconTheme.colors.success,
                    color: 'white',
                  }}
                >
                  <CheckCircle className="h-4 w-4 mr-2" />
                  Aprobar Seleccionadas
                </Button>
                <Button
                  onClick={() => rechazarMutation.mutate(selectedNovedades)}
                  disabled={rechazarMutation.isPending}
                  size="sm"
                  variant="destructive"
                >
                  <XIcon className="h-4 w-4 mr-2" />
                  Rechazar Seleccionadas
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Tabla de novedades */}
      <Card>
        <CardContent className="pt-6">
          {isLoading ? (
            <div className="text-center py-8">Cargando novedades...</div>
          ) : novedades.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              No se encontraron novedades con los filtros seleccionados
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-[50px]">
                    <Checkbox
                      checked={selectedNovedades.length > 0 && selectedNovedades.length === novedades.filter((n: NovedadListItem) => n.estado === 'activa').length}
                      onCheckedChange={handleSelectAll}
                    />
                  </TableHead>
                  <TableHead>Empleado</TableHead>
                  <TableHead>Tipo</TableHead>
                  <TableHead>Fecha</TableHead>
                  <TableHead className="text-right">Valor</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead>Recobro</TableHead>
                  <TableHead className="text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {novedades.map((novedad: NovedadListItem) => (
                  <TableRow key={novedad.id}>
                    <TableCell>
                      {novedad.estado === 'activa' && (
                        <Checkbox
                          checked={selectedNovedades.includes(novedad.id)}
                          onCheckedChange={(checked) =>
                            handleSelectNovedad(novedad.id, checked as boolean)
                          }
                        />
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-col">
                        <span className="font-medium">{novedad.empleado_nombre || '-'}</span>
                        <span className="text-xs text-muted-foreground">{novedad.empleado_codigo || ''}</span>
                      </div>
                    </TableCell>
                    <TableCell>
                      {novedad.tipo_nombre || TIPOS_NOVEDAD.find((t) => t.value === novedad.tipo)?.label || novedad.tipo}
                    </TableCell>
                    <TableCell>{novedad.fecha_inicio}</TableCell>
                    <TableCell className="text-right">
                      {formatCurrency(novedad.valor)}
                    </TableCell>
                    <TableCell>{getEstadoBadge(novedad.estado)}</TableCell>
                    <TableCell>
                      {novedad.genera_recobro && (
                        novedad.recobro_cobrado ? (
                          <Badge variant="outline" className="text-xs text-green-700 dark:text-green-400 border-green-400 dark:border-green-600">
                            Cobrado ({novedad.tipo_entidad_recobro?.toUpperCase()})
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="text-xs text-amber-700 dark:text-amber-400 border-amber-400 dark:border-amber-600">
                            Pendiente {novedad.tipo_entidad_recobro?.toUpperCase()}
                          </Badge>
                        )
                      )}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        {novedad.estado === 'activa' && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleEdit(novedad.id)}
                          >
                            Editar
                          </Button>
                        )}
                        {novedad.genera_recobro && !novedad.recobro_cobrado && (
                          <Button
                            variant="ghost"
                            size="sm"
                            title="Marcar recobro como cobrado"
                            disabled={marcarRecobroCobradoMutation.isPending}
                            onClick={() => marcarRecobroCobradoMutation.mutate(novedad.id)}
                          >
                            <DollarSign className="h-4 w-4 text-amber-600" />
                          </Button>
                        )}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default NovedadPage;
