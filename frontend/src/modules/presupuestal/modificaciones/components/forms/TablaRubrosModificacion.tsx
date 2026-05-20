/**
 * Tabla de Rubros para Modificaciones - Conexión Directa a BD
 * Diseño limpio con tres columnas: RUBRO | MONTO | SALDO
 */

import { useState, useEffect, useCallback } from 'react'
import type { Control, FieldArrayWithId, UseFieldArrayAppend, UseFieldArrayRemove } from 'react-hook-form'
import { useWatch } from 'react-hook-form'
import { Button } from '@/components/ui/button'
import { FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem } from '@/components/ui/command'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { Badge } from '@/components/ui/badge'
import { Plus, Trash2, Search, CheckIcon } from 'lucide-react'
import { cn } from '@/lib/theme'
import { formatCurrency } from '../../utils/formatters'
import type { FormularioModificacion, TipoModificacion } from '../../types/modificaciones.types'
import type { RubroPresupuestal } from '../../../shared/types/presupuestal.types'
import { rubrosService } from '../../../presupuesto/services/rubrosService'
import { logger } from '@/utils/logger'

type NombreCampoRubros = 'rubros_ingresos' | 'rubros_gastos' | 'rubros_contracredito' | 'rubros_credito' | 'rubros_aplazamiento'

interface TablaRubrosModificacionProps {
  control: Control<FormularioModificacion>
  tipoPresupuesto: 'INGRESO' | 'GASTO'
  campos: FieldArrayWithId<FormularioModificacion, NombreCampoRubros, 'id'>[]
  agregar: UseFieldArrayAppend<FormularioModificacion, NombreCampoRubros>
  eliminar: UseFieldArrayRemove
  vigencia: number
  tiposModificacion?: TipoModificacion[]
  nombreCampoOverride?: NombreCampoRubros // Permitir especificar el campo a usar
}

interface SaldoRubro {
  saldo_disponible: number
  presupuesto_actual: number
  ejecutado: number
  cargando: boolean
}

export default function TablaRubrosModificacion({
  control,
  tipoPresupuesto,
  campos,
  agregar,
  eliminar,
  vigencia,
  tiposModificacion,
  nombreCampoOverride
}: TablaRubrosModificacionProps) {
  const esIngreso = tipoPresupuesto === 'INGRESO'
  
  // Si se especifica nombreCampoOverride, usarlo. Si no, inferir del tipo
  const nombreCampo: NombreCampoRubros = nombreCampoOverride ?? (esIngreso ? 'rubros_ingresos' : 'rubros_gastos')
  
  // Determinar si es una reducción (resta) o adición (suma)
  // Para contracréditos, se comporta como reducción (resta)
  // Para créditos, se comporta como adición (suma)
  const esReduccion = tiposModificacion?.includes('REDUCCION' as TipoModificacion) || 
                       nombreCampo === 'rubros_contracredito' ||
                       false

  // Observar los valores actuales del formulario para este campo
  const valoresRubros = useWatch({
    control,
    name: nombreCampo,
    defaultValue: []
  }) || []

  // Estados
  const [rubrosDisponibles, setRubrosDisponibles] = useState<RubroPresupuestal[]>([])
  const [saldosRubros, setSaldosRubros] = useState<Record<string, SaldoRubro>>({})
  const [openPopovers, setOpenPopovers] = useState<Record<number, boolean>>({})
  const [cargandoRubros, setCargandoRubros] = useState(true)
  const [errorCarga, setErrorCarga] = useState<string | null>(null)

  // Cargar rubros tipo C desde la BD
  useEffect(() => {
    const cargarRubros = async () => {
      if (!vigencia) {
        logger.warn('[TablaRubrosModificacion] No se ha proporcionado vigencia')
        setErrorCarga('No se ha seleccionado una vigencia')
        setCargandoRubros(false)
        return
      }

      try {
        setCargandoRubros(true)
        setErrorCarga(null)
        
        // Obtener todos los rubros y filtrar tipo C en el frontend
        const todosLosRubros = await rubrosService.obtenerRubros(tipoPresupuesto, vigencia)
        
        // Filtrar solo rubros tipo C (cuentas finales)
        const rubrosTipoC = todosLosRubros.filter(rubro => rubro.tipo === 'C')
        
        setRubrosDisponibles(rubrosTipoC)
        
        if (rubrosTipoC.length === 0) {
          if (todosLosRubros.length === 0) {
            setErrorCarga(`No hay rubros de ${esIngreso ? 'ingresos' : 'gastos'} en la vigencia ${vigencia}`)
          } else {
            setErrorCarga(`No hay rubros tipo C (cuentas finales) de ${esIngreso ? 'ingresos' : 'gastos'}`)
          }
        }
      } catch (error) {
        logger.error('[TablaRubrosModificacion] Error cargando rubros:', error)
        const mensaje = error instanceof Error ? error.message : 'Error al cargar rubros'
        setErrorCarga(mensaje)
        setRubrosDisponibles([])
      } finally {
        setCargandoRubros(false)
      }
    }

    cargarRubros()
  }, [tipoPresupuesto, vigencia, esIngreso])

  // Cargar saldo de un rubro
  const cargarSaldoRubro = useCallback(async (rubroId: string | number) => {
    if (!vigencia || saldosRubros[rubroId]?.cargando) return

    setSaldosRubros(prev => ({
      ...prev,
      [rubroId]: { 
        saldo_disponible: 0, 
        presupuesto_actual: 0, 
        ejecutado: 0, 
        cargando: true 
      }
    }))

    try {
      // Convertir a número si es necesario para el servicio
      const idNumerico = typeof rubroId === 'string' ? parseInt(rubroId, 10) : rubroId
      const saldo = await rubrosService.obtenerSaldoRubro(idNumerico, vigencia)
      setSaldosRubros(prev => ({
        ...prev,
        [rubroId]: {
          saldo_disponible: saldo.saldo_disponible,
          presupuesto_actual: saldo.presupuesto_actual,
          ejecutado: saldo.ejecutado,
          cargando: false
        }
      }))
    } catch (error) {
      logger.error('Error cargando saldo:', error)
      setSaldosRubros(prev => ({
        ...prev,
        [rubroId]: { 
          saldo_disponible: 0, 
          presupuesto_actual: 0, 
          ejecutado: 0, 
          cargando: false 
        }
      }))
    }
  }, [vigencia, saldosRubros])

  const handleAgregarRubro = useCallback(() => {
    agregar({
      rubro_id: undefined,
      es_rubro_nuevo: false,
      datos_rubro_nuevo: undefined,
      valor_modificacion: 0,
      justificacion: 'Por definir' // Valor por defecto que cumple con los 10 caracteres mínimos
    })
  }, [agregar])

  const handleSeleccionarRubro = useCallback((index: number, rubroId: string | number) => {
    // Cerrar popover
    setOpenPopovers(prev => ({ ...prev, [index]: false }))
    // Cargar saldo
    cargarSaldoRubro(rubroId)
  }, [cargarSaldoRubro])

  return (
    <div className="space-y-4">
      {/* Debug info - Temporal */}
      {process.env.NODE_ENV === 'development' && (
        <div className="text-xs text-pres-text-muted bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded p-2 mb-2">
          <strong>Debug:</strong> Rubros disponibles: {rubrosDisponibles.length} | 
          Cargando: {cargandoRubros ? 'Sí' : 'No'} | 
          Error: {errorCarga || 'Ninguno'}
        </div>
      )}

      {/* Encabezado de la tabla */}
      <div className="grid grid-cols-12 gap-3 px-4 py-2.5 bg-pres-bg-inset rounded-t-lg border border-pres-border font-semibold text-sm text-pres-text-secondary">
        <div className="col-span-5">RUBRO</div>
        <div className="col-span-2 text-right">SALDO ACTUAL</div>
        <div className="col-span-2 text-center">MONTO</div>
        <div className="col-span-2 text-right">SALDO FINAL</div>
        <div className="col-span-1"></div>
      </div>

      {/* Filas de datos */}
      <div className="space-y-2">
        {campos.length === 0 ? (
          <div className="text-center py-8 text-sm text-pres-text-muted border border-dashed border-pres-border rounded-lg dark:bg-pres-bg-inset">
            No hay rubros agregados. Haz clic en "Agregar Rubro" para comenzar.
          </div>
        ) : (
          campos.map((campo, index) => {
            // Usar useWatch en lugar de control._formValues
            const datosCampo = valoresRubros[index] || ({} as Record<string, unknown>)
            const rubroIdActual = datosCampo?.rubro_id
            const rubroSeleccionado = rubrosDisponibles.find(r => r.id === rubroIdActual)
            
            // Usar datos del formulario como fallback si el rubro no está en rubrosDisponibles
            const codigoRubro = rubroSeleccionado?.codigo_completo || datosCampo?.codigo_completo
            const nombreRubro = rubroSeleccionado?.nombre_cuenta || datosCampo?.nombre_cuenta
            
            const saldoRubro = rubroIdActual ? saldosRubros[rubroIdActual] : null
            const montoModificacion = datosCampo?.valor_modificacion || 0
            
            // Calcular saldo final: Si es REDUCCION/CONTRACREDITO resta, si es ADICION/CREDITO suma
            // Usamos presupuesto_actual (presupuesto modificado) no saldo_disponible
            const saldoFinal = saldoRubro 
              ? esReduccion 
                ? saldoRubro.presupuesto_actual - montoModificacion 
                : saldoRubro.presupuesto_actual + montoModificacion
              : 0

            return (
              <div key={campo.id} className="grid grid-cols-12 gap-3 px-4 py-2.5 bg-pres-bg-card border border-pres-border rounded-lg hover:border-pres-border transition-colors items-center">
                {/* Columna RUBRO (5 columnas) */}
                <div className="col-span-5">
                  <FormField
                    control={control}
                    name={`${nombreCampo}.${index}.rubro_id`}
                    render={({ field }) => (
                      <FormItem className="flex-1">
                        <Popover 
                          open={openPopovers[index] || false}
                          onOpenChange={(open) => setOpenPopovers(prev => ({ ...prev, [index]: open }))}
                        >
                          <PopoverTrigger asChild>
                            <Button
                              variant="outline"
                              role="combobox"
                              aria-expanded={openPopovers[index] || false}
                              aria-controls={`rubro-modif-list-${index}`}
                              className={cn(
                                "w-full justify-between h-9 text-sm font-normal px-3",
                                !field.value && "text-muted-foreground"
                              )}
                            >
                              {field.value && (codigoRubro || nombreRubro) ? (
                                <span className="truncate text-left font-mono">
                                  {codigoRubro}
                                </span>
                              ) : (
                                <span className="text-pres-text-muted">Seleccionar rubro...</span>
                              )}
                              <Search className="ml-2 h-4 w-4 shrink-0 opacity-50" />
                            </Button>
                          </PopoverTrigger>
                          <PopoverContent id={`rubro-modif-list-${index}`} className="w-[500px] p-0 dark:bg-pres-bg-card dark:border-pres-border" align="start">
                            <Command className="dark:bg-pres-bg-card">
                              <CommandInput 
                                placeholder="Buscar por código o nombre..." 
                                className="h-9 text-xs"
                              />
                              <CommandEmpty className="text-xs py-6 text-center text-pres-text-muted">
                                {cargandoRubros ? (
                                  <div className="flex items-center justify-center gap-2">
                                    <div className="h-3 w-3 border-2 border-slate-300 border-t-slate-600 rounded-full animate-spin" />
                                    <span>Cargando rubros...</span>
                                  </div>
                                ) : errorCarga ? (
                                  <div className="text-orange-600">
                                    <p className="font-medium">{errorCarga}</p>
                                    <p className="text-xs mt-1">Vigencia: {vigencia || 'No definida'}</p>
                                  </div>
                                ) : (
                                  <div>
                                    <p>No se encontraron rubros tipo C de {esIngreso ? 'ingresos' : 'gastos'}</p>
                                    <p className="text-xs mt-1">Total rubros cargados: {rubrosDisponibles.length}</p>
                                  </div>
                                )}
                              </CommandEmpty>
                              <CommandGroup className="max-h-[300px] overflow-auto">
                                {rubrosDisponibles.map((rubro) => (
                                  <CommandItem
                                    key={rubro.id}
                                    value={`${rubro.codigo_completo} ${rubro.nombre_cuenta}`}
                                    onSelect={() => {
                                      field.onChange(rubro.id)
                                      handleSeleccionarRubro(index, rubro.id)
                                    }}
                                    className="text-xs"
                                  >
                                    <CheckIcon
                                      className={cn(
                                        "mr-2 h-3 w-3",
                                        field.value === rubro.id ? "opacity-100" : "opacity-0"
                                      )}
                                    />
                                    <div className="flex flex-col">
                                      <span className="font-mono font-semibold">{rubro.codigo_completo}</span>
                                      <span className="text-pres-text-secondary">{rubro.nombre_cuenta}</span>
                                    </div>
                                  </CommandItem>
                                ))}
                              </CommandGroup>
                            </Command>
                          </PopoverContent>
                        </Popover>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>

                {/* Columna SALDO ACTUAL (2 columnas) */}
                <div className="col-span-2 flex items-center justify-end">
                  {saldoRubro?.cargando ? (
                    <div className="flex items-center gap-1 text-sm text-pres-text-muted">
                      <div className="h-4 w-4 border-2 border-slate-300 border-t-slate-600 rounded-full animate-spin" />
                    </div>
                  ) : rubroIdActual && saldoRubro ? (
                    <span className="font-mono text-sm font-semibold text-pres-text-secondary whitespace-nowrap">
                      {formatCurrency(saldoRubro.presupuesto_actual)}
                    </span>
                  ) : (
                    <span className="text-sm text-pres-text-muted">-</span>
                  )}
                </div>

                {/* Columna MONTO (2 columnas) */}
                <div className="col-span-2">
                  <FormField
                    control={control}
                    name={`${nombreCampo}.${index}.valor_modificacion`}
                    render={({ field }) => (
                      <FormItem>
                        <FormControl>
                          <Input
                            {...field}
                            type="number"
                            step="0.01"
                            className="h-9 text-sm font-mono text-right px-2"
                            placeholder="0"
                            onChange={(e) => field.onChange(parseFloat(e.target.value) || 0)}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>

                {/* Columna SALDO FINAL (2 columnas) */}
                <div className="col-span-2 flex items-center justify-end">
                  {saldoRubro?.cargando ? (
                    <span className="text-sm text-pres-text-muted">-</span>
                  ) : rubroIdActual && saldoRubro ? (
                    <span className={cn(
                      "font-mono text-sm font-semibold whitespace-nowrap",
                      saldoFinal < 0 ? "text-red-600" : "text-green-600"
                    )}>
                      {formatCurrency(saldoFinal)}
                    </span>
                  ) : (
                    <span className="text-sm text-pres-text-muted">-</span>
                  )}
                </div>

                {/* Columna ACCIONES (1 columna) */}
                <div className="col-span-1 flex items-center justify-center">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => eliminar(index)}
                    className="h-7 w-7 p-0 text-red-600 hover:text-red-700 hover:bg-red-50"
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            )
          })
        )}
      </div>

      {/* Botón agregar */}
      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={handleAgregarRubro}
        className="w-full h-10 text-sm border-dashed border-pres-border hover:border-pres-border dark:bg-pres-bg-inset"
      >
        <Plus className="h-4 w-4 mr-2" />
        Agregar Rubro de {esIngreso ? 'Ingresos' : 'Gastos'}
      </Button>
    </div>
  )
}
