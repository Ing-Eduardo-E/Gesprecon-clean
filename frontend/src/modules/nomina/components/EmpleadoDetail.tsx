/**
 * Componente de Detalle de Empleado
 * 
 * Este componente permite:
 * - Vista detallada de empleado
 * - Historial de novedades
 * - Información contractual completa
 * - Integración con BeneficiarioToEmpleadoModal
 */

import React, { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { logger } from '@/utils/logger'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  User, 
// Calendar,
  DollarSign, 
// FileText,
  Edit, 
  Plus, 
// Search,
  Phone,
  Mail,
  MapPin,
  Briefcase,
  GraduationCap,
  Users,
  AlertCircle
} from 'lucide-react'
import { formatISODate, getTodayISO } from '@/utils/dateUtils'

interface Empleado {
  id: string
  identificacion: string
  nombre: string
  apellido: string
  email: string
  telefono: string
  direccion: string
  fecha_nacimiento: string
  lugar_nacimiento: string
  genero: string
  estado_civil: string
  tipo_sangre: string
  nivel_educacion: string
  profesion: string
  fecha_ingreso: string
  tipo_contrato: string
  salario: number
  auxilio_transporte: number
  cargo: string
  departamento: string
  ciudad: string
  banco: string
  tipo_cuenta: string
  numero_cuenta: string
  eps: string
  fondo_pension: string
  fondo_cesantias: string
  caja_compensacion: string
  arl: string
  estado: 'ACTIVO' | 'INACTIVO' | 'SUSPENDIDO'
}

interface Novedad {
  id: string
  tipo: 'INGRESO' | 'RETIRO' | 'SUSPENSION' | 'AUMENTO_SALARIO' | 'CAMBIO_CARGO' | 'VACACIONES' | 'INCAPACIDAD'
  descripcion: string
  fecha_inicio: string
  fecha_fin?: string
  valor?: number
  estado: 'ACTIVA' | 'PROCESADA' | 'CANCELADA'
  fecha_registro: string
  usuario_registro: string
  documentos?: string[]
}

interface Contrato {
  id: string
  tipo: 'INDEFINIDO' | 'FIJO' | 'OBRA_LABOR' | 'APRENDIZAJE'
  fecha_inicio: string
  fecha_fin?: string
  cargo: string
  salario: number
  departamento: string
  ciudad: string
  jornada: 'DIURNA' | 'MIXTA' | 'NOCTURNA'
  periodo_prueba: number
  estado: 'VIGENTE' | 'FINALIZADO' | 'SUSPENDIDO'
}

interface EmpleadoDetailProps {
  empleadoId: string
  onEdit?: (empleado: Empleado) => void
  onConvertToBeneficiario?: (empleado: Empleado) => void
  showConvertButton?: boolean
}

export const EmpleadoDetail: React.FC<EmpleadoDetailProps> = ({ 
  empleadoId, 
  // onEdit,
  onConvertToBeneficiario,
  showConvertButton = false 
}) => {
  const [empleado, setEmpleado] = useState<Empleado | null>(null)
  const [novedades, setNovedades] = useState<Novedad[]>([])
  const [contratos, setContratos] = useState<Contrato[]>([])
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('informacion')
  const [showEditModal, setShowEditModal] = useState(false)
  const [showNovedadModal, setShowNovedadModal] = useState(false)
  const [showConvertModal, setShowConvertModal] = useState(false)
  const [editForm, setEditForm] = useState<Partial<Empleado>>({})
  const [novedadForm, setNovedadForm] = useState<Partial<Novedad>>({})
  
  // Tipos de contrato
  const tiposContrato = [
    { value: 'INDEFINIDO', label: 'Término Indefinido' },
    { value: 'FIJO', label: 'Término Fijo' },
    { value: 'OBRA_LABOR', label: 'Obra o Labor' },
    { value: 'APRENDIZAJE', label: 'Aprendizaje' }
  ]
  
  // Tipos de novedad
  const tiposNovedad = [
    { value: 'INGRESO', label: 'Ingreso' },
    { value: 'RETIRO', label: 'Retiro' },
    { value: 'SUSPENSION', label: 'Suspensión' },
    { value: 'AUMENTO_SALARIO', label: 'Aumento de Salario' },
    { value: 'CAMBIO_CARGO', label: 'Cambio de Cargo' },
    { value: 'VACACIONES', label: 'Vacaciones' },
    { value: 'INCAPACIDAD', label: 'Incapacidad' }
  ]
  
  // Cargar datos del empleado
  const cargarEmpleado = async () => {
    setLoading(true)
    try {
      // Simular carga de datos
      const empleadoSimulado: Empleado = {
        id: empleadoId,
        identificacion: '123456789',
        nombre: 'Juan',
        apellido: 'Pérez',
        email: 'juan.perez@empresa.com',
        telefono: '3001234567',
        direccion: 'Calle 123 #45-67',
        fecha_nacimiento: '1990-05-15',
        lugar_nacimiento: 'Bogotá, D.C.',
        genero: 'MASCULINO',
        estado_civil: 'CASADO',
        tipo_sangre: 'O+',
        nivel_educacion: 'UNIVERSITARIO',
        profesion: 'Ingeniero de Sistemas',
        fecha_ingreso: '2020-01-15',
        tipo_contrato: 'INDEFINIDO',
        salario: 3500000,
        auxilio_transporte: 140000,
        cargo: 'Desarrollador Senior',
        departamento: 'Tecnología',
        ciudad: 'Bogotá',
        banco: 'Bancolombia',
        tipo_cuenta: 'AHORROS',
        numero_cuenta: '1234567890',
        eps: 'Sura',
        fondo_pension: 'Protección',
        fondo_cesantias: 'Colfondos',
        caja_compensacion: 'Compensar',
        arl: 'Sura',
        estado: 'ACTIVO'
      }
      
      const novedadesSimuladas: Novedad[] = [
        {
          id: '1',
          tipo: 'INGRESO',
          descripcion: 'Ingreso a la empresa',
          fecha_inicio: '2020-01-15',
          estado: 'PROCESADA',
          fecha_registro: '2020-01-15T09:00:00Z',
          usuario_registro: 'admin@empresa.com'
        },
        {
          id: '2',
          tipo: 'AUMENTO_SALARIO',
          descripcion: 'Aumento de salario por desempeño',
          fecha_inicio: '2023-01-01',
          valor: 3500000,
          estado: 'PROCESADA',
          fecha_registro: '2023-01-01T10:30:00Z',
          usuario_registro: 'rrhh@empresa.com'
        },
        {
          id: '3',
          tipo: 'VACACIONES',
          descripcion: 'Vacaciones programadas',
          fecha_inicio: '2024-06-01',
          fecha_fin: '2024-06-15',
          estado: 'ACTIVA',
          fecha_registro: '2024-05-15T14:20:00Z',
          usuario_registro: 'rrhh@empresa.com'
        }
      ]
      
      const contratosSimulados: Contrato[] = [
        {
          id: '1',
          tipo: 'INDEFINIDO',
          fecha_inicio: '2020-01-15',
          cargo: 'Desarrollador Senior',
          salario: 3500000,
          departamento: 'Tecnología',
          ciudad: 'Bogotá',
          jornada: 'DIURNA',
          periodo_prueba: 2,
          estado: 'VIGENTE'
        }
      ]
      
      setEmpleado(empleadoSimulado)
      setNovedades(novedadesSimuladas)
      setContratos(contratosSimulados)
      setEditForm(empleadoSimulado)
    } catch (error) {
      logger.error('Error al cargar empleado:', error)
    } finally {
      setLoading(false)
    }
  }
  
  // Cargar datos al montar el componente
  useEffect(() => {
    cargarEmpleado()
  }, [empleadoId])
  
  // Formatear moneda
  const formatearMoneda = (valor: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP'
    }).format(valor)
  }
  
  // Formatear fecha
  const formatearFecha = (fecha: string) => {
    return formatISODate(fecha, {
      day: '2-digit',
      month: 'long',
      year: 'numeric'
    })
  }
  
  // Obtener color del estado
  const getColorEstado = (estado: string) => {
    switch (estado) {
      case 'ACTIVO': return 'bg-green-100 text-green-800'
      case 'INACTIVO': return 'bg-red-100 text-red-800'
      case 'SUSPENDIDO': return 'bg-yellow-100 text-yellow-800'
      case 'VIGENTE': return 'bg-green-100 text-green-800'
      case 'FINALIZADO': return 'bg-gray-100 text-gray-800'
      case 'PROCESADA': return 'bg-nomin-accent-copper/10 text-nomina-text'
      case 'CANCELADA': return 'bg-red-100 text-red-800'
      default: return 'bg-gray-100 text-gray-800'
    }
  }
  
  // Guardar cambios del empleado
  const guardarCambios = async () => {
    if (!empleado) return
    
    try {
      // Simular guardado
      logger.debug('Guardando cambios:', editForm)
      
      // Actualizar estado local
      setEmpleado({ ...empleado, ...editForm })
      setShowEditModal(false)
    } catch (error) {
      logger.error('Error al guardar cambios:', error)
    }
  }
  
  // Agregar novedad
  const agregarNovedad = async () => {
    if (!empleado) return
    
    try {
      // Simular agregación
      const nuevaNovedad: Novedad = {
        id: Date.now().toString(),
        tipo: novedadForm.tipo as Novedad['tipo'],
        descripcion: novedadForm.descripcion || '',
        fecha_inicio: novedadForm.fecha_inicio || getTodayISO(),
        fecha_fin: novedadForm.fecha_fin,
        valor: novedadForm.valor,
        estado: 'ACTIVA',
        fecha_registro: new Date().toISOString(),
        usuario_registro: 'admin@empresa.com'
      }
      
      setNovedades([nuevaNovedad, ...novedades])
      setShowNovedadModal(false)
      setNovedadForm({})
    } catch (error) {
      logger.error('Error al agregar novedad:', error)
    }
  }
  
  // Convertir a beneficiario
  const convertirABeneficiario = () => {
    if (!empleado) return
    
    if (onConvertToBeneficiario) {
      onConvertToBeneficiario(empleado)
    } else {
      setShowConvertModal(true)
    }
  }
  
  if (loading) {
    return (
      <div className="flex justify-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-nomin-accent-copper"></div>
      </div>
    )
  }
  
  if (!empleado) {
    return (
      <Alert className="bg-red-50 border-red-200">
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          No se encontró información del empleado.
        </AlertDescription>
      </Alert>
    )
  }
  
import { InformacionPersonalTab, InformacionLaboralTab, NovedadesTab, ContratosTab, formatearMoneda, formatearFecha } from './EmpleadoDetailTabs'
import { EditarEmpleadoModal, AgregarNovedadModal } from './EmpleadoDetailModals'

  return (
    <div className="space-y-6">
      {/* Header con información básica */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="bg-nomin-accent-copper/10 p-3 rounded-full">
                <User className="h-6 w-6 text-nomin-accent-copper" />
              </div>
              <div>
                <h2 className="text-2xl font-bold">{empleado.nombre} {empleado.apellido}</h2>
                <p className="text-gray-600">{empleado.cargo} • {empleado.departamento}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Badge className={getColorEstado(empleado.estado)}>
                {empleado.estado}
              </Badge>
              {showConvertButton && (
                <Button
                  onClick={convertirABeneficiario}
                  className="bg-purple-600 hover:bg-purple-700 text-white"
                >
                  <Users className="h-4 w-4 mr-2" />
                  Convertir a Beneficiario
                </Button>
              )}
              <Button
                variant="outline"
                onClick={() => setShowEditModal(true)}
              >
                <Edit className="h-4 w-4 mr-2" />
                Editar
              </Button>
            </div>
          </div>
        </CardHeader>
      </Card>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="informacion">Información Personal</TabsTrigger>
          <TabsTrigger value="laboral">Información Laboral</TabsTrigger>
          <TabsTrigger value="novedades">Novedades</TabsTrigger>
          <TabsTrigger value="contratos">Contratos</TabsTrigger>
        </TabsList>
        
      <InformacionPersonalTab empleado={empleado} />
      <InformacionLaboralTab empleado={empleado} contratos={contratos} />
      <NovedadesTab novedades={novedades} tiposNovedad={tiposNovedad} onAddNovedad={() => setShowNovedadModal(true)} />
      <ContratosTab contratos={contratos} tiposContrato={tiposContrato} />
    </Tabs>

    <EditarEmpleadoModal
      open={showEditModal}
      onClose={() => setShowEditModal(false)}
      empleado={empleado}
      editForm={editForm}
      setEditForm={setEditForm}
      tiposContrato={tiposContrato}
      onSave={guardarCambios}
    />

    <AgregarNovedadModal
      open={showNovedadModal}
      onClose={() => setShowNovedadModal(false)}
      empleadoNombre={`${empleado.nombre} ${empleado.apellido}`}
      tiposNovedad={tiposNovedad}
      novedadForm={novedadForm}
      setNovedadForm={setNovedadForm}
      onSave={agregarNovedad}
    />

      {/* Modal de Confirmación de Conversión */}
      <Dialog open={showConvertModal} onOpenChange={setShowConvertModal}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Convertir a Beneficiario</DialogTitle>
          </DialogHeader>
          <div className="py-4">
            <Alert className="bg-nomin-accent-copper/10 border-nomin-accent-copper/30">
              <AlertDescription>
                ¿Está seguro que desea convertir a {empleado.nombre} {empleado.apellido} en beneficiario?
                Esta acción creará un registro en el módulo de beneficiarios con la información del empleado.
              </AlertDescription>
            </Alert>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowConvertModal(false)}>
              Cancelar
            </Button>
            <Button
              onClick={() => {
                if (onConvertToBeneficiario) {
                  onConvertToBeneficiario(empleado)
                }
                setShowConvertModal(false)
              }}
              className="bg-purple-600 hover:bg-purple-700 text-white"
            >
              Convertir a Beneficiario
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}