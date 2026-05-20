/**
 * Página de Acceso Denegado
 */

import { useNavigate } from 'react-router-dom'
import { ShieldX } from 'lucide-react'
import { Button } from '@/components/ui/button'

export const AccesoDenegado = () => {
  const navigate = useNavigate()

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
      <div className="text-center space-y-6 p-8">
        <ShieldX className="h-24 w-24 text-red-500 mx-auto" />
        <h1 className="text-4xl font-bold text-slate-900 dark:text-white">Acceso Denegado</h1>
        <p className="text-lg text-slate-600 dark:text-slate-400 max-w-md">
          No tienes permisos para acceder a este módulo.
        </p>
        <div className="flex gap-4 justify-center">
          <Button onClick={() => navigate('/module-selector')}>
            Volver al Selector de Módulos
          </Button>
          <Button variant="outline" onClick={() => navigate(-1)}>
            Volver Atrás
          </Button>
        </div>
      </div>
    </div>
  )
}
