/**
 * Componente CorreccionModal
 * Modal para corregir manualmente la homologación de un rubro presupuestal
 * Permite seleccionar cuenta contable CGN y agregar observaciones
 * REGLA GESPRECON: Botón "Cerrar" obligatorio en la esquina superior derecha
 */

import React, { useState } from 'react'
import { useForm } from 'react-hook-form'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'
import {
  X,
  Loader2,
  CheckCircle2,
  AlertCircle,
  Edit3,
  Search
} from 'lucide-react'
// TODO: Implementar hooks faltantes
// import { useHomologacion } from '../hooks/useHomologacion'
// import { useCatalogosContables } from '../hooks/useCatalogos'
import { TipoEntidad } from '../types/catalogos.types'
import { logger } from '@/utils/logger'
import type { 
  CatalogoPresupuestal, 
  TipoCatalogo,
  CatalogoContable
} from '../types/catalogos.types'

// MOCK temporal hasta implementar hooks reales
const useHomologacion = () => ({
  corregirHomologacion: {
    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    mutateAsync: async (_params?: unknown) => {
      logger.warn('Hook useHomologacion no implementado')
    }
  },
  isCorrigiendo: false
})

// eslint-disable-next-line @typescript-eslint/no-unused-vars
const useCatalogosContables = (_params?: unknown): { data: unknown; isLoading: boolean } => ({
  data: { results: [] as CatalogoContable[] },
  isLoading: false
})

interface CorreccionModalProps {
  isOpen: boolean
  onClose: () => void
  catalogo: CatalogoPresupuestal
  tipoCatalogo: TipoCatalogo
  onSuccess?: () => void
}

interface FormData {
  codigo_contable_momento1: string  // CxC (Clase 13) o CxP (Clase 24)
  codigo_contable_momento2: string  // Ingresos (Clase 4) o Gastos (Clase 5/6)
  observaciones: string
}

// Configuración de filtros por tipo de catálogo
const CONFIGURACION_MOMENTOS = {
  CCPET_INGRESOS: {
    momento1: { label: 'Cuenta Clase 13 (CxC - Causación)', clases: [13] },
    momento2: { label: 'Cuenta Clase 4 (Ingresos - Recaudo)', clases: [4] }
  },
  CCPET_GASTOS: {
    momento1: { label: 'Cuenta Clase 24 (CxP - Compromiso)', clases: [24] },
    momento2: { label: 'Cuenta Clase 5/6 (Gastos - Pago)', clases: [5, 6] }
  },
  EICE_INGRESOS: {
    momento1: { label: 'Cuenta Clase 13 (CxC - Causación)', clases: [13] },
    momento2: { label: 'Cuenta Clase 4 (Ingresos - Recaudo)', clases: [4] }
  },
  EICE_GASTOS: {
    momento1: { label: 'Cuenta Clase 24 (CxP - Compromiso)', clases: [24] },
    momento2: { label: 'Cuenta Clase 5/6 (Gastos - Pago)', clases: [5, 6] }
  }
} as const

export const CorreccionModal: React.FC<CorreccionModalProps> = ({
  isOpen,
  onClose,
  catalogo,
  tipoCatalogo,
  onSuccess
}) => {
  const [searchTermM1, setSearchTermM1] = useState('')
  const [searchTermM2, setSearchTermM2] = useState('')
  const { corregirHomologacion, isCorrigiendo } = useHomologacion()
  
  // Determinar tipo de entidad según el catálogo
  const tipoEntidad: TipoEntidad = tipoCatalogo.includes('EICE') 
    ? TipoEntidad.EICE 
    : TipoEntidad.PUBLICA
  
  // Obtener configuración de momentos
  const config = CONFIGURACION_MOMENTOS[tipoCatalogo]
  
  // Obtener catálogos contables MOMENTO 1 (solo la clase correspondiente)
  const { 
    data: responseCatalogosM1, 
    isLoading: isLoadingCatalogosM1 
  } = useCatalogosContables({ 
    tipo_entidad: tipoEntidad,
    clase: config.momento1.clases[0], // Usamos la primera clase del array
    page_size: 1000 // Traer suficientes resultados
  })
  
  // Para Momento 2, si hay múltiples clases (ej: EICE_GASTOS con clases 5 y 6),
  // debemos obtener ambas y combinar los resultados
  const { 
    data: responseCatalogosM2_1, 
    isLoading: isLoadingCatalogosM2_1 
  } = useCatalogosContables({ 
    tipo_entidad: tipoEntidad,
    clase: config.momento2.clases[0],
    page_size: 1000
  })
  
  const { 
    data: responseCatalogosM2_2, 
    isLoading: isLoadingCatalogosM2_2 
  } = useCatalogosContables({ 
    tipo_entidad: tipoEntidad,
    clase: config.momento2.clases[1], // Segunda clase (puede ser undefined)
    page_size: 1000
  })
  
  // Extraer arrays de catalogos
  const catalogosM1Base = Array.isArray(responseCatalogosM1) 
    ? responseCatalogosM1 
    : ((responseCatalogosM1 as { results?: CatalogoContable[] })?.results || [])
    
  const catalogosM2_1Base = Array.isArray(responseCatalogosM2_1) 
    ? responseCatalogosM2_1 
    : ((responseCatalogosM2_1 as { results?: CatalogoContable[] })?.results || [])
    
  const catalogosM2_2Base = Array.isArray(responseCatalogosM2_2) 
    ? responseCatalogosM2_2 
    : ((responseCatalogosM2_2 as { results?: CatalogoContable[] })?.results || [])
  
  // Combinar catálogos de Momento 2 (si hay dos clases)
  const catalogosM2Base = [...catalogosM2_1Base, ...catalogosM2_2Base]
  
  const isLoadingCatalogos = isLoadingCatalogosM1 || isLoadingCatalogosM2_1 || isLoadingCatalogosM2_2

  const {
    register,
    handleSubmit,
    formState: { errors },
    setValue,
    watch,
    reset
  } = useForm<FormData>({
    defaultValues: {
      codigo_contable_momento1: '',
      codigo_contable_momento2: '',
      observaciones: ''
    }
  })

  const codigoM1 = watch('codigo_contable_momento1')
  const codigoM2 = watch('codigo_contable_momento2')
  
  // Filtrar catálogos Momento 1 por término de búsqueda (ya vienen filtrados por clase desde el backend)
  const catalogosM1 = catalogosM1Base.filter((cat: CatalogoContable) => {
    const matchBusqueda = cat.codigo.toLowerCase().includes(searchTermM1.toLowerCase()) ||
                          cat.nombre.toLowerCase().includes(searchTermM1.toLowerCase())
    return matchBusqueda
  })

  // Filtrar catálogos Momento 2 por término de búsqueda (ya vienen filtrados por clase desde el backend)
  const catalogosM2 = catalogosM2Base.filter((cat: CatalogoContable) => {
    const matchBusqueda = cat.codigo.toLowerCase().includes(searchTermM2.toLowerCase()) ||
                          cat.nombre.toLowerCase().includes(searchTermM2.toLowerCase())
    return matchBusqueda
  })

  const onSubmit = async (data: FormData) => {
    try {
      await corregirHomologacion.mutateAsync({
        codigo_presupuestal: catalogo.codigo_completo,
        tipo_catalogo: tipoCatalogo,
        codigo_contable_momento1: data.codigo_contable_momento1,
        codigo_contable_momento2: data.codigo_contable_momento2,
        observaciones: data.observaciones || undefined
      })

      // TODO: Descomentar cuando sonner esté instalado
      // toast.success('Corrección aplicada exitosamente')
      reset()
      onSuccess?.()
      onClose()
    } catch (error) {
      logger.error('Error al corregir homologación:', error)
      // TODO: Descomentar cuando sonner esté instalado
      // toast.error('Error al aplicar la corrección')
    }
  }

  const handleClose = () => {
    reset()
    setSearchTermM1('')
    setSearchTermM2('')
    onClose()
  }

  // Obtener nombres de las cuentas seleccionadas
  const cuentaM1 = catalogosM1Base.find(
    (cat: CatalogoContable) => cat.codigo === codigoM1
  )
  const cuentaM2 = catalogosM2Base.find(
    (cat: CatalogoContable) => cat.codigo === codigoM2
  )

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        {/* Header con botón cerrar (REGLA GESPRECON) */}
        <DialogHeader>
          <div className="flex items-center justify-between">
            <DialogTitle className="text-xl font-semibold text-slate-800 flex items-center space-x-3">
              <div className="w-10 h-10 rounded-full bg-orange-500/20 flex items-center justify-center">
                <Edit3 className="w-5 h-5 text-orange-400" />
              </div>
              <span>Corrección Manual de Homologación</span>
            </DialogTitle>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleClose}
              className="rounded-full hover:bg-slate-100"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 mt-4">
          {/* Información del rubro */}
          <Card className="gesprecon-card-transparent border-0">
            <CardContent className="p-4 space-y-3">
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wide">
                  Código Presupuestal
                </p>
                <p className="font-mono font-semibold text-lg text-slate-800">
                  {catalogo.codigo_completo}
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wide">
                  Nombre de la Cuenta
                </p>
                <p className="text-sm text-slate-700">
                  {catalogo.nombre_cuenta}
                </p>
              </div>
              <div className="flex items-center space-x-4 text-sm">
                <Badge variant="outline">Nivel {catalogo.nivel}</Badge>
                <Badge variant="outline">
                  {tipoEntidad === 'EICE' ? 'EICE' : 'Entidad Pública'}
                </Badge>
                {catalogo.homologacion_aplicada && (
                  <Badge className="bg-yellow-500/20 text-yellow-700 border-0">
                    Homologación Existente
                  </Badge>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Alerta de corrección dual */}
          <Card className="border-0 bg-blue-50">
            <CardContent className="p-4 flex items-start space-x-3">
              <AlertCircle className="w-5 h-5 text-blue-500 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold text-blue-800 text-sm">
                  Corrección Manual con Doble Contabilización
                </p>
                <p className="text-xs text-blue-700 mt-1">
                  Debe seleccionar dos cuentas contables CGN que representan los dos momentos contables:
                  el momento de causación/compromiso y el momento de recaudo/pago.
                </p>
              </div>
            </CardContent>
          </Card>

          {/* MOMENTO 1: Causación/Compromiso */}
          <div className="space-y-3">
            <div className="flex items-center space-x-2">
              <div className="w-8 h-8 rounded-full bg-orange-500/20 flex items-center justify-center">
                <span className="text-orange-600 font-bold text-sm">1</span>
              </div>
              <label className="text-sm font-semibold text-slate-700">
                {config.momento1.label} <span className="text-red-500">*</span>
              </label>
            </div>

            {/* Buscador Momento 1 */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
              <Input
                type="text"
                placeholder="Buscar por código o nombre..."
                value={searchTermM1}
                onChange={(e) => setSearchTermM1(e.target.value)}
                className="pl-10"
              />
            </div>

            {/* Selector Momento 1 */}
            <Select
              value={codigoM1}
              onValueChange={(value) => setValue('codigo_contable_momento1', value)}
              disabled={isLoadingCatalogos}
            >
              <SelectTrigger className={errors.codigo_contable_momento1 ? 'border-red-500' : ''}>
                <SelectValue placeholder="Seleccione cuenta contable..." />
              </SelectTrigger>
              <SelectContent className="max-h-[300px]">
                {isLoadingCatalogos ? (
                  <div className="p-4 text-center text-sm text-slate-500">
                    Cargando catálogos...
                  </div>
                ) : catalogosM1.length === 0 ? (
                  <div className="p-4 text-center text-sm text-slate-500">
                    No se encontraron cuentas de clase {config.momento1.clases.join(', ')}
                  </div>
                ) : (
                  catalogosM1.slice(0, 100).map((cat: CatalogoContable) => (
                    <SelectItem key={cat.id} value={cat.codigo}>
                      <div className="flex flex-col">
                        <span className="font-mono font-semibold">{cat.codigo}</span>
                        <span className="text-xs text-slate-600">{cat.nombre}</span>
                      </div>
                    </SelectItem>
                  ))
                )}
              </SelectContent>
            </Select>
            
            <input
              type="hidden"
              {...register('codigo_contable_momento1', { 
                required: 'Debe seleccionar cuenta de Momento 1' 
              })}
            />
            
            {errors.codigo_contable_momento1 && (
              <p className="text-xs text-red-500 mt-1">
                {errors.codigo_contable_momento1.message}
              </p>
            )}

            {/* Mostrar cuenta M1 seleccionada */}
            {cuentaM1 && (
              <Card className="border-0 bg-orange-50">
                <CardContent className="p-3">
                  <p className="text-xs text-orange-800 font-semibold mb-1">
                    Cuenta Momento 1:
                  </p>
                  <p className="font-mono font-bold text-orange-600">
                    {cuentaM1.codigo}
                  </p>
                  <p className="text-xs text-orange-700 mt-1">
                    {cuentaM1.nombre}
                  </p>
                </CardContent>
              </Card>
            )}
          </div>

          {/* MOMENTO 2: Recaudo/Pago */}
          <div className="space-y-3">
            <div className="flex items-center space-x-2">
              <div className="w-8 h-8 rounded-full bg-purple-500/20 flex items-center justify-center">
                <span className="text-purple-600 font-bold text-sm">2</span>
              </div>
              <label className="text-sm font-semibold text-slate-700">
                {config.momento2.label} <span className="text-red-500">*</span>
              </label>
            </div>

            {/* Buscador Momento 2 */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
              <Input
                type="text"
                placeholder="Buscar por código o nombre..."
                value={searchTermM2}
                onChange={(e) => setSearchTermM2(e.target.value)}
                className="pl-10"
              />
            </div>

            {/* Selector Momento 2 */}
            <Select
              value={codigoM2}
              onValueChange={(value) => setValue('codigo_contable_momento2', value)}
              disabled={isLoadingCatalogos}
            >
              <SelectTrigger className={errors.codigo_contable_momento2 ? 'border-red-500' : ''}>
                <SelectValue placeholder="Seleccione cuenta contable..." />
              </SelectTrigger>
              <SelectContent className="max-h-[300px]">
                {isLoadingCatalogos ? (
                  <div className="p-4 text-center text-sm text-slate-500">
                    Cargando catálogos...
                  </div>
                ) : catalogosM2.length === 0 ? (
                  <div className="p-4 text-center text-sm text-slate-500">
                    No se encontraron cuentas de clase {config.momento2.clases.join(', ')}
                  </div>
                ) : (
                  catalogosM2.slice(0, 100).map((cat: CatalogoContable) => (
                    <SelectItem key={cat.id} value={cat.codigo}>
                      <div className="flex flex-col">
                        <span className="font-mono font-semibold">{cat.codigo}</span>
                        <span className="text-xs text-slate-600">{cat.nombre}</span>
                      </div>
                    </SelectItem>
                  ))
                )}
              </SelectContent>
            </Select>
            
            <input
              type="hidden"
              {...register('codigo_contable_momento2', { 
                required: 'Debe seleccionar cuenta de Momento 2' 
              })}
            />
            
            {errors.codigo_contable_momento2 && (
              <p className="text-xs text-red-500 mt-1">
                {errors.codigo_contable_momento2.message}
              </p>
            )}

            {/* Mostrar cuenta M2 seleccionada */}
            {cuentaM2 && (
              <Card className="border-0 bg-purple-50">
                <CardContent className="p-3">
                  <p className="text-xs text-purple-800 font-semibold mb-1">
                    Cuenta Momento 2:
                  </p>
                  <p className="font-mono font-bold text-purple-600">
                    {cuentaM2.codigo}
                  </p>
                  <p className="text-xs text-purple-700 mt-1">
                    {cuentaM2.nombre}
                  </p>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Observaciones */}
          <div className="space-y-2">
            <label className="text-sm font-semibold text-slate-700">
              Observaciones (opcional)
            </label>
            <Textarea
              {...register('observaciones')}
              placeholder="Describa el motivo de la corrección manual..."
              rows={4}
              className="resize-none"
            />
            <p className="text-xs text-slate-500">
              Las observaciones quedarán registradas en el historial de la homologación.
            </p>
          </div>

          {/* Botones de acción */}
          <div className="flex justify-end space-x-3 pt-4 border-t">
            <Button
              type="button"
              variant="outline"
              onClick={handleClose}
              disabled={isCorrigiendo}
            >
              Cancelar
            </Button>
            
            <Button
              type="submit"
              disabled={isCorrigiendo || !codigoM1 || !codigoM2}
              className="bg-orange-500 hover:bg-orange-600"
            >
              {isCorrigiendo ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Aplicando...
                </>
              ) : (
                <>
                  <CheckCircle2 className="w-4 h-4 mr-2" />
                  Aplicar Corrección
                </>
              )}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}

export default CorreccionModal
