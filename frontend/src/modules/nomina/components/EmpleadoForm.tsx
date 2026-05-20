import React, { useState, useEffect } from 'react';
import { CentroCostoSelector } from '@/components/selectors/CentroCostoSelector';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { FechaHabilPicker } from '@/modules/configuracion';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { empleadoSchema, EmpleadoFormData } from './EmpleadoFormSchema';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { SelectorBeneficiario, TipoBeneficiario } from '@/modules/beneficiarios';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import {
  Save,
  User,
  DollarSign,
  Clock,
  Loader2,
  ShieldCheck,
  CreditCard
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';
import type { Empleado } from '../types/empleado.types';
import { useEmpleado } from '../hooks/useEmpleado';
import { useCatalogosNomina } from '../hooks/useCatalogosNomina';

interface EmpleadoFormProps {
  empleadoId?: number;
  onSubmit: (empleado: Empleado) => void;
  onCancel: () => void;
}



const EmpleadoForm: React.FC<EmpleadoFormProps> = ({ empleadoId, onSubmit, onCancel }) => {
  const [activeTab, setActiveTab] = useState("personales");
  const { user } = useAuth();
  const isEICE = user?.empresa?.tipo === 'EICE';
  const { empleado, loading: loadingEmpleado } = useEmpleado(empleadoId || null);
  const { catalogos, loading: loadingCatalogos } = useCatalogosNomina();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    reset,
    control,
    formState: { errors, isSubmitting }
  } = useForm<EmpleadoFormData>({
    resolver: zodResolver(empleadoSchema) as ReturnType<typeof zodResolver<EmpleadoFormData>>,
    defaultValues: {
      empresa_id: 0,
      beneficiario_id: 0,
      tipo_contrato: 'TERMINO_INDEFINIDO',
      tipo_salario: 'ORDINARIO',
      fecha_vinculacion: '',
      cargo: '',
      nivel_salarial: '1',
      categoria: 'ADMINISTRATIVO',
      salario_basico: 1423500,
      entidad_salud: 0,
      entidad_pension: 0,
      entidad_arl: 0,
      clase_riesgo_arl: 'I',
      entidad_cesantias: 0,
      caja_compensacion: 0,
      metodo_pago: 'TRANSFERENCIA',
      tipo_cuenta_bancaria: 'AHORROS',
      banco: 0,
      numero_cuenta: '',
      fecha_inicio_contrato: '',
      tipo_jornada: 'COMPLETA',
      horas_semanales: 40,
      estado: 'ACTIVO',
      tipo_asignacion_cc: null
    }
  });

  useEffect(() => {
    if (empleado) {
      // Extraer datos del beneficiario y aplanarlos para el formulario
      const formData = {
        ...empleado,
        // Datos personales del beneficiario
        tipo_documento: empleado.beneficiario?.tipo_identificacion || '',
        numero_documento: empleado.beneficiario?.numero_identificacion || '',
        primer_nombre: empleado.beneficiario?.primer_nombre || '',
        segundo_nombre: empleado.beneficiario?.segundo_nombre || '',
        primer_apellido: empleado.beneficiario?.primer_apellido || '',
        segundo_apellido: empleado.beneficiario?.segundo_apellido || '',
        fecha_nacimiento: empleado.beneficiario?.fecha_nacimiento || '',
        genero: empleado.beneficiario?.genero || 'M',
        estado_civil: empleado.beneficiario?.estado_civil || 'S',
        email: empleado.beneficiario?.email || '',
        telefono: empleado.beneficiario?.telefono || '',
        direccion: empleado.beneficiario?.direccion || '',
        ciudad: empleado.beneficiario?.ciudad || '',
        contacto_emergencia_nombre: empleado.beneficiario?.contacto_emergencia_nombre || '',
        contacto_emergencia_telefono: empleado.beneficiario?.contacto_emergencia_telefono || '',
      };
      reset(formData as Partial<EmpleadoFormData>);
    }
  }, [empleado, reset]);

  const onFormSubmit = async (data: EmpleadoFormData) => {
    try {
      const payload = data as unknown as Empleado;
      if (empleadoId) payload.id = empleadoId;
      await onSubmit(payload);
    } catch (error) {
      toast.error('Error al procesar la solicitud');
    }
  };

  if ((loadingEmpleado && empleadoId) || loadingCatalogos) {
    return (
      <div className="flex flex-col items-center justify-center p-12 space-y-4">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <p className="text-muted-foreground animate-pulse">Cargando información laboral...</p>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Registrar Nuevo Empleado</h1>
          <p className="text-muted-foreground">Completa toda la información del empleado</p>
        </div>
      </div>

      <form onSubmit={handleSubmit(onFormSubmit)}>
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid grid-cols-4 w-full h-12 bg-muted/50 p-1">
            <TabsTrigger value="personales" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">Datos Personales</TabsTrigger>
            <TabsTrigger value="afiliaciones" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">Afiliaciones</TabsTrigger>
            <TabsTrigger value="laborales" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">Datos Laborales</TabsTrigger>
            <TabsTrigger value="pago" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">Método de Pago</TabsTrigger>
          </TabsList>

          <div className="mt-6">
            {/* TABS CONTENT: DATOS PERSONALES */}
            <TabsContent value="personales">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <User className="h-5 w-5 text-primary" />
                    Información Personal
                  </CardTitle>
                  <CardDescription>Datos de identificación y contacto</CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2 col-span-2">
                      <Controller
                        name="beneficiario_id"
                        control={control}
                        render={({ field }) => (
                          <SelectorBeneficiario
                            label="Persona / Beneficiario *"
                            description="Seleccione la persona del catálogo general"
                            value={empleado?.beneficiario || null}
                            onChange={(b) => field.onChange(b?.id || 0)}
                            disabled={!!empleadoId}
                            tiposBeneficiario={[
                              TipoBeneficiario.EMPLEADO
                            ]}
                            required
                          />
                        )}
                      />
                      {errors.beneficiario_id && <p className="text-xs text-destructive font-medium">{errors.beneficiario_id.message}</p>}
                    </div>

                    <div className="space-y-2">
                      <Label>Contacto Emergencia - Nombre</Label>
                      <Input placeholder="Nombre completo" {...register('contacto_emergencia_nombre')} />
                    </div>
                    <div className="space-y-2">
                      <Label>Contacto Emergencia - Teléfono</Label>
                      <Input placeholder="Número telefónico" {...register('contacto_emergencia_telefono')} />
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* TABS CONTENT: AFILIACIONES */}
            <TabsContent value="afiliaciones">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <ShieldCheck className="h-5 w-5 text-primary" />
                    Afiliaciones a Seguridad Social
                  </CardTitle>
                  <CardDescription>EPS, Pensión, Cesantías y Caja de Compensación</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-6">
                    <div className="space-y-2">
                      <Label className={cn(errors.entidad_salud && "text-destructive")}>EPS *</Label>
                      <Select value={String(watch('entidad_salud'))} onValueChange={(v) => setValue('entidad_salud', Number(v))}>
                        <SelectTrigger className={cn(errors.entidad_salud && "border-destructive")}><SelectValue placeholder="Seleccione EPS" /></SelectTrigger>
                        <SelectContent>{catalogos.EPS.map(e => <SelectItem key={e.id} value={String(e.id)}>{e.nombre}</SelectItem>)}</SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Número Afiliación EPS</Label>
                      <Input placeholder="Nro de carné o contrato" {...register('numero_afiliacion_salud')} />
                    </div>

                    <div className="space-y-2">
                      <Label className={cn(errors.entidad_pension && "text-destructive")}>Fondo Pensión *</Label>
                      <Select value={String(watch('entidad_pension'))} onValueChange={(v) => setValue('entidad_pension', Number(v))}>
                        <SelectTrigger className={cn(errors.entidad_pension && "border-destructive")}><SelectValue placeholder="Seleccione Fondo" /></SelectTrigger>
                        <SelectContent>{catalogos.PENSION.map(e => <SelectItem key={e.id} value={String(e.id)}>{e.nombre}</SelectItem>)}</SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Número Afiliación Pensión</Label>
                      <Input placeholder="Cta individual" {...register('numero_afiliacion_pension')} />
                    </div>

                    <div className="space-y-2">
                      <Label className={cn(errors.entidad_arl && "text-destructive")}>ARL *</Label>
                      <Select value={String(watch('entidad_arl'))} onValueChange={(v) => setValue('entidad_arl', Number(v))}>
                        <SelectTrigger className={cn(errors.entidad_arl && "border-destructive")}><SelectValue placeholder="Seleccione ARL" /></SelectTrigger>
                        <SelectContent>{catalogos.ARL.map(e => <SelectItem key={e.id} value={String(e.id)}>{e.nombre}</SelectItem>)}</SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Clase Riesgo ARL *</Label>
                      <Select value={watch('clase_riesgo_arl')} onValueChange={(v) => setValue('clase_riesgo_arl', v)}>
                        <SelectTrigger><SelectValue placeholder="Nivel de Riesgo" /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="I">Clase I (Administrativo)</SelectItem>
                          <SelectItem value="II">Clase II</SelectItem>
                          <SelectItem value="III">Clase III</SelectItem>
                          <SelectItem value="IV">Clase IV</SelectItem>
                          <SelectItem value="V">Clase V (Alto Riesgo)</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="space-y-2">
                      <Label className={cn(errors.entidad_cesantias && "text-destructive")}>Fondo Cesantías *</Label>
                      <Select value={String(watch('entidad_cesantias'))} onValueChange={(v) => setValue('entidad_cesantias', Number(v))}>
                        <SelectTrigger className={cn(errors.entidad_cesantias && "border-destructive")}><SelectValue placeholder="Seleccione Fondo" /></SelectTrigger>
                        <SelectContent>{catalogos.CESANTIAS.map(e => <SelectItem key={e.id} value={String(e.id)}>{e.nombre}</SelectItem>)}</SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Número Afiliación Cesantías</Label>
                      <Input placeholder="Cta individual" {...register('numero_afiliacion_cesantias')} />
                    </div>

                    <div className="space-y-2">
                      <Label className={cn(errors.caja_compensacion && "text-destructive")}>Caja Compensación *</Label>
                      <Select value={String(watch('caja_compensacion'))} onValueChange={(v) => setValue('caja_compensacion', Number(v))}>
                        <SelectTrigger className={cn(errors.caja_compensacion && "border-destructive")}><SelectValue placeholder="Seleccione Caja" /></SelectTrigger>
                        <SelectContent>{catalogos.CAJA.map(e => <SelectItem key={e.id} value={String(e.id)}>{e.nombre}</SelectItem>)}</SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Número Afiliación Caja</Label>
                      <Input placeholder="Nro identificación" {...register('numero_afiliacion_caja')} />
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* TABS CONTENT: DATOS LABORALES */}
            <TabsContent value="laborales">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Clock className="h-5 w-5 text-primary" />
                    Información Laboral
                  </CardTitle>
                  <CardDescription>Contrato, cargo y salario</CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="space-y-2">
                      <FechaHabilPicker
                        label="Fecha Ingreso *"
                        value={watch('fecha_vinculacion') || ''}
                        onChange={(val) => setValue('fecha_vinculacion', val)}
                        soloHabiles={true}
                        error={errors.fecha_vinculacion?.message}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Tipo Contrato *</Label>
                      <Select value={watch('tipo_contrato')} onValueChange={(v) => setValue('tipo_contrato', v)}>
                        <SelectTrigger><SelectValue placeholder="Seleccione tipo" /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="TERMINO_INDEFINIDO">Indefinido</SelectItem>
                          <SelectItem value="TERMINO_FIJO">Término Fijo</SelectItem>
                          <SelectItem value="PRESTACION_SERVICIOS">Servicios</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <FechaHabilPicker
                        label="Fecha Fin Contrato"
                        value={watch('fecha_fin_contrato') || ''}
                        onChange={(val) => setValue('fecha_fin_contrato', val)}
                        soloHabiles={false}
                      />
                    </div>

                    <div className="space-y-2 col-span-2">
                      <Label>Cargo *</Label>
                      <Input placeholder="Nombre del puesto" {...register('cargo')} />
                    </div>

                    {/* Sección Centro de Costos: EICE vs Pública */}
                    {isEICE ? (
                      <>
                        <div className="space-y-2 col-span-3">
                          <Label className="text-sm font-medium">Tipo de Asignación por Centro de Costos *</Label>
                          <div className="flex gap-3 mt-1">
                            {[
                              { value: 'DIRECTA', label: 'Directo a un servicio', desc: 'Empleado operativo — asignado 100% a un servicio' },
                              { value: 'PRORRATEADA', label: 'Prorrateo entre servicios', desc: 'Empleado administrativo — costos distribuidos entre servicios' },
                            ].map((opt) => (
                              <button
                                key={opt.value}
                                type="button"
                                onClick={() => setValue('tipo_asignacion_cc', opt.value)}
                                className={cn(
                                  'flex-1 p-3 rounded-lg border-2 text-left transition-all cursor-pointer',
                                  watch('tipo_asignacion_cc') === opt.value
                                    ? 'border-primary bg-primary/5 shadow-sm'
                                    : 'border-muted hover:border-primary/40'
                                )}
                              >
                                <p className="font-medium text-sm">{opt.label}</p>
                                <p className="text-xs text-muted-foreground mt-0.5">{opt.desc}</p>
                              </button>
                            ))}
                          </div>
                        </div>

                        {watch('tipo_asignacion_cc') === 'DIRECTA' && (
                          <div className="space-y-2">
                            <Label>Servicio / Centro de Costos *</Label>
                            <Select
                              value={watch('centro_costos') ?? ''}
                              onValueChange={(v) => setValue('centro_costos', v)}
                            >
                              <SelectTrigger><SelectValue placeholder="Seleccione servicio" /></SelectTrigger>
                              <SelectContent>
                                <SelectItem value="ACU">Acueducto</SelectItem>
                                <SelectItem value="ALC">Alcantarillado</SelectItem>
                                <SelectItem value="ASE">Aseo</SelectItem>
                                <SelectItem value="ADM">Administrativo</SelectItem>
                              </SelectContent>
                            </Select>
                            <p className="text-xs text-muted-foreground">El costo de este empleado se cargará 100% a este servicio</p>
                          </div>
                        )}

                        {watch('tipo_asignacion_cc') === 'PRORRATEADA' && (
                          <div className="space-y-2 col-span-2">
                            <div className="p-3 rounded-lg bg-nomin-accent-copper/10 border border-nomin-accent-copper/30 text-sm text-nomin-accent-copper">
                              Los costos de este empleado se distribuirán entre los servicios según el
                              <strong> Prorrateo CC </strong> configurado para la empresa.
                              Configure los porcentajes desde el menú <strong>Prorrateo CC</strong>.
                            </div>
                          </div>
                        )}
                      </>
                    ) : (
                      <div className="space-y-2">
                        <CentroCostoSelector
                          label="Departamento / Centro Costos"
                          value={watch('centro_costos') ?? ''}
                          onChange={(cod) => setValue('centro_costos', cod ?? '')}
                          error={undefined}
                        />
                      </div>
                    )}

                    <div className="space-y-2">
                      <Label>Salario Base Mensual *</Label>
                      <div className="relative">
                        <DollarSign className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                        <Input type="number" className="pl-9" {...register('salario_basico')} />
                      </div>
                    </div>
                    <div className="space-y-2">
                      <Label>Tipo Salario *</Label>
                      <Select value={watch('tipo_salario')} onValueChange={(v) => setValue('tipo_salario', v)}>
                        <SelectTrigger><SelectValue placeholder="Seleccione tipo" /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="ORDINARIO">Ordinario</SelectItem>
                          <SelectItem value="INTEGRAL">Integral</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Estado *</Label>
                      <Select value={watch('estado')} onValueChange={(v) => setValue('estado', v)}>
                        <SelectTrigger><SelectValue placeholder="Seleccione estado" /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="ACTIVO">Activo</SelectItem>
                          <SelectItem value="INACTIVO">Inactivo</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* TABS CONTENT: MÉTODO DE PAGO */}
            <TabsContent value="pago">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <CreditCard className="h-5 w-5 text-primary" />
                    Método de Pago
                  </CardTitle>
                  <CardDescription>Información bancaria para dispersión de nómina</CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="space-y-2">
                      <Label>Método de Pago *</Label>
                      <Select value={watch('metodo_pago')} onValueChange={(v) => setValue('metodo_pago', v)}>
                        <SelectTrigger><SelectValue placeholder="Seleccione método" /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="TRANSFERENCIA">Transferencia Bancaria</SelectItem>
                          <SelectItem value="EFECTIVO">Efectivo</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Banco *</Label>
                      <Select value={String(watch('banco'))} onValueChange={(v) => setValue('banco', Number(v))} disabled={watch('metodo_pago') === 'EFECTIVO'}>
                        <SelectTrigger><SelectValue placeholder="Seleccione Banco" /></SelectTrigger>
                        <SelectContent>{catalogos.BANCO.map(b => <SelectItem key={b.id} value={String(b.id)}>{b.nombre}</SelectItem>)}</SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Tipo Cuenta *</Label>
                      <Select value={watch('tipo_cuenta_bancaria')} onValueChange={(v) => setValue('tipo_cuenta_bancaria', v)} disabled={watch('metodo_pago') === 'EFECTIVO'}>
                        <SelectTrigger><SelectValue placeholder="Seleccione tipo" /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="AHORROS">Ahorros</SelectItem>
                          <SelectItem value="CORRIENTE">Corriente</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2 col-span-2">
                      <Label>Número Cuenta *</Label>
                      <Input placeholder="Número de cuenta bancaria" {...register('numero_cuenta')} disabled={watch('metodo_pago') === 'EFECTIVO'} />
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </div>
        </Tabs>

        {/* Botones de Navegación / Acción */}
        <div className="flex justify-between items-center mt-8 pt-6 border-t font-medium">
          <Button variant="outline" type="button" onClick={onCancel} disabled={isSubmitting}>
            Cancelar
          </Button>
          <div className="flex gap-4">
            {activeTab !== "personales" && (
              <Button
                variant="outline"
                type="button"
                onClick={() => {
                  const tabs = ["personales", "afiliaciones", "laborales", "pago"];
                  setActiveTab(tabs[tabs.indexOf(activeTab) - 1]);
                }}
              >
                Anterior
              </Button>
            )}
            {activeTab !== "pago" ? (
              <Button
                type="button"
                onClick={() => {
                  const tabs = ["personales", "afiliaciones", "laborales", "pago"];
                  setActiveTab(tabs[tabs.indexOf(activeTab) + 1]);
                }}
              >
                Siguiente
              </Button>
            ) : (
              <Button
                type="submit"
                disabled={isSubmitting}
                className="bg-nomin-accent-copper hover:bg-nomin-accent-bronze h-10 px-8"
              >
                {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Save className="h-4 w-4 mr-2" />}
                Guardar Empleado
              </Button>
            )}
          </div>
        </div>
      </form>
    </div>
  );
};

export default EmpleadoForm;