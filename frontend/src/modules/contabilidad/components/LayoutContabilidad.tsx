/**
 * Layout especializado para el módulo de contabilidad
 */

import React from 'react'
import { Outlet } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  FileText,
  BookOpen,
  Calendar,
  TrendingUp,
  Settings,
  Plus,
  Download
} from 'lucide-react'
import './LayoutContabilidad.css'

interface LayoutContabilidadProps {
  title?: string
  subtitle?: string
  actions?: React.ReactNode
  children?: React.ReactNode
}

const LayoutContabilidad: React.FC<LayoutContabilidadProps> = ({
  title,
  subtitle,
  actions,
  children
}) => {
  return (
    <div className="cont-layout-wrapper space-y-6">
        {/* Header del módulo */}
        <div className="cont-layout-header flex items-center justify-between">
          <div>
            <h1 className="cont-layout-title">
              {title || 'Módulo de Contabilidad'}
            </h1>
            {subtitle && (
              <p className="cont-layout-subtitle">{subtitle}</p>
            )}
          </div>

          <div className="cont-header-actions flex items-center space-x-2">
            {actions}
            <Button variant="outline" size="sm">
              <Download className="h-4 w-4 mr-2" />
              Exportar
            </Button>
            <Button size="sm">
              <Plus className="h-4 w-4 mr-2" />
              Nuevo
            </Button>
          </div>
        </div>

        {/* Navegación rápida */}
        <Card className="cont-nav-card">
          <CardHeader>
            <CardTitle className="cont-nav-card-title text-lg">Navegación Rápida</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <NavQuickButton
                icon={<FileText className="h-6 w-6" />}
                label="Asientos"
                badge="156"
                accent="var(--cont-primary)"
              />
              <NavQuickButton
                icon={<BookOpen className="h-6 w-6" />}
                label="Plan Cuentas"
                badge="1,245"
                accent="var(--cont-secondary)"
              />
              <NavQuickButton
                icon={<Calendar className="h-6 w-6" />}
                label="Períodos"
                badge="12"
                accent="var(--cont-warning)"
              />
              <NavQuickButton
                icon={<TrendingUp className="h-6 w-6" />}
                label="Estados"
                badge="4"
                accent="var(--cont-success)"
              />
              <NavQuickButton
                icon={<Settings className="h-6 w-6" />}
                label="Configuración"
              />
            </div>
          </CardContent>
        </Card>

        {/* Contenido principal */}
        {children || <Outlet />}
      </div>
  )
}

function NavQuickButton({
  icon,
  label,
  badge,
  accent,
}: {
  icon: React.ReactNode
  label: string
  badge?: string
  accent?: string
}) {
  return (
    <Button
      variant="outline"
      className="cont-nav-quick-btn h-auto p-4 flex flex-col items-center space-y-2"
      style={accent ? { borderColor: accent } : undefined}
    >
      {icon}
      <span className="text-sm">{label}</span>
      {badge && (
        <Badge variant="secondary" className="text-xs">{badge}</Badge>
      )}
    </Button>
  )
}

export default LayoutContabilidad