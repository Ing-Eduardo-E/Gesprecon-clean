/**
 * Modal para Crear/Editar Rubro en Catálogo Maestro Presupuestal
 */

import React, { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Loader2, Code2 } from 'lucide-react'
import { useCrearRubroMaestro, useActualizarRubroMaestro } from '../hooks/useCatalogosMaestros'
import type { TipoCatalogo } from '../types/catalogos.types'
import type { CatalogoMaestro } from '../services/catalogosMaestrosService'
import { logger } from '@/utils/logger'

interface CrearEditarRubroModalProps {
  isOpen: boolean
  onClose: () => void
  tipoCatalogo: TipoCatalogo
  rubro?: CatalogoMaestro // Si está presente, es edición
}

interface FormData {
  codigo_completo: string
  nombre_cuenta: string
  nivel: number
  tipo: 'A' | 'C'
}

export const CrearEditarRubroModal: React.FC<CrearEditarRubroModalProps> = ({
  isOpen,
  onClose,
  tipoCatalogo,
  rubro,
}) => {
  const esEdicion = !!rubro

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors },
  } = useForm<FormData>({
    defaultValues: {
      codigo_completo: '',
      nombre_cuenta: '',
      nivel: 1,
      tipo: 'A',
    },
  })

  const crearMutation = useCrearRubroMaestro()
  const actualizarMutation = useActualizarRubroMaestro()

  const isLoading = crearMutation.isPending || actualizarMutation.isPending

  // Cargar datos del rubro cuando se abre el modal en modo edición
  useEffect(() => {
    if (isOpen && rubro) {
      // Cargar datos actuales del rubro
      setValue('codigo_completo', rubro.codigo_completo)
      setValue('nombre_cuenta', rubro.nombre_cuenta)
      setValue('nivel', rubro.nivel)
      setValue('tipo', rubro.tipo)
    } else if (isOpen && !rubro) {
      // Limpiar formulario en modo creación
      reset({
        codigo_completo: '',
        nombre_cuenta: '',
        nivel: 1,
        tipo: 'A',
      })
    }
  }, [isOpen, rubro, setValue, reset])

  // Calcular nivel automáticamente según el código (solo en creación)
  const codigo = watch('codigo_completo')
  useEffect(() => {
    if (codigo && !esEdicion) {
      const partes = codigo.split('.').filter((p) => p.trim() !== '')
      setValue('nivel', partes.length)
    }
  }, [codigo, esEdicion, setValue])

  // Determinar si se puede cambiar el tipo de cuenta
  // Solo se permite cambiar tipo si:
  // - Estamos creando (no hay restricción)
  // - O el rubro actual es Cuenta Final (tipo 'C')
  // NO se permite cambiar de Auxiliar (A) a Cuenta Final (C) porque puede tener rubros hijos
  const puedeModificarTipo = !esEdicion || (rubro?.tipo === 'C')

  const onSubmit = async (data: FormData) => {
    try {
      if (esEdicion && rubro) {
        // Actualizar rubro existente
        await actualizarMutation.mutateAsync({
          id: rubro.id,
          tipo_catalogo: tipoCatalogo,
          data: {
            nombre_cuenta: data.nombre_cuenta,
            tipo: data.tipo,
          },
        })
      } else {
        // Crear nuevo rubro
        await crearMutation.mutateAsync({
          tipo_catalogo: tipoCatalogo,
          codigo_completo: data.codigo_completo,
          nombre_cuenta: data.nombre_cuenta,
          nivel: data.nivel,
          tipo: data.tipo,
        })
      }
      handleClose()
    } catch (error) {
      logger.error('Error guardando rubro:', error)
    }
  }

  const handleClose = () => {
    reset()
    onClose()
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle className="flex items-center space-x-2">
            <div className="w-8 h-8 rounded-full bg-purple-500/20 flex items-center justify-center">
              <Code2 className="w-4 h-4 text-purple-400" />
            </div>
            <span>{esEdicion ? 'Editar Rubro' : 'Crear Nuevo Rubro'}</span>
          </DialogTitle>
          <DialogDescription>
            {esEdicion
              ? 'Modifica los datos del rubro presupuestal'
              : 'Agrega un nuevo rubro al catálogo maestro presupuestal'}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* Código Presupuestal */}
          <div className="space-y-2">
            <Label htmlFor="codigo">
              Código Presupuestal <span className="text-red-500">*</span>
            </Label>
            <Input
              id="codigo"
              placeholder="1.2.3.4"
              disabled={esEdicion} // No se puede cambiar el código en edición
              {...register('codigo_completo', {
                required: 'El código es requerido',
                pattern: {
                  value: /^[0-9.]+$/,
                  message: 'Solo números y puntos',
                },
              })}
            />
            {errors.codigo_completo && (
              <p className="text-xs text-red-500">{errors.codigo_completo.message}</p>
            )}
            {!esEdicion && codigo && (
              <p className="text-xs text-slate-500">
                Nivel calculado automáticamente: {watch('nivel')}
              </p>
            )}
          </div>

          {/* Nombre del Rubro */}
          <div className="space-y-2">
            <Label htmlFor="nombre">
              Nombre del Rubro <span className="text-red-500">*</span>
            </Label>
            <Input
              id="nombre"
              placeholder="INGRESOS TRIBUTARIOS"
              {...register('nombre_cuenta', {
                required: 'El nombre es requerido',
              })}
            />
            {errors.nombre_cuenta && (
              <p className="text-xs text-red-500">{errors.nombre_cuenta.message}</p>
            )}
          </div>

          {/* Nivel (solo lectura si auto-calculado) */}
          <div className="space-y-2">
            <Label htmlFor="nivel">Nivel Jerárquico</Label>
            <Input
              id="nivel"
              type="number"
              disabled
              {...register('nivel', {
                required: true,
                min: 1,
                max: 10,
              })}
              className="bg-slate-50"
            />
            <p className="text-xs text-slate-500">
              Se calcula automáticamente según la estructura del código
            </p>
          </div>

          {/* Tipo de Cuenta */}
          <div className="space-y-2">
            <Label htmlFor="tipo">
              Tipo de Cuenta <span className="text-red-500">*</span>
            </Label>
            <Select
              value={watch('tipo')}
              onValueChange={(value) => setValue('tipo', value as 'A' | 'C')}
              disabled={!puedeModificarTipo}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="A">Auxiliar</SelectItem>
                <SelectItem value="C">Cuenta Final</SelectItem>
              </SelectContent>
            </Select>
            {puedeModificarTipo ? (
              <p className="text-xs text-slate-500">
                {watch('tipo') === 'A'
                  ? 'Cuenta auxiliar: Agrupa otras cuentas'
                  : 'Cuenta final: Permite movimientos'}
              </p>
            ) : (
              <p className="text-xs text-amber-600">
                ⚠️ No se puede cambiar de Auxiliar a Cuenta Final porque puede tener rubros hijos
              </p>
            )}
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={handleClose} disabled={isLoading}>
              Cancelar
            </Button>
            <Button type="submit" disabled={isLoading} className="bg-purple-600 hover:bg-purple-700">
              {isLoading ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Guardando...
                </>
              ) : (
                <>{esEdicion ? 'Actualizar' : 'Crear Rubro'}</>
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

export default CrearEditarRubroModal
