/**
 * Formulario inline para crear/editar rubros dentro de la tabla
 * Versión refactorizada usando hooks y componentes separados
 */

import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import { useFormularioRubroInline } from '../../../hooks/useFormularioRubroInline'
import type { RubroParaEditar, FormData } from '../../../hooks/useFormularioRubroInline'
import { useBusquedaCatalogo } from '../../../hooks/useBusquedaCatalogo'
import { 
  CamposFormularioRubro, 
  IndicadoresCatalogo,
  AccionesFormularioRubro 
} from '../ui'

interface CatalogoEncontrado {
  encontrado: boolean
  catalogo?: {
    definicion?: string
    soporte_legal?: string
  }
}


interface Props {
  tipoPresupuesto: TipoPresupuesto
  codigoPadre?: string
  rubroParaEditar?: RubroParaEditar
  onGuardar: () => void
  onCancelar: () => void
  columnas: number // Número de columnas para el colspan
  estaAprobado?: (tipo: TipoPresupuesto, vigencia: number) => boolean
  estaModoPostAprobacion?: (tipo: TipoPresupuesto, vigencia: number) => boolean
}

export default function FormularioRubroInline({ 
  tipoPresupuesto, 
  codigoPadre = '', 
  rubroParaEditar,
  onGuardar, 
  onCancelar,
  columnas,
  estaAprobado,
  estaModoPostAprobacion
}: Props) {
  // Hook principal del formulario
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    control,
    errors,
    guardando,
    presupuestoAprobado,
    empresaInfo,
    codigo,
    handleGuardarRubro,
    buscarSugerencias,
    sugerenciasContabilidad1,
    sugerenciasContabilidad2,
    cargandoSugerencias,
    prefijosContraloria,
    handlePrefijoContraloriaSeleccionado
  } = useFormularioRubroInline({
    tipoPresupuesto,
    codigoPadre,
    rubroParaEditar,
    onGuardar,
    onCancelar,
    estaAprobado,
    estaModoPostAprobacion
  })

  // Hook para búsqueda en catálogos
  const {
    buscandoCatalogo,
    catalogoEncontrado: catalogoEncontradoRaw
  } = useBusquedaCatalogo({
    codigo,
    tipoPresupuesto,
    rubroParaEditar,
    setValue: (name: string, value: unknown) => {
      // Wrapper para adaptar el tipo de setValue
      setValue(name as keyof FormData, value as never)
    },
    empresaInfo
  })

  // Type assertion para catalogoEncontrado
  const catalogoEncontrado = catalogoEncontradoRaw as CatalogoEncontrado | null

  // Determinar si mostrar campos adicionales
  // Los mostramos cuando:
  // 1. Se está editando un rubro
  // 2. Se está creando y no se encontró en catálogo (o no se ha buscado aún)
  const mostrarCamposAdicionales = !!rubroParaEditar || (!catalogoEncontrado?.encontrado && codigo.length > 0)
  

  return (
    <tr className="bg-blue-50/60 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800">
      <td colSpan={columnas} className="p-0.5">
        <form onSubmit={handleSubmit((data) => {
          handleGuardarRubro(data, catalogoEncontrado || { encontrado: false })
        })} className="space-y-0">
          <div className="text-[10px] font-medium text-blue-800 dark:text-blue-200 mb-0.5 px-1">
            {rubroParaEditar ? 'Editando rubro' : 'Nuevo rubro'} 
            {codigoPadre && ` (sub-rubro de ${codigoPadre})`}
            {mostrarCamposAdicionales && watch('tipo') === 'C' && (
              <span className="ml-2 text-yellow-700 dark:text-yellow-400">• Campos contables habilitados</span>
            )}
            {presupuestoAprobado && (
              <span className="ml-2 px-1.5 py-0.5 bg-green-100 dark:bg-green-900/50 text-green-700 dark:text-green-300 rounded text-[10px]">
                🔒 Presupuesto aprobado - Tipo C puede ser $0
              </span>
            )}
            {catalogoEncontrado?.encontrado && (
              <span className="ml-2 text-green-800 dark:text-green-300">✓ Auto-llenado desde catálogo oficial</span>
            )}
          </div>
          
          <div className="grid grid-cols-12 gap-0.5 items-start text-xs px-1">
            {/* Campos del formulario */}
            <CamposFormularioRubro
              register={register}
              watch={watch}
              setValue={setValue}
              control={control}
              errors={errors}
              guardando={guardando}
              rubroParaEditar={rubroParaEditar ? (rubroParaEditar as Partial<FormData>) : undefined}
              codigoPadre={codigoPadre}
              empresaInfo={empresaInfo}
              mostrarCamposAdicionales={mostrarCamposAdicionales}
              tipoPresupuesto={tipoPresupuesto}
              presupuestoAprobado={presupuestoAprobado}
              buscarSugerencias={buscarSugerencias}
              sugerenciasContabilidad1={sugerenciasContabilidad1}
              sugerenciasContabilidad2={sugerenciasContabilidad2}
              cargandoSugerencias={cargandoSugerencias}
              prefijosContraloria={prefijosContraloria}
              handlePrefijoContraloriaSeleccionado={handlePrefijoContraloriaSeleccionado}
            />
            
            {/* Indicadores de búsqueda en catálogo */}
            <div className="col-span-1 flex items-center justify-center">
              <IndicadoresCatalogo
                buscandoCatalogo={buscandoCatalogo}
                catalogoEncontrado={catalogoEncontrado}
              />
            </div>

            {/* Botones de acción */}
            <AccionesFormularioRubro
              guardando={guardando}
              onCancelar={onCancelar}
            />
          </div>
        </form>
      </td>
    </tr>
  )
}
