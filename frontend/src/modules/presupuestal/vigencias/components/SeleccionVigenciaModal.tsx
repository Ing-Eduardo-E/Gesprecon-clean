import { useState, useEffect } from 'react'
import { ChevronRight, Building2, AlertCircle, Shield, Lock, Info, CheckCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { vigenciaService } from '../../services/vigenciaService'
import { useAuth } from '@/modules/autenticacion'
import { toast } from 'sonner'
import { logger } from '@/utils/logger'

interface SeleccionVigenciaModalProps {
  open: boolean
  onVigenciaSeleccionada: (vigencia: number) => void
}

interface VigenciasModalData {
  vigencia_inicial: number  // Año de registro de la empresa
  vigencias_creadas: number[]  // Creadas explícitamente por admin
  vigencias_detectadas: number[]  // Detectadas en rubros presupuestales
  todas: number[]  // Lista consolidada de todas las vigencias disponibles
}

export function SeleccionVigenciaModal({ 
  open, 
  onVigenciaSeleccionada 
}: SeleccionVigenciaModalProps) {
  const { user } = useAuth()
  const currentYear = new Date().getFullYear()
  
  // Estado para el año seleccionado y las vigencias disponibles
  const [selectedYear, setSelectedYear] = useState<string>(currentYear.toString())
  const [vigenciasData, setVigenciasData] = useState<VigenciasModalData | null>(null)
  const [loading, setLoading] = useState(true)
  
  // Obtener el año de registro de la empresa (simulado por ahora, debe venir del backend)
  const empresaAñoRegistro = 2025
  
  // Generar rango de años disponibles para seleccionar
  const generateYearRange = () => {
    const years: string[] = []
    const minYear = Math.min(empresaAñoRegistro, ...(vigenciasData?.todas || [empresaAñoRegistro]))
    const maxYear = currentYear + 10
    
    for (let year = minYear; year <= maxYear; year++) {
      years.push(year.toString())
    }
    return years
  }
  
  const availableYears = generateYearRange()

  // Cargar vigencias creadas al abrir el modal
  useEffect(() => {
    if (open) {
      cargarVigenciasCreadas()
    }
  }, [open])

  const cargarVigenciasCreadas = async () => {
    try {
      setLoading(true)
      
      // Verificar que haya token antes de hacer la petición
      const hasToken = localStorage.getItem('accessToken') || sessionStorage.getItem('accessToken')
      if (!hasToken) {
        logger.warn('No hay token disponible para cargar vigencias')
        // Usar datos por defecto
        setVigenciasData({
          vigencia_inicial: empresaAñoRegistro,
          vigencias_creadas: [currentYear],
          vigencias_detectadas: [],
          todas: [empresaAñoRegistro, currentYear]
        })
        return
      }
      
      const response = await vigenciaService.getVigenciasDisponibles()
      
      // Si el backend aún no retorna el nuevo formato, adaptamos
      if (response.vigencias && Array.isArray(response.vigencias)) {
        // Formato antiguo: solo array de vigencias
        const todasVigencias = [...new Set([empresaAñoRegistro, ...response.vigencias])].sort()
        setVigenciasData({
          vigencia_inicial: empresaAñoRegistro,
          vigencias_creadas: response.vigencias,
          vigencias_detectadas: [],
          todas: todasVigencias
        })
      } else {
        // Formato nuevo con todas las fuentes de vigencias
        // Convertir VigenciasDisponibles a VigenciasModalData
        setVigenciasData({
          vigencia_inicial: empresaAñoRegistro,
          vigencias_creadas: response.vigencias || [],
          vigencias_detectadas: [],
          todas: response.vigencias || []
        })
      }
      
    } catch (err) {
      logger.error('Error al cargar vigencias:', err)
      // Si hay error, al menos incluir la vigencia inicial
      setVigenciasData({
        vigencia_inicial: empresaAñoRegistro,
        vigencias_creadas: [],
        vigencias_detectadas: [],
        todas: [empresaAñoRegistro]
      })
    } finally {
      setLoading(false)
    }
  }

  const handleConfirmar = async () => {
    const vigencia = parseInt(selectedYear)
    
    // Verificar si la vigencia está disponible
    if (!vigenciasData?.todas.includes(vigencia)) {
      toast.error(`La vigencia ${vigencia} no está disponible para su empresa. Contacte al administrador.`)
      return
    }
    
    // NO guardar en storage - solo pasar al contexto
    window.dispatchEvent(new CustomEvent('vigencia-changed', { detail: { vigencia } }))
    onVigenciaSeleccionada(vigencia)
  }
  
  const isVigenciaDisponible = (year: string) => {
    const yearNum = parseInt(year)
    return vigenciasData?.todas.includes(yearNum) || false
  }
  
  const getTipoVigencia = (year: string) => {
    const yearNum = parseInt(year)
    if (!vigenciasData) return null
    
    if (yearNum === vigenciasData.vigencia_inicial) {
      return 'inicial'
    }
    if (vigenciasData.vigencias_creadas.includes(yearNum)) {
      return 'creada'
    }
    if (vigenciasData.vigencias_detectadas.includes(yearNum)) {
      return 'detectada'
    }
    return null
  }


  return (
    <Dialog open={open} onOpenChange={() => {}}>
      <DialogContent className="sm:max-w-[600px]" onPointerDownOutside={(e) => e.preventDefault()}>
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-xl">
            <Shield className="h-5 w-5 text-primary" />
            Selección de Vigencia Fiscal - Sesión Segura
          </DialogTitle>
          <DialogDescription className="text-base mt-2">
            Seleccione el año fiscal con el que trabajará en esta sesión
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4" />
            <span className="font-medium">{user?.empresa?.nombre || 'Empresa'}</span>
          </div>
          
          <Alert className="border-blue-200 bg-blue-50 dark:bg-blue-900/30 dark:border-blue-700/50 transition-colors">
            <Lock className="h-4 w-4 text-blue-600 dark:text-blue-400 transition-colors" />
            <AlertDescription className="text-blue-800 dark:text-blue-300 transition-colors">
              <strong className="text-slate-900 dark:text-white transition-colors">Importante para su seguridad:</strong> La vigencia seleccionada será fija durante toda su sesión.
              Para cambiar de vigencia, deberá cerrar sesión e iniciar nuevamente.
              Esto evita errores al registrar información en el año incorrecto.
            </AlertDescription>
          </Alert>
          
          <div className="text-sm text-muted-foreground">
            Todos los módulos y reportes se filtrarán automáticamente para la vigencia seleccionada.
          </div>
        </div>

        <div className="py-4 space-y-4">
          {/* Selector de Año */}
          <div className="space-y-2">
            <label className="text-sm font-medium">Seleccione el año fiscal:</label>
            <Select
              value={selectedYear}
              onValueChange={setSelectedYear}
              disabled={loading}
            >
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Seleccione un año" />
              </SelectTrigger>
              <SelectContent>
                {availableYears.map(year => {
                  const tipo = getTipoVigencia(year)
                  const disponible = isVigenciaDisponible(year)
                  
                  return (
                    <SelectItem key={year} value={year}>
                      <div className="flex items-center justify-between w-full">
                        <span className="font-medium">{year}</span>
                        <div className="flex items-center gap-2">
                          {disponible ? (
                            <>
                              <CheckCircle className="h-4 w-4 text-green-500" />
                              {tipo === 'inicial' && (
                                <span className="text-xs bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400 border border-purple-200 dark:border-purple-700/50 px-2 py-0.5 rounded-full transition-colors">
                                  Inicial
                                </span>
                              )}
                              {tipo === 'detectada' && (
                                <span className="text-xs bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400 border border-orange-200 dark:border-orange-700/50 px-2 py-0.5 rounded-full transition-colors">
                                  Detectada
                                </span>
                              )}
                            </>
                          ) : (
                            <span className="text-xs text-muted-foreground">No disponible</span>
                          )}
                          {parseInt(year) === currentYear && (
                            <span className="text-xs bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400 border border-blue-200 dark:border-blue-700/50 px-2 py-0.5 rounded-full transition-colors">
                              Actual
                            </span>
                          )}
                        </div>
                      </div>
                    </SelectItem>
                  )
                })}
              </SelectContent>
            </Select>
          </div>

          {/* Información de la vigencia seleccionada */}
          {selectedYear && (
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg flex items-center justify-between">
                  <span>Vigencia {selectedYear}</span>
                  <div className="flex items-center gap-2">
                    {isVigenciaDisponible(selectedYear) ? (
                      <>
                        <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200 dark:bg-green-900/30 dark:text-green-300 dark:border-green-700/50 transition-colors">
                          <CheckCircle className="h-3 w-3 mr-1 text-green-600 dark:text-green-400 transition-colors" />
                          <span className="text-green-700 dark:text-green-300 transition-colors">Disponible</span>
                        </Badge>
                        {getTipoVigencia(selectedYear) === 'inicial' && (
                          <Badge variant="outline" className="bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-900/30 dark:text-purple-300 dark:border-purple-700/50 transition-colors">
                            Vigencia Inicial
                          </Badge>
                        )}
                        {getTipoVigencia(selectedYear) === 'detectada' && (
                          <Badge variant="outline" className="bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-900/30 dark:text-orange-300 dark:border-orange-700/50 transition-colors">
                            Datos Existentes
                          </Badge>
                        )}
                      </>
                    ) : (
                      <Badge variant="outline" className="bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-700/50 transition-colors">
                        <AlertCircle className="h-3 w-3 mr-1 text-amber-600 dark:text-amber-400 transition-colors" />
                        <span className="text-amber-700 dark:text-amber-300 transition-colors">No disponible</span>
                      </Badge>
                    )}
                  </div>
                </CardTitle>
              </CardHeader>
              <CardContent>
                {!isVigenciaDisponible(selectedYear) ? (
                  <Alert className="border-amber-200 bg-amber-50 dark:bg-amber-900/30 dark:border-amber-700/50 transition-colors">
                    <AlertCircle className="h-4 w-4 text-amber-600 dark:text-amber-400 transition-colors" />
                    <AlertDescription className="text-amber-800 dark:text-amber-300 transition-colors">
                      <strong className="text-slate-900 dark:text-white transition-colors">La vigencia {selectedYear} no está disponible para su empresa.</strong> Contacte al administrador del sistema.
                    </AlertDescription>
                  </Alert>
                ) : (
                  <>
                    {getTipoVigencia(selectedYear) === 'inicial' ? (
                      <Alert className="border-purple-200 bg-purple-50 dark:bg-purple-900/30 dark:border-purple-700/50 transition-colors">
                        <Info className="h-4 w-4 text-purple-600 dark:text-purple-400 transition-colors" />
                        <AlertDescription className="text-purple-800 dark:text-purple-300 transition-colors">
                          <strong className="text-slate-900 dark:text-white transition-colors">Vigencia inicial de su empresa.</strong> Habilitada automáticamente desde el registro de su organización.
                        </AlertDescription>
                      </Alert>
                    ) : getTipoVigencia(selectedYear) === 'detectada' ? (
                      <Alert className="border-orange-200 bg-orange-50 dark:bg-orange-900/30 dark:border-orange-700/50 transition-colors">
                        <Info className="h-4 w-4 text-orange-600 dark:text-orange-400 transition-colors" />
                        <AlertDescription className="text-orange-800 dark:text-orange-300 transition-colors">
                          <strong className="text-slate-900 dark:text-white transition-colors">Vigencia con datos existentes.</strong> Se encontraron rubros presupuestales para este período.
                        </AlertDescription>
                      </Alert>
                    ) : (
                      <Alert className="border-green-200 bg-green-50 dark:bg-green-900/30 dark:border-green-700/50 transition-colors">
                        <CheckCircle className="h-4 w-4 text-green-600 dark:text-green-400 transition-colors" />
                        <AlertDescription className="text-green-800 dark:text-green-300 transition-colors">
                          <strong className="text-slate-900 dark:text-white transition-colors">Vigencia creada por el administrador.</strong> Puede trabajar con todos los módulos del sistema.
                        </AlertDescription>
                      </Alert>
                    )}
                  </>
                )}
              </CardContent>
            </Card>
          )}
        </div>

        <DialogFooter className="flex flex-col gap-2">
          <div className="text-xs text-muted-foreground flex items-center gap-1">
            <Shield className="h-3 w-3" />
            <span>Vigencia válida solo para esta sesión</span>
          </div>
          <Button
            onClick={handleConfirmar}
            disabled={!selectedYear || loading || !isVigenciaDisponible(selectedYear)}
            className="w-full sm:w-auto"
            size="lg"
          >
            <Lock className="h-4 w-4 mr-2" />
            <span>Confirmar y Continuar</span>
            <ChevronRight className="h-4 w-4 ml-2" />
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
