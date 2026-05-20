import React from 'react'
import { Link } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { PasswordRecoveryForm } from '../components'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { ArrowLeft, Sun, Moon } from 'lucide-react'
import { useTheme } from '@/contexts/ThemeContext'
import { cn } from '@/lib/theme'
import logotipo from '@/img/logotipo.png'

export const PasswordRecoveryPage: React.FC = () => {
  const { resolvedTheme, toggleTheme } = useTheme()
  const isDark = resolvedTheme === 'dark'

  return (
    <AuthLayout>
      {/* Botón de regreso + toggle tema */}
      <div className="mb-6 flex items-center justify-between">
        <Link to="/auth/login">
          <Button variant="ghost" className="transition-colors p-0 text-[var(--auth-text-secondary)]">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Volver al inicio de sesión
          </Button>
        </Link>
        <Button
          variant="ghost"
          size="sm"
          onClick={toggleTheme}
          className={cn(
            'h-9 w-9 p-0 rounded-lg transition-colors',
            isDark ? 'text-yellow-400' : 'text-[var(--auth-text-secondary)]'
          )}
          aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
        >
          {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </Button>
      </div>

      {/* Tarjeta del formulario */}
      <Card className="auth-card shadow-xl transition-colors">
        <CardHeader className="text-center pb-6">
          <div className="mb-6">
            <div className="w-20 h-20 mx-auto mb-4">
              <img 
                src={logotipo} 
                alt="GESPRECON Logo" 
                className="w-full h-full rounded-lg object-contain shadow-md"
              />
            </div>
          </div>
          <CardTitle className="text-2xl font-bold text-[var(--auth-text)]">
            Recuperar Contraseña
          </CardTitle>
          <CardDescription className="text-base text-[var(--auth-text-secondary)]">
            Ingresa tu correo electrónico y te enviaremos un código de verificación
          </CardDescription>
        </CardHeader>

        <CardContent>
          <PasswordRecoveryForm />
        </CardContent>
      </Card>
      
      {/* Información adicional */}
      <div className="mt-8 text-center space-y-2">
        <p className="text-xs text-[var(--auth-text-muted)]">
          Sistema de Gestión Presupuestal - Versión 2.0
        </p>
        <p className="text-xs text-[var(--auth-text-muted)] opacity-70">
          ¿Necesitas ayuda? Contacta al administrador del sistema
        </p>
        <div className="pt-2">
          <p className="text-xs text-[var(--auth-text-muted)]">
            Soporte: e3.asesorias.consultorias@gmail.com
          </p>
        </div>
      </div>
    </AuthLayout>
  )
}
