import React, { useEffect, useState } from 'react'
import { BookOpen, Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { ListaResponsables } from '../components/ListaResponsables'
import ResponsableForm from '../components/ResponsableForm'
import { responsablesService } from '../services/responsables.service'
import type { ResponsableLista, ResponsableCreateUpdate } from '../types/responsables.types'
import { logger } from '@/utils/logger'

export const ResponsablesPage: React.FC = () => {
  const [data, setData] = useState<ResponsableLista[]>([])
  const [loading, setLoading] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<ResponsableLista[]>([]) // Cambiado a array

  const load = async () => {
    setLoading(true)
    try {
      const res = await responsablesService.listar()
      setData(res)
    } catch (e) {
      logger.error('Error cargando responsables', e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const handleCreate = () => { setEditing([]); setShowForm(true) }

  const handleEdit = (registros: ResponsableLista[]) => { 
    setEditing(registros)
    setShowForm(true) 
  }

  const handleDelete = async (registros: ResponsableLista[]) => {
    if (registros.length === 0) return
    
    const nombre = registros[0].nombre_completo || registros[0].nombre_manual || 'este responsable'
    const cantidad = registros.length
    
    if (!confirm(`¿Eliminar ${nombre} y todos sus roles (${cantidad} registros)? Esta acción es irreversible.`)) return
    
    try {
      const ids = registros.map(r => r.id)
      await responsablesService.eliminarMultiples(ids)
      await load()
    } catch (e) {
      logger.error('Error eliminando responsables', e)
      alert('Error al eliminar los responsables')
    }
  }

  const handleSave = async (payload: ResponsableCreateUpdate) => {
    try {
      logger.debug('📝 Payload a enviar:', payload)
      logger.debug('🔄 Modo:', editing.length > 0 ? 'EDICIÓN' : 'CREACIÓN')
      
      if (editing.length > 0) {
        // MODO EDICIÓN: Eliminar registros antiguos + crear nuevos
        // 1. Extraer IDs de todos los registros del grupo
        const idsAEliminar = editing.map(r => r.id)
        logger.debug('🗑️ IDs a eliminar:', idsAEliminar)
        
        // 2. Eliminar todos los registros antiguos
        try {
          await responsablesService.eliminarMultiples(idsAEliminar)
          logger.debug('✅ Registros antiguos eliminados')
        } catch (deleteError) {
          logger.warn('⚠️ Error al eliminar registros antiguos (puede que algunos ya no existan):', deleteError)
          // Continuar de todos modos para crear los nuevos
        }
        
        // 3. Crear nuevos registros con los roles actualizados
        const resultado = await responsablesService.crearMultiple(payload)
        logger.debug(`✅ Actualizados: eliminados ${idsAEliminar.length}, creados ${resultado.cantidad_creados}`)
      } else {
        // MODO CREACIÓN: Crear nuevos registros
        const resultado = await responsablesService.crearMultiple(payload)
        logger.debug(`✅ Creados ${resultado.cantidad_creados} responsables:`, resultado.mensaje)
      }
      await load()
      setShowForm(false)
      setEditing([]) // Limpiar estado de edición
    } catch (e: unknown) {
      logger.error('❌ Error guardando responsable', e)
      
      // Mostrar mensaje de error más descriptivo
      let mensajeError = 'Error al guardar el responsable'
      
      // Type guard para Axios error
      if (e && typeof e === 'object' && 'response' in e) {
        const axiosError = e as { response?: { data?: unknown } }
        const errData = axiosError.response?.data
        
        if (typeof errData === 'string') {
          mensajeError = errData
        } else if (errData && typeof errData === 'object') {
          if ('detail' in errData && typeof errData.detail === 'string') {
            mensajeError = errData.detail
          } else if ('non_field_errors' in errData && Array.isArray(errData.non_field_errors)) {
            mensajeError = errData.non_field_errors.join(', ')
          } else {
            // Mostrar el primer error encontrado
            const primerError = Object.values(errData)[0]
            if (Array.isArray(primerError) && primerError.length > 0) {
              mensajeError = String(primerError[0])
            } else if (typeof primerError === 'string') {
              mensajeError = primerError
            }
          }
        }
      }
      
      alert(mensajeError)
    }
  }

  return (
    <div className="container mx-auto py-6 bg-pres-bg min-h-screen">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <BookOpen className="h-6 w-6 text-gesprecon-primary" />
          <div>
            <h1 className="text-2xl font-bold">Responsables del Documento</h1>
            <p className="text-muted-foreground">Configura quienes firman los documentos presupuestales</p>
          </div>
        </div>

        <div>
          <Button onClick={handleCreate} className="gap-2">
            <Plus className="h-4 w-4" />
            Nuevo Responsable
          </Button>
        </div>
      </div>

      <Card>
        <CardContent className="p-6">
          <ListaResponsables
            data={data}
            onEdit={handleEdit}
            onDelete={handleDelete}
            isLoading={loading}
          />
        </CardContent>
      </Card>

      <ResponsableForm
        open={showForm}
        onClose={() => setShowForm(false)}
        onSave={handleSave}
        initial={editing.length > 0 ? {
          tipo_responsable: editing[0].tipo_responsable,
          nombre_manual: editing[0].nombre_manual || undefined,
          cargo_manual: editing[0].cargo_manual || undefined,
          beneficiario: editing[0].beneficiario?.id || null,
          // Extraer todos los roles del grupo de registros
          roles_cdp: editing
            .filter(r => r.rol_en_cdp)
            .map(r => r.rol_en_cdp!)
            .filter((v, i, a) => a.indexOf(v) === i), // Eliminar duplicados
          roles_rp: editing
            .filter(r => r.rol_en_rp)
            .map(r => r.rol_en_rp!)
            .filter((v, i, a) => a.indexOf(v) === i),
          roles_obligacion: editing
            .filter(r => r.rol_en_obligacion)
            .map(r => r.rol_en_obligacion!)
            .filter((v, i, a) => a.indexOf(v) === i),
          roles_pago: editing
            .filter(r => r.rol_en_pago)
            .map(r => r.rol_en_pago!)
            .filter((v, i, a) => a.indexOf(v) === i),
          es_activo: editing[0].es_activo,
          orden_visualizacion: editing[0].orden_visualizacion,
          observaciones: editing[0].observaciones || undefined
        } : undefined}
      />
    </div>
  )
}

export default ResponsablesPage
