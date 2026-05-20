/**
 * SharedHeader - Encabezado compartido entre todos los módulos
 * Muestra información de la empresa y usuario autenticado
 */

import React from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import { Badge } from '@/components/ui/badge'
import {
  Bell,
  Menu,
  User,
  Settings,
  LogOut,
  Building2,
  ChevronDown,
  Home
} from 'lucide-react'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { VigenciaSelector } from '@/modules/vigencias/components/VigenciaSelector'

interface SharedHeaderProps {
  onMenuToggle: () => void
  moduleName: string
  moduleIcon: React.ElementType
  moduleGradient: string
}

export const SharedHeader: React.FC<SharedHeaderProps> = ({ 
  onMenuToggle, 
  moduleName,
  moduleIcon: ModuleIcon,
  moduleGradient
}) => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  const backToModules = () => {
    navigate('/module-selector')
  }

  const getUserInitials = () => {
    if (!user) return 'U'
    const names = user.first_name?.split(' ') || []
    const lastNames = user.last_name?.split(' ') || []
    const initials = `${names[0]?.[0] || ''}${lastNames[0]?.[0] || ''}`
    return initials.toUpperCase() || 'U'
  }

  return (
    <header className="h-16 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 sticky top-0 z-50">
      <div className="h-full px-4 flex items-center justify-between">
        {/* Left Section */}
        <div className="flex items-center gap-4">
          {/* Menu Toggle (Mobile) */}
          <Button
            variant="ghost"
            size="icon"
            onClick={onMenuToggle}
            className="lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </Button>

          {/* Botón Volver */}
          <Button
            variant="ghost"
            size="sm"
            onClick={backToModules}
            className="gap-2"
          >
            <Home className="h-4 w-4" />
            <span className="hidden sm:inline">Módulos</span>
          </Button>

          {/* Módulo Actual */}
          <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gradient-to-br ${moduleGradient}`}>
            <ModuleIcon className="h-4 w-4 text-white" />
            <span className="text-sm font-semibold text-white">{moduleName}</span>
          </div>

          {/* Vigencia Selector */}
          <VigenciaSelector />
        </div>

        {/* Right Section */}
        <div className="flex items-center gap-3">
          {/* Empresa */}
          {user?.empresa && (
            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800">
              <Building2 className="h-4 w-4 text-slate-600 dark:text-slate-400" />
              <span className="text-sm text-slate-700 dark:text-slate-300">{user.empresa.nombre}</span>
            </div>
          )}

          {/* Notificaciones */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" className="relative">
                <Bell className="h-5 w-5" />
                <Badge className="absolute -top-1 -right-1 h-5 w-5 flex items-center justify-center p-0 text-xs">
                  3
                </Badge>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-80">
              <DropdownMenuLabel>Notificaciones</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem>
                <div className="flex flex-col">
                  <span className="font-medium">Nueva notificación</span>
                  <span className="text-xs text-slate-500">Hace 5 minutos</span>
                </div>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>

          {/* Usuario */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" className="gap-2">
                <div className="h-8 w-8 rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center text-white text-sm font-semibold">
                  {getUserInitials()}
                </div>
                <span className="hidden sm:inline text-sm">{user?.first_name || 'Usuario'}</span>
                <ChevronDown className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel>Mi Cuenta</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => navigate('/dashboard/profile')}>
                <User className="mr-2 h-4 w-4" />
                Perfil
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => navigate('/dashboard/settings')}>
                <Settings className="mr-2 h-4 w-4" />
                Configuración
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={handleLogout} className="text-red-600">
                <LogOut className="mr-2 h-4 w-4" />
                Cerrar Sesión
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  )
}
