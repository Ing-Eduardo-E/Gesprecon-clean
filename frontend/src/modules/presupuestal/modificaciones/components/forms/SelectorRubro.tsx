/**
 * Componente para seleccionar rubro existente o crear uno nuevo
 * en modificaciones presupuestales post-aprobación
 */

import type { Control, FieldPath } from 'react-hook-form'
import { FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { InfoIcon } from 'lucide-react'
import type { RubroPresupuestal } from '../../../shared/types/presupuestal.types'
import type { FormularioModificacion } from '../../types/modificaciones.types'

interface SelectorRubroProps {
  control: Control<FormularioModificacion>
  nombreCampo: string
  index: number
  rubros: RubroPresupuestal[]
  tipoPresupuesto: 'INGRESO' | 'GASTO'
  onRubroSeleccionado?: (rubroId: number) => void
}

export default function SelectorRubro({
  control,
  nombreCampo,
  index,
  rubros,
  tipoPresupuesto,
  onRubroSeleccionado
}: SelectorRubroProps) {
  const basePath = nombreCampo as 'rubros_ingresos' | 'rubros_gastos'
  const fieldPath = (suffix: string) =>
    `${basePath}.${index}.${suffix}` as FieldPath<FormularioModificacion>

  return (
    <div className="space-y-3">
      {/* Selector de modo: Rubro existente o crear nuevo */}
      <FormField
        control={control}
        name={fieldPath('es_rubro_nuevo')}
        render={({ field }) => (
          <FormItem>
            <FormLabel className="text-xs font-medium dark:text-slate-300">Tipo de Rubro</FormLabel>
            <FormControl>
              <RadioGroup
                value={field.value ? 'nuevo' : 'existente'}
                onValueChange={(value) => field.onChange(value === 'nuevo')}
                className="flex gap-4"
              >
                <div className="flex items-center space-x-2">
                  <RadioGroupItem value="existente" id={`existente-${index}`} />
                  <label htmlFor={`existente-${index}`} className="text-sm cursor-pointer dark:text-slate-300">
                    Rubro Existente
                  </label>
                </div>
                <div className="flex items-center space-x-2">
                  <RadioGroupItem value="nuevo" id={`nuevo-${index}`} />
                  <label htmlFor={`nuevo-${index}`} className="text-sm cursor-pointer dark:text-slate-300">
                    Crear Rubro Nuevo
                  </label>
                </div>
              </RadioGroup>
            </FormControl>
            <FormMessage />
          </FormItem>
        )}
      />

      {/* Formulario condicional según selección */}
      <FormField
        control={control}
        name={fieldPath('es_rubro_nuevo')}
        render={({ field: modoField }) => (
          <>
            {!modoField.value ? (
              // Modo: Seleccionar rubro existente
              <FormField
                control={control}
                name={fieldPath('rubro_id')}
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-xs">Seleccionar Rubro</FormLabel>
                    <Select
                      value={field.value?.toString()}
                      onValueChange={(value) => {
                        const rubroId = parseInt(value)
                        field.onChange(rubroId)
                        // Llamar callback para cargar saldo
                        if (onRubroSeleccionado) {
                          onRubroSeleccionado(rubroId)
                        }
                      }}
                    >
                      <FormControl>
                        <SelectTrigger className="h-8 text-xs">
                          <SelectValue placeholder="Seleccionar rubro existente" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {rubros.map((rubro) => (
                          <SelectItem key={rubro.id} value={rubro.id.toString()}>
                            <div className="flex flex-col">
                              <span className="font-mono text-xs">{rubro.codigo_completo}</span>
                              <span className="text-xs text-gray-600 dark:text-gray-400 truncate max-w-[300px]">
                                {rubro.nombre_cuenta}
                              </span>
                            </div>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />
            ) : (
              // Modo: Crear rubro nuevo
              <div className="space-y-3 border-l-4 border-blue-500 dark:border-blue-400 pl-3 bg-blue-50/30 dark:bg-blue-900/20 py-2">
                <Alert className="border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/30">
                  <InfoIcon className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                  <AlertDescription className="text-xs text-blue-800 dark:text-blue-200">
                    <strong>Crear Rubro Nuevo:</strong> El rubro se creará con saldo inicial = 0
                    después de la aprobación del presupuesto. Solo se permite movimiento de INCREMENTO.
                  </AlertDescription>
                </Alert>

                <div className="grid grid-cols-2 gap-2">
                  <FormField
                    control={control}
                    name={fieldPath('datos_rubro_nuevo.codigo_rubro_nuevo')}
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-xs">Código Rubro *</FormLabel>
                        <FormControl>
                          <Input
                            {...field}
                            placeholder="Ej: 2.3.05.015"
                            className="h-8 text-xs font-mono"
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={control}
                    name={fieldPath('datos_rubro_nuevo.nivel_rubro_nuevo')}
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-xs">Nivel *</FormLabel>
                        <FormControl>
                          <Input
                            {...field}
                            type="number"
                            min={1}
                            max={10}
                            placeholder="1-10"
                            className="h-8 text-xs"
                            onChange={(e) => field.onChange(parseInt(e.target.value))}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>

                <FormField
                  control={control}
                  name={fieldPath('datos_rubro_nuevo.nombre_rubro_nuevo')}
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs">Nombre del Rubro *</FormLabel>
                      <FormControl>
                        <Input
                          {...field}
                          placeholder="Nombre descriptivo del rubro"
                          className="h-8 text-xs"
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={control}
                  name={fieldPath('datos_rubro_nuevo.tipo_cuenta_nuevo')}
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs">Tipo de Cuenta *</FormLabel>
                      <Select value={field.value} onValueChange={field.onChange}>
                        <FormControl>
                          <SelectTrigger className="h-8 text-xs">
                            <SelectValue placeholder="Seleccionar tipo" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          <SelectItem value="A">A - Auxiliar</SelectItem>
                          <SelectItem value="C">C - Cuenta Final</SelectItem>
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            )}
          </>
        )}
      />
    </div>
  )
}
