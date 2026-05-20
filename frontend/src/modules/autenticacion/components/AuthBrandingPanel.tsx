import React from 'react'
import { Shield, Users, CheckCircle2 } from 'lucide-react'

export const AuthBrandingPanel: React.FC = () => {
  return (
    <div className="hidden lg:flex auth-brand-panel relative overflow-hidden transition-colors">
      {/* Elementos decorativos de fondo */}
      <div className="absolute inset-0">
        <div className="absolute top-20 left-10 w-20 h-20 rounded-full bg-indigo-500/15 blur-sm" />
        <div className="absolute top-60 right-20 w-16 h-16 rounded-full bg-violet-400/15 blur-sm" />
        <div className="absolute bottom-40 left-20 w-24 h-24 rounded-full bg-purple-400/10 blur-sm" />
      </div>
      
      {/* Contenido principal */}
      <div className="relative z-10 flex flex-col justify-center p-12 w-full">
        <div className="space-y-8">
          {/* Título principal */}
          <div className="space-y-4">
            <h1 className="text-4xl font-bold text-[var(--auth-brand-text)]">
              Sistema Integral<br />
              <span className="text-[var(--auth-accent)]">GESPRECON</span>
            </h1>
            <p className="text-lg leading-relaxed text-[var(--auth-brand-muted)]">
              Gestión Presupuestal, Contable y Comercial para el Sector Público Colombiano
            </p>
          </div>

          {/* Características del sistema */}
          <div className="space-y-6">
            {/* Seguridad Avanzada */}
            <div className="flex items-start space-x-4">
              <div className="w-10 h-10 bg-indigo-500/20 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                <Shield className="w-5 h-5 text-indigo-400" />
              </div>
              <div>
                <h3 className="font-semibold mb-1 text-[var(--auth-brand-text)]">Seguridad Avanzada</h3>
                <p className="text-sm leading-relaxed text-[var(--auth-brand-muted)]">
                  Cifrado de extremo a extremo y autenticación segura
                </p>
              </div>
            </div>

            {/* Multiusuario */}
            <div className="flex items-start space-x-4">
              <div className="w-10 h-10 bg-purple-500/20 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                <Users className="w-5 h-5 text-purple-400" />
              </div>
              <div>
                <h3 className="font-semibold mb-1 text-[var(--auth-brand-text)]">Multiusuario</h3>
                <p className="text-sm leading-relaxed text-[var(--auth-brand-muted)]">
                  Gestión de roles y permisos granulares
                </p>
              </div>
            </div>

            {/* Cumplimiento Normativo */}
            <div className="flex items-start space-x-4">
              <div className="w-10 h-10 bg-green-500/20 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                <CheckCircle2 className="w-5 h-5 text-green-400" />
              </div>
              <div>
                <h3 className="font-semibold mb-1 text-[var(--auth-brand-text)]">Cumplimiento Normativo</h3>
                <p className="text-sm leading-relaxed text-[var(--auth-brand-muted)]">
                  Conforme a la regulación del sector público
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Footer del panel */}
        <div className="absolute bottom-8 left-12 right-12">
          <p className="text-xs text-[var(--auth-brand-muted)] opacity-70 transition-colors">
            © 2025 GESPRECON - Desarrollado por Ing. Eduardo E. Enríquez R.
          </p>
        </div>
      </div>
    </div>
  )
}
