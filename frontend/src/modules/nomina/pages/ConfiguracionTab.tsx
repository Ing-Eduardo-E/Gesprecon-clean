import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Save, Building2, Calendar, DollarSign, AlertCircle,
  Edit, X, Info, User, Phone, Mail, MapPin, ShieldCheck, FileText, ToggleLeft,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import api from '@/services/api';
import { getErrorMessage } from '@/utils/getErrorMessage';
import { FieldRow, ConfiguracionNomina } from './ConfiguracionNominaHelpers';

const ConfiguracionTab: React.FC = () => {
  const queryClient = useQueryClient();
  const [editMode, setEditMode] = useState(false);
  const [formData, setFormData] = useState<Partial<ConfiguracionNomina>>({});

  const { data: rawData, isLoading, isError, refetch } = useQuery({
    queryKey: ['nomina', 'configuracion'],
    queryFn: async () => {
      const res = await api.get('/nomina/configuracion/');
      const raw = res.data;
      const list: ConfiguracionNomina[] = Array.isArray(raw) ? raw : (raw.results ?? []);
      return list[0] ?? null;
    },
  });

  const config = rawData;

  const updateMutation = useMutation({
    mutationFn: async (data: Partial<ConfiguracionNomina>) => {
      if (!config?.empresa_id) throw new Error('Sin configuración para actualizar');
      await api.patch(`/nomina/configuracion/${config.empresa_id}/`, data);
    },
    onSuccess: () => {
      toast.success('Configuración actualizada correctamente');
      queryClient.invalidateQueries({ queryKey: ['nomina', 'configuracion'] });
      setEditMode(false);
    },
    onError: (err: unknown) => {
      toast.error('Error al actualizar', {
        description: getErrorMessage(err),
      });
    },
  });

  const handleEdit = () => {
    setFormData(config ?? {});
    setEditMode(true);
  };

  const handleCancel = () => {
    setFormData({});
    setEditMode(false);
  };

  const handleSave = () => {
    updateMutation.mutate(formData);
  };

  const setField = (key: string, value: string | number | boolean | null) => {
    setFormData((prev) => ({ ...prev, [key]: value }));
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-16">
        <div className="text-center">
          <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-cyan-500 border-r-transparent mb-3" />
          <p className="text-cyan-600 dark:text-nomin-accent-copper">Cargando configuración...</p>
        </div>
      </div>
    );
  }

  if (isError || !config) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-red-500 dark:text-red-400">
        <AlertCircle className="w-10 h-10 mb-3" />
        <p className="font-medium">
          {isError ? 'Error al cargar la configuración' : 'No hay configuración disponible'}
        </p>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetch()}
          className="mt-3 border-red-200 dark:border-red-800 text-red-600 dark:text-red-400"
        >
          Reintentar
        </Button>
      </div>
    );
  }

  const PERIODICIDAD_LABELS: Record<string, string> = {
    mensual: 'Mensual',
    quincenal: 'Quincenal',
  };

  const METODO_PAGO_LABELS: Record<string, string> = {
    transferencia: 'Transferencia bancaria',
    efectivo: 'Efectivo',
    cheque: 'Cheque',
  };

  const ARL_LABELS: Record<string, string> = {
    I: 'Nivel I — 0.522%',
    II: 'Nivel II — 1.044%',
    III: 'Nivel III — 2.436%',
    IV: 'Nivel IV — 4.350%',
    V: 'Nivel V — 6.960%',
  };

  const TIPO_PERSONA_LABELS: Record<string, string> = {
    juridica: 'Persona jurídica',
    natural: 'Persona natural',
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-nomina-text dark:text-nomin-accent-copper flex items-center gap-2">
          <Building2 className="w-4 h-4" />
          Datos de la Empresa
        </h2>
        <div className="flex gap-2">
          {!editMode ? (
            <Button
              variant="outline"
              size="sm"
              onClick={handleEdit}
              className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/60 text-nomin-accent-copper dark:text-nomin-accent-copper hover:bg-nomin-accent-copper/10 dark:hover:bg-cyan-900/30"
            >
              <Edit className="w-3.5 h-3.5 mr-1" />
              Editar
            </Button>
          ) : (
            <>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleCancel}
                className="text-nomina-text-muted dark:text-slate-400 hover:text-gray-700 dark:hover:text-slate-200"
              >
                <X className="w-3.5 h-3.5 mr-1" />
                Cancelar
              </Button>
              <Button
                size="sm"
                onClick={handleSave}
                disabled={updateMutation.isPending}
                className="bg-nomin-accent-copper hover:bg-blue-700 dark:bg-nomin-accent-copper dark:hover:bg-cyan-700 text-white"
              >
                <Save className="w-3.5 h-3.5 mr-1" />
                {updateMutation.isPending ? 'Guardando...' : 'Guardar cambios'}
              </Button>
            </>
          )}
        </div>
      </div>

      {!editMode ? (
        <div className="space-y-4">
          {/* Sección: Datos de la empresa */}
          <Card className="border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40 dark:bg-nomina-bg-card/50">
            <CardContent className="pt-5 pb-5">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h3 className="text-xs font-semibold text-nomin-accent-copper dark:text-nomin-accent-copper uppercase mb-3">
                    Identificación
                  </h3>
                  <FieldRow
                    label="Razón Social"
                    value={config.razon_social}
                    icon={Building2}
                  />
                  <FieldRow
                    label="NIT"
                    value={config.nit ? `${config.nit}-${config.digito_verificacion ?? '0'}` : '—'}
                    icon={FileText}
                  />
                  <FieldRow
                    label="Tipo de persona"
                    value={TIPO_PERSONA_LABELS[config.tipo_persona ?? ''] ?? config.tipo_persona}
                    icon={ShieldCheck}
                  />
                  <FieldRow
                    label="Representante Legal"
                    value={config.representante_legal}
                    icon={User}
                  />
                  <FieldRow
                    label="Doc. Representante"
                    value={config.representante_legal_documento}
                    icon={FileText}
                  />
                </div>
                <div>
                  <h3 className="text-xs font-semibold text-nomin-accent-copper dark:text-nomin-accent-copper uppercase mb-3">
                    Contacto y Ubicación
                  </h3>
                  <FieldRow label="Correo" value={config.email} icon={Mail} />
                  <FieldRow label="Teléfono" value={config.telefono} icon={Phone} />
                  <FieldRow label="Dirección" value={config.direccion} icon={MapPin} />
                  <FieldRow label="Municipio" value={config.municipio} icon={MapPin} />
                  <FieldRow label="Departamento" value={config.departamento} icon={MapPin} />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Sección: Configuración nómina */}
          <Card className="border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40 dark:bg-nomina-bg-card/50">
            <CardContent className="pt-5 pb-5">
              <h3 className="text-xs font-semibold text-nomin-accent-copper dark:text-nomin-accent-copper uppercase mb-3">
                Parámetros de Nómina
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <FieldRow
                    label="Clase de riesgo ARL"
                    value={ARL_LABELS[config.clase_riesgo_arl ?? ''] ?? config.clase_riesgo_arl}
                    icon={ShieldCheck}
                  />
                  <FieldRow
                    label="Periodicidad de pago"
                    value={PERIODICIDAD_LABELS[config.periodicidad_pago ?? ''] ?? config.periodicidad_pago}
                    icon={Calendar}
                  />
                  <FieldRow
                    label="Método de pago"
                    value={METODO_PAGO_LABELS[config.metodo_pago ?? ''] ?? config.metodo_pago}
                    icon={DollarSign}
                  />
                </div>
                <div>
                  <FieldRow
                    label="Fecha inicio cálculo"
                    value={config.fecha_inicio_calculo}
                    icon={Calendar}
                  />
                  <div className="flex items-center justify-between py-2 border-b border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/30">
                    <span className="text-sm text-nomin-accent-copper dark:text-nomin-accent-copper flex items-center gap-1.5">
                      <ToggleLeft className="w-3.5 h-3.5" />
                      Nómina electrónica
                    </span>
                    <span className={`text-sm font-semibold ${
                      config.nomina_electronica_activa
                        ? 'text-green-700 dark:text-green-400'
                        : 'text-nomina-text-muted dark:text-slate-400'
                    }`}>
                      {config.nomina_electronica_activa ? 'Activa' : 'Inactiva'}
                    </span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : (
        <div className="space-y-4">
          {/* Formulario: Datos empresa */}
          <Card className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/40 bg-nomin-accent-copper/10/20 dark:bg-nomin-accent-copper/10/20">
            <CardContent className="pt-5 pb-5">
              <h3 className="text-xs font-semibold text-nomin-accent-copper dark:text-nomin-accent-copper uppercase mb-4">Identificación</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Razón Social</Label>
                  <Input
                    value={formData.razon_social ?? ''}
                    onChange={(e) => setField('razon_social', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-500"
                  />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <div className="col-span-2 space-y-1">
                    <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">NIT</Label>
                    <Input
                      value={formData.nit ?? ''}
                      onChange={(e) => setField('nit', e.target.value)}
                      className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-500"
                      placeholder="900123456"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">DV</Label>
                    <Input
                      maxLength={1}
                      value={formData.digito_verificacion ?? ''}
                      onChange={(e) => setField('digito_verificacion', e.target.value)}
                      className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100"
                    />
                  </div>
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Tipo de Persona</Label>
                  <Select
                    value={formData.tipo_persona ?? ''}
                    onValueChange={(v) => setField('tipo_persona', v)}
                  >
                    <SelectTrigger className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100">
                      <SelectValue placeholder="Seleccionar..." />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="juridica">Persona jurídica</SelectItem>
                      <SelectItem value="natural">Persona natural</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Representante Legal</Label>
                  <Input
                    value={formData.representante_legal ?? ''}
                    onChange={(e) => setField('representante_legal', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Documento Representante</Label>
                  <Input
                    value={formData.representante_legal_documento ?? ''}
                    onChange={(e) => setField('representante_legal_documento', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Correo electrónico</Label>
                  <Input
                    type="email"
                    value={formData.email ?? ''}
                    onChange={(e) => setField('email', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-500"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Teléfono</Label>
                  <Input
                    value={formData.telefono ?? ''}
                    onChange={(e) => setField('telefono', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Dirección</Label>
                  <Input
                    value={formData.direccion ?? ''}
                    onChange={(e) => setField('direccion', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Municipio</Label>
                  <Input
                    value={formData.municipio ?? ''}
                    onChange={(e) => setField('municipio', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Departamento</Label>
                  <Input
                    value={formData.departamento ?? ''}
                    onChange={(e) => setField('departamento', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Formulario: Parámetros nómina */}
          <Card className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/40 bg-nomin-accent-copper/10/20 dark:bg-nomin-accent-copper/10/20">
            <CardContent className="pt-5 pb-5">
              <h3 className="text-xs font-semibold text-nomin-accent-copper dark:text-nomin-accent-copper uppercase mb-4">Parámetros de Nómina</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Clase de Riesgo ARL</Label>
                  <Select
                    value={formData.clase_riesgo_arl ?? ''}
                    onValueChange={(v) => setField('clase_riesgo_arl', v)}
                  >
                    <SelectTrigger className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100">
                      <SelectValue placeholder="Seleccionar nivel..." />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="I">Nivel I — 0.522%</SelectItem>
                      <SelectItem value="II">Nivel II — 1.044%</SelectItem>
                      <SelectItem value="III">Nivel III — 2.436%</SelectItem>
                      <SelectItem value="IV">Nivel IV — 4.350%</SelectItem>
                      <SelectItem value="V">Nivel V — 6.960%</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Periodicidad de Pago</Label>
                  <Select
                    value={formData.periodicidad_pago ?? ''}
                    onValueChange={(v) => setField('periodicidad_pago', v)}
                  >
                    <SelectTrigger className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100">
                      <SelectValue placeholder="Seleccionar..." />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="quincenal">Quincenal</SelectItem>
                      <SelectItem value="mensual">Mensual</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Método de Pago</Label>
                  <Select
                    value={formData.metodo_pago ?? ''}
                    onValueChange={(v) => setField('metodo_pago', v)}
                  >
                    <SelectTrigger className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100">
                      <SelectValue placeholder="Seleccionar..." />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="transferencia">Transferencia bancaria</SelectItem>
                      <SelectItem value="efectivo">Efectivo</SelectItem>
                      <SelectItem value="cheque">Cheque</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase">Fecha inicio cálculo</Label>
                  <Input
                    type="date"
                    value={formData.fecha_inicio_calculo ?? ''}
                    onChange={(e) => setField('fecha_inicio_calculo', e.target.value)}
                    className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/50 dark:bg-slate-800 dark:text-slate-100 dark:[color-scheme:dark]"
                  />
                </div>
                <div className="flex items-center gap-3 py-2">
                  <Switch
                    id="nomina-electronica"
                    checked={formData.nomina_electronica_activa ?? false}
                    onCheckedChange={(v) => setField('nomina_electronica_activa', v)}
                  />
                  <Label
                    htmlFor="nomina-electronica"
                    className="text-nomin-accent-copper dark:text-nomin-accent-copper text-xs font-semibold uppercase cursor-pointer"
                  >
                    Nómina electrónica activa
                  </Label>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};

// ---------------------------------------------------------------------------
// Sub-component: ParametrosLegalesTab
// ---------------------------------------------------------------------------


export { ConfiguracionTab };
