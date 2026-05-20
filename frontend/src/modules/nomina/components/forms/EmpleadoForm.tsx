/**
 * Formulario embebido para crear/editar Empleado
 * - Refactorizado: schema en EmpleadoFormSchema.ts
 *   tabs en TabLaboral.tsx + EmpleadoFormTabs.tsx
 */
import React, { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { useQuery } from '@tanstack/react-query'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { X, Save, User, Briefcase, CreditCard, Shield, AlertCircle, Loader2 } from 'lucide-react'
import { cn } from '@/lib/theme'
import { useEmpleadoMutation, useEmpleado } from '../../hooks'
import { useCatalogos } from '../../hooks/useCatalogos'
import { parametrosAnualesService } from '../../services/catalogosService'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { n } from '../../styles/nomina-classes'
import { empleadoSchema, FormData, TIPO_CONTRATO_MAP, TIPO_CONTRATO_FRONT, EMPLEADO_FORM_DEFAULTS } from './EmpleadoFormSchema'
import { TabPersonal, TabBancaria, TabSeguridad } from './EmpleadoFormTabs'
import { TabLaboral } from './TabLaboral'
import { logger } from '@/utils/logger'

/**
 * Shape flexible del empleado tal como llega del API.
 * Cubre tanto la respuesta de lista (EmpleadoListItem) como la de detalle,
 * incluyendo campos legacy y nested.
 */
interface EmpleadoApiShape {
  id: number
  tipo_identificacion?: string
  tipo_documento?: string
  numero_identificacion?: string
  numero_documento?: string
  primer_nombre?: string
  segundo_nombre?: string
  primer_apellido?: string
  segundo_apellido?: string
  nombre_completo?: string
  fecha_nacimiento?: string
  genero?: string
  estado_civil?: string
  email?: string
  telefono?: string
  direccion?: string
  ciudad?: string
  codigo?: string
  fecha_ingreso?: string
  cargo?: string
  area?: string
  centro_costo?: string | null
  tipo_asignacion_cc?: string | null
  salario_base?: number | string
  salario_basico?: number
  tipo_salario?: string
  tipo_contrato?: string
  subsidio_transporte?: boolean
  subsidio_alimentacion?: boolean
  auxilio_conectividad?: boolean
  banco_id?: number
  banco?: number
  tipo_cuenta?: string
  numero_cuenta?: string
  eps_id?: number
  eps?: number
  fondo_pension_id?: number
  fondo_pension?: number
  fondo_cesantias_id?: number
  fondo_cesantias?: number
  caja_compensacion_id?: number
  caja_compensacion?: number
  arl_id?: number
  arl?: number
  clase_riesgo_arl?: string
  clase_riesgo?: string
  nivel_riesgo_arl?: string
  // Nested objects from detail API
  beneficiario?: {
    primer_nombre?: string
    segundo_nombre?: string
    primer_apellido?: string
    segundo_apellido?: string
    fecha_nacimiento?: string
    genero?: string
    email?: string
    telefono?: string
    direccion?: string
    ciudad?: string
  }
  datos_personales?: {
    estado_civil?: string
  }
  informacion_contractual?: {
    tipo_contrato?: string
    area?: string
  }
  informacion_bancaria?: {
    banco_id?: number
    tipo_cuenta?: string
    numero_cuenta?: string
  }
  seguridad_social?: {
    eps_id?: number
    fondo_pension_id?: number
    fondo_cesantias_id?: number
    caja_compensacion_id?: number
    arl_id?: number
  }
}

interface EmpleadoFormProps {
  empleadoId?: number
  onBack: () => void
  onSuccess?: () => void
}

export const EmpleadoForm: React.FC<EmpleadoFormProps> = ({ empleadoId, onBack, onSuccess }) => {
  const [activeTab, setActiveTab] = useState('personal')
  const { crear, actualizar, loading, error: mutationError } = useEmpleadoMutation()
  const { data: catalogos, isLoading: loadingCatalogos } = useCatalogos()
  const { user } = useAuth()
  const isEICE = user?.empresa?.tipo === 'EICE'
  const { empleado, loading: loadingEmpleado } = useEmpleado(empleadoId ?? null)

  const { register, handleSubmit, formState: { errors, dirtyFields }, setValue, watch, reset } = useForm<FormData>({
    // zodResolver returns a compatible Resolver but TS infers a wider type due to Zod v4
    resolver: zodResolver(empleadoSchema) as ReturnType<typeof zodResolver<FormData>>,
    defaultValues: EMPLEADO_FORM_DEFAULTS,
  })

  const { data: params } = useQuery({
    queryKey: ['nomina', 'parametros-vigentes'],
    queryFn: () => parametrosAnualesService.obtenerVigentes(),
    staleTime: 5 * 60 * 1000,
    retry: false,
  })

  useEffect(() => {
    if (!isEICE) setValue('centro_costo', 'ADM')
  }, [isEICE, setValue])

  const salarioActual = watch('salario_basico')
  const tipoSalario = watch('tipo_salario')

  useEffect(() => {
    if (!dirtyFields.salario_basico) return
    const smlmv = Number(params?.smlmv ?? 1_750_900)
    const tope = smlmv * 2
    const salario = Number(salarioActual) || 0
    if (tipoSalario === 'INTEGRAL') {
      setValue('subsidio_transporte', false)
      setValue('subsidio_alimentacion', false)
      setValue('auxilio_conectividad', false)
      return
    }
    if (salario > 0 && salario <= tope) {
      if (!watch('auxilio_conectividad')) setValue('subsidio_transporte', true)
      if (Number(params?.subsidio_alimentacion ?? 0) > 0) setValue('subsidio_alimentacion', true)
    } else if (salario > tope) {
      setValue('subsidio_transporte', false)
      setValue('subsidio_alimentacion', false)
      setValue('auxilio_conectividad', false)
    }
  }, [salarioActual, tipoSalario, dirtyFields.salario_basico, params, setValue])

  useEffect(() => {
    if (!empleado) return
    // Cast to the flexible API shape that covers both list and detail responses
    const emp = empleado as unknown as EmpleadoApiShape
    const contratoValor = emp.tipo_contrato || emp.informacion_contractual?.tipo_contrato || 'INDEFINIDO'
    const salarioValor = (emp.tipo_salario || 'ordinario').toUpperCase()
    const tipoSalarioValido = (salarioValor === 'ORDINARIO' || salarioValor === 'INTEGRAL')
      ? salarioValor as 'ORDINARIO' | 'INTEGRAL'
      : 'ORDINARIO'
    reset({
      tipo_documento: (emp.tipo_identificacion || emp.tipo_documento || 'CC') as FormData['tipo_documento'],
      numero_documento: emp.numero_identificacion || emp.numero_documento || '',
      primer_nombre: emp.primer_nombre || emp.beneficiario?.primer_nombre || '',
      segundo_nombre: emp.segundo_nombre || emp.beneficiario?.segundo_nombre || '',
      primer_apellido: emp.primer_apellido || emp.beneficiario?.primer_apellido || '',
      segundo_apellido: emp.segundo_apellido || emp.beneficiario?.segundo_apellido || '',
      fecha_nacimiento: emp.beneficiario?.fecha_nacimiento || emp.fecha_nacimiento || '',
      genero: (emp.genero || emp.beneficiario?.genero || 'M') as FormData['genero'],
      estado_civil: (emp.estado_civil || emp.datos_personales?.estado_civil || 'S') as FormData['estado_civil'],
      email: emp.email || emp.beneficiario?.email || '',
      telefono: emp.telefono || emp.beneficiario?.telefono || '',
      direccion: emp.direccion || emp.beneficiario?.direccion || '',
      ciudad: emp.ciudad || emp.beneficiario?.ciudad || '',
      codigo: emp.codigo || '',
      fecha_ingreso: emp.fecha_ingreso || '',
      cargo: emp.cargo || '',
      area: emp.area || emp.informacion_contractual?.area || '',
      centro_costo: emp.centro_costo || null,
      tipo_asignacion_cc: (emp.tipo_asignacion_cc as FormData['tipo_asignacion_cc']) || null,
      salario_basico: parseFloat(String(emp.salario_base ?? '')) || emp.salario_basico || 0,
      tipo_salario: tipoSalarioValido,
      tipo_contrato: TIPO_CONTRATO_FRONT[contratoValor] ?? 'INDEFINIDO',
      subsidio_transporte: emp.subsidio_transporte ?? false,
      subsidio_alimentacion: emp.subsidio_alimentacion ?? false,
      auxilio_conectividad: emp.auxilio_conectividad ?? false,
      banco: emp.banco_id || emp.banco || emp.informacion_bancaria?.banco_id,
      tipo_cuenta: (emp.tipo_cuenta || emp.informacion_bancaria?.tipo_cuenta) as FormData['tipo_cuenta'],
      numero_cuenta: emp.numero_cuenta || emp.informacion_bancaria?.numero_cuenta || '',
      eps: emp.eps_id || emp.eps || emp.seguridad_social?.eps_id,
      fondo_pension: emp.fondo_pension_id || emp.fondo_pension || emp.seguridad_social?.fondo_pension_id,
      fondo_cesantias: emp.fondo_cesantias_id || emp.fondo_cesantias || emp.seguridad_social?.fondo_cesantias_id,
      caja_compensacion: emp.caja_compensacion_id || emp.caja_compensacion || emp.seguridad_social?.caja_compensacion_id,
      arl: emp.arl_id || emp.arl || emp.seguridad_social?.arl_id,
      clase_riesgo: (emp.clase_riesgo_arl || emp.clase_riesgo || emp.nivel_riesgo_arl || 'I') as FormData['clase_riesgo'],
    })
  }, [empleado, reset])

  const onSubmit = async (data: FormData) => {
    const payload: Record<string, unknown> = {
      tipo_identificacion: data.tipo_documento,
      numero_identificacion: data.numero_documento,
      primer_nombre: data.primer_nombre,
      segundo_nombre: data.segundo_nombre,
      primer_apellido: data.primer_apellido,
      segundo_apellido: data.segundo_apellido,
      fecha_nacimiento: data.fecha_nacimiento,
      genero: data.genero,
      email: data.email,
      telefono: data.telefono,
      direccion: data.direccion,
      ciudad: data.ciudad,
      codigo: data.codigo,
      cargo: data.cargo,
      area: data.area,
      fecha_ingreso: data.fecha_ingreso,
      salario_base: data.salario_basico,
      tipo_contrato: TIPO_CONTRATO_MAP[data.tipo_contrato] ?? data.tipo_contrato.toLowerCase(),
      tipo_salario: data.tipo_salario.toLowerCase(),
      subsidio_transporte: data.subsidio_transporte,
      subsidio_alimentacion: data.subsidio_alimentacion,
      auxilio_conectividad: data.auxilio_conectividad,
      clase_riesgo_arl: data.clase_riesgo,
      eps_id: data.eps,
      fondo_pension_id: data.fondo_pension,
      fondo_cesantias_id: data.fondo_cesantias,
      caja_compensacion_id: data.caja_compensacion,
      arl_id: data.arl,
      banco_id: data.banco,
      tipo_cuenta: data.tipo_cuenta,
      numero_cuenta: data.numero_cuenta,
      centro_costo: data.centro_costo || null,
      tipo_asignacion_cc: data.tipo_asignacion_cc || null,
    }
    try {
      let result;
      if (empleadoId && empleado) {
        result = await actualizar(empleado.id, payload as Record<string, unknown>)
      } else {
        result = await crear(payload as Record<string, unknown>)
      }
      if (result?.success) { onSuccess?.(); onBack() }
    } catch (err) {
      logger.error('Error al guardar empleado:', err)
    }
  }

  if (empleadoId && loadingEmpleado) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className={cn('h-8 w-8', n.spinner)} />
      </div>
    )
  }

  const tabProps = { register, errors, watch, setValue, catalogos: catalogos as Record<string, { id: number; nombre: string }[]> | null | undefined, loadingCatalogos }

  return (
    <div className={n.page}>
      <div className={n.formHeaderCard}>
        <div className={cn(n.formHeader, 'px-6 py-5')}>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-11 h-11 rounded-full flex items-center justify-center bg-white/20 text-white shrink-0">
                <User className="w-5 h-5" />
              </div>
              <div>
                <h1 className={n.headerTitle}>{empleadoId ? 'Editar Empleado' : 'Nuevo Empleado'}</h1>
                <p className={n.headerSub}>{empleadoId ? 'Actualizar información del empleado' : 'Registrar nuevo empleado en nómina'}</p>
              </div>
            </div>
            <Button type="button" variant="ghost" size="icon" onClick={onBack}
              className="text-white/70 hover:text-white hover:bg-white/15 transition-colors rounded-lg shrink-0">
              <X className="h-5 w-5" />
            </Button>
          </div>
        </div>

        <div className="bg-nomina-bg-card px-6 pt-6 pb-2 transition-colors border border-t-0 border-nomina-border rounded-b-xl">
          {mutationError && (
            <Alert variant="destructive" className="mb-4">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{mutationError}</AlertDescription>
            </Alert>
          )}
          <form onSubmit={handleSubmit(onSubmit)}>
            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <TabsList className={cn(n.tabsList, 'grid-cols-4')}>
                <TabsTrigger value="personal" className={n.tabsTrigger}><User className="h-4 w-4" />Personal</TabsTrigger>
                <TabsTrigger value="laboral" className={n.tabsTrigger}><Briefcase className="h-4 w-4" />Laboral</TabsTrigger>
                <TabsTrigger value="bancaria" className={n.tabsTrigger}><CreditCard className="h-4 w-4" />Bancaria</TabsTrigger>
                <TabsTrigger value="seguridad" className={n.tabsTrigger}><Shield className="h-4 w-4" />Seguridad Social</TabsTrigger>
              </TabsList>
              <TabsContent value="personal" className="space-y-4 mt-6">
                <TabPersonal {...tabProps} />
              </TabsContent>
              <TabsContent value="laboral" className="space-y-4 mt-6">
                <TabLaboral {...tabProps} isEICE={isEICE} params={params} />
              </TabsContent>
              <TabsContent value="bancaria" className="space-y-4 mt-6">
                <TabBancaria {...tabProps} />
              </TabsContent>
              <TabsContent value="seguridad" className="space-y-4 mt-6">
                <TabSeguridad {...tabProps} />
              </TabsContent>
            </Tabs>
            <div className={n.actionsBar}>
              <Button type="button" variant="outline" onClick={onBack} disabled={loading} className={n.btnOutline}>Cancelar</Button>
              <Button type="submit" disabled={loading} className={n.btnPrimary}>
                {loading ? (<><Loader2 className="mr-2 h-4 w-4 animate-spin" />Guardando...</>) : (<><Save className="mr-2 h-4 w-4" />{empleado ? 'Actualizar' : 'Crear'} Empleado</>)}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}
