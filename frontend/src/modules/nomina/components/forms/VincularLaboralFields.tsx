/**
 * VincularLaboralFields
 * Campos del paso 2 del modal VincularEmpleadoModal (datos laborales + SS).
 * Extraido de VincularEmpleadoModal.tsx para respetar el limite de 500 lineas.
 */
import React from 'react'
import { UseFormRegister, FieldErrors, UseFormSetValue, UseFormWatch } from 'react-hook-form'
import { CentroCostoSelector } from '@/components/selectors/CentroCostoSelector'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Info } from 'lucide-react'

interface BeneficiarioDisponible {
  id: number
  tipo_identificacion: string
  numero_identificacion: string
  nombre_completo: string
  cargo?: string
}

interface CatalogoItem {
  id: number
  codigo: string
  codigo_pila?: string | null
  nombre: string
  nombre_corto?: string | null
  es_fna?: boolean
  tipo?: string
  departamento?: string | null
}

interface CatalogosData {
  eps: CatalogoItem[]
  pension: CatalogoItem[]
  cesantias: CatalogoItem[]
  cajas: CatalogoItem[]
  arl: CatalogoItem[]
}

interface LaboralData {
  codigo: string
  cargo: string
  fecha_ingreso: string
  salario_base: string
  tipo_contrato: string
  tipo_salario: string
  clase_riesgo_arl: string
  area?: string
  centro_costo_codigo?: string
  eps_id?: string
  fondo_pension_id?: string
  fondo_cesantias_id?: string
  caja_compensacion_id?: string
  arl_id?: string
}

interface VincularLaboralFieldsProps {
  register: UseFormRegister<LaboralData>
  errors: FieldErrors<LaboralData>
  setValue: UseFormSetValue<LaboralData>
  watch: UseFormWatch<LaboralData>
  catalogos?: CatalogosData
  esEICE: boolean
  selected: BeneficiarioDisponible | null
}

export const VincularLaboralFields: React.FC<VincularLaboralFieldsProps> = ({
  register, errors, setValue, watch, catalogos, esEICE, selected
}) => {
  const tipoContrato = watch('tipo_contrato')
  const esPasante = tipoContrato === 'pasante'

  return (
            <ScrollArea className="h-72 pr-3">
              <div className="space-y-4">
                {/* Fila 1: código + cargo */}
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-1.5">
                      <Label htmlFor="codigo" className="text-xs">
                        Código empleado *
                      </Label>
                      <span className="text-[10px] text-nomin-accent-amber dark:text-amber-400 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/50 rounded px-1 py-0.5 leading-none">
                        sugerido · editable
                      </span>
                    </div>
                    <Input
                      id="codigo"
                      placeholder="Ej: EMP-001"
                      {...register('codigo')}
                      className={errors.codigo ? 'border-red-400' : ''}
                    />
                    <p className="text-[10px] text-nomina-text-muted dark:text-nomina-text-muted">
                      Sugerido desde el nº de identificación. Cámbialo si ya existe.
                    </p>
                    {errors.codigo && (
                      <p className="text-xs text-red-500">{errors.codigo.message}</p>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-1.5">
                      <Label htmlFor="cargo" className="text-xs">
                        Cargo *
                      </Label>
                      {selected?.cargo && (
                        <span className="text-[10px] text-green-600 dark:text-green-400 bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-800/50 rounded px-1 py-0.5 leading-none">
                          importado · editable
                        </span>
                      )}
                    </div>
                    <Input
                      id="cargo"
                      placeholder="Ej: Auxiliar Administrativo"
                      {...register('cargo')}
                      className={errors.cargo ? 'border-red-400' : ''}
                    />
                    {errors.cargo && (
                      <p className="text-xs text-red-500">{errors.cargo.message}</p>
                    )}
                  </div>
                </div>

                {/* Fila 2: fecha ingreso + salario */}
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="fecha_ingreso" className="text-xs">
                      Fecha de ingreso *
                    </Label>
                    <Input
                      id="fecha_ingreso"
                      type="date"
                      {...register('fecha_ingreso')}
                      className={errors.fecha_ingreso ? 'border-red-400' : ''}
                    />
                    {errors.fecha_ingreso && (
                      <p className="text-xs text-red-500">{errors.fecha_ingreso.message}</p>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="salario_base" className="text-xs">
                      Salario básico *
                    </Label>
                    <Input
                      id="salario_base"
                      placeholder="Ej: 1423500"
                      {...register('salario_base')}
                      className={errors.salario_base ? 'border-red-400' : ''}
                    />
                    {errors.salario_base && (
                      <p className="text-xs text-red-500">{errors.salario_base.message}</p>
                    )}
                  </div>
                </div>

                {/* Fila 3: tipo contrato + tipo salario */}
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label className="text-xs">Tipo de contrato *</Label>
                    <Select onValueChange={(v) => setValue('tipo_contrato', v)}>
                      <SelectTrigger className={errors.tipo_contrato ? 'border-red-400' : ''}>
                        <SelectValue placeholder="Seleccionar…" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="termino_indefinido">Término indefinido</SelectItem>
                        <SelectItem value="termino_fijo">Término fijo</SelectItem>
                        <SelectItem value="obra_labor">Obra o labor</SelectItem>
                        <SelectItem value="prestacion_servicios">Prestación de servicios</SelectItem>
                        <SelectItem value="nombramiento">Nombramiento oficial</SelectItem>
                        <SelectItem value="carrera_administrativa">Carrera administrativa</SelectItem>
                        <SelectItem value="libre_nombramiento">Libre nombramiento</SelectItem>
                        <SelectItem value="pasante">Pasante/Practicante</SelectItem>
                      </SelectContent>
                    </Select>
                    {errors.tipo_contrato && (
                      <p className="text-xs text-red-500">{errors.tipo_contrato.message}</p>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    <Label className="text-xs">Tipo de salario *</Label>
                    <Select onValueChange={(v) => setValue('tipo_salario', v)}>
                      <SelectTrigger className={errors.tipo_salario ? 'border-red-400' : ''}>
                        <SelectValue placeholder="Seleccionar…" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="ordinario">Ordinario</SelectItem>
                        <SelectItem value="integral">Integral</SelectItem>
                        <SelectItem value="variable">Variable</SelectItem>
                      </SelectContent>
                    </Select>
                    {errors.tipo_salario && (
                      <p className="text-xs text-red-500">{errors.tipo_salario.message}</p>
                    )}
                  </div>
                </div>

                {/* Clase riesgo ARL */}
                <div className="space-y-1.5">
                  <Label className="text-xs">Clase de riesgo ARL *</Label>
                  <Select onValueChange={(v) => setValue('clase_riesgo_arl', v)}>
                    <SelectTrigger className={errors.clase_riesgo_arl ? 'border-red-400' : ''}>
                      <SelectValue placeholder="Seleccionar clase de riesgo…" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="I">Clase I — 0.522%</SelectItem>
                      <SelectItem value="II">Clase II — 1.044%</SelectItem>
                      <SelectItem value="III">Clase III — 2.436%</SelectItem>
                      <SelectItem value="IV">Clase IV — 4.350%</SelectItem>
                      <SelectItem value="V">Clase V — 6.960%</SelectItem>
                    </SelectContent>
                  </Select>
                  {errors.clase_riesgo_arl && (
                    <p className="text-xs text-red-500">{errors.clase_riesgo_arl.message}</p>
                  )}
                </div>

                {/* Área + Centro de costo */}
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="area" className="text-xs">
                      Área
                    </Label>
                    <Input id="area" placeholder="Ej: Administrativa" {...register('area')} />
                  </div>
                  <div className="space-y-1.5">
                    {esEICE ? (
                      <CentroCostoSelector
                        label="Centro de costo"
                        value={watch('centro_costo_codigo') ?? ''}
                        onChange={(cod) => setValue('centro_costo_codigo', cod ?? '')}
                        error={errors.centro_costo_codigo?.message}
                      />
                    ) : (
                      <div>
                        <label className="text-xs block mb-1.5">Centro de costo</label>
                        <div className="h-9 px-3 flex items-center rounded-md border border-input bg-muted text-xs text-muted-foreground italic">
                          No aplica (solo EICE)
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* Seguridad social */}
                {catalogos && (
                  <div className="space-y-3">
                    {esPasante ? (
                      <>
                        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
                          Seguridad Social — Pasante
                        </p>
                        <Alert className="border-blue-200 bg-blue-50 dark:border-blue-800 dark:bg-blue-950/30">
                          <Info className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                          <AlertDescription className="text-xs text-blue-700 dark:text-blue-300">
                            Los pasantes/practicantes solo requieren ARL (Planilla PILA tipo K).
                            No aplican EPS, pensión, cesantías ni caja de compensación.
                          </AlertDescription>
                        </Alert>
                        {/* Solo ARL para pasantes */}
                        <div className="space-y-1.5">
                          <Label className="text-xs">ARL <span className="text-red-500">*</span></Label>
                          <Select onValueChange={(v) => setValue('arl_id', v)}>
                            <SelectTrigger>
                              <SelectValue placeholder="Seleccionar ARL…" />
                            </SelectTrigger>
                            <SelectContent>
                              {catalogos.arl.map((a) => (
                                <SelectItem key={a.id} value={String(a.id)}>
                                  <span className="flex items-center gap-2">
                                    <span>{a.nombre_corto ?? a.nombre}</span>
                                    {a.codigo_pila && (
                                      <Badge variant="outline" className="text-[10px] px-1 py-0 font-mono">
                                        {a.codigo_pila}
                                      </Badge>
                                    )}
                                  </span>
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                      </>
                    ) : (
                      <>
                    <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
                      Seguridad Social <span className="text-red-500">*</span>
                      <span className="ml-2 text-[10px] font-normal normal-case tracking-normal text-muted-foreground">(todos los campos son obligatorios)</span>
                    </p>
                    <div className="grid grid-cols-2 gap-3">
                      {/* EPS */}
                      <div className="space-y-1.5">
                        <Label className="text-xs">EPS <span className="text-red-500">*</span></Label>
                        <Select onValueChange={(v) => setValue('eps_id', v)}>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar EPS…" />
                          </SelectTrigger>
                          <SelectContent>
                            {catalogos.eps.map((e) => (
                              <SelectItem key={e.id} value={String(e.id)}>
                                <span className="flex items-center gap-2">
                                  <span>{e.nombre_corto ?? e.nombre}</span>
                                  {e.codigo_pila && (
                                    <Badge variant="outline" className="text-[10px] px-1 py-0 font-mono">
                                      {e.codigo_pila}
                                    </Badge>
                                  )}
                                </span>
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      {/* Fondo de pensiones */}
                      <div className="space-y-1.5">
                        <Label className="text-xs">Fondo de pensiones <span className="text-red-500">*</span></Label>
                        <Select onValueChange={(v) => setValue('fondo_pension_id', v)}>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar AFP…" />
                          </SelectTrigger>
                          <SelectContent>
                            {catalogos.pension.map((f) => (
                              <SelectItem key={f.id} value={String(f.id)}>
                                <span className="flex items-center gap-2">
                                  <span>{f.nombre_corto ?? f.nombre}</span>
                                  {f.codigo_pila && (
                                    <Badge variant="outline" className="text-[10px] px-1 py-0 font-mono">
                                      {f.codigo_pila}
                                    </Badge>
                                  )}
                                </span>
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      {/* Fondo de cesantías */}
                      <div className="space-y-1.5">
                        <Label className="text-xs">Fondo de cesantías <span className="text-red-500">*</span></Label>
                        <Select onValueChange={(v) => setValue('fondo_cesantias_id', v)}>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar fondo…" />
                          </SelectTrigger>
                          <SelectContent>
                            {catalogos.cesantias.map((f) => (
                              <SelectItem key={f.id} value={String(f.id)}>
                                <span className="flex items-center gap-2">
                                  <span>{f.nombre_corto ?? f.nombre}</span>
                                  {f.codigo_pila && (
                                    <Badge variant="outline" className="text-[10px] px-1 py-0 font-mono">
                                      {f.codigo_pila}
                                    </Badge>
                                  )}
                                  {f.es_fna && (
                                    <Badge className="text-[10px] px-1 py-0 bg-blue-100 text-nomina-text border-nomin-accent-copper/30">
                                      FNA
                                    </Badge>
                                  )}
                                </span>
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      {/* Caja de compensación */}
                      <div className="space-y-1.5">
                        <Label className="text-xs">Caja de compensación <span className="text-red-500">*</span></Label>
                        <Select onValueChange={(v) => setValue('caja_compensacion_id', v)}>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar CCF…" />
                          </SelectTrigger>
                          <SelectContent>
                            {catalogos.cajas.map((c) => (
                              <SelectItem key={c.id} value={String(c.id)}>
                                <span className="flex items-center gap-2">
                                  <span>{c.nombre_corto ?? c.nombre}</span>
                                  {c.codigo_pila && (
                                    <Badge variant="outline" className="text-[10px] px-1 py-0 font-mono">
                                      {c.codigo_pila}
                                    </Badge>
                                  )}
                                </span>
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      {/* ARL */}
                      <div className="space-y-1.5 col-span-2">
                        <Label className="text-xs">ARL <span className="text-red-500">*</span></Label>
                        <Select onValueChange={(v) => setValue('arl_id', v)}>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar ARL…" />
                          </SelectTrigger>
                          <SelectContent>
                            {catalogos.arl.map((a) => (
                              <SelectItem key={a.id} value={String(a.id)}>
                                <span className="flex items-center gap-2">
                                  <span>{a.nombre_corto ?? a.nombre}</span>
                                  {a.codigo_pila && (
                                    <Badge variant="outline" className="text-[10px] px-1 py-0 font-mono">
                                      {a.codigo_pila}
                                    </Badge>
                                  )}
                                </span>
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>
                    </div>
                      </>
                    )}
                  </div>
                )}
              </div>
            </ScrollArea>
  )
}
