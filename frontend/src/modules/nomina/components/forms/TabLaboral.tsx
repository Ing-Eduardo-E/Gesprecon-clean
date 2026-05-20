import React from 'react'
import { UseFormRegister, FieldErrors, UseFormWatch, UseFormSetValue } from 'react-hook-form'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Checkbox } from '@/components/ui/checkbox'
import { AlertCircle } from 'lucide-react'
import { cn } from '@/lib/theme'
import { n, inputCls, dateCls, ccBtnCls } from '../../styles/nomina-classes'
import { FormData } from './EmpleadoFormSchema'

interface TabLaboralProps {
  register: UseFormRegister<FormData>
  errors: FieldErrors<FormData>
  watch: UseFormWatch<FormData>
  setValue: UseFormSetValue<FormData>
  isEICE: boolean
  params?: { smlmv: string | number; auxilio_transporte: string | number; subsidio_alimentacion: string | number; anio: number } | null
}

export const TabLaboral: React.FC<TabLaboralProps> = ({
  register, errors, watch, setValue, isEICE, params
}) => {
  const salarioActual = watch('salario_basico')
  const tipoSalario = watch('tipo_salario')
  return (<>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Código */}
                  <div className="space-y-1.5">
                    <Label htmlFor="codigo" className={n.label}>Código de Empleado *</Label>
                    <Input
                      {...register('codigo')}
                      placeholder="Ej: EMP001"
                      className={inputCls(!!errors.codigo)}
                    />
                    {errors.codigo && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.codigo.message}</p>
                    )}
                  </div>

                  {/* Fecha Ingreso */}
                  <div className="space-y-1.5">
                    <Label htmlFor="fecha_ingreso" className={n.label}>Fecha de Ingreso *</Label>
                    <Input
                      type="date"
                      {...register('fecha_ingreso')}
                      className={cn(dateCls(), !!errors.fecha_ingreso && 'border-red-400 dark:border-red-600')}
                    />
                    {errors.fecha_ingreso && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.fecha_ingreso.message}</p>
                    )}
                  </div>

                  {/* Cargo */}
                  <div className="space-y-1.5">
                    <Label htmlFor="cargo" className={n.label}>Cargo *</Label>
                    <Input
                      {...register('cargo')}
                      placeholder="Ej: Asistente Administrativo"
                      className={inputCls(!!errors.cargo)}
                    />
                    {errors.cargo && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.cargo.message}</p>
                    )}
                  </div>

                  {/* Área */}
                  <div className="space-y-1.5">
                    <Label htmlFor="area" className={n.label}>Área *</Label>
                    <Input
                      {...register('area')}
                      placeholder="Ej: Administración"
                      className={inputCls(!!errors.area)}
                    />
                    {errors.area && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.area.message}</p>
                    )}
                  </div>

                  {/* Centro de Costos — PUBLICA: selector automático único */}
                  {!isEICE && (
                    <div className="space-y-1.5">
                      <Label htmlFor="centro_costo" className={n.label}>Centro de Costos</Label>
                      <Select
                        value="ADM"
                        disabled
                      >
                        <SelectTrigger className={n.select}>
                          <SelectValue placeholder="Administrativo" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="ADM">Administrativo</SelectItem>
                        </SelectContent>
                      </Select>
                      <p className={n.ccBtnHint}>
                        Asignado automáticamente para entidades públicas.
                      </p>
                    </div>
                  )}

                  {/* Centro de Costos — EICE: DIRECTA / PRORRATEADA */}
                  {isEICE && (
                    <div className={cn('space-y-3 md:col-span-2', n.cardSection)}>
                      <h3 className={n.sectionTitle}>
                        Asignación Centro de Costos (EICE)
                      </h3>
                      <div className="grid grid-cols-2 gap-3">
                        {/* DIRECTA */}
                        <button
                          type="button"
                          onClick={() => setValue('tipo_asignacion_cc', 'DIRECTA')}
                          className={ccBtnCls(watch('tipo_asignacion_cc') === 'DIRECTA')}
                        >
                          <p className={n.ccBtnText}>Asignación Directa</p>
                          <p className={n.ccBtnHint}>
                            El empleado pertenece a un CC específico
                          </p>
                        </button>
                        {/* PRORRATEADA */}
                        <button
                          type="button"
                          onClick={() => {
                            setValue('tipo_asignacion_cc', 'PRORRATEADA')
                            setValue('centro_costo', null)
                          }}
                          className={ccBtnCls(watch('tipo_asignacion_cc') === 'PRORRATEADA')}
                        >
                          <p className={n.ccBtnText}>Prorrateo</p>
                          <p className={n.ccBtnHint}>
                            El costo se distribuye entre varios CC
                          </p>
                        </button>
                      </div>
                      {/* Selector CC sólo visible si DIRECTA */}
                      {watch('tipo_asignacion_cc') === 'DIRECTA' && (
                        <div className="space-y-1.5 pt-1">
                          <Label className={n.label}>Centro de Costos Asignado</Label>
                          <Select
                            value={watch('centro_costo') || ''}
                            onValueChange={(value) => setValue('centro_costo', value || null)}
                          >
                            <SelectTrigger className={n.select}>
                              <SelectValue placeholder="Seleccionar CC..." />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="ACU">Acueducto</SelectItem>
                              <SelectItem value="ALC">Alcantarillado</SelectItem>
                              <SelectItem value="ASE">Aseo</SelectItem>
                              <SelectItem value="ADM">Administrativo</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Salario Básico */}
                  <div className="space-y-1.5">
                    <Label htmlFor="salario_basico" className={cn(n.label, 'flex flex-wrap items-center gap-1.5')}>
                      Salario Básico *
                      <span className="font-normal normal-case text-pres-text-muted text-[11px]">
                        (SMLMV: ${new Intl.NumberFormat('es-CO').format(Number(params?.smlmv ?? 1_750_900))})
                      </span>
                      {Number(salarioActual) > 0 && Number(salarioActual) <= Number(params?.smlmv ?? 1_750_900) * 2 && tipoSalario === 'ORDINARIO' && (
                        <span className={n.badgeSuccess}>≤ 2 SMLMV — aplican auxilios</span>
                      )}
                      {Number(salarioActual) > Number(params?.smlmv ?? 1_750_900) * 2 && tipoSalario === 'ORDINARIO' && (
                        <span className={n.badgeNeutral}>sin derecho a auxilios</span>
                      )}
                    </Label>
                    <Input
                      {...register('salario_basico')}
                      placeholder="1750900"
                      type="number"
                      className={inputCls(!!errors.salario_basico)}
                    />
                    {errors.salario_basico && (
                      <p className={n.fieldError}><AlertCircle className="w-3 h-3" />{errors.salario_basico.message}</p>
                    )}
                  </div>

                  {/* Tipo Salario */}
                  <div className="space-y-1.5">
                    <Label htmlFor="tipo_salario" className={n.label}>Tipo de Salario *</Label>
                    <Select
                      value={watch('tipo_salario')}
                      onValueChange={(value) => setValue('tipo_salario', value as FormData['tipo_salario'])}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="ORDINARIO">Ordinario</SelectItem>
                        <SelectItem value="INTEGRAL">Integral (≥ $18,505,500)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Tipo Contrato */}
                  <div className="space-y-1.5">
                    <Label htmlFor="tipo_contrato" className={n.label}>Tipo de Contrato *</Label>
                    <Select
                      value={watch('tipo_contrato')}
                      onValueChange={(value) => setValue('tipo_contrato', value as FormData['tipo_contrato'])}
                    >
                      <SelectTrigger className={n.select}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="INDEFINIDO">Indefinido</SelectItem>
                        <SelectItem value="FIJO">Término Fijo</SelectItem>
                        <SelectItem value="OBRA_LABOR">Obra o Labor</SelectItem>
                        <SelectItem value="PRESTACION_SERVICIOS">Prestación de Servicios</SelectItem>
                        <SelectItem value="PASANTE">Pasante/Practicante</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                {/* Beneficios Laborales */}
                <div className={cn(n.cardSection, 'space-y-3')}>
                  <div>
                    <h3 className={n.sectionTitle}>Beneficios y Auxilios Laborales</h3>
                    <p className={cn(n.hint, 'mt-1')}>
                      Configure los beneficios que aplican a este empleado según su modalidad de trabajo y condiciones.
                    </p>
                  </div>

                  <div className="flex items-start space-x-3">
                    <Checkbox
                      id="subsidio_transporte"
                      checked={watch('subsidio_transporte')}
                      onCheckedChange={(checked) => {
                        setValue('subsidio_transporte', !!checked)
                        if (checked) setValue('auxilio_conectividad', false)
                      }}
                    />
                    <div className="space-y-0.5">
                      <Label htmlFor="subsidio_transporte" className={n.checkLabel}>
                        Auxilio de Transporte
                      </Label>
                      <p className={n.checkHint}>
                        Aplica si el salario es ≤ 2 SMLMV y el empleado se desplaza al lugar de trabajo.
                        No aplica si la empresa provee transporte o el empleado vive en el sitio.
                      </p>
                    </div>
                  </div>

                  <div className="flex items-start space-x-3">
                    <Checkbox
                      id="auxilio_conectividad"
                      checked={watch('auxilio_conectividad')}
                      onCheckedChange={(checked) => {
                        setValue('auxilio_conectividad', !!checked)
                        if (checked) setValue('subsidio_transporte', false)
                      }}
                    />
                    <div className="space-y-0.5">
                      <Label htmlFor="auxilio_conectividad" className={n.checkLabel}>
                        Auxilio de Conectividad Digital (Teletrabajo / Trabajo en Casa)
                      </Label>
                      <p className={n.checkHint}>
                        Reemplaza el auxilio de transporte para empleados en modalidad teletrabajo
                        o trabajo en casa (Decreto 2231/2022). Valor igual al auxilio de transporte.
                      </p>
                    </div>
                  </div>

                  <div className="flex items-start space-x-3">
                    <Checkbox
                      id="subsidio_alimentacion"
                      checked={watch('subsidio_alimentacion')}
                      onCheckedChange={(checked) => setValue('subsidio_alimentacion', !!checked)}
                    />
                    <div className="space-y-0.5">
                      <Label htmlFor="subsidio_alimentacion" className={n.checkLabel}>
                        Subsidio de Alimentación
                      </Label>
                      <p className={n.checkHint}>
                        Beneficio opcional definido internamente por la entidad. El valor se configura
                        en Parámetros Anuales. No es salario ni base de IBC.
                      </p>
                    </div>
                  </div>

                  {watch('subsidio_transporte') && watch('auxilio_conectividad') && (
                    <p className={n.hintWarning}>
                      ⚠️ No puede tener auxilio de transporte y conectividad al mismo tiempo.
                      Solo uno aplica: transporte (presencial) o conectividad (teletrabajo).
                    </p>
                  )}
                </div>

                <Alert className={n.alertInfo}>
                  <AlertCircle className={cn('h-4 w-4', n.alertInfoIcon)} />
                  <AlertDescription className="space-y-0.5">
                    {params ? (
                      <>
                        <span className="block">
                          SMLMV {params.anio}: ${new Intl.NumberFormat('es-CO').format(Number(params.smlmv))} — Tope 2 SMLMV: ${new Intl.NumberFormat('es-CO').format(Number(params.smlmv) * 2)}
                        </span>
                        <span className="block">
                          Auxilio transporte / conectividad: ${new Intl.NumberFormat('es-CO').format(Number(params.auxilio_transporte))}
                          {Number(params.subsidio_alimentacion) > 0 && (
                            <> — Subsidio alimentación: ${new Intl.NumberFormat('es-CO').format(Number(params.subsidio_alimentacion))}</>
                          )}
                        </span>
                      </>
                    ) : (
                      <span>SMLMV 2026: $1,750,900 — Auxilio transporte / conectividad: $249,095</span>
                    )}
                  </AlertDescription>
                </Alert>
  </>)
}
