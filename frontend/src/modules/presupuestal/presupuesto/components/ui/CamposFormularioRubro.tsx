/**
 * Componente para renderizar los campos del formulario de rubros
 * Separado para mejorar la reutilización y mantenibilidad
 * 
 * Integración de catálogos contables y contraloría:
 * - Contabilidad 1/2: Conectados al endpoint /catalogos-contables/autocompletado/
 *   El backend filtra automáticamente por tipo_entidad del usuario (PUBLICA/EICE)
 *   y por tipo_presupuesto + campo para determinar la clase contable correcta:
 *     INGRESO → Cont1: Clase 13 (Ctas x Cobrar), Cont2: Clase 4 (Ingresos)
 *     GASTO   → Cont1: Clase 2 (Pasivos), Cont2: Clase 5/6 (Costos/Gastos)
 * - Contraloría: Conectado al endpoint /catalogos-contraloria/autocompletado/
 *   Común para ambos tipos de entidad, filtrado por tipo_presupuesto
 *   El código final se construye como: PREFIJO.CODIGO_RUBRO
 */

import { useMemo } from 'react'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import AutocompletadoInlineContable from './AutocompletadoInlineContable'
import type { 
  UseFormRegister, 
  UseFormWatch, 
  UseFormSetValue, 
  FieldErrors,
  Control
} from 'react-hook-form'
import { Controller } from 'react-hook-form'
import type { FormData } from '../../../hooks/useFormularioRubroInline'

interface OpcionAutocompletado {
  codigo: string
  nombre: string
  label: string
}

interface CamposFormularioRubroProps {
  register: UseFormRegister<FormData>
  watch: UseFormWatch<FormData>
  setValue: UseFormSetValue<FormData>
  control: Control<FormData>
  errors: FieldErrors<FormData>
  guardando: boolean
  rubroParaEditar?: Partial<FormData>
  codigoPadre?: string
  empresaInfo: {
    tipo: string
    tipoEntidad: string
  }
  // Nueva prop para indicar si mostrar campos adicionales
  mostrarCamposAdicionales?: boolean
  tipoPresupuesto?: string
  presupuestoAprobado?: boolean
  // Props para autocompletado
  buscarSugerencias?: (campo: 'contabilidad_1' | 'contabilidad_2', busqueda: string) => void
  sugerenciasContabilidad1?: OpcionAutocompletado[]
  sugerenciasContabilidad2?: OpcionAutocompletado[]
  cargandoSugerencias?: boolean
  // Props para contraloría
  prefijosContraloria?: OpcionAutocompletado[]
  handlePrefijoContraloriaSeleccionado?: (prefijo: string) => void
}

export default function CamposFormularioRubro({
  register,
  watch,
  setValue,
  control,
  errors,
  guardando,
  rubroParaEditar,
  codigoPadre = '',
  empresaInfo,
  presupuestoAprobado = false,
  tipoPresupuesto,
  buscarSugerencias,
  sugerenciasContabilidad1 = [],
  sugerenciasContabilidad2 = [],
  cargandoSugerencias = false,
  prefijosContraloria = [],
  handlePrefijoContraloriaSeleccionado
}: CamposFormularioRubroProps) {
  const tipo = watch('tipo')
  const codigo = watch('codigo')

  // Determinar etiquetas y ayudas dinámicas según tipo de presupuesto y entidad
  const configContable = useMemo(() => {
    const esIngreso = tipoPresupuesto === 'INGRESO'
    const esEICE = empresaInfo.tipoEntidad === 'EICE'
    const tipoEntidadLabel = esEICE ? 'EICE' : 'Ent. Territorial'

    return {
      contabilidad1: {
        etiqueta: esIngreso ? 'Cl.13' : 'Cl.2',
        placeholder: esIngreso ? '13...' : '2...',
        ayuda: esIngreso
          ? `${tipoEntidadLabel} - Clase 13: Cuentas por Cobrar`
          : `${tipoEntidadLabel} - Clase 2: Pasivos`,
      },
      contabilidad2: {
        etiqueta: esIngreso ? 'Cl.4' : 'Cl.5/6',
        placeholder: esIngreso ? '4...' : '5...',
        ayuda: esIngreso
          ? `${tipoEntidadLabel} - Clase 4: Ingresos`
          : `${tipoEntidadLabel} - Clase 5/6: Costos y Gastos`,
      },
      contraloria: {
        etiqueta: 'Ctrl',
        placeholder: esIngreso ? '1011...' : 'A1...',
        ayuda: esIngreso
          ? 'Prefijo Contraloría (Ingresos) + Código Rubro'
          : 'Prefijo Contraloría (Gastos) + Código Rubro',
      },
    }
  }, [tipoPresupuesto, empresaInfo.tipoEntidad])

  return (
    <>
      {/* Código */}
      <div className="col-span-2">
        <Input
          {...register('codigo')}
          placeholder={codigoPadre ? `${codigoPadre}.01` : "1.1.02.07.002"}
          className="h-6 text-[10px] font-mono py-0.5"
          disabled={guardando || !!rubroParaEditar}
        />
        {errors.codigo && <span className="text-red-500 text-[9px] block">{errors.codigo.message}</span>}
      </div>

      {/* Nivel */}
      <div className="col-span-1">
        <Input
          type="number"
          min="1"
          max="10"
          {...register('nivel', { valueAsNumber: true })}
          className="h-6 text-[10px] text-center py-0.5"
          disabled={guardando}
        />
      </div>

      {/* Tipo */}
      <div className="col-span-1">
        <Select 
          value={tipo} 
          onValueChange={(value: 'A' | 'C') => setValue('tipo', value)}
          disabled={guardando}
        >
          <SelectTrigger className="h-6 text-[10px] py-0.5">
            <SelectValue />
          </SelectTrigger>
          <SelectContent className="bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 shadow-lg">
            <SelectItem value="A" className="text-gray-900 dark:text-gray-100 hover:bg-gray-100 dark:hover:bg-gray-700 focus:bg-gray-100 dark:focus:bg-gray-700 cursor-pointer">A</SelectItem>
            <SelectItem value="C" className="text-gray-900 dark:text-gray-100 hover:bg-gray-100 dark:hover:bg-gray-700 focus:bg-gray-100 dark:focus:bg-gray-700 cursor-pointer">C</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Nombre */}
      <div className="col-span-3">
        <Input
          {...register('nombre')}
          placeholder="Nombre del rubro"
          className="h-6 text-[10px] py-0.5"
          disabled={guardando}
        />
        {errors.nombre && <span className="text-red-500 text-[9px] block">{errors.nombre.message}</span>}
      </div>

      {/* Valor */}
      <div className="col-span-1">
        <div className="relative">
          <span className="absolute left-1 top-1/2 transform -translate-y-1/2 text-gray-500 dark:text-gray-400 text-[9px]">$</span>
          <Input
            type="number"
            min="0"
            step="0.01"
            {...register('valor', { valueAsNumber: true })}
            placeholder="0"
            className={`h-6 text-[10px] pl-4 text-right py-0.5 ${
              tipo === 'A' 
                ? 'bg-gray-100 dark:bg-gray-800 text-gray-400 dark:text-gray-500 cursor-not-allowed' 
                : 'bg-yellow-50 dark:bg-yellow-900/30 border-yellow-300 dark:border-yellow-600'
            }`}
            disabled={guardando || tipo === 'A'}
          />
        </div>
        {errors.valor && <span className="text-red-500 text-[9px] block">{errors.valor.message}</span>}
      </div>

      {/* Campos contables - Solo para cuentas tipo C */}
      {tipo === 'C' && (
        <>
          {/* Contabilidad 1 - Conectado al catálogo contable CGN */}
          {/* INGRESO → Clase 13 (Ctas x Cobrar) | GASTO → Clase 2 (Pasivos) */}
          {/* Filtrado por tipo_entidad del usuario (PUBLICA/EICE) en el backend */}
          <Controller
            name="contabilidad_1"
            control={control}
            render={({ field }) => (
              <AutocompletadoInlineContable
                value={field.value || ''}
                onChange={field.onChange}
                onBuscar={(busqueda) => buscarSugerencias?.('contabilidad_1', busqueda)}
                sugerencias={sugerenciasContabilidad1}
                cargando={cargandoSugerencias}
                modo="busqueda"
                etiqueta={configContable.contabilidad1.etiqueta}
                placeholder={configContable.contabilidad1.placeholder}
                ayuda={configContable.contabilidad1.ayuda}
                disabled={guardando}
                error={errors.contabilidad_1?.message}
                anchoDropdown={360}
              />
            )}
          />

          {/* Contabilidad 2 - Conectado al catálogo contable CGN */}
          {/* INGRESO → Clase 4 (Ingresos) | GASTO → Clase 5/6 (Costos/Gastos) */}
          {/* Filtrado por tipo_entidad del usuario (PUBLICA/EICE) en el backend */}
          <Controller
            name="contabilidad_2"
            control={control}
            render={({ field }) => (
              <AutocompletadoInlineContable
                value={field.value || ''}
                onChange={field.onChange}
                onBuscar={(busqueda) => buscarSugerencias?.('contabilidad_2', busqueda)}
                sugerencias={sugerenciasContabilidad2}
                cargando={cargandoSugerencias}
                modo="busqueda"
                etiqueta={configContable.contabilidad2.etiqueta}
                placeholder={configContable.contabilidad2.placeholder}
                ayuda={configContable.contabilidad2.ayuda}
                disabled={guardando}
                error={errors.contabilidad_2?.message}
                anchoDropdown={360}
              />
            )}
          />

          {/* Contraloría - Conectado al catálogo de prefijos de contraloría */}
          {/* Código final = PREFIJO + "." + CODIGO_RUBRO */}
          {/* Catálogo común para Entidades Públicas y EICE */}
          <Controller
            name="contraloria"
            control={control}
            render={({ field }) => (
              <AutocompletadoInlineContable
                value={field.value || ''}
                onChange={field.onChange}
                sugerencias={prefijosContraloria}
                modo="seleccion"
                etiqueta={configContable.contraloria.etiqueta}
                placeholder={configContable.contraloria.placeholder}
                ayuda={configContable.contraloria.ayuda}
                disabled={guardando}
                error={errors.contraloria?.message}
                anchoDropdown={320}
                onSeleccionar={(prefijo) => {
                  // Construir código completo: PREFIJO.CODIGO_RUBRO
                  if (handlePrefijoContraloriaSeleccionado) {
                    handlePrefijoContraloriaSeleccionado(prefijo)
                  } else {
                    // Fallback: construir manualmente si no hay handler
                    const codigoRubro = codigo || ''
                    const codigoCompleto = codigoRubro
                      ? `${prefijo}.${codigoRubro.trim()}`
                      : prefijo
                    field.onChange(codigoCompleto)
                  }
                }}
              />
            )}
          />
        </>
      )}
    </>
  )
}