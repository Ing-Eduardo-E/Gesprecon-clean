import React from 'react'
import { AuthBrandingPanel } from './AuthBrandingPanel'

interface AuthLayoutProps {
  children: React.ReactNode
  className?: string
}

export const AuthLayout: React.FC<AuthLayoutProps> = ({ children, className = '' }) => {
  return (
    <div className={`min-h-screen w-full auth-layout-bg transition-colors duration-300 ${className}`}>
      <div className="min-h-screen grid grid-cols-1 lg:grid-cols-2">
        {/* Panel lateral izquierdo - Solo visible en desktop */}
        <AuthBrandingPanel />

        {/* Área del formulario - Siempre visible */}
        <div className="flex items-center justify-center p-6 lg:p-8">
          <div className="w-full max-w-md">
            {children}
          </div>
        </div>
      </div>
    </div>
  )
}
