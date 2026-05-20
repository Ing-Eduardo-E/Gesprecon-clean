import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Save, DollarSign, Percent, AlertCircle,
  Edit, X, Info, Calendar, ShieldCheck,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import api from '@/services/api';
import { getErrorMessage } from '@/utils/getErrorMessage';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import type { ParametrosAnuales } from '../types';
import { formatMoney, formatPct, FieldRow, ParametrosHistoricoTable } from './ConfiguracionNominaHelpers';

const ParametrosLegalesTab: React.FC = () => {
  const queryClient = useQueryClient();
  const { vigenciaActual, vigencias, modoConsulta } = useVigenciaContext();
  const [editMode, setEditMode] = useState(false);
  const [createMode, setCreateMode] = useState(false);
  const [createAnio, setCreateAnio] = useState<number | null>(null);
  const [editValues, setEditValues] = useState<Partial<ParametrosAnuales>>({});

  const { data: rawData, isLoading, isError, refetch } = useQuery({
    queryKey: ['nomina', 'parametros-anuales'],
    queryFn: async () => {
      const res = await api.get('/nomina/parametros-anuales/');
      const raw = res.data;
      return (Array.isArray(raw) ? raw : raw.results ?? []) as ParametrosAnuales[];
    },
  });

  const updateMutation = useMutation({
    mutationFn: async ({ id, data }: { id: number; data: Partial<ParametrosAnuales> }) => {
      const res = await api.patch(`/nomina/parametros-anuales/${id}/`, data);
      return res.data;
    },
    onSuccess: () => {
      toast.success('Parámetros actualizados correctamente');
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-anuales'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-vigentes'] });
      setEditMode(false);
    },
    onError: (err: unknown) => {
      toast.error('Error al actualizar parámetros', {
        description: getErrorMessage(err),
      });
    },
  });

  const handleEdit = (params: ParametrosAnuales) => {
    setEditValues({ ...params });
    setEditMode(true);
  };

  const handleSave = (id: number) => {
    updateMutation.mutate({ id, data: editValues });
  };

  const createMutation = useMutation({
    mutationFn: async (payload: Partial<ParametrosAnuales> & { vigencia_id: number }) => {
      const res = await api.post('/nomina/parametros-anuales/', payload);
      return res.data as ParametrosAnuales;
    },
    onSuccess: (data) => {
      toast.success(`Parámetros ${data.anio} creados correctamente`);
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-anuales'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-vigentes'] });
      setCreateMode(false);
      setEditMode(false);
      setEditValues({});
      setCreateAnio(null);
    },
    onError: (err: unknown) => {
      toast.error('No se pudo crear los parámetros', {
        description: getErrorMessage(err),
      });
    },
  });

  const handleStartCreate = (anio: number) => {
    setCreateAnio(anio);
    setCreateMode(true);
    setEditMode(true);
    setEditValues({});
  };

  const handleCreate = () => {
    const anio = createAnio ?? activeAnio;
    if (!anio) return;
    const vigencia = vigencias.find((v) => v.anio === anio);
    if (!vigencia) {
      toast.error(`No existe vigencia fiscal ${anio}. Créela primero en Vigencias.`);
      return;
    }
    createMutation.mutate({ ...editValues, vigencia_id: vigencia.id } as Partial<ParametrosAnuales> & { vigencia_id: number });
  };

  const handleCancelEdit = () => {
    setEditMode(false);
    setCreateMode(false);
    setCreateAnio(null);
    setEditValues({});
  };

  const parametros = rawData ?? [];

  // -----------------------------------------------------------------------
  // ANCLA DE VIGENCIA: El año activo es SIEMPRE el de vigenciaActual.
  // El módulo de nómina no puede navegar libremente entre años —
  // la vigencia global de la aplicación lo controla.
  // -----------------------------------------------------------------------
  const activeAnio = vigenciaActual?.anio ?? null;

  // El parámetro del año de la vigencia activa
  const selected = parametros.find((p) => p.anio === activeAnio);

  // -----------------------------------------------------------------------
  // Reglas de negocio para crear parámetros del año siguiente:
  //  1. Solo en diciembre (el administrador prepara el siguiente ejercicio)
  //  2. La vigencia fiscal del año siguiente debe existir en el módulo de Vigencias
  //  3. Los parámetros de nómina para ese año aún NO existen
  //  4. Solo cuando se está en la vigencia activa (no modoConsulta)
  // -----------------------------------------------------------------------
  // CRÍTICO: nunca usar año del sistema como fallback.
  const nextAnio = (vigenciaActual?.anio ?? 0) + 1;
  const nextAnioExiste = parametros.some((p) => p.anio === nextAnio);
  const esDiciembre = new Date().getMonth() === 11;
  const vigenciaNextAnioExiste = vigencias.some((v) => v.anio === nextAnio);
  const puedeCrearNextAnio = !modoConsulta && esDiciembre && vigenciaNextAnioExiste && !nextAnioExiste;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-16">
        <div className="text-center">
          <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-blue-500 border-r-transparent mb-3" />
          <p className="text-nomin-accent-copper">Cargando parámetros legales...</p>
        </div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-red-500">
        <AlertCircle className="w-10 h-10 mb-3" />
        <p className="font-medium">Error al cargar los parámetros legales</p>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetch()}
          className="mt-3 border-red-200 text-red-600"
        >
          Reintentar
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header — vigencia activa + controles */}
      <div className="flex items-center justify-between">
        {/* Indicador de vigencia activa (no selector libre) */}
        <div className="flex items-center gap-3">
          <span className="text-sm text-nomin-accent-copper dark:text-nomin-accent-copper font-medium">Vigencia:</span>
          {activeAnio ? (
            <div className="flex items-center gap-2">
              <span className="px-3 py-1 rounded-full text-sm font-medium border bg-nomin-accent-copper dark:bg-cyan-700 text-white border-blue-600 dark:border-cyan-600">
                {activeAnio}
              </span>
              {modoConsulta && (
                <span className="flex items-center gap-1 text-xs text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/50 border border-amber-200 dark:border-amber-700/50 px-2 py-0.5 rounded-full">
                  <Info className="w-3 h-3" />
                  Solo lectura
                </span>
              )}
            </div>
          ) : (
            <span className="text-sm text-nomina-text-muted dark:text-slate-500 italic">Sin vigencia activa</span>
          )}
        </div>

        {/* Controles: editar (solo vigencia activa) / crear siguiente año */}
        <div className="flex items-center gap-2">
          {/* Editar solo en vigencia activa, no en modoConsulta */}
          {selected && !editMode && !modoConsulta && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleEdit(selected)}
              className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/60 text-nomin-accent-copper dark:text-nomin-accent-copper hover:bg-nomin-accent-copper/10 dark:hover:bg-cyan-900/30"
            >
              <Edit className="w-3.5 h-3.5 mr-1" />
              Editar valores
            </Button>
          )}
          {editMode && (
            <>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleCancelEdit}
                className="text-nomina-text-muted dark:text-slate-400 hover:text-gray-700 dark:hover:text-slate-200"
              >
                <X className="w-3.5 h-3.5 mr-1" />
                Cancelar
              </Button>
              <Button
                size="sm"
                onClick={() => createMode ? handleCreate() : selected && handleSave(selected.id)}
                disabled={createMode ? createMutation.isPending : updateMutation.isPending}
                className="bg-nomin-accent-copper hover:bg-blue-700 dark:bg-nomin-accent-copper dark:hover:bg-cyan-700 text-white"
              >
                <Save className="w-3.5 h-3.5 mr-1" />
                {(createMode ? createMutation.isPending : updateMutation.isPending) ? 'Guardando...' : 'Guardar'}
              </Button>
            </>
          )}
          {/* Botón / aviso crear año siguiente — solo en vigencia activa */}
          {!modoConsulta && !editMode && !nextAnioExiste && (
            puedeCrearNextAnio ? (
              <Button
                size="sm"
                variant="outline"
                disabled={createMutation.isPending}
                onClick={() => handleStartCreate(nextAnio)}
                className="border-green-300 text-green-700 hover:bg-green-50 shrink-0"
              >
                <Calendar className="w-3.5 h-3.5 mr-1" />
                {createMutation.isPending ? 'Creando...' : `Crear parámetros ${nextAnio}`}
              </Button>
            ) : esDiciembre && !vigenciaNextAnioExiste ? (
              <div className="flex items-center gap-1.5 text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-md px-3 py-1.5 max-w-xs">
                <Info className="w-3.5 h-3.5 shrink-0" />
                <span>Primero cree la vigencia fiscal <strong>{nextAnio}</strong> en el módulo de Vigencias</span>
              </div>
            ) : !esDiciembre && vigenciaNextAnioExiste ? (
              <div className="flex items-center gap-1.5 text-xs text-nomina-text-muted bg-gray-50 border border-gray-200 rounded-md px-3 py-1.5">
                <Calendar className="w-3.5 h-3.5 shrink-0" />
                <span>Parámetros {nextAnio} disponibles en <strong>diciembre</strong></span>
              </div>
            ) : null
          )}
          {/* Botón agregar parámetros del año activo cuando NO existen aún */}
          {!modoConsulta && !editMode && !selected && activeAnio && (
            <Button
              size="sm"
              disabled={createMutation.isPending}
              onClick={() => handleStartCreate(activeAnio)}
              className="bg-nomin-accent-copper hover:opacity-90 text-white shrink-0"
            >
              <Calendar className="w-3.5 h-3.5 mr-1" />
              {createMutation.isPending ? 'Creando...' : `Agregar parámetros ${activeAnio}`}
            </Button>
          )}
        </div>
      </div>

      {(selected || createMode) ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Salarios base */}
          <Card className="border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40 dark:bg-nomina-bg-card/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-nomina-text dark:text-cyan-200 flex items-center gap-2">
                <DollarSign className="w-4 h-4" />
                Salarios Base {selected?.anio ?? createAnio ?? activeAnio}
                {editMode && (
                  <span className="ml-2 text-xs font-normal text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/50 px-2 py-0.5 rounded-full border border-amber-200 dark:border-amber-700/50">
                    Editando
                  </span>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {editMode ? (
                <>
                  <div className="space-y-1">
                    <Label className="text-xs text-nomin-accent-copper dark:text-nomin-accent-copper">SMMLV / SMLMV</Label>
                    <Input
                      type="number"
                      value={editValues.smlmv ?? ''}
                      onChange={(e) => setEditValues((v) => ({ ...v, smlmv: Number(e.target.value) }))}
                      placeholder="Ej: 1750900"
                      className="h-8 text-sm dark:bg-slate-800 dark:border-nomin-accent-copper/40/50 dark:text-slate-100 dark:placeholder:text-slate-500"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-nomin-accent-copper dark:text-nomin-accent-copper">Auxilio de Transporte</Label>
                    <Input
                      type="number"
                      value={editValues.auxilio_transporte ?? ''}
                      onChange={(e) => setEditValues((v) => ({ ...v, auxilio_transporte: Number(e.target.value) }))}
                      placeholder="Ej: 249095"
                      className="h-8 text-sm dark:bg-slate-800 dark:border-nomin-accent-copper/40/50 dark:text-slate-100 dark:placeholder:text-slate-500"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-nomin-accent-copper dark:text-nomin-accent-copper">Auxilio de Conectividad Digital</Label>
                    <Input
                      type="number"
                      value={editValues.auxilio_conectividad_digital ?? ''}
                      onChange={(e) => setEditValues((v) => ({ ...v, auxilio_conectividad_digital: Number(e.target.value) }))}
                      placeholder="Ej: 249095"
                      className="h-8 text-sm dark:bg-slate-800 dark:border-nomin-accent-copper/40/50 dark:text-slate-100 dark:placeholder:text-slate-500"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-nomin-accent-copper dark:text-nomin-accent-copper">
                      Subsidio de Alimentación{' '}
                      <span className="text-nomina-text-muted dark:text-slate-500 font-normal">(definido por la entidad, $0 si no aplica)</span>
                    </Label>
                    <Input
                      type="number"
                      value={editValues.subsidio_alimentacion ?? ''}
                      onChange={(e) => setEditValues((v) => ({ ...v, subsidio_alimentacion: Number(e.target.value) }))}
                      placeholder="Ej: 150000 o 0"
                      className="h-8 text-sm dark:bg-slate-800 dark:border-nomin-accent-copper/40/50 dark:text-slate-100 dark:placeholder:text-slate-500"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-nomin-accent-copper dark:text-nomin-accent-copper">
                      Umbral Bonificación Servicios{' '}
                      <span className="text-nomina-text-muted dark:text-slate-500 font-normal">(Decreto 620/2025 — salario hasta este valor: 50%; superior: 35%)</span>
                    </Label>
                    <Input
                      type="number"
                      value={editValues.umbral_bonificacion_servicios ?? ''}
                      onChange={(e) => setEditValues((v) => ({ ...v, umbral_bonificacion_servicios: Number(e.target.value) }))}
                      placeholder="Ej: 2774076"
                      className="h-8 text-sm dark:bg-slate-800 dark:border-nomin-accent-copper/40/50 dark:text-slate-100 dark:placeholder:text-slate-500"
                    />
                  </div>
                </>
              ) : (
                <>
                  <FieldRow label="SMMLV / SMLMV" value={formatMoney(selected.smlmv)} icon={DollarSign} />
                  <FieldRow
                    label="Auxilio de Transporte"
                    value={formatMoney(selected.auxilio_transporte)}
                    icon={DollarSign}
                  />
                  <FieldRow
                    label="Auxilio de Conectividad Digital"
                    value={formatMoney(selected.auxilio_conectividad_digital)}
                    icon={DollarSign}
                  />
                  {Number(selected.subsidio_alimentacion) > 0 && (
                    <FieldRow
                      label="Subsidio de Alimentación"
                      value={formatMoney(selected.subsidio_alimentacion)}
                      icon={DollarSign}
                    />
                  )}
                  {Number(selected.subsidio_alimentacion) === 0 && (
                    <FieldRow
                      label="Subsidio de Alimentación"
                      value={<span className="text-nomina-text-muted italic text-xs">No configurado ($0)</span>}
                      icon={DollarSign}
                    />
                  )}
                  <FieldRow
                    label="Umbral Bonificación Servicios"
                    value={
                      Number(selected.umbral_bonificacion_servicios) > 0
                        ? formatMoney(selected.umbral_bonificacion_servicios)
                        : <span className="text-nomina-text-muted italic text-xs">No configurado ($0)</span>
                    }
                    icon={DollarSign}
                  />
                </>
              )}
            </CardContent>
          </Card>

          {/* Tasas de S.S. y parafiscales — solo lectura, definidas por ley */}
          {selected && !createMode && (
            <Card className="border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40 dark:bg-nomina-bg-card/50 md:col-span-2">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-semibold text-nomina-text dark:text-cyan-200 flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4" />
                  Tasas de Seguridad Social y Parafiscales {selected.anio}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-xs text-nomin-accent-copper dark:text-nomin-accent-copper mb-4 flex items-start gap-1.5">
                  <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  Porcentajes fijados por ley para entidades públicas colombianas. Se aplican automáticamente al calcular la nómina.
                </p>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {([
                    { label: 'Salud empleado',   value: selected.tasa_salud_empleado },
                    { label: 'Salud empleador',   value: selected.tasa_salud_empleador },
                    { label: 'Pensión empleado',  value: selected.tasa_pension_empleado },
                    { label: 'Pensión empleador', value: selected.tasa_pension_empleador },
                    { label: 'Caja Compensación', value: selected.tasa_caja_compensacion },
                    { label: 'ICBF',              value: selected.tasa_icbf },
                    { label: 'SENA',              value: selected.tasa_sena },
                    { label: 'ESAP',              value: selected.tasa_esap },
                    { label: 'Min. Educación',    value: selected.tasa_ministerio_educacion },
                    { label: 'Int. Cesantías',    value: selected.tasa_intereses_cesantias },
                    { label: 'Bonif. bajo',       value: selected.porcentaje_bonificacion_bajo },
                    { label: 'Bonif. alto',       value: selected.porcentaje_bonificacion_alto },
                  ] as { label: string; value: number | undefined }[]).map(({ label, value }) => (
                    <div key={label} className="bg-white dark:bg-slate-800/60 rounded-lg border border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40 p-3 text-center">
                      <p className="text-xs text-nomin-accent-copper dark:text-nomin-accent-copper mb-1">{label}</p>
                      <p className="text-lg font-bold text-nomina-text dark:text-slate-100">{value !== undefined ? formatPct(value) : '—'}</p>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center py-12 text-blue-400 dark:text-nomin-accent-copper">
          <Calendar className="w-10 h-10 mb-3 opacity-40" />
          <p className="font-medium text-nomin-accent-copper dark:text-cyan-500 mb-4">
            {parametros.length === 0
              ? 'No hay parámetros legales configurados'
              : 'Seleccione un año para ver los parámetros'}
          </p>
          {!modoConsulta && activeAnio && (
            <div className="flex flex-col items-center gap-2">
              <p className="text-xs text-nomina-text-muted text-center max-w-sm">
                Complete los valores legales (SMLMV, auxilio transporte, tasas de SS, UVT, etc.)
                según lo establecido para su entidad en este año y guarde para crear el registro.
              </p>
              <Button
                size="sm"
                disabled={createMutation.isPending}
                onClick={() => handleStartCreate(activeAnio)}
                className="bg-nomin-accent-copper hover:opacity-90 text-white mt-1"
              >
                <Calendar className="w-3.5 h-3.5 mr-1" />
                {createMutation.isPending ? 'Creando...' : `Agregar parámetros ${activeAnio}`}
              </Button>
            </div>
          )}
        </div>
      )}

      {/* Tabla histórica */}
      {parametros.length > 1 && (
        <ParametrosHistoricoTable parametros={parametros} activeAnio={activeAnio} />
      )}
    </div>
  );
};


export { ParametrosLegalesTab };
