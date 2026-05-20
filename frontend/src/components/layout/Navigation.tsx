import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Home } from 'lucide-react'

export default function Navigation() {
  const location = useLocation()
  const navigate = useNavigate()
  
  const isActive = (path: string) => location.pathname === path
  
  // Detectar si estamos dentro de un módulo específico
  const isInModule = location.pathname.startsWith('/dashboard/') && location.pathname !== '/dashboard'
  
  const handleBackToModules = () => {
    navigate('/dashboard')
  }

  return (
    <nav className="bg-background dark:bg-slate-900 shadow-sm border-b border-border">
      <div className="container mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center space-x-8">
            <Link to="/" className="font-bold text-xl text-blue-600 dark:text-blue-400">
              Gesprecon
            </Link>
            
            <div className="hidden md:flex space-x-4">
              {isInModule && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleBackToModules}
                  className="flex items-center gap-2"
                >
                  <Home className="h-4 w-4" />
                  Volver a Módulos
                </Button>
              )}
              
              <Button
                asChild
                variant={isActive('/') ? 'default' : 'ghost'}
                size="sm"
              >
                <Link to="/">Inicio</Link>
              </Button>
              
              <Button
                asChild
                variant={isActive('/about') ? 'default' : 'ghost'}
                size="sm"
              >
                <Link to="/about">Acerca de</Link>
              </Button>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            <Button variant="outline" size="sm">
              Iniciar Sesión
            </Button>
            <Button variant="default" size="sm">
              Registrarse
            </Button>
          </div>
        </div>
      </div>
    </nav>
  )
}