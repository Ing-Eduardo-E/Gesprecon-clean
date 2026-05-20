import React, { useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import type { CDPFormData } from '../types/cdp.types'
import useResponsablesConfig from '@/modules/configuracion/hooks/useResponsablesConfig'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Info, User } from 'lucide-react'

interface CDPResponsableSectionProps {
  formData: Partial<CDPFormData>
  updateField: (field: keyof CDPFormData, value: unknown) => void
  errors?: Record<string, string>
}

const CDPResponsableSection: React.FC<CDPResponsableSectionProps> = ({
  formData,
  updateField,
  errors = {}
}) => {
  const { responsables, isLoading } = useResponsablesConfig()
  
  // Filtrar solo responsables con rol en CDP
  const responsablesCDP = responsables.filter(r => r.roles_cdp && r.roles_cdp.length > 0)
  
  // Obtener el responsable de presupuesto (primero con rol "Elabora / Proyecta" o el primero disponible)
  const responsablePresupuesto = responsablesCDP.find(r => 
    r.roles_cdp?.includes('Elabora / Proyecta')
  ) || responsablesCDP[0] || null
  
  // Auto-rellenar campos con configuración cuando se carga por primera vez
  useEffect(() => {
    if (!isLoading && responsablePresupuesto && !formData.responsable_presupuesto_id) {
      updateField('responsable_presupuesto', responsablePresupuesto.nombre)
      updateField('responsable_presupuesto_id', responsablePresupuesto.id)
      if (responsablePresupuesto.cargo) {
        updateField('cargo_responsable', responsablePresupuesto.cargo)
      }
    }
  }, [isLoading, responsablePresupuesto, formData.responsable_presupuesto_id, updateField])
  return (
    <Card className="border-pres-border">
      <CardHeader className="p-4 pb-3 bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-950/30 dark:to-indigo-950/30 border-b border-pres-border transition-colors">
        <CardTitle className="text-base flex items-center gap-2 text-pres-text transition-colors">
          <div className="p-1.5 bg-blue-500 dark:bg-blue-600 rounded-lg shadow-sm">
            <User className="h-4 w-4 text-white" />
          </div>
          Responsables del Documento
        </CardTitle>
        <CardDescription className="text-xs text-pres-text-secondary transition-colors">
          Responsables configurados automáticamente desde la configuración del sistema
        </CardDescription>
      </CardHeader>
      <CardContent className="p-4 pt-3 space-y-4 bg-pres-bg-card transition-colors">
        {isLoading ? (
          <div className="text-center py-6">
            <div className="animate-spin h-8 w-8 border-3 border-pres-border border-t-blue-500 dark:border-t-blue-400 rounded-full mx-auto mb-3 transition-colors"></div>
            <p className="text-sm text-pres-text-secondary transition-colors">Cargando configuración...</p>
          </div>
        ) : (
          <>
            {/* Responsable de Presupuesto */}
            <div className="space-y-2">
              <label className="text-sm font-semibold text-pres-text-secondary transition-colors">Responsable de Presupuesto *</label>
              {responsablePresupuesto ? (
                <div className="p-4 bg-gradient-to-br from-blue-50 to-indigo-50 dark:from-blue-950/20 dark:to-indigo-950/20 rounded-lg border-2 border-blue-200 dark:border-blue-700/50 shadow-sm hover:shadow-md transition-all">
                  <p className="font-semibold text-pres-text text-base transition-colors">{responsablePresupuesto.nombre}</p>
                  <p className="text-xs text-pres-text-secondary mt-1 transition-colors">Cargo: {responsablePresupuesto.cargo || 'No especificado'}</p>
                  {responsablePresupuesto.roles_cdp && responsablePresupuesto.roles_cdp.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {responsablePresupuesto.roles_cdp.map((rol, idx) => (
                        <span key={idx} className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-500 dark:bg-blue-600 text-white shadow-sm">
                          {rol}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <Alert className="bg-amber-50 dark:bg-amber-900/20 border-2 border-amber-300 dark:border-amber-700 shadow-sm transition-colors">
                  <Info className="h-4 w-4 text-amber-600 dark:text-amber-400 transition-colors" />
                  <AlertDescription className="text-amber-900 dark:text-amber-300 text-sm transition-colors">
                    <strong className="font-semibold">Sin configurar:</strong> El administrador debe configurar un responsable de presupuesto desde la sección de Configuración → Responsables.
                  </AlertDescription>
                </Alert>
              )}
              {errors.responsable_presupuesto && (
                <p className="text-sm text-destructive">{errors.responsable_presupuesto}</p>
              )}
            </div>

            {/* Información adicional */}
            <Alert className="bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-950/30 dark:to-indigo-950/30 border-2 border-blue-300 dark:border-blue-700 shadow-sm transition-colors">
              <div className="p-1 bg-blue-500 dark:bg-blue-600 rounded-md">
                <Info className="h-3.5 w-3.5 text-white" />
              </div>
              <AlertDescription className="text-blue-900 dark:text-blue-300 text-sm transition-colors">
                <strong className="font-semibold">Nota:</strong> El responsable se configura automáticamente desde la configuración del sistema. 
                El documento será elaborado por el usuario autenticado que lo crea.
              </AlertDescription>
            </Alert>

          </>
        )}
      </CardContent>
    </Card>
  )
}

export default CDPResponsableSection