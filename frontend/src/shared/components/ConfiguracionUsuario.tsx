/**
 * Página de Configuración de Usuario
 * Sistema GESPRECON
 *
 * Permite personalizar: tema, escala, densidad, formatos, notificaciones, etc.
 */

import { useNavigate } from 'react-router-dom'
import {
  Settings,
  Moon,
  Sun,
  Bell,
  X,
  Monitor,
  Type,
  LayoutGrid,
  Calendar,
  DollarSign,
  PanelLeftClose,
  Sparkles,
  Eye,
  Volume2,
  RotateCcw,
  Table2,
  BellOff
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Switch } from '@/components/ui/switch'
import { Separator } from '@/components/ui/separator'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useTheme } from '@/contexts/ThemeContext'
import {
  useUserPreferences,
  type InterfaceScale,
  type ContentDensity,
  type NumberFormat,
  type DateFormat,
  type SidebarBehavior
} from '@/contexts/UserPreferencesContext'

interface ConfiguracionUsuarioProps {
  onClose?: () => void
  embedded?: boolean
}

export const ConfiguracionUsuario: React.FC<ConfiguracionUsuarioProps> = ({
  onClose,
  embedded = false
}) => {
  const { theme, setTheme } = useTheme()
  const { preferences, updatePreference, resetPreferences, formatNumber, formatDate } = useUserPreferences()
  const navigate = useNavigate()

  const handleClose = () => {
    if (onClose) {
      onClose()
    } else {
      navigate(-1)
    }
  }

  // Contenedor condicional para modo embebido o página completa
  const containerClass = embedded
    ? 'w-full'
    : 'min-h-screen bg-slate-50 dark:bg-slate-950 p-6 transition-colors'

  const innerContainerClass = embedded
    ? 'space-y-6'
    : 'max-w-4xl mx-auto space-y-6'

  return (
    <div className={containerClass}>
      <div className={innerContainerClass}>
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-900/30 transition-colors">
              <Settings className="h-6 w-6 text-blue-600 dark:text-blue-400 transition-colors" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900 dark:text-white transition-colors">
                Configuración
              </h1>
              <p className="text-sm text-slate-500 dark:text-slate-400 transition-colors">
                Personaliza tu experiencia en GESPRECON
              </p>
            </div>
          </div>
          <Button variant="ghost" size="icon" onClick={handleClose} aria-label="Cerrar configuración">
            <X className="h-5 w-5" />
          </Button>
        </div>

        {/* Sección: Apariencia */}
        <Card className="border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 transition-colors" data-slot="card">
          <CardHeader className="pb-4" data-slot="card-header">
            <div className="flex items-center gap-2">
              <div className="p-1.5 rounded-md bg-violet-100 dark:bg-violet-900/30 transition-colors">
                <Sparkles className="h-4 w-4 text-violet-600 dark:text-violet-400 transition-colors" />
              </div>
              <div>
                <CardTitle className="text-lg text-slate-900 dark:text-white transition-colors">Apariencia</CardTitle>
                <CardDescription className="text-slate-600 dark:text-slate-400 transition-colors">Personaliza el aspecto visual de la aplicación</CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-6" data-slot="card-content">
            {/* Tema */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                {theme === 'dark' ? (
                  <Moon className="h-5 w-5 text-slate-500 dark:text-slate-400 transition-colors" />
                ) : theme === 'system' ? (
                  <Monitor className="h-5 w-5 text-slate-500 dark:text-slate-400 transition-colors" />
                ) : (
                  <Sun className="h-5 w-5 text-slate-500 dark:text-slate-400 transition-colors" />
                )}
                <div>
                  <p className="font-medium text-slate-900 dark:text-white transition-colors">Tema</p>
                  <p className="text-sm text-slate-500 dark:text-slate-400 transition-colors">
                    Modo de color de la interfaz
                  </p>
                </div>
              </div>
              <div className="flex gap-2">
                <Button
                  variant={theme === 'light' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setTheme('light')}
                  aria-label="Activar tema claro"
                  className="transition-all"
                >
                  <Sun className="h-4 w-4 mr-1" />
                  Claro
                </Button>
                <Button
                  variant={theme === 'dark' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setTheme('dark')}
                  aria-label="Activar tema oscuro"
                  className="transition-all"
                >
                  <Moon className="h-4 w-4 mr-1" />
                  Oscuro
                </Button>
                <Button
                  variant={theme === 'system' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setTheme('system')}
                  aria-label="Usar tema del sistema"
                  className="transition-all"
                >
                  <Monitor className="h-4 w-4 mr-1" />
                  Sistema
                </Button>
              </div>
            </div>

            <Separator className="dark:bg-slate-700" />

            {/* Escala de Interfaz */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Type className="h-5 w-5 text-slate-500 dark:text-slate-400 transition-colors" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white transition-colors">
                    Escala de Interfaz
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400 transition-colors">
                    Tamaño general de textos y elementos
                  </p>
                </div>
              </div>
              <Select
                value={preferences.interfaceScale}
                onValueChange={(value: InterfaceScale) => updatePreference('interfaceScale', value)}
              >
                <SelectTrigger className="w-[140px] transition-colors" aria-label="Seleccionar escala de interfaz">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 transition-colors">
                  <SelectItem value="small">Pequeña</SelectItem>
                  <SelectItem value="normal">Normal</SelectItem>
                  <SelectItem value="large">Grande</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <Separator className="dark:bg-slate-700" />

            {/* Densidad de Contenido */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <LayoutGrid className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Densidad de Contenido
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Espaciado entre elementos
                  </p>
                </div>
              </div>
              <Select
                value={preferences.contentDensity}
                onValueChange={(value: ContentDensity) => updatePreference('contentDensity', value)}
              >
                <SelectTrigger className="w-[140px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="compact">Compacta</SelectItem>
                  <SelectItem value="normal">Normal</SelectItem>
                  <SelectItem value="spacious">Espaciosa</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <Separator className="dark:bg-slate-700" />

            {/* Barra Lateral */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <PanelLeftClose className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Barra Lateral
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Comportamiento del menú lateral
                  </p>
                </div>
              </div>
              <Select
                value={preferences.sidebarBehavior}
                onValueChange={(value: SidebarBehavior) => updatePreference('sidebarBehavior', value)}
              >
                <SelectTrigger className="w-[140px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="auto">Automático</SelectItem>
                  <SelectItem value="expanded">Expandida</SelectItem>
                  <SelectItem value="collapsed">Colapsada</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Sección: Formatos */}
        <Card className="border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 transition-colors" data-slot="card">
          <CardHeader className="pb-4" data-slot="card-header">
            <div className="flex items-center gap-2">
              <div className="p-1.5 rounded-md bg-emerald-100 dark:bg-emerald-900/30 transition-colors">
                <DollarSign className="h-4 w-4 text-emerald-600 dark:text-emerald-400 transition-colors" />
              </div>
              <div>
                <CardTitle className="text-lg text-slate-900 dark:text-white transition-colors">Formatos</CardTitle>
                <CardDescription className="text-slate-600 dark:text-slate-400 transition-colors">
                  Cómo se muestran números y fechas
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-6" data-slot="card-content">
            {/* Formato de Números */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <DollarSign className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Formato de Valores
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Ejemplo: {formatNumber(125430000)}
                  </p>
                </div>
              </div>
              <Select
                value={preferences.numberFormat}
                onValueChange={(value: NumberFormat) => updatePreference('numberFormat', value)}
              >
                <SelectTrigger className="w-[180px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="full">Completo ($125.430.000)</SelectItem>
                  <SelectItem value="thousands">Miles ($125.430K)</SelectItem>
                  <SelectItem value="millions">Millones ($125.4M)</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <Separator className="dark:bg-slate-700" />

            {/* Formato de Fechas */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Calendar className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Formato de Fechas
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Ejemplo: {formatDate(new Date())}
                  </p>
                </div>
              </div>
              <Select
                value={preferences.dateFormat}
                onValueChange={(value: DateFormat) => updatePreference('dateFormat', value)}
              >
                <SelectTrigger className="w-[180px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="dd/mm/yyyy">DD/MM/YYYY (Colombia)</SelectItem>
                  <SelectItem value="yyyy-mm-dd">YYYY-MM-DD (ISO)</SelectItem>
                  <SelectItem value="mm/dd/yyyy">MM/DD/YYYY (US)</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <Separator className="dark:bg-slate-700" />

            {/* Filas por Página */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Table2 className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Filas por Página
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Cantidad predeterminada en tablas
                  </p>
                </div>
              </div>
              <Select
                value={String(preferences.defaultPageSize)}
                onValueChange={(value) => updatePreference('defaultPageSize', parseInt(value))}
              >
                <SelectTrigger className="w-[100px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="10">10</SelectItem>
                  <SelectItem value="25">25</SelectItem>
                  <SelectItem value="50">50</SelectItem>
                  <SelectItem value="100">100</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Sección: Notificaciones */}
        <Card className="border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 transition-colors" data-slot="card">
          <CardHeader className="pb-4" data-slot="card-header">
            <div className="flex items-center gap-2">
              <div className="p-1.5 rounded-md bg-amber-100 dark:bg-amber-900/30 transition-colors">
                <Bell className="h-4 w-4 text-amber-600 dark:text-amber-400 transition-colors" />
              </div>
              <div>
                <CardTitle className="text-lg text-slate-900 dark:text-white transition-colors">Notificaciones</CardTitle>
                <CardDescription className="text-slate-600 dark:text-slate-400 transition-colors">
                  Configura alertas y sonidos
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-6" data-slot="card-content">
            {/* Habilitar Notificaciones */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                {preferences.notificationsEnabled ? (
                  <Bell className="h-5 w-5 text-slate-500" />
                ) : (
                  <BellOff className="h-5 w-5 text-slate-500" />
                )}
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Notificaciones
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Recibir alertas del sistema
                  </p>
                </div>
              </div>
              <Switch
                checked={preferences.notificationsEnabled}
                onCheckedChange={(checked) => updatePreference('notificationsEnabled', checked)}
              />
            </div>

            <Separator className="dark:bg-slate-700" />

            {/* Sonido de Notificaciones */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Volume2 className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Sonido de Notificaciones
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Reproducir sonido al recibir alertas
                  </p>
                </div>
              </div>
              <Switch
                checked={preferences.notificationSound}
                onCheckedChange={(checked) => updatePreference('notificationSound', checked)}
                disabled={!preferences.notificationsEnabled}
              />
            </div>
          </CardContent>
        </Card>

        {/* Sección: Accesibilidad */}
        <Card className="border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 transition-colors" data-slot="card">
          <CardHeader className="pb-4" data-slot="card-header">
            <div className="flex items-center gap-2">
              <div className="p-1.5 rounded-md bg-blue-100 dark:bg-blue-900/30 transition-colors">
                <Eye className="h-4 w-4 text-blue-600 dark:text-blue-400 transition-colors" />
              </div>
              <div>
                <CardTitle className="text-lg text-slate-900 dark:text-white transition-colors">Accesibilidad</CardTitle>
                <CardDescription className="text-slate-600 dark:text-slate-400 transition-colors">
                  Opciones para mejorar la experiencia visual
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-6" data-slot="card-content">
            {/* Reducir Movimiento */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Sparkles className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Reducir Animaciones
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Minimizar efectos de movimiento
                  </p>
                </div>
              </div>
              <Switch
                checked={preferences.reducedMotion}
                onCheckedChange={(checked) => updatePreference('reducedMotion', checked)}
              />
            </div>

            <Separator className="dark:bg-slate-700" />

            {/* Alto Contraste */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Eye className="h-5 w-5 text-slate-500" />
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    Alto Contraste
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Aumentar contraste de colores
                  </p>
                </div>
              </div>
              <Switch
                checked={preferences.highContrast}
                onCheckedChange={(checked) => updatePreference('highContrast', checked)}
              />
            </div>
          </CardContent>
        </Card>

        {/* Botón Restablecer */}
        <div className="flex justify-end pt-2">
          <Button
            variant="outline"
            onClick={resetPreferences}
            className="text-slate-600 dark:text-slate-400 border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 transition-all"
            aria-label="Restablecer configuración a valores predeterminados"
          >
            <RotateCcw className="h-4 w-4 mr-2" />
            Restablecer Configuración
          </Button>
        </div>
      </div>
    </div>
  )
}
